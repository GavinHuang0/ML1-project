"""Durability and admission tests using only a 340-call synthetic Ollama client."""

from contextlib import ExitStack, redirect_stderr, redirect_stdout
import copy
from fractions import Fraction
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from experiments.long_horizon_study import runner, protocol
from local_llm import OllamaError

ACTUAL_STUDY_CLIENT = runner.StudyClient


def reply():
    return {"model": "llama3.2:3b", "done": True, "done_reason": "stop",
            "message": {"role": "assistant", "content": json.dumps({
                "explanation": "Use the original values.", "expression": "1/2"})},
            "prompt_eval_count": 100, "eval_count": 20, "load_duration": 1000}


class FixtureClient:
    def __init__(self, directory, plan):
        self.directory, self.plan = directory, plan
        self.calls, self.preloads, self.residencies = [], 0, 0
        self.stop_after = None
        self.next_error = None
        self.residency_hook = None
        self.digest, self.version = plan["model_digest"], plan["ollama_version"]
        self.selection_observed = False

    def health(self):
        return {"version": self.version, "models": [{"name": "llama3.2:3b", "digest": self.digest}]}

    def preload(self):
        self.preloads += 1
        return {"model": "llama3.2:3b", "done": True, "response": "", "load_duration": 1000}

    def residency(self):
        self.residencies += 1
        if self.residency_hook is not None:
            hook, self.residency_hook = self.residency_hook, None
            hook()
        return {"models": [{"name": "llama3.2:3b", "digest": self.digest, "context_length": 16384}]}

    def chat(self, call):
        self.calls.append(copy.deepcopy(call))
        if call["split"] == "confirmation":
            selection = (self.directory / "selection.json").read_bytes()
            manifest = json.loads((self.directory / "run-manifest.json").read_text())
            if manifest["selection_sha256"] != runner.digest(selection):
                raise AssertionError("Confirmation dispatched without the durable selection binding")
            if manifest["selection_locked_before_call_index"] != self.plan["validation_calls"]:
                raise AssertionError("Selection was not locked before the first confirmation request")
            self.selection_observed = True
        if self.next_error is not None:
            error, self.next_error = self.next_error, None
            raise error
        if len(self.calls) == self.stop_after:
            (self.directory / ".pause-request").touch()
        return reply()


class LongHorizonRunnerTests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.base = Path(self.stack.enter_context(tempfile.TemporaryDirectory())).resolve()
        self.output_root = self.base / "long-horizon"
        self.directory = self.output_root / "fixture-v1"
        self.source = self.base / "source.txt"
        self.source.write_bytes(b"frozen test input\n")
        tasks = [{"id": "fixture-" + phase, "family": "units", "group_id": "group-" + phase,
                  "split": phase, "prompt": "Return the fraction one half.",
                  "gold_fraction": "1/2", "probability": False} for phase in protocol.PHASES]
        calls = protocol.positions(tasks)
        self.plan = {"study_id": protocol.STUDY_ID, "tasks_snapshot": tasks,
            "protocol_snapshot": copy.deepcopy(protocol.PROTOCOL), "call_positions": calls,
            "planned_calls": len(calls), "validation_calls": 170, "confirmation_calls": 170,
            "model_digest": "fixture-digest", "ollama_version": "0.40.17", "hardware_snapshot": {"fixture": True},
            "source_sha256": {str(self.source): runner.digest(self.source.read_bytes())}}
        self.client = FixtureClient(self.directory, self.plan)
        self.stack.enter_context(patch.object(runner, "OUTPUT_ROOT", self.output_root))
        self.stack.enter_context(patch.object(runner, "INFERENCE_LOCK", self.base / "inference.lock"))
        self.stack.enter_context(patch.object(runner, "load_plan", side_effect=lambda: copy.deepcopy(self.plan)))
        self.stack.enter_context(patch.object(runner, "hardware_identity", return_value={"fixture": True}))
        self.stack.enter_context(patch.object(runner, "StudyClient", return_value=self.client))
        self.selection_calls = 0
        def select(manifest, answers):
            self.selection_calls += 1
            self.assertEqual(len(answers), 170)
            self.assertTrue(all(row["split"] == "validation" for row in answers))
            return {"schema_version": 1, "role": "synthetic_runner_selection", "validation_calls": 170, "policies": []}
        self.stack.enter_context(patch.object(runner.analysis, "select_policies", side_effect=select))
        self.report_calls = 0
        def reports(manifest, answers, warmups):
            self.report_calls += 1
            self.assertEqual(len(answers), 340)
            self.assertEqual(manifest["selection_snapshot"]["validation_calls"], 170)
            return {"summary.json": runner.json_bytes({"calls": len(answers), "warmups": len(warmups),
                        "primary_round": 8, "primary_voter": "current_round"}),
                    "comparisons.csv": b"fixture,only\n", "per_question.csv": b"fixture,only\n"}
        self.stack.enter_context(patch.object(runner.analysis, "report_bytes", side_effect=reports))

    def invoke(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = runner.main(["--output-dir", str(self.directory), *args])
        self.output, self.error = out.getvalue(), err.getvalue()
        return code

    def manifest(self):
        return json.loads((self.directory / "run-manifest.json").read_text())

    def records(self, name):
        return [json.loads(line) for line in (self.directory / name).read_text().splitlines()]

    def pause(self):
        self.client.stop_after = 1
        self.assertEqual(self.invoke(), 2, self.error)
        self.assertEqual(self.manifest()["calls_completed"], 1)

    def test_dry_run_has_no_client_service_or_files(self):
        with patch.object(runner, "StudyClient", side_effect=AssertionError("No client in dry run")):
            self.assertEqual(self.invoke("--dry-run"), 0, self.error)
        self.assertFalse(self.directory.exists())
        self.assertEqual((len(self.client.calls), self.client.preloads, self.client.residencies), (0, 0, 0))

    def test_pause_resume_completes_depth_locks_selection_and_reproduces_offline(self):
        self.pause()
        prefix = (self.directory / "generations.jsonl").read_bytes()
        self.client.stop_after = None
        self.assertEqual(self.invoke("--resume"), 0, self.error)
        self.assertEqual(len(self.client.calls), 340)
        self.assertTrue(self.client.selection_observed)
        self.assertTrue((self.directory / "generations.jsonl").read_bytes().startswith(prefix))
        self.assertEqual(self.manifest()["status"], "complete")
        answers = self.records("answers.jsonl")
        self.assertEqual(sum(row["arm"] == "shared" for row in answers), 20)
        self.assertEqual(max(row["round"] for row in answers), 8)
        self.assertEqual(self.client.preloads, 5)  # First call, resumed block, then three block boundaries.
        self.assertTrue(all(not any(row["voting_seconds"].values()) for row in answers if row["agent_id"] != 4))
        with patch.object(runner, "StudyClient", side_effect=AssertionError("Audit must be offline")):
            audited = runner.analyze_run(self.directory)
        self.assertTrue(audited["aggregate_reproduced"])
        self.assertEqual(audited["model_calls"], 0)
        self.assertEqual(len(self.client.calls), 340)
        self.assertEqual(self.invoke("--resume"), 1)
        self.assertIn("already complete", self.error.lower())
        report = self.directory / "summary.json"
        report.write_bytes(report.read_bytes() + b" ")
        with self.assertRaisesRegex(ValueError, "report|Report"):
            runner.analyze_run(self.directory)

    def test_raw_reply_after_fsync_recovers_locally_without_repeating_it(self):
        append = runner.Journal.append
        def interrupted(writer, row):
            append(writer, row)
            if row.get("type") == "generation":
                raise KeyboardInterrupt
        with patch.object(runner.Journal, "append", new=interrupted):
            self.assertEqual(self.invoke(), 130, self.error)
        self.assertEqual((self.manifest()["generations_saved"], self.manifest()["calls_completed"]), (1, 0))
        self.client.stop_after = 2
        self.assertEqual(self.invoke("--resume"), 2, self.error)
        self.assertEqual(len(self.client.calls), 2)
        self.assertEqual(self.manifest()["calls_completed"], 2)
        self.assertTrue(self.records("answers.jsonl")[0]["evaluation_recovered"])
        self.assertEqual([row["call_index"] for row in self.records("generations.jsonl")], [0, 1])

    def test_selection_fsync_crash_window_recovers_only_before_confirmation(self):
        self.client.stop_after = 170
        self.assertEqual(self.invoke(), 2, self.error)
        self.assertFalse((self.directory / "selection.json").exists())
        data = runner.selection_bytes(self.plan, self.records("answers.jsonl"))
        (self.directory / "selection.json").write_bytes(data)
        self.assertNotIn("selection_sha256", self.manifest())
        self.client.stop_after = 171
        self.assertEqual(self.invoke("--resume"), 2, self.error)
        self.assertEqual(self.manifest()["calls_completed"], 171)
        self.assertEqual(self.manifest()["selection_sha256"], runner.digest(data))
        self.assertIn("recovery", " ".join(self.manifest()))
        # A missing lock after any confirmation exposure cannot be reconciled
        # by reproducing the same selection from validation again.
        manifest = self.manifest()
        manifest.pop("selection_sha256")
        runner.atomic_json(self.directory / "run-manifest.json", manifest)
        self.assertEqual(self.invoke("--resume"), 1)
        self.assertEqual(len(self.client.calls), 171)

    def test_uncertain_timeout_needs_explicit_resume_and_preserves_unknown_cost(self):
        self.client.next_error = OllamaError("mocked request timeout")
        self.assertEqual(self.invoke(), 1, self.error)
        self.assertTrue(self.manifest()["request_outcome_uncertain"])
        self.assertEqual(len(self.client.calls), 1)
        self.assertEqual(self.invoke(), 1)
        self.assertEqual(len(self.client.calls), 1)
        self.client.stop_after = 2
        self.assertEqual(self.invoke("--resume"), 2, self.error)
        history = self.manifest()["uncertain_request_history"]
        self.assertEqual(len(history), 1)
        self.assertIn("unknown", history[0]["cost"])
        self.assertEqual(self.manifest()["calls_completed"], 1)

    def test_source_verified_after_residency_and_before_any_chat(self):
        self.client.residency_hook = lambda: self.source.write_bytes(b"changed after admission\n")
        self.assertEqual(self.invoke(), 1, self.error)
        self.assertEqual(len(self.client.calls), 0)
        self.assertIn("source", self.error.lower())
        self.assertEqual(len(self.records("warmups.jsonl")), 1)

    def test_frozen_source_or_plan_tamper_prevents_resume_dispatch(self):
        self.pause()
        self.source.write_bytes(b"changed frozen source\n")
        self.assertEqual(self.invoke("--resume"), 1)
        self.assertEqual(len(self.client.calls), 1)
        self.source.write_bytes(b"frozen test input\n")
        plan = self.directory / "plan.json"
        plan.write_bytes(plan.read_bytes() + b" ")
        self.assertEqual(self.invoke("--resume"), 1)
        self.assertEqual(len(self.client.calls), 1)

    def test_saved_answer_or_warm_session_tamper_is_rejected(self):
        self.pause()
        path = self.directory / "answers.jsonl"
        rows = self.records("answers.jsonl")
        rows[0]["response"]["expression"] = "9"
        path.write_text(json.dumps(rows[0]) + "\n")
        self.assertEqual(self.invoke("--resume"), 1)
        self.assertEqual(len(self.client.calls), 1)

    def test_transport_parameters_and_reference_blind_voter(self):
        client = object.__new__(ACTUAL_STUDY_CLIENT)
        call = protocol.build_call(self.plan, 0, [])
        with patch.object(client, "_request", return_value={}) as request:
            client.preload()
            client.residency()
            client.chat(call)
        preload, residency, chat = request.call_args_list
        self.assertEqual(preload.args[0], "/api/generate")
        self.assertEqual(preload.args[1]["keep_alive"], "30m")
        self.assertEqual(preload.args[1]["options"]["num_ctx"], 16384)
        self.assertEqual(residency.args[0], "/api/ps")
        self.assertEqual(chat.args[0], "/api/chat")
        self.assertEqual(chat.args[1]["keep_alive"], "30m")
        self.assertEqual(chat.args[1]["options"]["num_ctx"], 16384)
        self.assertEqual(call["format"], protocol.STRICT_SCHEMA)
        self.assertEqual(call["seed"], self.plan["call_positions"][0]["seed"])
        generation = {**call, "raw": reply()}
        task = self.plan["tasks_snapshot"][0]
        scored = protocol.evaluate_call(generation, generation["raw"], task)
        self.assertEqual(runner.vote_without_reference({**task, "gold_fraction": "999"}, [scored]), Fraction(1, 2))


if __name__ == "__main__":
    unittest.main()
