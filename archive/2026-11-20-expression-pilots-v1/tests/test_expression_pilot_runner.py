"""Mocked durable integration; these fixtures never contact Ollama."""
from contextlib import ExitStack, redirect_stderr, redirect_stdout
import copy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from experiment_runtime import FileLock
from experiments.expression_pilots import runner, protocol
from local_llm import OllamaError


def response(content=None, truncated=False):
    return {"model": "llama3.2:3b", "done": True, "done_reason": "length" if truncated else "stop",
            "message": {"role": "assistant", "content": content or json.dumps({"explanation": "Use the givens.", "expression": "1/2"})},
            "prompt_eval_count": 100, "eval_count": 1024 if truncated else 30, "load_duration": 1000}


class FixtureClient:
    def __init__(self, directory):
        self.directory, self.calls, self.stop_after = directory, [], None
        self.next_response, self.next_error = None, None
        self.digest, self.version = "fixture-model", "fixture-runtime"

    def health(self):
        return {"version": self.version, "models": [{"name": "llama3.2:3b", "digest": self.digest}]}

    def chat(self, model, messages, **kwargs):
        self.calls.append({"model": model, "messages": copy.deepcopy(messages), **copy.deepcopy(kwargs)})
        if self.next_error:
            error, self.next_error = self.next_error, None
            raise error
        schema = kwargs["format_value"]
        prediction = {"explanation": "Use the givens.", "expression": "1/2"}
        if "program" in schema["required"]:
            prediction = {"explanation": "Use the givens.", "program": [
                {"kind": "literal", "value": "1"}, {"kind": "literal", "value": "2"},
                {"kind": "binary", "op": "/", "left": 0, "right": 1}]}
        if "decision" in schema["required"]:
            prediction.update(decision="retain", fault_target="none", fault_quote="", fault_reason="")
        result, self.next_response = self.next_response or response(json.dumps(prediction)), None
        if len(self.calls) == self.stop_after:
            (self.directory / ".pause-request").touch()
        return result


class ExpressionRunnerTests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.base = Path(self.stack.enter_context(tempfile.TemporaryDirectory())).resolve()
        self.roots = {name: self.base / name for name in runner.PILOTS}
        self.directories = {name: root / "fixture-v1" for name, root in self.roots.items()}
        self.clients = {name: FixtureClient(path) for name, path in self.directories.items()}
        self.reference_file = self.base / "archive-identity.txt"
        self.reference_file.write_bytes(b"immutable selected archive identity\n")
        self.hardware = {"fixture": "driver-621.24"}
        self.reference = {"directory": str(self.base), "evidence_sha256": {
            str(self.reference_file): runner.digest(self.reference_file.read_bytes())},
            "audit": "fixture-inventory-verified", "source_sha256": {}, "reused_answers": 0,
            "model_digest": "fixture-model", "ollama_version": "fixture-runtime",
            "hardware_snapshot": copy.deepcopy(self.hardware)}
        self.environment = {"environment_id": "fixture-driver", "hardware_snapshot": copy.deepcopy(self.hardware)}
        self.active = "expression_fidelity"
        self.stack.enter_context(patch.object(runner, "OUTPUT_ROOTS", self.roots))
        self.stack.enter_context(patch.object(runner, "INFERENCE_LOCK", self.base / "inference.lock"))
        self.stack.enter_context(patch.object(runner, "load_reference", side_effect=lambda: copy.deepcopy(self.reference)))
        self.stack.enter_context(patch.object(runner, "load_environment", side_effect=lambda ref: copy.deepcopy(self.environment)))
        self.stack.enter_context(patch.object(runner, "hardware_identity", side_effect=lambda: copy.deepcopy(self.hardware)))
        self.stack.enter_context(patch.object(runner, "PilotClient", side_effect=lambda **kw: self.clients[self.active]))
        self.stack.enter_context(patch.object(runner.analysis, "BOOTSTRAP_DRAWS", 12))

    def invoke(self, pilot="expression_fidelity", *arguments):
        self.active = pilot
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = runner.main(["--pilot", pilot, "--output-dir", str(self.directories[pilot]), *arguments])
        self.output, self.error = out.getvalue(), err.getvalue()
        return code

    def manifest(self, pilot="expression_fidelity"):
        return json.loads((self.directories[pilot] / "run-manifest.json").read_text(encoding="utf-8"))

    def records(self, name="generations.jsonl", pilot="expression_fidelity"):
        return runner.journal_records(self.directories[pilot] / name)[0]

    def pause(self, count=1, pilot="expression_fidelity"):
        self.clients[pilot].stop_after = count
        self.assertEqual(self.invoke(pilot), 2, self.error)
        self.assertEqual(self.manifest(pilot)["calls_completed"], count)
        return self.manifest(pilot)

    def _complete_mock_pilot(self, pilot, total):
        self.pause(3, pilot)
        prefix = (self.directories[pilot] / "generations.jsonl").read_bytes()
        self.clients[pilot].stop_after = None
        self.assertEqual(self.invoke(pilot, "--resume"), 0, self.error)
        self.assertEqual(len(self.clients[pilot].calls), total)
        self.assertEqual(self.manifest(pilot)["status"], "complete")
        self.assertTrue((self.directories[pilot] / "generations.jsonl").read_bytes().startswith(prefix))
        with patch.object(runner, "PilotClient", side_effect=AssertionError("offline only")):
            audit = runner.analyze_run(self.directories[pilot], pilot)
        self.assertTrue(audit["summary_reproduced"])
        self.assertEqual(audit["analysis_model_calls"], 0)
        self.assertEqual(self.invoke(pilot, "--resume"), 1)
        self.assertIn("already complete", self.error)
        self.assertEqual(len(self.clients[pilot].calls), total)
        report = self.directories[pilot] / "summary.json"
        report.write_bytes(report.read_bytes() + b" ")
        with self.assertRaisesRegex(ValueError, "Saved report differs"):
            runner.analyze_run(self.directories[pilot], pilot)

    def test_complete_mock_fidelity_resume_and_offline_reproduce(self):
        self._complete_mock_pilot("expression_fidelity", 200)

    def test_complete_mock_fault_resume_and_offline_reproduce(self):
        self._complete_mock_pilot("fault_identification", 1300)

    def test_durable_raw_orphan_recovers_without_regeneration(self):
        manifest = self.pause()
        raw = (self.directories[self.active] / "generations.jsonl").read_bytes()
        (self.directories[self.active] / "answers.jsonl").write_bytes(b"")
        manifest["status"] = "interrupted"
        runner.checkpoint(self.directories[self.active], manifest)
        self.clients[self.active].stop_after = 2
        self.assertEqual(self.invoke(self.active, "--resume"), 2, self.error)
        self.assertEqual(len(self.clients[self.active].calls), 2)
        self.assertEqual(len(self.records("answers.jsonl")), 2)
        self.assertTrue((self.directories[self.active] / "generations.jsonl").read_bytes().startswith(raw))

    def test_fatal_schema_raw_preserved_and_never_retried(self):
        client = self.clients[self.active]
        client.next_response = response('{"explanation":"bad", "expression":"x=2"}')
        self.assertEqual(self.invoke(), 1, self.error)
        self.assertEqual(self.manifest()["status"], "failed")
        self.assertEqual((self.manifest()["generations_saved"], self.manifest()["calls_completed"]), (1, 0))
        self.assertTrue((self.directories[self.active] / "failed-schema.json").is_file())
        self.assertEqual(self.invoke(self.active, "--resume"), 1)
        self.assertEqual(len(client.calls), 1)

    def test_only_cap_invalid_json_admitted_ineligible_without_retry(self):
        client = self.clients[self.active]
        client.next_response = response('{"explanation":"unfinished', truncated=True)
        self.pause()
        answer = self.records("answers.jsonl")[0]
        self.assertTrue(answer["output_truncation_failure"])
        self.assertFalse(answer["response"]["eligible"])
        self.assertEqual(len(client.calls), 1)

    def test_source_config_snapshot_runtime_and_hardware_drift_reject(self):
        manifest = self.pause()
        client = self.clients[self.active]
        plan = runner.load_plan(self.active)
        other = copy.deepcopy(plan)
        other["configuration_snapshot"]["num_agents"] = 6
        with self.assertRaisesRegex(ValueError, "Resume snapshot/protocol differs"):
            runner.audit_resume(self.directories[self.active], manifest, other)
        for name in ("digest", "version"):
            good = getattr(client, name)
            setattr(client, name, "drift")
            self.assertEqual(self.invoke(self.active, "--resume"), 1)
            setattr(client, name, good)
        with patch.object(runner, "hardware_identity", return_value={"fixture": "new-driver"}):
            self.assertEqual(self.invoke(self.active, "--resume"), 1)
            self.assertIn("Hardware differs", self.error)
        self.reference_file.write_bytes(b"changed selected identity")
        self.assertEqual(self.invoke(self.active, "--resume"), 1)
        self.assertIn("source_sha256", self.error)
        self.assertEqual(len(client.calls), 1)

    def test_canonical_request_and_cross_branch_previous_tamper_rejected_after_rehash(self):
        pilot = "fault_identification"
        manifest = self.pause(101, pilot)
        records = self.records(pilot=pilot)
        call = records[-1]
        self.assertEqual(call["round"], 1)
        payload = json.loads(call["messages"][1]["content"])
        payload["self_previous"]["explanation"] = "leaked other branch answer"
        call["messages"][1]["content"] = json.dumps(payload)
        (self.directories[pilot] / "generations.jsonl").write_text(
            "".join(json.dumps(row) + "\n" for row in records), encoding="utf-8", newline="\n")
        runner.checkpoint(self.directories[pilot], manifest)
        self.assertEqual(self.invoke(pilot, "--resume"), 1)
        self.assertIn("canonical prompt/position/routing", self.error)
        self.assertEqual(len(self.clients[pilot].calls), 101)

    def test_broken_prefix_rejected_without_client_or_retry(self):
        self.pause()
        path = self.directories[self.active] / "generations.jsonl"
        path.write_bytes(path.read_bytes()[:-5])
        with patch.object(runner, "PilotClient", side_effect=AssertionError("no client for damaged prefix")):
            self.assertEqual(self.invoke(self.active, "--resume"), 1)
        self.assertEqual(len(self.clients[self.active].calls), 1)

    def test_transport_failure_requires_explicit_resume_and_retains_unknown_cost(self):
        client = self.clients[self.active]
        client.next_error = OllamaError("fixture timeout")
        self.assertEqual(self.invoke(), 1)
        self.assertEqual(len(client.calls), 1)
        self.assertTrue(self.manifest()["request_outcome_uncertain"])
        client.stop_after = 2
        self.assertEqual(self.invoke(self.active, "--resume"), 2, self.error)
        self.assertEqual(len(client.calls), 2)
        self.assertTrue(self.manifest()["uncertain_request_history"][0]["explicit_resume"])

    def test_dry_runs_no_service_or_file_writes_and_output_boundaries(self):
        with patch.object(runner, "PilotClient", side_effect=AssertionError("no service")):
            for pilot, total in (("expression_fidelity", 200), ("fault_identification", 1300)):
                self.assertEqual(self.invoke(pilot, "--dry-run"), 0, self.error)
                self.assertEqual(json.loads(self.output)["planned_new_calls"], total)
                self.assertFalse(self.roots[pilot].exists())
        for root in self.roots.values():
            with self.assertRaisesRegex(ValueError, "Output must be"):
                runner.validate_output(root, "expression_fidelity")
        with FileLock(runner.INFERENCE_LOCK):
            self.assertEqual(self.invoke(), 1)
            self.assertEqual(self.clients[self.active].calls, [])
            self.assertFalse(self.directories[self.active].exists())

    def test_eta_distinguishes_all_paired_profiles_and_conditions(self):
        for pilot, total in (("expression_fidelity", 200), ("fault_identification", 1300)):
            plan = runner.load_plan(pilot)
            records = [{**runner._eta_copy(row), "elapsed_seconds": 1.0} for row in plan["call_positions"]]
            progress = runner.Progress(records, records, stream=io.StringIO())
            self.assertEqual(len(progress.seen), total)


if __name__ == "__main__":
    unittest.main()
