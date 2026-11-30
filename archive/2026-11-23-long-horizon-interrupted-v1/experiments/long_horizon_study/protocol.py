"""Fixed synchronous depth, paired seeds, and unchanged mathematical scoring."""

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
from . import bank

ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = ROOT / "config/long_horizon_study.json"
STUDY_ID = "eight-round-warm-debate-v1"
ROUNDS = 8
NUM_AGENTS = 5
ARMS = ("communication", "self_revision")
PANEL_IDS = ("panel-01", "panel-02")
PHASES = ("validation", "confirmation")
FAMILIES = ("reasoning", "evidence", "algebra", "units")
SEED_NAMESPACE = "eight-round-warm-debate-v1"
PROTOCOL = {
    "model": "llama3.2:3b", "temperature": .7, "max_tokens": 1024, "context_tokens": 16384,
    "rounds": ROUNDS, "num_agents": 5, "peer_count": 4, "arms": list(ARMS), "panel_ids": list(PANEL_IDS),
    "initial_system": SYSTEM, "revision_system": REVISION_SYSTEM, "strict_schema": STRICT_SCHEMA,
    "history": "original_question_and_immediately_preceding_complete_own_branch_panel_only",
    "shared_fields": ["explanation", "expression", "computed_fraction", "status"],
    "peer_selection": "all_four_other_agents_anonymous_seeded_order_no_reference_filter",
    "shared_initial": "five_samples_per_question_panel_once_reused_logically_by_both_arms",
    "schedule": "all_validation_panels_before_confirmation_then_question_major_R0_through_R8_arm_round_blocks",
    "arm_order": "seeded_question_panel_start_order_alternates_between_rounds",
    "seed_namespace": SEED_NAMESPACE, "paired_seeds": "same_question_panel_round_agent_seed_across_arms",
    "voting_methods": ["current_round", "accumulated"],
    "voting": "unique_eligible_exact_rational_plurality_ties_or_no_eligible_abstain",
    "primary_voter": "current_round", "primary_round": 8,
    "primary_contrast": "communication_minus_self_revision",
    "primary_cohort": "new_confirmation_questions_only",
    "scoring": "unchanged_exact_reference_equality_abstentions_incorrect",
    "failure_policy": "unchanged_output_cap_invalid_JSON_ineligible_other_schema_failure_fatal_raw_retained_no_retry",
    "stopping": "collect_all_rounds_no_accuracy_agreement_token_or_time_early_stopping",
    "keep_alive": "30m", "preload": "empty_generate_request_num_ctx16384_at_every_execution_session",
    "warm_admission": "loaded_selected_digest_alone_before_every_call_context_if_reported_equals16384",
    "warm_timing": "sum_prompt_construction_request_local_evaluation_and_selected_voter_seconds_including_residual_loading",
    "excluded_timing": "preload_metadata_checks_source_audits_journaling_reporting_pause_idle",
    "timing_limit": "serialized_local_policy_service_work_not_parallel_wall_latency",
    "cold_start_cost": "separately_report_every_preload_including_resume_preloads",
    "transport": "escape_only_unencodable_surrogate_code_units_no_mathematical_repair",
    "penalty_pp_per_second": [0, .1, .25, .5, 1, 2],
    "penalty_formula": "1_minus_accuracy_plus_lambda_pp_per_second_divided_by100_times_cumulative_operational_seconds_per_question",
    "selection": "each_arm_voter_penalty_round0to8_validation_only_ties_fewer_rounds_lock_before_confirmation",
    "selection_role": "secondary_operational_policies_primary_remains_exposed_fixed_R8",
    "uncertainty": {"draws": 2000, "seed": 20261123,
        "method": "paired_family_stratified_whole_template_groups_all_variants_arms_voters_rounds_panels_together",
        "seed_panels_resampled": False, "interpretation": "nominal_conditional_on_two_seed_panels"},
}
EXPECTED_CONFIG = {"schema_version": 1, "study_id": STUDY_ID,
    "question_manifest": "long_horizon_questions.json", "validation_questions": 40,
    "confirmation_questions": 80, "validation_groups": 20, "confirmation_groups": 40,
    "panel_ids": list(PANEL_IDS), "planned_calls": 20400, "protocol": PROTOCOL}


def load_config():
    value = strict_json(CONFIG_PATH.read_text(encoding="utf-8"))
    if canonical(value) != canonical(EXPECTED_CONFIG):
        raise ValueError("Eight-round configuration differs from its prospective protocol")
    return value


def load_tasks():
    historical = strict_json((ROOT / "config/fresh_structure_questions.json").read_text(encoding="utf-8"))["tasks"]
    validation = []
    for family in FAMILIES:
        groups = sorted({task["group_id"] for task in historical if task["family"] == family})[:5]
        for task in historical:
            if task["family"] == family and task["group_id"] in groups:
                validation.append({**copy.deepcopy(task), "split": "validation",
                                   "cohort_role": "previously_inspected_questions_new_warm_trajectories_no_answers_imported"})
    manifest = strict_json((ROOT / "config/long_horizon_questions.json").read_text(encoding="utf-8"))
    if canonical(manifest) != canonical(bank.generate_manifest()):
        raise ValueError("New question bank differs from its deterministic generator")
    bank.validate_manifest(manifest)
    confirmation = [{**copy.deepcopy(task), "split": "confirmation",
                     "cohort_role": "new_outcome_unobserved_confirmation"} for task in manifest["tasks"]]
    tasks = validation + confirmation
    if len(validation) != 40 or len(confirmation) != 80 or len({task["id"] for task in tasks}) != 120:
        raise ValueError("Expected 40 inspected validation and 80 new confirmation questions")
    for phase, expected in (("validation", 10), ("confirmation", 20)):
        rows = [task for task in tasks if task["split"] == phase]
        if Counter(task["family"] for task in rows) != Counter({family: expected for family in FAMILIES}):
            raise ValueError("Question families must remain balanced within phase")
    return tasks


def seed(panel, question, round_index, agent, purpose="generation"):
    value = canonical([SEED_NAMESPACE, panel, question, round_index, agent, purpose]).encode()
    return int.from_bytes(hashlib.sha256(value).digest()[:4], "big") & 0x7fffffff


def positions(tasks):
    result = []
    panel_counts = Counter()
    for phase in PHASES:
        for panel in PANEL_IDS:
            for task in (task for task in tasks if task["split"] == phase):
                def add(round_index, arm, agent):
                    peers = [other for other in range(5) if other != agent] if arm == "communication" else []
                    route = seed(panel, task["id"], round_index, agent, "routing") if peers else None
                    if peers:
                        random.Random(route).shuffle(peers)
                    result.append({"call_index": len(result), "panel_call_index": panel_counts[panel],
                        "study_id": STUDY_ID, "panel_id": panel,
                        "question_id": task["id"], "family": task["family"], "group_id": task["group_id"],
                        "split": phase, "round": round_index, "arm": arm, "agent_id": agent,
                        "seed": seed(panel, task["id"], round_index, agent), "routing_seed": route,
                        "peer_ids": peers, "profile": "strict_schema"})
                    panel_counts[panel] += 1
                for agent in range(5):
                    add(0, "shared", agent)
                start = seed(panel, task["id"], 0, 0, "arm_order") % 2
                for round_index in range(1, 9):
                    order = ARMS if (start + round_index) % 2 == 0 else tuple(reversed(ARMS))
                    for arm in order:
                        for agent in range(5):
                            add(round_index, arm, agent)
    identities = {(row["panel_id"], row["question_id"], row["round"], row["agent_id"]): row["seed"] for row in result}
    if len(set(identities.values())) != len(identities):
        raise ValueError("Generation seed collision between distinct paired positions")
    return result


def build_call(plan, index, answers):
    call = copy.deepcopy(plan["call_positions"][index])
    task = next(task for task in plan["tasks_snapshot"] if task["id"] == call["question_id"])
    if call["round"] == 0:
        messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": task["prompt"]}]
    else:
        previous_arm = "shared" if call["round"] == 1 else call["arm"]
        prior = [row for row in answers if row["panel_id"] == call["panel_id"]
                 and row["question_id"] == call["question_id"] and row["round"] == call["round"] - 1
                 and row["arm"] == previous_arm]
        if len(prior) != 5 or {row["agent_id"] for row in prior} != set(range(5)):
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
    if len(calls) != 20400:
        raise ValueError("Eight-round call count drifted")
    return {"study_id": STUDY_ID, "configuration_snapshot": config,
            "configuration_sha256": snapshot_hash(config), "protocol_snapshot": copy.deepcopy(PROTOCOL),
            "tasks_snapshot": tasks, "call_positions": calls, "planned_calls": len(calls),
            "validation_calls": 6800, "confirmation_calls": 13600,
            "reused_answers": 0, "primary_cohort": "confirmation"}
