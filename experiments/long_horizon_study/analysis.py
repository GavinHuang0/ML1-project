"""Frozen paired eight-update communication-versus-self estimands.

Current-round R8 is the only primary endpoint.  The accumulated voter, curves,
trajectory means and time-penalty grid are prespecified secondary descriptions;
none selects a round, voter or operating policy.  Scoring and plurality are
delegated to the already frozen exact-expression implementation.
"""

from collections import Counter
import csv
from fractions import Fraction
import io
import json
import math
import random

from experiments.fresh_structure_study import panel_analysis as frozen


ARMS = ("communication", "self_revision")
VOTERS = ("current_round", "accumulated")
PANEL_IDS = ("panel-01", "panel-02")
ROUNDS = 8
NUM_AGENTS = 5
BOOTSTRAP_DRAWS = 2000
BOOTSTRAP_SEED = 20261123
TIME_PENALTIES_PP_PER_SECOND = (0, .1, .25, .5, 1, 2)
COST_FIELDS = ("calls", "input_tokens", "output_tokens", "total_tokens",
               "request_seconds", "generation_operational_seconds", "voting_seconds",
               "operational_seconds", "loading_seconds")


def _json_bytes(value):
    return (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")


def _csv_bytes(rows):
    stream = io.StringIO(newline="")
    columns = list(dict.fromkeys(key for row in rows for key in row))
    writer = csv.DictWriter(stream, fieldnames=columns, lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({key: json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
                         if isinstance(value, (dict, list, tuple)) else value
                         for key, value in row.items()})
    return stream.getvalue().encode("utf-8")


def _finite_duration(value, name):
    if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
        raise ValueError(f"{name} must be a finite nonnegative measured duration")
    return value


def _cost(records, warmup=False, voter=None):
    records = list(records)
    result = {key: 0 for key in COST_FIELDS}
    result["calls"] = len(records)
    for row in records:
        raw = row["raw"]
        if warmup:
            # Empty-prompt preload responses do not necessarily return token
            # counters.  They contain no generated experimental response.
            prompt, output = raw.get("prompt_eval_count", 0), raw.get("eval_count", 0)
            if row.get("type") != "preload" or any(type(value) is not int or value != 0 for value in (prompt, output)):
                raise ValueError("Empty preload warm-ups must have zero tokens whenever token counts are returned")
        else:
            frozen._token_cost(row)
            prompt, output = raw["prompt_eval_count"], raw["eval_count"]
        request = _finite_duration(row.get("elapsed_seconds"), "Request time")
        operational = _finite_duration(row.get("operational_seconds", request if warmup else None), "Operational time")
        if operational + 1e-8 < request:
            raise ValueError("Operational time cannot exclude the measured model request")
        loading = raw.get("load_duration")
        if not (warmup and loading is None) and (type(loading) is not int or loading < 0):
            raise ValueError("Loading duration must retain known nonnegative nanoseconds")
        voting_times = row.get("voting_seconds", {})
        if not isinstance(voting_times, dict) or set(voting_times) - set(VOTERS):
            raise ValueError("Voting duration names must identify only the frozen voters")
        for value in voting_times.values():
            _finite_duration(value, "Voting time")
        voting = sum(voting_times.values()) if voter is None else voting_times.get(voter, 0)
        result["input_tokens"] += prompt
        result["output_tokens"] += output
        result["request_seconds"] += request
        result["generation_operational_seconds"] += operational
        result["voting_seconds"] += voting
        result["operational_seconds"] += operational + voting
        if loading is None:
            result["loading_seconds"] = None
        elif result["loading_seconds"] is not None:
            result["loading_seconds"] += loading / 1e9
    result["total_tokens"] = result["input_tokens"] + result["output_tokens"]
    return result


def _sum_cost(costs):
    costs = list(costs)
    return {key: sum(cost[key] for cost in costs) if all(cost[key] is not None for cost in costs) else None
            for key in COST_FIELDS}


def _flatten(records):
    if isinstance(records, dict):
        result = [row for panel_id in PANEL_IDS for row in records.get(panel_id, [])]
        return sorted(result, key=lambda row: row["call_index"]) if result and all("panel_call_index" in row for row in result) else result
    return list(records)


def _validate(manifest, answers, warmups):
    protocol = manifest["protocol_snapshot"]
    if protocol.get("rounds") != ROUNDS or tuple(protocol.get("panel_ids", ())) != PANEL_IDS:
        raise ValueError("Analysis requires the fixed eight-round, two-panel declaration")
    if protocol.get("num_agents", NUM_AGENTS) != NUM_AGENTS:
        raise ValueError("The declared agent count must remain five")
    tasks = manifest["tasks_snapshot"]
    ids = [task["id"] for task in tasks]
    if not tasks or len(set(ids)) != len(ids):
        raise ValueError("Task snapshot requires unique nonempty question identities")
    groups = {}
    for task in tasks:
        if task["family"] not in frozen.FAMILIES or type(task["probability"]) is not bool:
            raise ValueError("Unknown task family or probability declaration")
        Fraction(task["gold_fraction"])
        groups.setdefault(task["group_id"], []).append(task)
        if task.get("split") not in ("validation", "confirmation"):
            raise ValueError("Every task needs its frozen validation or confirmation role")
    if any(len(group) != 2 or len({task["family"] for task in group}) != 1 for group in groups.values()):
        raise ValueError("Each structural group must contain two variants within one family")
    buckets = {}
    if any("panel_call_index" in row for row in answers):
        if any("panel_call_index" not in row for row in answers) or [row.get("call_index") for row in answers] != list(range(len(answers))):
            raise ValueError("Global physical-call indices must be a unique ordered journal")
    expected = {(task["id"], "shared", 0, agent) for task in tasks for agent in range(NUM_AGENTS)}
    expected |= {(task["id"], arm, round_id, agent) for task in tasks for arm in ARMS
                 for round_id in range(1, ROUNDS + 1) for agent in range(NUM_AGENTS)}
    for panel_id in PANEL_IDS:
        rows = [row for row in answers if row.get("panel_id") == panel_id]
        if [row.get("panel_call_index", row.get("call_index")) for row in rows] != list(range(len(rows))):
            raise ValueError("Each panel needs its own unique ordered physical-call journal")
        keys = [(row.get("question_id"), row.get("arm"), row.get("round"), row.get("agent_id")) for row in rows]
        if len(keys) != len(expected) or set(keys) != expected:
            raise ValueError("Both arms must complete all eight rounds and every shared initial candidate")
        if any(not isinstance(row.get("warm_session_id"), str) or not row["warm_session_id"] for row in rows):
            raise ValueError("Every generated answer needs a warm session identity")
        _cost(rows)
        if any(row["agent_id"] != NUM_AGENTS - 1 and any(row.get("voting_seconds", {}).values()) for row in rows):
            raise ValueError("Only the last agent in a complete synchronous block can carry voting time")
        for row in rows:
            task_id, arm, round_id, _ = (row["question_id"], row["arm"], row["round"], row["agent_id"])
            buckets.setdefault((panel_id, task_id, arm, round_id), []).append(row)
    if len(answers) != len(expected) * len(PANEL_IDS):
        raise ValueError("Evidence contains an undeclared panel")
    for rows in buckets.values():
        rows.sort(key=lambda row: row["agent_id"])
    for warmup in warmups:
        if warmup.get("panel_id") not in PANEL_IDS or not warmup.get("warm_session_id"):
            raise ValueError("Warm-up evidence requires a declared panel and session")
    _cost(warmups, warmup=True)
    return tasks, buckets


def bootstrap_indices(tasks):
    """Resample whole groups within family, preserving variants and both seeds."""
    families = {}
    for index, task in enumerate(tasks):
        families.setdefault(task["family"], {}).setdefault(task["group_id"], []).append(index)
    rng = random.Random(BOOTSTRAP_SEED)
    result = []
    for _ in range(BOOTSTRAP_DRAWS):
        draw = []
        for family in sorted(families):
            groups = families[family]
            names = sorted(groups)
            for _ in names:
                draw.extend(groups[rng.choice(names)])
        result.append(draw)
    return result


def _interval(point, samples):
    ordered = sorted(samples)
    def percentile(p):
        pos = (len(ordered) - 1) * p
        lo, hi = math.floor(pos), math.ceil(pos)
        return ordered[lo] + (ordered[hi] - ordered[lo]) * (pos - lo)
    return {"estimate": point, "interval_95": [percentile(.025), percentile(.975)] if ordered else None,
            "valid_bootstrap_draws": len(ordered), "total_bootstrap_draws": BOOTSTRAP_DRAWS}


def _question_rows(tasks, buckets):
    result = []
    for panel_id in PANEL_IDS:
        for task in tasks:
            initial = buckets[panel_id, task["id"], "shared", 0]
            for arm in ARMS:
                cumulative = list(initial)
                for round_id in range(ROUNDS + 1):
                    current = initial if round_id == 0 else buckets[panel_id, task["id"], arm, round_id]
                    if round_id:
                        cumulative.extend(current)
                    for voter in VOTERS:
                        cost = _cost(cumulative, voter=voter)
                        candidates = current if voter == "current_round" else cumulative
                        result.append({"panel_id": panel_id, "question_id": task["id"],
                            "family": task["family"], "group_id": task["group_id"],
                            "split": task.get("split", "confirmation"), "arm": arm,
                            "round": round_id, "voter": voter,
                            "endpoint_role": "primary" if round_id == ROUNDS and voter == "current_round"
                                else "baseline" if round_id == 0 else "secondary",
                            **frozen._vote(task, candidates), "logical_cost": cost})
    return result


def _macro(values, tasks, indices=None):
    indices = range(len(tasks)) if indices is None else indices
    families = {}
    for index in indices:
        families.setdefault(tasks[index]["family"], []).append(values[index])
    return sum(sum(group) / len(group) for group in families.values()) / len(families)


def _aggregate(tasks, rows, sampled):
    by_key = {(arm, voter, round_id): [] for arm in ARMS for voter in VOTERS for round_id in range(ROUNDS + 1)}
    for row in rows:
        by_key[row["arm"], row["voter"], row["round"]].append(row)
    points, draws, comparisons = {}, {}, []
    for key, cases in by_key.items():
        arm, voter, round_id = key
        by_panel = {panel_id: [row for row in cases if row["panel_id"] == panel_id] for panel_id in PANEL_IDS}
        # Rows retain snapshot order within every panel/key.
        values = [sum(by_panel[p][i]["correct"] for p in PANEL_IDS) / len(PANEL_IDS)
                  for i in range(len(tasks))]
        point = _macro(values, tasks)
        samples = [_macro(values, tasks, indices) for indices in sampled]
        points[key], draws[key] = point, samples
        cost = _sum_cost(row["logical_cost"] for row in cases)
        n = len(cases)
        comparisons.append({"arm": arm, "voter": voter, "round": round_id,
            "endpoint_role": "primary" if round_id == ROUNDS and voter == "current_round"
                else "baseline" if round_id == 0 else "secondary",
            "question_panel_outcomes": n, "correct_question_panel_outcomes": sum(row["correct"] for row in cases),
            "accuracy": sum(row["correct"] for row in cases) / n,
            "family_balanced_accuracy": point, "abstentions": sum(not row["answered"] for row in cases),
            "logical_cost": cost, "mean_cost_per_question_panel": {field: value / n for field, value in cost.items()},
            "observed_seed_panel_rates": {p: _macro([row["correct"] for row in by_panel[p]], tasks) for p in PANEL_IDS},
            "by_family": {family: {"correct": sum(row["correct"] for row in cases if row["family"] == family),
                "outcomes": sum(row["family"] == family for row in cases)} for family in sorted({task["family"] for task in tasks})},
            "uncertainty": {"family_balanced_accuracy": _interval(point, samples)}})
    contrasts = []
    for voter in VOTERS:
        for round_id in range(ROUNDS + 1):
            c, s = ("communication", voter, round_id), ("self_revision", voter, round_id)
            contrasts.append({"contrast": "communication_minus_self_revision", "voter": voter, "round": round_id,
                "primary": voter == "current_round" and round_id == ROUNDS,
                "metric": _interval(points[c] - points[s], [a - b for a, b in zip(draws[c], draws[s])])})
    trajectories = []
    for voter in VOTERS:
        values = {arm: sum(points[arm, voter, r] for r in range(1, ROUNDS + 1)) / ROUNDS for arm in ARMS}
        sample_differences = [sum(draws["communication", voter, r][i] - draws["self_revision", voter, r][i]
                                  for r in range(1, ROUNDS + 1)) / ROUNDS for i in range(len(sampled))]
        trajectories.append({"voter": voter, "role": "prespecified_secondary", "rounds": list(range(1, ROUNDS + 1)),
            "definition": "Equal-weight mean of per-round family-balanced accuracy at R1 through R8; R0 excluded.",
            "accuracy_by_arm": values, "communication_minus_self_revision": _interval(
                values["communication"] - values["self_revision"], sample_differences)})
    within_arm = []
    for arm in ARMS:
        for voter in VOTERS:
            for round_id in range(1, ROUNDS + 1):
                current = arm, voter, round_id
                initial = arm, voter, 0
                previous = arm, voter, round_id - 1
                within_arm.append({"arm": arm, "voter": voter, "round": round_id,
                    "role": "prespecified_secondary", "primary": False,
                    "minus_initial_R0": _interval(points[current] - points[initial],
                        [a - b for a, b in zip(draws[current], draws[initial])]),
                    "minus_previous_round": _interval(points[current] - points[previous],
                        [a - b for a, b in zip(draws[current], draws[previous])])})
    return comparisons, contrasts, trajectories, within_arm


def select_policies(manifest, validationanswers):
    """Lock operational stopping rules using only rerun development questions.

    The caller must bind this exact result in ``selection_snapshot`` before any
    confirmation dispatch.  The runner enforces that temporal ordering; final
    analysis additionally reproduces every selected policy from its evidence.
    """
    tasks = [task for task in manifest["tasks_snapshot"] if task.get("split") == "validation"]
    if not tasks:
        raise ValueError("Operational selection requires explicitly declared validation questions")
    answers = _flatten(validationanswers)
    local = {**manifest, "tasks_snapshot": tasks}
    tasks, buckets = _validate(local, answers, [])
    rows = _question_rows(tasks, buckets)
    comparisons, _, _, _ = _aggregate(tasks, rows, [])
    policies = []
    for arm in ARMS:
        for voter in VOTERS:
            eligible = [row for row in comparisons if row["arm"] == arm and row["voter"] == voter]
            for penalty in TIME_PENALTIES_PP_PER_SECOND:
                def utility(row):
                    return row["family_balanced_accuracy"] - penalty / 100 * row["mean_cost_per_question_panel"]["operational_seconds"]
                selected = max(eligible, key=lambda row: (utility(row), -row["round"]))
                policies.append({"arm": arm, "voter": voter, "penalty_pp_per_extra_second": penalty,
                    "selected_round": selected["round"], "validation_accuracy": selected["family_balanced_accuracy"],
                    "validation_operational_seconds_per_question": selected["mean_cost_per_question_panel"]["operational_seconds"],
                    "validation_utility": utility(selected)})
    return {"schema_version": 1, "role": "operational_validation_only",
        "validation_question_ids": [task["id"] for task in tasks],
        "validation_groups": len({task["group_id"] for task in tasks}),
        "selection_rule": "Maximize family-balanced accuracy_fraction minus penalty/100 times cumulative operational seconds per question; exact utility ties choose the fewer-round policy.",
        "round_candidates": list(range(ROUNDS + 1)), "policies": policies,
        "validation_data_role": "Previously inspected questions rerun with new study seeds; development only, never primary confirmation evidence."}


def _locked_policy_results(selection, comparisons, tasks, rows, sampled):
    lookup = {(row["arm"], row["voter"], row["round"]): row for row in comparisons}
    policies = []
    for policy in selection["policies"]:
        row = lookup[policy["arm"], policy["voter"], policy["selected_round"]]
        penalty = policy["penalty_pp_per_extra_second"]
        seconds = row["mean_cost_per_question_panel"]["operational_seconds"]
        policies.append({**policy, "role": "validation_locked_confirmation_secondary",
            "confirmation_accuracy": row["family_balanced_accuracy"],
            "confirmation_accuracy_uncertainty": row["uncertainty"]["family_balanced_accuracy"],
            "confirmation_operational_seconds_per_question": seconds,
            "confirmation_utility": row["family_balanced_accuracy"] - penalty / 100 * seconds,
            "confirmation_correct_outcomes": row["correct_question_panel_outcomes"],
            "confirmation_outcomes": row["question_panel_outcomes"],
            "logical_cost": row["logical_cost"]})
    paired = []
    case_lookup = {(row["arm"], row["voter"], row["round"], row["panel_id"], row["question_id"]): row for row in rows}
    for voter in VOTERS:
        for penalty in TIME_PENALTIES_PP_PER_SECOND:
            members = {row["arm"]: row for row in policies if row["voter"] == voter and
                       row["penalty_pp_per_extra_second"] == penalty}
            c, s = members["communication"], members["self_revision"]
            accuracy_differences, time_differences = [], []
            for task in tasks:
                c_cases = [case_lookup["communication", voter, c["selected_round"], panel, task["id"]] for panel in PANEL_IDS]
                s_cases = [case_lookup["self_revision", voter, s["selected_round"], panel, task["id"]] for panel in PANEL_IDS]
                accuracy_differences.append(sum(row["correct"] for row in c_cases) / len(PANEL_IDS)
                    - sum(row["correct"] for row in s_cases) / len(PANEL_IDS))
                time_differences.append(sum(row["logical_cost"]["operational_seconds"] for row in c_cases) / len(PANEL_IDS)
                    - sum(row["logical_cost"]["operational_seconds"] for row in s_cases) / len(PANEL_IDS))
            accuracy_samples = [_macro(accuracy_differences, tasks, indices) for indices in sampled]
            utility_samples = [accuracy - penalty / 100 * _macro(time_differences, tasks, indices)
                               for accuracy, indices in zip(accuracy_samples, sampled)]
            accuracy_difference = c["confirmation_accuracy"] - s["confirmation_accuracy"]
            utility_difference = c["confirmation_utility"] - s["confirmation_utility"]
            paired.append({"voter": voter, "penalty_pp_per_extra_second": penalty,
                "communication_selected_round": c["selected_round"], "self_revision_selected_round": s["selected_round"],
                "confirmation_accuracy_difference": accuracy_difference,
                "confirmation_accuracy_difference_uncertainty": _interval(accuracy_difference, accuracy_samples),
                "confirmation_operational_seconds_difference": c["confirmation_operational_seconds_per_question"] - s["confirmation_operational_seconds_per_question"],
                "confirmation_utility_difference": utility_difference,
                "confirmation_utility_difference_uncertainty": _interval(utility_difference, utility_samples),
                "role": "descriptive_validation_locked_secondary"})
    return {"role": "validation_locked_confirmation_secondary", "policies": policies,
        "communication_minus_self_revision": paired,
        "confirmation_used_for_selection": False, "primary_R8_unchanged": True,
        "validation_tuning_cost_reported_separately": True}


def _time_sensitivity(comparisons):
    utilities = []
    for row in comparisons:
        cost = row["mean_cost_per_question_panel"]
        for penalty in TIME_PENALTIES_PP_PER_SECOND:
            utilities.append({"arm": row["arm"], "voter": row["voter"], "round": row["round"],
                "penalty_pp_per_extra_second": penalty,
                "accuracy": row["family_balanced_accuracy"],
                "operational_seconds_per_question": cost["operational_seconds"],
                "utility": row["family_balanced_accuracy"] - penalty / 100 * cost["operational_seconds"]})
    # Voters share all physical work at a given checkpoint; both remain visible.
    frontier = []
    for row in comparisons:
        accuracy, seconds = row["family_balanced_accuracy"], row["mean_cost_per_question_panel"]["operational_seconds"]
        dominated = any(other["family_balanced_accuracy"] >= accuracy and
            other["mean_cost_per_question_panel"]["operational_seconds"] <= seconds and
            (other["family_balanced_accuracy"] > accuracy or other["mean_cost_per_question_panel"]["operational_seconds"] < seconds)
            for other in comparisons)
        frontier.append({"arm": row["arm"], "voter": row["voter"], "round": row["round"],
            "accuracy": accuracy, "operational_seconds_per_question": seconds, "point_estimate_nondominated": not dominated})
    return {"role": "prespecified_descriptive_only", "selection_performed": False,
        "time_definition": "Prompt construction plus measured request plus exact scoring plus only the selected voter's cumulative reference-blind vote time; research audit and journaling excluded.",
        "cost_includes_shared_initialization": True, "warmup_cost_excluded_and_reported_separately": True,
        "penalty_grid_pp_per_extra_second": list(TIME_PENALTIES_PP_PER_SECOND),
        "utility_definition": "accuracy_fraction - (penalty_pp_per_second / 100) * cumulative_operational_seconds_per_question",
        "no_extrapolation": True, "utility_grid": utilities, "observed_accuracy_time_frontier": frontier}


def report_bytes(manifest, answers, warmups):
    """Return deterministic reports only after complete paired evidence validates."""
    answers, warmups = _flatten(answers), _flatten(warmups)
    all_tasks, buckets = _validate(manifest, answers, warmups)
    sessions = {row["warm_session_id"]: row for row in warmups}
    if len(sessions) != len(warmups) or any(row["warm_session_id"] not in sessions
            or sessions[row["warm_session_id"]]["panel_id"] != row["panel_id"]
            or sessions[row["warm_session_id"]].get("call_index_before", 0) > row["call_index"]
            for row in answers):
        raise ValueError("Every answer must refer to a unique measured preload session for its panel")
    tasks = [task for task in all_tasks if task["split"] == "confirmation"]
    validation_tasks = [task for task in all_tasks if task["split"] == "validation"]
    if not tasks or not validation_tasks:
        raise ValueError("Study needs separate operational validation and new confirmation tasks")
    ids = {task["id"] for task in tasks}
    validation_answers = [row for row in answers if row["question_id"] not in ids]
    selection = select_policies(manifest, validation_answers)
    if manifest.get("selection_snapshot") != selection:
        raise ValueError("Validation selection lock is missing or does not reproduce the saved validation evidence")
    for panel_id in PANEL_IDS:
        validation_indices = [row.get("panel_call_index", row["call_index"]) for row in validation_answers if row["panel_id"] == panel_id]
        confirmation_indices = [row.get("panel_call_index", row["call_index"]) for row in answers if row["panel_id"] == panel_id and row["question_id"] in ids]
        if max(validation_indices) >= min(confirmation_indices):
            raise ValueError("Validation calls must precede confirmation in every panel")
    rows = _question_rows(tasks, buckets)
    sampled = bootstrap_indices(tasks)
    comparisons, contrasts, trajectories, within_arm = _aggregate(tasks, rows, sampled)
    primary = next(row for row in contrasts if row["primary"])
    physical = _cost(answers)
    initial = _cost(row for row in answers if row["arm"] == "shared")
    additional = {arm: _cost(row for row in answers if row["arm"] == arm) for arm in ARMS}
    warmup_cost = _cost(warmups, warmup=True)
    unknown_requests = len(manifest.get("uncertain_request_history", [])) + int(manifest.get("request_outcome_uncertain") is True)
    unknown_preloads = len(manifest.get("uncertain_preload_history", [])) + int(manifest.get("preload_outcome_uncertain") is True)
    timing = _time_sensitivity(comparisons)
    timing.update(cost_accounting_complete=unknown_requests == 0,
                  unknown_request_count=unknown_requests,
                  cost_scope="complete_retained_generation_work" if unknown_requests == 0 else "measured_returned_work_only")
    summary = {"schema_version": 1, "experiment_id": manifest.get("experiment_id", manifest.get("study_id", "long-horizon-study-v1")),
        "scope": "paired_eight_round_communication_vs_self_revision", "panel_ids": list(PANEL_IDS),
        "questions_per_panel": len(tasks), "question_panel_outcomes": len(tasks) * len(PANEL_IDS),
        "all_generated_questions_per_panel": len(all_tasks),
        "validation_questions_per_panel": len(validation_tasks),
        "structural_groups": len({task["group_id"] for task in tasks}), "variants_per_group": 2,
        "num_agents": NUM_AGENTS, "rounds": ROUNDS, "primary_endpoint": {"voter": "current_round", "round": ROUNDS},
        "primary_contrast": primary, "comparisons": comparisons, "paired_contrasts": contrasts,
        "trajectory_mean": trajectories, "within_arm_round_effects": within_arm,
        "selection_performed": False,
        "physical_generation_cost": physical, "initial_generation_cost": initial,
        "confirmation_generation_cost": _cost(row for row in answers if row["question_id"] in ids),
        "validation_generation_cost": _cost(validation_answers),
        "arm_additional_cost": additional, "warmup_cost": warmup_cost,
        "cost_accounting_complete": unknown_requests == 0,
        "warm_policy_cost_accounting_complete": unknown_requests == 0,
        "total_physical_cost_accounting_complete": unknown_requests == 0 and unknown_preloads == 0,
        "unknown_request_count": unknown_requests,
        "unknown_preload_count": unknown_preloads,
        "physical_cost_scope": "complete_retained_generation_work" if unknown_requests == 0 else "measured_returned_work_only",
        "cold_start_cost_scope": "complete_retained_preload_work" if unknown_preloads == 0 else "measured_returned_preloads_only",
        "policy_timing_scope": "Anytime-output policy: the selected voter's reference-blind vote is delivered after every completed R0 through stopping-round panel; cumulative voting work is charged, rather than assuming terminal-only output.",
        "preload_loading_seconds_known": warmup_cost["loading_seconds"] is not None,
        "total_cost_known_partial_loading_missing": warmup_cost["loading_seconds"] is None,
        "total_physical_cost_including_warmups": _sum_cost([physical, warmup_cost]),
        "bootstrap": {"draws": BOOTSTRAP_DRAWS, "seed": BOOTSTRAP_SEED,
            "unit": "whole_template_group_with_both_variants_and_both_seed_panels",
            "family_stratified": True, "seed_panels_resampled": False,
            "interval_scope": "Nominal group-bootstrap intervals conditional on the two observed seed panels; secondary intervals are descriptive."},
        "time_penalty_sensitivity": timing,
        "validation_selection_snapshot": selection,
        "locked_operational_policies": _locked_policy_results(selection, comparisons, tasks, rows, sampled),
        "interpretation_checks": {"primary_interval_strictly_favors_communication": primary["metric"]["interval_95"][0] > 0,
            "primary_interval_strictly_favors_self_revision": primary["metric"]["interval_95"][1] < 0,
            "fixed_primary_R8_no_validation_selection": True, "equal_rounds_not_equal_tokens": True},
        "notes": ["Shared initial calls are counted once physically and once in each policy's logical cumulative cost.",
            "Physical operational totals include both reference-blind voters actually timed; each logical policy is charged only its selected voter.",
            "All R0 through R8 current-round and accumulated estimates use the same generated calls; neither voter is selected after inference.",
            "R1 through R8 trajectory means exclude initialization and do not treat rounds as independent data.",
            "Warm-up costs are separately retained; all measured generation-call loading is included in policy costs.",
            "Time penalties and observed frontiers do not select or validate a deployable policy, and no cost or accuracy curve is extrapolated."]}
    return {"summary.json": _json_bytes(summary), "comparisons.csv": _csv_bytes(comparisons),
            "per_question.csv": _csv_bytes(rows)}
