"""Information-flow and fixed-schedule checks, without inference."""

from collections import Counter
import copy
import json
import unittest
from unittest.mock import patch

from calculator_protocol import SYSTEM
from experiments.communication_pilot.protocol import REVISION_SYSTEM
from experiments.three_arm_study import protocol, runner
from run_format_followup import STRICT_SCHEMA


def task(identifier="fresh"):
    return {"id": identifier, "split": "confirmation", "family": "algebra", "group_id": identifier + "-group",
            "prompt": "Use 1 and 2 to find one half.", "gold_fraction": "1/2", "probability": False}


def answer(position, explanation="Use the stated fraction."):
    return {**position, "response": {"explanation": explanation, "expression": "1/2",
        "computed_fraction": "1/2", "eligible": True, "status": "eligible", "correct": True}}


class ThreeArmProtocolTests(unittest.TestCase):
    def plan(self):
        tasks = [task()]
        return {"tasks_snapshot": tasks, "call_positions": protocol.positions(tasks)}

    def test_fixed_shared_initial_then_eight_complete_three_arm_updates(self):
        calls = self.plan()["call_positions"]
        self.assertEqual(len(calls), 375)
        self.assertEqual(protocol.PLANNED_CALLS, 72000)
        self.assertEqual([row["call_index"] for row in calls], list(range(375)))
        seeds_by_panel = []
        for panel in protocol.PANEL_IDS:
            rows = [row for row in calls if row["panel_id"] == panel]
            self.assertEqual([row["panel_call_index"] for row in rows], list(range(125)))
            self.assertEqual(sum(row["round"] == 0 and row["arm"] == "shared" for row in rows), 5)
            self.assertEqual(Counter(row["arm"] for row in rows), Counter(shared=5, communication=40, self_revision=40, independent=40))
            for round_index in range(1, 9):
                rrows = [row for row in rows if row["round"] == round_index]
                self.assertEqual([row["agent_id"] for row in rrows], list(range(5)) * 3)
                for start in (0, 5, 10):
                    self.assertEqual(len({row["arm"] for row in rrows[start:start+5]}), 1)
                for agent in range(5):
                    paired = [row for row in rrows if row["agent_id"] == agent]
                    self.assertEqual({row["arm"] for row in paired}, set(protocol.ARMS))
                    self.assertEqual(len({row["seed"] for row in paired}), 1)
            seeds_by_panel.append({row["seed"] for row in rows})
        self.assertFalse(seeds_by_panel[0] & seeds_by_panel[1])
        self.assertFalse(seeds_by_panel[0] & seeds_by_panel[2])

    def test_round_block_positions_rotate_without_adaptive_stopping(self):
        calls = [row for row in self.plan()["call_positions"] if row["panel_id"] == "panel-01"]
        orders = [[row["arm"] for row in calls if row["round"] == r and row["agent_id"] == 0] for r in range(1, 9)]
        for left, right in zip(orders, orders[1:]):
            self.assertEqual(right, left[1:] + left[:1])
        for arm in protocol.ARMS:
            counts = Counter(order.index(arm) for order in orders)
            self.assertEqual(sorted(counts.values()), [2, 3, 3])
        with self.assertRaisesRegex(ValueError, "confirmation"):
            protocol.positions([{**task(), "split": "validation"}])

    def test_entire_fresh_bank_seed_positions_unique_and_disjoint_from_old_study(self):
        from experiments.three_arm_study import bank
        from experiments.long_horizon_study import protocol as frozen
        calls = protocol.positions(bank.generate_manifest()["tasks"])
        identities = {(r["panel_id"], r["question_id"], r["round"], r["agent_id"]): r["seed"] for r in calls}
        self.assertEqual(len(calls), 72000)
        self.assertEqual(len(identities), 25920)
        self.assertEqual(len(set(identities.values())), 25920)
        old_seeds = {r["seed"] for r in frozen.positions(frozen.load_tasks())}
        self.assertEqual(len(old_seeds), 10800)
        self.assertFalse(old_seeds & set(identities.values()))

    def test_CS_prompts_match_frozen_prompt_logic_and_I_is_context_free(self):
        from experiments.long_horizon_study import protocol as frozen
        plan = self.plan()
        rows = [row for row in plan["call_positions"] if row["panel_id"] == "panel-01"]
        history = [answer(row, f"{row['arm']} round{row['round']} agent{row['agent_id']}") for row in rows if row["round"] <= 1]
        for arm in protocol.ARMS:
            for r in (1, 2, 8):
                position = next(row for row in rows if row["round"] == r and row["arm"] == arm and row["agent_id"] == 2)
                if r == 8 and arm != "independent":
                    continue
                call = protocol.build_call(plan, position["call_index"], history)
                if arm == "independent":
                    self.assertEqual(call["messages"], [{"role": "system", "content": SYSTEM}, {"role": "user", "content": task()["prompt"]}])
                    self.assertEqual(call, protocol.build_call(plan, position["call_index"], []))
                    self.assertEqual(call["peer_ids"], [])
                    self.assertIsNone(call["routing_seed"])
                else:
                    expected = frozen.build_call(plan, position["call_index"], history)
                    self.assertEqual(call["messages"], expected["messages"])
                    self.assertEqual(call["messages"][0]["content"], REVISION_SYSTEM)
                    payload = json.loads(call["messages"][1]["content"])
                    self.assertEqual(payload["self_previous"]["explanation"], f"{'shared' if r == 1 else arm} round{r-1} agent2")
                    self.assertNotIn("correct", payload["self_previous"])
                    self.assertEqual("peers" in payload, arm == "communication")
                self.assertNotIn("gold_fraction", call["messages"][1]["content"])
                self.assertEqual(call["format"], STRICT_SCHEMA)

    def test_CS_requires_complete_previous_own_panel_and_ignores_other_branches(self):
        plan = self.plan()
        rows = [row for row in plan["call_positions"] if row["panel_id"] == "panel-01"]
        history = [answer(row, f"{row['arm']} round{row['round']}") for row in rows if row["round"] <= 1]
        for arm in ("communication", "self_revision"):
            position = next(row for row in rows if row["round"] == 2 and row["arm"] == arm)
            broken = [row for row in history if not (row["arm"] == arm and row["round"] == 1 and row["agent_id"] == 4)]
            with self.assertRaisesRegex(ValueError, "complete preceding"):
                protocol.build_call(plan, position["call_index"], broken)

    def test_lone_surrogates_escape_without_altering_saved_history(self):
        plan = self.plan()
        rows = [row for row in plan["call_positions"] if row["panel_id"] == "panel-01"]
        history = [answer(row, "Keep Δ and \udede") for row in rows if row["round"] == 0]
        before = copy.deepcopy(history)
        position = next(row for row in rows if row["round"] == 1 and row["arm"] == "communication")
        content = protocol.build_call(plan, position["call_index"], history)["messages"][1]["content"]
        content.encode("utf-8")
        self.assertIn("Δ", content)
        self.assertIn("\\udede", content)
        self.assertEqual(json.loads(content)["self_previous"]["explanation"], "Keep Δ and \udede")
        self.assertEqual(history, before)

    def test_selected_transport_schema_and_empty_preload(self):
        client = runner.StudyClient()
        call = protocol.build_call(self.plan(), 0, [])
        with patch.object(client, "_request", return_value={}) as request:
            client.preload()
            path, payload = request.call_args.args
            self.assertEqual(path, "/api/generate")
            self.assertNotIn("prompt", payload)
            self.assertNotIn("messages", payload)
            self.assertEqual(payload["keep_alive"], "30m")
            client.chat(call)
            path, payload = request.call_args.args
            self.assertEqual(path, "/api/chat")
            self.assertEqual(payload["model"], "llama3.2:3b")
            self.assertEqual(payload["format"], STRICT_SCHEMA)
            self.assertEqual(payload["options"], {"seed": call["seed"], "temperature": .7, "num_predict": 1024, "num_ctx": 16384})


if __name__ == "__main__":
    unittest.main()
