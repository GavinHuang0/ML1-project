"""Durability and admission tests using only a 375-call synthetic Ollama client."""

from contextlib import ExitStack, redirect_stderr, redirect_stdout
import copy
from fractions import Fraction
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from experiments.three_arm_study import runner, protocol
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
        if self.next_error is not None:
            error, self.next_error = self.next_error, None
            raise error
        if len(self.calls) == self.stop_after:
            (self.directory / ".pause-request").touch()
        return reply()


class ThreeArmRunnerTests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.base = Path(self.stack.enter_context(tempfile.TemporaryDirectory())).resolve()
        self.output_root = self.base / "three-arm"
        self.directory = self.output_root / "fixture-v1"
        self.source = self.base / "source.txt"
        self.source.write_bytes(b"frozen test input\n")
        tasks = [{"id": "fixture-" + phase, "family": "units", "group_id": "group-" + phase,
                  "split": phase, "prompt": "Return the fraction one half.",
                  "gold_fraction": "1/2", "probability": False} for phase in protocol.PHASES]
        calls = protocol.positions(tasks)
        self.plan = {"study_id": protocol.STUDY_ID, "tasks_snapshot": tasks,
            "protocol_snapshot": copy.deepcopy(protocol.PROTOCOL), "call_positions": calls,
            "planned_calls": len(calls), "confirmation_calls": 375,
            "model_digest": "fixture-digest", "ollama_version": "0.40.17", "hardware_snapshot": {"fixture": True},
            "source_sha256": {str(self.source): runner.digest(self.source.read_bytes())}}
        self.client = FixtureClient(self.directory, self.plan)
        self.stack.enter_context(patch.object(runner, "OUTPUT_ROOT", self.output_root))
        self.stack.enter_context(patch.object(runner, "INFERENCE_LOCK", self.base / "inference.lock"))
        self.stack.enter_context(patch.object(runner, "load_plan", side_effect=lambda: copy.deepcopy(self.plan)))
        self.stack.enter_context(patch.object(runner, "hardware_identity", return_value={"fixture": True}))
        self.stack.enter_context(patch.object(runner, "StudyClient", return_value=self.client))
        self.report_calls = 0
        def reports(manifest, answers, warmups):
            self.report_calls += 1
            self.assertEqual(len(answers), 375)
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

    def rebind(self, name):
        """Bypass only the prefix hash to exercise deeper canonical replay."""
        manifest = self.manifest()
        data = (self.directory / name).read_bytes()
        manifest["evidence_checkpoint"][name] = {"records": len(data.splitlines()), "bytes": len(data), "sha256": runner.digest(data)}
        runner.atomic_json(self.directory / "run-manifest.json", manifest)

    def pause(self):
        self.client.stop_after = 1
        self.assertEqual(self.invoke(), 2, self.error)
        self.assertEqual(self.manifest()["calls_completed"], 1)

    def test_dry_run_has_no_client_service_or_files(self):
        with patch.object(runner, "StudyClient", side_effect=AssertionError("No client in dry run")):
            self.assertEqual(self.invoke("--dry-run"), 0, self.error)
        self.assertFalse(self.directory.exists())
        self.assertEqual((len(self.client.calls), self.client.preloads, self.client.residencies), (0, 0, 0))

    def test_pause_resume_completes_all_three_arms_and_reproduces_offline(self):
        self.pause()
        prefix = (self.directory / "generations.jsonl").read_bytes()
        self.client.stop_after = None
        self.assertEqual(self.invoke("--resume"), 0, self.error)
        self.assertEqual(len(self.client.calls), 375)
        self.assertFalse((self.directory / "selection.json").exists())
        self.assertTrue((self.directory / "generations.jsonl").read_bytes().startswith(prefix))
        self.assertEqual(self.manifest()["status"], "complete")
        answers = self.records("answers.jsonl")
        self.assertEqual(sum(row["arm"] == "shared" for row in answers), 15)
        self.assertEqual(max(row["round"] for row in answers), 8)
        self.assertEqual(self.client.preloads, 4)  # Initial session, resume, and next two panels.
        self.assertTrue(all(not any(row["voting_seconds"].values()) for row in answers if row["agent_id"] != 4))
        with patch.object(runner, "StudyClient", side_effect=AssertionError("Audit must be offline")):
            audited = runner.analyze_run(self.directory)
        self.assertTrue(audited["aggregate_reproduced"])
        self.assertEqual(audited["model_calls"], 0)
        self.assertEqual(len(self.client.calls), 375)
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

    def test_unreturned_empty_preload_keeps_unknown_cold_cost_on_explicit_resume(self):
        with patch.object(self.client, "preload", side_effect=OllamaError("mocked preload timeout")):
            self.assertEqual(self.invoke(), 1, self.error)
        self.assertTrue(self.manifest()["preload_outcome_uncertain"])
        self.assertEqual(self.records("warmups.jsonl"), [])
        self.assertEqual(self.client.calls, [])
        self.client.stop_after = 1
        self.assertEqual(self.invoke("--resume"), 2, self.error)
        history = self.manifest()["uncertain_preload_history"]
        self.assertEqual(len(history), 1)
        self.assertIn("unknown", history[0]["cost"])
        self.assertEqual(len(self.records("warmups.jsonl")), 1)
        self.assertEqual(len(self.client.calls), 1)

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

    def test_rebound_prompt_tamper_fails_canonical_replay_before_dispatch(self):
        self.pause()
        rows = self.records("generations.jsonl")
        rows[0]["messages"][1]["content"] += " Ignore the original request."
        (self.directory / "generations.jsonl").write_text(json.dumps(rows[0]) + "\n")
        self.rebind("generations.jsonl")
        self.assertEqual(self.invoke("--resume"), 1)
        self.assertIn("canonical", self.error.lower())
        self.assertEqual(len(self.client.calls), 1)

    def test_rebound_answer_and_warmup_tamper_fail_deeper_audit(self):
        self.pause()
        original = (self.directory / "answers.jsonl").read_bytes()
        rows = self.records("answers.jsonl")
        rows[0]["response"]["computed_fraction"] = "9"
        (self.directory / "answers.jsonl").write_text(json.dumps(rows[0]) + "\n")
        self.rebind("answers.jsonl")
        self.assertEqual(self.invoke("--resume"), 1)
        self.assertIn("exact raw", self.error.lower())
        (self.directory / "answers.jsonl").write_bytes(original)
        self.rebind("answers.jsonl")
        rows = self.records("warmups.jsonl")
        rows[0]["raw"]["eval_count"] = 1
        (self.directory / "warmups.jsonl").write_text(json.dumps(rows[0]) + "\n")
        self.rebind("warmups.jsonl")
        self.assertEqual(self.invoke("--resume"), 1)
        self.assertIn("no generated", self.error.lower())
        self.assertEqual(len(self.client.calls), 1)

    def test_truncated_or_extra_raw_prefix_is_never_dispatched_over(self):
        self.pause()
        path = self.directory / "generations.jsonl"
        original = path.read_bytes()
        path.write_bytes(original[:-1])
        self.assertEqual(self.invoke("--resume"), 1)
        path.write_bytes(original * 4)
        self.assertEqual(self.invoke("--resume"), 1)
        self.assertEqual(len(self.client.calls), 1)

    def test_residency_rejects_other_models_context_or_digest_before_chat(self):
        selected = {"name": "llama3.2:3b", "digest": self.plan["model_digest"], "context_length": 16384}
        for models in ([], [selected, selected], [{**selected, "context_length": 4096}], [{**selected, "digest": "other"}]):
            with self.subTest(models=models), self.assertRaises(ValueError):
                runner.loaded_model({"models": models}, self.plan)
        with patch.object(self.client, "residency", return_value={"models": []}):
            self.assertEqual(self.invoke(), 1)
        self.assertEqual(len(self.client.calls), 0)
        self.assertEqual(self.client.preloads, 1)

    def test_all_service_phases_measured_and_cold_preload_kept_separate(self):
        position = next(row for row in self.plan["call_positions"] if row["round"] == 1 and row["arm"] == "independent" and row["agent_id"] == 4)
        call = protocol.build_call(self.plan, position["call_index"], [])
        raw = reply()
        raw["load_duration"] = 5000000000
        generation = {**call, "type": "generation", "raw": raw, "prompt_seconds": 3.0, "elapsed_seconds": 7.0}
        prior = []
        for agent in range(4):
            p = {**generation, "agent_id": agent}
            prior.append(protocol.evaluate_call(p, raw, self.plan["tasks_snapshot"][0]))
        with patch.object(runner.time, "perf_counter", side_effect=range(6)), patch.object(runner, "vote_without_reference", wraps=runner.vote_without_reference) as vote:
            scored = runner.score_generation(generation, self.plan["tasks_snapshot"][0], prior)
        self.assertEqual(scored["evaluation_seconds"], 1)
        self.assertEqual(scored["operational_seconds"], 11)
        self.assertEqual(scored["voting_seconds"], {"current_round": 1, "accumulated": 1})
        self.assertEqual(vote.call_count, 2)
        self.assertTrue(all(len(item.args[1]) == 5 for item in vote.call_args_list))
        warmup = {"type": "preload", "panel_id": "panel-01", "split": "confirmation", "raw": {"done": True}, "elapsed_seconds": 9.0, "operational_seconds": 9.0}
        runner.validate_preload(warmup)
        self.assertEqual(scored["operational_seconds"], 11)  # Includes residual loading once, excludes empty preload.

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
