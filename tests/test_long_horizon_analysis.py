"""Paired depth, fixed confirmation endpoint and separate operational selection."""

import copy
import json
import unittest
from unittest.mock import patch

from experiments.long_horizon_study import analysis


def fixture():
    tasks = [{"id": f"fixture-{split}-{family}-{variant}", "family": family,
              "group_id": f"fixture-{split}-{family}", "split": split,
              "gold_fraction": "1/2", "probability": family in ("reasoning", "evidence")}
             for split in ("validation", "confirmation") for family in analysis.frozen.FAMILIES
             for variant in range(2)]
    manifest = {"experiment_id": "synthetic-long-horizon", "tasks_snapshot": tasks,
                "protocol_snapshot": {"rounds": 8, "num_agents": 5,
                                      "panel_ids": list(analysis.PANEL_IDS)}}
    answers = []
    for panel_id in analysis.PANEL_IDS:
        call_index = 0
        for task in tasks:
            for arm, round_id in [("shared", 0), *[(arm, r) for r in range(1, 9) for arm in analysis.ARMS]]:
                for agent in range(5):
                    correct = arm == "self_revision" or arm == "communication" and round_id == 8
                    value = "1/2" if correct else "0"
                    answers.append({"panel_id": panel_id, "call_index": call_index,
                        "question_id": task["id"], "arm": arm, "round": round_id, "agent_id": agent,
                        "warm_session_id": panel_id + "-session", "elapsed_seconds": 1., "operational_seconds": 1.25,
                        "raw": {"prompt_eval_count": 10, "eval_count": 2, "load_duration": 1000000, "done_reason": "stop"},
                        "response": {"eligible": True, "json_valid": True, "required_fields_valid": True,
                            "calculator_success": True, "computed_fraction": value,
                            "within_explanation_bound": True, "probability_in_range": True}})
                    call_index += 1
    warmups = [{"type": "preload", "panel_id": panel_id, "warm_session_id": panel_id + "-session",
                "elapsed_seconds": 2., "operational_seconds": 2., "raw": {"load_duration": 2000000000}}
               for panel_id in analysis.PANEL_IDS]
    validation_ids = {task["id"] for task in tasks if task["split"] == "validation"}
    manifest["selection_snapshot"] = analysis.select_policies(manifest,
        [row for row in answers if row["question_id"] in validation_ids])
    return manifest, answers, warmups


def report(manifest, answers, warmups):
    with patch.object(analysis, "BOOTSTRAP_DRAWS", 8):
        return json.loads(analysis.report_bytes(manifest, answers, warmups)["summary.json"])


class LongHorizonAnalysisTests(unittest.TestCase):
    def test_fixed_R8_primary_contains_only_new_confirmation(self):
        manifest, answers, warmups = fixture()
        result = report(manifest, answers, warmups)
        self.assertEqual(result["questions_per_panel"], 8)
        self.assertEqual(result["validation_questions_per_panel"], 8)
        self.assertEqual(result["structural_groups"], 4)
        self.assertEqual(result["primary_endpoint"], {"voter": "current_round", "round": 8})
        self.assertEqual(result["primary_contrast"]["metric"]["estimate"], 0)
        self.assertEqual(sum(row["primary"] for row in result["paired_contrasts"]), 1)
        self.assertFalse(result["selection_performed"])
        self.assertEqual(next(row for row in result["trajectory_mean"] if row["voter"] == "current_round")
                         ["communication_minus_self_revision"]["estimate"], -.875)

    def test_within_arm_round_effects_pair_initial_and_previous_round(self):
        result = report(*fixture())
        effects = result["within_arm_round_effects"]
        self.assertEqual(len(effects), 32)
        c = next(row for row in effects if row["arm"] == "communication" and row["voter"] == "current_round" and row["round"] == 8)
        s = next(row for row in effects if row["arm"] == "self_revision" and row["voter"] == "current_round" and row["round"] == 8)
        self.assertEqual(c["minus_initial_R0"]["interval_95"], [1, 1])
        self.assertEqual(c["minus_previous_round"]["interval_95"], [1, 1])
        self.assertEqual(s["minus_initial_R0"]["interval_95"], [1, 1])
        self.assertEqual(s["minus_previous_round"]["interval_95"], [0, 0])
        self.assertTrue(all(not row["primary"] for row in effects))

    def test_shared_initial_counted_once_physically_once_per_policy_logically(self):
        result = report(*fixture())
        self.assertEqual(result["physical_generation_cost"]["calls"], 2720)
        self.assertEqual(result["initial_generation_cost"]["calls"], 160)
        self.assertEqual(result["confirmation_generation_cost"]["calls"], 1360)
        at8 = [row for row in result["comparisons"] if row["round"] == 8 and row["voter"] == "current_round"]
        self.assertEqual([row["logical_cost"]["calls"] for row in at8], [720, 720])
        self.assertEqual(at8[0]["mean_cost_per_question_panel"]["operational_seconds"], 56.25)

    def test_exact_frozen_tie_abstains_and_accumulation_uses_all_own_history(self):
        manifest, answers, warmups = fixture()
        target = next(task["id"] for task in manifest["tasks_snapshot"] if task["split"] == "confirmation")
        rows = [row for row in answers if row["panel_id"] == "panel-01" and row["question_id"] == target
                and row["arm"] == "communication" and row["round"] == 8]
        for row, value in zip(rows, ["1/2", "1/2", "0", "0", None]):
            row["response"]["computed_fraction"] = value
            if value is None:
                row["response"]["eligible"] = False
        with patch.object(analysis, "BOOTSTRAP_DRAWS", 4):
            payloads = analysis.report_bytes(manifest, answers, warmups)
        import csv, io
        question_rows = list(csv.DictReader(io.StringIO(payloads["per_question.csv"].decode())))
        selected = next(row for row in question_rows if row["panel_id"] == "panel-01" and row["question_id"] == target
                        and row["arm"] == "communication" and row["round"] == "8" and row["voter"] == "current_round")
        self.assertEqual(selected["abstention_reason"], "tied_plurality")
        accumulated = next(row for row in question_rows if row["panel_id"] == "panel-01" and row["question_id"] == target
                            and row["arm"] == "communication" and row["round"] == "8" and row["voter"] == "accumulated")
        self.assertEqual(accumulated["candidate_count"], "45")
        self.assertEqual(accumulated["answer"], "0")

    def test_whole_group_resampling_retains_both_variants_and_panels(self):
        manifest, _, _ = fixture()
        tasks = [task for task in manifest["tasks_snapshot"] if task["split"] == "confirmation"]
        with patch.object(analysis, "BOOTSTRAP_DRAWS", 4):
            draws = analysis.bootstrap_indices(tasks)
        for draw in draws:
            self.assertEqual(len(draw), len(tasks))
            for group in {task["group_id"] for task in tasks}:
                counts = {draw.count(i) for i, task in enumerate(tasks) if task["group_id"] == group}
                self.assertEqual(len(counts), 1)
        result = report(*fixture())
        self.assertFalse(result["bootstrap"]["seed_panels_resampled"])

    def test_opposite_seed_effects_stay_paired_in_bootstrap(self):
        manifest, answers, warmups = fixture()
        confirmation_ids = {task["id"] for task in manifest["tasks_snapshot"] if task["split"] == "confirmation"}
        for row in answers:
            if row["question_id"] in confirmation_ids and row["round"] == 8:
                correct = row["arm"] == "communication" if row["panel_id"] == "panel-01" else row["arm"] == "self_revision"
                row["response"]["computed_fraction"] = "1/2" if correct else "0"
        primary = report(manifest, answers, warmups)["primary_contrast"]["metric"]
        self.assertEqual(primary["estimate"], 0)
        self.assertEqual(primary["interval_95"], [0, 0])

    def test_warmup_accounted_separately_and_time_penalty_uses_operational_time(self):
        result = report(*fixture())
        self.assertEqual(result["warmup_cost"]["calls"], 2)
        self.assertEqual(result["warmup_cost"]["total_tokens"], 0)
        self.assertEqual(result["total_physical_cost_including_warmups"]["calls"], 2722)
        row = next(row for row in result["time_penalty_sensitivity"]["utility_grid"]
                   if row["arm"] == "communication" and row["voter"] == "current_round"
                   and row["round"] == 8 and row["penalty_pp_per_extra_second"] == .25)
        self.assertAlmostEqual(row["utility"], 1 - .0025 * 56.25)
        self.assertTrue(result["time_penalty_sensitivity"]["no_extrapolation"])
        self.assertFalse(result["time_penalty_sensitivity"]["selection_performed"])

    def test_selected_voter_time_is_charged_without_the_other_voter(self):
        manifest, answers, warmups = fixture()
        for row in answers:
            row["voting_seconds"] = {"current_round": .1, "accumulated": .2} if row["agent_id"] == 4 else {}
        validation_ids = {task["id"] for task in manifest["tasks_snapshot"] if task["split"] == "validation"}
        manifest["selection_snapshot"] = analysis.select_policies(manifest,
            [row for row in answers if row["question_id"] in validation_ids])
        result = report(manifest, answers, warmups)
        at8 = {row["voter"]: row for row in result["comparisons"] if row["arm"] == "communication" and row["round"] == 8}
        self.assertAlmostEqual(at8["current_round"]["mean_cost_per_question_panel"]["operational_seconds"], 57.15)
        self.assertAlmostEqual(at8["accumulated"]["mean_cost_per_question_panel"]["operational_seconds"], 58.05)
        self.assertAlmostEqual(result["physical_generation_cost"]["voting_seconds"], 32 * 17 * .3)

    def test_preload_missing_loading_is_unknown_but_request_cost_stays_known(self):
        manifest, answers, warmups = fixture()
        warmups[0]["raw"].pop("load_duration")
        result = report(manifest, answers, warmups)
        self.assertIsNone(result["warmup_cost"]["loading_seconds"])
        self.assertIsNone(result["total_physical_cost_including_warmups"]["loading_seconds"])
        self.assertEqual(result["warmup_cost"]["request_seconds"], 4)
        self.assertFalse(result["preload_loading_seconds_known"])
        self.assertTrue(result["total_cost_known_partial_loading_missing"])

    def test_unreturned_request_prevents_complete_cost_claim(self):
        manifest, answers, warmups = fixture()
        manifest["uncertain_request_history"] = [{"cost": "unknown unreturned work"}]
        result = report(manifest, answers, warmups)
        self.assertFalse(result["cost_accounting_complete"])
        self.assertEqual(result["unknown_request_count"], 1)
        self.assertEqual(result["physical_cost_scope"], "measured_returned_work_only")
        self.assertEqual(result["time_penalty_sensitivity"]["cost_scope"], "measured_returned_work_only")

    def test_unknown_preload_is_separate_from_warm_policy_cost(self):
        manifest, answers, warmups = fixture()
        manifest["uncertain_preload_history"] = [{"cost": "unknown preload overhead"}]
        result = report(manifest, answers, warmups)
        self.assertTrue(result["warm_policy_cost_accounting_complete"])
        self.assertFalse(result["total_physical_cost_accounting_complete"])
        self.assertEqual(result["unknown_preload_count"], 1)
        self.assertEqual(result["cold_start_cost_scope"], "measured_returned_preloads_only")

    def test_global_and_panel_indices_support_staged_validation_prefix(self):
        manifest, answers, warmups = fixture()
        split = {task["id"]: task["split"] for task in manifest["tasks_snapshot"]}
        for row in answers:
            row["panel_call_index"] = row["call_index"]
        answers.sort(key=lambda row: (split[row["question_id"]] != "validation", row["panel_id"], row["panel_call_index"]))
        for index, row in enumerate(answers):
            row["call_index"] = index
        # The actual runner's panel-2 validation prefix begins at global 680,
        # while its panel-local index correctly starts at zero.
        validation = [row for row in answers if split[row["question_id"]] == "validation"]
        manifest["selection_snapshot"] = analysis.select_policies(manifest, validation)
        self.assertEqual(report(manifest, answers, warmups)["physical_generation_cost"]["calls"], 2720)

    def test_validation_lock_is_reproduced_and_does_not_select_primary(self):
        manifest, answers, warmups = fixture()
        policies = manifest["selection_snapshot"]["policies"]
        self.assertEqual(len(policies), 24)
        # At zero penalty, earliest equally accurate round is chosen.
        self.assertEqual(next(row["selected_round"] for row in policies if row["arm"] == "self_revision"
                              and row["voter"] == "current_round" and row["penalty_pp_per_extra_second"] == 0), 1)
        self.assertEqual(next(row["selected_round"] for row in policies if row["arm"] == "communication"
                              and row["voter"] == "current_round" and row["penalty_pp_per_extra_second"] == 2), 0)
        # Confirmation may be arbitrarily worse without changing selection.
        confirmation_ids = {task["id"] for task in manifest["tasks_snapshot"] if task["split"] == "confirmation"}
        for row in answers:
            if row["question_id"] in confirmation_ids and row["arm"] == "communication":
                row["response"]["computed_fraction"] = "0"
        result = report(manifest, answers, warmups)
        self.assertEqual(result["primary_contrast"]["metric"]["estimate"], -1)
        self.assertEqual(result["validation_selection_snapshot"], manifest["selection_snapshot"])
        locked = next(row for row in result["locked_operational_policies"]["communication_minus_self_revision"]
                      if row["voter"] == "current_round" and row["penalty_pp_per_extra_second"] == 0)
        self.assertEqual(locked["confirmation_accuracy_difference_uncertainty"]["interval_95"], [-1, -1])
        self.assertEqual(locked["confirmation_utility_difference_uncertainty"]["interval_95"], [-1, -1])
        manifest["selection_snapshot"]["policies"][0]["selected_round"] = 3
        with self.assertRaisesRegex(ValueError, "lock"):
            report(manifest, answers, warmups)

    def test_incomplete_duplicate_unknown_cost_or_reordered_evidence_rejected(self):
        manifest, answers, warmups = fixture()
        for mutation in (lambda rows: rows.pop(),
                         lambda rows: rows[1].update(call_index=0),
                         lambda rows: rows[0].update(operational_seconds=None),
                         lambda rows: rows[0]["raw"].update(prompt_eval_count=None)):
            altered = copy.deepcopy(answers)
            mutation(altered)
            with self.assertRaises(ValueError):
                report(manifest, altered, warmups)

    def test_output_determinism_and_fixed_inventory(self):
        manifest, answers, warmups = fixture()
        with patch.object(analysis, "BOOTSTRAP_DRAWS", 4):
            first = analysis.report_bytes(manifest, answers, warmups)
            second = analysis.report_bytes(copy.deepcopy(manifest), copy.deepcopy(answers), copy.deepcopy(warmups))
        self.assertEqual(first, second)
        self.assertEqual(set(first), {"summary.json", "comparisons.csv", "per_question.csv"})


if __name__ == "__main__":
    unittest.main()
