"""Offline scoring, paired risk sets, clustered uncertainty and cost checks."""

from collections import Counter
import copy
import csv
from fractions import Fraction
import io
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from experiments.expression_pilots import analysis


ROOT = Path(__file__).resolve().parents[1]


def fixture(pilot="fault_identification"):
    tasks = [copy.deepcopy(task) for task in json.loads(
        (ROOT / "config/full_benchmark.json").read_text(encoding="utf-8"))["tasks"]
             if task["split"] == "development"]

    def record(task, index, agent, arm, condition=None, profile="current_format"):
        prediction = {"explanation": "setup", "expression": task["gold_fraction"]}
        if index:
            prediction.update(decision="retain", fault_target="none", fault_quote="", fault_reason="")
        response = {"eligible": True, "json_valid": True, "required_fields_valid": True,
                    "calculator_success": True, "computed_fraction": task["gold_fraction"],
                    "expression": task["gold_fraction"], "explanation": "setup", "status": "ok",
                    "within_explanation_bound": True, "calculator_error": None, "compiler_error": None,
                    "probability_in_range": True if task["probability"] else None,
                    "prediction": prediction,
                    # These saved flags must have no influence on scoring.
                    "correct": False, "numeric_correct": False}
        if index:
            response["fault_diagnostics"] = {"declared_decision": "retain", "citation_matches_own_previous": False,
                "nonempty_fault_reason": False, "complies_with_condition": True}
        if profile == "structured_expression":
            response["construction_diagnostics"] = {"node_count": 3}
        return {"question_id": task["id"], "round": index, "agent_id": agent, "arm": arm,
                "condition": condition, "profile": profile, "elapsed_seconds": 1.25,
                "raw": {"prompt_eval_count": 200, "eval_count": 50, "load_duration": 250_000_000,
                        "done_reason": "stop"}, "response": response}

    if pilot == "expression_fidelity":
        answers = [record(task, 0, agent, "initial", profile=profile)
                   for task in tasks for profile in ("current_format", "structured_expression") for agent in range(5)]
    else:
        answers = [record(task, 0, agent, "shared_initial") for task in tasks for agent in range(5)]
        answers += [record(task, index, agent, arm, condition)
                    for task in tasks for index in range(1, 4) for arm in ("communication", "self_revision")
                    for condition in ("generic", "require_fault") for agent in range(5)]
    fields = ("question_id", "round", "agent_id", "arm", "condition", "profile")
    return {"experiment_id": "fixture-" + pilot, "pilot": pilot, "tasks_snapshot": tasks,
            "call_positions": [{key: record[key] for key in fields} for record in answers]}, answers


def quick_summary(plan, answers):
    with patch.object(analysis, "BOOTSTRAP_DRAWS", 12):
        return analysis.summarize(plan, answers)


def comparison(summary, arm="communication", condition="require_fault", index=1, profile=None):
    return next(row for row in summary["comparisons"] if row["round"] == index
                and (row.get("profile") == profile if profile else row.get("arm") == arm and row.get("condition") == condition))


class ExpressionPilotAnalysisTests(unittest.TestCase):
    def test_actual_protocol_evaluations_feed_both_complete_reports(self):
        from experiments.expression_pilots import protocol

        for pilot in protocol.PILOTS:
            plan = protocol.load_plan(pilot)
            tasks = {task["id"]: task for task in plan["tasks_snapshot"]}
            answers = []
            for index in range(len(plan["call_positions"])):
                call = protocol.build_call(plan, index, answers)
                task = tasks[call["question_id"]]
                prediction = {"explanation": "Synthetic test fixture", "expression": task["gold_fraction"]}
                if call["profile"] == "structured_expression":
                    value = Fraction(task["gold_fraction"])
                    program = [{"kind": "literal", "value": str(abs(value.numerator))}]
                    if value < 0:
                        program.append({"kind": "unary", "op": "-", "arg": 0})
                    if value.denominator != 1:
                        numerator = len(program) - 1
                        program.append({"kind": "literal", "value": str(value.denominator)})
                        program.append({"kind": "binary", "op": "/", "left": numerator, "right": len(program) - 1})
                    prediction = {"explanation": prediction["explanation"], "program": program}
                if call["round"]:
                    prediction.update(decision="retain", fault_target="none", fault_quote="", fault_reason="")
                raw = {"model": "llama3.2:3b", "done": True, "done_reason": "stop",
                       "message": {"content": json.dumps(prediction)}, "prompt_eval_count": 200,
                       "eval_count": 50, "load_duration": 250_000_000}
                record = protocol.evaluate_call(call, raw, task, protocol.previous_response(plan, call, answers))
                record["elapsed_seconds"] = 1.25
                answers.append(record)
            summary = quick_summary(plan, answers)
            self.assertEqual(summary["physical_generation_cost"]["calls"], 200 if pilot == "expression_fidelity" else 1300)
            self.assertTrue(all(row["correct_agent_outputs"] == 100 for row in summary["comparisons"]))
            self.assertTrue(all(row["family_balanced_accuracy"] == 1 for row in summary["comparisons"]))
            if pilot == "expression_fidelity":
                self.assertEqual(comparison(summary, index=0, profile="structured_expression")["node_counts"]["observed"], 100)
            else:
                self.assertEqual(comparison(summary)["audit_counts"]["mechanically_compliant"], 100)

    def test_fidelity_exact_scoring_paired_profiles_and_reports(self):
        plan, answers = fixture("expression_fidelity")
        summary = quick_summary(plan, answers)
        self.assertEqual(summary["comparison_rows"], 2)
        self.assertEqual(summary["per_question_rows"], 40)
        self.assertEqual(summary["physical_generation_cost"]["calls"], 200)
        self.assertEqual(comparison(summary, index=0, profile="current_format")["family_balanced_individual_accuracy"], 1)
        structured = comparison(summary, index=0, profile="structured_expression")
        self.assertEqual(structured["node_counts"]["observed"], 100)
        self.assertEqual(structured["node_counts"]["mean"], 3)
        contrast = summary["paired_comparisons"][0]
        self.assertTrue(contrast["primary"])
        self.assertEqual(contrast["metrics"]["family_balanced_individual_accuracy_difference"]["interval_95"], [0, 0])
        reports = analysis.report_bytes(summary)
        self.assertEqual(set(reports), {"summary.json", "comparisons.csv", "per_question.csv"})
        self.assertEqual(reports, analysis.report_bytes(copy.deepcopy(summary)))
        self.assertEqual(len(list(csv.DictReader(io.StringIO(reports["comparisons.csv"].decode())))), 2)
        self.assertFalse(summary["selection_performed"])
        self.assertIsNone(summary["recommendation"])

    def test_shared_initial_physical_cost_once_and_each_logical_prefix(self):
        plan, answers = fixture()
        summary = quick_summary(plan, answers)
        self.assertEqual(summary["comparison_rows"], 16)
        self.assertEqual(summary["per_question_rows"], 320)
        self.assertEqual(summary["physical_generation_cost"]["calls"], 1300)
        self.assertEqual(summary["initial_generation_cost"]["calls"], 100)
        self.assertEqual(summary["physical_generation_cost"]["total_tokens"], 1300 * 250)
        self.assertEqual(summary["physical_generation_cost"]["loading_seconds"], 325)
        self.assertEqual([row["calls"] for row in summary["joint_round_costs"]], [100, 500, 900, 1300])
        row = comparison(summary, index=3)
        self.assertEqual(row["cumulative_calls"], 400)
        self.assertEqual(row["revision_calls"], 300)
        self.assertEqual(row["cumulative_request_seconds"], 500)

    def test_fault_compliance_does_not_change_delivered_expression_score(self):
        plan, answers = fixture()
        target = next(row for row in answers if row["round"] == 1 and row["condition"] == "require_fault")
        target["response"]["fault_diagnostics"].update(complies_with_condition=False, declared_decision="retain")
        target["response"]["expression"] = "(" + target["response"]["expression"] + ")+0"
        target["response"]["prediction"].update(decision="retain", fault_target="expression", fault_quote="invented", fault_reason="claim")
        summary = quick_summary(plan, answers)
        row = comparison(summary)
        self.assertEqual(row["correct_agent_outputs"], 100)
        self.assertEqual(row["eligible_outputs"], 100)
        self.assertEqual(row["audit_counts"]["mechanically_noncompliant"], 1)
        self.assertEqual(row["audit_counts"]["expression_changed"], 1)
        self.assertEqual(row["audit_counts"]["same_answer_expression_rewrites"], 1)
        self.assertEqual(row["audit_counts"]["claimed_faults"], 1)
        self.assertIn("unavailable", summary["semantic_annotation"]["verified_fault_truth"])

    def test_exact_plurality_ties_abstain_and_eligibility_gate_is_current(self):
        plan, answers = fixture("expression_fidelity")
        qid = plan["tasks_snapshot"][0]["id"]
        gold = Fraction(plan["tasks_snapshot"][0]["gold_fraction"])
        panel = [row for row in answers if row["question_id"] == qid and row["profile"] == "current_format"]
        for agent, row in enumerate(panel):
            row["response"]["computed_fraction"] = str(gold) if agent < 2 else "0" if agent < 4 else "1"
        summary = quick_summary(plan, answers)
        case = next(row for row in summary["per_question"] if row["question_id"] == qid and row["profile"] == "current_format")
        self.assertFalse(case["answered"])
        self.assertFalse(case["correct"])
        self.assertEqual(case["abstention_reason"], "tied_plurality")
        # A correct numeric value with invalid required fields is not eligible.
        panel[4]["response"].update(eligible=False, required_fields_valid=False, computed_fraction=str(gold))
        summary = quick_summary(plan, answers)
        self.assertEqual(comparison(summary, index=0, profile="current_format")["eligible_outputs"], 99)

    def test_matched_r1_risksets_and_later_conditional_rates_descriptive(self):
        plan, answers = fixture()
        # One treatment R1 loss changes its R2 previous-correct denominator.
        target = next(row for row in answers if row["round"] == 1 and row["condition"] == "require_fault" and row["arm"] == "communication")
        target["response"].update(computed_fraction="0", expression="0")
        summary = quick_summary(plan, answers)
        r1 = [row for row in summary["comparisons"] if row["round"] == 1]
        self.assertEqual({row["initial_correct_riskset"] for row in r1}, {100})
        self.assertEqual({row["previous_correct_riskset"] for row in r1}, {100})
        treated = comparison(summary)
        self.assertEqual(treated["harmful_from_initial"], 1)
        self.assertEqual(treated["harm_fraction_initial_correct"], .01)
        self.assertEqual(treated["retained_from_initial"], 99)
        self.assertEqual(treated["retention_fraction_initial_correct"], .99)
        self.assertEqual(comparison(summary, index=2)["previous_correct_riskset"], 99)
        self.assertEqual(comparison(summary, condition="generic", index=2)["previous_correct_riskset"], 100)
        self.assertEqual(comparison(summary, index=2)["conditional_riskset_interpretation"], "posttreatment_descriptive_only")
        contrast = next(row for row in summary["paired_comparisons"] if row["arm"] == "communication" and row["round"] == 1)
        self.assertTrue(contrast["primary"])
        self.assertEqual(contrast["matched_initial_correct_riskset"], 100)
        self.assertEqual(contrast["correct_agent_gains"], 0)
        self.assertEqual(contrast["correct_agent_losses"], 1)
        self.assertEqual(contrast["metrics"]["harm_fraction_initial_correct_difference"]["estimate"], .01)

    def test_zero_correct_riskset_unknown_and_bootstrap_valid_draw_counts(self):
        plan, answers = fixture()
        for record in answers:
            if record["round"] == 0:
                record["response"].update(eligible=False, calculator_success=False, computed_fraction=None,
                                          calculator_error="Division by zero")
        summary = quick_summary(plan, answers)
        row = comparison(summary)
        self.assertEqual(row["initial_correct_riskset"], 0)
        self.assertIsNone(row["harm_fraction_initial_correct"])
        self.assertIsNone(row["retention_fraction_initial_correct"])
        self.assertEqual(row["uncertainty"]["harm_fraction_initial_correct"]["valid_bootstrap_draws"], 0)
        contrast = next(row for row in summary["paired_comparisons"] if row["arm"] == "communication" and row["round"] == 1)
        self.assertIsNone(contrast["metrics"]["harm_fraction_initial_correct_difference"]["interval_95"])

    def test_some_group_draws_have_no_initial_correct_riskset(self):
        plan, answers = fixture()
        sole_correct_question = plan["tasks_snapshot"][0]["id"]
        for record in answers:
            if record["round"] == 0 and record["question_id"] != sole_correct_question:
                record["response"].update(eligible=False, calculator_success=False, computed_fraction=None,
                                          calculator_error="Division by zero")
        summary = quick_summary(plan, answers)
        uncertainty = comparison(summary)["uncertainty"]["harm_fraction_initial_correct"]
        self.assertEqual(uncertainty["estimate"], 0)
        self.assertGreater(uncertainty["valid_bootstrap_draws"], 0)
        self.assertLess(uncertainty["valid_bootstrap_draws"], 12)
        self.assertEqual(uncertainty["total_bootstrap_draws"], 12)
        self.assertEqual(uncertainty["interval_95"], [0, 0])

    def test_group_resampling_pairs_variants_and_preserves_family_estimand(self):
        plan, answers = fixture("expression_fidelity")
        tasks = plan["tasks_snapshot"]
        with patch.object(analysis, "BOOTSTRAP_DRAWS", 30):
            draws = analysis._bootstrap_indices(tasks)
            self.assertEqual(draws, analysis._bootstrap_indices(tasks))
        self.assertGreater(len({len(draw) for draw in draws}), 1)
        for draw in draws:
            frequencies = Counter(draw)
            for family in analysis.FAMILIES:
                groups = {}
                for index, task in enumerate(tasks):
                    if task["family"] == family:
                        groups.setdefault(task["group_id"], []).append(index)
                self.assertEqual(sum(frequencies[indices[0]] for indices in groups.values()), 3)
                for indices in groups.values():
                    self.assertEqual(len({frequencies[index] for index in indices}), 1)
        summary = quick_summary(plan, answers)
        rows = [copy.deepcopy(row) for row in summary["per_question"] if row["profile"] == "current_format"]
        for row in rows:
            row["correct"] = row["family"] == "reasoning"
            row["correct_agents"] = 5 if row["correct"] else 0
        uneven = [index for index, row in enumerate(rows) for _ in range(1 if row["family"] == "reasoning" else 3)]
        stats = analysis._statistics(rows, uneven)
        self.assertEqual(stats["family_balanced_accuracy"], .25)
        self.assertEqual(stats["family_balanced_individual_accuracy"], .25)
        self.assertEqual(stats["accuracy"], .1)
        bootstrap_stats = analysis._bootstrap_statistics(rows, uneven)
        for metric in analysis.RATE_METRICS:
            self.assertEqual(bootstrap_stats[metric], stats[metric])

    def test_construction_and_calculator_failures_distinct_no_semantic_claim(self):
        plan, answers = fixture("expression_fidelity")
        structured = [row for row in answers if row["profile"] == "structured_expression"]
        structured[0]["response"].update(eligible=False, construction_failure=True, compiler_error="forward_reference")
        structured[1]["response"].update(eligible=False, calculator_success=False, calculator_error="Division by zero")
        structured[2]["response"].update(eligible=False, json_valid=False)
        structured[2]["raw"]["done_reason"] = "length"
        summary = quick_summary(plan, answers)
        row = comparison(summary, index=0, profile="structured_expression")
        self.assertEqual(row["diagnostic_counts"]["bounded_construction_failure"], 1)
        self.assertEqual(row["diagnostic_counts"]["calculator_failure"], 1)
        self.assertEqual(row["compiler_failure_reasons"]["forward_reference"], 1)
        self.assertEqual(row["output_cap_failures"], 1)
        self.assertEqual(summary["semantic_annotation"]["explanation_expression_mismatch"], "unavailable_without_qualitative_annotation")

    def test_reject_partial_duplicate_wrong_split_and_missing_agent(self):
        plan, answers = fixture("expression_fidelity")
        with self.assertRaises(ValueError):
            analysis.summarize(plan, answers[:-1])
        with self.assertRaises(ValueError):
            analysis.summarize(plan, [*answers[:-1], answers[0]])
        invalid = copy.deepcopy(plan)
        invalid["tasks_snapshot"][0]["split"] = "test"
        with self.assertRaises(ValueError):
            analysis.summarize(invalid, answers)


if __name__ == "__main__":
    unittest.main()
