"""Evaluate the exploratory strategy-and-depth objective from audited results.

Run `python -m analysis.three_arm_results.optimize` from the repository root.
Use `--check` to reproduce the numeric output and check the saved figure hashes.
"""

import argparse
from dataclasses import dataclass
from fractions import Fraction
import hashlib
from itertools import combinations
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
RESULT = ROOT / "results/three-arm-study/failure-aware-v3/summary.json"
PUBLISHED_SUMMARY = Path(__file__).with_name("saved") / "summary.json"
AUDIT = ROOT / "analysis/three_arm_completion/audit.json"
OUTPUT = Path(__file__).with_name("optimization.json")
FIGURE_DIR = OUTPUT.parent / "figures"
FIGURES = [FIGURE_DIR / f"mixed_cost_optima.{ext}" for ext in ("png", "svg")]
VOTERS = ("current_round", "accumulated")
ARMS = ("communication", "self_revision", "independent")
WEIGHTS = tuple(Fraction(n, 4) for n in range(5))
PENALTIES = tuple(Fraction(v) for v in ("0", ".001", ".002", ".003", ".005", ".01", ".02", ".03", ".04", ".05"))


@dataclass(frozen=True)
class Policy:
    arm: str
    round: int
    correct: int
    outcomes: int
    tokens: Fraction
    warm_seconds: Fraction
    relative_tokens: Fraction
    relative_warm_seconds: Fraction

    @property
    def loss(self):
        return 1 - Fraction(self.correct, self.outcomes)

    def cost(self, omega):
        return omega * self.relative_tokens + (1 - omega) * self.relative_warm_seconds


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def policy_label(policy):
    prefixes = dict(zip(ARMS, ("C", "S", "I"), strict=True))
    return "R0" if policy.round == 0 else f"{prefixes[policy.arm]} R{policy.round}"


def policies_for(summary, voter):
    rows = [row for row in summary["comparisons"] if row["voter"] == voter]
    expected = {(arm, round_) for arm in ARMS for round_ in range(9)}
    if len(rows) != len(expected) or {(r["arm"], r["round"]) for r in rows} != expected:
        raise ValueError("Incomplete strategy and depth coverage")
    outcomes = summary["question_panel_outcomes"]
    baseline = [r for r in rows if r["round"] == 0]
    initial = baseline[0]
    initial_cost = initial["logical_cost"]
    if any(r["logical_cost"] != initial_cost or r["correct_question_panel_outcomes"] != initial["correct_question_panel_outcomes"]
           for r in baseline):
        raise ValueError("The shared initialization differs across strategies")

    def policy(row):
        if row["question_panel_outcomes"] != outcomes:
            raise ValueError("The outcome denominator differs across policies")
        tokens = Fraction(row["logical_cost"]["total_tokens"])
        warm = Fraction(row["logical_cost"]["operational_seconds"])
        return Policy("shared" if row["round"] == 0 else row["arm"], row["round"],
                      row["correct_question_panel_outcomes"], outcomes, tokens / outcomes, warm / outcomes,
                      tokens / initial_cost["total_tokens"] - 1,
                      warm / initial_cost["operational_seconds"] - 1)

    return [policy(initial), *(policy(row) for row in rows if row["round"] > 0)]


def argmin(policies, omega, delta):
    values = [(policy.loss + delta * policy.cost(omega), policy_label(policy)) for policy in policies]
    minimum = min(value for value, _ in values)
    return sorted(label for value, label in values if value == minimum)


def optimal_ranges(policies, omega):
    """Intersect a policy's pairwise optimality inequalities on delta >= 0."""
    costs = {policy: policy.cost(omega) for policy in policies}
    ranges = []
    for policy in policies:
        lower, upper = Fraction(0), None
        for other in policies:
            slope = costs[policy] - costs[other]
            loss_gap = other.loss - policy.loss
            if slope == 0:
                if loss_gap < 0:
                    break
                continue
            threshold = loss_gap / slope
            if slope > 0:
                upper = threshold if upper is None else min(upper, threshold)
            else:
                lower = max(lower, threshold)
        else:
            if upper is None or lower <= upper:
                ranges.append((lower, upper, policy_label(policy)))
    return sorted(ranges, key=lambda row: (row[0], row[1] is None, row[1] or Fraction(0), row[2]))


def verify_ranges(policies, omega, ranges):
    # Every possible change in an argmin occurs at one of these intersections.
    crossings = {Fraction(0)}
    for left, right in combinations(policies, 2):
        slope = left.cost(omega) - right.cost(omega)
        if slope:
            crossing = (right.loss - left.loss) / slope
            if crossing > 0:
                crossings.add(crossing)
    boundaries = sorted(crossings | {edge for lo, hi, _ in ranges for edge in (lo, hi) if edge is not None})
    interior = [(lo + hi) / 2 for lo, hi in zip(boundaries, boundaries[1:])]
    check_points = {*boundaries, *interior, boundaries[-1] + 1, *PENALTIES}
    for delta in check_points:
        predicted = sorted(label for lo, hi, label in ranges if lo <= delta and (hi is None or delta <= hi))
        if predicted != argmin(policies, omega, delta):
            raise ValueError(f"Lower-envelope check failed at omega={omega}, delta={delta}")
    return len(check_points)


def pareto(policies):
    values = {p: (p.loss, p.relative_tokens, p.relative_warm_seconds) for p in policies}
    return sorted(policy_label(p) for p, a in values.items() if not any(
        all(x <= y for x, y in zip(b, a)) and b != a for b in values.values()))


def self_revision_dominators(policies):
    return {policy_label(c): [policy_label(s) for s in policies if s.arm == "self_revision"
                             and s.loss <= c.loss and s.tokens < c.tokens and s.warm_seconds < c.warm_seconds]
            for c in policies if c.arm == "communication"}


def number(value):
    return None if value is None else {"value": float(value), "fraction": str(value)}


def analyze():
    audited = json.loads(AUDIT.read_text(encoding="utf-8"))
    source = RESULT if RESULT.is_file() else PUBLISHED_SUMMARY
    source_hash = sha256(source)
    if (audited["output_sha256"]["summary.json"] != source_hash or audited["status"] != "complete"
            or not audited["aggregate_reproduced"]):
        raise ValueError("The input summary does not match the completed audit")
    summary = json.loads(source.read_text(encoding="utf-8"), parse_float=Fraction)
    out = {
        "schema_version": 1,
        "analysis_status": "exploratory retrospective optimization of completed confirmation trajectories",
        "source": RESULT.relative_to(ROOT).as_posix(),
        "source_sha256": source_hash,
        "completion_audit": AUDIT.relative_to(ROOT).as_posix(),
        "model_calls": 0,
        "loss": "1 - exact_correct_collective_count / 576, with abstentions counted as incorrect",
        "normalized_cost": "(policy cumulative cost - same-voter shared R0 cost) / same-voter shared R0 cost",
        "mixed_cost": "omega * normalized_returned_tokens + (1-omega) * normalized_warm_service_seconds",
        "objective": "loss + delta * mixed_cost",
        "delta_units": "fractional accuracy penalty per one unit of mixed normalized incremental cost",
        "tie_rule": "All minimizers retained. The closed finite endpoints of overlapping penalty intervals are ties. The common R0 is represented once.",
        "numeric_basis": "Exact rational arithmetic on integer correct counts, recorded token totals and the decimal representation of saved warm timings",
        "warm_time_scope": "Serialized measured returned service work through the selected voter. Preloads, resets, auditing, journaling, and pauses are outside the policy timing.",
        "cost_limitation": "All eight historical failed requests were in independent sampling. Its measured returned costs omit unknown failed work, so any joint minimizer involving it is conditional on that accounting.",
        "omega_values": [number(w) for w in WEIGHTS],
        "illustrative_delta_values": [number(d) for d in PENALTIES],
        "voters": {},
    }
    for voter in VOTERS:
        policies = policies_for(summary, voter)
        base = policies[0]
        record = {
            "baseline_tokens_per_question_panel": number(base.tokens),
            "baseline_warm_seconds_per_question_panel": number(base.warm_seconds),
            "pareto_policies_loss_tokens_warm_time": pareto(policies),
            "communication_dominated_by_self_revision_for_all_positive_penalties": self_revision_dominators(policies),
            "policies": {policy_label(p): {
                "arm": p.arm, "round": p.round, "correct": p.correct, "outcomes": p.outcomes,
                "loss": number(p.loss), "returned_tokens_per_question_panel": number(p.tokens),
                "warm_seconds_per_question_panel": number(p.warm_seconds),
                "normalized_incremental_tokens": number(p.relative_tokens),
                "normalized_incremental_warm_time": number(p.relative_warm_seconds),
            } for p in policies},
            "scopes": {},
        }
        for scope, eligible in (("communication_only", [p for p in policies if p.arm in {"shared", "communication"}]),
                                ("joint", policies)):
            rows = []
            for omega in WEIGHTS:
                ranges = optimal_ranges(eligible, omega)
                rows.append({
                    "omega": number(omega),
                    "closed_optimal_intervals": [{"policy": label, "delta_min": number(lo), "delta_max": number(hi)}
                                                 for lo, hi, label in ranges],
                    "illustrative_minimizers": [{"delta": number(d), "policies": argmin(eligible, omega, d)} for d in PENALTIES],
                    "direct_argmin_checks": verify_ranges(eligible, omega, ranges),
                })
            record["scopes"][scope] = rows
        out["voters"][voter] = record
    return out


def render(result):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch
    from matplotlib.ticker import FuncFormatter

    FIGURE_DIR.mkdir(parents=True, exist_ok=True)
    colors = {"C": "#2463A8", "S": "#B35E0A", "I": "#27815F", "R": "#DDE2E9"}
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "svg.hashsalt": "three-arm-mixed-cost-v1"})
    fig, axes = plt.subplots(2, 2, figsize=(12.2, 7), sharex=True, sharey=True)
    xmin, xmax = .1, 5.5
    for row, voter in enumerate(VOTERS):
        for col, scope in enumerate(("communication_only", "joint")):
            ax = axes[row][col]
            for y, weight in enumerate(result["voters"][voter]["scopes"][scope]):
                for region in weight["closed_optimal_intervals"]:
                    left = max(xmin, 100 * region["delta_min"]["value"])
                    end = region["delta_max"]
                    right = xmax if end is None else min(xmax, 100 * end["value"])
                    if right <= left:
                        continue
                    label = region["policy"]
                    first = label[0]
                    ax.barh(y, right - left, left=left, color=colors[first], height=.76,
                            edgecolor="white", linewidth=.6)
                    if right/left >= 1.15:
                        text = label if right / left >= 1.25 else label.split()[-1]
                        ax.text((left * right)**.5, y, text, ha="center", va="center",
                                color="#253041" if first == "R" else "white", fontsize=8.5)
            voter_name = "Current five" if voter == "current_round" else "Accumulated candidates"
            scope_name = "communication only" if scope == "communication_only" else "all three strategies"
            ax.set(title=f"{voter_name} · {scope_name}", xscale="log", xlim=(xmin, xmax))
            ax.set_yticks(range(5), ["0 (time)", "0.25", "0.50", "0.75", "1 (tokens)"])
            ax.set_xticks((.1, .2, .5, 1, 2, 5))
            ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x:g}"))
            ax.tick_params(axis="x", which="minor", bottom=False)
            ax.spines[["top", "right", "left"]].set_visible(False)
            ax.tick_params(axis="y", length=0)
    axes[0][0].set_ylabel("Token weight, ω")
    axes[1][0].set_ylabel("Token weight, ω")
    fig.suptitle("Accuracy–cost optima on the completed trajectories", fontsize=17, y=.99)
    names = ("Communication", "Self-revision", "Independent", "Shared R0")
    fig.legend([Patch(facecolor=color) for color in colors.values()], names, ncol=4,
               loc="upper center", bbox_to_anchor=(.5, .935), frameon=False)
    fig.supxlabel("Penalty δ (percentage points per unit of normalized additional cost)", y=.091)
    fig.text(.5, .032, "Exploratory optima from measured returned costs. Exact ties and very narrow intervals are listed in the analysis.\n"
             "The logarithmic axis begins at 0.1 percentage points. Independent sampling excludes eight unreturned attempts.",
             ha="center", fontsize=9)
    fig.subplots_adjust(left=.11, right=.98, top=.84, bottom=.17, hspace=.42, wspace=.14)
    for path in FIGURES:
        fig.savefig(path, dpi=180, facecolor="white", metadata={"Date": None} if path.suffix == ".svg" else None)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="reproduce analysis without rewriting outputs")
    args = parser.parse_args()
    result = analyze()
    if not args.check:
        render(result)
    result["figures"] = [{"path": path.relative_to(ROOT).as_posix(), "sha256": sha256(path)} for path in FIGURES]
    data = (json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode("utf-8")
    if args.check:
        if data != OUTPUT.read_bytes():
            raise ValueError("Saved optimization or figure bindings differ from reproduction")
        print("Completed-results hash, optimization, direct argmin checks and figure hashes verified.")
    else:
        OUTPUT.write_bytes(data)
        print(f"Wrote {OUTPUT.relative_to(ROOT)} and {len(FIGURES)} figure formats.")


if __name__ == "__main__":
    main()
