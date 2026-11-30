"""Fixed fresh-template estimands, group pairing and honest budget accounting."""

import copy
import json
import unittest
from unittest.mock import patch

from experiments.fresh_structure_study import analysis, panel_analysis


def fixture():
    tasks = [{"id": f"fixture-{family}-{group}-{variant}", "family": family,
              "group_id": f"fixture-{family}-{group}", "split": "confirmation",
              "prompt": "Synthetic test fixture only.", "probability": family in ("reasoning", "evidence"),
              "gold_fraction": "1/2"}
             for family in analysis.FAMILIES for group in range(10) for variant in range(2)]
    environment = {"model_digest": "fixture-model", "ollama_version": "0.40.17", "hardware_snapshot": {"fixture": True}}
    plan = {"experiment_id": "fresh-fixture", "tasks_snapshot": tasks,
            "protocol_snapshot": {"additional_token_floor": 6000, "max_calls_per_arm": 80},
            "execution_environment": environment}
    summaries = {}
    for panel_id in analysis.PANEL_IDS:
        records = []
        def append(task, arm, agent):
            records.append({"call_index": len(records), "panel_id": panel_id, "question_id": task["id"],
                "family": task["family"], "group_id": task["group_id"], "split": "confirmation",
                "arm": arm, "round": 0 if arm == "shared" else 1, "agent_id": agent,
                "elapsed_seconds": 1.0, "raw": {"prompt_eval_count": 1100, "eval_count": 100,
                "load_duration": 1000, "done_reason": "stop"},
                "response": {"eligible": True, "json_valid": True, "required_fields_valid": True,
                "calculator_success": True, "computed_fraction": "1/2", "expression": "1/2",
                "explanation": "Synthetic fixture.", "within_explanation_bound": True,
                "probability_in_range": True if task["probability"] else None}})
        for task in tasks:
            for agent in range(5):
                append(task, "shared", agent)
        for task in tasks:
            for arm in analysis.ARMS:
                for agent in range(5):
                    append(task, arm, agent)
        local = {**plan, "panel_id": panel_id}
        with patch.object(panel_analysis, "BOOTSTRAP_DRAWS", 4):
            summaries[panel_id] = json.loads(analysis.report_bytes(local, records)["summary.json"])
    return plan, summaries


def quick(plan, summaries):
    with patch.object(analysis, "BOOTSTRAP_DRAWS", 12):
        return analysis.aggregate_summary(plan, summaries)


def set_outcome(summary, arm, task_id, correct, endpoint="budget_pool"):
    row = next(row for row in summary["per_question"] if row["arm"] == arm
               and row["question_id"] == task_id and row["endpoint"] == endpoint)
    row.update(answer="1/2" if correct else "0", answered=True, correct=correct)


class FreshAnalysisTests(unittest.TestCase):
    def test_complete_two_panel_estimate_has_one_primary_and_no_old_outcomes(self):
        plan, summaries = fixture()
        result = quick(plan, summaries)
        self.assertEqual((result["questions_per_panel"], result["structural_groups"]), (80, 40))
        self.assertEqual(result["physical_generation_cost"]["calls"], 3200)
        self.assertEqual(result["initial_generation_cost"]["calls"], 800)
        primary = [row for row in result["primary"]["paired_comparisons"] if row["primary"]]
        self.assertEqual(len(primary), 1)
        self.assertEqual(primary[0]["contrast"], "self_revision_minus_communication")
        self.assertNotIn("descriptive_all_three", result)
        self.assertFalse(result["selection_performed"])
        self.assertEqual(len(result["incremental_vs_initial"]), 3)

    def test_paired_group_draws_keep_both_variants_and_seed_panels_together(self):
        plan, summaries = fixture()
        for task in plan["tasks_snapshot"]:
            first = task["family"] in ("algebra", "units")
            set_outcome(summaries["panel-01"], "self_revision", task["id"], first)
            set_outcome(summaries["panel-02"], "self_revision", task["id"], not first)
        result = quick(plan, summaries)
        row = next(r for r in result["primary"]["comparisons"] if r["arm"] == "self_revision" and r["endpoint"] == "budget_pool")
        self.assertEqual(row["uncertainty"]["family_balanced_accuracy"]["interval_95"], [.5, .5])
        with patch.object(analysis, "BOOTSTRAP_DRAWS", 4):
            for draw in analysis.bootstrap_indices(plan["tasks_snapshot"]):
                self.assertEqual(len(draw), 80)
                for group in {t["group_id"] for t in plan["tasks_snapshot"]}:
                    counts = {draw.count(i) for i,t in enumerate(plan["tasks_snapshot"]) if t["group_id"] == group}
                    self.assertEqual(len(counts), 1)

    def test_secondary_claim_is_gated_and_aggregation_interaction_is_distinct(self):
        plan, summaries = fixture()
        for summary in summaries.values():
            for task in plan["tasks_snapshot"]:
                set_outcome(summary, "communication", task["id"], False)
                set_outcome(summary, "independent", task["id"], False)
        result = quick(plan, summaries)
        self.assertTrue(result["interpretation_checks"]["gated_better_than_both_evidence"])
        self.assertEqual(result["pooling_interaction"]["metric"]["estimate"], 1)
        # Fresh can be worse even though communication is better: do not call self best.
        for summary in summaries.values():
            for task in plan["tasks_snapshot"]:
                set_outcome(summary, "communication", task["id"], True)
                set_outcome(summary, "self_revision", task["id"], False)
        self.assertFalse(quick(plan, summaries)["interpretation_checks"]["gated_better_than_both_evidence"])

    def test_unknown_costs_and_runtime_drift_prevent_unqualified_claims(self):
        plan, summaries = fixture()
        summaries["panel-01"].update(requests_with_unknown_cost=1, cost_accounting_complete=False)
        result = quick(plan, summaries)
        self.assertFalse(result["budget_equivalence"]["actual_spending_equivalence_established"])
        self.assertEqual(result["physical_generation_cost"]["calls"], 3200)
        summaries["panel-02"]["execution_identity"]["ollama_version"] = "0.40.18"
        with self.assertRaisesRegex(ValueError, "runtime"):
            quick(plan, summaries)

    def test_panel_reference_flags_and_fixed_group_counts_are_enforced(self):
        plan, summaries = fixture()
        changed = copy.deepcopy(summaries)
        changed["panel-02"]["per_question"][0]["correct"] = False
        with self.assertRaisesRegex(ValueError, "flags"):
            quick(plan, changed)
        changed = copy.deepcopy(plan)
        changed["tasks_snapshot"][0]["group_id"] = changed["tasks_snapshot"][2]["group_id"]
        with self.assertRaises(ValueError):
            quick(changed, summaries)

    def test_reports_are_deterministic_three_file_outputs(self):
        plan, summaries = fixture()
        with patch.object(analysis, "BOOTSTRAP_DRAWS", 5):
            first = analysis.aggregate_bytes(plan, summaries)
            second = analysis.aggregate_bytes(copy.deepcopy(plan), copy.deepcopy(summaries))
        self.assertEqual(first, second)
        self.assertEqual(set(first), {"study-summary.json", "study-comparisons.csv", "study-per-question.csv"})

    def test_preinference_novelty_strata_keep_missing_family_explicit(self):
        plan, summaries = fixture()
        for task in plan["tasks_snapshot"]:
            group = int(task["group_id"].rsplit("-", 1)[1])
            close = task["family"] in ("evidence", "algebra") and group == 0 or task["family"] == "units" and group in (0, 1)
            task["novelty_class"] = "close_transfer" if close else "distinct_dependency"
        result = quick(plan, summaries)["novelty_strata"]
        counts = {row["novelty_class"]: row for row in result["strata"]}
        self.assertEqual((counts["close_transfer"]["questions_per_panel"], counts["distinct_dependency"]["questions_per_panel"]), (8, 72))
        self.assertNotIn("reasoning", counts["close_transfer"]["families_present"])
        self.assertEqual(counts["close_transfer"]["accuracy_by_arm"]["self_revision"], 1)


if __name__ == "__main__":
    unittest.main()
