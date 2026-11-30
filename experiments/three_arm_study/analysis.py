"""Fixed three-arm, eight-round estimands; no outcome-dependent selection.

Exact integer outcome counts and rational percentile interpolation preserve
zero boundaries. Groups, both variants and all fixed seed panels stay paired.
"""

from collections import Counter
from fractions import Fraction
import random

from experiments.fresh_structure_study import panel_analysis as frozen
from experiments.long_horizon_study.analysis import _cost, _sum_cost, _csv_bytes, _json_bytes

ARMS = ("communication", "self_revision", "independent")
VOTERS = ("current_round", "accumulated")
PANEL_IDS = ("panel-01", "panel-02", "panel-03")
FAMILIES = ("reasoning", "evidence", "algebra", "units")
ROUNDS = 8
NUM_AGENTS = 5
BOOTSTRAP_DRAWS = 10000
BOOTSTRAP_SEED = 20261130
PAIRS = (("communication", "self_revision"), ("communication", "independent"), ("self_revision", "independent"))


def _percentile(values, p):
    """Interpolate the percentile exactly for integer/ratio-valued counts."""
    ordered = sorted(values)
    pos = p * (len(ordered) - 1)
    lo = pos.numerator // pos.denominator
    hi = min(lo + 1, len(ordered) - 1)
    return Fraction(ordered[lo]) + (Fraction(ordered[hi]) - Fraction(ordered[lo])) * (pos - lo)


def _metric(point_count, sample_counts, denominator, *, adjusted=False):
    point = Fraction(point_count, denominator)
    lo = _percentile(sample_counts, Fraction(1, 40)) / denominator
    hi = _percentile(sample_counts, Fraction(39, 40)) / denominator
    result = {"estimate": float(point), "estimate_fraction": str(point),
              "interval_95": [float(lo), float(hi)], "interval_95_fractions": [str(lo), str(hi)],
              "valid_bootstrap_draws": len(sample_counts), "total_bootstrap_draws": BOOTSTRAP_DRAWS,
              "interval_role": "nominal_paired_whole_group_conditional_on_three_fixed_panels"}
    if adjusted:
        low = _percentile(sample_counts, Fraction(1, 200)) / denominator
        high = _percentile(sample_counts, Fraction(199, 200)) / denominator
        result.update(interval_99_bonferroni_secondary_family=[float(low), float(high)],
                      interval_99_fractions=[str(low), str(high)],
                      secondary_family_size=5,
                      multiplicity="Five separate secondary comparisons use nominal 99% percentile intervals (Bonferroni); primary remains a separate 95% analysis. Bootstrap coverage is approximate, with no project-wide familywise guarantee.")
    return result


def _validate(manifest, answers, warmups):
    protocol = manifest["protocol_snapshot"]
    if (protocol.get("rounds") != ROUNDS or tuple(protocol.get("panel_ids", ())) != PANEL_IDS
            or tuple(protocol.get("arms", ARMS)) != ARMS or protocol.get("num_agents", 5) != 5):
        raise ValueError("Requires three arms, eight rounds, five agents and three fixed panels")
    tasks = manifest["tasks_snapshot"]
    by_id = {task["id"]: task for task in tasks}
    if not tasks or len(by_id) != len(tasks):
        raise ValueError("Expected unique nonempty question identities")
    groups = {}
    for task in tasks:
        if task["family"] not in FAMILIES or task.get("split") != "confirmation" or type(task["probability"]) is not bool:
            raise ValueError("All questions must be declared fresh confirmation tasks")
        Fraction(task["gold_fraction"])
        groups.setdefault(task["group_id"], []).append(task)
    if any(len(rows) != 2 or len({t["family"] for t in rows}) != 1 for rows in groups.values()):
        raise ValueError("Every structural group must contain two same-family variants")
    family_groups = Counter(rows[0]["family"] for rows in groups.values())
    if set(family_groups) != set(FAMILIES) or len(set(family_groups.values())) != 1:
        raise ValueError("All four families require equal numbers of whole groups")
    expected = {(task["id"], "shared", 0, agent) for task in tasks for agent in range(5)}
    expected |= {(task["id"], arm, r, agent) for task in tasks for arm in ARMS for r in range(1, 9) for agent in range(5)}
    if len(answers) != len(expected) * len(PANEL_IDS):
        raise ValueError("Three complete trajectories are required before analysis")
    if [r.get("call_index") for r in answers] != list(range(len(answers))):
        raise ValueError("Global answer journal must have unique ordered indices")
    sessions = {w["warm_session_id"]: w for w in warmups}
    if len(sessions) != len(warmups):
        raise ValueError("Warm session identities must be unique")
    buckets = {}
    for panel in PANEL_IDS:
        rows = [row for row in answers if row.get("panel_id") == panel]
        if [row["panel_call_index"] for row in rows] != list(range(len(rows))):
            raise ValueError("Each declared panel needs an ordered physical journal")
        actual = [(r["question_id"], r["arm"], r["round"], r["agent_id"]) for r in rows]
        if len(actual) != len(expected) or set(actual) != expected:
            raise ValueError("An arm, round, agent or question is missing or duplicated")
        _cost(rows)
        for row in rows:
            task = by_id[row["question_id"]]
            if any(row.get(k) != task[k] for k in ("family", "group_id", "split")):
                raise ValueError("Answer metadata differs from frozen task")
            session = sessions.get(row.get("warm_session_id"))
            if not session or session["panel_id"] != panel or session.get("call_index_before", 0) > row["call_index"]:
                raise ValueError("Each response requires its preceding declared warm session")
            if row["agent_id"] != 4 and any(row.get("voting_seconds", {}).values()):
                raise ValueError("Voting occurs only at completed five-candidate blocks")
            buckets.setdefault((panel, task["id"], row["arm"], row["round"]), []).append(row)
    for rows in buckets.values():
        rows.sort(key=lambda row: row["agent_id"])
    for warmup in warmups:
        if warmup.get("panel_id") not in PANEL_IDS:
            raise ValueError("Preload belongs to an undeclared panel")
    _cost(warmups, warmup=True)
    return tasks, groups, buckets


def _question_rows(tasks, buckets):
    rows = []
    for panel in PANEL_IDS:
        for task in tasks:
            initial = buckets[panel, task["id"], "shared", 0]
            for arm in ARMS:
                cumulative = list(initial)
                for r in range(9):
                    current = initial if r == 0 else buckets[panel, task["id"], arm, r]
                    if r:
                        cumulative.extend(current)
                    for voter in VOTERS:
                        candidates = current if voter == "current_round" else cumulative
                        rows.append({"panel_id": panel, "question_id": task["id"], "family": task["family"],
                                     "group_id": task["group_id"], "split": "confirmation", "arm": arm,
                                     "round": r, "voter": voter,
                                     "template_id": task.get("template_id", "synthetic_fixture"),
                                     "novelty_class": task.get("novelty_class", "declared_in_bank"),
                                     **frozen._vote(task, candidates), "logical_cost": _cost(cumulative, voter=voter)})
    return rows


def bootstrap_indices(groups):
    """Indices of whole balanced-family groups; all panels/variants stay paired."""
    names = sorted(groups)
    by_family = {family: [i for i, name in enumerate(names) if groups[name][0]["family"] == family] for family in FAMILIES}
    rng = random.Random(BOOTSTRAP_SEED)
    return [[rng.choice(by_family[f]) for f in FAMILIES for _ in by_family[f]] for _ in range(BOOTSTRAP_DRAWS)]


def report_bytes(manifest, answers, warmups):
    answers, warmups = list(answers), list(warmups)
    tasks, groups, buckets = _validate(manifest, answers, warmups)
    rows = _question_rows(tasks, buckets)
    names = sorted(groups)
    samples = bootstrap_indices(groups)
    denominator = len(tasks) * len(PANEL_IDS)
    by_key = {(a, v, r): [] for a in ARMS for v in VOTERS for r in range(9)}
    for row in rows:
        by_key[row["arm"], row["voter"], row["round"]].append(row)
    counts, draws, points, comparisons = {}, {}, {}, []
    for key, cases in by_key.items():
        arm, voter, r = key
        group_counts = Counter()
        for row in cases:
            group_counts[row["group_id"]] += int(row["correct"])
        values = [group_counts[name] for name in names]
        counts[key] = values
        draws[key] = [sum(values[i] for i in indices) for indices in samples]
        points[key] = sum(values)
        cost = _sum_cost(row["logical_cost"] for row in cases)
        comparisons.append({"arm": arm, "voter": voter, "round": r,
            "endpoint_role": "primary_endpoint_arm" if r == 8 and voter == "current_round" and arm != "independent" else "baseline" if r == 0 else "secondary",
            "question_panel_outcomes": denominator, "correct_question_panel_outcomes": points[key],
            "accuracy": points[key] / denominator, "family_balanced_accuracy": points[key] / denominator,
            "abstentions": sum(not row["answered"] for row in cases),
            "wrong_delivered_answers": sum(row["answered"] and not row["correct"] for row in cases),
            "logical_cost": cost,
            "mean_cost_per_question_panel": {f: value / denominator if value is not None else None for f, value in cost.items()},
            "observed_seed_panel_rates": {p: sum(row["correct"] for row in cases if row["panel_id"] == p) / len(tasks) for p in PANEL_IDS},
            "by_family": {f: {"correct": sum(row["correct"] for row in cases if row["family"] == f),
                                 "outcomes": sum(row["family"] == f for row in cases)} for f in FAMILIES},
            "uncertainty": {"family_balanced_accuracy": _metric(points[key], draws[key], denominator)}})

    def difference(keys, coefficients, adjusted=False):
        point = sum(points[k] * c for k, c in zip(keys, coefficients))
        sampled = [sum(draws[k][i] * c for k, c in zip(keys, coefficients)) for i in range(BOOTSTRAP_DRAWS)]
        return _metric(point, sampled, denominator, adjusted=adjusted)

    contrasts, secondary = [], []
    for voter in VOTERS:
        for r in range(9):
            for left, right in PAIRS:
                primary = voter == "current_round" and r == 8 and (left, right) == PAIRS[0]
                adjusted = r == 8 and not primary
                row = {"contrast": f"{left}_minus_{right}", "voter": voter, "round": r, "primary": primary,
                       "role": "primary" if primary else "prespecified_secondary_endpoint_family" if adjusted else "prespecified_descriptive",
                       "metric": difference([(left, voter, r), (right, voter, r)], [1, -1], adjusted)}
                contrasts.append(row)
                if adjusted:
                    secondary.append(row)
    primary = next(row for row in contrasts if row["primary"])
    within, late, depth_interactions, aggregation = [], [], [], []
    for arm in ARMS:
        for voter in VOTERS:
            for r in range(1, 9):
                within.append({"arm": arm, "voter": voter, "round": r, "role": "prespecified_descriptive",
                               "minus_initial_R0": difference([(arm, voter, r), (arm, voter, 0)], [1, -1]),
                               "minus_previous_round": difference([(arm, voter, r), (arm, voter, r - 1)], [1, -1])})
            late.append({"arm": arm, "voter": voter, "contrast": "R8_minus_R3", "role": "prespecified_descriptive",
                         "metric": difference([(arm, voter, 8), (arm, voter, 3)], [1, -1])})
    for left, right in PAIRS:
        for voter in VOTERS:
            depth_interactions.append({"contrast": f"{left}_minus_{right}_late_depth", "voter": voter,
                "definition": "(left_R8-left_R3)-(right_R8-right_R3)", "role": "prespecified_descriptive",
                "metric": difference([(left, voter, 8), (left, voter, 3), (right, voter, 8), (right, voter, 3)], [1, -1, -1, 1])})
        aggregation.append({"contrast": f"{left}_minus_{right}_aggregation_interaction", "round": 8,
            "definition": "(left_accum-right_accum)-(left_current-right_current)", "role": "prespecified_descriptive",
            "metric": difference([(left, "accumulated", 8), (right, "accumulated", 8),
                                  (left, "current_round", 8), (right, "current_round", 8)], [1, -1, -1, 1])})
    costs = []
    for voter in VOTERS:
        for left, right in PAIRS:
            a, b = by_key[left, voter, 8], by_key[right, voter, 8]
            item = {"contrast": f"{left}_minus_{right}", "voter": voter, "round": 8,
                    "role": "prespecified_descriptive_retained_work", "metrics": {}}
            for field in ("total_tokens", "operational_seconds"):
                def group_totals(cases):
                    result = {name: 0 for name in names}
                    for row in cases:
                        result[row["group_id"]] += row["logical_cost"][field]
                    return result
                ga, gb = group_totals(a), group_totals(b)
                values = [ga[name] - gb[name] for name in names]
                sd = sorted(sum(values[i] for i in indices) / denominator for indices in samples)
                def percentile(p):
                    x = (len(sd) - 1) * p
                    lo = int(x)
                    return sd[lo] + (sd[min(lo + 1, len(sd) - 1)] - sd[lo]) * (x - lo)
                item["metrics"][field + "_per_question_panel_difference"] = {
                    "estimate": sum(values) / denominator, "interval_95": [percentile(.025), percentile(.975)]}
            costs.append(item)
    physical = _cost(answers)
    initial = _cost(r for r in answers if r["arm"] == "shared")
    warm = _cost(warmups, warmup=True)
    unknown = len(manifest.get("uncertain_request_history", [])) + int(manifest.get("request_outcome_uncertain") is True)
    unknown_preloads = len(manifest.get("uncertain_preload_history", [])) + int(manifest.get("preload_outcome_uncertain") is True)
    for item in costs:
        item.update(cost_accounting_complete=unknown == 0, unknown_request_count=unknown,
                    scope="complete_retained_work" if unknown == 0 else "retained_work_only_unknown_failed_request_cost_not_reconstructed")
    summary = {"schema_version": 1, "experiment_id": manifest.get("study_id", "fresh-three-arm-eight-round-v1"),
        "scope": "fixed_candidate_three_arm_eight_round_fresh_confirmation", "arms": list(ARMS),
        "questions_per_panel": len(tasks), "structural_groups": len(groups), "variants_per_group": 2,
        "novelty_groups": dict(Counter(group[0].get("novelty_class", "declared_in_bank") for group in groups.values())),
        "panel_ids": list(PANEL_IDS), "question_panel_outcomes": denominator, "rounds": 8, "num_agents": 5,
        "primary_endpoint": {"voter": "current_round", "round": 8}, "primary_contrast": primary,
        "secondary_endpoint_family": secondary, "comparisons": comparisons, "paired_contrasts": contrasts,
        "within_arm_round_effects": within, "late_depth_effects": late,
        "arm_by_depth_interactions": depth_interactions, "arm_by_voter_interactions": aggregation,
        "paired_R8_resource_differences": costs,
        "selection_performed": False, "validation_questions": 0,
        "physical_generation_cost": physical, "initial_generation_cost": initial,
        "arm_additional_cost": {arm: _cost(r for r in answers if r["arm"] == arm) for arm in ARMS},
        "warmup_cost": warm, "total_physical_cost_including_warmups": _sum_cost([physical, warm]),
        "preload_loading_seconds_known": warm["loading_seconds"] is not None,
        "unknown_request_count": unknown, "unknown_preload_count": unknown_preloads,
        "cost_accounting_complete": unknown == 0,
        "total_physical_cost_accounting_complete": unknown == 0 and unknown_preloads == 0,
        "physical_cost_scope": "complete_retained_generation_work" if unknown == 0 else "measured_returned_work_only",
        "bootstrap": {"draws": BOOTSTRAP_DRAWS, "seed": BOOTSTRAP_SEED,
            "unit": "whole_template_group_with_both_variants_and_all_three_fixed_panels",
            "family_stratified": True, "seed_panels_resampled": False,
            "primary_interval": "nominal95_percent_paired_group_percentile",
            "secondary_endpoint_family": "Five additional R8 comparisons: nominal95 and Bonferroni99; separate from the primary family, no project-wide FWER guarantee.",
            "other_analyses": "prespecified_descriptive_nominal95_not_simultaneous",
            "exact_arithmetic": "Accuracy points/percentiles computed from integer group counts with Fraction interpolation; exact zero retained."},
        "interpretation_checks": {"primary_interval_strictly_favors_communication": primary["metric"]["interval_95"][0] > 0,
            "primary_interval_strictly_favors_self_revision": primary["metric"]["interval_95"][1] < 0,
            "equivalence_test_performed": False, "equal_candidates_not_equal_tokens_or_time": True},
        "notes": [
            "Independent batches contain fresh original-question calls, not iterative reasoning rounds.",
            "Current uses final five; accumulated uses all45 including sharedR0. Both voters use the identical generated responses.",
            "Shared initialization is counted once physically and once in each logical policy; sum of three policy costs double-counts initialization twice.",
            "Operational time charges only the selected voter's cumulative anytime-output work; physical time charges both timed voters.",
            "Cold preloads, journaling, audits, pauses and idle time are excluded from operational service time and reported separately.",
            "All loading within scored requests stays charged. Timing is serial local work, not parallel end-user latency.",
            "An unknown failed request does not become a synthetic zero-cost response; relative costs may also be incomplete when such work is arm-specific.",
            "No validation selector, budget stopping, agreement stopping or outcome-adaptive sample-size change is performed.",
            "Intervals condition on three observed seed panels. Numerical variants/panels/agents are not independent structural replicates."]}
    return {"summary.json": _json_bytes(summary), "comparisons.csv": _csv_bytes(comparisons), "per_question.csv": _csv_bytes(rows)}
