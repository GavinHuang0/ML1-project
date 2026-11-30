"""Paired candidate-count, voter, cost and uncertainty contracts."""

import copy
import csv
import io
import json
import unittest
from unittest.mock import patch

from experiments.three_arm_study import analysis


def fixture():
    tasks = [{"id": f"fixture-{f}-{g}-{v}", "family": f, "group_id": f"fixture-{f}-{g}",
              "split": "confirmation", "gold_fraction": "1/2", "probability": f in ("reasoning", "evidence")}
             for f in analysis.FAMILIES for g in range(2) for v in range(2)]
    manifest = {"study_id": "fixture", "tasks_snapshot": tasks,
                "protocol_snapshot": {"rounds": 8, "num_agents": 5,
                    "arms": list(analysis.ARMS), "panel_ids": list(analysis.PANEL_IDS)}}
    answers, warmups = [], []
    for panel in analysis.PANEL_IDS:
        warmups.append({"type": "preload", "panel_id": panel, "warm_session_id": panel,
                        "call_index_before": len(answers), "elapsed_seconds": 2., "operational_seconds": 2.,
                        "raw": {"load_duration": 2_000_000_000}})
        panel_index = 0
        for task in tasks:
            for arm, r in [("shared", 0), *[(a, r) for r in range(1, 9) for a in analysis.ARMS]]:
                for agent in range(5):
                    value = "1/2" if arm in ("self_revision", "independent") else "0"
                    answers.append({"panel_id": panel, "call_index": len(answers), "panel_call_index": panel_index,
                        "question_id": task["id"], "family": task["family"], "group_id": task["group_id"],
                        "split": "confirmation", "arm": arm, "round": r, "agent_id": agent,
                        "warm_session_id": panel, "elapsed_seconds": 1., "operational_seconds": 1.25,
                        "voting_seconds": {"current_round": .1, "accumulated": .2} if agent == 4 else {},
                        "raw": {"prompt_eval_count": 10, "eval_count": 2, "load_duration": 1_000_000,
                                "done_reason": "stop"},
                        "response": {"eligible": True, "computed_fraction": value, "json_valid": True,
                                     "required_fields_valid": True, "calculator_success": True,
                                     "within_explanation_bound": True, "probability_in_range": True}})
                    panel_index += 1
    return manifest, answers, warmups


def report(*args):
    with patch.object(analysis, "BOOTSTRAP_DRAWS", 16):
        return analysis.report_bytes(*args)


class ThreeArmAnalysisTests(unittest.TestCase):
    def test_primary_and_five_prespecified_secondary_endpoints(self):
        m, a, w = fixture()
        s = json.loads(report(m, a, w)["summary.json"])
        self.assertEqual(s["primary_contrast"]["contrast"], "communication_minus_self_revision")
        self.assertEqual(s["primary_endpoint"], {"round": 8, "voter": "current_round"})
        self.assertEqual(s["primary_contrast"]["metric"]["estimate"], -1)
        self.assertEqual(len(s["secondary_endpoint_family"]), 5)
        self.assertTrue(all("interval_99_bonferroni_secondary_family" in r["metric"] for r in s["secondary_endpoint_family"]))
        self.assertNotIn("interval_99_bonferroni_secondary_family", s["primary_contrast"]["metric"])
        self.assertFalse(s["selection_performed"])
        self.assertFalse(s["interpretation_checks"]["equivalence_test_performed"])

    def test_shared_initial_once_physically_and_selected_voter_time(self):
        m, a, w = fixture()
        s = json.loads(report(m, a, w)["summary.json"])
        n = len(m["tasks_snapshot"]) * 3
        self.assertEqual(s["question_panel_outcomes"], n)
        self.assertEqual(s["physical_generation_cost"]["calls"], n * 125)
        self.assertEqual(s["initial_generation_cost"]["calls"], n * 5)
        r8 = {r["voter"]: r for r in s["comparisons"] if r["arm"] == "independent" and r["round"] == 8}
        self.assertEqual(r8["current_round"]["logical_cost"]["calls"], n * 45)
        self.assertAlmostEqual(r8["current_round"]["mean_cost_per_question_panel"]["operational_seconds"], 45 * 1.25 + 9 * .1)
        self.assertAlmostEqual(r8["accumulated"]["mean_cost_per_question_panel"]["operational_seconds"], 45 * 1.25 + 9 * .2)

    def test_current_tie_abstains_accumulation_retains_older_votes(self):
        m, a, w = fixture()
        question = m["tasks_snapshot"][0]["id"]
        subset = [r for r in a if r["question_id"] == question and r["panel_id"] == "panel-01"
                  and r["arm"] == "independent" and r["round"] == 8]
        for row, value in zip(subset, ["1/2", "1/2", "0", "0", None]):
            row["response"]["computed_fraction"] = value
            row["response"]["eligible"] = value is not None
        rows = list(csv.DictReader(io.StringIO(report(m, a, w)["per_question.csv"].decode())))
        chosen = {r["voter"]: r for r in rows if r["question_id"] == question and r["panel_id"] == "panel-01"
                  and r["arm"] == "independent" and r["round"] == "8"}
        self.assertEqual(chosen["current_round"]["abstention_reason"], "tied_plurality")
        self.assertEqual(chosen["current_round"]["candidate_count"], "5")
        self.assertEqual(chosen["accumulated"]["candidate_count"], "45")
        self.assertEqual(chosen["accumulated"]["answer"], "1/2")

    def test_opposite_panel_effects_remain_paired_and_zero_exact(self):
        m, a, w = fixture()
        for row in a:
            if row["round"] == 8 and row["arm"] in ("communication", "self_revision"):
                correct = row["panel_id"] == "panel-03" or (row["arm"] == "communication") == (row["panel_id"] == "panel-01")
                row["response"]["computed_fraction"] = "1/2" if correct else "0"
        s = json.loads(report(m, a, w)["summary.json"])
        metric = s["primary_contrast"]["metric"]
        self.assertEqual(metric["estimate_fraction"], "0")
        self.assertEqual(metric["interval_95_fractions"], ["0", "0"])
        self.assertFalse(s["bootstrap"]["seed_panels_resampled"])
        self.assertFalse(s["interpretation_checks"]["primary_interval_strictly_favors_communication"])

    def test_missing_extra_arm_or_unmatched_warmup_rejected(self):
        m, a, w = fixture()
        with self.assertRaisesRegex(ValueError, "complete trajectories"):
            report(m, a[:-1], w)
        bad = copy.deepcopy(a)
        bad[-1]["warm_session_id"] = "absent"
        with self.assertRaisesRegex(ValueError, "warm session"):
            report(m, bad, w)

    def test_unknown_attempt_cost_does_not_become_zero_cost(self):
        m, a, w = fixture()
        m["uncertain_request_history"] = [{"call_index": 10}]
        s = json.loads(report(m, a, w)["summary.json"])
        self.assertFalse(s["cost_accounting_complete"])
        self.assertEqual(s["unknown_request_count"], 1)
        self.assertEqual(s["physical_cost_scope"], "measured_returned_work_only")


if __name__ == "__main__":
    unittest.main()
