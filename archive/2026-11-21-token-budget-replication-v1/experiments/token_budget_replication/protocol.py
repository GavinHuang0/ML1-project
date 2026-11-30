"""Prospective seed-panel replication of the frozen matched-token experiment.

The completed pilot is preserved. Both new panels use explicit local namespaces;
no module globals are patched and no old answer or random seed is reused.
"""

import copy
import hashlib
import json
from pathlib import Path
import random

from run_format_followup import canonical, snapshot_hash, strict_json
from experiments.token_budget_pilot import protocol as base

ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = ROOT / "config/token_budget_replication.json"
EXPERIMENT_ID = "matched-token-budget-development-replication-v1"
PANEL_IDS = ("panel-02", "panel-03")
SEED_NAMESPACES = {panel: "matched-token-budget-development-v1-replication-v1:" + panel
                   for panel in PANEL_IDS}
NUM_AGENTS, AGENT_IDS, ARMS, SHARED_ARM = base.NUM_AGENTS, base.AGENT_IDS, base.ARMS, base.SHARED_ARM
FAMILIES, TASK_IDS = base.FAMILIES, base.TASK_IDS
BUDGET_FLOOR, MAX_CALLS_PER_ARM = base.BUDGET_FLOOR, base.MAX_CALLS_PER_ARM
MINIMUM_CALLS, MAXIMUM_CALLS = base.MINIMUM_CALLS, base.MAXIMUM_CALLS
SYSTEM, REVISION_SYSTEM, STRICT_SCHEMA = base.SYSTEM, base.REVISION_SYSTEM, base.STRICT_SCHEMA
context_budget, shared_response = base.context_budget, base.shared_response
# These are unchanged, pure local evaluators. Neither reads the panel's score.
token_cost, evaluate_call = base.token_cost, base.evaluate_call
_branch_rows = base._branch_rows
ORIGINAL_ARCHIVE = ROOT / "archive/2026-11-21-token-budget-pilot-v1"
ORIGINAL_MEMBER = "results/token-budget-pilot/windows-v1/run-manifest.json"
ORIGINAL_DIRECTORY = ORIGINAL_ARCHIVE / "results/token-budget-pilot/windows-v1"
REPLICATION_DECLARATION = {
    "replication_id": EXPERIMENT_ID,
    "new_panels": list(PANEL_IDS),
    "original_panel": "panel-01",
    "primary_evidence": "two_new_seed_panels_only_equal_panel_mean_family_balanced_accuracy",
    "aggregate_uncertainty": {
        "draws": 2000, "seed": 20261121,
        "method": "paired_family_stratified_whole_structural_group_bootstrap_preserving_both_panels",
        "panel_handling": "equal_weight_mean_of_two_fixed_new_panels_not_forty_independent_questions",
        "seed_uncertainty": "per_panel_spread_descriptive_two_panels_do_not_establish_seed_population_precision",
    },
    "original_evidence": "immutable_descriptive_reference_not_reclassified_as_new_replication",
    "stability_scope": "same_inspected_development_structures_not_new_holdout_generalization",
    "original_gains": ["full-v1-algebra-development-03", "full-v1-algebra-development-04",
                       "full-v1-units-development-05"],
    "gains_scope": "selected_from_original_panel_descriptive_recurrence_not_replication_primary",
    "change_policy": "generation_and_routing_namespaces_audit_identity_and_explicit_prospective_runtime_amendment",
    "runtime_amendment": {"environment_manifest": "token_budget_replication_environment.json",
                          "original_ollama_version": "0.40.16", "effective_ollama_version": "0.40.17",
                          "scope": "both_new_panels_only_before_any_replication_inference",
                          "original_comparison_runtime_confounded": True},
    "completion": "collect_both_declared_panels_no_performance_based_early_stop_or_substitution",
}
PROTOCOL_TEMPLATE = copy.deepcopy(base.PROTOCOL)
PROTOCOL_TEMPLATE.update(
    seed_namespace="explicit_panel_specific_namespace",
    seed_policy="question_round_agent_matched_across_arms_disjoint_across_panels",
    replication=copy.deepcopy(REPLICATION_DECLARATION))
EXPECTED_CONFIG = {
    "schema_version": 1, "experiment_id": EXPERIMENT_ID,
    "task_manifest": "full_benchmark.json", "task_ids": copy.deepcopy(TASK_IDS),
    "num_agents": NUM_AGENTS, "agent_ids": list(AGENT_IDS), "arms": list(ARMS),
    "selected_profile": "strict_schema", "environment_manifest": "token_budget_replication_environment.json",
    "panels": [{"panel_id": panel, "seed_namespace": SEED_NAMESPACES[panel]}
               for panel in PANEL_IDS],
    "original_reference": {"panel_id": "panel-01",
        "archive_directory": ORIGINAL_ARCHIVE.relative_to(ROOT).as_posix(),
        "run_directory": ORIGINAL_DIRECTORY.relative_to(ROOT).as_posix(),
        "manifest_member": ORIGINAL_MEMBER},
    "protocol": PROTOCOL_TEMPLATE,
}


def panel_protocol(panel_id):
    if panel_id not in PANEL_IDS:
        raise ValueError("Unknown replication panel")
    result = copy.deepcopy(PROTOCOL_TEMPLATE)
    result.update(panel_id=panel_id, seed_namespace=SEED_NAMESPACES[panel_id])
    return result


def _check_plan(plan):
    panel_id = plan.get("panel_id")
    if panel_id not in PANEL_IDS:
        raise ValueError("Unknown replication panel")
    if canonical(plan.get("configuration_snapshot")) != canonical(EXPECTED_CONFIG):
        raise ValueError("Configuration differs from the declared replication protocol")
    if canonical(plan.get("protocol_snapshot")) != canonical(panel_protocol(panel_id)):
        raise ValueError("Replication panel/protocol snapshot differs")
    if plan.get("experiment_id") != EXPERIMENT_ID + ":" + panel_id:
        raise ValueError("Replication experiment identity differs from its panel")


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


def seed_inventory():
    """All potential seeds across three panels/purposes; no collisions allowed.

    Includes round-zero routing positions conservatively even though unused.
    The paired three-arm reuse at one question/round/agent is intentional and
    is not counted three times in this collision audit.
    """
    namespaces = {"panel-01": base.SEED_NAMESPACE, **SEED_NAMESPACES}
    seen = {}
    inventories = {}
    for panel_id, namespace in namespaces.items():
        inventory = []
        for question_id in TASK_IDS:
            for round_index in range(1 + MAX_CALLS_PER_ARM // NUM_AGENTS):
                for agent_id in AGENT_IDS:
                    for purpose in ("generation", "routing"):
                        seed = _seed(namespace, question_id, round_index, agent_id, purpose)
                        if seed in seen:
                            raise ValueError("Random seed collision across declared panel positions")
                        seen[seed] = (panel_id, question_id, round_index, agent_id, purpose)
                        inventory.append(seed)
        inventories[panel_id] = {"positions": len(inventory), "sha256": snapshot_hash(inventory)}
    return {"audit": "generation_and_routing_disjoint_across_original_and_both_new_panels",
            "all_potential_seed_positions": len(seen), "collisions": 0,
            "rounds_including_initial": 1 + MAX_CALLS_PER_ARM // NUM_AGENTS,
            "matched_across_arms_intentionally": True, "panels": inventories}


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
    return {"call_index": len(answers), "pilot": "token_budget_replication", "panel_id": plan["panel_id"], "question_id": task["id"],
            "family": task["family"], "split": task["split"], "group_id": task["group_id"],
            "evaluation_set": "previously_inspected_development", "round": round_index,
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



def original_reference():
    inventory_path = ORIGINAL_ARCHIVE / "SHA256_INVENTORY.json"
    manifest_path = ORIGINAL_ARCHIVE / ORIGINAL_MEMBER
    inventory_data, manifest_data = inventory_path.read_bytes(), manifest_path.read_bytes()
    inventory = strict_json(inventory_data.decode("utf-8"))
    candidates = [row for row in inventory["files"] if row["archive_path"] == ORIGINAL_MEMBER]
    if (len(candidates) != 1 or len(manifest_data) != candidates[0]["bytes"]
            or hashlib.sha256(manifest_data).hexdigest() != candidates[0]["sha256"]):
        raise ValueError("Original panel differs from its preserved archive identity")
    manifest = strict_json(manifest_data.decode("utf-8"))
    if (manifest.get("status") != "complete" or manifest.get("calls_completed") != 844
            or canonical(manifest.get("configuration_snapshot")) != canonical(base.EXPECTED_CONFIG)
            or canonical(manifest.get("protocol_snapshot")) != canonical(base.PROTOCOL)):
        raise ValueError("Original reference is not the completed frozen token-budget pilot")
    return {"panel_id": "panel-01", "directory": str(ORIGINAL_DIRECTORY),
            "manifest_path": str(manifest_path), "manifest_sha256": hashlib.sha256(manifest_data).hexdigest(),
            "archive_inventory_path": str(inventory_path),
            "archive_inventory_sha256": hashlib.sha256(inventory_data).hexdigest(),
            "status": "complete", "calls_completed": 844, "new_calls_imported": 0}


def load_config(config_path=CONFIG_PATH):
    path = Path(config_path).resolve()
    data = path.read_bytes()
    config = strict_json(data.decode("utf-8"))
    if canonical(config) != canonical(EXPECTED_CONFIG):
        raise ValueError("Configuration differs from the declared replication protocol")
    return config


def load_plan(panel_id, config_path=CONFIG_PATH):
    if panel_id not in PANEL_IDS:
        raise ValueError("Unknown replication panel")
    path = Path(config_path).resolve()
    config = load_config(path)
    data = path.read_bytes()
    original_plan = base.load_plan()
    reference = original_reference()
    fingerprints = dict(original_plan["source_fingerprints"])
    for member in (path, Path(reference["manifest_path"]), Path(reference["archive_inventory_path"])):
        fingerprints[str(member.resolve())] = hashlib.sha256(member.read_bytes()).hexdigest()
    return {"pilot": "token_budget_replication", "replication_id": EXPERIMENT_ID,
            "panel_id": panel_id, "experiment_id": EXPERIMENT_ID + ":" + panel_id,
            "configuration_path": str(path), "configuration_sha256": hashlib.sha256(data).hexdigest(),
            "configuration_snapshot": config, "protocol_snapshot": panel_protocol(panel_id),
            "protocol_sha256": snapshot_hash(panel_protocol(panel_id)),
            "schema_sha256": snapshot_hash(STRICT_SCHEMA),
            "tasks_snapshot": copy.deepcopy(original_plan["tasks_snapshot"]),
            "cohort": copy.deepcopy(original_plan["cohort"]),
            "source_fingerprints": fingerprints, "original_panel_reference": reference,
            "seed_validation": seed_inventory(), "planned_initial_calls": 100,
            "minimum_calls": MINIMUM_CALLS, "max_new_calls": MAXIMUM_CALLS,
            "max_calls_per_arm": MAX_CALLS_PER_ARM}
