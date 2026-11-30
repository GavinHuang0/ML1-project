"""Offline representation, matched schedules, information flow and failure policy."""

from collections import Counter
import copy
from fractions import Fraction
import json
import unittest
from unittest.mock import patch

from calculator import CalculationError, evaluate_expression
from calculator_protocol import SYSTEM
from local_llm import OllamaError
from multi_agent_protocol import agent_seed
from run_format_followup import STRICT_SCHEMA, SchemaViolation
from experiments.expression_pilots import protocol as p


def raw_response(prediction=None, content=None, **fields):
    return {"model": "llama3.2:3b", "done": True, "done_reason": "stop",
            "prompt_eval_count": 100, "eval_count": 50,
            "message": {"role": "assistant", "content": content if content is not None else json.dumps(prediction)},
            **fields}


def literal(value):
    return {"kind": "literal", "value": value}


def binary(left, op, right):
    return {"kind": "binary", "left": left, "op": op, "right": right}


def snapshot(task, round_index, condition, arm, marker="snapshot"):
    return [{"question_id": task["id"], "round": round_index, "condition": condition,
             "arm": arm, "agent_id": agent,
             "response": {"explanation": f"{marker} agent {agent}", "expression": str(agent + 1),
                          "computed_fraction": str(agent + 1), "status": "eligible",
                          "fault_diagnostics": {"private": "DO_NOT_FORWARD"},
                          "gold_fraction": "DO_NOT_FORWARD"},
             "correct": True, "gold_fraction": "DO_NOT_FORWARD"}
            for agent in range(5)]


class ExpressionPilotProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plans = {name: p.load_plan(name) for name in p.PILOTS}
        cls.tasks = cls.plans["expression_fidelity"]["tasks_snapshot"]

    def call(self, pilot="expression_fidelity", profile="structured_expression", condition=None, arm=None, round_index=0):
        plan = self.plans[pilot]
        return next(copy.deepcopy(row) for row in plan["call_positions"]
                    if row["round"] == round_index and row["question_id"] == self.tasks[0]["id"]
                    and row["agent_id"] == 0 and (condition is None or row["condition"] == condition)
                    and (arm is None or row["arm"] == arm) and (profile is None or row["profile"] == profile))

    def evaluated(self, program):
        plan = self.plans["expression_fidelity"]
        row = self.call()
        call = p.build_call(plan, row["call_index"], [])
        return p.evaluate_call(call, raw_response({"explanation": "Set up the calculation.", "program": program}), self.tasks[0])

    def test_frozen_configs_budget_and_inspected_development_cohort(self):
        for name, plan in self.plans.items():
            self.assertEqual(json.loads(p.CONFIG_PATHS[name].read_text(encoding="utf-8")), p.EXPECTED_CONFIGS[name])
            self.assertEqual(len(plan["call_positions"]), 200 if name == "expression_fidelity" else 1300)
            self.assertEqual({row["split"] for row in plan["call_positions"]}, {"development"})
            self.assertFalse(plan["cohort"]["validation_test_inference"])
            self.assertEqual(plan["cohort"]["reused_answers"], 0)
            self.assertFalse(plan["protocol_snapshot"]["online_early_stopping"])
            self.assertEqual((plan["cohort"]["questions"], plan["cohort"]["structural_groups"]), (20, 12))
        self.assertEqual(Counter(task["family"] for task in self.tasks), {name: 5 for name in p.FAMILIES})

    def test_config_drift_and_non_development_tasks_rejected(self):
        config = copy.deepcopy(p.EXPECTED_CONFIGS["expression_fidelity"])
        config["protocol"]["max_tokens"] = 2048
        with self.assertRaises(ValueError):
            p.call_positions(self.tasks, config)
        tasks = copy.deepcopy(self.tasks)
        tasks[0]["split"] = "test"
        with self.assertRaises(ValueError):
            p.call_positions(tasks, p.EXPECTED_CONFIGS["expression_fidelity"])

    def test_current_format_is_exact_original_system_schema_and_question_only(self):
        for pilot in p.PILOTS:
            plan = copy.deepcopy(self.plans[pilot])
            plan["tasks_snapshot"][0]["gold_fraction"] = "DO_NOT_FORWARD"
            plan["tasks_snapshot"][0]["parameters"] = {"secret": "DO_NOT_FORWARD"}
            row = self.call(pilot, "current_format" if pilot == "expression_fidelity" else "strict_schema")
            call = p.build_call(plan, row["call_index"], [])
            self.assertEqual(call["format"], STRICT_SCHEMA)
            self.assertEqual(call["messages"], [{"role": "system", "content": SYSTEM},
                {"role": "user", "content": self.tasks[0]["prompt"]}])
            self.assertNotIn("DO_NOT_FORWARD", json.dumps(call))

    def test_fidelity_alternates_fresh_pairs_with_matched_new_seeds(self):
        rows = self.plans["expression_fidelity"]["call_positions"]
        self.assertEqual(Counter(row["profile"] for row in rows), {profile: 100 for profile in p.PROFILES})
        self.assertEqual({row["round"] for row in rows}, {0})
        for index in range(0, len(rows), 2):
            first, second = rows[index:index + 2]
            self.assertEqual({first["profile"], second["profile"]}, set(p.PROFILES))
            self.assertEqual(first["seed"], second["seed"])
            self.assertEqual(first["agent_id"], second["agent_id"])
            self.assertNotEqual(first["seed"], agent_seed(first["question_id"], 0, first["agent_id"]))
        self.assertNotEqual(rows[0]["profile"], rows[2]["profile"])
        self.assertEqual(len({row["seed"] for row in rows}), 100)

    def test_fault_shared_initials_four_branches_and_matched_routing(self):
        rows = self.plans["fault_identification"]["call_positions"]
        self.assertEqual({(row["round"], row["arm"], row["condition"]) for row in rows[:100]},
                         {(0, "shared_initial", "shared_initial")})
        self.assertEqual(len({row["seed"] for row in rows[:100]}), 100)
        for index in range(100, len(rows), 4):
            branches = rows[index:index + 4]
            self.assertEqual({(row["condition"], row["arm"]) for row in branches},
                             {(condition, arm) for condition in p.CONDITIONS for arm in p.ARMS})
            self.assertEqual(len({row["seed"] for row in branches}), 1)
            communications = [row for row in branches if row["arm"] == "communication"]
            self.assertEqual(communications[0]["peer_ids"], communications[1]["peer_ids"])
            self.assertEqual(communications[0]["routing_seed"], communications[1]["routing_seed"])
            peers = communications[0]["peer_ids"]
            self.assertEqual(len(set(peers)), 4)
            self.assertNotIn(branches[0]["agent_id"], peers)
        self.assertEqual(Counter(row["round"] for row in rows), {0: 100, 1: 400, 2: 400, 3: 400})
        first = Counter((rows[index]["condition"], rows[index]["arm"]) for index in range(100, len(rows), 4))
        self.assertEqual(first, {(condition, arm): 75 for condition in p.CONDITIONS for arm in p.ARMS})
        for slot in range(4):
            self.assertEqual(Counter((rows[index + slot]["condition"], rows[index + slot]["arm"])
                                     for index in range(100, len(rows), 4)), first)

    def test_shared_initial_bytes_and_only_four_snapshot_fields_forwarded(self):
        plan = self.plans["fault_identification"]
        task = self.tasks[0]
        initial = snapshot(task, 0, "shared_initial", "shared_initial")
        own_previous = []
        for condition in p.CONDITIONS:
            for arm in p.ARMS:
                row = self.call("fault_identification", None, condition, arm, 1)
                call = p.build_call(plan, row["call_index"], initial)
                payload = json.loads(call["messages"][1]["content"])
                own_previous.append(payload["self_previous"])
                self.assertEqual(set(payload["self_previous"]), {"explanation", "expression", "computed_fraction", "status"})
                self.assertNotIn("DO_NOT_FORWARD", json.dumps(call))
                self.assertEqual(call["format"], p.REVISION_SCHEMA)
                if arm == "communication":
                    self.assertEqual(len(payload["peers"]), 4)
                    self.assertTrue(all(set(peer) == {"label", "explanation", "expression", "computed_fraction", "status"}
                                        for peer in payload["peers"]))
                else:
                    self.assertNotIn("peers", payload)
        self.assertTrue(all(item == own_previous[0] for item in own_previous))

    def test_later_round_uses_only_own_condition_and_arm_and_complete_snapshot(self):
        plan = self.plans["fault_identification"]
        task = self.tasks[0]
        answers = [record for condition in p.CONDITIONS for arm in p.ARMS
                   for record in snapshot(task, 1, condition, arm, f"{condition}/{arm}")]
        row = self.call("fault_identification", None, "require_fault", "self_revision", 2)
        call = p.build_call(plan, row["call_index"], answers)
        payload = json.loads(call["messages"][1]["content"])
        self.assertEqual(payload["self_previous"]["explanation"], "require_fault/self_revision agent 0")
        self.assertNotIn("generic", call["messages"][1]["content"])
        own = [record for record in answers if record["condition"] == row["condition"] and record["arm"] == row["arm"]]
        with self.assertRaises(ValueError):
            p.build_call(plan, row["call_index"], own[:-1])

    def test_compiler_preserves_decimal_unary_and_binary_operations_without_evaluation(self):
        program = [literal(".1"), literal(".2"), binary(0, "+", 1), {"kind": "unary", "op": "-", "arg": 2}]
        with patch.object(p, "evaluate_response", side_effect=AssertionError("compiler must not invoke evaluator")):
            expression = p.compile_program(program)
        self.assertEqual(expression, "(-(.1+.2))")
        self.assertEqual(evaluate_expression(expression), Fraction(-3, 10))
        self.assertEqual(program[0], literal(".1"))

    def test_dag_reuse_expands_identically_and_final_node_is_root(self):
        program = [literal("2"), literal("3"), binary(0, "+", 1), binary(2, "*", 2)]
        self.assertEqual(p.compile_program(program), "((2+3)*(2+3))")
        self.assertEqual(evaluate_expression(p.compile_program(program)), 25)

    def test_well_typed_construction_failures_are_ineligible_without_calculator_or_retry(self):
        invalid = [[], [literal("1"), literal("2")], [literal("1"), binary(0, "+", 2)],
                   [literal("1"), binary(-1, "+", 0)], [literal("-1")], [literal("1e2")],
                   [literal("1" * 65)], [literal("1")] * 200]
        expanded = [literal("1")]
        for _ in range(12):
            expanded.append(binary(len(expanded) - 1, "+", len(expanded) - 1))
        invalid.append(expanded)
        for program in invalid:
            with self.subTest(program=program[:3]):
                answer = self.evaluated(program)
                response = answer["response"]
                self.assertTrue(answer["schema_conforms"])
                self.assertTrue(response["construction_failure"])
                self.assertEqual(response["status"], "construction_failure")
                self.assertFalse(response["eligible"])
                self.assertFalse(response["calculator_attempted"])
                self.assertIsNone(response["expression"])
                self.assertEqual(response["program"], program)

    def test_malformed_typed_nodes_are_fatal_schema_violations(self):
        malformed = [[{"kind": "literal", "value": 1}], [literal("1"), binary(True, "+", 0)],
                     [literal("1"), binary(0.0, "+", 0)], [literal("1"), binary(0, "**", 0)],
                     [{"kind": "literal", "value": "1", "extra": "wrong"}],
                     [{"kind": "unknown", "value": "1"}]]
        for program in malformed:
            with self.subTest(program=program):
                with self.assertRaises(SchemaViolation):
                    self.evaluated(program)

    def test_valid_program_uses_unchanged_calculator_limits_and_execution(self):
        answer = self.evaluated([literal("1"), literal("2"), binary(0, "/", 1)])
        self.assertEqual(answer["response"]["computed_fraction"], "1/2")
        self.assertTrue(answer["response"]["eligible"])
        overflow = self.evaluated([literal("1000001")])["response"]
        self.assertFalse(overflow["construction_failure"])
        self.assertEqual(overflow["status"], "calculator_error")
        self.assertIn("1000000", overflow["calculator_error"])
        zero = self.evaluated([literal("1"), literal("0"), binary(0, "/", 1)])["response"]
        self.assertEqual(zero["calculator_error"], "Division by zero")

    def test_program_node_bound_can_represent_entire_calculator_ast_limit(self):
        def balanced(count):
            program = []
            def add(n):
                if n == 1:
                    program.append(literal("1"))
                else:
                    left = add(n // 2)
                    right = add(n - n // 2)
                    program.append(binary(left, "+", right))
                return len(program) - 1
            add(count)
            return program
        self.assertEqual(evaluate_expression(p.compile_program(balanced(67))), 67)
        with self.assertRaises(CalculationError):
            evaluate_expression(p.compile_program(balanced(68)))
        self.assertLess(len(balanced(68)), p.MAX_PROGRAM_NODES)

    def test_output_cap_invalid_json_only_admission_is_identical_for_every_schema(self):
        for pilot, profile, index in (("expression_fidelity", "current_format", 0),
                                      ("expression_fidelity", "structured_expression", 0),
                                      ("fault_identification", "strict_schema", 1)):
            plan = self.plans[pilot]
            if index:
                row = self.call(pilot, profile, "require_fault", "self_revision", 1)
                answers = snapshot(self.tasks[0], 0, "shared_initial", "shared_initial")
                previous = answers[0]["response"]
            else:
                row, answers, previous = self.call(pilot, profile), [], None
            call = p.build_call(plan, row["call_index"], answers)
            truncated = raw_response(content='{"explanation":', done_reason="length", eval_count=1024)
            answer = p.evaluate_call(call, truncated, self.tasks[0], previous)
            self.assertTrue(answer["output_truncation_failure"])
            self.assertEqual(answer["response"]["status"], "invalid_json")
            with self.assertRaises(SchemaViolation):
                p.evaluate_call(call, raw_response(content='{"explanation":', done_reason="length", eval_count=1023), self.tasks[0], previous)
            with self.assertRaises(SchemaViolation):
                p.evaluate_call(call, raw_response({"wrong": "valid JSON"}, done_reason="length", eval_count=1024), self.tasks[0], previous)

    def test_wrapper_model_context_and_duplicate_key_failures_stop(self):
        row = self.call(profile="current_format")
        call = p.build_call(self.plans["expression_fidelity"], row["call_index"], [])
        valid = {"explanation": "Set up.", "expression": "1/2"}
        for fields in ({"done": False}, {"model": "other:3b"}, {"prompt_eval_count": 16334, "eval_count": 50}):
            with self.subTest(fields=fields):
                with self.assertRaises(OllamaError):
                    p.evaluate_call(call, raw_response(valid, **fields), self.tasks[0])
        with self.assertRaises(SchemaViolation):
            p.evaluate_call(call, raw_response(content='{"explanation":"x","expression":"1","expression":"2"}'), self.tasks[0])

    def test_fault_noncompliance_never_gates_or_changes_delivered_expression(self):
        plan = self.plans["fault_identification"]
        initial = snapshot(self.tasks[0], 0, "shared_initial", "shared_initial")
        previous = initial[0]["response"]
        prediction = {"explanation": "New setup", "expression": "1/2", "decision": "revise",
                      "fault_target": "none", "fault_quote": "", "fault_reason": ""}
        outcomes = []
        for condition in p.CONDITIONS:
            row = self.call("fault_identification", None, condition, "self_revision", 1)
            call = p.build_call(plan, row["call_index"], initial)
            result = p.evaluate_call(call, raw_response(prediction), self.tasks[0], previous)["response"]
            self.assertEqual(result["expression"], "1/2")
            self.assertEqual(result["computed_fraction"], "1/2")
            self.assertTrue(result["eligible"])
            outcomes.append(result)
        self.assertTrue(outcomes[0]["fault_diagnostics"]["complies_with_condition"])
        self.assertFalse(outcomes[1]["fault_diagnostics"]["complies_with_condition"])

    def test_fault_audit_exact_own_quotes_decision_and_unavailable_status(self):
        previous = {"explanation": "Multiply the two probabilities", "expression": "1/2", "computed_fraction": "1/2", "status": "eligible"}
        prediction = {"explanation": "Use conditional probability", "expression": "1/3", "decision": "revise",
            "fault_target": "explanation", "fault_quote": "two probabilities", "fault_reason": "The question conditions on observed evidence."}
        audit = p.fault_diagnostics(prediction, previous, "require_fault")
        self.assertTrue(audit["complies_with_condition"])
        self.assertFalse(audit["semantic_reason_verified"])
        prediction["fault_quote"] = "quotation only found in a peer"
        self.assertFalse(p.fault_diagnostics(prediction, previous, "require_fault")["citation_matches_own_previous"])
        prediction.update(expression="1/2", decision="retain", fault_target="none", fault_quote="", fault_reason="")
        self.assertTrue(p.fault_diagnostics(prediction, previous, "require_fault")["complies_with_condition"])
        prediction["decision"] = "revise"
        self.assertFalse(p.fault_diagnostics(prediction, previous, "require_fault")["decision_matches_candidate_change"])
        previous.update(expression=None, computed_fraction=None, status="invalid_json")
        prediction.update(expression="1/3", decision="revise", fault_target="status", fault_quote="invalid_json", fault_reason="No previous candidate is available for the requested probability.")
        self.assertTrue(p.fault_diagnostics(prediction, previous, "require_fault")["complies_with_condition"])


if __name__ == "__main__":
    unittest.main()
