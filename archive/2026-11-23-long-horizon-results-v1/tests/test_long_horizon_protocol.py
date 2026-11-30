"""Paired synchronous information flow and the unchanged request contract."""

import copy
import json
import unittest
from unittest.mock import patch

from calculator_protocol import SYSTEM
from experiments.communication_pilot.protocol import REVISION_SYSTEM
from experiments.long_horizon_study import protocol, runner
from run_format_followup import STRICT_SCHEMA


def task(identifier, split="confirmation"):
    return {"id": identifier, "split": split, "family": "algebra", "group_id": identifier + "-group",
            "prompt": "Use 1 and 2 to find one half.", "gold_fraction": "1/2", "probability": False}


def answer(position, expression="1/2", explanation="Use the stated fraction."):
    return {**position, "response": {"explanation": explanation, "expression": expression,
        "computed_fraction": "1/2", "eligible": True, "status": "eligible"}}


class LongHorizonProtocolTests(unittest.TestCase):
    def plan(self):
        tasks = [task("validation", "validation"), task("new")]
        return {"tasks_snapshot": tasks, "call_positions": protocol.positions(tasks)}

    def test_fixed_depth_paired_seeds_and_phase_isolation(self):
        plan = self.plan()
        calls = plan["call_positions"]
        self.assertEqual(len(calls), 340)
        self.assertEqual([row["call_index"] for row in calls], list(range(340)))
        first_confirmation = next(i for i, row in enumerate(calls) if row["split"] == "confirmation")
        self.assertEqual(first_confirmation, 170)
        for panel in protocol.PANEL_IDS:
            rows = [row for row in calls if row["panel_id"] == panel]
            self.assertEqual([row["panel_call_index"] for row in rows], list(range(170)))
            for question in ("validation", "new"):
                rows = [row for row in calls if row["panel_id"] == panel and row["question_id"] == question]
                self.assertEqual(sum(row["round"] == 0 for row in rows), 5)
                for round_index in range(1, 9):
                    for agent in range(5):
                        paired = [row for row in rows if row["round"] == round_index and row["agent_id"] == agent]
                        self.assertEqual({row["arm"] for row in paired}, set(protocol.ARMS))
                        self.assertEqual(len({row["seed"] for row in paired}), 1)

    def test_arm_round_blocks_alternate_and_do_not_truncate(self):
        calls = [row for row in self.plan()["call_positions"] if row["question_id"] == "new" and row["panel_id"] == "panel-01"]
        orders = []
        for round_index in range(1, 9):
            rows = [row for row in calls if row["round"] == round_index]
            self.assertEqual([row["agent_id"] for row in rows], list(range(5)) * 2)
            self.assertEqual(len({row["arm"] for row in rows[:5]}), 1)
            orders.append(rows[0]["arm"])
        self.assertTrue(all(left != right for left, right in zip(orders, orders[1:])))

    def test_shared_initial_and_reference_free_revision_payloads(self):
        plan = self.plan()
        calls = plan["call_positions"]
        qcalls = [row for row in calls if row["question_id"] == "new" and row["panel_id"] == "panel-01"]
        initial = [answer(row, explanation=f"Initial agent {row['agent_id']}") for row in qcalls if row["round"] == 0]
        for arm in protocol.ARMS:
            position = next(row for row in qcalls if row["round"] == 1 and row["arm"] == arm and row["agent_id"] == 2)
            call = protocol.build_call(plan, position["call_index"], initial)
            payload = json.loads(call["messages"][1]["content"])
            self.assertEqual(payload["self_previous"]["explanation"], "Initial agent 2")
            self.assertNotIn("gold_fraction", call["messages"][1]["content"])
            self.assertNotIn("correct", payload["self_previous"])
            if arm == "communication":
                self.assertEqual(len(payload["peers"]), 4)
                self.assertEqual(set(position["peer_ids"]), {0, 1, 3, 4})
            else:
                self.assertNotIn("peers", payload)
            self.assertEqual(call["messages"][0]["content"], REVISION_SYSTEM)
            self.assertEqual(call["format"], STRICT_SCHEMA)

    def test_round_two_uses_only_complete_preceding_own_branch(self):
        plan = self.plan()
        rows = [row for row in plan["call_positions"] if row["question_id"] == "new" and row["panel_id"] == "panel-01"]
        history = [answer(row, explanation=f"{row['arm']} round{row['round']}") for row in rows if row["round"] <= 1]
        position = next(row for row in rows if row["round"] == 2 and row["arm"] == "self_revision")
        payload = json.loads(protocol.build_call(plan, position["call_index"], history)["messages"][1]["content"])
        self.assertEqual(payload["self_previous"]["explanation"], "self_revision round1")
        with self.assertRaisesRegex(ValueError, "complete preceding"):
            protocol.build_call(plan, position["call_index"], [row for row in history if not (
                row["arm"] == "self_revision" and row["round"] == 1 and row["agent_id"] == 4)])

    def test_lone_surrogates_escape_without_mutating_history(self):
        plan = self.plan()
        calls = plan["call_positions"]
        rows = [row for row in calls if row["question_id"] == "new" and row["panel_id"] == "panel-01"]
        initial = [answer(row, explanation="Keep Δ and \udede") for row in rows if row["round"] == 0]
        before = copy.deepcopy(initial)
        position = next(row for row in rows if row["round"] == 1)
        call = protocol.build_call(plan, position["call_index"], initial)
        content = call["messages"][1]["content"]
        content.encode("utf-8")
        self.assertIn("Δ", content)
        self.assertIn("\\udede", content)
        self.assertEqual(json.loads(content)["self_previous"]["explanation"], "Keep Δ and \udede")
        self.assertEqual(before, initial)

    def test_client_wire_keeps_scoring_generation_settings_and_preload_is_empty(self):
        client = runner.StudyClient()
        plan = self.plan()
        call = protocol.build_call(plan, 0, [])
        self.assertEqual(call["messages"][0]["content"], SYSTEM)
        with patch.object(client, "_request", return_value={}) as request:
            client.preload()
            path, preload = request.call_args.args
            self.assertEqual(path, "/api/generate")
            self.assertNotIn("prompt", preload)
            self.assertEqual(preload["keep_alive"], "30m")
            client.chat(call)
            path, payload = request.call_args.args
            self.assertEqual(path, "/api/chat")
            self.assertEqual(payload["model"], "llama3.2:3b")
            self.assertEqual(payload["format"], STRICT_SCHEMA)
            self.assertEqual(payload["options"], {"seed": call["seed"], "temperature": .7,
                                                   "num_predict": 1024, "num_ctx": 16384})


if __name__ == "__main__":
    unittest.main()
