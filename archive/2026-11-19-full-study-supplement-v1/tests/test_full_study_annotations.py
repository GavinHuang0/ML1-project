"""Evidence binding and exact-score boundaries for qualitative annotations."""

import copy
import unittest

from experiments.full_study_supplement import annotations as review


def fixture():
    task = {"id": "q", "family": "algebra", "group_id": "g", "gold_fraction": "2"}
    answers = []
    for arm, rounds in (("shared_initial", (0,)), ("communication", (1, 2, 3)),
                        ("self_revision", (1, 2, 3))):
        for round_index in rounds:
            for agent in range(5):
                answers.append({"question_id": "q", "arm": arm, "round": round_index,
                                "agent_id": agent, "call_index": len(answers),
                                "peer_ids": [i for i in range(5) if i != agent] if arm == "communication" else [],
                                "response": {"explanation": "Add one and one.", "expression": "1+1",
                                             "computed_fraction": "2", "eligible": True}})
    # One incorrect initial agent, then one lost correct answer exposed to it.
    answers[1]["response"] = {"explanation": "Incorrect setup.", "expression": "1+2",
                              "computed_fraction": "3", "eligible": True}
    answers[5]["response"] = {"explanation": "Changed setup.", "expression": "1+2",
                              "computed_fraction": "3", "eligible": True}
    record = {**{key: answers[5][key] for key in ("question_id", "arm", "round", "agent_id", "call_index")},
              **answers[5]["response"], "correct": False, "labels": ["harmful_revision"],
              "confidence": "high", "evidence": "A saved correct expression changed to a wrong one.",
              "selection_reason": "First harmful communication transition.",
              "previous_record": {key: answers[0][key] for key in ("arm", "round", "agent_id", "call_index")},
              "proposed_fix": "Test preservation of earlier work.",
              "caveat": "Value agreement does not prove copying.", "corrected_expression": "1+1"}
    question = {"question_id": "q", "family": "algebra", "group_id": "g",
                "reviewed_positions": [{key: row[key] for key in ("arm", "round", "agent_id", "call_index")}
                                       for row in answers],
                "correct_formulation": {"expression": "1+1", "derivation": "One plus one is two."},
                "trajectory_notes": {"communication": "A harmful transition.", "self_revision": "Correct recovery."},
                "annotations": [record]}
    return [task], answers, [{"questions": [question]}]


class AnnotationEvidenceTests(unittest.TestCase):
    def test_source_quotes_and_original_exact_score_are_immutable(self):
        tasks, answers, reviews = fixture()
        questions, records = review.validate_reviews(tasks, answers, reviews)
        self.assertEqual(len(questions[0]["reviewed_positions"]), 35)
        self.assertFalse(records[0]["correct"])
        for field, value in (("expression", "2"), ("explanation", "A rewritten explanation."),
                             ("correct", True), ("computed_fraction", "2")):
            changed = copy.deepcopy(reviews)
            changed[0]["questions"][0]["annotations"][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                review.validate_reviews(tasks, answers, changed)

    def test_wrong_correction_and_wrong_transition_link_are_rejected(self):
        tasks, answers, reviews = fixture()
        for field, value in (("corrected_expression", "1+2"), ("previous_record", None),
                             ("labels", ["beneficial_revision"])):
            changed = copy.deepcopy(reviews)
            changed[0]["questions"][0]["annotations"][0][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                review.validate_reviews(tasks, answers, changed)

    def test_panel_coverage_and_outcome_independent_group_selection(self):
        tasks, answers, reviews = fixture()
        changed = copy.deepcopy(reviews)
        changed[0]["questions"][0]["reviewed_positions"].pop()
        with self.assertRaises(ValueError):
            review.validate_reviews(tasks, answers, changed)
        tasks = [{"id": "b", "group_id": "g"}, {"id": "a", "group_id": "g"},
                 {"id": "c", "group_id": "h"}]
        self.assertEqual([row["id"] for row in review.selected_tasks(tasks)], ["a", "c"])

    def test_transition_counts_use_branch_previous_state_and_do_not_claim_causality(self):
        tasks, answers, _ = fixture()
        rows, matches, totals = review.transition_counts(tasks, answers)
        first = next(row for row in rows if row["arm"] == "communication" and row["round"] == 1
                     and row["family"] == "all")
        self.assertEqual((first["transitions"], first["correct_to_incorrect"], first["incorrect_to_correct"]),
                         (5, 1, 1))
        harmful = next(row for row in matches if row["round"] == 1 and row["agent_id"] == 0)
        self.assertEqual(harmful["matching_previous_peer_ids"], [1])
        self.assertNotIn("copied", harmful)
        # R2 recovers communication agent 0 from its own branch's R1 state.
        second = next(row for row in rows if row["arm"] == "communication" and row["round"] == 2
                      and row["family"] == "all")
        self.assertEqual(second["incorrect_to_correct"], 1)


if __name__ == "__main__":
    unittest.main()
