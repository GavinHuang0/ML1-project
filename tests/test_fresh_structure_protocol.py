"""Fresh-template identities, unchanged token policy and pure model-free replay."""

from collections import Counter
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from experiments.fresh_structure_study import protocol as p
from experiments.token_budget_pilot import protocol as base
from run_format_followup import canonical

ROOT = Path(__file__).resolve().parents[1]


def raw(tokens=1200, expression="1/2", explanation="Use the given values."):
    return {"model": "llama3.2:3b", "done": True, "done_reason": "stop",
            "prompt_eval_count": tokens - 100, "eval_count": 100,
            "message": {"role": "assistant", "content": json.dumps({
                "explanation": explanation, "expression": expression})}}


def append(plan, answers, tokens=1200):
    call = p.next_call(plan, answers)
    if call is None:
        raise AssertionError("No next request")
    task = next(task for task in plan["tasks_snapshot"] if task["id"] == call["question_id"])
    answer = p.evaluate_call(call, raw(tokens, explanation=f"Snapshot from call {call['call_index']}"), task)
    answer["elapsed_seconds"] = .01
    answers.append(answer)
    return call


def initial(plan):
    answers = []
    for _ in range(400):
        append(plan, answers, 300)
    return answers


class FreshStructureProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plans = {panel: p.load_plan(panel) for panel in p.PANEL_IDS}

    def test_frozen_eighty_question_bank_is_balanced_and_disjoint(self):
        self.assertEqual(p.PANEL_IDS, ("panel-01", "panel-02"))
        tasks = self.plans["panel-01"]["tasks_snapshot"]
        self.assertEqual(len(tasks), 80)
        self.assertEqual(Counter(t["family"] for t in tasks), {family: 20 for family in p.FAMILIES})
        self.assertEqual(Counter(Counter(t["group_id"] for t in tasks).values()), {2: 40})
        self.assertTrue(all(t["split"] == "confirmation" for t in tasks))
        self.assertEqual(Counter(t["novelty_class"] for t in tasks),
                         {"distinct_dependency": 72, "close_transfer": 8})
        old = base.load_benchmark_tasks()
        for field in ("id", "group_id", "prompt"):
            self.assertFalse({t[field] for t in tasks} & {t[field] for t in old})
        self.assertEqual(self.plans["panel-02"]["tasks_snapshot"], tasks)

    def test_model_prompts_scoring_and_budget_are_the_frozen_original_policy(self):
        self.assertIs(p.evaluate_call, base.evaluate_call)
        self.assertIs(p.token_cost, base.token_cost)
        self.assertEqual(p.SYSTEM, base.SYSTEM)
        self.assertEqual(p.REVISION_SYSTEM, base.REVISION_SYSTEM)
        for panel, plan in self.plans.items():
            self.assertEqual((plan["planned_initial_calls"], plan["minimum_calls"], plan["max_new_calls"]),
                             (400, 1600, 19600))
            for key, value in base.PROTOCOL.items():
                if key not in ("seed_namespace", "seed_policy", "cohort_role", "uncertainty"):
                    self.assertEqual(plan["protocol_snapshot"][key], value, key)
            self.assertEqual(plan["cohort"]["reused_answers"], 0)
            self.assertFalse(plan["cohort"]["previously_inspected_model_outcomes"])
            study = plan["protocol_snapshot"]["study"]
            self.assertEqual(study["primary_contrast"],
                             "self_revision_minus_communication_at_accumulated_budget_endpoint")
            self.assertIn("primary_nominal", study["secondary_superiority_interpretation_gate"])
            self.assertFalse(study["sample_size"]["power_guarantee"])

    def test_all_potential_seeds_are_disjoint_from_both_panels_and_legacy(self):
        inventory = p.seed_inventory()
        self.assertEqual((inventory["all_potential_seed_positions"], inventory["legacy_positions"],
                          inventory["fresh_positions"], inventory["collisions"]), (37400, 10200, 27200, 0))
        self.assertEqual(inventory, p.seed_inventory())
        task = self.plans["panel-01"]["tasks_snapshot"][0]
        self.assertNotEqual(p.generation_seed("panel-01", task["id"], 0, 0),
                            p.generation_seed("panel-02", task["id"], 0, 0))

    def test_first_panels_are_fresh_with_matched_arm_positions(self):
        plan = self.plans["panel-01"]
        answers = initial(plan)
        self.assertEqual({r["arm"] for r in answers}, {"shared"})
        self.assertTrue(all(not r["peer_ids"] and r["round"] == 0 for r in answers))
        calls = [append(plan, answers) for _ in range(3)]
        self.assertEqual([c["arm"] for c in calls], list(p.ARMS))
        self.assertEqual(len({c["seed"] for c in calls}), 1)
        payloads = {c["arm"]: json.loads(c["messages"][1]["content"])
                    for c in calls if c["arm"] != "independent"}
        self.assertEqual(len(payloads["communication"]["peers"]), 4)
        self.assertNotIn("peers", payloads["self_revision"])
        fresh = next(c for c in calls if c["arm"] == "independent")
        self.assertEqual(fresh["messages"][0]["content"], p.SYSTEM)
        self.assertEqual(fresh["messages"][1]["content"], plan["tasks_snapshot"][0]["prompt"])
        self.assertTrue(all("gold_fraction" not in c["messages"][1]["content"] for c in calls))

    def test_budget_crossing_is_included_once_with_cost_only_common_target(self):
        plan = self.plans["panel-01"]
        answers = initial(plan)
        question = plan["tasks_snapshot"][0]["id"]
        costs = {"communication": 1200, "self_revision": 1100, "independent": 900}
        while True:
            call = p.next_call(plan, answers)
            if call["question_id"] != question:
                break
            append(plan, answers, costs[call["arm"]])
        qrows = [r for r in answers if r["question_id"] == question]
        self.assertEqual(p.branch_target(plan, qrows), 6000)
        self.assertEqual({arm: sum(r["arm"] == arm for r in qrows) for arm in p.ARMS},
                         {"communication": 5, "self_revision": 6, "independent": 7})
        self.assertEqual({arm: sum(p.token_cost(r) for r in qrows if r["arm"] == arm) for arm in p.ARMS},
                         {"communication": 6000, "self_revision": 6600, "independent": 6300})

    def test_revision_round_two_never_reads_partial_current_panel(self):
        plan = self.plans["panel-01"]
        answers = initial(plan)
        for _ in range(15):
            append(plan, answers, 600)
        first_round_two = append(plan, answers, 600)
        self.assertEqual(first_round_two["round"], 2)
        # Every next revision is based only on its own complete round1 panel.
        for _ in range(5):
            call = p.next_call(plan, answers)
            if call["arm"] != "independent":
                payload = json.loads(call["messages"][1]["content"])
                self.assertEqual(payload["previous_round"], 1)
                self.assertNotIn(f"Snapshot from call {first_round_two['call_index']}", call["messages"][1]["content"])
            append(plan, answers, 600)

    def test_panel_and_configuration_tampering_are_rejected(self):
        for panel in ("panel-03", "", None):
            with self.assertRaises(ValueError):
                p.load_plan(panel)
        plan = self.plans["panel-01"]
        wrong = copy.deepcopy(plan)
        wrong["protocol_snapshot"]["additional_token_floor"] = 5000
        with self.assertRaises(ValueError):
            p.next_call(wrong, [])
        records = initial(plan)
        records[0]["panel_id"] = "panel-02"
        with self.assertRaises(ValueError):
            p.next_call(plan, records)
        config = copy.deepcopy(p.EXPECTED_CONFIG)
        config["questions"] = 40
        with tempfile.TemporaryDirectory() as name:
            path = Path(name) / "changed.json"
            path.write_text(json.dumps(config), encoding="utf-8")
            with self.assertRaises(ValueError):
                p.load_plan("panel-01", path)

    def test_underfilled_safety_bound_is_not_successful_completion(self):
        plan = self.plans["panel-01"]
        answers = initial(plan)
        question = plan["tasks_snapshot"][0]["id"]
        for arm in p.ARMS:
            for index in range(80):
                answers.append({"question_id": question, "panel_id": plan["panel_id"], "arm": arm,
                                "round": 1 + index // 5, "agent_id": index % 5,
                                "raw": {"prompt_eval_count": 1, "eval_count": 0}})
        with self.assertRaisesRegex(ValueError, "Safety bound"):
            p.next_call(plan, answers)

    def test_exact_calculator_and_cap_failure_are_unchanged(self):
        plan = self.plans["panel-01"]
        call = p.next_call(plan, [])
        task = plan["tasks_snapshot"][0]
        response = p.evaluate_call(call, raw(expression="1/3+1/6"), task)["response"]
        self.assertTrue(response["eligible"])
        self.assertEqual(response["computed_fraction"], "1/2")
        capped = raw()
        capped.update(done_reason="length", eval_count=1024)
        capped["message"]["content"] = '{"explanation":"unfinished'
        answer = p.evaluate_call(call, capped, task)
        self.assertFalse(answer["response"]["eligible"])
        self.assertTrue(answer["output_truncation_failure"])

    def test_all_original_frozen_sources_remain_unchanged(self):
        path = ROOT / "results/token-budget-pilot/windows-v1/run-manifest.json"
        manifest = json.loads(path.read_text())
        for original, expected in manifest["source_sha256"].items():
            self.assertEqual(hashlib.sha256(Path(original).read_bytes()).hexdigest(), expected)


if __name__ == "__main__":
    unittest.main()
