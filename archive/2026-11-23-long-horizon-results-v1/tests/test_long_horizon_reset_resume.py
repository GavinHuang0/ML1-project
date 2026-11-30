"""One-use recovery controls, mocked transport only; no model inference."""

from contextlib import ExitStack, redirect_stdout
import copy
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from experiments.long_horizon_study import reset_resume as recovery
from experiments.long_horizon_study import runner, protocol


def resident(digest="fixed-digest", name="llama3.2:3b"):
    return {"models": [{"name": name, "digest": digest, "context_length": 16384}]}


class SelectedResetTests(unittest.TestCase):
    def setUp(self):
        self.plan = {"model_digest": "fixed-digest"}

    def test_empty_selected_model_unload_has_no_prompt_or_generation_options(self):
        client = Mock()
        client.residency.side_effect = [resident(), {"models": []}]
        raw = {"model": "llama3.2:3b", "done": True, "response": "", "eval_count": 0}
        client._request.return_value = raw
        result = recovery.reset_selected(client, self.plan)
        client._request.assert_called_once_with("/api/generate", {
            "model": "llama3.2:3b", "stream": False, "keep_alive": 0})
        self.assertEqual(result["action"], "selected_model_unloaded")
        self.assertTrue(result["request_sent"])
        self.assertEqual(result["raw"], raw)
        self.assertGreaterEqual(result["elapsed_seconds"], 0)
        self.assertIn("outside warm policy time", result["cost_scope"])

    def test_already_unloaded_never_sends_a_reset_request(self):
        client = Mock()
        client.residency.return_value = {"models": []}
        result = recovery.reset_selected(client, self.plan)
        client._request.assert_not_called()
        self.assertFalse(result["request_sent"])
        self.assertEqual(result["action"], "already_unloaded")
        self.assertIn("does not assign zero cost", result["note"])

    def test_other_name_or_digest_refused_before_unload(self):
        for state in (resident("other-digest"), resident(name="other:3b"),
                      {"models": [*resident()["models"], {"name": "other:3b", "digest": "other"}]}):
            with self.subTest(state=state):
                client = Mock()
                client.residency.return_value = state
                with self.assertRaisesRegex(ValueError, "Another resident model"):
                    recovery.reset_selected(client, self.plan)
                client._request.assert_not_called()

    def test_invalid_residency_metadata_refused(self):
        client = Mock()
        client.residency.return_value = {"models": None}
        with self.assertRaisesRegex(ValueError, "Invalid model-residency"):
            recovery.reset_selected(client, self.plan)
        client._request.assert_not_called()

    def test_unload_must_return_no_content_or_tokens(self):
        for raw in ({"done": True, "response": "Unexpected answer"},
                    {"done": True, "response": "", "eval_count": 1},
                    {"done": False, "response": ""},
                    {"done": True, "message": {"content": "Unexpected answer"}}):
            with self.subTest(raw=raw):
                client = Mock()
                client.residency.return_value = resident()
                client._request.return_value = raw
                with self.assertRaisesRegex(ValueError, "unexpected generated content"):
                    recovery.reset_selected(client, self.plan)
                self.assertEqual(client._request.call_count, 1)

    def test_selected_model_must_be_gone_after_reset(self):
        client = Mock()
        client.residency.side_effect = [resident(), resident()]
        client._request.return_value = {"done": True, "response": ""}
        with self.assertRaisesRegex(ValueError, "still resident"):
            recovery.reset_selected(client, self.plan)
        self.assertEqual(client._request.call_count, 1)


class OneUseResumeTests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.base = Path(self.stack.enter_context(tempfile.TemporaryDirectory())).resolve()
        self.directory = self.base / "results/long-horizon-study/windows-v1"
        self.directory.mkdir(parents=True)
        self.recovery_root = self.base / "recovery"
        self.recovery_root.mkdir()
        self.receipt_path = self.recovery_root / "recovery.json"
        self.config = {"source_run": "results/long-horizon-study/windows-v1", "saved_calls": 18108}
        self.plan = {"model_digest": "fixed-digest", "ollama_version": "0.40.17"}
        self.manifest = {"status": "failed", "calls_completed": 18108, "error": recovery.ERROR_TEXT,
                         "segments": [{"started_at": "original", "status": "failed", "calls_after": 18108}]}
        runner.atomic_json(self.directory / "run-manifest.json", self.manifest)
        self.prefixes = {"generations.jsonl": b"saved raw replies stay unchanged\n",
                         "answers.jsonl": b"saved evaluated replies stay unchanged\n"}
        for name, data in self.prefixes.items():
            (self.directory / name).write_bytes(data)
        self.sources = {"fixture.py": "source-hash"}
        self.receipt = {"recovery_id": recovery.RECOVERY_ID, "amendment": self.config,
                        "recovery_source_sha256": self.sources, "status": "prepared"}
        runner.atomic_json(self.receipt_path, self.receipt)
        for name, value in (("ROOT", self.base), ("RECOVERY_ROOT", self.recovery_root), ("RECEIPT", self.receipt_path)):
            self.stack.enter_context(patch.object(recovery, name, value))
        self.stack.enter_context(patch.object(recovery, "load_config", return_value=self.config))
        self.stack.enter_context(patch.object(recovery, "sources", return_value=self.sources))
        self.boundary = self.stack.enter_context(patch.object(recovery, "boundary_check",
            return_value=(self.directory, self.plan, self.manifest)))
        self.archive = self.stack.enter_context(patch.object(recovery, "archive_check"))
        self.stack.enter_context(patch.object(runner, "INFERENCE_LOCK", self.base / "inference.lock"))
        self.client = Mock()
        self.stack.enter_context(patch.object(runner, "StudyClient", return_value=self.client))
        self.runtime = self.stack.enter_context(patch.object(runner, "verify_runtime"))
        self.reset = self.stack.enter_context(patch.object(recovery, "reset_selected", return_value={
            "action": "selected_model_unloaded", "request_sent": True, "elapsed_seconds": .1}))

    def read_receipt(self):
        return json.loads(self.receipt_path.read_text(encoding="utf-8"))

    def assert_prefixes_unchanged(self):
        for name, before in self.prefixes.items():
            self.assertEqual((self.directory / name).read_bytes(), before)

    def test_original_engine_resume_invoked_exactly_once_and_second_reset_denied(self):
        def original(arguments):
            runner.atomic_json(self.directory / "run-manifest.json", {"status": "paused", "calls_completed": 18110,
                "uncertain_request_history": [{"cost": "unknown"}], "segments": [*self.manifest["segments"],
                    {"started_at": "resumed", "status": "paused", "calls_before": 18108, "calls_after": 18110}]})
            return 2
        with patch.object(runner, "main", side_effect=original) as engine_main, redirect_stdout(io.StringIO()):
            self.assertEqual(recovery.run(timeout=123), 2)
            engine_main.assert_called_once_with(["--output-dir", str(self.directory), "--resume", "--timeout", "123"])
            with self.assertRaisesRegex(ValueError, "already been used"):
                recovery.run(timeout=123)
            self.assertEqual(engine_main.call_count, 1)
        self.boundary.assert_called_once_with(self.config)
        self.archive.assert_called_once_with(self.config)
        self.runtime.assert_called_once_with(self.client, self.plan)
        self.reset.assert_called_once_with(self.client, self.plan)
        receipt = self.read_receipt()
        self.assertEqual(receipt["status"], "attempt_finished")
        self.assertEqual(receipt["original_runner_status"], "paused")
        self.assertEqual(receipt["saved_calls_after"], 18110)
        self.assertEqual(receipt["original_runner_exit_code"], 2)
        self.assertTrue(receipt["original_execution_segment_started"])
        self.assertFalse(receipt["same_position_repeat_abort"])
        self.assertEqual(receipt["unknown_request_history_entries"], 1)
        self.assert_prefixes_unchanged()

    def test_reset_exception_records_uncertainty_and_never_invokes_original_resume(self):
        self.reset.side_effect = RuntimeError("unload response lost")
        with patch.object(runner, "main") as engine_main:
            with self.assertRaisesRegex(RuntimeError, "unload response lost"):
                recovery.run()
            engine_main.assert_not_called()
        receipt = self.read_receipt()
        self.assertEqual(receipt["status"], "reset_failed_or_uncertain")
        self.assertIn("unload response lost", receipt["error"])
        self.assert_prefixes_unchanged()

    def test_receipt_source_tampering_stops_before_any_server_action(self):
        with patch.object(recovery, "sources", return_value={"fixture.py": "changed"}), \
                patch.object(runner, "main") as engine_main:
            with self.assertRaisesRegex(ValueError, "source binding differs"):
                recovery.run()
            engine_main.assert_not_called()
        self.reset.assert_not_called()
        self.runtime.assert_not_called()
        self.assertEqual(self.read_receipt()["status"], "prepared")

    def test_repeat_abort_is_retained_without_retry_loop(self):
        def abort(arguments):
            after = {**copy.deepcopy(self.manifest), "updated_at": "second-attempt",
                     "segments": [*self.manifest["segments"], {"started_at": "resumed", "finished_at": "now",
                         "status": "failed", "calls_before": 18108, "calls_after": 18108}],
                     "uncertain_request_history": [{"cost": "unknown"}]}
            runner.atomic_json(self.directory / "run-manifest.json", after)
            return 1
        with patch.object(runner, "main", side_effect=abort) as engine_main, redirect_stdout(io.StringIO()):
            self.assertEqual(recovery.run(), 1)
            self.assertEqual(engine_main.call_count, 1)
        self.assertTrue(self.read_receipt()["same_position_repeat_abort"])
        self.assertTrue(self.read_receipt()["original_execution_segment_started"])
        self.assertEqual(self.read_receipt()["original_runner_exit_code"], 1)
        self.assert_prefixes_unchanged()

    def test_original_preflight_rejection_is_not_misreported_as_a_second_repeat_abort(self):
        with patch.object(runner, "main", return_value=1) as engine_main, redirect_stdout(io.StringIO()):
            self.assertEqual(recovery.run(), 1)
            engine_main.assert_called_once()
        receipt = self.read_receipt()
        self.assertFalse(receipt["original_execution_segment_started"])
        self.assertFalse(receipt["same_position_repeat_abort"])
        self.assertEqual(receipt["original_runner_exit_code"], 1)
        self.assert_prefixes_unchanged()

    def test_recovery_does_not_edit_original_protocol_runner_or_scorer(self):
        members = [Path(runner.__file__), Path(protocol.__file__), Path(protocol.evaluate_call.__code__.co_filename)]
        before = {str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in members}
        with patch.object(runner, "main", return_value=1), redirect_stdout(io.StringIO()):
            recovery.run()
        self.assertEqual(before, {str(path): hashlib.sha256(path.read_bytes()).hexdigest() for path in members})
        self.assert_prefixes_unchanged()


if __name__ == "__main__":
    unittest.main()
