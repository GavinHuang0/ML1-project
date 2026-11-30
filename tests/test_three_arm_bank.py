"""Prospective bank integrity and independent semantic reference checks."""

import ast
from collections import Counter
from contextlib import redirect_stderr, redirect_stdout
import copy
from fractions import Fraction as F
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from calculator import evaluate_expression
from experiments.three_arm_study import bank
from analysis.three_arm_design import audit_bank as audit


class ThreeArmBankTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.manifest=bank.generate_manifest();cls.tasks=cls.manifest["tasks"]
    def task(self,slug,variant=1):return next(t for t in self.tasks if t["template_id"]==slug and t["variant_index"]==variant)

    def test_balanced_96_groups_and_two_paired_variants(self):
        tasks=bank.validate_manifest(self.manifest)
        self.assertEqual(len(tasks),192)
        self.assertEqual(Counter(t["family"] for t in tasks),Counter({family:48 for family in bank.FAMILIES}))
        self.assertEqual(Counter(Counter(t["group_id"] for t in tasks).values()),{2:96})
        self.assertEqual(len(self.manifest["source"]["template_inventory"]),96)
        for family in bank.FAMILIES:self.assertEqual(len({t["template_id"] for t in tasks if t["family"]==family}),24)
        for task in tasks:
            self.assertTrue(task["id"].startswith("three-arm-v1-"));self.assertTrue(task["group_id"].startswith("three-arm-v1-"))
            self.assertEqual(task["split"],"confirmation")
            self.assertEqual(task["cohort_role"],"new_outcome_unobserved_confirmation")
            self.assertEqual(task["novelty_class"]=="close_transfer",bool(task["related_old_group_ids"]))
            self.assertIn(task["structural_signature"],task["novelty_rationale"])
            self.assertLess(len(task["prompt"]),3000)
        self.assertIn("not proof",self.manifest["source"]["novelty_scope"])

    def test_prior_identities_and_complete_prompts_are_unused(self):
        old=[]
        for path in bank.PRIOR_PATHS:old.extend(json.loads(path.read_text(encoding="utf-8")).get("tasks",[]))
        for field in ("id","group_id","prompt"):
            self.assertFalse({t[field] for t in self.tasks}&{t.get(field) for t in old})
        old_groups={t.get("group_id") for t in old}
        self.assertTrue(all(set(t["related_old_group_ids"])<=old_groups for t in self.tasks))

    def test_witnesses_fit_the_unchanged_bounded_calculator(self):
        for task in self.tasks:
            with self.subTest(task=task["id"]):
                text=task["witness_expression"];nodes=list(ast.walk(ast.parse(text,mode="eval")))
                self.assertLessEqual(len(text),1000);self.assertLessEqual(len(nodes),200)
                self.assertFalse(any(isinstance(node,ast.Pow) for node in nodes))
                self.assertEqual(evaluate_expression(text),F(task["gold_fraction"]))
                if task["probability"]:self.assertTrue(0<=F(task["gold_fraction"])<=1)
        # Covariance and a quadratic minimum are intentionally signed quantities.
        self.assertLess(F(self.task("depletion_indicator_covariance")["gold_fraction"]),0)
        self.assertLess(F(self.task("quadratic_vertex_value")["gold_fraction"]),0)

    def test_every_independent_reference_uses_only_semantic_inputs(self):
        covered=set()
        for task in self.tasks:
            with self.subTest(task=task["id"]):
                derived=audit.derive(task);self.assertIsInstance(derived,F)
                self.assertEqual(derived,F(task["gold_fraction"]))
                copied=copy.deepcopy(task)
                for field in ("gold_fraction","reference_expression","witness_expression"):copied[field]="FORBIDDEN_PRIVATE_REFERENCE"
                self.assertEqual(audit.derive(copied),derived)
                covered.add((task["family"],task["template_id"]))
        self.assertEqual(len(covered),96)

    def test_coherent_answer_and_witness_corruption_does_not_fool_audit(self):
        for family in bank.FAMILIES:
            changed=copy.deepcopy(self.manifest);task=next(t for t in changed["tasks"] if t["family"]==family)
            wrong=str(F(task["gold_fraction"])+1)
            task.update(gold_fraction=wrong,witness_expression=wrong,reference_expression=wrong)
            with self.subTest(family=family),tempfile.TemporaryDirectory() as directory:
                path=Path(directory)/"mutant.json";path.write_text(json.dumps(changed),encoding="utf-8")
                with patch.object(audit,"BANK",path),self.assertRaisesRegex(ValueError,"Independent reference mismatch"):audit.audit()

    def test_semantics_and_prompt_drift_are_rejected_before_inference(self):
        for field,value in (("prompt","Altered information set"),("probability",True),("parameters",{}),("gold_fraction","999"),("split","development")):
            changed=copy.deepcopy(self.manifest);target=next(t for t in changed["tasks"] if t["template_id"]=="depletion_indicator_covariance");target[field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):bank.validate_manifest(changed)
        # A parameter mutation changes the independently derived answer as well.
        task=copy.deepcopy(self.task("bounded_congruence_solution"));before=audit.derive(task)
        for key in ("parameters","generator_params"):task[key]["residue_m"]=0
        self.assertNotEqual(audit.derive(task),before)

    def test_enumeration_boundaries_and_markov_stopping_identity(self):
        self.assertEqual(audit.cond(audit.paths((1,1),2),lambda t:t==(0,0)),0)
        self.assertEqual(audit.cond(audit.paths((1,1),2,True),lambda t:t==(0,0)),F(1,4))
        self.assertEqual(audit.reasoning("replacement_count_variance",{"red":F(0),"blue":F(4)}),0)
        self.assertEqual(audit.reasoning("depletion_indicator_covariance",{"red":F(1),"blue":F(1)}),-F(1,4))
        self.assertEqual(audit.reasoning("uncapped_both_colors_mean",{"red":F(1),"blue":F(1)}),3)
        self.assertEqual(audit.reasoning("uncapped_both_colors_mean",{"red":F(1),"blue":F(3)}),F(13,3))
        with self.assertRaisesRegex(ValueError,"Zero-probability"):audit.cond(audit.paths((1,1),2),lambda t:True,lambda t:False)

    def test_sensor_noise_missing_information_and_transition_boundaries(self):
        p={"prior":F(2,7),"sensitivity":F(4,5),"false_positive":F(1,10),"flip":F(1,2)}
        self.assertEqual(audit.evidence("flipped_majority_channel",p),F(2,7))
        p.update(sensitivity=F(1,2),false_positive=F(1,2))
        self.assertEqual(audit.evidence("exactly_two_of_three_posterior",p),F(2,7))
        self.assertEqual(audit.evidence("unanimous_hidden_sign",p),F(2,7))
        p.update(sensitivity=F(4,5),false_positive=F(1,10),alpha=F(0),beta=F(0))
        self.assertEqual(audit.evidence("posterior_transition_event",p),0)
        self.assertEqual(audit.evidence("two_time_state_equality",p),1)

    def test_replaced_algebra_groups_have_distinct_constraint_mechanisms(self):
        removed={"fourth_power_invariant","relative_squared_gap","reciprocal_square_sum","last_red_mean_rank","lens_image_height"}
        self.assertFalse(removed&{t["template_id"] for t in self.tasks})
        self.assertEqual(audit.derive(self.task("bounded_congruence_solution")),23)
        self.assertEqual(audit.derive(self.task("bounded_congruence_solution",2)),53)
        self.assertEqual(audit.derive(self.task("arithmetic_square_sum")),sum((2*j+1)**2 for j in range(3,14)))
        self.assertEqual(audit.derive(self.task("quadratic_integral_endpoint")),38)
        self.assertIn("You may use",self.task("quadratic_integral_endpoint")["prompt"])
        with self.assertRaisesRegex(ValueError,"uniquely"):audit.solve_linear([[1,2],[2,4]],[3,6])

    def test_dimensions_conversion_and_physical_feasibility(self):
        with self.assertRaisesRegex(ValueError,"dimensions"):audit.M+audit.SEC
        with self.assertRaisesRegex(ValueError,"dimensions"):audit.M.in_unit(audit.SEC)
        self.assertEqual(audit.derive(self.task("optical_two_material_time")),7)
        self.assertIn("never contact",self.task("thermal_gap_closure")["prompt"])
        p=audit.params(self.task("evaporating_reservoir_fill"));p["inflow_lph"]=0
        with self.assertRaisesRegex(ValueError,"never fills"):audit.units("evaporating_reservoir_fill",p)
        task=copy.deepcopy(self.task("optical_two_material_time"));original=audit.derive(task)
        for alias in ("parameters","generator_params"):
            task[alias]["length1_cm"]*=2;task[alias]["length2_cm"]*=2
        self.assertEqual(audit.derive(task),2*original)

    def test_frozen_bytes_and_questions_only_exports(self):
        self.assertEqual(bank.json_bytes(self.manifest),bank.DEFAULT_PATH.read_bytes())
        exported=bank.question_export(self.manifest)
        self.assertEqual(bank.json_bytes(exported),bank.QUESTION_PATH.read_bytes())
        self.assertEqual(bank.question_markdown(self.manifest),bank.QUESTION_DOC.read_bytes())
        self.assertEqual(len(exported["questions"]),192)
        forbidden={"gold_fraction","witness_expression","reference_expression","parameters","generator_params"}
        self.assertTrue(all(not(set(q)&forbidden) for q in exported["questions"]))
        self.assertEqual(audit.json_bytes(audit.audit()),audit.OUTPUT.read_bytes())

    def test_write_once_cli_and_read_only_checks(self):
        with redirect_stdout(io.StringIO()),redirect_stderr(io.StringIO()):
            self.assertEqual(bank.main(["--write"]),1);self.assertEqual(bank.main(["--check"]),0)
            self.assertEqual(audit.main(["--write"]),1);self.assertEqual(audit.main(["--check"]),0)
            with tempfile.TemporaryDirectory() as directory:
                root=Path(directory)
                with patch.object(bank,"DEFAULT_PATH",root/"bank.json"),patch.object(bank,"QUESTION_PATH",root/"questions.json"),patch.object(bank,"QUESTION_DOC",root/"questions.md"):
                    self.assertEqual(bank.main(["--write"]),0);self.assertEqual(bank.main(["--write"]),1);self.assertEqual(bank.main(["--check"]),0)


if __name__=="__main__":unittest.main()
