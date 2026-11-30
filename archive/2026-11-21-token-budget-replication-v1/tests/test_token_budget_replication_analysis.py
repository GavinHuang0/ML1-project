"""Replication estimands, paired structural clusters and honest cost accounting."""

import copy
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from experiments.token_budget_replication import analysis


ROOT = Path(__file__).resolve().parents[1]
ORIGINAL = ROOT / "archive/2026-11-21-token-budget-pilot-v1/results/token-budget-pilot/windows-v1/summary.json"


def fixture():
    original = json.loads(ORIGINAL.read_text(encoding="utf-8"))
    tasks = [row for row in json.loads((ROOT / "config/full_benchmark.json").read_text())["tasks"]
             if row["split"] == "development"]
    plan = {"replication_id": "test-two-panel-replication", "tasks_snapshot": tasks,
            "original_panel_reference": {"path": str(ORIGINAL), "role": "historical_descriptive_only"}}
    panels = {panel_id: {**copy.deepcopy(original), "panel_id": panel_id,
                         "replication_role": "prospective_additional_seed_panel"}
              for panel_id in analysis.PANEL_IDS}
    return plan, panels, original


def set_outcome(summary, arm, qid, correct, endpoint="budget_pool"):
    row = next(row for row in summary["per_question"] if row["arm"] == arm
               and row["endpoint"] == endpoint and row["question_id"] == qid)
    row["correct"] = correct
    row["answered"] = True
    row["answer"] = row["gold_fraction"] if correct else str(int(row["gold_fraction"] == "0"))


def quick(plan, panels, original):
    with patch.object(analysis, "BOOTSTRAP_DRAWS", 20):
        return analysis.aggregate_summary(plan, panels, original)


def point(summary, arm, endpoint="budget_pool", scope="primary"):
    return next(row for row in summary[scope]["comparisons"] if row["arm"] == arm and row["endpoint"] == endpoint)


class ReplicationAnalysisTests(unittest.TestCase):
    def test_primary_uses_only_new_panels_equal_weight_and_original_is_descriptive(self):
        plan, panels, original = fixture()
        for task in plan["tasks_snapshot"]:
            set_outcome(panels["panel-02"], "self_revision", task["id"], True)
            set_outcome(panels["panel-03"], "self_revision", task["id"], False)
        summary = quick(plan, panels, original)
        self.assertEqual(summary["primary_panel_ids"], ["panel-02", "panel-03"])
        self.assertEqual(point(summary, "self_revision")["family_balanced_accuracy"], .5)
        self.assertEqual(point(summary, "self_revision")["mean_correct_questions_per_panel"], 10)
        self.assertAlmostEqual(point(summary, "self_revision", scope="descriptive_all_three")
                               ["family_balanced_accuracy"], (1 + 0 + .4) / 3)
        self.assertNotIn("uncertainty", point(summary, "self_revision", scope="descriptive_all_three"))
        self.assertFalse(summary["selection_performed"])
        self.assertIsNone(summary["recommendation"])

    def test_runtime_amendment_labels_preserve_historical_identity_and_numeric_results(self):
        plan, panels, original = fixture()
        before = quick(plan, panels, original)
        amendment = {"original_ollama_version": "0.40.16", "ollama_version": "0.40.17",
                     "allowed_change": {"ollama_version": {"before": "0.40.16", "after": "0.40.17"}},
                     "original_comparison_runtime_confounded": True, "model_unchanged": True}
        plan["runtime_amendment"] = amendment
        for panel_id in analysis.PANEL_IDS:
            panels[panel_id]["execution_identity"] = {
                "model_digest": "same-model", "ollama_version": "0.40.17",
                "historical_profile_reference": {"model_digest": "same-model", "ollama_version": "0.40.16"},
                "runtime_amendment": copy.deepcopy(amendment)}
        after = quick(plan, panels, original)
        self.assertEqual(after["primary"], before["primary"])
        self.assertEqual(after["descriptive_all_three"], before["descriptive_all_three"])
        identity = after["environment_comparability"]
        self.assertTrue(identity["new_panels_same_recorded_runtime"])
        self.assertTrue(identity["original_comparison_runtime_confounded"])
        self.assertEqual(identity["original_ollama_version"], "0.40.16")
        self.assertEqual(identity["new_panel_ollama_versions"], {"panel-02": "0.40.17", "panel-03": "0.40.17"})
        panels["panel-03"]["execution_identity"]["ollama_version"] = "0.40.18"
        with self.assertRaisesRegex(ValueError, "runtime amendment"):
            quick(plan, panels, original)

    def test_per_panel_effective_runtime_metadata_preserves_original_reference(self):
        plan = {"ollama_version": "0.40.17", "model_digest": "same-model",
                "execution_environment": {"ollama_version": "0.40.17", "hardware_snapshot": {"fixture": "same"}},
                "profile_reference": {"ollama_version": "0.40.16", "model_digest": "same-model"},
                "runtime_amendment": {"original_ollama_version": "0.40.16", "ollama_version": "0.40.17"}}
        identity = analysis._execution_identity(plan)
        self.assertEqual(identity["ollama_version"], "0.40.17")
        self.assertEqual(identity["historical_profile_reference"]["ollama_version"], "0.40.16")
        self.assertEqual(identity["hardware_snapshot"], {"fixture": "same"})
        self.assertEqual(identity["runtime_amendment"], plan["runtime_amendment"])

    def test_group_bootstrap_retains_variants_and_same_two_panel_draw(self):
        plan, panels, original = fixture()
        tasks = plan["tasks_snapshot"]
        with patch.object(analysis, "BOOTSTRAP_DRAWS", 15):
            draws = analysis.bootstrap_indices(tasks)
        for indices in draws:
            for family in analysis.FAMILIES:
                family_indices = [index for index in indices if tasks[index]["family"] == family]
                multiplicities = {index: family_indices.count(index) for index, task in enumerate(tasks)
                                  if task["family"] == family}
                for group in {task["group_id"] for task in tasks if task["family"] == family}:
                    group_counts = {multiplicities[index] for index, task in enumerate(tasks) if task["group_id"] == group}
                    self.assertEqual(len(group_counts), 1)
        # Panel-specific effects cancel on every identical group draw, rather
        # than falsely behaving like forty unrelated questions.
        for task in tasks:
            correct = task["family"] in ("algebra", "units")
            set_outcome(panels["panel-02"], "self_revision", task["id"], correct)
            set_outcome(panels["panel-03"], "self_revision", task["id"], not correct)
        summary = quick(plan, panels, original)
        interval = point(summary, "self_revision")["uncertainty"]["family_balanced_accuracy"]
        self.assertEqual(interval["interval_95"], [.5, .5])
        self.assertFalse(summary["bootstrap"]["seed_panels_resampled"])

    def test_cost_counts_fresh_initialization_once_per_new_panel(self):
        plan, panels, original = fixture()
        summary = quick(plan, panels, original)
        self.assertEqual(summary["new_physical_generation_cost"]["calls"], 2 * 844)
        self.assertEqual(summary["primary"]["initial_generation_cost"]["calls"], 200)
        self.assertEqual(summary["historical_original_generation_cost"]["calls"], 844)
        self.assertEqual(summary["all_three_unique_generation_cost"]["calls"], 3 * 844)
        self.assertEqual(summary["new_physical_generation_cost"]["total_tokens"], 2 * 417672)

    def test_unknown_request_cost_prevents_matching_claim_without_inventing_zero(self):
        plan, panels, original = fixture()
        panels["panel-03"]["requests_with_unknown_cost"] = 1
        panels["panel-03"]["cost_accounting_complete"] = False
        summary = quick(plan, panels, original)
        self.assertTrue(summary["budget_equivalence"]["pooled_within_predeclared_10_percent"])
        self.assertFalse(summary["budget_equivalence"]["actual_spending_equivalence_established"])
        self.assertEqual(summary["budget_equivalence"]["requests_with_unknown_cost"], 1)
        self.assertEqual(summary["new_physical_generation_cost"]["calls"], 1688)

    def test_missing_loading_cost_remains_unknown(self):
        plan, panels, original = fixture()
        summary = panels["panel-02"]
        summary["physical_generation_cost"]["loading_seconds"] = None
        for row in summary["per_question"]:
            row["additional_cost"]["loading_seconds"] = None
        result = quick(plan, panels, original)
        self.assertIsNone(result["new_physical_generation_cost"]["loading_seconds"])

    def test_original_gain_recurrence_is_retrospective_and_includes_failures(self):
        plan, panels, original = fixture()
        qid = "full-v1-algebra-development-03"
        set_outcome(panels["panel-03"], "self_revision", qid, False)
        summary = quick(plan, panels, original)
        selected = summary["original_gain_recurrence"]
        self.assertEqual(selected["selected_questions"], 3)
        case = next(row for row in selected["questions"] if row["question_id"] == qid)
        self.assertEqual(case["additional_panels_with_self_only_advantage"], 1)
        self.assertFalse(case["panels"]["panel-03"]["self_only_advantage"])
        self.assertIn("not_a_new_primary", selected["role"])

    def test_bad_identity_group_reference_flags_or_double_initial_cost_are_rejected(self):
        plan, panels, original = fixture()
        with self.assertRaisesRegex(ValueError, "Both declared"):
            quick(plan, {"panel-02": panels["panel-02"]}, original)
        bad = copy.deepcopy(panels)
        bad["panel-03"]["panel_id"] = "panel-02"
        with self.assertRaisesRegex(ValueError, "panel identity"):
            quick(plan, bad, original)
        for key, value in (("group_id", "wrong"), ("gold_fraction", "999"), ("correct", False)):
            bad = copy.deepcopy(panels)
            row = next(row for row in bad["panel-02"]["per_question"] if row["correct"])
            row[key] = value
            with self.assertRaises(ValueError):
                quick(plan, bad, original)
        bad = copy.deepcopy(panels)
        bad["panel-02"]["physical_generation_cost"]["calls"] += 100
        with self.assertRaisesRegex(ValueError, "shared initialization once"):
            quick(plan, bad, original)

    def test_reports_are_deterministic_and_include_all_three_panel_rows(self):
        plan, panels, original = fixture()
        with patch.object(analysis, "BOOTSTRAP_DRAWS", 12):
            first = analysis.aggregate_bytes(plan, panels, original)
            second = analysis.aggregate_bytes(copy.deepcopy(plan), copy.deepcopy(panels), copy.deepcopy(original))
        self.assertEqual(first, second)
        self.assertEqual(set(first), {"replication-summary.json", "replication-comparisons.csv", "replication-per-question.csv"})
        summary = json.loads(first["replication-summary.json"])
        self.assertEqual(len(summary["per_question"]), 600)
        self.assertEqual(summary["input_binding"], plan["original_panel_reference"])

    def test_panel_report_preserves_base_scoring_and_rejects_cross_panel_data(self):
        from experiments.token_budget_replication import protocol
        plan = protocol.load_plan("panel-02")
        tasks = {task["id"]: task for task in plan["tasks_snapshot"]}
        answers = []
        while True:
            call = protocol.next_call(plan, answers)
            if call is None:
                break
            raw = {"model": "llama3.2:3b", "done": True, "done_reason": "stop",
                   "message": {"content": json.dumps({"explanation": "Use the givens", "expression": "1/2"})},
                   "prompt_eval_count": 1100, "eval_count": 100, "load_duration": 1000}
            answer = protocol.evaluate_call(call, raw, tasks[call["question_id"]])
            answers.append({**answer, "elapsed_seconds": 1.0})
        with patch.object(analysis.frozen, "BOOTSTRAP_DRAWS", 12):
            payloads = analysis.report_bytes(plan, answers)
            base = analysis.frozen.report_bytes(plan, answers)
        summary = json.loads(payloads["summary.json"])
        self.assertEqual(summary["panel_id"], "panel-02")
        self.assertEqual(summary["comparisons"], json.loads(base["summary.json"])["comparisons"])
        self.assertEqual(payloads["comparisons.csv"], base["comparisons.csv"])
        answers[0]["panel_id"] = "panel-03"
        with self.assertRaisesRegex(ValueError, "different or missing"):
            analysis.report_bytes(plan, answers)


if __name__ == "__main__":
    unittest.main()
