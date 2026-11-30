"""Unicode transport recovery checks; no model inference is permitted."""

from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import Mock, patch

from experiments.fresh_structure_study import panel_runner, protocol
from experiments.fresh_structure_study import unicode_continuation as continuation


class SurrogateEscapingTests(unittest.TestCase):
    def test_valid_unicode_and_existing_literal_escapes_remain_exact(self):
        text = "ASCII, café, Δ, 中文, 😀, literal \\udede, and a newline\n"
        self.assertEqual(continuation.escape_surrogates(text), text)
        self.assertEqual(continuation.escape_surrogates(text).encode("utf-8"), text.encode("utf-8"))

    def test_only_surrogate_code_units_are_escaped(self):
        text = "a\ud800b\udede\udfffc café Δ 😀"
        self.assertEqual(continuation.escape_surrogates(text),
                         "a\\ud800b\\udede\\udfffc café Δ 😀")
        self.assertEqual(continuation.escape_surrogates("\ud83d\ude00"), "\\ud83d\\ude00")

    def test_json_transport_preserves_original_decoded_response_fields(self):
        response = {"explanation": "Q = mc\udedelta T, with café and Δ.", "expression": "3*(70-25)"}
        payload = {"original_question": "Find the temperature.", "self_previous": response}
        malformed_text = json.dumps(payload, ensure_ascii=False)
        with self.assertRaises(UnicodeEncodeError):
            malformed_text.encode("utf-8")
        transport = continuation.escape_surrogates(malformed_text)
        transport.encode("utf-8")
        self.assertEqual(json.loads(transport), payload)
        self.assertIn("café and Δ", transport)
        self.assertIn("\\udede", transport)


class ScopedAdapterTests(unittest.TestCase):
    def test_guard_receives_escaped_messages_and_returns_original_result(self):
        messages = [{"role": "system", "content": "Valid Δ and 😀"},
                    {"role": "user", "content": '{"explanation": "mc\udedelta T"}'}]
        original_system = messages[0]["content"]
        guard = Mock(return_value=123)
        with patch.object(protocol, "context_budget", guard), \
                patch.object(continuation, "verify_state"):
            with continuation.engine_adapter(Path("fixture"), {}):
                self.assertEqual(protocol.context_budget(messages), 123)
                self.assertIsNot(protocol.context_budget, guard)
            self.assertIs(protocol.context_budget, guard)
        guard.assert_called_once_with(messages)
        self.assertEqual(messages[0]["content"], original_system)
        self.assertEqual(json.loads(messages[1]["content"])["explanation"], "mc\udedelta T")
        for message in messages:
            message["content"].encode("utf-8")

    def test_original_context_limit_still_rejects_and_functions_restore_after_error(self):
        original_guard, original_sources = protocol.context_budget, panel_runner.verify_sources
        with patch.object(continuation, "verify_state"):
            with self.assertRaisesRegex(ValueError, "context admission"):
                with continuation.engine_adapter(Path("fixture"), {}):
                    protocol.context_budget([{"role": "user", "content": "x" * 16000 + "\udede"}])
        self.assertIs(protocol.context_budget, original_guard)
        self.assertIs(panel_runner.verify_sources, original_sources)

    def test_frozen_and_recovery_source_checks_both_run(self):
        output, sidecar, manifest = Path("fixture"), {"fixture": True}, {"source_sha256": {}}
        with patch.object(panel_runner, "verify_sources") as original_sources, \
                patch.object(continuation, "verify_state") as verify_state:
            with continuation.engine_adapter(output, sidecar):
                panel_runner.verify_sources(manifest)
            original_sources.assert_called_once_with(manifest)
            verify_state.assert_called_once_with(output, sidecar)
            self.assertIs(panel_runner.verify_sources, original_sources)

    def test_recovery_integrity_rejection_propagates(self):
        with patch.object(panel_runner, "verify_sources") as original_sources, \
                patch.object(continuation, "verify_state", side_effect=ValueError("recovery changed")):
            with continuation.engine_adapter(Path("fixture"), {}):
                with self.assertRaisesRegex(ValueError, "recovery changed"):
                    panel_runner.verify_sources({"source_sha256": {}})
            original_sources.assert_called_once()


class SavedFailureRegressionTests(unittest.TestCase):
    def saved_directory(self):
        directory = continuation.ROOT / "results/fresh-structure-study/windows-v1/panel-02"
        path = directory / "answers.jsonl"
        if not path.exists():
            self.skipTest("The saved failed panel is unavailable")
        if len(path.read_bytes().splitlines()) != 3175:
            self.skipTest("This regression fixture requires the immutable 3175-call prefix")
        return directory

    def test_next_unsent_call_builds_without_changing_saved_answers_or_seed(self):
        directory = self.saved_directory()
        path = directory / "answers.jsonl"
        answers = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        before = json.dumps(answers, sort_keys=True)
        plan = panel_runner.load_plan("panel-02")
        with self.assertRaises(UnicodeEncodeError):
            protocol.next_call(plan, answers)
        with patch.object(continuation, "verify_state"), \
                patch.object(panel_runner, "PilotClient", side_effect=AssertionError("No inference allowed")):
            with continuation.engine_adapter(Path("fixture"), {}):
                call = protocol.next_call(plan, answers)
        self.assertEqual(call["call_index"], 3175)
        self.assertEqual(call["question_id"], "fresh-v1-units-09-02")
        self.assertIn(call["arm"], ("communication", "self_revision"))
        self.assertEqual(call["seed"], protocol.generation_seed(
            "panel-02", call["question_id"], call["round"], call["agent_id"]))
        for message in call["messages"]:
            message["content"].encode("utf-8")
        payload = json.loads(call["messages"][-1]["content"])
        snapshots = [payload["self_previous"], *payload.get("peers", [])]
        self.assertTrue(any("\udede" in row["explanation"] for row in snapshots))
        self.assertEqual(json.dumps(answers, sort_keys=True), before)

    def test_one_mocked_reply_continues_exact_prefix_and_replays_canonically(self):
        parent = self.saved_directory()
        plan = panel_runner.load_plan("panel-02")
        prefixes = {name: (parent / name).read_bytes() for name in panel_runner.JOURNALS}
        with tempfile.TemporaryDirectory(prefix="fresh-unicode-test-") as temporary:
            output = Path(temporary)
            for name in (*panel_runner.JOURNALS, "run-manifest.json"):
                shutil.copyfile(parent / name, output / name)
            manifest = json.loads((output / "run-manifest.json").read_text(encoding="utf-8"))
            generations, _ = panel_runner.journal_records(output / "generations.jsonl")
            answers, _ = panel_runner.journal_records(output / "answers.jsonl")
            explanation = answers[388]["response"]["explanation"]
            client = Mock()
            client.chat.return_value = {
                "model": "llama3.2:3b", "done": True, "done_reason": "stop",
                "message": {"role": "assistant", "content": json.dumps({
                    "explanation": "Use the given values.", "expression": "1/2"})},
                "prompt_eval_count": 1100, "eval_count": 100,
            }
            pause = Mock()
            pause.requested.side_effect = lambda: client.chat.call_count > 0
            with patch.object(continuation, "verify_state"), \
                    patch.object(panel_runner, "verify_runtime"), \
                    patch.object(panel_runner, "PilotClient", side_effect=AssertionError("No inference allowed")), \
                    redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                with continuation.engine_adapter(output, {}):
                    expected = protocol.next_call(plan, answers)
                    code = panel_runner.execute(output, plan, client, manifest, generations, answers, pause)
                    checkpoint = json.loads((output / "run-manifest.json").read_text(encoding="utf-8"))
                    replay_generations, replay_answers = panel_runner.audit_resume(output, checkpoint, plan)
            self.assertEqual(code, 2)
            self.assertEqual(checkpoint["status"], "paused")
            self.assertEqual(client.chat.call_count, 1)
            args, kwargs = client.chat.call_args
            self.assertEqual(kwargs["seed"], expected["seed"])
            self.assertEqual(args[1], expected["messages"])
            for message in args[1]:
                message["content"].encode("utf-8")
            self.assertEqual((len(replay_generations), len(replay_answers)), (3176, 3176))
            self.assertEqual(replay_answers[388]["response"]["explanation"], explanation)
            self.assertEqual(replay_generations[-1]["call_index"], 3175)
            for name, prefix in prefixes.items():
                self.assertTrue((output / name).read_bytes().startswith(prefix))
                self.assertEqual((parent / name).read_bytes(), prefix)


class CompletedContinuationRecoveryTests(unittest.TestCase):
    def test_completed_run_repairs_report_offline_without_constructing_client(self):
        with tempfile.TemporaryDirectory(prefix="fresh-unicode-report-test-") as temporary:
            output = Path(temporary)
            (output / continuation.runner.MANIFEST).write_text('{"status": "complete"}', encoding="utf-8")
            (output / continuation.SIDECAR).write_text('{}', encoding="utf-8")
            with patch.object(continuation, "validate_output", return_value=output), \
                    patch.object(continuation, "verify_state") as verify_state, \
                    patch.object(continuation, "write_report") as write_report, \
                    patch.object(continuation.runner, "analyze_run", return_value={"status": "complete"}) as analyze, \
                    patch.object(continuation.runner, "main", side_effect=AssertionError("No runner dispatch allowed")), \
                    patch.object(panel_runner, "PilotClient", side_effect=AssertionError("No inference allowed")), \
                    redirect_stdout(io.StringIO()):
                self.assertEqual(continuation.run(output), 0)
            analyze.assert_called_once_with(output)
            write_report.assert_called_once_with(output, {})
            self.assertGreaterEqual(verify_state.call_count, 2)


if __name__ == "__main__":
    unittest.main()
