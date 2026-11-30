"""Exact arithmetic prevents posthoc diagnostics repeating frozen float ties."""

from fractions import Fraction
import unittest
from unittest.mock import patch

from analysis.long_horizon_results import audit


class LongHorizonResultAuditTests(unittest.TestCase):
    def test_equal_correctness_selects_earliest_round_despite_binary_residue(self):
        candidates = [{"round": 0, "correct": 15, "outcomes": 80},
                      {"round": 1, "correct": 17, "outcomes": 80, "floating_accuracy": .2125},
                      {"round": 7, "correct": 17, "outcomes": 80, "floating_accuracy": .21250000000000002}]
        self.assertGreater(candidates[2]["floating_accuracy"], candidates[1]["floating_accuracy"])
        result = audit.select_exact_zero_penalty(candidates)
        self.assertEqual(result["selected_round"], 1)
        self.assertEqual(result["tied_maximum_rounds"], [1, 7])
        self.assertEqual(result["maximum_accuracy_fraction"], "17/80")

    def test_real_accuracy_improvement_is_not_collapsed_into_a_tie(self):
        result = audit.select_exact_zero_penalty([{"round": 1, "correct": 17, "outcomes": 80},
                                                 {"round": 8, "correct": 18, "outcomes": 80}])
        self.assertEqual(result["selected_round"], 8)
        with self.assertRaises(ValueError):
            audit.select_exact_zero_penalty([{"round": 1, "correct": 81, "outcomes": 80}])

    def test_bootstrap_exact_zero_stays_zero_and_pairs_seed_sums(self):
        tasks = [{"family": family, "group_id": family + str(group)} for family in ("algebra", "units")
                 for group in range(2) for variant in range(2)]
        # Across-panel opposing effects are already summed to zero per task.
        with patch.object(audit.frozen, "BOOTSTRAP_DRAWS", 8):
            result = audit._metric(tasks, [0] * len(tasks))
        self.assertEqual(result["interval_95"], [0, 0])
        self.assertEqual(result["interval_95_fractions"], ["0", "0"])
        self.assertEqual(result["estimate_fraction"], "0")
        saved_float_upper = -2.7755575615628914e-17
        self.assertLess(saved_float_upper, 0)
        self.assertFalse(result["interval_strictly_negative"])
        self.assertFalse(result["interval_strictly_positive"])

    def test_unequal_family_sizes_use_macro_not_raw_rate(self):
        tasks = [{"family": "algebra", "group_id": "a"}] * 2 + [
                 {"family": "units", "group_id": "u1"}] * 2 + [{"family": "units", "group_id": "u2"}] * 2
        with patch.object(audit.frozen, "BOOTSTRAP_DRAWS", 8):
            result = audit._metric(tasks, [2, 2, 0, 0, 0, 0])
        self.assertEqual(Fraction(result["estimate_fraction"]), Fraction(1, 2))
        self.assertEqual(result["interval_95_fractions"], ["1/2", "1/2"])


if __name__ == "__main__":
    unittest.main()
