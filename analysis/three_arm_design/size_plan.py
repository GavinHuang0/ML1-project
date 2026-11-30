"""Prospective precision and power sensitivity for the fixed three-arm study.

Uses only tracked, archived long-horizon outcomes for planning.  It neither
imports the model runner nor reads any new three-arm responses.  --check is
read-only and reproduces the accompanying JSON and Markdown artifacts.
"""

import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path
import random
from statistics import NormalDist, mean, variance


ROOT = Path(__file__).resolve().parents[2]
OUTPUT = Path(__file__).with_name("size_plan.json")
REPORT = Path(__file__).with_name("size_plan.md")
ARCHIVE = "archive/2026-11-23-long-horizon-results-v1/"
CSV = ARCHIVE + "results/long-horizon-study/windows-v1/per_question.csv"
PLAN = ARCHIVE + "results/long-horizon-study/windows-v1/plan.json"
AUDIT = ARCHIVE + "analysis/long_horizon_results/audit.json"
SOURCES = ("analysis/three_arm_design/size_plan.py", CSV, PLAN, AUDIT,
           ARCHIVE + "analysis/long_horizon_results/audit.py")
FAMILIES = ("reasoning", "evidence", "algebra", "units")
PANELS = ("panel-01", "panel-02")
ARMS = ("communication", "self_revision")
VOTERS = ("current_round", "accumulated")
ENDPOINTS = tuple((arm, voter, round_id) for arm in ARMS
                  for voter in VOTERS for round_id in range(9))
GROUP_COUNTS = (40, 64, 96, 144, 192, 284)
RECOMMENDED_GROUPS = 96
SIMULATIONS = 20000
SIMULATION_SEED = 20261130
PRACTICAL_EFFECT = .05
NORMAL = NormalDist()


def normal_power(groups, group_sd, difference, alpha=.05):
    """Known-variance, two-sided paired-group normal approximation only."""
    critical = NORMAL.inv_cdf(1 - alpha / 2)
    shift = difference * math.sqrt(groups) / group_sd
    return NORMAL.cdf(-critical - shift) + 1 - NORMAL.cdf(critical - shift)


def percentile(sorted_values, probability):
    position = (len(sorted_values) - 1) * probability
    lower, upper = math.floor(position), math.ceil(position)
    return sorted_values[lower] + (sorted_values[upper] - sorted_values[lower]) * (position - lower)


def load_archived_groups():
    plan = json.loads((ROOT / PLAN).read_text(encoding="utf-8"))
    tasks = [task for task in plan["tasks_snapshot"] if task["split"] == "confirmation"]
    by_id = {task["id"]: task for task in tasks}
    if len(tasks) != 80 or len(by_id) != 80:
        raise ValueError("Planning reference must have exactly eighty archived confirmation tasks")
    with (ROOT / CSV).open(newline="", encoding="utf-8") as source:
        rows = list(csv.DictReader(source))
    lookup = {}
    for row in rows:
        task = by_id.get(row["question_id"])
        if (task is None or row["family"] != task["family"]
                or row["group_id"] != task["group_id"] or row["split"] != "confirmation"
                or row["correct"] not in ("True", "False")):
            raise ValueError("Malformed or foreign archived planning outcome")
        key = row["question_id"], row["panel_id"], row["arm"], row["voter"], int(row["round"])
        if key in lookup:
            raise ValueError("Duplicate archived planning outcome")
        lookup[key] = int(row["correct"] == "True")
    expected = {(task["id"], panel, arm, voter, round_id) for task in tasks
                for panel in PANELS for arm, voter, round_id in ENDPOINTS}
    if set(lookup) != expected:
        raise ValueError("Archived outcomes must cover both panels, arms, voters and R0-R8")
    grouped_tasks = defaultdict(list)
    for task in tasks:
        grouped_tasks[task["family"], task["group_id"]].append(task)
    if (Counter(family for family, _ in grouped_tasks) != Counter({family: 10 for family in FAMILIES})
            or any(len(group) != 2 for group in grouped_tasks.values())):
        raise ValueError("Planning reference must retain ten two-variant groups per family")
    groups = {family: [] for family in FAMILIES}
    for (family, group_id), members in sorted(grouped_tasks.items()):
        question_ids = sorted(task["id"] for task in members)
        # The sampling unit is this entire vector, never individual variants,
        # panels, arms, rounds or voters.  Named contrasts are projections of it.
        vector = tuple(lookup[question, panel, arm, voter, round_id]
                       for question in question_ids for panel in PANELS
                       for arm, voter, round_id in ENDPOINTS)
        contrasts = {}
        for voter in VOTERS:
            contrasts[voter] = mean(lookup[question, panel, "communication", voter, 8]
                                   - lookup[question, panel, "self_revision", voter, 8]
                                   for question in question_ids for panel in PANELS)
        groups[family].append({"group_id": group_id, "question_ids": question_ids,
                               "outcome_vector": "".join(map(str, vector)),
                               "R8_paired_group_contrasts": contrasts})
    return groups, rows


def centered_resampling_errors(groups, total_groups):
    """Family-stratified whole-vector draws; primary projection for planning.

    Centering removes the old observed effect, which is never the assumed new
    effect.  The sqrt(n/(n-1)) factor makes the empirical residual population
    variance equal the usual unbiased within-family variance estimate.  One
    selected group index represents its entire 144-component outcome vector.
    """
    random_source = random.Random(SIMULATION_SEED + total_groups)
    residuals = []
    for family in FAMILIES:
        family_groups = groups[family]
        family_mean = mean(group["R8_paired_group_contrasts"]["current_round"]
                           for group in family_groups)
        correction = math.sqrt(len(family_groups) / (len(family_groups) - 1))
        residuals.append(tuple((group["R8_paired_group_contrasts"]["current_round"] - family_mean)
                               * correction for group in family_groups))
    errors = []
    for _ in range(SIMULATIONS):
        total = 0.0
        for family_residuals in residuals:
            for _ in range(total_groups // len(FAMILIES)):
                selected_group_index = random_source.randrange(len(family_residuals))
                total += family_residuals[selected_group_index]
        errors.append(total / total_groups)
    return sorted(errors)


def budget_proxy(rows, groups):
    fields = ("calls", "operational_seconds", "total_tokens")
    averages = {}
    for label, arm, round_id in (("communication_R8", "communication", 8),
                                  ("self_revision_R8", "self_revision", 8),
                                  ("shared_R0", "communication", 0)):
        costs = [json.loads(row["logical_cost"]) for row in rows
                 if row["arm"] == arm and row["voter"] == "current_round"
                 and int(row["round"]) == round_id]
        if len(costs) != 160:
            raise ValueError("Warm budget reference must cover both archived panels")
        averages[label] = {field: mean(cost[field] for cost in costs) for field in fields}
    # New physical work = C45 + S45 - shared5 + independent40.
    # Price the forty new independent requests as eight observed R0 panels.
    per_question_panel = {field: averages["communication_R8"][field]
                          + averages["self_revision_R8"][field]
                          + 7 * averages["shared_R0"][field] for field in fields}
    question_panels = groups * 2 * 3
    return {"question_panel_outcomes": question_panels,
            "physical_generation_calls": question_panels * 125,
            "observed_returned_call_proxy_hours": per_question_panel["operational_seconds"] * question_panels / 3600,
            "observed_returned_call_proxy_total_tokens": per_question_panel["total_tokens"] * question_panels,
            "per_question_panel_proxy": per_question_panel,
            "archived_mean_logical_costs": averages}


def build():
    groups, rows = load_archived_groups()
    variances = {family: variance(group["R8_paired_group_contrasts"]["current_round"]
                                 for group in groups[family]) for family in FAMILIES}
    empirical_sd = math.sqrt(mean(variances.values()))
    scenarios = []
    for count in GROUP_COUNTS:
        errors = centered_resampling_errors(groups, count)
        sensitivity = []
        for label, sd in (("archived_empirical", empirical_sd), ("inflated_0.25", .25), ("inflated_0.30", .30)):
            inflated_errors = [error * sd / empirical_sd for error in errors]
            se = sd / math.sqrt(count)
            critical = NORMAL.inv_cdf(.975) * se
            power = []
            for effect in (0, PRACTICAL_EFFECT, .10):
                probability = sum(abs(effect + error) > critical for error in inflated_errors) / SIMULATIONS
                power.append({"assumed_true_difference": effect,
                              "whole_group_resampling_normal_cutoff_rejection_probability": probability,
                              "monte_carlo_standard_error": math.sqrt(probability * (1 - probability) / SIMULATIONS),
                              "two_sided_normal_approximation_power_alpha_05": normal_power(count, sd, effect),
                              "two_sided_normal_approximation_power_alpha_025": normal_power(count, sd, effect, .025)})
            sensitivity.append({"scenario": label, "effective_group_sd": sd,
                                "variance_multiplier_from_archive": (sd / empirical_sd) ** 2,
                                "normal_95_interval_half_width": critical,
                                "centered_group_resampling_error_95_interval": [percentile(inflated_errors, .025),
                                                                               percentile(inflated_errors, .975)],
                                "effect_sensitivity": power})
        scenarios.append({"groups": count, "groups_per_family": count // 4,
                          "questions": count * 2, "fixed_panels": 3,
                          "budget_proxy": budget_proxy(rows, count), "precision_and_power": sensitivity})
    required = []
    for sd in (empirical_sd, .25, .30):
        count = 4
        while normal_power(count, sd, PRACTICAL_EFFECT) < .8:
            count += 4
        required.append({"effective_group_sd": sd, "balanced_groups_for_at_least_80_percent_normal_power_at_5pp": count,
                         "physical_generation_calls": count * 2 * 3 * 125})
    audit = json.loads((ROOT / AUDIT).read_text(encoding="utf-8"))
    return {"schema_version": 1, "planning_id": "three-arm-fixed-candidate-size-plan-v1",
            "scope": "prospective_planning_only_no_new_inference_or_new_outcomes",
            "new_model_calls": 0,
            "input_bindings": [{"path": name, "sha256": hashlib.sha256((ROOT / name).read_bytes()).hexdigest(),
                                "bytes": (ROOT / name).stat().st_size} for name in SOURCES],
            "recommended_design": {"groups": RECOMMENDED_GROUPS, "groups_per_family": 24,
                                   "variants_per_group": 2, "questions": 192, "fixed_panels": 3,
                                   "physical_generation_calls": 72000,
                                   "primary": "communication_minus_self_revision_current_round_R8",
                                   "practical_effect_magnitude": PRACTICAL_EFFECT,
                                   "rationale": "96 fresh groups balance structural-authoring feasibility and approximately five-point precision under an inflated group SD of .25; this is not an 80%-power design for a five-point difference.",
                                   "stopping": "Fixed complete sample; no outcome-based enlargement, trimming or early stopping; no new validation or round/voter selection."},
            "archived_reference": {"questions": 80, "groups": 40, "fixed_panels": list(PANELS),
                                   "observed_primary_difference": mean(group["R8_paired_group_contrasts"]["current_round"]
                                                                       for family in FAMILIES for group in groups[family]),
                                   "within_family_group_variances": variances,
                                   "effective_group_sd": empirical_sd,
                                   "variance_formula": "For equal groups per family: Var(family-macro mean) = mean(within-family group variances) / total_groups.",
                                   "vector_order": {"outer": "sorted question_ids, then panel-01/panel-02, then endpoints below",
                                                    "endpoints": [list(endpoint) for endpoint in ENDPOINTS],
                                                    "components_per_group": 144,
                                                    "encoding": "0/1 correctness; both variants, both fixed panels, arms, voters and R0-R8 remain one sampling unit"},
                                   "groups_by_family": groups,
                                   "unknown_returned_cost_accounting": audit["cost_accounting"]},
            "planning_method": {"draws_per_group_count": SIMULATIONS, "seed_plus_group_count": SIMULATION_SEED,
                                "resampling": "Sample whole archived group vectors with replacement within each family; use equal fresh group counts per family. Project the current-R8 C-S contrast only after keeping all vector components together.",
                                "simulation": "Center each family's archived contrast, correct empirical residual variance by n/(n-1), and inflate all group residuals to the scenario SD. Add stipulated effects 0, .05 or .10; compare with the two-sided known-variance normal cutoff. No fitted or simulated independent-arm correctness is invented.",
                                "third_panel": "No independence assumption or precision credit for the added third fixed panel; use the observed two-panel group scale unchanged, then inflate it in sensitivity scenarios.",
                                "alpha": .05, "multiplicity_sensitivity_alpha": .025,
                                "normal_cutoff_scope": "Planning approximation, not a guarantee of the future percentile-bootstrap test's coverage or power.",
                                "maximum_monte_carlo_standard_error": math.sqrt(.25 / SIMULATIONS)},
            "scenarios": scenarios, "five_point_80_percent_power_normal_sensitivity": required,
            "limitations": [
                "The old forty groups and two fixed panels are planning evidence only; no archived outcome enters the new estimator.",
                "Only ten observed groups per family support the empirical residual shape; zero observed variance in one family must not be interpreted as certainty. Inflated SD scenarios address uncertainty illustratively, not exhaustively.",
                "Neither the third panel nor the independent arm has outcome evidence at the proposed design. Their variance and power are unknown; these projections concern C-S only and make no joint-superiority power claim.",
                "Shifted and inflated continuous contrast residuals are sensitivity calculations, not synthetic binary model responses or a validated generative model.",
                "A five-point practical difference is not an equivalence margin. Failure to reject zero would not establish practical equivalence; narrower intervals and any equivalence procedure require a separate prospective specification.",
                "At 96 groups the .25/.30 SD scenarios have approximately five/six-point 95% half-widths and inadequate 80% power for five-point effects. Ten-point effects are more detectable under those assumptions.",
                "Group bootstrap inference remains conditional on the three declared panels; numerical variants and fixed panels do not multiply the number of independent structural groups.",
                "Warm cost is an illustrative serial operational-work proxy. New independent requests are priced at archived R0 cost; output lengths, model loading, failures, system changes and scorer overhead can alter it. It is not parallel deployment latency.",
                "The archived aborted shared-initial request has unknown absolute time/tokens. Its missing cost is not recovered by these returned-call projections; future warmup and incident costs must be recorded separately.",
                "Author fresh structural groups and independently audit their references before inference. Do not choose group count or remove questions using new correctness, agreement, eligibility or arm rankings."]}


def markdown_report(report):
    selected = next(row for row in report["scenarios"] if row["groups"] == RECOMMENDED_GROUPS)
    lines = ["# Three-arm fixed-candidate sample-size plan", "",
             "Planning only: zero new model calls; all inputs are archived or this planning script.", "",
             "Fix **96 fresh structural groups**, 24 in each of four families, with two numerical variants per group and three fixed panels. This gives **192 questions, 576 question-panel outcomes per endpoint and 72,000 physical generation calls**. All are confirmation questions; no new validation, round selection or outcome-based stopping is planned.", "",
             "The practical effect magnitude is **5 percentage points**. The choice prioritizes clustered precision and feasible authoring of fresh structures; it does **not** promise 80% power for that difference. A nonsignificant result would not establish equivalence.", "",
             "The archived current-R8 communication-minus-self comparison has effective within-family group SD "
             f"{report['archived_reference']['effective_group_sd']:.4f}. Resampling retains each entire group vector: both variants, both old fixed panels, arms, voters and R0–R8. Family-centered contrast residuals remove the archived effect, and variance-inflated scenarios use SD .25 and .30. The third panel receives no assumed variance-reduction credit. No independent-arm response distribution is invented.", "",
             "| Assumed group SD | 95% normal half-width at 96 groups | 5pp normal power | 5pp resampling power | 10pp normal power |", "|---|---:|---:|---:|---:|"]
    for sensitivity in selected["precision_and_power"]:
        five = next(row for row in sensitivity["effect_sensitivity"] if row["assumed_true_difference"] == .05)
        ten = next(row for row in sensitivity["effect_sensitivity"] if row["assumed_true_difference"] == .10)
        lines.append(f"| {sensitivity['effective_group_sd']:.4f} | ±{100*sensitivity['normal_95_interval_half_width']:.2f}pp | {100*five['two_sided_normal_approximation_power_alpha_05']:.1f}% | {100*five['whole_group_resampling_normal_cutoff_rejection_probability']:.1f}% | {100*ten['two_sided_normal_approximation_power_alpha_05']:.1f}% |")
    lines += ["", "Power uses a two-sided .05 known-variance normal cutoff. Resampling uses 20,000 family-stratified whole-group draws per group count, with maximum Monte Carlo standard error 0.36 percentage points. These are planning sensitivities rather than power or coverage guarantees for future percentile-bootstrap intervals. The JSON also includes .025-alpha sensitivity, null rejection rates, centered empirical error intervals and all retained archived group vectors.", "",
              "| Fresh groups | Questions | Calls, 3 fixed panels | SD .25 half-width | SD .30 half-width | Warm returned-call proxy |", "|---:|---:|---:|---:|---:|---:|"]
    for scenario in report["scenarios"]:
        widths = {row["scenario"]: row["normal_95_interval_half_width"] for row in scenario["precision_and_power"]}
        lines.append(f"| {scenario['groups']} | {scenario['questions']} | {scenario['budget_proxy']['physical_generation_calls']:,} | ±{100*widths['inflated_0.25']:.2f}pp | ±{100*widths['inflated_0.30']:.2f}pp | {scenario['budget_proxy']['observed_returned_call_proxy_hours']:.1f} hours |")
    lines += ["", "At SD .25/.30, reaching at least 80% normal-approximation power for a 5pp difference would require respectively "
              + "/".join(str(row["balanced_groups_for_at_least_80_percent_normal_power_at_5pp"]) for row in report["five_point_80_percent_power_normal_sensitivity"][1:])
              + " balanced groups. The 144-group alternative improves precision but costs 108,000 calls and still falls short of 80% power at both inflated SDs.", "",
              "Warm cost uses archived mean C45 + S45 − shared5 + independent40. Forty independent requests are priced as eight archived R0 panels. This estimates serial operational work, with no claim about deployment latency or unknown incident costs. The archived aborted shared R0 request has unknown time/tokens, so the projection uses returned calls only.", "",
              "The independent-arm contrasts have no empirical variance estimate here. No joint-superiority power claim follows. All three new fixed panels remain part of each sampled group; results condition on these panels. Fresh structures can have greater variance or shared primitives, so empirical planning can be optimistic.", "",
              "Reproduce from the repository root with `python -m analysis.three_arm_design.size_plan --check`. This check reads sources and compares both artifacts without writing files or making model calls. Full source SHA-256 bindings and limitations are recorded in `size_plan.json`.", ""]
    return "\n".join(lines).encode("utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    report = build()
    artifacts = {OUTPUT: (json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8"),
                 REPORT: markdown_report(report)}
    if args.check:
        for path, data in artifacts.items():
            if not path.exists() or path.read_bytes() != data:
                raise SystemExit(f"Planning artifact differs: {path}")
        print("PASS: three-arm precision/power plan reproduces; zero model calls, no files written.")
    else:
        for path, data in artifacts.items():
            path.write_bytes(data)
        print("Wrote three-arm size_plan.json and size_plan.md; zero model calls.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
