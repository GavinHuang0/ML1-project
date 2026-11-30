"""Prospective sample-size sensitivity using saved development evidence only.

This is a planning approximation, not an inference result or a power guarantee.
No model calls or holdout outcomes are used. --check reproduces the JSON bytes.
"""

import argparse
from collections import defaultdict
from datetime import datetime
import hashlib
import json
import math
from pathlib import Path
from statistics import NormalDist, mean, variance

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = Path(__file__).with_name("size_plan.json")
INPUTS = ("results/token-budget-replication/windows-v1/replication-summary.json",
          "results/token-budget-replication/windows-v1/replication-manifest.json")
FAMILIES = ("reasoning", "evidence", "algebra", "units")
SIZES = ((20, 2, 2), (40, 2, 2), (64, 2, 2), (40, 1, 2), (80, 1, 2))
TARGET_DIFFERENCE = .10


def power(groups, effective_group_sd, difference=.10, alpha=.05):
    """Known-variance two-sided normal approximation to a paired cluster mean."""
    normal = NormalDist()
    critical = normal.inv_cdf(1 - alpha / 2)
    shift = difference * math.sqrt(groups) / effective_group_sd
    return normal.cdf(-critical - shift) + 1 - normal.cdf(critical - shift)


def build():
    summary = json.loads((ROOT / INPUTS[0]).read_text(encoding="utf-8"))
    manifest = json.loads((ROOT / INPUTS[1]).read_text(encoding="utf-8"))
    grouped = defaultdict(dict)
    for row in summary["per_question"]:
        if row["panel_id"] in ("panel-02", "panel-03") and row["endpoint"] == "budget_pool":
            grouped[row["panel_id"], row["question_id"]][row["arm"]] = row
    contrasts = {}
    for other in ("communication", "independent"):
        effects = defaultdict(list)
        raw = []
        for answers in grouped.values():
            row = answers[other]
            difference = int(answers["self_revision"]["correct"]) - int(row["correct"])
            raw.append(difference)
            effects[row["family"], row["group_id"]].append(difference)
        by_family = defaultdict(list)
        for (family, group_id), values in effects.items():
            by_family[family].append({"group_id": group_id, "mean_difference": mean(values),
                                      "question_panel_outcomes": len(values)})
        variances = {family: variance(row["mean_difference"] for row in by_family[family])
                     for family in FAMILIES}
        # Equal family weights, equal future groups per family:
        # Var(overall mean) = mean(within-family group variances) / G.
        effective_sd = math.sqrt(mean(variances.values()))
        contrasts["self_revision_minus_" + other] = {
            "pilot_mean_question_panel_difference": mean(raw),
            "pilot_discordant_fraction": sum(value != 0 for value in raw) / len(raw),
            "pilot_group_means_by_family": dict(by_family),
            "within_family_group_variances": variances,
            "effective_group_sd_balanced_future_family_allocation": effective_sd,
            "limitations": ["Only three observed groups per family; variance estimates are unstable.",
                            "Observed groups have one or two numerical variants, not a uniform group size.",
                            "Future new structures may have different effect heterogeneity or difficulty.",
                            "Changing variants or panels changes variance; empirical-SD rows assume the same two-variant/two-panel scale."],
        }
    elapsed = (datetime.fromisoformat(manifest["finished_at"]) - datetime.fromisoformat(manifest["started_at"])).total_seconds()
    qp_rate = 40
    scenarios = []
    for groups, variants, panels in SIZES:
        q = groups * variants
        scenario = {"groups": groups, "groups_per_family": groups // 4, "variants_per_group": variants,
                    "questions": q, "seed_panels": panels, "question_panel_outcomes": q * panels,
                    "structural_independent_units": groups,
                    "planning_tokens_at_observed_rate": summary["new_physical_generation_cost"]["total_tokens"] * q * panels / qp_rate,
                    "planning_elapsed_seconds_at_observed_rate": elapsed * q * panels / qp_rate}
        if variants == 2 and panels == 2:
            scenario["conditional_pilot_variance_normal_approximation"] = {
                name: {"two_sided_alpha_05_power_for_10_point_effect": power(groups, value["effective_group_sd_balanced_future_family_allocation"]),
                       "approx_95_half_width": NormalDist().inv_cdf(.975) * value["effective_group_sd_balanced_future_family_allocation"] / math.sqrt(groups),
                       "two_sided_alpha_025_power_for_10_point_effect": power(groups, value["effective_group_sd_balanced_future_family_allocation"], alpha=.025)}
                for name, value in contrasts.items()}
        # Illustrative exchangeable correlation sensitivity for paired outcomes
        # D in {-1,0,1}. This is not an estimated or validated correlation model.
        scenario["assumed_paired_outcome_sensitivity"] = []
        for discordance in (.15, .20, .30):
            for rho in (.10, .30, .50):
                m = variants * panels
                group_variance = (discordance - TARGET_DIFFERENCE ** 2) * (rho + (1 - rho) / m)
                scenario["assumed_paired_outcome_sensitivity"].append({
                    "discordant_fraction_assumed": discordance,
                    "within_group_across_variants_and_seeds_correlation_assumed": rho,
                    "effective_group_sd_assumed": math.sqrt(group_variance),
                    "two_sided_alpha_05_power_for_10_point_effect": power(groups, math.sqrt(group_variance)),
                    "approx_95_half_width": NormalDist().inv_cdf(.975) * math.sqrt(group_variance / groups)})
        scenarios.append(scenario)
    return {
        "schema_version": 1, "planning_id": "fresh-structure-confirmation-size-sensitivity-v1",
        "scope": "prospective_design_no_model_inference_no_new_holdout_outcomes",
        "input_bindings": [{"path": name, "sha256": hashlib.sha256((ROOT / name).read_bytes()).hexdigest(),
                            "bytes": (ROOT / name).stat().st_size} for name in INPUTS],
        "target_accuracy_difference": TARGET_DIFFERENCE,
        "method": "two_sided_normal_approximation_known_paired_group_variance_sensitivity_not_a_cluster_bootstrap_power_guarantee",
        "pilot_contrasts": contrasts, "scenarios": scenarios,
        "recommended_practical_design": {"questions": 80, "groups": 40, "groups_per_family": 10,
            "variants_per_group": 2, "seed_panels": 2,
            "primary_contrast": "self_revision_minus_communication_at_common_token_budget_accumulated_pool",
            "key_secondary_contrast": "self_revision_minus_independent_at_same_endpoint",
            "secondary_claim_gate": "interpret superiority to independent only after the primary self-minus-communication interval is strictly positive; require both nominal95-percent intervals strictly positive for a joint better-than-both claim",
            "secondary_policy_interaction": "prespecified_latest_complete_panel_and_first_new_panel_no_extra_model_calls",
            "reason": "More fresh structural groups improve generalization evidence; 40 groups are a practical overnight-scale compromise, not proof of power against both controls.",
            "primary_variance_conditional_power": power(40, contrasts['self_revision_minus_communication']['effective_group_sd_balanced_future_family_allocation']),
            "secondary_variance_conditional_power": power(40, contrasts['self_revision_minus_independent']['effective_group_sd_balanced_future_family_allocation'])},
        "analysis_recommendation": [
            "Declare one primary contrast aligned with the original peer-access question: self minus communication, two-sided interval/test.",
            "Report self minus fresh as key secondary estimation; gate a superiority interpretation on a strictly positive primary interval. Require both nominal95-percent lower bounds positive for a better-than-both statement; these bootstrap bounds are not a guaranteed seed-population significance test.",
            "Do not choose the final N or stop according to any new question correctness, eligibility, agreement, or arm ranking.",
            "Use all new questions and declared panels regardless of outcome; old data are planning/reference only.",
            "Primary pooling and latest-panel-only comparison must remain separate; keep the same models, calculator, scorer, allocation and runtime."],
        "limitations": [
            "This planning calculation does not certify 80% power, especially under new structures or two confirmatory comparisons.",
            "Two seed panels measure limited stochastic stability; groups remain the generalization units.",
            "Old favorable effect estimates and variances can be optimistic after inspected development choices.",
            "The selected bank's strict-dependency sensitivity has36 groups/72 questions, plus4 close-transfer groups/8 questions in the all80 primary; quoted40-group planning approximations apply to the full primary, not automatically the smaller sensitivity stratum.",
            "Token/time projections assume the saved pilot rate; new prompt lengths and failures can increase cost.",
            "No formal optimal sample size is claimed; larger 64-group design improves conditional power but requires about 1.6 times the practical design's resources."],
        "new_model_calls": 0,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    data = (json.dumps(build(), indent=2, sort_keys=True, allow_nan=False) + "\n").encode()
    if args.check:
        if not OUTPUT.exists() or OUTPUT.read_bytes() != data:
            raise SystemExit("Planning artifact differs")
        print("PASS: sample-size sensitivity reproduces with zero model calls")
    else:
        OUTPUT.write_bytes(data)
        print(str(OUTPUT))


if __name__ == "__main__":
    main()
