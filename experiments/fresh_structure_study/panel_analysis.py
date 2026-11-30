"""Read-only exact scoring for a frozen fresh-template token-budget study.

Every arm uses one label-free exact plurality over the same kind of accumulated
candidate pool. Token targets are common, but actual expenditures may differ by
the last request; every returned request is charged and every candidate retained.
"""

from collections import Counter
import csv
from fractions import Fraction
import io
import json
import math
import random


ARMS = ("communication", "self_revision", "independent")
FAMILIES = ("reasoning", "evidence", "algebra", "units")
ENDPOINTS = ("budget_pool", "first_new_panel", "latest_complete_panel")
BOOTSTRAP_DRAWS = 2000
BOOTSTRAP_SEED = 20261122
COST_FIELDS = ("calls", "input_tokens", "output_tokens", "total_tokens", "request_seconds", "loading_seconds")
RATE_METRICS = ("family_balanced_accuracy", "accuracy", "coverage", "accuracy_among_answered",
                "individual_accuracy", "family_balanced_individual_accuracy", "eligibility_rate",
                "harm_fraction_initial_correct", "retention_fraction_initial_correct")


def _known_sum(values):
    values = list(values)
    return sum(values) if all(value is not None for value in values) else None


def _token_cost(record):
    raw = record["raw"]
    prompt, output = raw.get("prompt_eval_count"), raw.get("eval_count")
    if type(prompt) is not int or prompt <= 0 or type(output) is not int or not 0 <= output <= 1024:
        raise ValueError("Budget analysis requires positive input and known bounded output token counts")
    if prompt + output >= 16384:
        raise ValueError("Returned token counts saturate the frozen context")
    return prompt + output


def _cost(records):
    records = list(records)
    for row in records:
        _token_cost(row)
    elapsed = [row.get("elapsed_seconds") for row in records]
    if any(type(value) not in (int, float) or not math.isfinite(value) or value < 0 for value in elapsed):
        raise ValueError("Request durations must be finite nonnegative measured values")
    loads = [row["raw"].get("load_duration") for row in records]
    return {"calls": len(records),
            "input_tokens": sum(row["raw"]["prompt_eval_count"] for row in records),
            "output_tokens": sum(row["raw"]["eval_count"] for row in records),
            "total_tokens": sum(_token_cost(row) for row in records),
            "request_seconds": sum(elapsed),
            "loading_seconds": sum(loads) / 1e9 if all(type(value) is int and value >= 0 for value in loads) else None}


def _value(record, task):
    response = record["response"]
    if not all(response.get(key) is True for key in
               ("eligible", "json_valid", "required_fields_valid", "calculator_success")):
        return None
    try:
        value = Fraction(response["computed_fraction"])
    except (KeyError, TypeError, ValueError, ZeroDivisionError) as exc:
        raise ValueError("Eligible response lacks an exact calculator value") from exc
    if task["probability"] and not 0 <= value <= 1:
        raise ValueError("Eligible probability response is out of range")
    return value


def _vote(task, panel):
    """Choose without consulting gold, a saved correct flag, or an explanation."""
    values = [_value(row, task) for row in panel]
    votes = Counter(value for value in values if value is not None)
    largest = max(votes.values(), default=0)
    winners = sorted(value for value, count in votes.items() if count == largest)
    chosen = winners[0] if len(winners) == 1 else None
    gold = Fraction(task["gold_fraction"])
    diagnostics = Counter()
    for row, value in zip(panel, values):
        response = row["response"]
        if value is not None:
            diagnostics["eligible_correct" if value == gold else "eligible_wrong"] += 1
        elif not response.get("json_valid"):
            diagnostics["invalid_json"] += 1
        elif not response.get("required_fields_valid"):
            diagnostics["invalid_fields"] += 1
        elif not response.get("calculator_success"):
            diagnostics["calculator_failure"] += 1
        elif response.get("probability_in_range") is False:
            diagnostics["probability_out_of_range"] += 1
        else:
            diagnostics["other_ineligible"] += 1
    diagnostic_names = ("eligible_correct", "eligible_wrong", "invalid_json", "invalid_fields",
                        "calculator_failure", "probability_out_of_range", "other_ineligible")
    return {"answer": str(chosen) if chosen is not None else None,
            "answered": chosen is not None, "correct": chosen is not None and chosen == gold,
            "gold_fraction": str(gold), "candidate_count": len(panel),
            "correct_outputs": sum(value == gold for value in values),
            "eligible_outputs": sum(value is not None for value in values),
            "votes": {str(value): count for value, count in sorted(votes.items())},
            "winning_support": largest,
            "abstention_reason": ("no_eligible_candidates" if not votes else "tied_plurality")
                if chosen is None else None,
            "diagnostic_counts": {key: diagnostics[key] for key in diagnostic_names},
            "output_cap_failures": sum(row.get("output_truncation_failure") is True for row in panel),
            "output_cap_stops": sum(row["raw"].get("done_reason") == "length" for row in panel),
            "explanation_over_limit": sum(row["response"].get("within_explanation_bound") is False for row in panel),
            "candidate_call_indices": [row["call_index"] for row in panel]}


def _risk(task, initial, panel):
    old = {row["agent_id"]: _value(row, task) == Fraction(task["gold_fraction"]) for row in initial}
    new = {row["agent_id"]: _value(row, task) == Fraction(task["gold_fraction"]) for row in panel}
    if set(old) != set(new) or len(panel) != 5:
        raise ValueError("Candidate survival requires one response for every matched agent")
    return {"initial_correct_riskset": sum(old.values()),
            "harmful_from_initial": sum(old[agent] and not new[agent] for agent in old),
            "retained_from_initial": sum(old[agent] and new[agent] for agent in old),
            "beneficial_from_initial": sum(not old[agent] and new[agent] for agent in old)}


def _validate(plan, answers):
    tasks = plan["tasks_snapshot"]
    if (len(tasks) != 80 or len({task["id"] for task in tasks}) != 80
            or Counter(task["family"] for task in tasks) != Counter({family: 20 for family in FAMILIES})
            or any(task["split"] != "confirmation" for task in tasks)
            or len({task["group_id"] for task in tasks}) != 40
            or any(len({task["group_id"] for task in tasks if task["family"] == family}) != 10
                   for family in FAMILIES)):
        raise ValueError("Analysis requires eighty fresh-template questions in forty groups")
    group_families = {}
    if any(count != 2 for count in Counter(task["group_id"] for task in tasks).values()):
        raise ValueError("Each fresh-template group must contain exactly two numerical variants")
    for task in tasks:
        group_families.setdefault(task["group_id"], set()).add(task["family"])
    if any(len(value) != 1 for value in group_families.values()):
        raise ValueError("Structural groups cannot span families")
    if [row.get("call_index") for row in answers] != list(range(len(answers))):
        raise ValueError("Evidence must be a unique ordered physical-call journal")
    if {row["question_id"] for row in answers} != {task["id"] for task in tasks}:
        raise ValueError("Evidence and declared questions differ")
    grouped = {}
    for row in answers:
        _token_cost(row)
        if row.get("arm") not in ("shared", *ARMS):
            raise ValueError("Unknown arm in evidence")
        grouped.setdefault(row["question_id"], {}).setdefault(row["arm"], []).append(row)
    floor = plan["protocol_snapshot"]["additional_token_floor"]
    limit = plan["protocol_snapshot"]["max_calls_per_arm"]
    if type(floor) is not int or floor <= 0 or type(limit) is not int or limit < 5:
        raise ValueError("Invalid declared budget bounds")
    for task in tasks:
        buckets = grouped[task["id"]]
        initial = buckets.get("shared", [])
        if (len(initial) != 5 or {row["agent_id"] for row in initial} != set(range(5))
                or any(row["round"] != 0 for row in initial)):
            raise ValueError("Every question needs exactly five shared initial candidates")
        for arm in ARMS:
            new = buckets.get(arm, [])
            if not 5 <= len(new) <= limit:
                raise ValueError("Every completed arm needs its first five calls and bounded total calls")
            if any(row["round"] != 1 + index // 5 or row["agent_id"] != index % 5
                   for index, row in enumerate(new)):
                raise ValueError("Branch outputs must follow canonical complete/partial panel order")
        target = max(floor, *(sum(_token_cost(row) for row in buckets[arm][:5]) for arm in ARMS))
        for arm in ARMS:
            costs = [_token_cost(row) for row in buckets[arm]]
            if sum(costs) < target:
                raise ValueError("Budget target not reached: an underfilled arm is not complete")
            if sum(costs[:-1]) >= target:
                raise ValueError("An arm made an extra request after reaching its target")
        buckets["target"] = target
    return tasks, grouped


def _question_rows(plan, answers):
    tasks, grouped = _validate(plan, answers)
    result = []
    for task in tasks:
        bucket = grouped[task["id"]]
        initial = bucket["shared"]
        base_cost = _cost(initial)
        common = {"question_id": task["id"], "family": task["family"], "group_id": task["group_id"],
                  "split": task["split"], "budget_target_additional_tokens": bucket["target"]}
        unknown_risk = {key: None for key in ("initial_correct_riskset", "harmful_from_initial",
                                             "retained_from_initial", "beneficial_from_initial")}
        result.append({**common, "arm": "shared", "endpoint": "shared_initial", "endpoint_role": "baseline",
                       **_vote(task, initial), **_risk(task, initial, initial),
                       "additional_cost": _cost([]), "logical_cost": base_cost,
                       "arm_additional_cost": _cost([]), "overshoot_tokens": 0,
                       "actual_to_target_ratio": None, "new_calls": 0, "complete_new_panels": 0,
                       "partial_new_panel_calls": 0, "latest_complete_round": 0})
        for arm in ARMS:
            new = bucket[arm]
            cost = _cost(new)
            complete = len(new) // 5
            latest = new[(complete - 1) * 5:complete * 5]
            for endpoint, candidates, incurred in (
                    ("budget_pool", initial + new, new),
                    ("first_new_panel", new[:5], new[:5]),
                    ("latest_complete_panel", latest, new)):
                result.append({**common, "arm": arm, "endpoint": endpoint,
                    "endpoint_role": "primary" if endpoint == "budget_pool" else "secondary",
                    "survival_interpretation": "not_applicable_accumulated_pool" if endpoint == "budget_pool" else
                        "positional_replacement_by_fresh_sample_not_harmful_revision" if arm == "independent" else
                        "matched_shared_initial_candidate" if endpoint == "first_new_panel" else
                        "later_branch_trajectory_descriptive",
                    **_vote(task, candidates),
                    **(_risk(task, initial, candidates) if endpoint != "budget_pool" else unknown_risk),
                    "additional_cost": _cost(incurred), "logical_cost": _cost(initial + incurred),
                    "arm_additional_cost": cost,
                    "overshoot_tokens": cost["total_tokens"] - bucket["target"],
                    "actual_to_target_ratio": cost["total_tokens"] / bucket["target"],
                    "new_calls": len(new), "complete_new_panels": complete,
                    "partial_new_panel_calls": len(new) % 5, "latest_complete_round": complete})
    return tasks, result


def _statistics(rows, indices=None):
    rows = rows if indices is None else [rows[index] for index in indices]
    n = len(rows)
    if not n:
        raise ValueError("Cannot summarize an empty cohort")
    families = {family: [row for row in rows if row["family"] == family] for family in FAMILIES}
    families = {family: values for family, values in families.items() if values}
    count = sum(row["candidate_count"] for row in rows)
    correct = sum(row["correct"] for row in rows)
    answered = sum(row["answered"] for row in rows)
    result = {"questions": n, "candidate_outputs": count, "correct_questions": correct,
        "answered_questions": answered, "abstentions": n - answered,
        "accuracy": correct / n, "coverage": answered / n,
        "accuracy_among_answered": correct / answered if answered else None,
        "family_balanced_accuracy": sum(sum(row["correct"] for row in values) / len(values)
            for values in families.values()) / len(families),
        "correct_individual_outputs": sum(row["correct_outputs"] for row in rows),
        "eligible_outputs": sum(row["eligible_outputs"] for row in rows),
        "individual_accuracy": sum(row["correct_outputs"] for row in rows) / count,
        "eligibility_rate": sum(row["eligible_outputs"] for row in rows) / count,
        "family_balanced_individual_accuracy": sum(sum(row["correct_outputs"] for row in values)
            / sum(row["candidate_count"] for row in values) for values in families.values()) / len(families)}
    for key in ("initial_correct_riskset", "harmful_from_initial", "retained_from_initial", "beneficial_from_initial"):
        result[key] = _known_sum(row[key] for row in rows)
    risk = result["initial_correct_riskset"]
    result["harm_fraction_initial_correct"] = result["harmful_from_initial"] / risk if risk else None
    result["retention_fraction_initial_correct"] = result["retained_from_initial"] / risk if risk else None
    for scope in ("additional_cost", "logical_cost", "arm_additional_cost"):
        result[scope] = {metric: _known_sum(row[scope][metric] for row in rows) for metric in COST_FIELDS}
    result["diagnostic_counts"] = {key: sum(row["diagnostic_counts"][key] for row in rows)
        for key in rows[0]["diagnostic_counts"]}
    for key in ("output_cap_failures", "output_cap_stops", "explanation_over_limit", "overshoot_tokens",
                "new_calls", "complete_new_panels", "partial_new_panel_calls"):
        result[key] = sum(row[key] for row in rows)
    result["budget_target_additional_tokens"] = sum(row["budget_target_additional_tokens"] for row in rows)
    return result


def _bootstrap_indices(tasks):
    families = {}
    for index, task in enumerate(tasks):
        families.setdefault(task["family"], {}).setdefault(task["group_id"], []).append(index)
    rng = random.Random(BOOTSTRAP_SEED)
    draws = []
    for _ in range(BOOTSTRAP_DRAWS):
        indices = []
        for family in sorted(families):
            groups = families[family]
            names = sorted(groups)
            for _ in names:
                indices.extend(groups[rng.choice(names)])
        draws.append(indices)
    return draws


def _interval(point, values):
    valid = sorted(value for value in values if value is not None)
    def percentile(p):
        pos = (len(valid) - 1) * p
        low, high = math.floor(pos), math.ceil(pos)
        return valid[low] + (valid[high] - valid[low]) * (pos - low)
    return {"estimate": point,
            "interval_95": [percentile(.025), percentile(.975)] if point is not None and valid else None,
            "valid_bootstrap_draws": len(valid), "total_bootstrap_draws": BOOTSTRAP_DRAWS}


def summarize(plan, answers):
    tasks, rows = _question_rows(plan, answers)
    grouped = {}
    for row in rows:
        grouped.setdefault((row["arm"], row["endpoint"]), []).append(row)
    sampled = _bootstrap_indices(tasks)
    points = {key: _statistics(cases) for key, cases in grouped.items()}
    draws = {key: [_statistics(cases, indices) for indices in sampled] for key, cases in grouped.items()}
    comparisons = [{"arm": arm, "endpoint": endpoint,
                    "endpoint_role": "primary" if endpoint == "budget_pool" else
                        "baseline" if endpoint == "shared_initial" else "secondary",
                    **points[arm, endpoint],
                    "by_family": {family: _statistics([row for row in cases if row["family"] == family])
                                  for family in FAMILIES},
                    "uncertainty": {metric: _interval(points[arm, endpoint][metric],
                        [draw[metric] for draw in draws[arm, endpoint]]) for metric in RATE_METRICS}}
                   for (arm, endpoint), cases in grouped.items()]
    paired = []
    for endpoint in ("budget_pool", "first_new_panel"):
        for left, right in (("self_revision", "communication"), ("self_revision", "independent"),
                            ("communication", "independent")):
            a, b = (left, endpoint), (right, endpoint)
            paired.append({"contrast": f"{left}_minus_{right}", "endpoint": endpoint,
                "primary": endpoint == "budget_pool" and left == "self_revision" and right == "communication",
                "correct_question_gains": sum(x["correct"] and not y["correct"]
                    for x, y in zip(grouped[a], grouped[b])),
                "correct_question_losses": sum(not x["correct"] and y["correct"]
                    for x, y in zip(grouped[a], grouped[b])),
                "metrics": {metric + "_difference": _interval(
                    points[a][metric] - points[b][metric]
                        if points[a][metric] is not None and points[b][metric] is not None else None,
                    [x[metric] - y[metric] if x[metric] is not None and y[metric] is not None else None
                        for x, y in zip(draws[a], draws[b])]) for metric in RATE_METRICS}})
    totals = {arm: points[arm, "budget_pool"]["additional_cost"]["total_tokens"] for arm in ARMS}
    ratio = max(totals.values()) / min(totals.values()) - 1
    # Token totals are integers; compare the declared ten-percent boundary
    # exactly rather than rejecting 1.1 - 1 due to floating-point rounding.
    within_tolerance = (max(totals.values()) - min(totals.values())) * 10 <= min(totals.values())
    pairwise = [{"arms": [left, right], "absolute_relative_gap":
        abs(totals[left] - totals[right]) / min(totals[left], totals[right])}
        for left, right in (("self_revision", "communication"), ("self_revision", "independent"),
                            ("communication", "independent"))]
    initial = [row for row in answers if row["arm"] == "shared"]
    history = plan.get("uncertain_request_history", [])
    if not isinstance(history, list):
        raise ValueError("Uncertain request history must be an explicit list")
    unknown_requests = len(history) + int(plan.get("request_outcome_uncertain") is True)
    complete_costs = unknown_requests == 0
    return {"schema_version": 1, "experiment_id": plan["experiment_id"],
        "pilot": "fresh_structure_study", "scope": "prospectively_frozen_new_generative_templates",
        "questions": len(tasks), "structural_groups": 40, "num_agents": 5,
        "primary_endpoint": "budget_pool", "terminal_voter": "unique_eligible_exact_value_plurality_all_candidates_shared_initial_plus_own_new_outputs",
        "comparisons": comparisons, "per_question": rows, "paired_comparisons": paired,
        "comparison_rows": len(comparisons), "per_question_rows": len(rows),
        "physical_generation_cost": _cost(answers), "initial_generation_cost": _cost(initial),
        "physical_cost_scope": "durable_returned_generations_only_shared_initial_counted_once",
        "requests_with_unknown_cost": unknown_requests, "cost_accounting_complete": complete_costs,
        "budget_equivalence": {"metric": "max_arm_additional_tokens_divided_by_min_minus_one",
            "additional_tokens_by_arm": totals, "relative_gap": ratio, "threshold": .10,
            "within_predeclared_10_percent": within_tolerance, "pairwise": pairwise,
            "observed_token_gap_scope": "durable_returned_generations_only",
            "requests_with_unknown_cost": unknown_requests,
            "cost_accounting_complete": complete_costs,
            "actual_spending_equivalence_established": complete_costs and within_tolerance,
            "exact_equal_spending_claim": False,
            "interpretation": "Common cost-only targets with charged one-request overshoot. A failed observed-gap diagnostic or an uncertain unreturned request prevents a fully accounted matched-spending claim; unknown request costs are never invented as zero."},
        "bootstrap": {"method": "paired_family_stratified_whole_structural_group_percentile_bootstrap",
            "draws": BOOTSTRAP_DRAWS, "seed": BOOTSTRAP_SEED, "clusters": 40,
            "clusters_per_family": 10, "variants_resampled_together": True,
            "paired_draws_across_arms_and_endpoints": True,
            "limitation": "Eighty curated questions in forty declared generative-template clusters; neither individual outputs nor correlated revisions are independent replicates."},
        "selection_performed": False, "recommendation": None,
        "notes": ["Shared initialization is counted once physically and equally in each logical arm cost.",
            "No reference or correctness feedback controls stopping, target allocation, plurality or generation.",
            "Primary pools may end in partial panels; each revision still uses a frozen complete previous snapshot.",
            "The first-new-panel diagnostic votes only its five new outputs; it is a separate matched-call R1 comparison.",
            "For independent sampling, initially-correct-slot losses describe replacement by fresh attempts, not harmful revisions of those answers.",
            "Latest-complete-panel diagnostics charge the entire arm budget, including any partial panel not entering that diagnostic vote.",
            "Candidate-pool individual accuracy is descriptive; arms have different counts and dependence structures.",
            "Later-panel survival uses different trajectories and is descriptive, not a matched-candidate causal effect.",
            "No deterministic fallback, repair, hidden retry, learned judge or automatic adoption is used."]}


def _csv_bytes(rows):
    keys = list(dict.fromkeys(key for row in rows for key in row))
    out = io.StringIO(newline="")
    writer = csv.DictWriter(out, fieldnames=keys, lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({key: json.dumps(value, sort_keys=True, separators=(",", ":"))
                         if isinstance(value, (dict, list)) else value for key, value in row.items()})
    return out.getvalue().encode("utf-8")


def report_bytes(plan, answers):
    summary = summarize(plan, answers)
    return {"summary.json": (json.dumps(summary, sort_keys=True, indent=2, allow_nan=False) + "\n").encode("utf-8"),
            "comparisons.csv": _csv_bytes(summary["comparisons"]),
            "per_question.csv": _csv_bytes(summary["per_question"])}
