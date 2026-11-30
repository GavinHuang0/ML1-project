"""Prospective two-panel replication and explicitly descriptive historical pooling.

Per-panel numerical analysis delegates to the frozen pilot analysis. The primary
replication estimate averages panel-02 and panel-03 equally. Structural bootstrap
draws keep all variants and both seed panels together; a second seed is not a
second independent question. Original panel-01 is a descriptive reference only.
"""

import copy
from collections import Counter
from fractions import Fraction
import json
import math
import random

from experiments.token_budget_pilot import analysis as frozen


PANEL_IDS = ("panel-02", "panel-03")
ORIGINAL_PANEL = "panel-01"
ARMS = frozen.ARMS
FAMILIES = frozen.FAMILIES
ENDPOINTS = frozen.ENDPOINTS
COST_FIELDS = frozen.COST_FIELDS
RATE_METRICS = frozen.RATE_METRICS
BOOTSTRAP_DRAWS = 2000
BOOTSTRAP_SEED = 20261121
PAIRS = (("communication", "self_revision"), ("communication", "independent"),
         ("self_revision", "independent"))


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


def _environment_comparability(plan, panel_summaries):
    amendment = copy.deepcopy(plan.get("runtime_amendment"))
    identities = {panel_id: copy.deepcopy(panel_summaries[panel_id].get("execution_identity", {}))
                  for panel_id in PANEL_IDS}
    versions = {panel_id: identity.get("ollama_version") for panel_id, identity in identities.items()}
    known = all(isinstance(version, str) and version for version in versions.values())
    same_runtime = known and len(set(versions.values())) == 1
    if amendment is not None:
        declared = amendment.get("ollama_version", amendment.get("effective_ollama_version"))
        if not declared or not same_runtime or any(version != declared for version in versions.values()):
            raise ValueError("New panel execution identities differ from the declared runtime amendment")
    return {
        "runtime_amendment": amendment,
        "new_panel_execution_identities": identities,
        "new_panel_ollama_versions": versions,
        "new_panels_same_recorded_runtime": same_runtime,
        "original_ollama_version": amendment.get("original_ollama_version") if amendment else None,
        "original_comparison_runtime_confounded": bool(amendment and amendment.get("original_comparison_runtime_confounded")),
        "primary_interpretation": "Stochastic stability of the two new panels conditional on their common recorded runtime; not a seed-only comparison with a historical panel on another runtime.",
        "historical_interpretation": "Original plus both new panels remains descriptive. If runtime differs, changes relative to the original cannot be attributed solely to seeds.",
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
    summary.update(panel_id=panel_id, replication_role="prospective_additional_seed_panel",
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


def _validate_inputs(plan, panel_summaries, original_summary):
    if set(panel_summaries) != set(PANEL_IDS):
        raise ValueError("Both declared additional panels, and only those panels, are required")
    tasks = plan["tasks_snapshot"]
    if (len(tasks) != 20 or len({row["id"] for row in tasks}) != 20
            or Counter(row["family"] for row in tasks) != Counter({family: 5 for family in FAMILIES})
            or any(row["split"] != "development" for row in tasks)
            or len({row["group_id"] for row in tasks}) != 12
            or any(len({row["group_id"] for row in tasks if row["family"] == family}) != 3
                   for family in FAMILIES)):
        raise ValueError("Replication requires the same twenty inspected development questions and twelve groups")
    by_id = {row["id"]: row for row in tasks}
    summaries = {ORIGINAL_PANEL: original_summary, **panel_summaries}
    expected_keys = {(arm, endpoint) for arm in ARMS for endpoint in ENDPOINTS} | {("shared", "shared_initial")}
    panels = {}
    for panel_id, summary in summaries.items():
        if panel_id != ORIGINAL_PANEL and summary.get("panel_id") != panel_id:
            raise ValueError("Additional summary panel identity does not match its declared input")
        if (summary.get("questions") != 20 or summary.get("structural_groups") != 12
                or summary.get("primary_endpoint") != "budget_pool"
                or summary.get("num_agents") != 5):
            raise ValueError("Input summaries must retain the original endpoint and cohort")
        rows = summary["per_question"]
        if len(rows) != 200:
            raise ValueError("Every completed panel needs all two hundred endpoint rows")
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
        if summary["initial_generation_cost"]["calls"] != 100:
            raise ValueError("Each seed panel must generate its own hundred shared initial responses")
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
               "panels": list(panel_ids), "panel_count": len(panel_ids), "questions_per_panel": 20,
               "question_panel_outcomes": len(panel_ids) * 20,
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
    for endpoint in ("budget_pool", "first_new_panel"):
        for left, right in PAIRS:
            a, b = (left, endpoint), (right, endpoint)
            differences = [_difference(points[panel_id][a]["family_balanced_accuracy"],
                                       points[panel_id][b]["family_balanced_accuracy"]) for panel_id in panel_ids]
            row = {"contrast": f"{left}_minus_{right}", "endpoint": endpoint,
                   "primary": endpoint == "budget_pool" and include_intervals,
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


def _gain_recurrence(tasks, panels):
    rows = panels[ORIGINAL_PANEL]["rows"]
    result = []
    for index, task in enumerate(tasks):
        if not (rows["self_revision", "budget_pool"][index]["correct"]
                and not rows["communication", "budget_pool"][index]["correct"]
                and not rows["independent", "budget_pool"][index]["correct"]):
            continue
        details = {}
        for panel_id in (ORIGINAL_PANEL, *PANEL_IDS):
            outcomes = {arm: panels[panel_id]["rows"][arm, "budget_pool"][index] for arm in ARMS}
            details[panel_id] = {"answers": {arm: row["answer"] for arm, row in outcomes.items()},
                                 "correct": {arm: row["correct"] for arm, row in outcomes.items()},
                                 "self_only_advantage": outcomes["self_revision"]["correct"]
                                     and not outcomes["communication"]["correct"] and not outcomes["independent"]["correct"]}
        result.append({"question_id": task["id"], "family": task["family"], "group_id": task["group_id"],
                       "panels": details, "additional_panels_with_self_only_advantage":
                           sum(details[panel_id]["self_only_advantage"] for panel_id in PANEL_IDS)})
    return {"role": "retrospective_case_focus_not_a_new_primary_endpoint", "selection_source": ORIGINAL_PANEL,
            "selection_rule": "self_correct_both_other_arms_incorrect_at_original_budget_endpoint",
            "questions": result, "selected_questions": len(result),
            "limitation": "These cases were selected after seeing the original favorable panel; all questions remain in the replication primary."}


def aggregate_summary(replication_plan, panel_summaries, original_summary):
    tasks, panels = _validate_inputs(replication_plan, panel_summaries, original_summary)
    sampled = bootstrap_indices(tasks)
    primary = _aggregate(panels, PANEL_IDS, sampled, True)
    descriptive = _aggregate(panels, (ORIGINAL_PANEL, *PANEL_IDS), [], False)
    per_question = [{"panel_id": panel_id, "panel_role": "historical_descriptive_reference" if panel_id == ORIGINAL_PANEL
                     else "prospective_replication", **row}
                    for panel_id in (ORIGINAL_PANEL, *PANEL_IDS)
                    for rows in panels[panel_id]["rows"].values() for row in rows]
    return {"schema_version": 1,
            "replication_id": replication_plan.get("replication_id", replication_plan.get("experiment_id", "matched-token-budget-replication-v1")),
            "scope": "two_prospective_seed_panels_on_previously_inspected_development_structures",
            "primary_panel_ids": list(PANEL_IDS), "historical_original_panel": ORIGINAL_PANEL,
            "primary_endpoint": "budget_pool", "primary": primary,
            "environment_comparability": _environment_comparability(replication_plan, panel_summaries),
            "descriptive_all_three": descriptive,
            "per_panel_comparisons": [{"panel_id": panel_id, "role": "historical_descriptive_reference" if panel_id == ORIGINAL_PANEL
                                        else "prospective_replication", **comparison}
                                      for panel_id in (ORIGINAL_PANEL, *PANEL_IDS)
                                      for comparison in panels[panel_id]["summary"]["comparisons"]],
            "per_question": per_question,
            "new_physical_generation_cost": primary["physical_generation_cost"],
            "historical_original_generation_cost": original_summary["physical_generation_cost"],
            "all_three_unique_generation_cost": descriptive["physical_generation_cost"],
            "budget_equivalence": _budget_diagnostic(panels, PANEL_IDS),
            "descriptive_all_three_budget_equivalence": _budget_diagnostic(panels, (ORIGINAL_PANEL, *PANEL_IDS)),
            "original_gain_recurrence": _gain_recurrence(tasks, panels),
            "input_binding": copy.deepcopy(replication_plan.get("input_binding", replication_plan.get("original_panel_reference", replication_plan.get("original_reference", {})))),
            "bootstrap": {"method": "paired_family_stratified_whole_structural_group_percentile_bootstrap",
                          "draws": BOOTSTRAP_DRAWS, "seed": BOOTSTRAP_SEED, "structural_clusters": 12,
                          "questions_per_panel": 20, "new_seed_panels": 2,
                          "same_group_draw_preserves_all_variants_arms_and_panels": True,
                          "panel_weighting": "equal_mean", "seed_panels_resampled": False,
                          "interpretation": "Intervals condition on the two declared seed panels and quantify structural-group resampling only; two panels do not establish precise seed-population uncertainty."},
            "selection_performed": False, "recommendation": None,
            "notes": ["The favorable original panel motivated replication and is excluded from the new-panel primary.",
                      "All-three estimates are descriptive and have no newly asserted confidence intervals.",
                      "Shared initialization is generated afresh for each panel and counted once physically per panel.",
                      "Question-panel outcomes and candidate outputs are not independent question replicates.",
                      "A failed panel or unfavorable result must not be dropped or replaced.",
                      "Any prospective runtime amendment is explicit; cross-runtime comparison with the original cannot isolate seed variation.",
                      "This study tests stochastic stability on inspected structures, not fresh structural generalization."]}


def aggregate_bytes(replication_plan, panel_summaries, original_summary):
    summary = aggregate_summary(replication_plan, panel_summaries, original_summary)
    comparisons = [{"analysis_scope": "new_panels_only", **row} for row in summary["primary"]["comparisons"]]
    comparisons.extend({"analysis_scope": "all_three_descriptive", **row}
                       for row in summary["descriptive_all_three"]["comparisons"])
    comparisons.extend({"analysis_scope": "per_panel", **row} for row in summary["per_panel_comparisons"])
    return {"replication-summary.json": _json_bytes(summary),
            "replication-comparisons.csv": frozen._csv_bytes(comparisons),
            "replication-per-question.csv": frozen._csv_bytes(summary["per_question"])}
