"""Offline exact scoring for the two inspected-development expression pilots.

Gold is used only after delivered expressions and label-free plurality have
been fixed. Audit compliance is never an eligibility or correctness gate.
"""

from collections import Counter
import csv
from fractions import Fraction
import io
import json
import math
import random


FAMILIES = ("reasoning", "evidence", "algebra", "units")
NUM_AGENTS = 5
BOOTSTRAP_DRAWS = 2000
BOOTSTRAP_SEED = 20261119
COST_FIELDS = ("calls", "input_tokens", "output_tokens", "total_tokens", "request_seconds", "loading_seconds")
RATE_METRICS = ("family_balanced_individual_accuracy", "family_balanced_accuracy", "individual_accuracy",
                "accuracy", "eligibility_rate", "coverage", "accuracy_among_answered",
                "harm_fraction_initial_correct", "retention_fraction_initial_correct",
                "harm_fraction_previous_correct", "retention_fraction_previous_correct")


def _sum_known(values):
    values = list(values)
    return sum(values) if all(value is not None for value in values) else None


def _cost(records):
    result = {"calls": len(records)}
    for raw_name, name in (("prompt_eval_count", "input_tokens"), ("eval_count", "output_tokens")):
        values = [record["raw"].get(raw_name) for record in records]
        result[name] = sum(values) if all(type(value) is int and value >= 0 for value in values) else None
    elapsed = [record.get("elapsed_seconds") for record in records]
    if any(type(value) not in (int, float) or not math.isfinite(value) or value < 0 for value in elapsed):
        raise ValueError("Model-request durations must be finite and nonnegative")
    loading = [record["raw"].get("load_duration") for record in records]
    result.update(total_tokens=_sum_known((result["input_tokens"], result["output_tokens"])),
                  request_seconds=sum(elapsed),
                  loading_seconds=sum(loading) / 1e9 if all(type(value) is int and value >= 0 for value in loading) else None)
    return result


def _bootstrap_indices(tasks):
    """Sample entire groups within family; reuse draws for every paired endpoint."""
    families = {}
    for index, task in enumerate(tasks):
        families.setdefault(task["family"], {}).setdefault(task["group_id"], []).append(index)
    rng = random.Random(BOOTSTRAP_SEED)
    result = []
    for _ in range(BOOTSTRAP_DRAWS):
        indices = []
        for family in sorted(families):
            groups = families[family]
            names = sorted(groups)
            for _ in names:
                indices.extend(groups[rng.choice(names)])
        result.append(indices)
    return result


def _percentile(values, probability):
    ordered = sorted(values)
    position = (len(ordered) - 1) * probability
    lower, upper = math.floor(position), math.ceil(position)
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower)


def _interval(point, values):
    valid = [value for value in values if value is not None]
    return {"estimate": point, "interval_95": [_percentile(valid, .025), _percentile(valid, .975)]
            if point is not None and valid else None,
            "valid_bootstrap_draws": len(valid), "total_bootstrap_draws": BOOTSTRAP_DRAWS}


def _value(record, task):
    response = record["response"]
    if not all(response.get(name) is True for name in
               ("eligible", "json_valid", "required_fields_valid", "calculator_success")):
        return None
    try:
        value = Fraction(response["computed_fraction"])
    except (KeyError, TypeError, ValueError, ZeroDivisionError) as exc:
        raise ValueError("Eligible records need an exact rational calculator result") from exc
    if task["probability"] and not 0 <= value <= 1:
        raise ValueError("An eligible probability result must be in range")
    return value


def _lengths(values):
    values = [value for value in values if type(value) is int and value >= 0]
    return {"observed": len(values), "min": min(values) if values else None,
            "max": max(values) if values else None, "sum": sum(values),
            "mean": sum(values) / len(values) if values else None}


def _diagnostics(task, panel):
    counts = Counter()
    compiler_errors, calculator_errors = Counter(), Counter()
    gold = Fraction(task["gold_fraction"])
    for record in panel:
        response = record["response"]
        compiler_error = response.get("compiler_error")
        calculator_error = response.get("calculator_error")
        if compiler_error:
            compiler_errors[str(compiler_error)] += 1
        if calculator_error:
            calculator_errors[str(calculator_error)] += 1
        if response.get("construction_failure"):
            category = "bounded_construction_failure"
        elif not response.get("json_valid"):
            category = "invalid_json"
        elif not response.get("required_fields_valid"):
            category = "invalid_fields"
        elif compiler_error:
            category = "compiler_failure"
        elif calculator_error:
            category = "calculator_failure"
        elif response.get("probability_in_range") is False:
            category = "probability_out_of_range"
        else:
            value = _value(record, task)
            category = "eligible_correct" if value == gold else "eligible_wrong" if value is not None else "other_ineligible"
        counts[category] += 1
    categories = ("bounded_construction_failure", "invalid_json", "invalid_fields", "compiler_failure",
                  "calculator_failure", "probability_out_of_range", "eligible_correct", "eligible_wrong", "other_ineligible")
    return {"counts": {key: counts[key] for key in categories},
            "compiler_failure_reasons": dict(sorted(compiler_errors.items())),
            "calculator_failure_reasons": dict(sorted(calculator_errors.items())),
            "output_cap_failures": sum(record["raw"].get("done_reason") == "length"
                                       and not record["response"].get("eligible") for record in panel),
            "output_cap_stops": sum(record["raw"].get("done_reason") == "length" for record in panel),
            "explanation_over_limit": sum(record["response"].get("within_explanation_bound") is False for record in panel),
            "node_counts": _lengths((record["response"].get("construction_diagnostics") or {}).get("node_count") for record in panel),
            "compiled_expression_lengths": _lengths(len(record["response"]["expression"])
                if isinstance(record["response"].get("expression"), str) else None for record in panel)}


def _audit_counts(panel, previous):
    """Mechanical declarations describe claimed faults, never semantic truth."""
    counts = Counter()
    if previous is None:
        return dict(counts)
    prior = {record["agent_id"]: record for record in previous}
    for record in panel:
        response, old = record["response"], prior[record["agent_id"]]["response"]
        expression = response.get("expression")
        old_expression = old.get("expression")
        changed = expression != old_expression
        counts["expression_changed"] += changed
        old_value = old.get("computed_fraction") if old.get("calculator_success") else None
        new_value = response.get("computed_fraction") if response.get("calculator_success") else None
        same_value = old_value is not None and new_value is not None and Fraction(old_value) == Fraction(new_value)
        counts["same_answer_expression_rewrites"] += changed and same_value
        counts["different_answer_expression_changes"] += changed and old_value is not None and new_value is not None and not same_value
        counts["expression_changes_without_two_calculator_values"] += changed and (old_value is None or new_value is None)
        audit = response.get("fault_diagnostics", response)
        decision = audit.get("declared_decision", (response.get("prediction") or {}).get("decision"))
        counts["declared_retain"] += decision == "retain"
        counts["declared_revise"] += decision == "revise"
        counts["citation_matches_own_previous"] += audit.get("citation_matches_own_previous") is True
        counts["nonempty_fault_reason"] += audit.get("nonempty_fault_reason") is True
        counts["mechanically_compliant"] += audit.get("complies_with_condition") is True
        counts["mechanically_noncompliant"] += audit.get("complies_with_condition") is False
        prediction = response.get("prediction") or {}
        counts["claimed_faults"] += prediction.get("fault_target") in ("explanation", "expression", "status")
    return dict(counts)


def _round(task, panel, previous_panel, previous, initial, branch, index, prefix):
    values = {str(record["agent_id"]): _value(record, task) for record in panel}
    votes = Counter(value for value in values.values() if value is not None)
    largest = max(votes.values(), default=0)
    winners = sorted(value for value, count in votes.items() if count == largest)
    answer = winners[0] if len(winners) == 1 else None
    # Reference scoring begins only after voting, and does not read any saved correct flag.
    gold = Fraction(task["gold_fraction"])
    correct = {agent: value is not None and value == gold for agent, value in values.items()}
    initial_correct = initial["agent_correct"] if initial else correct
    previous_correct = previous["agent_correct"] if previous else None
    initial_risk = sum(initial_correct.values())
    previous_risk = sum(previous_correct.values()) if previous_correct is not None else None
    row = {**branch, "question_id": task["id"], "family": task["family"], "group_id": task["group_id"],
           "split": task["split"], "round": index, "num_agents": len(panel),
           "answer": str(answer) if answer is not None else None, "answered": answer is not None,
           "correct": answer is not None and answer == gold, "gold_fraction": str(gold),
           "agent_correct": correct, "correct_agents": sum(correct.values()),
           "eligible_agents": sum(value is not None for value in values.values()),
           "votes": {str(value): count for value, count in sorted(votes.items())}, "winning_support": largest,
           "abstention_reason": ("no_eligible_answers" if not votes else "tied_plurality") if answer is None else None,
           "initial_correct_riskset": initial_risk,
           "harmful_from_initial": sum(was and not correct[agent] for agent, was in initial_correct.items()),
           "retained_from_initial": sum(was and correct[agent] for agent, was in initial_correct.items()),
           "previous_correct_riskset": previous_risk,
           "harmful_agent_revisions": sum(was and not correct[agent] for agent, was in previous_correct.items()) if previous_correct is not None else None,
           "retained_previous_correct": sum(was and correct[agent] for agent, was in previous_correct.items()) if previous_correct is not None else None,
           "beneficial_agent_revisions": sum(not was and correct[agent] for agent, was in previous_correct.items()) if previous_correct is not None else None,
           "harmful_collective_revision": previous["correct"] and not (answer is not None and answer == gold) if previous else None,
           "beneficial_collective_revision": not previous["correct"] and answer is not None and answer == gold if previous else None,
           "diagnostics": _diagnostics(task, panel), "audit_counts": _audit_counts(panel, previous_panel)}
    for scope, selected in (("round", panel), ("cumulative", prefix),
                            ("revision", [record for record in prefix if record["round"] > 0])):
        row.update({f"{scope}_{key}": value for key, value in _cost(selected).items()})
    return row


def _statistics(rows, indices=None):
    selected = rows if indices is None else [rows[index] for index in indices]
    if not selected:
        raise ValueError("Cannot summarize an empty cohort")
    families = sorted({row["family"] for row in selected})
    count, agents = len(selected), sum(row["num_agents"] for row in selected)
    answered, correct = sum(row["answered"] for row in selected), sum(row["correct"] for row in selected)
    result = {"questions": count, "agent_outputs": agents, "correct_questions": correct,
              "answered_questions": answered, "abstentions": count - answered,
              "accuracy": correct / count, "coverage": answered / count,
              "accuracy_among_answered": correct / answered if answered else None,
              "correct_agent_outputs": sum(row["correct_agents"] for row in selected),
              "individual_accuracy": sum(row["correct_agents"] for row in selected) / agents,
              "eligible_outputs": sum(row["eligible_agents"] for row in selected),
              "eligibility_rate": sum(row["eligible_agents"] for row in selected) / agents,
              "family_balanced_accuracy": sum(sum(row["correct"] for row in selected if row["family"] == family)
                  / sum(row["family"] == family for row in selected) for family in families) / len(families),
              "family_balanced_individual_accuracy": sum(sum(row["correct_agents"] for row in selected if row["family"] == family)
                  / sum(row["num_agents"] for row in selected if row["family"] == family) for family in families) / len(families)}
    for name in ("initial_correct_riskset", "harmful_from_initial", "retained_from_initial", "previous_correct_riskset",
                 "harmful_agent_revisions", "retained_previous_correct", "beneficial_agent_revisions"):
        result[name] = _sum_known(row[name] for row in selected)
    for scope, harmed, retained in (("initial", "harmful_from_initial", "retained_from_initial"),
                                    ("previous", "harmful_agent_revisions", "retained_previous_correct")):
        denominator = result[f"{scope}_correct_riskset"]
        result[f"harm_fraction_{scope}_correct"] = result[harmed] / denominator if denominator else None
        result[f"retention_fraction_{scope}_correct"] = result[retained] / denominator if denominator else None
    for name in ("harmful_collective_revision", "beneficial_collective_revision"):
        result[name + "s"] = sum(row[name] is True for row in selected)
    result["diagnostic_counts"] = {key: sum(row["diagnostics"]["counts"][key] for row in selected)
                                    for key in selected[0]["diagnostics"]["counts"]}
    for name in ("compiler_failure_reasons", "calculator_failure_reasons"):
        result[name] = dict(sum((Counter(row["diagnostics"][name]) for row in selected), Counter()))
    for name in ("output_cap_failures", "output_cap_stops", "explanation_over_limit"):
        result[name] = sum(row["diagnostics"][name] for row in selected)
    audit_keys = sorted({key for row in selected for key in row["audit_counts"]})
    result["audit_counts"] = {key: sum(row["audit_counts"].get(key, 0) for row in selected) for key in audit_keys}
    for name in ("node_counts", "compiled_expression_lengths"):
        lengths = [row["diagnostics"][name] for row in selected]
        observed = sum(value["observed"] for value in lengths)
        result[name] = {"observed": observed, "sum": sum(value["sum"] for value in lengths),
                        "min": min((value["min"] for value in lengths if value["observed"]), default=None),
                        "max": max((value["max"] for value in lengths if value["observed"]), default=None),
                        "mean": sum(value["sum"] for value in lengths) / observed if observed else None}
    for scope in ("round", "cumulative", "revision"):
        for metric in COST_FIELDS:
            result[f"{scope}_{metric}"] = _sum_known(row[f"{scope}_{metric}"] for row in selected)
    return result


def _validate(plan, answers):
    tasks = plan["tasks_snapshot"]
    if (len(tasks) != 20 or len({task["id"] for task in tasks}) != 20
            or Counter(task["family"] for task in tasks) != Counter({family: 5 for family in FAMILIES})
            or any(task["split"] != "development" for task in tasks)
            or len({task["group_id"] for task in tasks}) != 12):
        raise ValueError("Analysis requires all twenty inspected development questions in twelve groups")
    groups = {}
    for task in tasks:
        groups.setdefault(task["group_id"], set()).add(task["family"])
    if any(len(families) != 1 for families in groups.values()):
        raise ValueError("Groups cannot cross families")
    if any(len({task["group_id"] for task in tasks if task["family"] == family}) != 3 for family in FAMILIES):
        raise ValueError("Each family requires three whole structural groups")
    positions = plan["call_positions"]
    expected_calls = {"expression_fidelity": 200, "fault_identification": 1300}.get(plan.get("pilot"))
    if len(positions) != len(answers) or expected_calls is not None and len(answers) != expected_calls:
        raise ValueError("Complete planned evidence is required")
    identity = ("question_id", "round", "agent_id", "arm", "condition", "profile")
    expected = [tuple(position.get(key) for key in identity) for position in positions]
    actual = [tuple(record.get(key) for key in identity) for record in answers]
    if (len(set(expected)) != len(expected) or len(set(actual)) != len(actual) or set(expected) != set(actual)
            or {record.get("question_id") for record in answers} != {task["id"] for task in tasks}
            or any(type(record.get("round")) is not int or type(record.get("agent_id")) is not int for record in answers)):
        raise ValueError("Evidence must cover every unique planned position exactly once")
    return tasks


def _difference(left, right):
    return {name + "_difference": left[name] - right[name] if left[name] is not None and right[name] is not None else None
            for name in RATE_METRICS + ("cumulative_total_tokens", "cumulative_request_seconds")}


def _bootstrap_statistics(rows, indices):
    """Only numeric estimands: do not rebuild diagnostics for every draw."""
    families = {}
    answered = correct = agents = individual = eligible = 0
    initial_risk = initial_harm = initial_retained = 0
    previous_risk = previous_harm = previous_retained = 0
    previous_known = True
    token_values, seconds = [], 0
    for index in indices:
        row = rows[index]
        bucket = families.setdefault(row["family"], [0, 0, 0, 0])
        bucket[0] += 1
        bucket[1] += row["num_agents"]
        bucket[2] += row["correct"]
        bucket[3] += row["correct_agents"]
        answered += row["answered"]
        correct += row["correct"]
        agents += row["num_agents"]
        individual += row["correct_agents"]
        eligible += row["eligible_agents"]
        initial_risk += row["initial_correct_riskset"]
        initial_harm += row["harmful_from_initial"]
        initial_retained += row["retained_from_initial"]
        previous_known = previous_known and row["previous_correct_riskset"] is not None
        previous_risk += row["previous_correct_riskset"] or 0
        previous_harm += row["harmful_agent_revisions"] or 0
        previous_retained += row["retained_previous_correct"] or 0
        token_values.append(row["cumulative_total_tokens"])
        seconds += row["cumulative_request_seconds"]
    return {"accuracy": correct / len(indices), "coverage": answered / len(indices),
            "accuracy_among_answered": correct / answered if answered else None,
            "individual_accuracy": individual / agents, "eligibility_rate": eligible / agents,
            "family_balanced_accuracy": sum(value[2] / value[0] for value in families.values()) / len(families),
            "family_balanced_individual_accuracy": sum(value[3] / value[1] for value in families.values()) / len(families),
            "harm_fraction_initial_correct": initial_harm / initial_risk if initial_risk else None,
            "retention_fraction_initial_correct": initial_retained / initial_risk if initial_risk else None,
            "harm_fraction_previous_correct": previous_harm / previous_risk if previous_known and previous_risk else None,
            "retention_fraction_previous_correct": previous_retained / previous_risk if previous_known and previous_risk else None,
            "cumulative_total_tokens": _sum_known(token_values), "cumulative_request_seconds": seconds}


def summarize(plan, answers):
    """Recompute the complete pilot without requests, repairs or selection."""
    tasks = _validate(plan, answers)
    pilot = plan.get("pilot", plan.get("pilot_kind"))
    if pilot not in ("expression_fidelity", "fault_identification"):
        raise ValueError("Unknown expression pilot")
    if pilot == "expression_fidelity":
        branches = [{"profile": profile, "arm": "initial"} for profile in ("current_format", "structured_expression")]
        rounds = range(1)
    else:
        branches = [{"condition": condition, "arm": arm} for arm in ("communication", "self_revision")
                    for condition in ("generic", "require_fault")]
        rounds = range(4)
    by_key, cases = {}, []
    for branch_index, branch in enumerate(branches):
        for task in tasks:
            history, prefix, previous_panel = [], [], None
            for index in rounds:
                panel = [record for record in answers if record["question_id"] == task["id"] and record["round"] == index
                         and (pilot == "fault_identification" and index == 0 or
                              all(record.get(key) == value for key, value in branch.items() if key != "arm" or pilot != "expression_fidelity"))]
                panel.sort(key=lambda record: record["agent_id"])
                if [record["agent_id"] for record in panel] != list(range(NUM_AGENTS)):
                    raise ValueError("Each branch/question/round needs exactly five agents")
                prefix.extend(panel)
                row = _round(task, panel, previous_panel, history[-1] if history else None,
                             history[0] if history else None, branch, index, prefix)
                cases.append(row)
                by_key.setdefault((branch_index, index), []).append(row)
                history.append(row)
                previous_panel = panel
    sampled = _bootstrap_indices(tasks)
    points = {key: _statistics(rows) for key, rows in by_key.items()}
    draws = {key: [_bootstrap_statistics(rows, indices) for indices in sampled] for key, rows in by_key.items()}
    comparisons = []
    for (branch_index, index), rows in by_key.items():
        point = points[branch_index, index]
        comparisons.append({**branches[branch_index], "round": index,
            "endpoint_role": "primary" if (pilot == "expression_fidelity" or index == 1) else "secondary",
            "conditional_riskset_interpretation": "shared_initial_matched" if index == 1 else "posttreatment_descriptive_only" if index > 1 else "initial",
            **point, "by_family": {family: _statistics([row for row in rows if row["family"] == family]) for family in FAMILIES},
            "uncertainty": {metric: _interval(point[metric], [draw[metric] for draw in draws[branch_index, index]]) for metric in RATE_METRICS}})
    paired = []
    pairs = [(1, 0, None)] if pilot == "expression_fidelity" else [(1, 0, "communication"), (3, 2, "self_revision")]
    for left, right, arm in pairs:
        for index in rounds:
            a, b = (left, index), (right, index)
            point = _difference(points[a], points[b])
            distribution = [_difference(x, y) for x, y in zip(draws[a], draws[b])]
            paired.append({"contrast": "structured_expression_minus_current_format" if pilot == "expression_fidelity" else "require_fault_minus_generic",
                           "arm": arm, "round": index, "primary": pilot == "expression_fidelity" or index == 1,
                           "conditional_harm_rate_comparison": "matched_shared_initial_riskset" if index == 1 else "descriptive_only" if index > 1 else "not_applicable",
                           "correct_question_gains": sum(x["correct"] and not y["correct"] for x, y in zip(by_key[a], by_key[b])),
                           "correct_question_losses": sum(not x["correct"] and y["correct"] for x, y in zip(by_key[a], by_key[b])),
                           "correct_agent_gains": sum(x["agent_correct"][agent] and not y["agent_correct"][agent]
                               for x, y in zip(by_key[a], by_key[b]) for agent in x["agent_correct"]),
                           "correct_agent_losses": sum(not x["agent_correct"][agent] and y["agent_correct"][agent]
                               for x, y in zip(by_key[a], by_key[b]) for agent in x["agent_correct"]),
                           "matched_initial_correct_riskset": points[a]["initial_correct_riskset"] if pilot == "fault_identification" else None,
                           "metrics": {metric: _interval(value, [draw[metric] for draw in distribution]) for metric, value in point.items()}})
    initial = [record for record in answers if record["round"] == 0]
    joint_costs = [{"round": index, **_cost([record for record in answers if record["round"] <= index])} for index in rounds]
    physical = _cost(answers)
    return {"schema_version": 1, "experiment_id": plan["experiment_id"], "pilot": pilot,
            "scope": "fresh_generations_on_all_previously_inspected_development_questions",
            "questions": len(tasks), "structural_groups": 12, "num_agents": NUM_AGENTS,
            "comparisons": comparisons, "per_question": cases, "paired_comparisons": paired,
            "comparison_rows": len(comparisons), "per_question_rows": len(cases),
            "physical_generation_cost": physical, "initial_generation_cost": _cost(initial),
            "joint_round_costs": joint_costs, "selection_performed": False, "recommendation": None,
            "semantic_annotation": {"explanation_expression_mismatch": "unavailable_without_qualitative_annotation",
                                    "verified_fault_truth": "unavailable_without_qualitative_review",
                                    "fault_audit": "mechanical_claimed_faults_only"},
            "bootstrap": {"method": "paired_family_stratified_whole_structural_group_percentile_bootstrap",
                          "draws": BOOTSTRAP_DRAWS, "seed": BOOTSTRAP_SEED, "clusters": 12, "clusters_per_family": 3,
                          "variants_resampled_together": True, "paired_draws_across_conditions_arms_and_rounds": True,
                          "draw_question_counts_may_vary": True,
                          "accuracy_estimand": "question_weighted_within_family_then_equal_mean_across_four_families",
                          "limitation": "Twelve inspected development clusters, not one hundred independent agents; exploratory intervals do not establish generalization or an optimal profile."},
            "notes": ["All twenty development questions were previously inspected; no validation or test cases enter these pilots.",
                      "Shared seeds pair conditions; the agent outputs are not independent replicates.",
                      "Numeric scores use actual delivered expressions and exact rationals, independently of audit compliance or declared decisions.",
                      "Plurality uses eligible current-round exact values; ties and empty panels abstain and count incorrect.",
                      "No compiler repairs, arithmetic simplification, correct-answer fallback, compliance eligibility gate or automatic adoption occurs.",
                      "Structured output uses the same output cap; additional construction syntax can increase truncation.",
                      "Compiler success establishes syntax and construction only; it cannot establish a correct problem setup or explanation alignment.",
                      "R1 harm and retention use the identical shared-initial correct-agent risk set across all four fault branches; zero denominators remain unknown.",
                      "R2/R3 previous-correct risk sets are posttreatment; conditional harm-rate differences are descriptive, not causal comparisons.",
                      "Claimed faults and mechanical compliance do not verify semantic fault truth.",
                      "Logical branch prefixes include initialization; physical cost counts the one hundred shared fault-initial calls once.",
                      "All rounds are collected, no stopping control is applied, and no stopping savings are actually realized.",
                      "Request seconds sum elapsed model requests including loading; they exclude other process overhead and are not total wall time.",
                      "Transport and nonadmitted JSON/schema failures are fatal, not silently repaired or added to complete results."]}


def _csv_bytes(rows):
    columns = list(dict.fromkeys(key for row in rows for key in row))
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=columns, lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({key: "" if value is None else json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)
                         if isinstance(value, (dict, list, bool)) else value for key, value in row.items()})
    return output.getvalue().encode("utf-8")


def report_bytes(plan, answers=None):
    summary = plan if answers is None else summarize(plan, answers)
    return {"summary.json": (json.dumps(summary, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8"),
            "comparisons.csv": _csv_bytes(summary["comparisons"]),
            "per_question.csv": _csv_bytes(summary["per_question"])}
