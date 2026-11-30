"""Explicit new-panel identities, unchanged information flow and budget policy."""

import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from run_format_followup import canonical
from experiments.token_budget_pilot import protocol as base
from experiments.token_budget_replication import protocol as p


def raw_response(expression="1/2", tokens=1200, explanation="Use the given values."):
    return {"model": "llama3.2:3b", "done": True, "done_reason": "stop",
            "prompt_eval_count": tokens - 100, "eval_count": 100,
            "message": {"role": "assistant", "content": json.dumps({
                "explanation": explanation, "expression": expression})}}


def append_answer(plan, answers, tokens=1200):
    call = p.next_call(plan, answers)
    if call is None:
        raise AssertionError("No remaining call")
    task = next(task for task in plan["tasks_snapshot"] if task["id"] == call["question_id"])
    answer = p.evaluate_call(call, raw_response(tokens=tokens,
        explanation=f"Use givens for agent {call['agent_id']} round {call['round']}."), task)
    answer["elapsed_seconds"] = .01
    answers.append(answer)
    return call


def initials(plan):
    rows = []
    for _ in range(100):
        append_answer(plan, rows, 300)
    return rows


class ReplicationProtocolTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plans = {panel: p.load_plan(panel) for panel in p.PANEL_IDS}

    def test_two_declared_panels_preserve_model_questions_scoring_and_policy(self):
        self.assertEqual(p.PANEL_IDS, ("panel-02", "panel-03"))
        baseline = base.load_plan()
        self.assertIs(p.token_cost, base.token_cost)
        self.assertIs(p.evaluate_call, base.evaluate_call)
        for panel, plan in self.plans.items():
            self.assertEqual(plan["panel_id"], panel)
            self.assertEqual(plan["tasks_snapshot"], baseline["tasks_snapshot"])
            self.assertEqual(plan["cohort"], baseline["cohort"])
            self.assertEqual((plan["minimum_calls"], plan["max_new_calls"]), (400, 4900))
            for key, value in base.PROTOCOL.items():
                if key not in ("seed_namespace", "seed_policy"):
                    self.assertEqual(plan["protocol_snapshot"][key], value, key)
            replication = plan["protocol_snapshot"]["replication"]
            self.assertEqual(replication["new_panels"], list(p.PANEL_IDS))
            self.assertIn("two_new_seed_panels_only", replication["primary_evidence"])
            self.assertIn("preserving_both_panels", replication["aggregate_uncertainty"]["method"])
            self.assertEqual(plan["original_panel_reference"]["calls_completed"], 844)
            self.assertEqual(plan["original_panel_reference"]["new_calls_imported"], 0)

    def test_all_potential_generation_and_routing_seeds_disjoint(self):
        namespaces = {"panel-01": base.SEED_NAMESPACE, **p.SEED_NAMESPACES}
        all_seeds = []
        for panel, namespace in namespaces.items():
            panel_seeds = []
            for qid in p.TASK_IDS:
                for rnd in range(17):
                    for agent in range(5):
                        for purpose in ("generation", "routing"):
                            seed = p._seed(namespace, qid, rnd, agent, purpose)
                            panel_seeds.append(seed)
                            if panel != "panel-01":
                                function = p.generation_seed if purpose == "generation" else p.routing_seed
                                self.assertEqual(function(panel, qid, rnd, agent), seed)
            self.assertEqual(len(panel_seeds), 3400)
            all_seeds.extend(panel_seeds)
        self.assertEqual((len(all_seeds), len(set(all_seeds))), (10200, 10200))
        inventory = p.seed_inventory()
        self.assertEqual((inventory["all_potential_seed_positions"], inventory["collisions"]), (10200, 0))
        self.assertEqual(inventory, p.seed_inventory())

    def test_invalid_panel_changed_config_and_wrong_panel_snapshot_rejected(self):
        for panel in ("panel-01", "panel-04", "", None, 2):
            with self.subTest(panel=panel), self.assertRaises(ValueError):
                p.load_plan(panel)
        changed = copy.deepcopy(p.EXPECTED_CONFIG)
        changed["panels"][0]["seed_namespace"] += "-unplanned"
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "changed.json"
            path.write_text(json.dumps(changed), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Configuration differs"):
                p.load_plan("panel-02", path)
        for edit in ({"panel_id": "panel-03"}, {"experiment_id": "other"}):
            changed_plan = {**copy.deepcopy(self.plans["panel-02"]), **edit}
            with self.assertRaises(ValueError):
                p.next_call(changed_plan, [])
        changed_plan = copy.deepcopy(self.plans["panel-02"])
        changed_plan["protocol_snapshot"]["additional_token_floor"] = 7000
        with self.assertRaisesRegex(ValueError, "snapshot differs"):
            p.next_call(changed_plan, [])

    def test_panel02_and_panel03_fresh_initials_are_distinct_and_not_imported(self):
        rows = {panel: initials(plan) for panel, plan in self.plans.items()}
        for panel, records in rows.items():
            self.assertEqual(len(records), 100)
            self.assertEqual({row["panel_id"] for row in records}, {panel})
            self.assertEqual({(row["arm"], row["round"]) for row in records}, {("shared", 0)})
            self.assertEqual(len({row["seed"] for row in records}), 100)
            self.assertEqual(p.next_call(self.plans[panel], records)["round"], 1)
        self.assertFalse({row["seed"] for row in rows["panel-02"]}
                         & {row["seed"] for row in rows["panel-03"]})
        for old, new in zip(rows["panel-02"], rows["panel-03"]):
            self.assertEqual(old["messages"], new["messages"])
            self.assertNotEqual(old["seed"], new["seed"])

    def test_cross_panel_records_cannot_enter_scheduling_or_target(self):
        rows = initials(self.plans["panel-02"])
        with self.assertRaisesRegex(ValueError, "another seed panel"):
            p.next_call(self.plans["panel-03"], rows)
        with self.assertRaisesRegex(ValueError, "another seed panel"):
            p.branch_target(self.plans["panel-03"], rows[:5])

    def test_three_arm_seed_matching_and_no_history_for_fresh_samples(self):
        plan = self.plans["panel-02"]
        rows = initials(plan)
        for row in rows:
            row["response"]["hidden_correctness"] = "DO_NOT_FORWARD"
        calls = []
        for _ in range(15):
            call = p.next_call(plan, rows)
            self.assertEqual(call["budget_stage"], "mandatory_first_panel")
            self.assertIsNone(call["token_target"])
            self.assertNotIn("DO_NOT_FORWARD", json.dumps(call["messages"]))
            if call["arm"] == "independent":
                self.assertEqual(call["messages"][0]["content"], base.SYSTEM)
                self.assertEqual(call["messages"][1]["content"], plan["tasks_snapshot"][0]["prompt"])
            else:
                payload = json.loads(call["messages"][1]["content"])
                self.assertEqual(payload["previous_round"], 0)
                self.assertEqual(set(payload["self_previous"]), set(base.PROTOCOL["shared_fields"]))
                if call["arm"] == "communication":
                    self.assertEqual(len(payload["peers"]), 4)
                    self.assertEqual(set(call["peer_ids"]), set(range(5)) - {call["agent_id"]})
                else:
                    self.assertNotIn("peers", payload)
            calls.append(call)
            append_answer(plan, rows)
        for agent in range(5):
            self.assertEqual(len({call["seed"] for call in calls if call["agent_id"] == agent}), 1)

    def test_budget_cost_only_target_and_one_crossing_reply_unchanged(self):
        plan = self.plans["panel-03"]
        rows = initials(plan)
        qid = plan["tasks_snapshot"][0]["id"]
        costs = {"communication": 1400, "self_revision": 600, "independent": 300}
        while p.next_call(plan, rows)["question_id"] == qid:
            call = p.next_call(plan, rows)
            append_answer(plan, rows, costs[call["arm"]])
        qrows = [row for row in rows if row["question_id"] == qid]
        self.assertEqual(p.branch_target(plan, qrows), 7000)
        self.assertEqual({arm: len([row for row in qrows if row["arm"] == arm]) for arm in p.ARMS},
                         {"communication": 5, "self_revision": 12, "independent": 24})
        for arm in p.ARMS:
            branch = [row for row in qrows if row["arm"] == arm]
            self.assertGreaterEqual(sum(p.token_cost(row) for row in branch), 7000)
            self.assertLess(sum(p.token_cost(row) for row in branch[:-1]), 7000)
        changed = copy.deepcopy(qrows)
        for row in changed:
            row["response"]["eligible"] = False
            row["response"]["computed_fraction"] = "999"
        self.assertEqual(p.branch_target(plan, changed), 7000)

    def test_fixed_cost_complete_schedule_matches_original_except_declared_seed_identity(self):
        plan, original = self.plans["panel-02"], base.load_plan()
        rows, old_rows = [], []
        changed_keys = {"pilot", "panel_id", "seed", "routing_seed", "peer_ids", "messages"}
        while True:
            call, old_call = p.next_call(plan, rows), base.next_call(original, old_rows)
            self.assertEqual(call is None, old_call is None)
            if call is None:
                break
            self.assertEqual({k: v for k, v in call.items() if k not in changed_keys},
                             {k: v for k, v in old_call.items() if k not in changed_keys})
            self.assertNotEqual(call["seed"], old_call["seed"])
            self.assertEqual(set(call["peer_ids"]), set(old_call["peer_ids"]))
            self.assertEqual(call["messages"][0], old_call["messages"][0])
            if call["arm"] == "communication":
                new_payload, old_payload = (json.loads(c["messages"][1]["content"]) for c in (call, old_call))
                new_peers, old_peers = new_payload.pop("peers"), old_payload.pop("peers")
                self.assertEqual(new_payload, old_payload)
                strip = lambda peers: sorted((canonical({k: v for k, v in peer.items() if k != "label"})
                                               for peer in peers))
                self.assertEqual(strip(new_peers), strip(old_peers))
            else:
                self.assertEqual(call["messages"], old_call["messages"])
            task = plan["tasks_snapshot"][len(rows) // 5] if len(rows) < 100 else next(
                task for task in plan["tasks_snapshot"] if task["id"] == call["question_id"])
            raw = raw_response(explanation=f"Agent {call['agent_id']} round {call['round']}.")
            rows.append(p.evaluate_call(call, raw, task))
            old_rows.append(base.evaluate_call(old_call, raw, task))
        self.assertEqual(len(rows), 400)

    def test_exact_score_and_frozen_base_input_identities_preserved(self):
        plan = self.plans["panel-02"]
        call = p.next_call(plan, [])
        value = p.evaluate_call(call, raw_response("(4/7)*(3/6)"), plan["tasks_snapshot"][0])
        self.assertEqual(value["response"]["computed_fraction"], "2/7")
        manifest = json.loads((p.ORIGINAL_DIRECTORY / "run-manifest.json").read_text())
        for filename, expected in manifest["source_sha256"].items():
            self.assertEqual(hashlib.sha256(Path(filename).read_bytes()).hexdigest(), expected, filename)

    def test_underfilled_call_bound_is_failure_not_a_complete_panel(self):
        plan = self.plans["panel-02"]
        rows = initials(plan)
        qid = plan["tasks_snapshot"][0]["id"]
        for n in range(80):
            for arm in p.ARMS:
                rows.append({"panel_id": "panel-02", "question_id": qid, "arm": arm,
                             "round": 1 + n // 5, "agent_id": n % 5,
                             "raw": {"prompt_eval_count": 1, "eval_count": 0}})
        with self.assertRaisesRegex(ValueError, "Safety bound.*incomplete"):
            p.next_call(plan, rows)


if __name__ == "__main__":
    unittest.main()
