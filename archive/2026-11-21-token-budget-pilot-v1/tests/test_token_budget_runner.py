"""Durable token-budget integration with mocked replies; never calls Ollama."""

from contextlib import ExitStack, redirect_stderr, redirect_stdout
import copy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from experiment_runtime import FileLock
from experiments.token_budget_pilot import runner, protocol
from local_llm import OllamaError


def response(content=None, *, capped=False):
    return {"model": "llama3.2:3b", "done": True,
            "done_reason": "length" if capped else "stop",
            "message": {"role": "assistant", "content": content if content is not None else json.dumps({
                "explanation": "Use the given values.", "expression": "1/2"})},
            "prompt_eval_count": 1100, "eval_count": 1024 if capped else 100,
            "load_duration": 1000}


class FixtureClient:
    def __init__(self, directory):
        self.directory = directory
        self.calls = []
        self.stop_after = None
        self.next_response = None
        self.next_error = None
        self.digest, self.version = "fixture-model", "fixture-runtime"

    def health(self):
        return {"version": self.version,
                "models": [{"name": "llama3.2:3b", "digest": self.digest}]}

    def chat(self, model, messages, **kwargs):
        self.calls.append({"model": model, "messages": copy.deepcopy(messages), **copy.deepcopy(kwargs)})
        if self.next_error is not None:
            error, self.next_error = self.next_error, None
            raise error
        reply, self.next_response = self.next_response or response(), None
        if len(self.calls) == self.stop_after:
            (self.directory / ".pause-request").touch()
        return reply


class TokenBudgetRunnerTests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.base = Path(self.stack.enter_context(tempfile.TemporaryDirectory())).resolve()
        self.root = self.base / "token-budget"
        self.directory = self.root / "fixture-v1"
        self.reference_file = self.base / "identity.txt"
        self.reference_file.write_bytes(b"preserved selected model identity\n")
        self.hardware = {"fixture": "pinned-build-26300"}
        self.reference = {"directory": str(self.base), "source_sha256": {}, "reused_answers": 0,
                          "evidence_sha256": {str(self.reference_file): runner.digest(self.reference_file.read_bytes())},
                          "model_digest": "fixture-model", "ollama_version": "fixture-runtime",
                          "hardware_snapshot": copy.deepcopy(self.hardware)}
        self.environment = {"environment_id": "fixture-environment",
                            "hardware_snapshot": copy.deepcopy(self.hardware)}
        self.client = FixtureClient(self.directory)
        self.stack.enter_context(patch.object(runner, "OUTPUT_ROOT", self.root))
        self.stack.enter_context(patch.object(runner, "INFERENCE_LOCK", self.base / "inference.lock"))
        self.stack.enter_context(patch.object(runner, "load_reference", side_effect=lambda: copy.deepcopy(self.reference)))
        self.stack.enter_context(patch.object(runner, "load_environment", side_effect=lambda ref: copy.deepcopy(self.environment)))
        self.stack.enter_context(patch.object(runner, "hardware_identity", side_effect=lambda: copy.deepcopy(self.hardware)))
        self.stack.enter_context(patch.object(runner, "PilotClient", side_effect=lambda **kw: self.client))
        if hasattr(runner.analysis, "BOOTSTRAP_DRAWS"):
            self.stack.enter_context(patch.object(runner.analysis, "BOOTSTRAP_DRAWS", 12))

    def invoke(self, *arguments):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = runner.main(["--output-dir", str(self.directory), *arguments])
        self.output, self.error = out.getvalue(), err.getvalue()
        return code

    def manifest(self):
        return json.loads((self.directory / "run-manifest.json").read_text(encoding="utf-8"))

    def records(self, name="generations.jsonl"):
        return runner.journal_records(self.directory / name)[0]

    def pause(self, calls=1):
        self.client.stop_after = calls
        self.assertEqual(self.invoke(), 2, self.error)
        self.assertEqual(self.manifest()["calls_completed"], calls)
        return self.manifest()

    def test_complete_dynamic_run_resume_replay_and_reports(self):
        # Every five-call first panel costs exactly 6,000 tokens. Thus the
        # dynamic endpoint is exactly the 100 shared + 300 branch minimum.
        self.pause(107)
        prefix = (self.directory / "generations.jsonl").read_bytes()
        self.client.stop_after = None
        self.assertEqual(self.invoke("--resume"), 0, self.error)
        self.assertEqual(len(self.client.calls), 400)
        self.assertEqual(self.manifest()["status"], "complete")
        self.assertEqual(self.manifest()["calls_completed"], 400)
        self.assertTrue((self.directory / "generations.jsonl").read_bytes().startswith(prefix))
        with patch.object(runner, "PilotClient", side_effect=AssertionError("audit must be offline")):
            audit = runner.analyze_run(self.directory)
        self.assertEqual(audit["status"], "complete")
        self.assertTrue(audit["summary_reproduced"])
        self.assertEqual(audit.get("analysis_model_calls", audit.get("model_calls")), 0)
        self.assertEqual(self.invoke("--resume"), 1)
        self.assertIn("already complete", self.error.lower())
        self.assertEqual(len(self.client.calls), 400)
        report = self.directory / "summary.json"
        report.write_bytes(report.read_bytes() + b" ")
        with self.assertRaisesRegex(ValueError, "report|Report"):
            runner.analyze_run(self.directory)

    def test_arm_skewed_costs_fill_common_budget_and_keep_partial_panels(self):
        original_chat = self.client.chat

        def skewed_chat(model, messages, **kwargs):
            raw = original_chat(model, messages, **kwargs)
            try:
                payload = json.loads(messages[1]["content"])
            except ValueError:
                payload = None
            if len(self.client.calls) <= 100:
                cost = 300
            elif isinstance(payload, dict) and "self_previous" in payload:
                cost = 1250 if "peers" in payload else 450
            else:
                cost = 300
            raw["prompt_eval_count"], raw["eval_count"] = cost - 100, 100
            return raw

        with patch.object(self.client, "chat", side_effect=skewed_chat):
            self.assertEqual(self.invoke(), 0, self.error)
        self.assertEqual(len(self.client.calls), 900)
        self.assertEqual(self.manifest()["status"], "complete")
        summary = json.loads((self.directory / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["physical_generation_cost"]["calls"], 900)
        self.assertEqual(summary["physical_generation_cost"]["total_tokens"], 407000)
        self.assertEqual(summary["initial_generation_cost"]["total_tokens"], 30000)
        self.assertEqual(summary["primary_endpoint"], "budget_pool")
        self.assertIn("all_candidates", summary["terminal_voter"])
        expected = {"communication": (5, 6250, 0, 10),
                    "self_revision": (14, 6300, 4, 19),
                    "independent": (21, 6300, 1, 26)}
        primary = [row for row in summary["per_question"] if row["endpoint"] == "budget_pool"]
        self.assertEqual(len(primary), 60)
        for row in primary:
            calls, tokens, partial, candidates = expected[row["arm"]]
            self.assertEqual(row["budget_target_additional_tokens"], 6250)
            self.assertEqual(row["new_calls"], calls)
            self.assertEqual(row["additional_cost"]["total_tokens"], tokens)
            self.assertEqual(row["partial_new_panel_calls"], partial)
            self.assertEqual(row["candidate_count"], candidates)
            self.assertEqual(row["overshoot_tokens"], tokens - 6250)
        calls_before = len(self.client.calls)
        with patch.object(runner, "PilotClient", side_effect=AssertionError("offline replay cannot dispatch")):
            audit = runner.analyze_run(self.directory)
        self.assertEqual(audit["calls_completed"], 900)
        self.assertTrue(audit["summary_reproduced"])
        self.assertEqual(audit["analysis_model_calls"], 0)
        self.assertEqual(len(self.client.calls), calls_before)

    def test_durable_raw_reply_recovered_without_another_generation(self):
        manifest = self.pause()
        prefix = (self.directory / "generations.jsonl").read_bytes()
        (self.directory / "answers.jsonl").write_bytes(b"")
        manifest["status"] = "interrupted"
        runner.checkpoint(self.directory, manifest)
        self.client.stop_after = 2
        self.assertEqual(self.invoke("--resume"), 2, self.error)
        self.assertEqual(len(self.client.calls), 2)
        self.assertEqual(len(self.records("answers.jsonl")), 2)
        self.assertTrue((self.directory / "generations.jsonl").read_bytes().startswith(prefix))

    def test_durable_answer_beyond_checkpoint_recovers_without_regeneration(self):
        manifest = self.pause()
        original = (self.directory / "answers.jsonl").read_bytes()
        for name in runner.JOURNALS:
            manifest["evidence_checkpoint"][name] = {"records": 0, "sha256": runner.digest(b"")}
        manifest.update(status="interrupted", calls_completed=0, generations_saved=0)
        runner.atomic_json(self.directory / "run-manifest.json", manifest)
        self.client.stop_after = 2
        self.assertEqual(self.invoke("--resume"), 2, self.error)
        self.assertEqual(len(self.client.calls), 2)
        self.assertEqual(len(self.records("answers.jsonl")), 2)
        self.assertTrue((self.directory / "answers.jsonl").read_bytes().startswith(original))

    def test_raw_reply_beyond_checkpoint_recovers_without_regeneration(self):
        manifest = self.pause()
        original = (self.directory / "generations.jsonl").read_bytes()
        (self.directory / "answers.jsonl").write_bytes(b"")
        for name in runner.JOURNALS:
            manifest["evidence_checkpoint"][name] = {"records": 0, "sha256": runner.digest(b"")}
        manifest.update(status="interrupted", calls_completed=0, generations_saved=0)
        runner.atomic_json(self.directory / "run-manifest.json", manifest)
        self.client.stop_after = 2
        self.assertEqual(self.invoke("--resume"), 2, self.error)
        self.assertEqual(len(self.client.calls), 2)
        self.assertEqual(len(self.records("answers.jsonl")), 2)
        self.assertTrue((self.directory / "generations.jsonl").read_bytes().startswith(original))

    def test_transport_failure_requires_explicit_resume_and_records_unknown_cost(self):
        self.client.next_error = OllamaError("fixture timeout with unknown server work")
        self.assertEqual(self.invoke(), 1)
        self.assertEqual(len(self.client.calls), 1)
        self.assertTrue(self.manifest()["request_outcome_uncertain"])
        self.client.stop_after = 2
        self.assertEqual(self.invoke("--resume"), 2, self.error)
        self.assertEqual(len(self.client.calls), 2)
        history = self.manifest()["uncertain_request_history"]
        self.assertTrue(history[0]["explicit_resume"])
        self.assertIn("unknown", history[0]["cost"])

    def test_fatal_schema_response_is_durable_and_never_retried(self):
        self.client.next_response = response('{"explanation":"bad","expression":"x=2"}')
        self.assertEqual(self.invoke(), 1, self.error)
        self.assertEqual(self.manifest()["status"], "failed")
        self.assertEqual((self.manifest()["generations_saved"], self.manifest()["calls_completed"]), (1, 0))
        self.assertEqual(self.invoke("--resume"), 1)
        self.assertEqual(len(self.client.calls), 1)

    def test_missing_token_count_stops_without_synthetic_budget_or_retry(self):
        bad = response()
        bad.pop("prompt_eval_count")
        self.client.next_response = bad
        self.assertEqual(self.invoke(), 1, self.error)
        self.assertEqual((self.manifest()["generations_saved"], self.manifest()["calls_completed"]), (1, 0))
        self.assertEqual(self.invoke("--resume"), 1)
        self.assertEqual(len(self.client.calls), 1)

    def test_proven_output_cap_failure_is_counted_and_retained(self):
        self.client.next_response = response('{"explanation":"unfinished', capped=True)
        self.pause()
        answer = self.records("answers.jsonl")[0]
        self.assertFalse(answer["response"]["eligible"])
        self.assertEqual(protocol.token_cost(answer), 2124)
        self.assertEqual(len(self.client.calls), 1)

    def test_source_runtime_and_hardware_drift_reject_before_new_calls(self):
        self.pause()
        for field in ("digest", "version"):
            original = getattr(self.client, field)
            setattr(self.client, field, "changed")
            self.assertEqual(self.invoke("--resume"), 1)
            setattr(self.client, field, original)
        with patch.object(runner, "hardware_identity", return_value={"fixture": "different-machine"}):
            self.assertEqual(self.invoke("--resume"), 1)
        self.reference_file.write_bytes(b"changed identity bytes")
        self.assertEqual(self.invoke("--resume"), 1)
        self.assertEqual(len(self.client.calls), 1)

    def test_canonical_request_tamper_rejected_even_after_checkpoint_rehash(self):
        manifest = self.pause(101)
        records = self.records()
        records[-1]["messages"][1]["content"] += " leaked unrelated branch state"
        (self.directory / "generations.jsonl").write_text(
            "".join(json.dumps(row) + "\n" for row in records), encoding="utf-8", newline="\n")
        runner.checkpoint(self.directory, manifest)
        self.assertEqual(self.invoke("--resume"), 1)
        self.assertEqual(len(self.client.calls), 101)

    def test_broken_journal_is_rejected_before_client_construction(self):
        self.pause()
        path = self.directory / "generations.jsonl"
        path.write_bytes(path.read_bytes()[:-3])
        with patch.object(runner, "PilotClient", side_effect=AssertionError("damaged evidence must not dispatch")):
            self.assertEqual(self.invoke("--resume"), 1)
        self.assertEqual(len(self.client.calls), 1)

    def test_dry_run_and_shared_inference_lock_cannot_dispatch(self):
        with patch.object(runner, "PilotClient", side_effect=AssertionError("dry-run cannot construct client")):
            self.assertEqual(self.invoke("--dry-run"), 0, self.error)
        self.assertFalse(self.directory.exists())
        with FileLock(runner.INFERENCE_LOCK):
            self.assertEqual(self.invoke(), 1)
        self.assertFalse(self.directory.exists())
        self.assertEqual(self.client.calls, [])


if __name__ == "__main__":
    unittest.main()
