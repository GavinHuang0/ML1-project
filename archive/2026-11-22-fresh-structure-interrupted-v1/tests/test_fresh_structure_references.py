"""Independent pre-inference reference, semantics and novelty audit of the new bank."""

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
SPEC = importlib.util.spec_from_file_location("fresh_bank_independent_audit",
    ROOT / "analysis/fresh_structure_design/audit_bank.py")
audit = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(audit)


class FreshStructureReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = json.loads(audit.BANK.read_text())
        cls.tasks = cls.manifest["tasks"]

    def test_all_eighty_answers_derive_from_semantics_without_generator_or_witness(self):
        self.assertEqual(len(self.tasks), 80)
        covered = set()
        for task in self.tasks:
            with self.subTest(question=task["id"]):
                derived = audit.derive(task)
                self.assertEqual(derived, Fraction(task["gold_fraction"]))
                self.assertEqual(derived, evaluate_expression(task["reference_expression"]))
                copied = copy.deepcopy(task)
                copied["gold_fraction"] = "PRIVATE_GOLD_NOT_NUMERIC"
                copied["reference_expression"] = "PRIVATE_WITNESS_NOT_NUMERIC"
                self.assertEqual(audit.derive(copied), derived)
                covered.add((task["family"], task["template_id"]))
        self.assertEqual(len(covered), 40)

    def test_changing_gold_and_calculator_witness_together_cannot_fool_audit(self):
        for family in audit.FAMILIES:
            changed = copy.deepcopy(self.manifest)
            task = next(row for row in changed["tasks"] if row["family"] == family)
            wrong = str(Fraction(task["gold_fraction"]) + 1)
            task.update(gold_fraction=wrong, reference_expression=wrong)
            with self.subTest(family=family), tempfile.TemporaryDirectory() as directory:
                path = Path(directory) / "mutant-bank.json"
                path.write_text(json.dumps(changed))
                with patch.object(audit, "BANK", path), self.assertRaisesRegex(ValueError, "Independent answer mismatch"):
                    audit.audit()

    def test_prompt_math_and_critical_assumptions_are_checked_independently(self):
        mutations = (
            ("replacement_count", "3 red", "4 red"),
            ("asymmetric_positive", "P(Y=1)=1/5", "P(Y=1)=2/5"),
            ("mobius_inverse", "13/9", "14/9"),
            ("same_reinforcement", "same color", "opposite color"),
            ("dependent_pair", "Do not assume conditional independence", "Assume conditional independence"),
            ("selective_return", "other sampled ball stays out", "other sampled ball is returned"),
            ("gas_state", "C+273.15", "C+273"),
        )
        for slug, old, new in mutations:
            task = copy.deepcopy(next(row for row in self.tasks if row["template_id"] == slug))
            self.assertIn(old, task["prompt"])
            task["prompt"] = task["prompt"].replace(old, new)
            with self.subTest(template=slug), self.assertRaises(ValueError):
                audit.derive(task)

    def test_expectations_are_not_probability_range_gated(self):
        expectations = [row for row in self.tasks if row["template_id"] in
                        {"capped_first_red_expectation", "expected_distinct_colors"}]
        self.assertEqual(len(expectations), 4)
        for task in expectations:
            self.assertFalse(task["probability"])
            self.assertGreater(audit.derive(task), 1)
            raw = {"message": {"content": json.dumps({"explanation": "Exact finite expectation.",
                                                      "expression": task["reference_expression"]})}}
            self.assertTrue(evaluate_response(raw, False)["eligible"])
            self.assertFalse(evaluate_response(raw, True)["eligible"])
            changed = {**task, "probability": True}
            with self.assertRaisesRegex(ValueError, "expectation"):
                audit.derive(changed)

    def test_independent_sampling_enumerator_has_known_mechanism_boundaries(self):
        same = audit.draw_paths((1, 1), 2, replace=True, reinforce=1)
        opposite = audit.draw_paths((1, 1), 2, replace=True, reinforce=1, opposite=True)
        self.assertEqual(audit.event_probability(same, lambda path: path == (0, 0)), Fraction(1, 3))
        self.assertEqual(audit.event_probability(opposite, lambda path: path == (0, 0)), Fraction(1, 6))
        self.assertEqual(audit.reasoning("selective_return", {"red": 1, "blue": 1}, ""), 1)
        with self.assertRaisesRegex(ValueError, "zero probability"):
            audit.event_probability(audit.draw_paths((1, 1), 1), lambda path: True, lambda path: False)

    def test_latent_sensor_enumeration_respects_informationless_channel(self):
        params = {"prior": "2/7", "sensitivity": "4/5", "false_positive": "1/10", "flip": "1/2"}
        self.assertEqual(audit.evidence("noisy_channel", params, ""), Fraction(2, 7))
        self.assertEqual(audit.sensor_joint(Fraction(2, 7), [(Fraction(1, 2), Fraction(1, 2))],
                         lambda readings: readings == (1,), lambda state, readings: state == 1), Fraction(2, 7))

    def test_bottleneck_variants_bind_different_stages_and_river_reconstruction_is_physical(self):
        rows = [row for row in self.tasks if row["template_id"] == "two_stage_bottleneck"]
        first, second = [row["generator_params"] for row in rows]
        self.assertLess(Fraction(first["stage_a_items_per_hour"], 60), first["stage_b_items_per_minute"])
        self.assertGreater(Fraction(second["stage_a_items_per_hour"], 60), second["stage_b_items_per_minute"])
        self.assertEqual({row["template_id"] for row in self.tasks if row["template_id"] == "opposing_meet"}, set())
        river = [row for row in self.tasks if row["template_id"] == "river_current_inference"]
        self.assertEqual(len(river), 2)
        for task in river:
            self.assertGreater(audit.derive(task), 0)

    def test_novelty_classes_are_prospective_and_close_transfer_is_explicit(self):
        result = audit.audit()
        self.assertEqual(result["novelty_group_counts"], {"distinct_dependency": 36, "close_transfer": 4})
        self.assertEqual(result["novelty_question_counts"], {"distinct_dependency": 72, "close_transfer": 8})
        self.assertEqual(result["exact_prompt_duplicates_with_prior"], 0)
        self.assertEqual(result["reused_group_ids"], 0)
        self.assertIn("not proof", result["novelty_scope"])
        close = {row["template_id"] for row in self.tasks if row["novelty_class"] == "close_transfer"}
        self.assertEqual(close, {"dependent_pair", "line_interpolation", "delayed_overtake", "rain_collection"})

    def test_saved_pre_inference_audit_reproduces_exact_bytes(self):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(audit.main(["--check"]), 0)


if __name__ == "__main__":
    unittest.main()
