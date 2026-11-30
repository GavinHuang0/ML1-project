"""Prospective token-target reporting: exact voting, expenditure and inference unit."""

import copy
import csv
from fractions import Fraction
import io
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from experiments.token_budget_pilot import analysis


ROOT = Path(__file__).resolve().parents[1]


def fixture():
    tasks = [task for task in json.loads((ROOT / "config/full_benchmark.json").read_text())["tasks"]
             if task["split"] == "development"]
    plan = {"experiment_id": "matched-token-fixture", "tasks_snapshot": tasks,
            "protocol_snapshot": {"additional_token_floor": 6000, "max_calls_per_arm": 80}}
    records = []

    def record(task, arm, n, tokens):
        gold = task["gold_fraction"]
        records.append({"call_index": len(records), "question_id": task["id"],
            "family": task["family"], "group_id": task["group_id"], "split": "development",
            "arm": arm, "round": 0 if arm == "shared" else 1 + n // 5,
            "agent_id": n % 5, "elapsed_seconds": 1.25,
            "raw": {"prompt_eval_count": tokens - 100, "eval_count": 100,
                    "load_duration": 250_000_000, "done_reason": "stop"},
            "response": {"eligible": True, "json_valid": True, "required_fields_valid": True,
                "calculator_success": True, "computed_fraction": gold, "expression": gold,
                "explanation": "fixture", "probability_in_range": True if task["probability"] else None,
                "within_explanation_bound": True,
                # Deliberately false saved correctness fields must never decide the vote.
                "correct": False, "numeric_correct": False}})

    for task in tasks:
        for n in range(5):
            record(task, "shared", n, 250)
    # First panels cost max6000; all completed branches have exactly one crossing at most.
    for task in tasks:
        for arm, count, tokens in (("communication", 6, 1000), ("self_revision", 5, 1200),
                                   ("independent", 9, 700)):
            for n in range(count):
                record(task, arm, n, tokens)
    return plan, records


def quick_summary(plan, records):
    with patch.object(analysis, "BOOTSTRAP_DRAWS", 20):
        return analysis.summarize(plan, records)


def comparison(summary, arm="communication", endpoint="budget_pool"):
    return next(row for row in summary["comparisons"] if row["arm"] == arm and row["endpoint"] == endpoint)


def case(summary, qid, arm="communication", endpoint="budget_pool"):
    return next(row for row in summary["per_question"] if row["question_id"] == qid
                and row["arm"] == arm and row["endpoint"] == endpoint)


def set_value(row, value):
    row["response"]["expression"] = str(value)
    row["response"]["computed_fraction"] = str(value)


class TokenBudgetAnalysisTests(unittest.TestCase):
    def test_complete_reports_pool_all_arms_and_reproduce_deterministically(self):
        plan, records = fixture()
        summary = quick_summary(plan, records)
        self.assertEqual((summary["comparison_rows"], summary["per_question_rows"]), (10, 200))
        self.assertEqual(summary["physical_generation_cost"]["calls"], 500)
        for arm, count in (("communication", 220), ("self_revision", 200), ("independent", 280)):
            row = comparison(summary, arm)
            self.assertEqual(row["candidate_outputs"], count)
            self.assertEqual((row["correct_questions"], row["family_balanced_accuracy"]), (20, 1))
        self.assertFalse(summary["selection_performed"])
        self.assertIsNone(summary["recommendation"])
        with patch.object(analysis, "BOOTSTRAP_DRAWS", 12):
            first = analysis.report_bytes(plan, records)
            second = analysis.report_bytes(copy.deepcopy(plan), copy.deepcopy(records))
        self.assertEqual(first, second)
        self.assertEqual(set(first), {"summary.json", "comparisons.csv", "per_question.csv"})
        self.assertEqual(len(list(csv.DictReader(io.StringIO(first["comparisons.csv"].decode())))), 10)
        self.assertEqual(len(list(csv.DictReader(io.StringIO(first["per_question.csv"].decode())))), 200)

    def test_pool_includes_initial_and_partial_final_panel_not_just_latest_five(self):
        plan, records = fixture()
        task = plan["tasks_snapshot"][0]
        wrong = Fraction(0) if Fraction(task["gold_fraction"]) != 0 else Fraction(1)
        new = [row for row in records if row["question_id"] == task["id"] and row["arm"] == "communication"]
        for row in new[:5]:
            set_value(row, wrong)
        summary = quick_summary(plan, records)
        pooled = case(summary, task["id"])
        first_panel = case(summary, task["id"], endpoint="first_new_panel")
        latest = case(summary, task["id"], endpoint="latest_complete_panel")
        self.assertEqual((pooled["candidate_count"], pooled["partial_new_panel_calls"]), (11, 1))
        self.assertTrue(pooled["correct"])
        self.assertFalse(first_panel["correct"])
        self.assertEqual(first_panel["answer"], str(wrong))
        self.assertEqual(latest["answer"], str(wrong))
        self.assertEqual(latest["additional_cost"]["calls"], 6)  # Even the nonvoting partial panel is charged.
        self.assertEqual((first_panel["initial_correct_riskset"], first_panel["harmful_from_initial"]), (5, 5))

    def test_physical_initial_once_logical_initial_each_arm_and_crossing_charged(self):
        plan, records = fixture()
        summary = quick_summary(plan, records)
        self.assertEqual(summary["initial_generation_cost"]["calls"], 100)
        self.assertEqual(summary["physical_generation_cost"]["total_tokens"], 391000)
        self.assertEqual(comparison(summary, "independent")["additional_cost"]["total_tokens"], 126000)
        self.assertEqual(comparison(summary, "independent")["overshoot_tokens"], 6000)
        self.assertEqual(comparison(summary, "independent")["logical_cost"]["total_tokens"], 151000)
        eq = summary["budget_equivalence"]
        self.assertTrue(eq["within_predeclared_10_percent"])
        self.assertFalse(eq["exact_equal_spending_claim"])
        self.assertAlmostEqual(eq["relative_gap"], .05)

    def test_cost_only_target_rises_to_largest_first_panel(self):
        plan, records = fixture()
        # Change every branch to exactly five calls. The largest first panel sets B=7000.
        retained = []
        for task in plan["tasks_snapshot"]:
            for arm in ("shared", *analysis.ARMS):
                rows = [row for row in records if row["question_id"] == task["id"] and row["arm"] == arm][:5]
                for row in rows:
                    if arm != "shared":
                        row["raw"]["prompt_eval_count"] = 1300
                    retained.append(row)
        for index, row in enumerate(retained):
            row["call_index"] = index
        summary = quick_summary(plan, retained)
        self.assertEqual(case(summary, plan["tasks_snapshot"][0]["id"])["budget_target_additional_tokens"], 7000)
        self.assertEqual(comparison(summary)["overshoot_tokens"], 0)

    def test_budget_gap_diagnostic_does_not_select_winner(self):
        plan, records = fixture()
        for row in records:
            if row["arm"] == "communication" and row["round"] == 2:
                row["raw"]["prompt_eval_count"] = 2000
        summary = quick_summary(plan, records)
        self.assertFalse(summary["budget_equivalence"]["within_predeclared_10_percent"])
        self.assertFalse(summary["selection_performed"])
        self.assertEqual(comparison(summary)["correct_questions"], 20)

    def test_uncertain_unreturned_request_cost_is_unknown_not_zero(self):
        plan, records = fixture()
        plan["uncertain_request_history"] = [{"call_index": 127, "reason": "unreturned request"}]
        summary = quick_summary(plan, records)
        self.assertEqual(summary["requests_with_unknown_cost"], 1)
        self.assertFalse(summary["cost_accounting_complete"])
        self.assertTrue(summary["budget_equivalence"]["within_predeclared_10_percent"])
        self.assertFalse(summary["budget_equivalence"]["actual_spending_equivalence_established"])
        self.assertEqual(summary["physical_generation_cost"]["calls"], 500)

    def test_exact_ten_percent_spending_boundary_is_inclusive(self):
        plan, records = fixture()
        crossing = [row for row in records if row["arm"] == "communication" and row["round"] == 2]
        for row in crossing:
            row["raw"]["prompt_eval_count"] = 1500  # 5*1000 + 1600 = 6600 versus 6000.
        summary = quick_summary(plan, records)
        self.assertTrue(summary["budget_equivalence"]["within_predeclared_10_percent"])
        self.assertTrue(summary["budget_equivalence"]["actual_spending_equivalence_established"])
        crossing[0]["raw"]["prompt_eval_count"] += 1
        summary = quick_summary(plan, records)
        self.assertFalse(summary["budget_equivalence"]["within_predeclared_10_percent"])

    def test_real_protocol_evaluations_feed_the_report_contract(self):
        from experiments.token_budget_pilot import protocol
        plan = protocol.load_plan()
        tasks = {task["id"]: task for task in plan["tasks_snapshot"]}
        answers = []
        while True:
            call = protocol.next_call(plan, answers)
            if call is None:
                break
            task = tasks[call["question_id"]]
            raw = {"model": "llama3.2:3b", "done": True, "done_reason": "stop",
                   "message": {"content": json.dumps({"explanation": "Synthetic fixture", "expression": task["gold_fraction"]})},
                   "prompt_eval_count": 1100, "eval_count": 100, "load_duration": 250_000_000}
            answer = protocol.evaluate_call(call, raw, task)
            answer["elapsed_seconds"] = 1.25
            answers.append(answer)
        summary = quick_summary(plan, answers)
        self.assertEqual(len(answers), 400)
        self.assertTrue(all(row["family_balanced_accuracy"] == 1 for row in summary["comparisons"]))
        self.assertEqual(summary["physical_generation_cost"]["calls"], len(answers))

    def test_wrong_delivery_and_cap_failures_stay_in_denominator_and_cost(self):
        plan, records = fixture()
        task = plan["tasks_snapshot"][0]
        selected = [row for row in records if row["question_id"] == task["id"] and row["arm"] == "communication"]
        set_value(selected[0], "0")
        selected[1]["response"].update(eligible=False, json_valid=False, required_fields_valid=False,
                                      calculator_success=False, computed_fraction=None)
        selected[1]["raw"]["done_reason"] = "length"
        selected[1]["output_truncation_failure"] = True
        # Preserve 1000 returned total tokens but make metadata demonstrate a true output cap.
        selected[1]["raw"].update(prompt_eval_count=1, eval_count=1024)
        # First5 now5025,total6025: still legitimate single-request crossing.
        summary = quick_summary(plan, records)
        row = case(summary, task["id"])
        self.assertEqual(row["diagnostic_counts"]["eligible_wrong"], 1)
        self.assertEqual(row["diagnostic_counts"]["invalid_json"], 1)
        self.assertEqual(row["output_cap_failures"], 1)
        self.assertEqual((row["candidate_count"], row["eligible_outputs"]), (11, 10))
        self.assertEqual(row["arm_additional_cost"]["calls"], 6)

    def test_cap_stop_with_valid_json_calculator_error_is_not_truncation_failure(self):
        plan, records = fixture()
        row = next(item for item in records if item["arm"] == "communication")
        row["raw"]["done_reason"] = "length"
        row["response"].update(eligible=False, calculator_success=False,
                               computed_fraction=None, expression="1/0", calculator_error="Division by zero")
        summary = quick_summary(plan, records)
        result = comparison(summary)
        self.assertEqual(result["output_cap_stops"], 1)
        self.assertEqual(result["output_cap_failures"], 0)
        self.assertEqual(result["diagnostic_counts"]["calculator_failure"], 1)

    def test_exact_fraction_plurality_ties_abstain_and_gold_never_breaks_tie(self):
        plan, records = fixture()
        task = plan["tasks_snapshot"][0]
        panel = [row for row in records if row["question_id"] == task["id"] and row["arm"] == "shared"]
        for row, value in zip(panel, ("1/2", "2/4", "1/3", "2/6", "1/7")):
            set_value(row, value)
        task["gold_fraction"] = "1/2"
        voted = analysis._vote(task, panel)
        self.assertEqual(voted["votes"]["1/2"], 2)
        self.assertIsNone(voted["answer"])
        self.assertFalse(voted["correct"])
        task["gold_fraction"] = "1/3"
        self.assertIsNone(analysis._vote(task, panel)["answer"])

    def test_group_bootstrap_preserves_variants_and_paired_draws(self):
        plan, records = fixture()
        tasks = plan["tasks_snapshot"]
        with patch.object(analysis, "BOOTSTRAP_DRAWS", 20):
            draws = analysis._bootstrap_indices(tasks)
        for draw in draws:
            for task in tasks:
                indices = [index for index, item in enumerate(tasks) if item["group_id"] == task["group_id"]]
                self.assertEqual(len({draw.count(index) for index in indices}), 1)
        summary = quick_summary(plan, records)
        self.assertEqual(len(summary["paired_comparisons"]), 6)
        self.assertEqual(summary["bootstrap"]["clusters"], 12)
        for contrast in summary["paired_comparisons"]:
            self.assertEqual(contrast["metrics"]["family_balanced_accuracy_difference"]["interval_95"], [0, 0])

    def test_missing_metadata_underfilled_extra_or_duplicate_calls_are_rejected(self):
        plan, records = fixture()
        missing = copy.deepcopy(records)
        missing[0]["raw"].pop("prompt_eval_count")
        with self.assertRaisesRegex(ValueError, "token counts"):
            quick_summary(plan, missing)
        underfilled = [row for row in records if not (row["question_id"] == plan["tasks_snapshot"][-1]["id"]
                       and row["arm"] == "independent" and row["round"] == 2 and row["agent_id"] == 3)]
        with self.assertRaises(ValueError):
            quick_summary(plan, underfilled)
        extra = copy.deepcopy(records)
        last = next(row for row in records if row["question_id"] == plan["tasks_snapshot"][-1]["id"]
                    and row["arm"] == "communication" and row["round"] == 2)
        more = copy.deepcopy(last)
        more.update(call_index=len(extra), agent_id=1)
        extra.append(more)
        with self.assertRaisesRegex(ValueError, "extra request"):
            quick_summary(plan, extra)
        duplicate = copy.deepcopy(records)
        duplicate[-1]["call_index"] -= 1
        with self.assertRaisesRegex(ValueError, "ordered physical-call"):
            quick_summary(plan, duplicate)


if __name__ == "__main__":
    unittest.main()
