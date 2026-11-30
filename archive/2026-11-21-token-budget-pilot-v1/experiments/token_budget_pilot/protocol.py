"""Cost-adaptive common token targets; references never enter model requests.

Exact prompt token counts arrive after generation. Each branch receives the same
per-question target, then includes and pays for its first threshold-crossing
reply. The first complete five-response panels establish that common target
using token costs only, without correctness or eligibility feedback.
"""

from collections import Counter
import copy
import hashlib
import json
from pathlib import Path
import random

from calculator_protocol import SYSTEM
from multi_agent_protocol import evaluate_response
from run_format_followup import (STRICT_SCHEMA, SchemaViolation, canonical,
                                 evaluate_generation, snapshot_hash, strict_json)
from experiments.communication_pilot.protocol import (REVISION_SYSTEM,
                                                       context_budget, shared_response)
from experiments.communication_pilot.recovery import _output_cap_invalid_json
from experiments.full_study_v2.protocol import load_tasks as load_benchmark_tasks


ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = ROOT / "config/token_budget_pilot.json"
EXPERIMENT_ID = "matched-token-budget-development-pilot-v1"
SEED_NAMESPACE = "matched-token-budget-development-v1"
NUM_AGENTS = 5
AGENT_IDS = tuple(range(NUM_AGENTS))
ARMS = ("communication", "self_revision", "independent")
SHARED_ARM = "shared"
FAMILIES = ("reasoning", "evidence", "algebra", "units")
TASK_IDS = [f"full-v1-{family}-development-{index:02d}"
            for family in FAMILIES for index in range(1, 6)]
BUDGET_FLOOR = 6000
MAX_CALLS_PER_ARM = 80
MINIMUM_CALLS = len(TASK_IDS) * NUM_AGENTS * (1 + len(ARMS))
MAXIMUM_CALLS = len(TASK_IDS) * (NUM_AGENTS + len(ARMS) * MAX_CALLS_PER_ARM)
CALIBRATION_PATH = (ROOT / "archive/2026-11-19-full-study-v2/results/full-experiment/"
                    "study-v2/artifacts/calibration.json")
CALIBRATION_SHA256 = "9361f370f0da98efef48927b1c2ad8ae37b360ec33d5198f96ca80dc691bc8ae"

PROTOCOL = {
    "model": "llama3.2:3b", "selected_profile": "strict_schema",
    "temperature": .7, "max_tokens": 1024, "context_tokens": 16384, "keep_alive": 0,
    "num_agents": NUM_AGENTS, "peer_count": 4, "arms": list(ARMS),
    "seed_namespace": SEED_NAMESPACE,
    "seed_policy": "question_round_agent_matched_across_arms_new_namespace",
    "initial_system": SYSTEM, "revision_system": REVISION_SYSTEM,
    "strict_schema": STRICT_SCHEMA,
    "shared_initial": "five_fresh_samples_once_per_question_shared_exactly_across_three_branches",
    "independent": "original_question_and_initial_system_only_no_previous_responses",
    "history": "revision_uses_own_branch_immediately_preceding_complete_five_agent_panel_only",
    "peer_selection": "all_four_other_agents_unfiltered_in_seeded_anonymous_order",
    "shared_fields": ["explanation", "expression", "computed_fraction", "status"],
    "schedule": "all_100_shared_initial_calls_then_question_major_rotating_three_arm_call_slots",
    "within_panel_agent_order": "agent_0_through_4_identical_across_arms",
    "additional_token_floor": BUDGET_FLOOR,
    "max_calls_per_arm": MAX_CALLS_PER_ARM,
    "budget_scope": "additional_input_plus_output_tokens_excluding_equal_shared_initial_cost",
    "budget_rule": "after_mandatory_first_five_per_arm_Bq=max_6000_and_all_three_first_panel_token_costs",
    "target_adaptation": "cost_only_no_correctness_eligibility_agreement_or_reference_use",
    "admission": "after_first_panels_request_next_call_only_while_own_measured_tokens_less_than_Bq",
    "overshoot": "include_and_charge_first_crossing_reply_stop_branch_max_one_request_overrun",
    "partial_final_panel": "allowed_for_all_candidate_pool_complete_previous_panel_required_for_prompt",
    "safety_bound": "abort_not_complete_if_80_new_calls_cannot_reach_target",
    "token_metadata": "positive_integer_prompt_eval_count_plus_integer_eval_count_0_through_1024_unsaturated_context",
    "primary_endpoint": "family_balanced_collective_exact_accuracy_at_common_token_target",
    "terminal_pool": "shared_five_plus_every_own_branch_new_response_including_crossing_reply",
    "voting": "unique_eligible_exact_rational_plurality_ties_or_no_eligible_abstain",
    "scoring": "exact_reference_equality_abstentions_count_incorrect",
    "secondary_endpoints": ["fixed_R1_first_five_new_only", "latest_complete_panel", "shared_R0"],
    "budget_equivalence_diagnostic": {
        "maximum_pairwise_aggregate_additional_token_relative_gap": .10,
        "relative_gap_denominator": "smaller_arm_aggregate_additional_tokens",
        "failure_effect": "label_near_budget_exploratory_not_exactly_matched_no_automatic_selection",
    },
    "failure_policy": {
        "output_cap_invalid_json": "one_ineligible_answer_without_repair_or_retry",
        "admission": "done_reason_length_eval_count_1024_valid_wrapper_unsaturated_context_invalid_JSON",
        "other_schema_violations": "fatal_raw_preserved",
        "missing_or_invalid_token_metadata": "fatal_raw_preserved_budget_cannot_be_invented",
        "automatic_retries": False, "repairs": False, "cap_changes": False,
    },
    "reference_feedback": False,
    "selection": "none_no_automatic_adoption_or_validation_test_progression",
    "cohort_role": "twenty_previously_inspected_development_questions_no_new_holdout_claim",
    "uncertainty": {"draws": 2000, "seed": 20261121,
                    "method": "paired_family_stratified_whole_structural_group_bootstrap"},
    "cost_anchor": {
        "path": CALIBRATION_PATH.relative_to(ROOT).as_posix(),
        "sha256": CALIBRATION_SHA256,
        "saved_development_communication_R1_tokens_per_question": 5425.15,
        "use": "cost_only_rationale_for_6000_floor_not_outcome_or_profile_selection",
    },
}
EXPECTED_CONFIG = {
    "schema_version": 1, "experiment_id": EXPERIMENT_ID,
    "task_manifest": "full_benchmark.json", "task_ids": TASK_IDS,
    "num_agents": NUM_AGENTS, "agent_ids": list(AGENT_IDS), "arms": list(ARMS),
    "selected_profile": "strict_schema", "environment_manifest": "token_budget_environment.json",
    "protocol": PROTOCOL,
}


def _check_plan(plan):
    if canonical(plan.get("configuration_snapshot")) != canonical(EXPECTED_CONFIG):
        raise ValueError("Configuration differs from the declared token-budget protocol")
    if canonical(plan.get("protocol_snapshot")) != canonical(PROTOCOL):
        raise ValueError("Token-budget protocol snapshot differs")


def token_cost(record):
    """Mandatory, unestimated input-plus-output cost of one durable response."""
    if not isinstance(record, dict):
        raise ValueError("Token accounting requires a response object")
    raw = record.get("raw", record)
    if not isinstance(raw, dict):
        raise ValueError("Raw token metadata is missing")
    prompt, output = raw.get("prompt_eval_count"), raw.get("eval_count")
    if (type(prompt) is not int or prompt <= 0 or type(output) is not int
            or not 0 <= output <= 1024 or prompt + output >= 16384):
        raise ValueError("Measured prompt/output token metadata is missing or invalid")
    return prompt + output


def generation_seed(question_id, round_index, agent_id):
    value = canonical([SEED_NAMESPACE, question_id, round_index, agent_id, "generation"])
    return int.from_bytes(hashlib.sha256(value.encode()).digest()[:4], "big") & 0x7fffffff


def routing_seed(question_id, round_index, agent_id):
    value = canonical([SEED_NAMESPACE, question_id, round_index, agent_id, "routing"])
    return int.from_bytes(hashlib.sha256(value.encode()).digest()[:4], "big") & 0x7fffffff


def choose_peers(question_id, round_index, agent_id):
    if (type(round_index) is not int or not 1 <= round_index <= MAX_CALLS_PER_ARM // NUM_AGENTS
            or type(agent_id) is not int or agent_id not in AGENT_IDS):
        raise ValueError("Invalid token-budget peer routing position")
    return random.Random(routing_seed(question_id, round_index, agent_id)).sample(
        [agent for agent in AGENT_IDS if agent != agent_id], NUM_AGENTS - 1)


def _branch_rows(qrows, arm):
    rows = [row for row in qrows if row.get("arm") == arm and row.get("round", 0) > 0]
    if len(rows) > MAX_CALLS_PER_ARM:
        raise ValueError("Token-budget branch exceeds the safety call bound")
    return rows


def branch_target(plan, qrows):
    """Common Bq, determined solely by three mandatory first-panel token costs."""
    _check_plan(plan)
    question_ids = {row.get("question_id") for row in qrows}
    if len(question_ids) > 1:
        raise ValueError("A branch target requires records from one question")
    panels = [_branch_rows(qrows, arm) for arm in ARMS]
    if any(len(rows) < NUM_AGENTS for rows in panels):
        return None
    return max(plan["protocol_snapshot"]["additional_token_floor"],
               *(sum(token_cost(row) for row in rows[:NUM_AGENTS]) for rows in panels))


def _call(plan, task, round_index, agent_id, arm, answers, additional_index=None,
          target=None, spent=0):
    communicates = arm == "communication" and round_index > 0
    peers = choose_peers(task["id"], round_index, agent_id) if communicates else []
    if round_index == 0 or arm == "independent":
        messages = [{"role": "system", "content": SYSTEM},
                    {"role": "user", "content": task["prompt"]}]
    else:
        previous = [row for row in answers if row["question_id"] == task["id"]
                    and row["round"] == round_index - 1
                    and row["arm"] == (SHARED_ARM if round_index == 1 else arm)]
        if len(previous) != NUM_AGENTS:
            raise ValueError("Revision needs a complete immediately preceding branch panel")
        by_agent = {}
        for row in previous:
            agent = row.get("agent_id")
            if type(agent) is not int or agent not in AGENT_IDS or agent in by_agent:
                raise ValueError("Previous panel has inconsistent agent identities")
            by_agent[agent] = shared_response(row)
        payload = {"original_question": task["prompt"], "previous_round": round_index - 1,
                   "self_previous": by_agent[agent_id]}
        if communicates:
            payload["peers"] = [{"label": f"Peer {i + 1}", **by_agent[peer]}
                                for i, peer in enumerate(peers)]
        messages = [{"role": "system", "content": REVISION_SYSTEM},
                    {"role": "user", "content": json.dumps(payload, ensure_ascii=False, allow_nan=False)}]
    context_budget(messages)
    return {"call_index": len(answers), "pilot": "token_budget", "question_id": task["id"],
            "family": task["family"], "split": task["split"], "group_id": task["group_id"],
            "evaluation_set": "previously_inspected_development", "round": round_index,
            "agent_id": agent_id, "arm": arm, "profile": "strict_schema",
            "seed": generation_seed(task["id"], round_index, agent_id),
            "routing_seed": routing_seed(task["id"], round_index, agent_id) if communicates else None,
            "peer_ids": peers, "additional_call_index": additional_index,
            "budget_stage": "shared_initial" if round_index == 0 else
                            ("mandatory_first_panel" if additional_index < NUM_AGENTS else "budget_fill"),
            "token_target": target, "branch_tokens_before": spent,
            "format": copy.deepcopy(STRICT_SCHEMA), "messages": messages}


def next_call(plan, answers):
    """Derive the next request from evaluated durable replies, never their score.

    Runner replay checks each stored canonical call against successive prefixes.
    Synchronous message snapshots remain frozen even when the budget endpoint
    cuts a later panel short.
    """
    _check_plan(plan)
    tasks = plan["tasks_snapshot"]
    initial_count = len(tasks) * NUM_AGENTS
    if len(answers) < initial_count:
        return _call(plan, tasks[len(answers) // NUM_AGENTS], 0,
                     len(answers) % NUM_AGENTS, SHARED_ARM, answers)
    for question_index, task in enumerate(tasks):
        qrows = [row for row in answers if row.get("question_id") == task["id"]]
        initial = [row for row in qrows if row.get("round") == 0 and row.get("arm") == SHARED_ARM]
        if len(initial) != NUM_AGENTS:
            raise ValueError("Every budget branch requires five shared initial responses")
        branches = {arm: _branch_rows(qrows, arm) for arm in ARMS}
        spent = {arm: sum(token_cost(row) for row in rows) for arm, rows in branches.items()}
        # Mandatory panels are interleaved at the call level. They must all
        # finish before any branch can receive an adaptive fill call.
        for slot in range(NUM_AGENTS):
            offset = (question_index + slot) % len(ARMS)
            order = ARMS[offset:] + ARMS[:offset]
            for arm in order:
                if len(branches[arm]) <= slot:
                    if len(branches[arm]) != slot:
                        raise ValueError("Mandatory panel has a gap in its branch sequence")
                    return _call(plan, task, 1, slot, arm, answers,
                                 additional_index=slot, spent=spent[arm])
        target = branch_target(plan, qrows)
        if target is None:
            raise ValueError("First panels failed to establish the common token target")
        for slot in range(NUM_AGENTS, MAX_CALLS_PER_ARM):
            offset = (question_index + slot) % len(ARMS)
            order = ARMS[offset:] + ARMS[:offset]
            for arm in order:
                if spent[arm] >= target:
                    continue
                if len(branches[arm]) <= slot:
                    if len(branches[arm]) != slot:
                        raise ValueError("Budget fill has a gap in its branch sequence")
                    return _call(plan, task, 1 + slot // NUM_AGENTS, slot % NUM_AGENTS,
                                 arm, answers, additional_index=slot, target=target,
                                 spent=spent[arm])
        if any(spent[arm] < target for arm in ARMS):
            raise ValueError("Safety bound reached before token target; run is incomplete, not successful")
    return None


def evaluate_call(call, raw, task):
    """Unchanged exact evaluator with only the predeclared cap-failure admission."""
    token_cost(raw)
    generation = {**copy.deepcopy(call), "raw": copy.deepcopy(raw)}
    try:
        return evaluate_generation(generation, task)
    except SchemaViolation:
        if not _output_cap_invalid_json(generation):
            raise
        response = evaluate_response(raw, task["probability"])
        if response["eligible"] or response["status"] != "invalid_json":
            raise ValueError("Admitted output cap failure must remain an ineligible invalid-JSON answer")
        return {**generation, "type": "answer", "schema_conforms": False,
                "output_truncation_failure": True, "response": response}


def load_plan(config_path=CONFIG_PATH):
    path = Path(config_path).resolve()
    data = path.read_bytes()
    config = strict_json(data.decode("utf-8"))
    if canonical(config) != canonical(EXPECTED_CONFIG):
        raise ValueError("Configuration differs from the declared token-budget protocol")
    benchmark = load_benchmark_tasks()
    by_id = {task["id"]: task for task in benchmark}
    tasks = [copy.deepcopy(by_id[task_id]) for task_id in TASK_IDS]
    if (len(tasks) != 20 or any(task["split"] != "development" for task in tasks)
            or len({task["group_id"] for task in tasks}) != 12
            or Counter(task["family"] for task in tasks) != Counter({family: 5 for family in FAMILIES})):
        raise ValueError("Token-budget pilot requires twenty balanced inspected development questions")
    calibration_data = CALIBRATION_PATH.read_bytes()
    if hashlib.sha256(calibration_data).hexdigest() != CALIBRATION_SHA256:
        raise ValueError("Preserved development token calibration identity differs")
    calibration = strict_json(calibration_data.decode("utf-8"))
    if calibration["references"]["token_reference"] != 5425.15:
        raise ValueError("Saved development token-cost anchor differs")
    seeds = [generation_seed(task["id"], round_index, agent)
             for task in tasks for round_index in range(1 + MAX_CALLS_PER_ARM // NUM_AGENTS)
             for agent in AGENT_IDS]
    if len(seeds) != len(set(seeds)):
        raise ValueError("Seed collision between distinct question/round/agent positions")
    fingerprints = {str(member.resolve()): hashlib.sha256(member.read_bytes()).hexdigest()
                    for member in (path, ROOT / "config/full_benchmark.json", CALIBRATION_PATH)}
    return {"pilot": "token_budget", "experiment_id": EXPERIMENT_ID,
            "configuration_path": str(path), "configuration_sha256": hashlib.sha256(data).hexdigest(),
            "configuration_snapshot": config, "protocol_snapshot": copy.deepcopy(PROTOCOL),
            "protocol_sha256": snapshot_hash(PROTOCOL), "schema_sha256": snapshot_hash(STRICT_SCHEMA),
            "tasks_snapshot": tasks,
            "cohort": {"questions": 20, "structural_groups": 12, "families": {family: 5 for family in FAMILIES},
                       "split": "development", "previously_inspected": True,
                       "validation_test_inference": False, "reused_answers": 0},
            "source_fingerprints": fingerprints,
            "planned_initial_calls": len(tasks) * NUM_AGENTS,
            "minimum_calls": MINIMUM_CALLS, "max_new_calls": MAXIMUM_CALLS,
            "max_calls_per_arm": MAX_CALLS_PER_ARM}
