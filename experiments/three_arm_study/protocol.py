"""Prospective, synchronous C/S/I study with a shared initial panel.

Pure scheduling and prompt construction never inspect reference answers or
correctness. The selected model, request schema and exact evaluator are reused.
"""

from collections import Counter
import copy
import hashlib
import json
from pathlib import Path
import random

from calculator_protocol import SYSTEM
from experiments.communication_pilot.protocol import REVISION_SYSTEM, shared_response, context_budget
from experiments.token_budget_pilot.protocol import evaluate_call, token_cost
from run_format_followup import STRICT_SCHEMA, canonical, snapshot_hash, strict_json

ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = ROOT / "config/three_arm_study.json"
STUDY_ID = "fresh-three-arm-eight-round-v1"
# Frozen using IDs/positions alone before any inference: the unsuffixed and
# seed-01 namespaces contained internal 31-bit collisions; seed-02 has none.
SEED_NAMESPACE = STUDY_ID + ":seed-02"
ROUNDS = 8
NUM_AGENTS = 5
ARMS = ("communication", "self_revision", "independent")
ARM_LABELS = dict(zip(ARMS, ("C", "S", "I")))
PANEL_IDS = ("panel-01", "panel-02", "panel-03")
PHASES = ("confirmation",)
FAMILIES = ("reasoning", "evidence", "algebra", "units")
PLANNED_QUESTIONS = 192
PLANNED_GROUPS = 96
CALLS_PER_QUESTION_PANEL = NUM_AGENTS * (1 + len(ARMS) * ROUNDS)
PLANNED_CALLS = PLANNED_QUESTIONS * len(PANEL_IDS) * CALLS_PER_QUESTION_PANEL
PROTOCOL = {
    "model": "llama3.2:3b", "temperature": .7, "max_tokens": 1024, "context_tokens": 16384,
    "rounds": ROUNDS, "num_agents": NUM_AGENTS, "peer_count": 4,
    "arms": list(ARMS), "arm_labels": ARM_LABELS, "panel_ids": list(PANEL_IDS),
    "initial_system": SYSTEM, "revision_system": REVISION_SYSTEM, "strict_schema": STRICT_SCHEMA,
    "history": "C_original_question_and_immediately_preceding_complete_own_branch_panel_S_original_question_and_own_previous_answer_I_initial_system_and_original_question_only",
    "shared_fields": ["explanation", "expression", "computed_fraction", "status"],
    "peer_selection": "all_four_other_agents_anonymous_seeded_order_no_reference_filter",
    "shared_initial": "five_samples_per_question_panel_once_reused_logically_by_all_three_arms",
    "schedule": "confirmation_only_panel_major_question_major_shared_R0_then_eight_complete_three_arm_round_blocks",
    "arm_order": "seeded_question_panel_start_rotates_three_arm_blocks_each_round_position_counts_differ_by_at_most_one",
    "seed_namespace": SEED_NAMESPACE,
    "seed_namespace_admission": "pre_outcome_ID_only_rejection_of_internal_collisions_base_and_seed01_rejected_seed02_has_25920_unique_positions_disjoint_from_10800_old_long_horizon_positions",
    "paired_seeds": "same_question_panel_round_agent_seed_across_C_S_I_disjoint_positions_and_panels",
    "voting_methods": ["current_round", "accumulated"],
    "voting": "unique_eligible_exact_rational_plurality_ties_or_no_eligible_abstain",
    "primary_voter": "current_round", "primary_round": 8,
    "primary_contrast": "communication_minus_self_revision",
    "secondary_contrasts": ["communication_minus_independent", "self_revision_minus_independent"],
    "primary_cohort": "fresh_outcome_unobserved_confirmation_only",
    "scoring": "unchanged_exact_reference_equality_abstentions_incorrect",
    "failure_policy": "unchanged_output_cap_invalid_JSON_ineligible_other_schema_failure_fatal_raw_retained_no_retry",
    "stopping": "all_fixed_72000_calls_no_accuracy_agreement_token_time_or_other_adaptive_stopping",
    "selection": "none_no_new_validation_no_selected_policies_no_retuning",
    "reference_feedback": False, "reused_answers": 0,
    "keep_alive": "30m", "preload": "empty_generate_request_num_ctx16384_at_every_execution_session_and_panel_boundary",
    "warm_admission": "loaded_selected_digest_alone_before_every_call_context_if_reported_equals16384",
    "warm_timing": "sum_prompt_construction_request_local_evaluation_and_selected_voter_seconds_including_residual_loading",
    "excluded_timing": "preload_metadata_checks_source_audits_journaling_reporting_pause_idle",
    "timing_limit": "serialized_local_policy_service_work_not_parallel_wall_latency",
    "cold_start_cost": "separately_report_every_preload_including_resume_preloads",
    "transport": "escape_only_unencodable_surrogate_code_units_no_mathematical_repair",
    "uncertainty": {"draws": 10000, "seed": 20261130,
        "method": "paired_family_stratified_whole_template_groups_all_variants_arms_voters_rounds_panels_together",
        "seed_panels_resampled": False, "interpretation": "nominal_conditional_on_three_fixed_seed_panels",
        "primary_interval": "nominal_95_percent_C_minus_S_current_R8",
        "secondary_family": ["C_minus_I_current_R8", "S_minus_I_current_R8", "C_minus_S_accumulated_R8",
                             "C_minus_I_accumulated_R8", "S_minus_I_accumulated_R8"],
        "secondary_intervals": "nominal_95_and_Bonferroni_99_percent_for_separate_five_endpoint_family",
        "other_round_depth_aggregation_interactions": "prespecified_descriptive_nominal_95_percent",
        "accuracy_quantiles": "exact_integer_or_fraction_prevents_floating_point_zero_significance",
        "multiplicity_scope": "no_gate_no_overall_project_familywise_error_claim"},
}
EXPECTED_CONFIG = {
    "schema_version": 1, "study_id": STUDY_ID, "question_manifest": "three_arm_questions.json",
    "environment_manifest": "three_arm_environment.json", "selected_profile": "strict_schema",
    "confirmation_questions": PLANNED_QUESTIONS, "confirmation_groups": PLANNED_GROUPS,
    "groups_per_family": 24, "variants_per_group": 2,
    "panel_ids": list(PANEL_IDS), "planned_calls": PLANNED_CALLS, "protocol": PROTOCOL,
}


def load_config():
    value = strict_json(CONFIG_PATH.read_text(encoding="utf-8"))
    if canonical(value) != canonical(EXPECTED_CONFIG):
        raise ValueError("Three-arm configuration differs from its prospective protocol")
    return value


def load_tasks():
    from . import bank
    manifest = strict_json((ROOT / "config/three_arm_questions.json").read_text(encoding="utf-8"))
    if canonical(manifest) != canonical(bank.generate_manifest()):
        raise ValueError("Fresh question bank differs from its deterministic generator")
    bank.validate_manifest(manifest)
    tasks = [{**copy.deepcopy(task), "split": "confirmation",
              "cohort_role": "new_outcome_unobserved_confirmation"} for task in manifest["tasks"]]
    if (len(tasks) != PLANNED_QUESTIONS or len({task["id"] for task in tasks}) != PLANNED_QUESTIONS
            or len({task["group_id"] for task in tasks}) != PLANNED_GROUPS
            or Counter(task["family"] for task in tasks) != Counter({family: 48 for family in FAMILIES})
            or set(Counter(task["group_id"] for task in tasks).values()) != {2}):
        raise ValueError("Expected 192 fresh balanced confirmation questions in 96 paired groups")
    return tasks


def seed(panel, question, round_index, agent, purpose="generation"):
    value = canonical([SEED_NAMESPACE, panel, question, round_index, agent, purpose]).encode()
    return int.from_bytes(hashlib.sha256(value).digest()[:4], "big") & 0x7fffffff


def positions(tasks):
    if (len({task["id"] for task in tasks}) != len(tasks)
            or any(task["split"] != "confirmation" for task in tasks)):
        raise ValueError("Only distinct fresh confirmation tasks are scheduled")
    result = []
    for panel in PANEL_IDS:
        panel_index = 0
        for task in tasks:
            def add(round_index, arm, agent):
                nonlocal panel_index
                peers = [other for other in range(NUM_AGENTS) if other != agent] if arm == "communication" else []
                route = seed(panel, task["id"], round_index, agent, "routing") if peers else None
                if peers:
                    random.Random(route).shuffle(peers)
                result.append({"call_index": len(result), "panel_call_index": panel_index,
                    "study_id": STUDY_ID, "panel_id": panel,
                    "question_id": task["id"], "family": task["family"], "group_id": task["group_id"],
                    "split": "confirmation", "round": round_index, "arm": arm, "agent_id": agent,
                    "seed": seed(panel, task["id"], round_index, agent), "routing_seed": route,
                    "peer_ids": peers, "profile": "strict_schema"})
                panel_index += 1
            for agent in range(NUM_AGENTS):
                add(0, "shared", agent)
            start = seed(panel, task["id"], 0, 0, "arm_order") % len(ARMS)
            for round_index in range(1, ROUNDS + 1):
                offset = (start + round_index - 1) % len(ARMS)
                order = ARMS[offset:] + ARMS[:offset]
                for arm in order:
                    for agent in range(NUM_AGENTS):
                        add(round_index, arm, agent)
    identities = {(row["panel_id"], row["question_id"], row["round"], row["agent_id"]): row["seed"] for row in result}
    if len(set(identities.values())) != len(identities):
        raise ValueError("Generation seed collision between distinct paired positions")
    return result


def build_call(plan, index, answers):
    call = copy.deepcopy(plan["call_positions"][index])
    task = next(task for task in plan["tasks_snapshot"] if task["id"] == call["question_id"])
    if call["round"] == 0 or call["arm"] == "independent":
        messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": task["prompt"]}]
    else:
        previous_arm = "shared" if call["round"] == 1 else call["arm"]
        prior = [row for row in answers if row["panel_id"] == call["panel_id"]
                 and row["question_id"] == call["question_id"] and row["round"] == call["round"] - 1
                 and row["arm"] == previous_arm]
        if len(prior) != NUM_AGENTS or {row["agent_id"] for row in prior} != set(range(NUM_AGENTS)):
            raise ValueError("A complete preceding branch round is required")
        by_agent = {row["agent_id"]: shared_response(row) for row in prior}
        payload = {"original_question": task["prompt"], "previous_round": call["round"] - 1,
                   "self_previous": by_agent[call["agent_id"]]}
        if call["arm"] == "communication":
            payload["peers"] = [{"label": f"Peer {i+1}", **by_agent[peer]}
                                for i, peer in enumerate(call["peer_ids"])]
        content = json.dumps(payload, ensure_ascii=False, allow_nan=False)
        content = content.encode("utf-8", errors="backslashreplace").decode("utf-8")
        messages = [{"role": "system", "content": REVISION_SYSTEM}, {"role": "user", "content": content}]
    context_budget(messages)
    return {**call, "format": copy.deepcopy(STRICT_SCHEMA), "messages": messages}


def core_plan():
    config, tasks = load_config(), load_tasks()
    calls = positions(tasks)
    if len(calls) != PLANNED_CALLS:
        raise ValueError("Fixed three-arm call count drifted")
    return {"study_id": STUDY_ID, "configuration_snapshot": config,
            "configuration_sha256": snapshot_hash(config), "protocol_snapshot": copy.deepcopy(PROTOCOL),
            "tasks_snapshot": tasks, "call_positions": calls, "planned_calls": len(calls),
            "confirmation_calls": len(calls), "reused_answers": 0, "primary_cohort": "confirmation"}
