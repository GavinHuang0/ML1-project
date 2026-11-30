"""Two-panel durable integration with mocked Ollama replies only."""

from contextlib import ExitStack, redirect_stderr, redirect_stdout
import copy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from experiments.token_budget_replication import runner, panel_runner, protocol, analysis
from experiments.token_budget_pilot import analysis as panel_analysis
from local_llm import OllamaError


def response(content=None):
    return {"model": "llama3.2:3b", "done": True, "done_reason": "stop",
            "message": {"role": "assistant", "content": content if content is not None else json.dumps({
                "explanation": "Use the original values.", "expression": "1/2"})},
            "prompt_eval_count": 1100, "eval_count": 100, "load_duration": 1000}


class FixtureClient:
    def __init__(self, directory, reference):
        self.directory, self.reference = directory, reference
        self.calls = []
        self.stop_after = None
        self.next_error = None
        self.next_response = None
        self.digest, self.version = reference["model_digest"], reference["ollama_version"]

    def health(self):
        return {"version": self.version,
                "models": [{"name": "llama3.2:3b", "digest": self.digest}]}

    def chat(self, model, messages, **kwargs):
        self.calls.append({"model": model, "messages": copy.deepcopy(messages), **copy.deepcopy(kwargs)})
        if self.next_error is not None:
            failure, self.next_error = self.next_error, None
            raise failure
        result, self.next_response = self.next_response or response(), None
        if len(self.calls) == self.stop_after:
            (self.directory / ".pause-request").touch()
        return result


class TokenBudgetReplicationRunnerTests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.base = Path(self.stack.enter_context(tempfile.TemporaryDirectory())).resolve()
        self.output_root = self.base / "replication"
        self.directory = self.output_root / "fixture-v1"
        self.reference = panel_runner.load_reference()
        self.environment = panel_runner.load_environment(self.reference)
        self.clients = {panel: FixtureClient(self.directory / panel, self.reference)
                        for panel in ("panel-02", "panel-03")}
        for client in self.clients.values():
            client.version = self.environment["ollama_version"]
        self.active_panel = "panel-02"
        original_load = panel_runner.load_plan

        def panel_plan(panel_id):
            self.active_panel = panel_id
            return original_load(panel_id)

        self.stack.enter_context(patch.object(panel_runner, "load_plan", side_effect=panel_plan))
        self.stack.enter_context(patch.object(runner, "OUTPUT_ROOT", self.output_root))
        self.stack.enter_context(patch.object(panel_runner, "OUTPUT_ROOT", self.output_root))
        self.stack.enter_context(patch.object(panel_runner, "INFERENCE_LOCK", self.base / "inference.lock"))
        self.stack.enter_context(patch.object(panel_runner, "hardware_identity",
                                             return_value=copy.deepcopy(self.environment["hardware_snapshot"])))
        self.stack.enter_context(patch.object(panel_runner, "PilotClient",
                                             side_effect=lambda **kw: self.clients[self.active_panel]))
        self.stack.enter_context(patch.object(panel_analysis, "BOOTSTRAP_DRAWS", 12))
        self.stack.enter_context(patch.object(analysis, "BOOTSTRAP_DRAWS", 12))

    def invoke(self, *arguments):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = runner.main(["--output-dir", str(self.directory), *arguments])
        self.output, self.error = out.getvalue(), err.getvalue()
        return code

    def manifest(self):
        return json.loads((self.directory / "replication-manifest.json").read_text(encoding="utf-8"))

    def child_manifest(self, panel="panel-02"):
        return json.loads((self.directory / panel / "run-manifest.json").read_text(encoding="utf-8"))

    def counts(self):
        return {panel: len(client.calls) for panel, client in self.clients.items()}

    def pause(self, count=1, panel="panel-02"):
        self.clients[panel].stop_after = count
        self.assertEqual(self.invoke(), 2, self.error)
        self.assertEqual(self.child_manifest(panel)["calls_completed"], count)
        return self.manifest()

    def test_dry_run_never_constructs_client_or_writes_outputs(self):
        original = (Path(__file__).resolve().parents[1] /
                    "archive/2026-11-21-token-budget-pilot-v1/results/token-budget-pilot/windows-v1/run-manifest.json")
        before = original.read_bytes()
        with patch.object(panel_runner, "PilotClient", side_effect=AssertionError("dry run must be offline")):
            self.assertEqual(self.invoke("--dry-run"), 0, self.error)
        self.assertFalse(self.directory.exists())
        self.assertEqual(self.counts(), {"panel-02": 0, "panel-03": 0})
        self.assertEqual(original.read_bytes(), before)

    def test_two_panels_pause_resume_skip_completed_and_reproduce(self):
        self.pause(107)
        prefix = (self.directory / "panel-02/generations.jsonl").read_bytes()
        self.clients["panel-02"].stop_after = None
        self.clients["panel-03"].stop_after = 7
        self.assertEqual(self.invoke("--resume"), 2, self.error)
        self.assertEqual(self.counts(), {"panel-02": 400, "panel-03": 7})
        self.assertEqual(self.child_manifest("panel-02")["status"], "complete")
        self.assertTrue((self.directory / "panel-02/generations.jsonl").read_bytes().startswith(prefix))
        completed_bytes = {name: (self.directory / "panel-02" / name).read_bytes()
                           for name in (*panel_runner.JOURNALS, "run-manifest.json", *panel_runner.REPORT_FILES)}
        self.clients["panel-03"].stop_after = None
        self.assertEqual(self.invoke("--resume"), 0, self.error)
        self.assertEqual(self.counts(), {"panel-02": 400, "panel-03": 400})
        self.assertEqual(self.manifest()["status"], "complete")
        for name, expected in completed_bytes.items():
            self.assertEqual((self.directory / "panel-02" / name).read_bytes(), expected)
        with patch.object(panel_runner, "PilotClient", side_effect=AssertionError("offline audit cannot dispatch")):
            result = runner.analyze_run(self.directory)
        self.assertEqual(result["status"], "complete")
        self.assertTrue(result["aggregate_reproduced"])
        self.assertEqual(result["new_calls_completed"], 800)
        self.assertEqual(result["completed_new_panels"], 2)
        self.assertEqual(result.get("analysis_model_calls", result.get("model_calls")), 0)
        self.assertEqual(self.invoke("--resume"), 1)
        self.assertIn("already complete", self.error.lower())
        self.assertEqual(self.counts(), {"panel-02": 400, "panel-03": 400})
        report = self.directory / "replication-summary.json"
        report.write_bytes(report.read_bytes() + b" ")
        with self.assertRaisesRegex(ValueError, "report|Report"):
            runner.analyze_run(self.directory)

    def test_raw_reply_interrupted_after_fsync_recovers_without_regeneration(self):
        actual_append = panel_runner.append_record

        def interrupt_after_raw(stream, record):
            actual_append(stream, record)
            if record["type"] == "generation":
                raise KeyboardInterrupt

        with patch.object(panel_runner, "append_record", side_effect=interrupt_after_raw):
            self.assertEqual(self.invoke(), 130, self.error)
        manifest = self.child_manifest()
        self.assertEqual((manifest["generations_saved"], manifest["calls_completed"]), (1, 0))
        self.clients["panel-02"].stop_after = 2
        self.assertEqual(self.invoke("--resume"), 2, self.error)
        self.assertEqual(self.counts(), {"panel-02": 2, "panel-03": 0})
        self.assertEqual(self.child_manifest()["calls_completed"], 2)

    def test_transport_unknown_cost_requires_explicit_resume(self):
        self.clients["panel-02"].next_error = OllamaError("mocked request timeout")
        self.assertEqual(self.invoke(), 1, self.error)
        self.assertTrue(self.child_manifest()["request_outcome_uncertain"])
        self.clients["panel-02"].stop_after = 2
        self.assertEqual(self.invoke("--resume"), 2, self.error)
        self.assertEqual(self.counts(), {"panel-02": 2, "panel-03": 0})
        history = self.child_manifest()["uncertain_request_history"]
        self.assertEqual(len(history), 1)
        self.assertIn("unknown", history[0]["cost"])

    def test_child_panel_identity_tampering_is_rejected_before_calls(self):
        self.pause()
        saved = self.child_manifest()
        saved["panel_id"] = "panel-03"
        panel_runner.atomic_json(self.directory / "panel-02/run-manifest.json", saved)
        with patch.object(panel_runner, "PilotClient", side_effect=AssertionError("tamper must not dispatch")):
            self.assertEqual(self.invoke("--resume"), 1)
        self.assertEqual(self.counts(), {"panel-02": 1, "panel-03": 0})

    def test_bundle_snapshot_tampering_is_rejected_before_calls(self):
        self.pause()
        saved = self.manifest()
        saved["snapshot_sha256"] = "modified"
        panel_runner.atomic_json(self.directory / "replication-manifest.json", saved)
        with patch.object(panel_runner, "PilotClient", side_effect=AssertionError("tamper must not dispatch")):
            self.assertEqual(self.invoke("--resume"), 1)
        self.assertEqual(self.counts(), {"panel-02": 1, "panel-03": 0})

    def test_bound_source_drift_is_rejected_without_editing_old_sources(self):
        identity = self.base / "fixture-source.txt"
        identity.write_bytes(b"first frozen source bytes\n")
        actual_load = panel_runner.load_plan

        def with_fixture_binding(panel_id):
            plan = actual_load(panel_id)
            plan["source_sha256"][str(identity)] = panel_runner.digest(identity.read_bytes())
            return plan

        with patch.object(panel_runner, "load_plan", side_effect=with_fixture_binding):
            self.pause()
            identity.write_bytes(b"changed source bytes\n")
            with patch.object(panel_runner, "PilotClient", side_effect=AssertionError("source drift must not dispatch")):
                self.assertEqual(self.invoke("--resume"), 1)
        self.assertEqual(self.counts(), {"panel-02": 1, "panel-03": 0})

    def test_runtime_and_hardware_drift_prevents_new_requests(self):
        self.pause()
        client = self.clients["panel-02"]
        for name in ("digest", "version"):
            before = getattr(client, name)
            setattr(client, name, "changed")
            self.assertEqual(self.invoke("--resume"), 1)
            setattr(client, name, before)
        with patch.object(panel_runner, "hardware_identity", return_value={"fixture": "wrong-machine"}):
            self.assertEqual(self.invoke("--resume"), 1)
        self.assertEqual(self.counts(), {"panel-02": 1, "panel-03": 0})

    def test_bad_returned_token_count_is_preserved_and_not_retried(self):
        invalid = response()
        invalid.pop("prompt_eval_count")
        self.clients["panel-02"].next_response = invalid
        self.assertEqual(self.invoke(), 1, self.error)
        child = self.child_manifest()
        self.assertEqual((child["generations_saved"], child["calls_completed"]), (1, 0))
        with patch.object(panel_runner, "PilotClient", side_effect=AssertionError("fatal raw reply must not be retried")):
            self.assertEqual(self.invoke("--resume"), 1)
        self.assertEqual(self.counts(), {"panel-02": 1, "panel-03": 0})

    def test_bundle_pause_marker_stops_the_active_child_after_durable_reply(self):
        client = self.clients["panel-02"]
        actual_chat = client.chat

        def request_bundle_pause(model, messages, **kwargs):
            raw = actual_chat(model, messages, **kwargs)
            (self.directory / ".pause-request").touch()
            return raw

        with patch.object(client, "chat", side_effect=request_bundle_pause):
            self.assertEqual(self.invoke(), 2, self.error)
        self.assertEqual(self.child_manifest()["calls_completed"], 1)
        self.assertEqual(self.counts(), {"panel-02": 1, "panel-03": 0})

    def test_child_ctrl_c_request_also_marks_parent_between_panels(self):
        child = self.directory / "panel-02"
        child.mkdir(parents=True)
        pause = panel_runner.PauseController(child / ".pause-request")
        pause.request()
        self.assertTrue((child / ".pause-request").exists())
        self.assertTrue((self.directory / ".pause-request").exists())
        self.assertTrue(pause.requested())


if __name__ == "__main__":
    unittest.main()
