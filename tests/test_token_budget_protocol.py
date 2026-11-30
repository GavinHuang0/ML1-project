"""Offline budget allocation, information-flow and unchanged-scoring checks."""

from collections import Counter
import copy
import json
import tempfile
from pathlib import Path
import unittest

from calculator_protocol import SYSTEM
from local_llm import OllamaError
from run_format_followup import STRICT_SCHEMA, SchemaViolation
from experiments.token_budget_pilot import protocol as p


def raw_response(expression="1", prompt=900, output=100, content=None, **changes):
    return {"model": "llama3.2:3b", "done": True, "done_reason": "stop",
            "prompt_eval_count": prompt, "eval_count": output,
            "message": {"role": "assistant", "content": content if content is not None else
                        json.dumps({"explanation": "Construct the expression.", "expression": expression})},
            **changes}


def append_answer(plan, answers, raw=None):
    call = p.next_call(plan, answers)
    if call is None:
        raise AssertionError("No remaining call")
    task = next(task for task in plan["tasks_snapshot"] if task["id"] == call["question_id"])
    answer = p.evaluate_call(call, raw or raw_response(), task)
    answer["elapsed_seconds"] = .01
    answers.append(answer)
    return call


def shared_initials(plan):
    answers = []
    for _ in range(len(plan["tasks_snapshot"]) * p.NUM_AGENTS):
        append_answer(plan, answers, raw_response(prompt=200, output=100))
    return answers


class TokenBudgetProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = p.load_plan()

    def test_fixed_profile_cost_anchor_and_development_scope(self):
        plan = self.plan
        self.assertEqual(plan["configuration_snapshot"], p.EXPECTED_CONFIG)
        self.assertEqual((plan["cohort"]["questions"], plan["cohort"]["structural_groups"]), (20, 12))
        self.assertFalse(plan["cohort"]["validation_test_inference"])
        self.assertEqual(Counter(task["family"] for task in plan["tasks_snapshot"]), {name: 5 for name in p.FAMILIES})
        self.assertEqual({task["split"] for task in plan["tasks_snapshot"]}, {"development"})
        self.assertEqual((plan["minimum_calls"], plan["max_new_calls"]), (400, 4900))
        self.assertEqual(plan["protocol_snapshot"]["initial_system"], SYSTEM)
        self.assertEqual(plan["protocol_snapshot"]["strict_schema"], STRICT_SCHEMA)
        self.assertEqual(plan["protocol_snapshot"]["cost_anchor"]["saved_development_communication_R1_tokens_per_question"], 5425.15)

    def test_changed_config_or_plan_is_rejected(self):
        changed = copy.deepcopy(p.EXPECTED_CONFIG)
        changed["protocol"]["additional_token_floor"] = 7000
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "config.json"
            path.write_text(json.dumps(changed), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Configuration differs"):
                p.load_plan(path)
        changed_plan = copy.deepcopy(self.plan)
        changed_plan["protocol_snapshot"]["max_tokens"] = 2048
        with self.assertRaises(ValueError):
            p.next_call(changed_plan, [])

    def test_raw_actual_token_counts_are_mandatory_including_failed_outputs(self):
        self.assertEqual(p.token_cost(raw_response(prompt=800, output=250)), 1050)
        self.assertEqual(p.token_cost({"raw": raw_response(prompt=800, output=250)}), 1050)
        self.assertEqual(p.token_cost(raw_response(prompt=1, output=0)), 1)
        for change in ({"prompt_eval_count": None}, {"prompt_eval_count": 0},
                       {"prompt_eval_count": True}, {"eval_count": -1},
                       {"eval_count": 1025}, {"eval_count": 1.0},
                       {"prompt_eval_count": 16000, "eval_count": 384}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                p.token_cost({**raw_response(), **change})

    def test_all_shared_initials_precede_any_branch_and_match_selected_format(self):
        answers = shared_initials(self.plan)
        self.assertEqual(len(answers), 100)
        self.assertEqual({(row["arm"], row["round"]) for row in answers}, {(p.SHARED_ARM, 0)})
        self.assertEqual(len({row["seed"] for row in answers}), 100)
        for row in answers:
            task = next(task for task in self.plan["tasks_snapshot"] if task["id"] == row["question_id"])
            self.assertEqual(row["messages"], [{"role": "system", "content": SYSTEM},
                                               {"role": "user", "content": task["prompt"]}])
            self.assertEqual(row["format"], STRICT_SCHEMA)
        self.assertEqual(p.next_call(self.plan, answers)["round"], 1)

    def test_first_panels_set_common_target_using_costs_only(self):
        answers = shared_initials(self.plan)
        task = self.plan["tasks_snapshot"][0]
        costs = {"communication": 1400, "self_revision": 600, "independent": 300}
        for position in range(15):
            call = p.next_call(self.plan, answers)
            self.assertEqual(call["round"], 1)
            self.assertEqual(call["budget_stage"], "mandatory_first_panel")
            self.assertIsNone(call["token_target"])
            append_answer(self.plan, answers, raw_response(prompt=costs[call["arm"]] - 100))
            qrows = [row for row in answers if row["question_id"] == task["id"]]
            self.assertEqual(p.branch_target(self.plan, qrows), 7000 if position == 14 else None)
        qrows = [row for row in answers if row["question_id"] == task["id"]]
        bad_results = copy.deepcopy(qrows)
        for row in bad_results:
            row["response"]["eligible"] = False
            row["response"]["computed_fraction"] = "999"
            row["correct"] = False
        self.assertEqual(p.branch_target(self.plan, bad_results), 7000)
        self.assertEqual(p.next_call(self.plan, answers)["token_target"], 7000)
        # Communication reached the shared target in its mandatory panel and
        # must not receive another call merely to complete someone else's work.
        self.assertNotEqual(p.next_call(self.plan, answers)["arm"], "communication")

    def test_matched_first_panel_seeds_and_no_private_or_cross_branch_leakage(self):
        answers = shared_initials(self.plan)
        for row in answers:
            row["correct"] = "DO_NOT_FORWARD"
            row["response"]["private_fault"] = "DO_NOT_FORWARD"
        calls = []
        for _ in range(15):
            call = p.next_call(self.plan, answers)
            calls.append(call)
            self.assertNotIn("DO_NOT_FORWARD", json.dumps(call["messages"]))
            if call["arm"] == "independent":
                self.assertEqual(call["messages"][0]["content"], SYSTEM)
                self.assertEqual(call["messages"][1]["content"], self.plan["tasks_snapshot"][0]["prompt"])
                self.assertEqual(call["peer_ids"], [])
            else:
                payload = json.loads(call["messages"][1]["content"])
                self.assertEqual(payload["previous_round"], 0)
                self.assertEqual(set(payload["self_previous"]), set(p.PROTOCOL["shared_fields"]))
                if call["arm"] == "communication":
                    self.assertEqual(len(payload["peers"]), 4)
                    self.assertEqual(set(call["peer_ids"]), set(range(5)) - {call["agent_id"]})
                else:
                    self.assertNotIn("peers", payload)
            append_answer(self.plan, answers)
        for agent in range(5):
            matching = [row for row in calls if row["agent_id"] == agent]
            self.assertEqual(len(matching), 3)
            self.assertEqual(len({row["seed"] for row in matching}), 1)
        # All three arms finish five responses before the first round-two call.
        next_call = p.next_call(self.plan, answers)
        self.assertEqual((next_call["round"], next_call["agent_id"]), (2, 0))
        if next_call["arm"] != "independent":
            payload = json.loads(next_call["messages"][1]["content"])
            self.assertEqual(payload["previous_round"], 1)

    def test_crossing_reply_retained_charged_and_following_question_starts(self):
        answers = shared_initials(self.plan)
        qid = self.plan["tasks_snapshot"][0]["id"]
        costs = {"communication": 1400, "self_revision": 600, "independent": 300}
        while True:
            call = p.next_call(self.plan, answers)
            if call["question_id"] != qid:
                break
            append_answer(self.plan, answers, raw_response(prompt=costs[call["arm"]] - 100))
        qrows = [row for row in answers if row["question_id"] == qid]
        target = p.branch_target(self.plan, qrows)
        self.assertEqual(target, 7000)
        counts = {arm: len([row for row in qrows if row["arm"] == arm]) for arm in p.ARMS}
        self.assertEqual(counts, {"communication": 5, "self_revision": 12, "independent": 24})
        for arm in p.ARMS:
            branch = [row for row in qrows if row["arm"] == arm]
            spent = sum(p.token_cost(row) for row in branch)
            self.assertGreaterEqual(spent, target)
            self.assertLess(spent - p.token_cost(branch[-1]), target)
        self.assertEqual(p.next_call(self.plan, answers), p.next_call(copy.deepcopy(self.plan), copy.deepcopy(answers)))

    def test_safety_bound_does_not_label_underfilled_branch_complete(self):
        answers = shared_initials(self.plan)
        qid = self.plan["tasks_snapshot"][0]["id"]
        for n in range(p.MAX_CALLS_PER_ARM):
            for arm in p.ARMS:
                answers.append({"question_id": qid, "arm": arm, "round": 1 + n // 5,
                                "agent_id": n % 5, "raw": raw_response(prompt=1, output=0)})
        with self.assertRaisesRegex(ValueError, "Safety bound.*incomplete"):
            p.next_call(self.plan, answers)

    def test_exact_calculator_and_probability_scoring_unchanged(self):
        call = p.next_call(self.plan, [])
        task = self.plan["tasks_snapshot"][0]
        result = p.evaluate_call(call, raw_response("(4/7)*(3/6)"), task)
        self.assertEqual(result["response"]["computed_fraction"], "2/7")
        self.assertTrue(result["response"]["eligible"])
        out_of_range = p.evaluate_call(call, raw_response("2"), task)
        self.assertFalse(out_of_range["response"]["eligible"])
        self.assertEqual(out_of_range["response"]["status"], "probability_out_of_range")

    def test_proven_cap_failure_ineligible_costed_once_other_schema_errors_fatal(self):
        call = p.next_call(self.plan, [])
        task = self.plan["tasks_snapshot"][0]
        capped = raw_response(content='{"explanation":"unfinished', output=1024, done_reason="length")
        result = p.evaluate_call(call, capped, task)
        self.assertTrue(result["output_truncation_failure"])
        self.assertFalse(result["response"]["eligible"])
        self.assertEqual(p.token_cost(result), 1924)
        for invalid in (raw_response(content='{"expression":"1"}'),
                        raw_response(content='{"explanation":"unfinished'),
                        raw_response(content='{"expression":"1"}', output=1024, done_reason="length")):
            with self.assertRaises(SchemaViolation):
                p.evaluate_call(call, invalid, task)
        with self.assertRaises(OllamaError):
            p.evaluate_call(call, raw_response(done=False), task)


if __name__ == "__main__":
    unittest.main()
