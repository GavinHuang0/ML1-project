"""Exact, deterministic sensitivity and Pareto summaries; no generation code.

The arithmetic treats the decimal spelling of each saved measurement as exact.
It does not claim that the underlying request timer has infinite precision.
"""

import csv
from fractions import Fraction
import io
import itertools
import json


PHASES = ("development", "validation", "test")
ARMS = ("communication", "self_revision")
ROUNDS = tuple(range(4))
CONFIG = {
    "schema_version": 1,
    "analysis_id": "full-study-supplement-study-v2-v1",
    "delta_grid": ["0", "0.01", "0.02", "0.05", "0.1"],
    "omega_grid": ["0", "0.5", "1"],
    "objective": "E_r + delta * (omega * normalized_revision_tokens_r + (1-omega) * normalized_revision_request_time_r)",
    "selection_phase": "validation",
    "selection_arm": "communication",
    "calibration": "frozen development R1 communication references",
    "tie_rule": "fewer_rounds",
    "test_evaluation": "posthoc_supplementary_apply_validation_selected_round_to_both_test_arms",
    "numeric_method": "exact rational arithmetic from decimal spellings of saved measurements",
    "pareto_metrics": ["family_balanced_error", "family_balanced_revision_tokens_per_question",
                       "family_balanced_revision_request_seconds_per_question"],
    "pareto_domain": "within each phase: each arm separately and pooled arm-round alternatives",
    "break_even_domain": "all real pairwise ties; global optimality only for delta >= 0",
    "analysis_model_calls": 0,
}


def exact(value):
    if isinstance(value, bool) or value is None:
        raise ValueError("Expected a finite numeric measurement")
    try:
        return Fraction(str(value))
    except (ValueError, ZeroDivisionError) as exc:
        raise ValueError("Expected a finite numeric measurement") from exc


def family_mean(rows, field):
    """Question-weighted mean inside each family, equally weighted families."""
    if not rows:
        raise ValueError("Family means require question rows")
    groups = {}
    for row in rows:
        value = exact(int(row[field])) if isinstance(row[field], bool) else exact(row[field])
        if value < 0:
            raise ValueError("Costs and indicators must be nonnegative")
        groups.setdefault(row["family"], []).append(value)
    return sum((sum(values) / len(values) for values in groups.values()), Fraction()) / len(groups)


def portable(value):
    """Expose convenient numeric values and exact companion fields in reports."""
    if isinstance(value, dict):
        result = {}
        for key, item in value.items():
            result[key] = portable(item)
            if isinstance(item, Fraction):
                result[key + "_exact"] = str(item)
        return result
    if isinstance(value, (list, tuple)):
        return [portable(item) for item in value]
    if isinstance(value, Fraction):
        return float(value)
    return value


def json_bytes(value):
    return (json.dumps(portable(value), indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")


def csv_bytes(rows):
    rows = portable(rows)
    keys = list(dict.fromkeys(key for row in rows for key in row))
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=keys, lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({key: json.dumps(value, sort_keys=True, separators=(",", ":"))
                         if isinstance(value, (list, dict)) else value for key, value in row.items()})
    return output.getvalue().encode("utf-8")


def build_curves(summaries, calibration):
    references = calibration["references"]
    token_reference = exact(references["token_reference"])
    time_reference = exact(references["request_seconds_reference"])
    if min(token_reference, time_reference) <= 0:
        raise ValueError("Frozen development references must be positive")
    curves = []
    for phase in PHASES:
        summary = summaries[phase]
        for arm in ARMS:
            for round_index in ROUNDS:
                rows = [row for row in summary["per_question"]
                        if row["arm"] == arm and row["round"] == round_index]
                accuracy = family_mean(rows, "correct")
                tokens = family_mean(rows, "revision_total_tokens")
                seconds = family_mean(rows, "revision_request_seconds")
                curves.append({
                    "phase": phase, "arm": arm, "round": round_index,
                    "candidate_id": f"{arm}:R{round_index}",
                    "questions": len(rows), "families": len({row["family"] for row in rows}),
                    "correct_questions": sum(row["correct"] for row in rows),
                    "accuracy": Fraction(sum(row["correct"] for row in rows), len(rows)),
                    "family_balanced_accuracy": accuracy,
                    "family_balanced_error": 1 - accuracy,
                    "family_balanced_revision_tokens_per_question": tokens,
                    "family_balanced_revision_request_seconds_per_question": seconds,
                    "normalized_tokens": tokens / token_reference,
                    "normalized_request_time": seconds / time_reference,
                    "family_balanced_total_tokens_per_question": family_mean(rows, "cumulative_total_tokens"),
                    "family_balanced_total_request_seconds_per_question": family_mean(rows, "cumulative_request_seconds"),
                    "trajectory_calls": sum(row["cumulative_calls"] for row in rows),
                    "trajectory_total_tokens": sum(row["cumulative_total_tokens"] for row in rows),
                    "trajectory_request_seconds": sum((exact(row["cumulative_request_seconds"]) for row in rows), Fraction()),
                    "revision_calls": sum(row["revision_calls"] for row in rows),
                    "revision_total_tokens": sum(row["revision_total_tokens"] for row in rows),
                    "revision_request_seconds": sum((exact(row["revision_request_seconds"]) for row in rows), Fraction()),
                    "r0_alias": "shared_initial" if round_index == 0 else None,
                    "interpretation": "descriptive_saved_curve_not_test_selection" if phase == "test" else "descriptive_saved_curve",
                })
    return curves


def slope(candidate, omega):
    omega = exact(omega)
    return omega * candidate["normalized_tokens"] + (1 - omega) * candidate["normalized_request_time"]


def objective(candidate, delta, omega):
    return candidate["family_balanced_error"] + exact(delta) * slope(candidate, omega)


def select_round(candidates, delta, omega):
    return min(candidates, key=lambda row: (objective(row, delta, omega), row["round"]))["round"]


def winners(candidates, delta, omega):
    best = min(objective(row, delta, omega) for row in candidates)
    return sorted(row["round"] for row in candidates if objective(row, delta, omega) == best)


def break_even(candidates, omega):
    """All pairwise crossings and the actual lower envelope on delta >= 0.

    Every nonnegative pairwise crossing partitions a temporary arrangement.
    Adjacent cells with the same winning set are merged. This catches switches
    between nonconsecutive rounds without treating dominated ties as switches.
    """
    omega = exact(omega)
    pairs = []
    nonnegative = {Fraction(0)}
    for left, right in itertools.combinations(sorted(candidates, key=lambda row: row["round"]), 2):
        error_difference = left["family_balanced_error"] - right["family_balanced_error"]
        cost_difference = slope(left, omega) - slope(right, omega)
        row = {"omega": omega, "left_round": left["round"], "right_round": right["round"],
               "left_error_minus_right_error": error_difference,
               "left_cost_minus_right_cost": cost_difference,
               "delta": None, "globally_optimal_tie": False,
               "global_switch": False, "globally_optimal_rounds_at_tie": []}
        if cost_difference == 0:
            row.update({"case": "coincident_all_delta" if error_difference == 0 else "parallel_no_tie",
                        "domain": "all_real" if error_difference == 0 else "none",
                        "sign": "all" if error_difference == 0 else "none",
                        "lower_objective_round_for_all_delta": None if error_difference == 0 else
                        left["round"] if error_difference < 0 else right["round"]})
        else:
            delta = -error_difference / cost_difference
            sign = "positive" if delta > 0 else "negative" if delta < 0 else "zero"
            row.update({"case": "finite_tie", "delta": delta, "sign": sign,
                        "domain": "nonnegative" if delta >= 0 else "outside_nonnegative_domain",
                        "lower_objective_round_below_tie": left["round"] if cost_difference > 0 else right["round"],
                        "lower_objective_round_above_tie": left["round"] if cost_difference < 0 else right["round"]})
            if delta >= 0:
                nonnegative.add(delta)
                tied = winners(candidates, delta, omega)
                row["globally_optimal_rounds_at_tie"] = tied
                row["globally_optimal_tie"] = left["round"] in tied and right["round"] in tied
        pairs.append(row)

    boundaries = sorted(nonnegative)
    intervals = []
    for index, lower in enumerate(boundaries):
        upper = boundaries[index + 1] if index + 1 < len(boundaries) else None
        probe = (lower + upper) / 2 if upper is not None else lower + 1
        tied = winners(candidates, probe, omega)
        if intervals and intervals[-1]["optimal_rounds"] == tied:
            intervals[-1]["upper_delta"] = upper
        else:
            intervals.append({"lower_delta": lower, "upper_delta": upper,
                              "lower_inclusive": False, "upper_inclusive": False,
                              "optimal_rounds": tied, "selected_round": min(tied)})

    endpoints = []
    for boundary in boundaries:
        tied = winners(candidates, boundary, omega)
        if boundary == 0 or len(tied) > 1:
            before = next((row["optimal_rounds"] for row in intervals
                           if row["upper_delta"] == boundary), None)
            after = next((row["optimal_rounds"] for row in intervals
                          if row["lower_delta"] == boundary), None)
            endpoints.append({"delta": boundary, "optimal_rounds": tied, "selected_round": min(tied),
                              "global_switch": boundary > 0 and before != after,
                              "optimal_rounds_below": before, "optimal_rounds_above": after})
    for pair in pairs:
        if pair["case"] == "finite_tie" and pair["globally_optimal_tie"]:
            endpoint = next(row for row in endpoints if row["delta"] == pair["delta"])
            pair["global_switch"] = endpoint["global_switch"]
        elif pair["case"] == "coincident_all_delta":
            pair["globally_optimal_tie"] = any(
                pair["left_round"] in row["optimal_rounds"] and pair["right_round"] in row["optimal_rounds"]
                for row in intervals + endpoints)
    return {"omega": omega, "pairwise": pairs, "optimal_intervals": intervals,
            "optimal_endpoints": endpoints, "domain": "delta >= 0",
            "interval_convention": "open intervals; endpoints evaluated separately; null upper_delta means infinity"}


PARETO_FIELDS = tuple(CONFIG["pareto_metrics"])


def pareto(candidates, phase, scope):
    """Minimize all three metrics; shared R0 is one pooled alternative."""
    candidates = sorted(candidates, key=lambda row: (row["round"], row["arm"]))
    aliases = {}
    if scope == "pooled":
        r0 = [row for row in candidates if row["round"] == 0]
        if len(r0) > 1:
            first = r0[0]
            if any(any(row[field] != first[field] for field in PARETO_FIELDS) for row in r0):
                raise ValueError("Shared R0 aliases differ")
            aliases[first["candidate_id"]] = [row["candidate_id"] for row in r0[1:]]
            candidates = [row for row in candidates if row["round"] != 0 or row is first]
    result = []
    for candidate in candidates:
        reasons = []
        equal = []
        for other in candidates:
            if other is candidate:
                continue
            if all(other[field] == candidate[field] for field in PARETO_FIELDS):
                equal.append(other["candidate_id"])
            if (all(other[field] <= candidate[field] for field in PARETO_FIELDS)
                    and any(other[field] < candidate[field] for field in PARETO_FIELDS)):
                reasons.append({"dominator": other["candidate_id"],
                                "strictly_better_metrics": [field for field in PARETO_FIELDS if other[field] < candidate[field]],
                                "equal_metrics": [field for field in PARETO_FIELDS if other[field] == candidate[field]],
                                "candidate_minus_dominator": {field: candidate[field] - other[field] for field in PARETO_FIELDS}})
        result.append({"phase": phase, "scope": scope,
                       **{key: candidate[key] for key in ("candidate_id", "arm", "round", *PARETO_FIELDS)},
                       "aliases": aliases.get(candidate["candidate_id"], []),
                       "duplicate_metric_candidates": equal,
                       "pareto_efficient": not reasons, "dominance_reasons": reasons,
                       "cost_note": "alternative trajectory cost; shared R0 charged once; alternatives are not additive"})
    return result


def analyze(summaries, calibration, selection):
    curves = build_curves(summaries, calibration)
    candidates = [row for row in curves if row["phase"] == "validation" and row["arm"] == "communication"]
    endpoints = {(row["arm"], row["round"]): row for row in curves if row["phase"] == "test"}
    sensitivity, objectives = [], []
    for delta in CONFIG["delta_grid"]:
        for omega in CONFIG["omega_grid"]:
            chosen = select_round(candidates, delta, omega)
            selected = next(row for row in candidates if row["round"] == chosen)
            sensitivity.append({"delta": exact(delta), "omega": exact(omega), "selected_round": chosen,
                                "validation_objective": objective(selected, delta, omega),
                                "validation_tied_rounds": winners(candidates, delta, omega),
                                "selection_phase": "validation", "selection_arm": "communication",
                                "test_retuning": False, "posthoc_supplementary": True,
                                "test_endpoints": [endpoints[arm, chosen] for arm in ARMS]})
            for candidate in candidates:
                objectives.append({"delta": exact(delta), "omega": exact(omega), "round": candidate["round"],
                                   "error": candidate["family_balanced_error"],
                                   "weighted_normalized_cost": slope(candidate, omega),
                                   "objective": objective(candidate, delta, omega),
                                   "selected": candidate["round"] == chosen})
    primary = select_round(candidates, "0.02", "0.5")
    if primary != selection["primary_round"]:
        raise ValueError("Supplement does not reproduce frozen primary validation round")
    # Verify the unrounded exact calculation agrees with all frozen candidates
    # up to the float precision of their historical report representation.
    reproduction = []
    for candidate, frozen in zip(candidates, selection["candidates"]):
        value = objective(candidate, "0.02", "0.5")
        if candidate["round"] != frozen["round"] or abs(float(value) - frozen["objective"]) > 1e-12:
            raise ValueError("Frozen primary objective does not reproduce")
        reproduction.append({"round": candidate["round"], "exact_objective": value,
                             "frozen_float_objective": frozen["objective"],
                             "absolute_float_difference": abs(float(value) - frozen["objective"])})
    r0_checks = []
    for phase in PHASES:
        left = next(row for row in curves if row["phase"] == phase and row["arm"] == "communication" and row["round"] == 0)
        right = next(row for row in curves if row["phase"] == phase and row["arm"] == "self_revision" and row["round"] == 0)
        fields = ("correct_questions", "family_balanced_accuracy", "trajectory_total_tokens", "trajectory_request_seconds")
        passed = all(left[field] == right[field] for field in fields)
        if not passed or left["revision_total_tokens"] != 0 or left["revision_request_seconds"] != 0:
            raise ValueError("Unchanged shared R0 check failed")
        r0_checks.append({"phase": phase, "shared_initial_alias_equal": passed,
                          "revision_tokens": 0, "revision_request_seconds": 0,
                          "family_balanced_accuracy": left["family_balanced_accuracy"]})
    pareto_rows = []
    costs = []
    for phase in PHASES:
        phase_curves = [row for row in curves if row["phase"] == phase]
        for scope in (*ARMS, "pooled"):
            pareto_rows.extend(pareto([row for row in phase_curves if scope == "pooled" or row["arm"] == scope], phase, scope))
        physical = summaries[phase]["source_generation_cost_including_initial_once"]
        costs.append({"phase": phase, "scope": "actual_incurred_all_rounds_both_arms_shared_initial_once",
                      "calls": physical["unique_calls"], "total_tokens": physical["total_tokens"],
                      "request_seconds": exact(physical["request_seconds"]),
                      "loading_seconds": exact(physical["loading_seconds"]),
                      "interpretation": "already incurred; supplementary choices do not recover or alter this cost"})
    costs.append({"phase": "all_study", "scope": "actual_incurred_all_rounds_both_arms_shared_initial_once",
                  **{field: sum((row[field] for row in costs), Fraction()) for field in
                     ("calls", "total_tokens", "request_seconds", "loading_seconds")},
                  "interpretation": "already incurred; no new inference"})
    return {"schema_version": 1, "analysis_id": CONFIG["analysis_id"], "configuration": CONFIG,
            "analysis_model_calls": 0, "posthoc_supplementary": True, "test_retuning": False,
            "primary_round_unchanged": primary, "primary_reproduction": reproduction,
            "r0_checks": r0_checks, "curves": curves, "validation_objectives": objectives,
            "sensitivity": sensitivity,
            "break_even": [break_even(candidates, omega) for omega in CONFIG["omega_grid"]],
            "pareto": pareto_rows, "actual_incurred_cost": costs,
            "notes": [
                "This supplement was designed after the full study finished and does not replace its frozen primary analysis.",
                "Every sensitivity round is selected using communication validation only, then applied unchanged to both test arms.",
                "Test curves and Pareto sets are descriptive; they do not choose or retune any study primary round.",
                "Revision costs exclude initial calls; trajectory costs include initial calls; physical incurred costs count shared initial once.",
                "Request seconds sum model request elapsed time including loading; they are not total wall-clock runtime.",
                "Exact rationals prevent arithmetic tie errors; their precision is conditional on the saved decimal measurements.",
                "No new independent samples, bootstrap draws, model calls, training or archive writes are performed.",
            ]}


def markdown(summary):
    lines = ["# Frozen-study supplementary analysis", "",
             "Posthoc supplementary analysis; zero model calls. The frozen validation-selected primary remains "
             f"R{summary['primary_round_unchanged']}. Every grid round uses communication validation only and is applied unchanged to both test arms.", "",
             "Objective: E + delta * [omega * (revision tokens / frozen development reference) + "
             "(1 - omega) * (revision request seconds / frozen development reference)]. Lower is better; exact ties prefer fewer rounds.", "",
             "| delta | omega | validation-selected round | validation objective | test communication accuracy | test self-revision accuracy |",
             "| ---: | ---: | ---: | ---: | ---: | ---: |"]
    for row in summary["sensitivity"]:
        a, b = row["test_endpoints"]
        lines.append(f"| {float(row['delta']):g} | {float(row['omega']):g} | R{row['selected_round']} | "
                     f"{float(row['validation_objective']):.9f} | {float(a['family_balanced_accuracy']):.3f} | "
                     f"{float(b['family_balanced_accuracy']):.3f} |")
    lines.extend(["", "## Actual globally optimal validation intervals", "",
                  "Intervals are open; endpoints are evaluated separately. Infinity means no upper bound. Pairwise ties outside the global lower envelope are listed in break_even.csv, not treated as switches.", ""])
    for row in summary["break_even"]:
        lines.append(f"omega={float(row['omega']):g}:")
        for interval in row["optimal_intervals"]:
            upper = "infinity" if interval["upper_delta"] is None else f"{float(interval['upper_delta']):.12g}"
            lines.append(f"- delta in ({float(interval['lower_delta']):.12g}, {upper}): R{interval['selected_round']}.")
        for endpoint in row["optimal_endpoints"]:
            lines.append(f"- delta={float(endpoint['delta']):.12g} (exact {endpoint['delta']}): "
                         f"optimal rounds {endpoint['optimal_rounds']}; choose R{endpoint['selected_round']}.")
        lines.append("")
    lines.extend(["## Pareto sets", "", "Minimize family-balanced error, revision tokens per question and revision request seconds per question simultaneously. Shared R0 is one pooled alternative with an explicit alias.", ""])
    for phase in PHASES:
        for scope in (*ARMS, "pooled"):
            efficient = [row["candidate_id"] for row in summary["pareto"]
                         if row["phase"] == phase and row["scope"] == scope and row["pareto_efficient"]]
            lines.append(f"- {phase}, {scope}: {', '.join(efficient)}.")
    total = summary["actual_incurred_cost"][-1]
    lines.extend(["", "## Cost accounting and interpretation", "",
                  f"Actual all-study cost already incurred: {int(total['calls'])} calls, {int(total['total_tokens']):,} tokens, "
                  f"{float(total['request_seconds']):.6f} summed request seconds (including loading). Shared initial generations are counted once.", "",
                  "curves.csv separately reports revision-only costs and total trajectory costs including initial generation. "
                  "Alternative trajectories are not additive. No grid setting changes the physical cost already incurred.", "",
                  "## Reproducibility", "",
                  "The manifest binds all 21 original evidence/artifact files, frozen source/config/archive identity files, "
                  "the new analysis code and configuration, and before/after snapshots. The canonical study analyzer first verifies "
                  "the completed evidence, reports, frozen calibration and selection. Replay recomputes report bytes and checks "
                  "all output checksums. Decimal measurement spellings are converted to exact rational arithmetic; this does not "
                  "increase timer measurement accuracy.", ""])
    return "\n".join(lines).encode("utf-8")


def report_bytes(summary):
    sensitivity_rows = []
    for row in summary["sensitivity"]:
        for endpoint in row["test_endpoints"]:
            sensitivity_rows.append({**{key: value for key, value in row.items() if key != "test_endpoints"},
                                     **{"test_" + key: value for key, value in endpoint.items()
                                        if key not in ("phase", "interpretation")}})
    intervals = [{"omega": row["omega"], **interval} for row in summary["break_even"] for interval in row["optimal_intervals"]]
    endpoints = [{"omega": row["omega"], **point} for row in summary["break_even"] for point in row["optimal_endpoints"]]
    return {"summary.json": json_bytes(summary), "analysis-config.json": json_bytes(CONFIG),
            "curves.csv": csv_bytes(summary["curves"]),
            "validation_objectives.csv": csv_bytes(summary["validation_objectives"]),
            "sensitivity.csv": csv_bytes(sensitivity_rows),
            "break_even.csv": csv_bytes([pair for row in summary["break_even"] for pair in row["pairwise"]]),
            "optimal_intervals.csv": csv_bytes(intervals), "optimal_endpoints.csv": csv_bytes(endpoints),
            "pareto.csv": csv_bytes(summary["pareto"]),
            "cost_accounting.csv": csv_bytes(summary["actual_incurred_cost"]),
            "report.md": markdown(summary)}
