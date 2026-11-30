"""Independent semantic/reference audit of the prospective long-horizon bank."""

from contextlib import redirect_stdout
import copy
from fractions import Fraction
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from calculator import evaluate_expression
from multi_agent_protocol import evaluate_response


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("long_horizon_independent_bank_audit",
    ROOT / "analysis/long_horizon_design/audit_bank.py")
audit = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(audit)


class LongHorizonReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = json.loads(audit.BANK.read_text(encoding="utf-8"))
        cls.tasks = cls.manifest["tasks"]

    def task(self, template, variant=1):
        return next(row for row in self.tasks
                    if row["template_id"] == template and row["variant_index"] == variant)

    def test_all_eighty_references_use_inputs_without_generator_gold_or_witness(self):
        self.assertEqual(len(self.tasks), 80)
        covered = set()
        for task in self.tasks:
            with self.subTest(question=task["id"]):
                derived = audit.derive(task)
                self.assertIsInstance(derived, Fraction)
                self.assertEqual(derived, Fraction(task["gold_fraction"]))
                self.assertEqual(derived, evaluate_expression(task["reference_expression"]))
                copied = copy.deepcopy(task)
                for field in ("gold_fraction", "reference_expression", "witness_expression"):
                    copied[field] = "PRIVATE_REFERENCE_MUST_NOT_BE_READ"
                self.assertEqual(audit.derive(copied), derived)
                covered.add((task["family"], task["template_id"]))
        self.assertEqual(len(covered), 40)

    def test_corrupting_gold_and_witness_together_does_not_fool_audit(self):
        for family in audit.FAMILIES:
            changed = copy.deepcopy(self.manifest)
            task = next(row for row in changed["tasks"] if row["family"] == family)
            wrong = str(Fraction(task["gold_fraction"]) + 1)
            task.update(gold_fraction=wrong, reference_expression=wrong, witness_expression=wrong)
            with self.subTest(family=family), tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "mutant-bank.json"
                path.write_text(json.dumps(changed), encoding="utf-8")
                with patch.object(audit, "BANK", path), self.assertRaisesRegex(ValueError, "Independent reference mismatch"):
                    audit.audit()

    def test_prompt_numbers_information_set_and_query_are_bound(self):
        mutations = (
            ("adaptive_urn_switch", "3 red and 5 blue", "4 red and 5 blue"),
            ("latent_sample_size_posterior", "count remains hidden", "count is also reported"),
            ("latent_replacement_protocol", "N draws twice without replacement", "N draws twice with replacement"),
            ("shared_fault_mode", "P(A+|Y=1)=4/5", "P(A+|Y=1)=3/5"),
            ("joint_state_type", "BOTH Y=1 and type A was chosen", "only Y=1"),
            ("smoothing_initial", "What is P(Y1=1|A+,B+)", "What is P(Y2=1|A+,B+)"),
            ("reciprocal_difference_product", "1/y-1/x=5/36", "1/y-1/x=5/35"),
            ("inverse_second_order_recurrence", "2*a_(n+1)+3*a_n", "3*a_(n+1)+3*a_n"),
            ("gauge_compression", "absolute pressure equals gauge plus atmospheric pressure", "absolute pressure equals gauge minus atmospheric pressure"),
            ("lifting_turns", "turns as a continuous quantity", "turns as an integer quantity"),
            ("accelerated_motion", "distance does it travel in kilometres", "distance does it travel in metres"),
        )
        for template, before, after in mutations:
            task = copy.deepcopy(self.task(template))
            self.assertIn(before, task["prompt"])
            task["prompt"] = task["prompt"].replace(before, after)
            with self.subTest(template=template), self.assertRaisesRegex(ValueError, "Prompt"):
                audit.derive(task)

    def test_semantic_inputs_cannot_silently_drift_away_from_prompt(self):
        task = copy.deepcopy(self.task("general_two_by_two"))
        task["generator_params"]["u"] += 1
        with self.assertRaisesRegex(ValueError, "Prompt"):
            audit.derive(task)
        for template, key, value in (("expected_matching_pairs", "draws", 5),
                                     ("capped_both_colors_expectation", "cap", 4),
                                     ("positions_given_total_red", "total_red", 3)):
            task = copy.deepcopy(self.task(template))
            task["generator_params"][key] = value
            with self.subTest(template=template), self.assertRaisesRegex(ValueError, "Prompt"):
                audit.derive(task)

    def test_six_expectations_are_not_probability_range_gated(self):
        expected = {"expected_matching_pairs", "capped_both_colors_expectation", "distinct_individuals_replacement"}
        rows = [row for row in self.tasks if row["template_id"] in expected]
        self.assertEqual(len(rows), 6)
        for task in rows:
            self.assertFalse(task["probability"])
            self.assertGreater(audit.derive(task), 1)
            response = {"message": {"content": json.dumps({"explanation": "Exact expectation.",
                "expression": task["reference_expression"]})}}
            self.assertTrue(evaluate_response(response, False)["eligible"])
            self.assertFalse(evaluate_response(response, True)["eligible"])
            with self.assertRaisesRegex(ValueError, "Probability flag"):
                audit.derive({**task, "probability": True})

    def test_sampling_enumeration_has_independently_known_boundaries(self):
        without = audit.color_paths((1, 1), 2)
        with_replacement = audit.color_paths((1, 1), 2, replacement=True)
        event = lambda path: path == (0, 0)
        self.assertEqual(audit.conditional(without, event), 0)
        self.assertEqual(audit.conditional(with_replacement, event), Fraction(1, 4))
        self.assertEqual(audit.reasoning("marked_ball_given_any_red", {"red": 1, "blue": 1}, ""), 1)
        self.assertEqual(audit.reasoning("latent_replacement_protocol",
            {"red": 1, "blue": 1, "probability_replacement": "1/2"}, ""), 1)
        with self.assertRaisesRegex(ValueError, "zero probability"):
            audit.conditional(without, event, lambda path: False)

    def test_missingness_fault_and_majority_have_distinct_information_semantics(self):
        p = audit.normalize({"prior_y1": "2/7", "sensitivity": "4/5", "false_positive": "1/10",
                             "report_given_positive": "1/3", "report_given_negative": "1/3"})
        self.assertEqual(audit.evidence("informative_missing_report", p, ""), Fraction(2, 7))
        p.update(fault_probability="0", sensitivity_2="4/5", false_positive_2="1/10")
        self.assertEqual(audit.evidence("shared_fault_mode", p, ""), 0)
        p.update(fault_probability="1")
        self.assertEqual(audit.evidence("shared_fault_mode", p, ""), 1)
        chance = audit.normalize({"prior_y1": "2/7", "sensitivity": "1/2", "false_positive": "1/2"})
        self.assertEqual(audit.evidence("majority_decision_accuracy", chance, ""), Fraction(1, 2))

    def test_second_order_recurrence_and_piecewise_solution_domain_are_exercised(self):
        self.assertNotIn("inverse_affine_recurrence", {row["template_id"] for row in self.tasks})
        self.assertEqual(audit.derive(self.task("inverse_second_order_recurrence")), 4)
        self.assertEqual(audit.derive(self.task("inverse_second_order_recurrence", 2)), 5)
        self.assertEqual(audit.derive(self.task("absolute_roots_positive_sum")), 8)
        self.assertEqual(audit.derive(self.task("absolute_roots_positive_sum", 2)), 14)
        with self.assertRaisesRegex(ValueError, "uniquely determine"):
            audit.solve_linear([[1, 2], [2, 4]], [3, 6])

    def test_dimensional_conventions_and_fractional_turns_are_exercised(self):
        self.assertEqual(audit.derive(self.task("layered_echo")), 150)
        self.assertEqual(audit.derive(self.task("gauge_compression")), 200)
        turns = audit.derive(self.task("lifting_turns", 2))
        self.assertEqual(turns, Fraction(75, 8))
        self.assertNotEqual(turns.denominator, 1)
        self.assertEqual(audit.derive(self.task("duty_cycle_energy")), 30)

    def test_novelty_is_reviewed_and_close_transfers_are_candid(self):
        result = audit.audit()
        self.assertEqual(result["novelty_group_counts"], {"distinct_dependency": 26, "close_transfer": 14})
        self.assertEqual(result["novelty_question_counts"], {"distinct_dependency": 52, "close_transfer": 28})
        self.assertEqual(result["prior_prompt_duplicates"], 0)
        self.assertEqual(result["reused_prior_group_ids"], 0)
        self.assertIn("not proof", result["novelty_scope"])
        self.assertEqual(len(result["reviewed_groups"]), 40)
        self.assertTrue(all(row["independent_method"] and row["independent_novelty_review"]
                            for row in result["reviewed_groups"]))

    def test_saved_audit_reproduces_exact_bytes(self):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(audit.main(["--check"]), 0)


if __name__ == "__main__":
    unittest.main()
