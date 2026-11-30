"""Exact envelope, validation isolation, family means and shared-cost checks."""

import copy
from fractions import Fraction as F
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

from experiments.full_study_supplement import analysis, runner


def candidate(round_index, error, tokens, seconds=None, arm="communication"):
    return {"round": round_index, "arm": arm, "candidate_id": f"{arm}:R{round_index}",
            "family_balanced_error": F(str(error)),
            "normalized_tokens": F(str(tokens)),
            "normalized_request_time": F(str(tokens if seconds is None else seconds)),
            "family_balanced_revision_tokens_per_question": F(str(tokens)),
            "family_balanced_revision_request_seconds_per_question": F(str(tokens if seconds is None else seconds))}


def summaries_fixture():
    summaries = {}
    # R0 is validation-worse than R3 at delta=0 but beats it at delta=0.02.
    for phase in analysis.PHASES:
        rows = []
        for arm in analysis.ARMS:
            for round_index in analysis.ROUNDS:
                for index in range(40):
                    correct_count = [13, 12, 13, 14][round_index] if phase == "validation" else [20, 24, 28, 32][round_index]
                    rows.append({"arm": arm, "round": round_index,
                                 "question_id": f"{phase}-{index}", "family": "one_family",
                                 "correct": index < correct_count,
                                 "revision_total_tokens": 100 * round_index,
                                 "revision_request_seconds": 2 * round_index,
                                 "cumulative_total_tokens": 50 + 100 * round_index,
                                 "cumulative_request_seconds": 1 + 2 * round_index,
                                 "revision_calls": 5 * round_index,
                                 "cumulative_calls": 5 + 5 * round_index})
        summaries[phase] = {"per_question": rows,
                            "source_generation_cost_including_initial_once":
                            {"unique_calls": 1400, "total_tokens": 26000,
                             "request_seconds": 520, "loading_seconds": 120}}
    calibration = {"references": {"token_reference": 100, "request_seconds_reference": 2}}
    curves = analysis.build_curves(summaries, calibration)
    candidates = [row for row in curves if row["phase"] == "validation" and row["arm"] == "communication"]
    selection = {"primary_round": 0,
                 "candidates": [{"round": row["round"], "objective": float(analysis.objective(row, ".02", ".5"))}
                                for row in candidates]}
    return summaries, calibration, selection


class ExactSensitivityTests(unittest.TestCase):
    def test_family_balanced_question_mean_not_pooled_or_family_total(self):
        rows = [{"family": "a", "cost": 10}, {"family": "b", "cost": 20},
                {"family": "b", "cost": 40}]
        self.assertEqual(analysis.family_mean(rows, "cost"), 20)
        self.assertNotEqual(analysis.family_mean(rows, "cost"), F(70, 3))
        self.assertEqual(analysis.family_mean([{"family": "a", "cost": .1},
                                               {"family": "b", "cost": .2}], "cost"), F(3, 20))

    def test_zero_cost_weight_and_exact_ties_prefer_fewer_rounds(self):
        candidates = [candidate(3, ".3", 4), candidate(2, ".3", 2), candidate(0, ".6", 0)]
        self.assertEqual(analysis.select_round(candidates, 0, ".5"), 2)
        self.assertEqual(analysis.select_round(candidates, ".15", 1), 0)
        self.assertEqual(analysis.winners(candidates, ".15", 1), [0, 2])
        self.assertEqual(analysis.select_round([candidate(3, ".1", 0), candidate(0, ".1", 0)], 10, 0), 0)

    def test_nonconsecutive_global_switch_and_nonoptimal_pairwise_ties(self):
        candidates = [candidate(0, ".6", 0), candidate(1, ".55", 3),
                      candidate(2, ".48", 2), candidate(3, ".3", 4)]
        result = analysis.break_even(candidates, ".5")
        intervals = result["optimal_intervals"]
        self.assertEqual([row["selected_round"] for row in intervals], [3, 0])
        self.assertEqual(intervals[0]["upper_delta"], F(3, 40))
        endpoint = next(row for row in result["optimal_endpoints"] if row["delta"] == F(3, 40))
        self.assertEqual(endpoint["optimal_rounds"], [0, 3])
        self.assertEqual(endpoint["selected_round"], 0)
        self.assertTrue(endpoint["global_switch"])
        pair02 = next(row for row in result["pairwise"] if (row["left_round"], row["right_round"]) == (0, 2))
        self.assertEqual(pair02["delta"], F(3, 50))
        self.assertEqual(pair02["sign"], "positive")
        self.assertFalse(pair02["globally_optimal_tie"])
        pair12 = next(row for row in result["pairwise"] if (row["left_round"], row["right_round"]) == (1, 2))
        self.assertEqual(pair12["delta"], F(-7, 100))
        self.assertEqual(pair12["domain"], "outside_nonnegative_domain")

    def test_parallel_and_coincident_lines_and_zero_endpoint(self):
        candidates = [candidate(0, ".4", 0), candidate(1, ".4", 0), candidate(2, ".5", 0)]
        result = analysis.break_even(candidates, 0)
        pair01, pair02, pair12 = result["pairwise"]
        self.assertEqual(pair01["case"], "coincident_all_delta")
        self.assertTrue(pair01["globally_optimal_tie"])
        self.assertEqual(pair02["case"], "parallel_no_tie")
        self.assertEqual(pair12["lower_objective_round_for_all_delta"], 1)
        self.assertEqual(result["optimal_endpoints"][0]["delta"], 0)
        self.assertEqual(result["optimal_endpoints"][0]["selected_round"], 0)
        self.assertEqual(result["optimal_intervals"][0]["optimal_rounds"], [0, 1])

    def test_zero_breakpoint_when_r0_and_later_have_equal_error(self):
        result = analysis.break_even([candidate(0, ".4", 0), candidate(2, ".4", 2)], 1)
        pair = result["pairwise"][0]
        self.assertEqual(pair["sign"], "zero")
        self.assertTrue(pair["globally_optimal_tie"])
        self.assertFalse(pair["global_switch"])
        self.assertEqual(result["optimal_endpoints"][0]["optimal_rounds"], [0, 2])
        self.assertEqual(result["optimal_intervals"][0]["selected_round"], 0)

    def test_pareto_duplicate_r0_is_one_pooled_alternative(self):
        candidates = [candidate(0, ".4", 0), candidate(0, ".4", 0, arm="self_revision"),
                      candidate(1, ".5", 2), candidate(2, ".3", 3, seconds=1)]
        result = analysis.pareto(candidates, "test", "pooled")
        self.assertEqual(len(result), 3)
        r0 = next(row for row in result if row["round"] == 0)
        self.assertEqual(r0["aliases"], ["self_revision:R0"])
        self.assertTrue(r0["pareto_efficient"])
        dominated = next(row for row in result if row["round"] == 1)
        self.assertFalse(dominated["pareto_efficient"])
        reason = next(row for row in dominated["dominance_reasons"] if row["dominator"] == "communication:R0")
        self.assertEqual(set(reason["strictly_better_metrics"]), set(analysis.PARETO_FIELDS))
        self.assertTrue(next(row for row in result if row["round"] == 2)["pareto_efficient"])

    def test_token_time_weights_can_select_different_rounds(self):
        candidates = [candidate(0, ".6", 0), candidate(1, ".3", 1, 5), candidate(3, ".2", 5, 1)]
        self.assertEqual(analysis.select_round(candidates, ".1", 1), 1)
        self.assertEqual(analysis.select_round(candidates, ".1", 0), 3)

    def test_grid_applies_validation_choice_to_both_test_arms_without_test_tuning(self):
        summaries, calibration, selection = summaries_fixture()
        result = analysis.analyze(summaries, calibration, selection)
        self.assertEqual(len(result["sensitivity"]), 15)
        self.assertEqual(len(result["validation_objectives"]), 60)
        self.assertEqual(len(result["curves"]), 24)
        self.assertEqual(result["primary_round_unchanged"], 0)
        self.assertEqual(result["actual_incurred_cost"][-1]["calls"], 4200)
        for row in result["sensitivity"]:
            self.assertEqual({endpoint["arm"] for endpoint in row["test_endpoints"]}, set(analysis.ARMS))
            self.assertTrue(all(endpoint["round"] == row["selected_round"] for endpoint in row["test_endpoints"]))
            self.assertFalse(row["test_retuning"])
        changed = copy.deepcopy(summaries)
        for row in changed["test"]["per_question"]:
            row["correct"] = not row["correct"]
        other = analysis.analyze(changed, calibration, selection)
        self.assertEqual([row["selected_round"] for row in result["sensitivity"]],
                         [row["selected_round"] for row in other["sensitivity"]])

    def test_reports_deterministic_and_exact_values_preserved(self):
        summaries, calibration, selection = summaries_fixture()
        result = analysis.analyze(summaries, calibration, selection)
        reports = analysis.report_bytes(result)
        self.assertEqual(reports, analysis.report_bytes(copy.deepcopy(result)))
        self.assertIn(b'"validation_objective_exact"', reports["summary.json"])
        self.assertEqual(len(reports), 11)

    def test_existing_output_refused_without_audit_or_overwrite(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            output = root / "existing"
            output.mkdir()
            sentinel = output / "sentinel"
            sentinel.write_bytes(b"unchanged")
            with patch.object(runner, "OUTPUT_ROOT", root), patch.object(runner, "compute") as compute:
                with self.assertRaisesRegex(ValueError, "already exists"):
                    runner.create_run(output=output)
                compute.assert_not_called()
            self.assertEqual(sentinel.read_bytes(), b"unchanged")


if __name__ == "__main__":
    unittest.main()
