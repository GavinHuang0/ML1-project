"""Prospective bank integrity; semantic references have a separate audit."""

import ast
from collections import Counter
from contextlib import redirect_stderr, redirect_stdout
import copy
from fractions import Fraction
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from calculator import evaluate_expression
from experiments.long_horizon_study import bank


class LongHorizonBankTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = bank.generate_manifest()

    def test_balanced_groups_and_candid_novelty_metadata(self):
        tasks = bank.validate_manifest(self.manifest)
        self.assertEqual(len(tasks), 80)
        self.assertEqual(Counter(t["family"] for t in tasks), Counter({f: 20 for f in bank.FAMILIES}))
        self.assertEqual(Counter(Counter(t["group_id"] for t in tasks).values()), {2: 40})
        self.assertEqual(Counter(t["novelty_class"] for t in tasks),
                         Counter(distinct_dependency=52, close_transfer=28))
        for family in bank.FAMILIES:
            self.assertEqual(len({t["template_id"] for t in tasks if t["family"] == family}), 10)
        for t in tasks:
            self.assertEqual(t["split"], "confirmation")
            self.assertGreater(len(t["novelty_rationale"]), 40)
            self.assertEqual(t["novelty_class"] == "close_transfer", bool(t["related_old_group_ids"]))
            self.assertEqual(t["parameters"], t["generator_params"])
            self.assertEqual(t["witness_expression"], t["reference_expression"])
            self.assertTrue(t["required_operations"])
        slugs = {t["template_id"] for t in tasks}
        self.assertIn("inverse_second_order_recurrence", slugs)
        self.assertNotIn("inverse_affine_recurrence", slugs)

    def test_no_prior_question_identity_or_prompt_reused(self):
        tasks = self.manifest["tasks"]
        old = []
        for name in ("config/full_benchmark.json", "config/fresh_structure_questions.json"):
            old.extend(json.loads((bank.ROOT / name).read_text(encoding="utf-8"))["tasks"])
        for field in ("id", "group_id", "prompt"):
            self.assertFalse({t[field] for t in tasks} & {t[field] for t in old})
        prior_groups = {t["group_id"] for t in old}
        for t in tasks:
            self.assertTrue(set(t["related_old_group_ids"]) <= prior_groups)

    def test_exact_witnesses_fit_unchanged_calculator_limits(self):
        for t in self.manifest["tasks"]:
            with self.subTest(task=t["id"]):
                expression = t["witness_expression"]
                self.assertLessEqual(len(expression), 1000)
                self.assertLessEqual(len(list(ast.walk(ast.parse(expression, mode="eval")))), 200)
                self.assertEqual(evaluate_expression(expression), Fraction(t["gold_fraction"]))
                if t["probability"]:
                    self.assertTrue(0 <= Fraction(t["gold_fraction"]) <= 1)
                else:
                    self.assertGreaterEqual(Fraction(t["gold_fraction"]), 0)

    def test_saved_bytes_are_deterministic_and_exports_have_no_answers(self):
        self.assertEqual(bank.json_bytes(self.manifest), bank.DEFAULT_PATH.read_bytes())
        self.assertEqual(bank.json_bytes(bank.generate_manifest()), bank.DEFAULT_PATH.read_bytes())
        export = bank.question_export(self.manifest)
        self.assertEqual(bank.json_bytes(export), bank.QUESTION_PATH.read_bytes())
        self.assertEqual(bank.question_markdown(self.manifest), bank.QUESTION_DOC.read_bytes())
        self.assertEqual(len(export["questions"]), 80)
        forbidden = {"gold_fraction", "witness_expression", "reference_expression", "parameters", "generator_params"}
        for question in export["questions"]:
            self.assertFalse(set(question) & forbidden)
        for field, value in [("gold_fraction", "999"), ("prompt", "Altered prompt"),
                             ("split", "development"), ("parameters", {})]:
            changed = copy.deepcopy(self.manifest)
            changed["tasks"][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                bank.validate_manifest(changed)

    def test_cli_refuses_overwrite_and_check_is_read_only(self):
        output, error = io.StringIO(), io.StringIO()
        before = bank.DEFAULT_PATH.read_bytes()
        with redirect_stdout(output), redirect_stderr(error):
            self.assertEqual(bank.main(["--write"]), 1)
            self.assertEqual(bank.main(["--check"]), 0)
        self.assertEqual(bank.DEFAULT_PATH.read_bytes(), before)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with patch.object(bank, "DEFAULT_PATH", root / "bank.json"), \
                    patch.object(bank, "QUESTION_PATH", root / "questions.json"), \
                    patch.object(bank, "QUESTION_DOC", root / "questions.md"), \
                    redirect_stdout(output), redirect_stderr(error):
                self.assertEqual(bank.main(["--write"]), 0)
                self.assertEqual(bank.main(["--write"]), 1)
                self.assertEqual(bank.main(["--check"]), 0)


if __name__ == "__main__":
    unittest.main()
