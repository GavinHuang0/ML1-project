"""Fresh-template bank/export integrity; references have a separate auditor."""

from collections import Counter
from contextlib import redirect_stdout, redirect_stderr
import copy
from fractions import Fraction
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from calculator import evaluate_expression
from experiments.fresh_structure_study import bank


class FreshStructureBankTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest=bank.generate_manifest()

    def test_balanced_distinct_templates_with_two_numeric_variants(self):
        tasks=bank.validate_manifest(self.manifest)
        self.assertEqual(len(tasks),80)
        self.assertEqual(Counter(t["family"] for t in tasks),Counter({f:20 for f in bank.FAMILIES}))
        self.assertEqual(set(Counter(t["group_id"] for t in tasks).values()),{2})
        self.assertEqual(len({t["group_id"] for t in tasks}),40)
        for family in bank.FAMILIES:
            self.assertEqual(len({t["template_id"] for t in tasks if t["family"]==family}),10)
        self.assertTrue(all(t["split"]=="confirmation" for t in tasks))
        self.assertTrue(all(len(t["novelty"]["rationale"])>40 for t in tasks))
        self.assertEqual(Counter(t["novelty_class"] for t in tasks),
                         Counter(distinct_dependency=72,close_transfer=8))
        old_groups={t["group_id"] for t in json.loads((bank.ROOT/"config/full_benchmark.json").read_text())["tasks"]}
        for t in tasks:
            self.assertTrue(set(t["novelty"]["related_old_group_ids"])<=old_groups)
            self.assertTrue(t["required_operations"])
        self.assertNotIn("opposing_meet",{t["template_id"] for t in tasks})
        self.assertIn("river_current_inference",{t["template_id"] for t in tasks})

    def test_unchanged_calculator_exactly_executes_all_reference_expressions(self):
        for t in self.manifest["tasks"]:
            with self.subTest(task=t["id"]):
                self.assertEqual(evaluate_expression(t["reference_expression"]),Fraction(t["gold_fraction"]))
                if t["probability"]:self.assertTrue(0<=Fraction(t["gold_fraction"])<=1)
        expectation=[t for t in self.manifest["tasks"] if t["template_id"] in
                     ("capped_first_red_expectation","expected_distinct_colors")]
        self.assertTrue(all(not t["probability"] and Fraction(t["gold_fraction"])>1 for t in expectation))

    def test_deterministic_manifest_and_question_exports_have_no_reference_fields(self):
        self.assertEqual(bank.json_bytes(self.manifest),bank.DEFAULT_PATH.read_bytes())
        self.assertEqual(bank.json_bytes(bank.generate_manifest()),bank.DEFAULT_PATH.read_bytes())
        export=bank.question_export(self.manifest)
        self.assertEqual(bank.json_bytes(export),bank.QUESTION_PATH.read_bytes())
        self.assertEqual(bank.question_markdown(self.manifest),bank.QUESTION_DOC.read_bytes())
        self.assertEqual(len(export["questions"]),80)
        for question in export["questions"]:
            self.assertFalse(set(question)&{"gold_fraction","reference_expression","generator_params"})

    def test_references_prompt_and_cohort_tampering_rejected(self):
        for field,value in [("gold_fraction","999"),("prompt","Changed question"),
                            ("split","development"),("group_id","old-group")]:
            changed=copy.deepcopy(self.manifest);changed["tasks"][0][field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):bank.validate_manifest(changed)

    def test_creation_refuses_existing_destinations_and_check_does_not_write(self):
        out,err=io.StringIO(),io.StringIO()
        before=bank.DEFAULT_PATH.read_bytes()
        with redirect_stdout(out),redirect_stderr(err):
            self.assertEqual(bank.main(["--write"]),1)
            self.assertEqual(bank.main(["--check"]),0)
        self.assertEqual(bank.DEFAULT_PATH.read_bytes(),before)
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            with patch.object(bank,"DEFAULT_PATH",root/"bank.json"),patch.object(bank,"QUESTION_PATH",root/"questions.json"),patch.object(bank,"QUESTION_DOC",root/"questions.md"),redirect_stdout(out),redirect_stderr(err):
                self.assertEqual(bank.main(["--write"]),0)
                self.assertEqual(bank.main(["--write"]),1)
                self.assertEqual(bank.main(["--check"]),0)


if __name__=="__main__":unittest.main()
