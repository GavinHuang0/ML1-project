"""Posthoc exact-tie and trajectory audit; never changes the frozen study.

All correction illustrations are explicitly exploratory.  In particular, the
saved selection lock and fixed current-round R8 primary are not overwritten.
"""

import argparse
from collections import Counter
import csv
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path

from experiments.long_horizon_study import analysis as frozen
from experiments.fresh_structure_study import panel_analysis as scorer


ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / "results/long-horizon-study/windows-v1"
OUTPUT = Path(__file__).with_name("audit.json")
BANK = ROOT / "config/long_horizon_questions.json"
ARMS, VOTERS, PANELS = frozen.ARMS, frozen.VOTERS, frozen.PANEL_IDS
SOURCE_FILES = ("analysis/long_horizon_results/audit.py",
    "experiments/long_horizon_study/analysis.py",
    "experiments/fresh_structure_study/panel_analysis.py",
    "config/long_horizon_questions.json",
    *["results/long-horizon-study/windows-v1/" + name for name in
      ("summary.json", "selection.json", "run-manifest.json", "per_question.csv", "plan.json", "answers.jsonl")])


def select_exact_zero_penalty(candidates):
    """Illustrate the intended fewer-round tie rule with exact count ratios.

    This helper is not imported by the study runner or operational selector.
    Cohorts here have equal family sizes, so raw exact accuracy equals the
    study's family-balanced accuracy.  Tests include the binary-float tie that
    motivated this diagnostic.
    """
    if not candidates or any(type(row["round"]) is not int or row["round"] < 0
            or type(row["correct"]) is not int or type(row["outcomes"]) is not int
            or not 0 <= row["correct"] <= row["outcomes"] or row["outcomes"] <= 0 for row in candidates):
        raise ValueError("Exact tie diagnosis needs valid integer correctness counts and rounds")
    if len({row["round"] for row in candidates}) != len(candidates):
        raise ValueError("Each candidate stopping round must occur once")
    maximum = max(Fraction(row["correct"], row["outcomes"]) for row in candidates)
    tied = sorted(row["round"] for row in candidates if Fraction(row["correct"], row["outcomes"]) == maximum)
    return {"selected_round": tied[0], "tied_maximum_rounds": tied,
            "maximum_accuracy_fraction": str(maximum), "maximum_accuracy": float(maximum)}


def _hash(path):
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _metric(tasks, integer_panel_sums):
    """Exact family-macro rate/contrast and the frozen whole-group bootstrap.

    Values are sums across the same two seed panels, possibly signed.  An
    integer common denominator avoids binary residues at nominal CI zero.
    """
    family_counts = Counter(task["family"] for task in tasks)
    common = math.lcm(*family_counts.values())
    weights = [common // family_counts[task["family"]] for task in tasks]
    denominator = len(PANELS) * len(family_counts) * common
    weighted = [value * weight for value, weight in zip(integer_panel_sums, weights)]
    point = Fraction(sum(weighted), denominator)
    draws = sorted(Fraction(sum(weighted[index] for index in indices), denominator)
                   for indices in frozen.bootstrap_indices(tasks))
    def percentile(p):
        position = (len(draws) - 1) * p
        lo, hi = math.floor(position), math.ceil(position)
        return draws[lo] + (draws[hi] - draws[lo]) * (position - lo)
    bounds = [percentile(Fraction(25, 1000)), percentile(Fraction(975, 1000))]
    return {"estimate": float(point), "estimate_fraction": str(point),
            "interval_95": [float(value) for value in bounds],
            "interval_95_fractions": [str(value) for value in bounds],
            "interval_strictly_positive": bounds[0] > 0,
            "interval_strictly_negative": bounds[1] < 0,
            "draws": len(draws), "interval_role": "nominal_posthoc_group_bootstrap_conditional_on_two_seed_panels"}


def _correct(lookup, panel, task, arm, voter, round_id):
    return lookup[panel, task["id"], arm, voter, round_id]


def _validation_counts(plan):
    tasks = [task for task in plan["tasks_snapshot"] if task["split"] == "validation"]
    if len(tasks) != 40 or Counter(task["family"] for task in tasks) != Counter({family: 10 for family in scorer.FAMILIES}):
        raise ValueError("Exact raw-rate tie diagnosis requires the balanced forty-question validation cohort")
    groups = {}
    count = 0
    with (RUN / "answers.jsonl").open(encoding="utf-8") as source:
        for line in source:
            if count == plan["validation_calls"]:
                break
            row = json.loads(line)
            if row["split"] != "validation":
                raise ValueError("Validation evidence is not the frozen leading prefix")
            groups.setdefault((row["panel_id"], row["question_id"], row["arm"], row["round"]), []).append(row)
            count += 1
    if count != 6800:
        raise ValueError("Operational validation must retain all 6800 freshly generated calls")
    correct = Counter()
    for panel in PANELS:
        for task in tasks:
            initial = groups[panel, task["id"], "shared", 0]
            for arm in ARMS:
                accumulated = list(initial)
                for round_id in range(9):
                    current = initial if round_id == 0 else groups[panel, task["id"], arm, round_id]
                    if len(current) != 5:
                        raise ValueError("Validation round lacks its complete five-agent panel")
                    if round_id:
                        accumulated.extend(current)
                    for voter, candidates in (("current_round", current), ("accumulated", accumulated)):
                        correct[arm, voter, round_id] += scorer._vote(task, candidates)["correct"]
    return correct


def build_audit():
    summary = json.loads((RUN / "summary.json").read_text())
    selection = json.loads((RUN / "selection.json").read_text())
    manifest = json.loads((RUN / "run-manifest.json").read_text())
    plan = json.loads((RUN / "plan.json").read_text())
    tasks = [task for task in plan["tasks_snapshot"] if task["split"] == "confirmation"]
    bank_tasks = json.loads(BANK.read_text())["tasks"]
    if [task["id"] for task in tasks] != [task["id"] for task in bank_tasks] or len(tasks) != 80:
        raise ValueError("Frozen confirmation task identities differ from the declared eighty-question bank")
    by_id = {task["id"]: task for task in bank_tasks}
    with (RUN / "per_question.csv").open(newline="", encoding="utf-8") as source:
        rows = list(csv.DictReader(source))
    lookup = {}
    for row in rows:
        if row["question_id"] not in by_id or row["correct"] not in ("True", "False"):
            raise ValueError("Question report contains foreign tasks or malformed correctness flags")
        key = row["panel_id"], row["question_id"], row["arm"], row["voter"], int(row["round"])
        if key in lookup:
            raise ValueError("Repeated collective endpoint in frozen confirmation report")
        lookup[key] = row["correct"] == "True"
    expected = {(panel, task["id"], arm, voter, round_id) for panel in PANELS for task in tasks
                for arm in ARMS for voter in VOTERS for round_id in range(9)}
    if set(lookup) != expected:
        raise ValueError("Confirmation report does not cover exactly both panels, arms, voters and R0 through R8")
    validation = _validation_counts(plan)
    tie_audit = []
    for arm in ARMS:
        for voter in VOTERS:
            candidates = [{"round": round_id, "correct": validation[arm, voter, round_id], "outcomes": 80}
                          for round_id in range(9)]
            exact = select_exact_zero_penalty(candidates)
            locked = next(row for row in selection["policies"] if row["arm"] == arm and row["voter"] == voter
                          and row["penalty_pp_per_extra_second"] == 0)
            corrected_round, frozen_round = exact["selected_round"], locked["selected_round"]
            count_at = lambda r: sum(_correct(lookup, panel, task, arm, voter, r) for panel in PANELS for task in tasks)
            tie_audit.append({"arm": arm, "voter": voter, "penalty_pp_per_extra_second": 0,
                "validation_round_counts": candidates, "exact_tie_diagnostic": exact,
                "frozen_locked_round": frozen_round,
                "frozen_locked_validation_accuracy_float": locked["validation_accuracy"],
                "round_differs_from_exact_fewer_round_rule": corrected_round != frozen_round,
                "confirmation_outcomes": 160, "frozen_locked_confirmation_correct": count_at(frozen_round),
                "posthoc_exact_tie_confirmation_correct": count_at(corrected_round),
                "posthoc_exact_tie_confirmation_accuracy": count_at(corrected_round) / 160,
                "role": "posthoc_illustration_only_saved_lock_and_primary_unchanged"})
    depth = []
    for arm in ARMS:
        for voter in VOTERS:
            for baseline in (2, 3):
                values = [sum(_correct(lookup, panel, task, arm, voter, 8)
                              - _correct(lookup, panel, task, arm, voter, baseline) for panel in PANELS) for task in tasks]
                depth.append({"arm": arm, "voter": voter, "contrast": f"R8_minus_R{baseline}",
                              "role": "posthoc_secondary_depth_contrast", "metric": _metric(tasks, values)})
    interactions = []
    for round_id in range(1, 9):
        values = [sum((_correct(lookup, panel, task, "communication", "accumulated", round_id)
                       - _correct(lookup, panel, task, "self_revision", "accumulated", round_id))
                      - (_correct(lookup, panel, task, "communication", "current_round", round_id)
                         - _correct(lookup, panel, task, "self_revision", "current_round", round_id)) for panel in PANELS)
                  for task in tasks]
        interactions.append({"round": round_id, "contrast": "communication_minus_self_accumulated_minus_current",
            "role": "posthoc_secondary_aggregation_interaction", "metric": _metric(tasks, values)})
    strata = []
    for novelty in sorted({task["novelty_class"] for task in bank_tasks}):
        subset = [task for task in tasks if by_id[task["id"]]["novelty_class"] == novelty]
        rates = []
        for arm in ARMS:
            for voter in VOTERS:
                for round_id in range(9):
                    counts = {family: {"correct": sum(_correct(lookup, panel, task, arm, voter, round_id)
                              for panel in PANELS for task in subset if task["family"] == family),
                              "outcomes": 2 * sum(task["family"] == family for task in subset)}
                              for family in sorted({task["family"] for task in subset})}
                    macro = sum(Fraction(group["correct"], group["outcomes"]) for group in counts.values()) / len(counts)
                    total = sum(group["correct"] for group in counts.values())
                    rates.append({"arm": arm, "voter": voter, "round": round_id, "correct_outcomes": total,
                        "outcomes": 2 * len(subset), "raw_accuracy": total / (2 * len(subset)),
                        "family_balanced_accuracy": float(macro), "family_balanced_accuracy_fraction": str(macro),
                        "by_family": counts})
        contrasts = []
        for voter in VOTERS:
            values = [sum(_correct(lookup, panel, task, "communication", voter, 8)
                          - _correct(lookup, panel, task, "self_revision", voter, 8) for panel in PANELS) for task in subset]
            contrasts.append({"voter": voter, "round": 8, "contrast": "communication_minus_self_revision",
                              "metric": _metric(subset, values)})
        strata.append({"novelty_class": novelty, "role": "posthoc_descriptive_stratum_no_question_excluded_from_primary",
            "questions_per_panel": len(subset), "groups": len({task["group_id"] for task in subset}),
            "families": sorted({task["family"] for task in subset}), "rates": rates, "R8_contrasts": contrasts})
    pooled = next(row for row in summary["paired_contrasts"] if row["voter"] == "accumulated" and row["round"] == 8)
    pooled_values = [sum(_correct(lookup, panel, task, "communication", "accumulated", 8)
                         - _correct(lookup, panel, task, "self_revision", "accumulated", 8) for panel in PANELS) for task in tasks]
    exact_R8 = []
    for voter in VOTERS:
        values = [sum(_correct(lookup, panel, task, "communication", voter, 8)
                      - _correct(lookup, panel, task, "self_revision", voter, 8) for panel in PANELS) for task in tasks]
        original = next(row for row in summary["paired_contrasts"] if row["voter"] == voter and row["round"] == 8)
        exact_R8.append({"voter": voter, "round": 8, "contrast": "communication_minus_self_revision",
            "role": "exact_arithmetic_verification_of_saved_endpoint_not_new_primary",
            "frozen_float_metric": original["metric"], "exact_count_bootstrap_metric": _metric(tasks, values)})
    return {"schema_version": 1, "role": "posthoc_read_only_exact_tie_and_depth_audit", "model_calls": 0,
        "frozen_sources_or_results_modified": False, "primary_unchanged": True, "selection_lock_unchanged": True,
        "confirmation_questions": 80, "confirmation_groups": 40, "seed_panels": list(PANELS),
        "source_sha256": {name: _hash(ROOT / name) for name in SOURCE_FILES},
        "lambda_zero_exact_tie_audit": tie_audit, "depth_contrasts": depth,
        "R8_exact_endpoint_verification": exact_R8,
        "aggregation_interactions": interactions, "novelty_strata": strata,
        "R8_accumulated_boundary_check": {"frozen_float_metric": pooled["metric"],
            "exact_count_bootstrap_metric": _metric(tasks, pooled_values),
            "interpretation": "An interval endpoint equal to zero is not strict superiority; binary-float residue must not turn this secondary result into a positive significance claim."},
        "cost_accounting": {"unknown_request_count": summary["unknown_request_count"],
            "warm_policy_cost_accounting_complete": summary["warm_policy_cost_accounting_complete"],
            "unknown_shared_initial_request": manifest["uncertain_request_history"],
            "unknown_work_is_common_initialization": all(row["active_call"]["arm"] == "shared" and row["active_call"]["round"] == 0 for row in manifest["uncertain_request_history"]),
            "interpretation": "Measured returned-call costs exclude the aborted request; exact absolute token/time cost remains incomplete. The retained unknown request belongs to shared R0 and is logically charged equally to both policies, so its additive cost cancels in communication-minus-self time and equal-lambda utility contrasts under the declared common-initialization convention; this does not recover absolute totals."},
        "limitations": ["The exact tie illustration is posthoc and does not replace saved locked policies or the current-round R8 primary.",
            "R8-versus-early-round and aggregation interactions are additional exploratory contrasts with no multiplicity-adjusted confirmatory claim.",
            "Novelty labels compare declared repository dependency structures, not unknown model pretraining exposure.",
            "Group-bootstrap uncertainty is conditional on two observed seed panels and does not independently resample rounds or seeds."]}


def report_bytes():
    return (json.dumps(build_audit(), indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    data = report_bytes()
    if args.check:
        if OUTPUT.read_bytes() != data:
            raise ValueError("Posthoc audit artifact does not reproduce its bound inputs")
        print("Posthoc long-horizon audit verified; zero model calls, no files written.")
    else:
        OUTPUT.write_bytes(data)
        print(f"Wrote {OUTPUT}; frozen study and selection unchanged, zero model calls.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
