"""Prespecified fresh-template confirmation; old outcomes never enter estimates."""

import copy
from collections import Counter
from fractions import Fraction
import json
import math
import random

from . import panel_analysis as frozen


PANEL_IDS = ("panel-01", "panel-02")
ARMS = frozen.ARMS
FAMILIES = frozen.FAMILIES
ENDPOINTS = frozen.ENDPOINTS
COST_FIELDS = frozen.COST_FIELDS
RATE_METRICS = frozen.RATE_METRICS
BOOTSTRAP_DRAWS = 2000
BOOTSTRAP_SEED = 20261122
PAIRS = (("self_revision", "communication"), ("self_revision", "independent"),
         ("communication", "independent"))


def _json_bytes(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode("utf-8")


def _execution_identity(plan):
    environment = plan.get("execution_environment", {})
    historical = plan.get("historical_profile_reference", plan.get("profile_reference", {}))
    amendment = plan.get("runtime_amendment", environment.get("runtime_amendment",
        environment if environment.get("amendment_id") else None))
    return {
        "model_digest": plan.get("model_digest", environment.get("model_digest", historical.get("model_digest"))),
        "ollama_version": plan.get("ollama_version", environment.get("ollama_version", historical.get("ollama_version"))),
        "hardware_snapshot": copy.deepcopy(plan.get("hardware_snapshot", environment.get("hardware_snapshot"))),
        "historical_profile_reference": {key: historical.get(key) for key in ("model_digest", "ollama_version")},
        "runtime_amendment": copy.deepcopy(amendment),
    }


def report_bytes(plan, answers):
    """Preserve the original per-panel estimator and add panel identity metadata."""
    panel_id = plan.get("panel_id")
    if panel_id not in PANEL_IDS:
        raise ValueError("Replication reports require a declared additional panel identity")
    if any(row.get("panel_id") != panel_id for row in answers):
        raise ValueError("Evidence contains a different or missing replication panel identity")
    payloads = frozen.report_bytes(plan, answers)
    summary = json.loads(payloads["summary.json"])
    summary.update(panel_id=panel_id, study_role="fresh_template_confirmation_panel",
                   historical_original_included=False, execution_identity=_execution_identity(plan))
    return {**payloads, "summary.json": _json_bytes(summary)}


def _known_sum(values):
    values = list(values)
    return sum(values) if all(value is not None for value in values) else None


def _mean(values):
    values = list(values)
    return sum(values) / len(values) if values and all(value is not None for value in values) else None


def _sum_cost(costs):
    costs = list(costs)
    return {key: _known_sum(cost[key] for cost in costs) for key in COST_FIELDS}


def _cost_equal(left, right):
    for key in COST_FIELDS:
        a, b = left.get(key), right.get(key)
        if a is None or b is None:
            if a is not None or b is not None:
                return False
        elif type(a) not in (int, float) or type(b) not in (int, float):
            return False
        elif not math.isclose(a, b, rel_tol=1e-12, abs_tol=1e-8):
            return False
    return True


def _validate_cost(cost):
    if not isinstance(cost, dict) or set(cost) != set(COST_FIELDS):
        raise ValueError("A physical or logical cost has an unexpected inventory")
    for key, value in cost.items():
        if key == "loading_seconds" and value is None:
            continue
        if (type(value) not in (int, float) or not math.isfinite(value) or value < 0
                or key in ("calls", "input_tokens", "output_tokens", "total_tokens")
                and type(value) is not int):
            raise ValueError("Cost fields must retain known finite measured values")
    if cost["input_tokens"] + cost["output_tokens"] != cost["total_tokens"]:
        raise ValueError("Input and output cost must sum to the retained token total")


def _validate_inputs(plan, panel_summaries):
    if set(panel_summaries) != set(PANEL_IDS):
        raise ValueError("Both declared additional panels, and only those panels, are required")
    tasks = plan["tasks_snapshot"]
    if (len(tasks) != 80 or len({row["id"] for row in tasks}) != 80
            or Counter(row["family"] for row in tasks) != Counter({family: 20 for family in FAMILIES})
            or any(row["split"] != "confirmation" for row in tasks)
            or len({row["group_id"] for row in tasks}) != 40
            or any(len({row["group_id"] for row in tasks if row["family"] == family}) != 10
                   for family in FAMILIES)):
        raise ValueError("Study requires eighty new-template questions in forty declared groups")
    by_id = {row["id"]: row for row in tasks}
    if any(count != 2 for count in Counter(row["group_id"] for row in tasks).values()):
        raise ValueError("Each new generative-template group needs two fixed numerical variants")
    summaries = panel_summaries
    expected_keys = {(arm, endpoint) for arm in ARMS for endpoint in ENDPOINTS} | {("shared", "shared_initial")}
    panels = {}
    for panel_id, summary in summaries.items():
        if summary.get("panel_id") != panel_id:
            raise ValueError("Additional summary panel identity does not match its declared input")
        if (summary.get("questions") != 80 or summary.get("structural_groups") != 40
                or summary.get("primary_endpoint") != "budget_pool"
                or summary.get("num_agents") != 5):
            raise ValueError("Input summaries must retain the original endpoint and cohort")
        rows = summary["per_question"]
        if len(rows) != 800:
            raise ValueError("Every completed panel needs all eight hundred endpoint rows")
        grouped = {}
        for row in rows:
            qid = row["question_id"]
            if qid not in by_id:
                raise ValueError("Summary contains an undeclared question")
            task = by_id[qid]
            if any(row.get(key) != task[key] for key in ("family", "group_id", "split")):
                raise ValueError("Summary question metadata differs between panels")
            if Fraction(row["gold_fraction"]) != Fraction(task["gold_fraction"]):
                raise ValueError("Summary reference differs from the frozen question snapshot")
            answer = None if row["answer"] is None else Fraction(row["answer"])
            if (row["answered"] is not (answer is not None)
                    or row["correct"] is not (answer is not None and answer == Fraction(task["gold_fraction"]))):
                raise ValueError("Delivered collective flags disagree with the exact delivered answer")
            key = row["arm"], row["endpoint"]
            if key not in expected_keys:
                raise ValueError("Summary contains an unexpected endpoint")
            members = grouped.setdefault(key, {})
            if qid in members:
                raise ValueError("Repeated question/endpoint row in a panel")
            members[qid] = copy.deepcopy(row)
        if set(grouped) != expected_keys or any(set(group) != set(by_id) for group in grouped.values()):
            raise ValueError("Panel endpoints do not cover the same complete question set")
        ordered = {key: [members[task["id"]] for task in tasks] for key, members in grouped.items()}
        for cost in (summary["physical_generation_cost"], summary["initial_generation_cost"]):
            _validate_cost(cost)
        if summary["initial_generation_cost"]["calls"] != 400:
            raise ValueError("Each seed panel must generate its own four hundred shared initial responses")
        initial = frozen._statistics(ordered["shared", "shared_initial"])["logical_cost"]
        if not _cost_equal(initial, summary["initial_generation_cost"]):
            raise ValueError("Panel initial cost differs from its baseline endpoint")
        additional = []
        for arm in ARMS:
            cost = frozen._statistics(ordered[arm, "budget_pool"])["additional_cost"]
            _validate_cost(cost)
            additional.append(cost)
        if not _cost_equal(_sum_cost([initial, *additional]), summary["physical_generation_cost"]):
            raise ValueError("Physical cost must count shared initialization once and each branch once")
        unknown = summary.get("requests_with_unknown_cost")
        if type(unknown) is not int or unknown < 0 or summary.get("cost_accounting_complete") is not (unknown == 0):
            raise ValueError("Unknown request cost flags are inconsistent")
        panels[panel_id] = {"summary": summary, "rows": ordered}
    return tasks, panels


def bootstrap_indices(tasks):
    """One group draw is applied identically to every arm, endpoint and panel."""
    grouped = {}
    for index, task in enumerate(tasks):
        grouped.setdefault(task["family"], {}).setdefault(task["group_id"], []).append(index)
    rng = random.Random(BOOTSTRAP_SEED)
    draws = []
    for _ in range(BOOTSTRAP_DRAWS):
        indices = []
        for family in sorted(grouped):
            groups = grouped[family]
            names = sorted(groups)
            for _ in names:
                indices.extend(groups[rng.choice(names)])
        draws.append(indices)
    return draws


def _rates(rows, indices=None):
    rows = rows if indices is None else [rows[index] for index in indices]
    families = {family: [row for row in rows if row["family"] == family] for family in FAMILIES}
    families = {family: values for family, values in families.items() if values}
    n = len(rows)
    correct = sum(row["correct"] for row in rows)
    answered = sum(row["answered"] for row in rows)
    candidates = sum(row["candidate_count"] for row in rows)
    eligible = sum(row["eligible_outputs"] for row in rows)
    correct_outputs = sum(row["correct_outputs"] for row in rows)
    risk = _known_sum(row["initial_correct_riskset"] for row in rows)
    harmful = _known_sum(row["harmful_from_initial"] for row in rows)
    retained = _known_sum(row["retained_from_initial"] for row in rows)
    return {"accuracy": correct / n, "coverage": answered / n,
            "accuracy_among_answered": correct / answered if answered else None,
            "family_balanced_accuracy": sum(sum(row["correct"] for row in group) / len(group)
                for group in families.values()) / len(families),
            "individual_accuracy": correct_outputs / candidates, "eligibility_rate": eligible / candidates,
            "family_balanced_individual_accuracy": sum(sum(row["correct_outputs"] for row in group)
                / sum(row["candidate_count"] for row in group) for group in families.values()) / len(families),
            "harm_fraction_initial_correct": harmful / risk if risk else None,
            "retention_fraction_initial_correct": retained / risk if risk else None}


def _interval(point, values):
    valid = sorted(value for value in values if value is not None)
    def percentile(p):
        position = (len(valid) - 1) * p
        lower, upper = math.floor(position), math.ceil(position)
        return valid[lower] + (valid[upper] - valid[lower]) * (position - lower)
    return {"estimate": point,
            "interval_95": [percentile(.025), percentile(.975)] if point is not None and valid else None,
            "valid_bootstrap_draws": len(valid), "total_bootstrap_draws": BOOTSTRAP_DRAWS}


def _difference(a, b):
    return a - b if a is not None and b is not None else None


def _aggregate(panels, panel_ids, sampled, include_intervals):
    keys = list(panels[panel_ids[0]]["rows"])
    points = {panel_id: {key: frozen._statistics(rows) for key, rows in panels[panel_id]["rows"].items()}
              for panel_id in panel_ids}
    means = {key: {metric: _mean(points[panel_id][key][metric] for panel_id in panel_ids)
                   for metric in RATE_METRICS} for key in keys}
    draws = {}
    if include_intervals:
        for key in keys:
            draws[key] = []
            for indices in sampled:
                panel_rates = [_rates(panels[panel_id]["rows"][key], indices) for panel_id in panel_ids]
                draws[key].append({metric: _mean(rate[metric] for rate in panel_rates) for metric in RATE_METRICS})
    comparisons = []
    for key in keys:
        arm, endpoint = key
        cases = [points[panel_id][key] for panel_id in panel_ids]
        row = {"arm": arm, "endpoint": endpoint,
               "endpoint_role": "primary" if endpoint == "budget_pool" and include_intervals else
                   "baseline" if endpoint == "shared_initial" else "secondary" if include_intervals else "descriptive",
               "panels": list(panel_ids), "panel_count": len(panel_ids), "questions_per_panel": 80,
               "question_panel_outcomes": len(panel_ids) * 80,
               "mean_correct_questions_per_panel": _mean(case["correct_questions"] for case in cases),
               "correct_question_panel_outcomes": sum(case["correct_questions"] for case in cases),
               "mean_abstentions_per_panel": _mean(case["abstentions"] for case in cases),
               **means[key],
               "additional_cost": _sum_cost(case["additional_cost"] for case in cases),
               "logical_cost": _sum_cost(case["logical_cost"] for case in cases),
               "observed_seed_panel_rates": {panel_id: points[panel_id][key]["family_balanced_accuracy"]
                                              for panel_id in panel_ids},
               "seed_panel_rate_range": [min(case["family_balanced_accuracy"] for case in cases),
                                         max(case["family_balanced_accuracy"] for case in cases)]}
        if include_intervals:
            row["uncertainty"] = {metric: _interval(means[key][metric], [draw[metric] for draw in draws[key]])
                                  for metric in RATE_METRICS}
        comparisons.append(row)
    paired = []
    for endpoint in ("budget_pool", "first_new_panel", "latest_complete_panel"):
        for left, right in PAIRS:
            a, b = (left, endpoint), (right, endpoint)
            differences = [_difference(points[panel_id][a]["family_balanced_accuracy"],
                                       points[panel_id][b]["family_balanced_accuracy"]) for panel_id in panel_ids]
            row = {"contrast": f"{left}_minus_{right}", "endpoint": endpoint,
                   "primary": endpoint == "budget_pool" and left == "self_revision" and right == "communication" and include_intervals,
                   "panel_ids": list(panel_ids), "panel_weighting": "equal_mean_of_panel_estimands",
                   "per_panel_family_balanced_accuracy_differences": dict(zip(panel_ids, differences)),
                   "positive_panels": sum(value > 0 for value in differences),
                   "tied_panels": sum(value == 0 for value in differences),
                   "negative_panels": sum(value < 0 for value in differences),
                   "observed_seed_difference_range": [min(differences), max(differences)],
                   "correct_question_panel_gains": sum(
                       x["correct"] and not y["correct"] for panel_id in panel_ids
                       for x, y in zip(panels[panel_id]["rows"][a], panels[panel_id]["rows"][b])),
                   "correct_question_panel_losses": sum(
                       not x["correct"] and y["correct"] for panel_id in panel_ids
                       for x, y in zip(panels[panel_id]["rows"][a], panels[panel_id]["rows"][b]))}
            if include_intervals:
                row["metrics"] = {metric + "_difference": _interval(_difference(means[a][metric], means[b][metric]),
                    [_difference(x[metric], y[metric]) for x, y in zip(draws[a], draws[b])])
                    for metric in RATE_METRICS}
            else:
                row["metrics"] = {metric + "_difference": {"estimate": _difference(means[a][metric], means[b][metric]),
                                                            "interval_95": None}
                                  for metric in RATE_METRICS}
            paired.append(row)
    return {"panel_ids": list(panel_ids), "panel_weighting": "equal_mean_of_panel_estimands",
            "comparisons": comparisons, "paired_comparisons": paired,
            "physical_generation_cost": _sum_cost(panels[panel_id]["summary"]["physical_generation_cost"]
                                                   for panel_id in panel_ids),
            "initial_generation_cost": _sum_cost(panels[panel_id]["summary"]["initial_generation_cost"]
                                                  for panel_id in panel_ids)}


def _budget_diagnostic(panels, panel_ids):
    totals = {arm: sum(frozen._statistics(panels[panel_id]["rows"][arm, "budget_pool"])
                       ["additional_cost"]["total_tokens"] for panel_id in panel_ids) for arm in ARMS}
    smallest, largest = min(totals.values()), max(totals.values())
    pooled_close = (largest - smallest) * 10 <= smallest
    per_panel = {}
    for panel_id in panel_ids:
        values = {arm: frozen._statistics(panels[panel_id]["rows"][arm, "budget_pool"])
                  ["additional_cost"]["total_tokens"] for arm in ARMS}
        low, high = min(values.values()), max(values.values())
        unknown = panels[panel_id]["summary"]["requests_with_unknown_cost"]
        per_panel[panel_id] = {"additional_tokens_by_arm": values, "relative_gap": high / low - 1,
                              "within_predeclared_10_percent": (high - low) * 10 <= low,
                              "requests_with_unknown_cost": unknown, "cost_accounting_complete": unknown == 0}
    unknown = sum(value["requests_with_unknown_cost"] for value in per_panel.values())
    each_close = all(value["within_predeclared_10_percent"] for value in per_panel.values())
    return {"panel_ids": list(panel_ids), "per_panel": per_panel,
            "pooled_additional_tokens_by_arm": totals, "pooled_relative_gap": largest / smallest - 1,
            "pooled_within_predeclared_10_percent": pooled_close,
            "every_panel_within_predeclared_10_percent": each_close,
            "requests_with_unknown_cost": unknown, "cost_accounting_complete": unknown == 0,
            "actual_spending_equivalence_established": unknown == 0 and pooled_close and each_close,
            "exact_equal_spending_claim": False,
            "interpretation": "Pooled cancellation cannot repair a panel that misses its declared spending tolerance; unreturned request costs remain unknown."}


def _pooling_interaction(panels, sampled):
    def value(indices=None):
        contrasts = []
        for panel_id in PANEL_IDS:
            rows = panels[panel_id]["rows"]
            rates = {key: _rates(rows[key], indices)["family_balanced_accuracy"] for key in (
                ("self_revision", "budget_pool"), ("independent", "budget_pool"),
                ("self_revision", "latest_complete_panel"), ("independent", "latest_complete_panel"))}
            contrasts.append((rates["self_revision", "budget_pool"] - rates["independent", "budget_pool"])
                - (rates["self_revision", "latest_complete_panel"] - rates["independent", "latest_complete_panel"]))
        return _mean(contrasts)
    return {"role": "prespecified_secondary_mechanism_diagnostic",
            "contrast": "self_minus_independent_pooled_minus_self_minus_independent_latest_complete",
            "metric": _interval(value(), [value(indices) for indices in sampled]),
            "interpretation": "Same collected trajectories and charged costs; this isolates a voting-policy interaction descriptively, not a new primary voter selection."}


def _initial_baseline_comparisons(panels, sampled):
    result = []
    for arm in ARMS:
        def difference(indices=None):
            return _mean(_rates(panels[panel_id]["rows"][arm, "budget_pool"], indices)["family_balanced_accuracy"]
                         - _rates(panels[panel_id]["rows"]["shared", "shared_initial"], indices)["family_balanced_accuracy"]
                         for panel_id in PANEL_IDS)
        result.append({"contrast": arm + "_budget_pool_minus_shared_initial", "role": "secondary",
                       "metric": _interval(difference(), [difference(indices) for indices in sampled]),
                       "additional_cost": _sum_cost(frozen._statistics(panels[panel_id]["rows"][arm, "budget_pool"])
                                                    ["additional_cost"] for panel_id in PANEL_IDS),
                       "interpretation": "Accuracy gain over stopping after five shared initial attempts; extra resources are charged and no new stopping policy or cost preference is selected."})
    return result


def _novelty_strata(tasks, panels):
    if not all("novelty_class" in task for task in tasks):
        return {"role": "secondary", "available": False,
                "reason": "Synthetic analysis fixture has no semantic-audit classes"}
    result = []
    for label in sorted({task["novelty_class"] for task in tasks}):
        positions = [index for index, task in enumerate(tasks) if task["novelty_class"] == label]
        subset_tasks = [tasks[index] for index in positions]
        draws = [[positions[index] for index in draw] for draw in bootstrap_indices(subset_tasks)]
        def rate(arm, indices):
            return _mean(_rates(panels[panel_id]["rows"][arm, "budget_pool"], indices)
                         ["family_balanced_accuracy"] for panel_id in PANEL_IDS)
        contrasts = []
        for left, right in PAIRS:
            point = rate(left, positions) - rate(right, positions)
            contrasts.append({"contrast": left + "_minus_" + right,
                              "metric": _interval(point, [rate(left, draw) - rate(right, draw) for draw in draws])})
        result.append({"novelty_class": label, "questions_per_panel": len(positions),
                       "groups": len({task["group_id"] for task in subset_tasks}),
                       "families_present": sorted({task["family"] for task in subset_tasks}),
                       "accuracy_by_arm": {arm: rate(arm, positions) for arm in ARMS},
                       "paired_contrasts": contrasts})
    return {"role": "prespecified_secondary_template_audit_strata", "available": True, "strata": result,
            "weighting": "equal family means within families present in each stratum; close transfer has no urn group and is not a four-family estimate",
            "limitation": "Classes were fixed before model calls; all eighty questions remain in the primary. Four close-transfer groups alone give weak uncertainty and do not measure unrelated mathematical skills."}


def aggregate_summary(study_plan, panel_summaries):
    tasks, panels = _validate_inputs(study_plan, panel_summaries)
    identities = {key: panel_summaries[key].get("execution_identity", {}) for key in PANEL_IDS}
    expected_environment = study_plan.get("execution_environment")
    if expected_environment:
        for value in identities.values():
            if (value.get("ollama_version") != expected_environment["ollama_version"]
                    or value.get("model_digest") != expected_environment["model_digest"]
                    or value.get("hardware_snapshot") != expected_environment["hardware_snapshot"]):
                raise ValueError("Fresh panels must share the exact frozen runtime, model and hardware")
    sampled = bootstrap_indices(tasks)
    primary = _aggregate(panels, PANEL_IDS, sampled, True)
    budget = _budget_diagnostic(panels, PANEL_IDS)
    main = next(row for row in primary["paired_comparisons"] if row["endpoint"] == "budget_pool"
                and row["contrast"] == "self_revision_minus_communication")
    secondary = next(row for row in primary["paired_comparisons"] if row["endpoint"] == "budget_pool"
                     and row["contrast"] == "self_revision_minus_independent")
    main_interval = main["metrics"]["family_balanced_accuracy_difference"]["interval_95"]
    secondary_interval = secondary["metrics"]["family_balanced_accuracy_difference"]["interval_95"]
    main_positive = bool(main_interval and main_interval[0] > 0)
    secondary_positive = bool(secondary_interval and secondary_interval[0] > 0)
    budget_ok = budget["actual_spending_equivalence_established"]
    per_question = [{"panel_id": panel_id, **row} for panel_id in PANEL_IDS
                    for rows in panels[panel_id]["rows"].values() for row in rows]
    return {"schema_version": 1, "experiment_id": study_plan.get("experiment_id", "fresh-structure-confirmation-v1"),
            "scope": "prospectively_frozen_curated_new_template_holdout_no_old_answers_or_scores",
            "panel_ids": list(PANEL_IDS), "questions_per_panel": 80, "structural_groups": 40,
            "variants_per_group": 2, "primary_endpoint": "budget_pool",
            "primary_contrast": "self_revision_minus_communication",
            "key_secondary_contrast": "self_revision_minus_independent",
            "primary": primary, "per_question": per_question,
            "per_panel_comparisons": [{"panel_id": panel_id, **row} for panel_id in PANEL_IDS
                                      for row in panel_summaries[panel_id]["comparisons"]],
            "physical_generation_cost": primary["physical_generation_cost"],
            "initial_generation_cost": primary["initial_generation_cost"],
            "budget_equivalence": budget, "execution_identities": identities,
            "pooling_interaction": _pooling_interaction(panels, sampled),
            "incremental_vs_initial": _initial_baseline_comparisons(panels, sampled),
            "novelty_strata": _novelty_strata(tasks, panels),
            "input_binding": copy.deepcopy(study_plan.get("input_binding", {})),
            "interpretation_checks": {
                "primary_interval_strictly_favors_self": main_positive,
                "primary_interval_strictly_favors_communication": bool(main_interval and main_interval[1] < 0),
                "secondary_interval_strictly_favors_self": secondary_positive,
                "gated_better_than_both_evidence": main_positive and secondary_positive and budget_ok,
                "gate": "Interpret superiority to fresh sampling only after a strictly positive primary S-C interval; both nominal intervals must be positive and budgets fully accounted to support better-than-both wording.",
                "limitation": "Bootstrap intervals are nominal and conditional on two seed panels; this rule is not a finite-sample or seed-population error guarantee. No automatic policy adoption."},
            "bootstrap": {"method": "paired_family_stratified_whole_template_group_percentile_bootstrap",
                          "draws": BOOTSTRAP_DRAWS, "seed": BOOTSTRAP_SEED, "clusters": 40,
                          "groups_per_family": 10, "questions_per_panel": 80, "seed_panels": 2,
                          "all_variants_arms_endpoints_and_panels_resampled_together": True,
                          "seed_panels_resampled": False, "panel_weighting": "equal_mean"},
            "selection_performed": False, "recommendation": None,
            "notes": ["All eighty questions and both panels are included regardless of accuracy, eligibility or ranking.",
                      "No old development/validation/test outcomes enter this estimate; they informed design and power planning only.",
                      "Fresh means new audited generative templates relative to this repository; it is not a claim of unseen mathematical primitives or unknown pretraining content.",
                      "Question variants and repeated seed outcomes are not independent structural replicates.",
                      "Latest-complete-panel and pooling interaction are secondary; no outcome-driven voter or stopping selection.",
                      "The original full study and all completed development evidence remain unchanged."]}


def aggregate_bytes(study_plan, panel_summaries):
    summary = aggregate_summary(study_plan, panel_summaries)
    comparisons = [{"analysis_scope": "both_fresh_panels", **row} for row in summary["primary"]["comparisons"]]
    comparisons.extend({"analysis_scope": "per_panel", **row} for row in summary["per_panel_comparisons"])
    return {"study-summary.json": _json_bytes(summary),
            "study-comparisons.csv": frozen._csv_bytes(comparisons),
            "study-per-question.csv": frozen._csv_bytes(summary["per_question"])}


