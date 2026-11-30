"""Frozen fresh-template confirmation of three token-budget policies.

Only the newly authored confirmation bank enters inference or scoring. Legacy
records support identity and collision audits, never model prompts or allocation.
"""

from collections import Counter
import copy
import hashlib
import json
from pathlib import Path
import random

from run_format_followup import canonical, snapshot_hash, strict_json
from experiments.token_budget_pilot import protocol as base
from experiments.token_budget_replication import protocol as historical
from . import bank

ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = ROOT / "config/fresh_structure_study.json"
QUESTION_PATH = ROOT / "config/fresh_structure_questions.json"
EXPERIMENT_ID = "fresh-structure-confirmation-v1"
PANEL_IDS = ("panel-01", "panel-02")
NAMESPACE_REVISION = "fresh-structure-confirmation-v1"
SEED_NAMESPACES = {panel: NAMESPACE_REVISION + ":" + panel for panel in PANEL_IDS}
NUM_AGENTS, AGENT_IDS, ARMS, SHARED_ARM = base.NUM_AGENTS, base.AGENT_IDS, base.ARMS, base.SHARED_ARM
FAMILIES = base.FAMILIES
BUDGET_FLOOR, MAX_CALLS_PER_ARM = base.BUDGET_FLOOR, base.MAX_CALLS_PER_ARM
QUESTIONS, GROUPS, VARIANTS_PER_GROUP = 80, 40, 2
MINIMUM_CALLS = QUESTIONS * NUM_AGENTS * (1 + len(ARMS))
MAXIMUM_CALLS = QUESTIONS * (NUM_AGENTS + len(ARMS) * MAX_CALLS_PER_ARM)
SYSTEM, REVISION_SYSTEM, STRICT_SCHEMA = base.SYSTEM, base.REVISION_SYSTEM, base.STRICT_SCHEMA
context_budget, shared_response = base.context_budget, base.shared_response
token_cost, evaluate_call = base.token_cost, base.evaluate_call
_branch_rows = base._branch_rows
STUDY_DECLARATION = {
    "study_id": EXPERIMENT_ID,
    "panel_ids": list(PANEL_IDS),
    "questions": QUESTIONS, "structural_groups": GROUPS,
    "groups_per_family": 10, "variants_per_group": VARIANTS_PER_GROUP,
    "seed_panels": 2, "old_answers_imported": 0,
    "cohort_role": "newly_authored_template_holdout_no_previous_model_outcomes",
    "novelty_scope": "new_curated_generator_templates_within_existing_families_not_unseen_training_or_new_math_skills",
    "novelty_strata": {
        "primary_cohort": "all80_questions_all40_templates_no_outcome_based_exclusion",
        "distinct_dependency": {"groups": 36, "questions": 72, "label": "strict-dependency sensitivity"},
        "close_transfer": {"groups": 4, "questions": 8},
        "classification_field": "novelty_class",
        "role": "predeclared_secondary_sensitivity_by_semantic_template_overlap",
        "close_transfer_family_coverage": "three_families_only_do_not_invent_missing_family_results",
        "interpretation": "All80 is the declared primary. A genuinely new-dependency transfer claim must also be assessed within the strict-dependency stratum; forty templates are not forty entirely new mathematical dependencies.",
    },
    "primary_contrast": "self_revision_minus_communication_at_accumulated_budget_endpoint",
    "key_secondary_contrast": "self_revision_minus_independent_at_same_endpoint",
    "secondary_superiority_interpretation_gate": "primary_nominal_95_percent_lower_bound_strictly_positive",
    "better_than_both_claim": "both_primary_and_key_secondary_nominal_95_percent_lower_bounds_strictly_positive",
    "other_contrasts": "descriptive_no_automatic_winner_selection",
    "secondary_endpoints": ["fixed_first_new_five", "latest_complete_five", "shared_initial"],
    "aggregation_interaction": "self_minus_independent_budget_pool_minus_self_minus_independent_latest_complete_panel_descriptive",
    "baseline_incremental_diagnostic": "each_budget_arm_minus_shared_R0_accuracy_with_paired_group_interval_and_actual_additional_cost_secondary_no_utility_retuning",
    "uncertainty": {"draws": 2000, "seed": 20261122,
        "method": "paired_family_stratified_whole_group_bootstrap_preserving_variants_and_both_panels",
        "independent_structural_units": GROUPS,
        "panel_handling": "equal_panel_mean_conditional_on_two_declared_seed_panels",
        "interpretation": "nominal_bootstrap_intervals_not_a_guaranteed_seed_population_significance_test"},
    "sample_size": {"selected_before_any_confirmation_generation": True,
        "planning_artifact": "analysis/fresh_structure_design/size_plan.json",
        "target_difference": .10, "power_guarantee": False,
        "limitation": "development_variance_can_underestimate_fresh_template_heterogeneity"},
    "runtime": "both_panels_same_exact_0.40.17_environment_manifest",
    "completion": "collect_both_panels_all80_questions_no_performance_based_drop_stop_or_seed_replacement",
    "selection": "none_no_automatic_adoption_or_retuning",
}
PROTOCOL_TEMPLATE = copy.deepcopy(base.PROTOCOL)
PROTOCOL_TEMPLATE.update(
    seed_namespace="explicit_fresh_confirmation_panel_namespace",
    seed_policy="question_round_agent_matched_across_arms_disjoint_from_all_declared_legacy_panel_seeds",
    cohort_role="new_template_confirmation_no_previous_model_outcomes",
    uncertainty=copy.deepcopy(STUDY_DECLARATION["uncertainty"]),
    study=copy.deepcopy(STUDY_DECLARATION))
EXPECTED_CONFIG = {
    "schema_version": 1, "experiment_id": EXPERIMENT_ID,
    "task_manifest": "fresh_structure_questions.json",
    "num_agents": NUM_AGENTS, "agent_ids": list(AGENT_IDS), "arms": list(ARMS),
    "questions": QUESTIONS, "structural_groups": GROUPS, "groups_per_family": 10,
    "variants_per_group": VARIANTS_PER_GROUP,
    "selected_profile": "strict_schema", "environment_manifest": "fresh_structure_environment.json",
    "panels": [{"panel_id": panel, "seed_namespace": SEED_NAMESPACES[panel]} for panel in PANEL_IDS],
    "protocol": PROTOCOL_TEMPLATE,
}


def panel_protocol(panel_id):
    if panel_id not in PANEL_IDS:
        raise ValueError("Unknown confirmation panel")
    result = copy.deepcopy(PROTOCOL_TEMPLATE)
    result.update(panel_id=panel_id, seed_namespace=SEED_NAMESPACES[panel_id])
    return result


def _check_plan(plan):
    panel_id = plan.get("panel_id")
    if panel_id not in PANEL_IDS:
        raise ValueError("Unknown confirmation panel")
    if canonical(plan.get("configuration_snapshot")) != canonical(EXPECTED_CONFIG):
        raise ValueError("Configuration differs from the frozen fresh confirmation protocol")
    if canonical(plan.get("protocol_snapshot")) != canonical(panel_protocol(panel_id)):
        raise ValueError("Confirmation panel/protocol snapshot differs")
    if plan.get("experiment_id") != EXPERIMENT_ID + ":" + panel_id:
        raise ValueError("Confirmation experiment identity differs from its panel")


def _check_panel_rows(plan, rows):
    if any(row.get("panel_id") != plan["panel_id"] for row in rows):
        raise ValueError("Responses from another seed panel cannot enter this panel")


def _seed(namespace, question_id, round_index, agent_id, purpose):
    value = canonical([namespace, question_id, round_index, agent_id, purpose])
    return int.from_bytes(hashlib.sha256(value.encode()).digest()[:4], "big") & 0x7fffffff


def generation_seed(panel_id, question_id, round_index, agent_id):
    if panel_id not in PANEL_IDS:
        raise ValueError("Unknown replication panel")
    return _seed(SEED_NAMESPACES[panel_id], question_id, round_index, agent_id, "generation")


def routing_seed(panel_id, question_id, round_index, agent_id):
    if panel_id not in PANEL_IDS:
        raise ValueError("Unknown replication panel")
    return _seed(SEED_NAMESPACES[panel_id], question_id, round_index, agent_id, "routing")


def choose_peers(panel_id, question_id, round_index, agent_id):
    if (type(round_index) is not int or not 1 <= round_index <= MAX_CALLS_PER_ARM // NUM_AGENTS
            or type(agent_id) is not int or agent_id not in AGENT_IDS):
        raise ValueError("Invalid replication peer routing position")
    return random.Random(routing_seed(panel_id, question_id, round_index, agent_id)).sample(
        [agent for agent in AGENT_IDS if agent != agent_id], NUM_AGENTS - 1)


def seed_inventory(task_ids=None):
    """Audit every potential seed against all three prior token-budget panels."""
    if task_ids is None:
        task_ids = [task["id"] for task in bank.load_tasks()]
    if len(task_ids) != QUESTIONS or len(set(task_ids)) != QUESTIONS:
        raise ValueError("Seed audit requires exactly80 unique confirmation questions")
    seen, inventories = {}, {}
    cohorts = [("legacy-original", base.SEED_NAMESPACE, base.TASK_IDS),
               *(("legacy-" + panel, historical.SEED_NAMESPACES[panel], base.TASK_IDS)
                 for panel in historical.PANEL_IDS),
               *((panel, SEED_NAMESPACES[panel], task_ids) for panel in PANEL_IDS)]
    for panel_id, namespace, ids in cohorts:
        panel_seeds = []
        for question_id in ids:
            for round_index in range(1 + MAX_CALLS_PER_ARM // NUM_AGENTS):
                for agent_id in AGENT_IDS:
                    for purpose in ("generation", "routing"):
                        seed = _seed(namespace, question_id, round_index, agent_id, purpose)
                        if seed in seen:
                            raise ValueError("Random seed collision across legacy or fresh confirmation positions")
                        seen[seed] = (panel_id, question_id, round_index, agent_id, purpose)
                        panel_seeds.append(seed)
        inventories[panel_id] = {"positions": len(panel_seeds), "sha256": snapshot_hash(panel_seeds)}
    return {"audit": "generation_and_routing_disjoint_from_three_legacy_and_both_fresh_panels",
            "all_potential_seed_positions": len(seen), "legacy_positions": 10200,
            "fresh_positions": 27200, "collisions": 0,
            "rounds_including_initial": 17, "matched_across_arms_intentionally": True,
            "namespace_revision": NAMESPACE_REVISION, "panels": inventories}


def branch_target(plan, qrows):
    _check_plan(plan)
    _check_panel_rows(plan, qrows)
    if len({row.get("question_id") for row in qrows}) > 1:
        raise ValueError("A branch target requires records from one question")
    panels = [_branch_rows(qrows, arm) for arm in ARMS]
    if any(len(rows) < NUM_AGENTS for rows in panels):
        return None
    return max(plan["protocol_snapshot"]["additional_token_floor"],
               *(sum(token_cost(row) for row in rows[:NUM_AGENTS]) for rows in panels))

def _call(plan, task, round_index, agent_id, arm, answers, additional_index=None,
          target=None, spent=0):
    communicates = arm == "communication" and round_index > 0
    peers = choose_peers(plan["panel_id"], task["id"], round_index, agent_id) if communicates else []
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
    return {"call_index": len(answers), "pilot": "fresh_structure_confirmation", "panel_id": plan["panel_id"], "question_id": task["id"],
            "family": task["family"], "split": task["split"], "group_id": task["group_id"],
            "evaluation_set": "fresh_template_confirmation_no_previous_model_outcomes", "round": round_index,
            "agent_id": agent_id, "arm": arm, "profile": "strict_schema",
            "seed": generation_seed(plan["panel_id"], task["id"], round_index, agent_id),
            "routing_seed": routing_seed(plan["panel_id"], task["id"], round_index, agent_id) if communicates else None,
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
    _check_panel_rows(plan, answers)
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



def load_config(config_path=CONFIG_PATH):
    path = Path(config_path).resolve()
    data = path.read_bytes()
    config = strict_json(data.decode("utf-8"))
    if canonical(config) != canonical(EXPECTED_CONFIG):
        raise ValueError("Configuration differs from the frozen fresh confirmation protocol")
    return config


def load_plan(panel_id, config_path=CONFIG_PATH):
    if panel_id not in PANEL_IDS:
        raise ValueError("Unknown confirmation panel")
    path = Path(config_path).resolve()
    config = load_config(path)
    data = path.read_bytes()
    tasks = bank.load_tasks()
    groups = Counter(task["group_id"] for task in tasks)
    if (len(tasks) != QUESTIONS or len(groups) != GROUPS or set(groups.values()) != {VARIANTS_PER_GROUP}
            or Counter(task["family"] for task in tasks) != Counter({family: 20 for family in FAMILIES})
            or any(task["split"] != "confirmation" for task in tasks)
            or any(len({task["group_id"] for task in tasks if task["family"] == family}) != 10 for family in FAMILIES)):
        raise ValueError("Confirmation requires80 questions in40 balanced two-variant groups")
    if (Counter(task.get("novelty_class") for task in tasks)
            != Counter({"distinct_dependency": 72, "close_transfer": 8})
            or any(len({task["novelty_class"] for task in tasks if task["group_id"] == group}) != 1
                   for group in groups)):
        raise ValueError("Confirmation novelty strata differ from the predeclared36/4 template classification")
    legacy = base.load_benchmark_tasks()
    if ({task["id"] for task in tasks} & {task["id"] for task in legacy}
            or set(groups) & {task["group_id"] for task in legacy}
            or {task["prompt"] for task in tasks} & {task["prompt"] for task in legacy}):
        raise ValueError("Confirmation question/group/prompt overlaps the inspected legacy benchmark")
    members = (path, QUESTION_PATH, ROOT / "experiments/fresh_structure_study/bank.py",
               ROOT / "analysis/fresh_structure_design/size_plan.py",
               ROOT / "analysis/fresh_structure_design/size_plan.json")
    fingerprints = {str(member.resolve()): hashlib.sha256(member.read_bytes()).hexdigest() for member in members}
    return {"pilot": "fresh_structure_confirmation", "study_id": EXPERIMENT_ID,
            "panel_id": panel_id, "experiment_id": EXPERIMENT_ID + ":" + panel_id,
            "configuration_path": str(path), "configuration_sha256": hashlib.sha256(data).hexdigest(),
            "configuration_snapshot": config, "protocol_snapshot": panel_protocol(panel_id),
            "protocol_sha256": snapshot_hash(panel_protocol(panel_id)),
            "schema_sha256": snapshot_hash(STRICT_SCHEMA), "tasks_snapshot": copy.deepcopy(tasks),
            "cohort": {"questions": QUESTIONS, "structural_groups": GROUPS,
                       "families": {family: 20 for family in FAMILIES}, "split": "confirmation",
                       "previously_inspected_model_outcomes": False, "reused_answers": 0,
                       "variants_per_group": VARIANTS_PER_GROUP, "new_template_holdout": True},
            "source_fingerprints": fingerprints,
            "seed_validation": seed_inventory([task["id"] for task in tasks]),
            "planned_initial_calls": QUESTIONS * NUM_AGENTS,
            "minimum_calls": MINIMUM_CALLS, "max_new_calls": MAXIMUM_CALLS,
            "max_calls_per_arm": MAX_CALLS_PER_ARM}
