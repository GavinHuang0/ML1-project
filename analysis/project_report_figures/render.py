"""Render report figures from archived summaries without running the model.

Run from the repository root: python -m analysis.project_report_figures.render
Use --check to verify sources, extracted numbers and artifact hashes without
importing plotting dependencies or rewriting any files.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import platform
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs/assets/project_report"
SOURCES = {
    "original": "archive/2026-11-19-full-study-v2/results/full-experiment/study-v2/phases/test/summary.json",
    "fresh": "archive/2026-11-23-fresh-structure-results-v1/results/fresh-structure-study/windows-unicode-v2/study-summary.json",
    "long": "archive/2026-11-23-long-horizon-results-v1/results/long-horizon-study/windows-v1/summary.json",
    "exact_audit": "analysis/long_horizon_results/audit.json",
}
CODE = [
    "analysis/project_report_figures/render.py",
    "analysis/project_report_figures/requirements.txt",
]
FIGURES = (
    "round_trajectories",
    "endpoint_contrasts",
    "token_budget_resources",
    "warm_accuracy_time",
    "outcome_composition",
)
ARMS = ("communication", "self_revision")
ALL_ARMS = (*ARMS, "independent")
VOTERS = ("current_round", "accumulated")
LABELS = {
    "communication": "Communication",
    "self_revision": "Self-revision",
    "independent": "Independent",
}
COLORS = {"communication": "#2463A8", "self_revision": "#D97706", "independent": "#27815F"}
MARKERS = {"communication": "o", "self_revision": "s", "independent": "^"}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, data: object) -> None:
    path.write_bytes((json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8"))


def one(rows: list, **keys: object) -> dict:
    matches = [row for row in rows if all(row.get(k) == v for k, v in keys.items())]
    if len(matches) != 1:
        raise ValueError(f"Expected one row for {keys}, found {len(matches)}")
    return matches[0]


def require(test: bool, message: str) -> None:
    if not test:
        raise ValueError(message)


def metric_points(metric: dict, reverse: bool = False) -> dict:
    estimate = metric["estimate"]
    low, high = metric["interval_95"]
    if reverse:
        estimate, low, high = -estimate, -high, -low
    return {"estimate": estimate * 100, "interval_95": [low * 100, high * 100]}


def extract_data() -> dict:
    source = {key: json.loads((ROOT / path).read_text(encoding="utf-8")) for key, path in SOURCES.items()}
    original, fresh, long, audit = (source[key] for key in ("original", "fresh", "long", "exact_audit"))
    require(original["primary_round"] == 0, "Original primary was not shared R0")
    require(long["primary_contrast"]["round"] == 8, "Unexpected long-study primary round")
    require(long["primary_contrast"]["voter"] == "current_round", "Unexpected primary voter")

    curves = []
    for voter in VOTERS:
        for arm in ARMS:
            for round_index in range(9):
                row = one(long["comparisons"], voter=voter, arm=arm, round=round_index)
                n, correct, abstained = (row[k] for k in ("question_panel_outcomes", "correct_question_panel_outcomes", "abstentions"))
                require(n == 160, "Unexpected long-study outcome denominator")
                require(0 <= correct <= n - abstained <= n, "Invalid outcome composition")
                require(math.isclose(row["family_balanced_accuracy"], correct / n, abs_tol=1e-12), "Counts and balanced accuracy disagree")
                curves.append({
                    "arm": arm, "voter": voter, "round": round_index,
                    "outcomes": n, "correct": correct, "wrong": n - correct - abstained,
                    "abstained": abstained, "accuracy_percent": 100 * correct / n,
                    "operational_seconds_per_question_panel": row["mean_cost_per_question_panel"]["operational_seconds"],
                    "logical_total_tokens": row["logical_cost"]["total_tokens"],
                })
    for voter in VOTERS:
        c0 = one(curves, voter=voter, arm="communication", round=0)
        s0 = one(curves, voter=voter, arm="self_revision", round=0)
        require(c0["correct"] == s0["correct"], "Shared initialization differs")

    contrasts = []
    for round_index in (1, 2, 3):
        row = one(original["cross_arm_comparisons"], round=round_index, contrast="communication_minus_self_revision")
        contrasts.append({
            "design": "original", "label": f"R{round_index}, current vote", "role": "secondary",
            **metric_points(row["metrics"]["family_balanced_accuracy_difference"]),
        })
    fresh_contrast = one(fresh["primary"]["paired_comparisons"], contrast="self_revision_minus_communication", endpoint="budget_pool")
    contrasts.append({
        "design": "fresh", "label": "Common allowance, accumulated vote", "role": "primary",
        "source_direction_reversed": True,
        **metric_points(fresh_contrast["metrics"]["family_balanced_accuracy_difference"], reverse=True),
    })
    for voter in VOTERS:
        exact = one(audit["R8_exact_endpoint_verification"], round=8, voter=voter)
        saved = one(long["paired_contrasts"], round=8, voter=voter, contrast="communication_minus_self_revision")
        m = exact["exact_count_bootstrap_metric"]
        for a, b in zip([m["estimate"], *m["interval_95"]], [saved["metric"]["estimate"], *saved["metric"]["interval_95"]]):
            require(math.isclose(a, b, abs_tol=1e-12), "Exact audit and saved endpoint disagree")
        c = one(curves, voter=voter, arm="communication", round=8)
        s = one(curves, voter=voter, arm="self_revision", round=8)
        require(math.isclose(m["estimate"], (c["correct"] - s["correct"]) / c["outcomes"], abs_tol=1e-12), "Paired estimate disagrees with counts")
        contrasts.append({
            "design": "long", "label": "R8, current vote" if voter == "current_round" else "R8, accumulated vote",
            "role": "primary" if voter == "current_round" else "secondary", "voter": voter,
            "interval_source": "exact_count_audit", **metric_points(m),
        })

    resources = []
    for arm in ALL_ARMS:
        row = one(fresh["primary"]["comparisons"], arm=arm, endpoint="budget_pool")
        resources.append({
            "arm": arm, **row["additional_cost"],
            "correct": row["correct_question_panel_outcomes"], "outcomes": row["question_panel_outcomes"],
        })
    return {
        "schema_version": 1, "model_calls": 0,
        "accuracy_definition": "Family-balanced collective accuracy; abstentions count as incorrect. Balanced banks make it equal to correct/outcomes here.",
        "long_study": {
            "confirmation_questions": long["questions_per_panel"], "groups": long["structural_groups"],
            "panels": long["panel_ids"], "bootstrap": long["bootstrap"], "curves": curves,
            "timing_scope": "Saved serial warm operational work, not parallel deployment latency; absolute totals omit an unknown aborted shared-initialization cost.",
        },
        "contrasts": contrasts,
        "contrast_scope": "Communication minus self-revision, percentage points; separate experimental banks and resource policies, no pooled effect.",
        "original_primary": {"round": original["primary_round"], "description": "Shared initialization, no communication effect identified"},
        "fresh_resources": resources,
        "fresh_shared_initialization": fresh["initial_generation_cost"],
        "fresh_resource_scope": "Additional work after shared initialization; cold request times include model loading. Approximate, not exact token matching.",
    }


def verify(data: dict) -> None:
    manifest = json.loads((OUT / "manifest.json").read_text(encoding="utf-8"))
    inputs = {*SOURCES.values(), *CODE}
    require(set(manifest["input_sha256"]) == inputs, "Manifest input inventory changed")
    for name, digest in manifest["input_sha256"].items():
        require(sha256(ROOT / name) == digest, f"Input hash mismatch: {name}")
    expected_outputs = {"figure_data.json", *(f"{name}.{ext}" for name in FIGURES for ext in ("png", "svg"))}
    require(set(manifest["output_sha256"]) == expected_outputs, "Manifest output inventory changed")
    for name, digest in manifest["output_sha256"].items():
        require(sha256(OUT / name) == digest, f"Output hash mismatch: {name}")
    require(json.loads((OUT / "figure_data.json").read_text(encoding="utf-8")) == data, "Extracted figure data differs from saved artifacts")
    require(manifest["model_calls"] == 0, "Unexpected inference provenance")
    print(f"Verified {len(inputs)} inputs, {len(expected_outputs)} outputs and all extracted figure data; no files changed.")


def plot(data: dict) -> None:
    # Optional isolated install keeps the frozen experiment environments intact.
    local_packages = ROOT / ".venv/report_plot_packages"
    if local_packages.is_dir():
        sys.path.insert(0, str(local_packages))
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        import numpy as np
        from matplotlib.lines import Line2D
        from matplotlib.ticker import PercentFormatter
    except ImportError as error:
        raise SystemExit("Plotting requires the optional dependencies in analysis/project_report_figures/requirements.txt; see its README.") from error

    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 10,
        "axes.titlesize": 12, "axes.labelsize": 10, "axes.titleweight": "bold",
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.edgecolor": "#A9A9A9", "axes.labelcolor": "#252525",
        "text.color": "#252525", "xtick.color": "#444444", "ytick.color": "#444444",
        "figure.facecolor": "white", "axes.facecolor": "white",
        "svg.fonttype": "none", "svg.hashsalt": "ml1-project-report-v1",
    })
    OUT.mkdir(parents=True, exist_ok=True)

    def save(fig, name):
        fig.savefig(OUT / f"{name}.png", dpi=200, facecolor="white")
        svg = OUT / f"{name}.svg"
        fig.savefig(svg, metadata={"Date": None}, facecolor="white")
        # Matplotlib's Windows text writer emits CRLF and path-line spaces.
        # Canonical whitespace keeps exported vector bytes stable in Git.
        svg.write_bytes(("\n".join(line.rstrip() for line in svg.read_text(encoding="utf-8").splitlines()) + "\n").encode("utf-8"))
        plt.close(fig)

    def series(voter, arm):
        return [one(data["long_study"]["curves"], voter=voter, arm=arm, round=r) for r in range(9)]

    def format_accuracy(ax):
        ax.set_ylim(0, 31)
        ax.set_yticks(range(0, 31, 5))
        ax.yaxis.set_major_formatter(PercentFormatter(xmax=100, decimals=0))
        ax.grid(axis="y", color="#E7E7E7", zorder=0)
        ax.set_axisbelow(True)

    # 1. Fixed-depth trajectories: shared scales, observed points, no implied
    # pointwise significance from crossing or diverging curves.
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.9), sharey=True)
    fig.subplots_adjust(left=.07, right=.97, top=.77, bottom=.22, wspace=.16)
    fig.suptitle("What changes as revision continues?", fontsize=16, fontweight="bold", y=.97)
    fig.text(.5, .895, "Eight-round confirmation • 80 questions × 2 fixed seed panels • observed accuracy", ha="center", fontsize=10)
    for ax, voter, title in zip(axes, VOTERS, ("Current-round voting", "Accumulated voting")):
        for arm in ARMS:
            rows = series(voter, arm)
            ys = [r["accuracy_percent"] for r in rows]
            ax.plot(range(9), ys, marker=MARKERS[arm], color=COLORS[arm], linewidth=2, markersize=5, label=LABELS[arm])
            offset = -12 if arm == "communication" else 9
            ax.annotate(f"{rows[-1]['correct']}/160", (8, ys[-1]), xytext=(-2, offset), textcoords="offset points", ha="right", color=COLORS[arm], fontweight="bold")
        ax.set_title(title, pad=10)
        ax.set_xticks(range(9))
        ax.set_xlim(-.2, 8.4)
        ax.set_xlabel("Completed revision round (R0 = shared initialization)")
        format_accuracy(ax)
    axes[0].set_ylabel("Collective accuracy")
    axes[0].legend(loc="upper left", frameon=False, fontsize=9)
    fig.text(.07, .08, "Primary current R8 contrast (communication − self-revision): −1.25 points; nominal 95% paired interval [−6.875, +3.75].", fontsize=9)
    fig.text(.07, .035, "Accumulated R8 is secondary: −6.875 points [−13.75, 0]. Curves are descriptive; 160 outcomes are not 160 independent tasks.", fontsize=9)
    save(fig, "round_trajectories")

    # 2. Forest plot: separate designs and primary/secondary roles, no pooling.
    fig, ax = plt.subplots(figsize=(12, 7.3))
    fig.subplots_adjust(left=.33, right=.73, top=.82, bottom=.17)
    fig.suptitle("Communication versus self-revision: paired accuracy differences", fontsize=15, fontweight="bold", y=.97)
    fig.text(.5, .92, "Different question banks and resource policies • separate estimates, no pooled effect", ha="center", fontsize=10)
    positions = (10, 9, 8, 5.5, 2.8, 1.6)
    for row, y in zip(data["contrasts"], positions):
        value = row["estimate"]
        low, high = row["interval_95"]
        primary = row["role"] == "primary"
        color = "#252525" if primary else "#707070"
        ax.errorbar(value, y, xerr=[[value - low], [high - value]], fmt="D" if primary else "o", color=color, markersize=6, capsize=4, linewidth=1.7, zorder=3)
        ax.text(-.035, y, row["label"], transform=ax.get_yaxis_transform(), ha="right", va="center", fontsize=10)
        number = f"{value:+.3f}".rstrip("0").rstrip(".")
        lo = f"{low:+.3f}".rstrip("0").rstrip(".")
        hi = "0" if high == 0 else f"{high:+.3f}".rstrip("0").rstrip(".")
        ax.text(1.05, y, f"{number}  [{lo}, {hi}]", transform=ax.get_yaxis_transform(), va="center", fontsize=10, fontweight="bold" if primary else "normal")
    groups = (
        (11.2, "Original full study · 40 questions, 1 panel", "Secondary rounds; locked primary was shared R0"),
        (6.7, "Fresh token confirmation · 80 questions, 2 panels", "Primary C−S comparison; common token allowance"),
        (4.0, "Eight-round confirmation · 80 questions, 2 panels", "Current R8 primary; accumulated R8 secondary"),
    )
    for y, title, subtitle in groups:
        ax.text(-.76, y, title, transform=ax.get_yaxis_transform(), va="center", fontsize=10, fontweight="bold")
        ax.text(-.76, y - .45, subtitle, transform=ax.get_yaxis_transform(), va="center", fontsize=9, color="#626262")
    ax.axvline(0, linestyle="--", color="#949494", linewidth=1)
    ax.set_xlim(-18, 26)
    ax.set_ylim(.7, 11.65)
    ax.set_yticks([])
    ax.set_xticks((-15, -10, -5, 0, 5, 10, 15, 20, 25))
    ax.set_xlabel("Communication minus self-revision (percentage points)", labelpad=10)
    ax.spines["left"].set_visible(False)
    ax.text(1.05, 11.2, "Estimate [nominal 95% interval]", transform=ax.get_yaxis_transform(), fontsize=9, fontweight="bold")
    handles = [Line2D([], [], color="#252525", marker="D", linestyle="none", label="Primary"), Line2D([], [], color="#707070", marker="o", linestyle="none", label="Secondary")]
    fig.legend(handles=handles, loc="lower left", bbox_to_anchor=(.05, .085), ncol=2, frameon=False)
    fig.text(.43, .085, "← Favors self-revision                 Favors communication →", fontsize=9)
    fig.text(.05, .025, "Intervals: 2,000 paired whole-group bootstrap draws. Two-panel intervals condition on the observed panels. The accumulated R8 upper limit is exactly zero.", fontsize=9)
    save(fig, "endpoint_contrasts")

    # 3. Common-token resource comparisons use native, separate zero-based axes.
    fig, axes = plt.subplots(1, 3, figsize=(11.5, 5.0))
    fig.subplots_adjust(left=.07, right=.98, top=.77, bottom=.26, wspace=.33)
    fig.suptitle("Similar token spending does not mean similar calls or response time", fontsize=15, fontweight="bold", y=.97)
    fig.text(.5, .895, "Fresh token confirmation • additional work only, excluding shared initialization", ha="center", fontsize=10)
    resources = data["fresh_resources"]
    specs = (("total_tokens", 1e6, "Input + output tokens", "Millions of tokens"), ("calls", 1, "Generated calls", "Calls"), ("request_seconds", 60, "Cold request time", "Minutes, including loading"))
    for ax, (key, scale, title, ylabel) in zip(axes, specs):
        values = [row[key] / scale for row in resources]
        bars = ax.bar(range(3), values, color=[COLORS[r["arm"]] for r in resources], width=.62, zorder=3)
        ax.set_title(title, pad=10)
        ax.set_xticks(range(3), ["Comm.", "Self-rev.", "Independent"], fontsize=9)
        ax.set_ylabel(ylabel)
        ax.set_ylim(0, max(values) * 1.23)
        ax.grid(axis="y", color="#E7E7E7", zorder=0)
        for bar, value in zip(bars, values):
            text = f"{value:,.0f}" if key == "calls" else f"{value:.3f}" if key == "total_tokens" else f"{value:.1f}"
            ax.text(bar.get_x() + bar.get_width() / 2, value + max(values) * .025, text, ha="center", fontsize=10, fontweight="bold")
    fig.text(.07, .12, "Shared initialization (excluded equally): 800 calls; 279,978 tokens; 34.4 request minutes. Token allowances were approximately matched.", fontsize=9)
    fig.text(.07, .065, "Cold timings include substantial model loading. These bars do not establish equal-time accuracy or warm deployment latency.", fontsize=9)
    save(fig, "token_budget_resources")

    # 4. All saved warm operating points, not a newly fitted policy/frontier.
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 5.3), sharey=True)
    fig.subplots_adjust(left=.075, right=.97, top=.77, bottom=.22, wspace=.16)
    fig.suptitle("Accuracy and measured warm operational time", fontsize=16, fontweight="bold", y=.97)
    fig.text(.5, .895, "Eight-round confirmation • each marker is a completed round, not an equal-time trial", ha="center", fontsize=10)
    for ax, voter, title in zip(axes, VOTERS, ("Current-round voting", "Accumulated voting")):
        for arm in ARMS:
            rows = series(voter, arm)
            xs = [r["operational_seconds_per_question_panel"] for r in rows]
            ys = [r["accuracy_percent"] for r in rows]
            ax.plot(xs, ys, color=COLORS[arm], marker=MARKERS[arm], linewidth=1.6, markersize=5, label=LABELS[arm])
            for r, x, y in zip(range(9), xs, ys):
                if r == 0:
                    continue
                # Keep labels on opposite sides; labels match the round trajectory.
                offset = (0, -14) if arm == "communication" else (0, 7)
                if r == 1:
                    offset = (0, 7) if arm == "communication" else (0, -14)
                ax.annotate(str(r), (x, y), xytext=offset, textcoords="offset points", ha="center", color=COLORS[arm], fontsize=8)
        r0 = series(voter, "communication")[0]
        ax.annotate("R0", (r0["operational_seconds_per_question_panel"], r0["accuracy_percent"]), xytext=(-3, -15), textcoords="offset points", ha="center", fontsize=8)
        ax.set_title(title, pad=10)
        ax.set_xlim(0, 44)
        ax.set_xticks((0, 10, 20, 30, 40))
        ax.set_xlabel("Mean cumulative operational seconds / question-panel")
        format_accuracy(ax)
    axes[0].set_ylabel("Collective accuracy")
    axes[0].legend(loc="upper left", frameon=False, fontsize=9)
    fig.text(.075, .09, "Numbers identify R1–R8. Serial measured work includes saved generation/processing/voting time; it is not parallel end-user latency.", fontsize=9)
    fig.text(.075, .04, "Descriptive operating points, no new policy selection. Unknown aborted shared-R0 time is absent from both branches' absolute totals.", fontsize=9)
    save(fig, "warm_accuracy_time")

    # 5. Same all-question denominator for correctness, wrong answers and abstention.
    fig, ax = plt.subplots(figsize=(11.5, 5.1))
    fig.subplots_adjust(left=.22, right=.97, top=.76, bottom=.22)
    fig.suptitle("Agreement and answering more often are not the same as being correct", fontsize=15, fontweight="bold", y=.97)
    fig.text(.5, .885, "Eight-round confirmation at R8 • outcome composition, out of 160 question-panel outcomes", ha="center", fontsize=10)
    order = [(v, a) for v in VOTERS for a in ARMS]
    ys = (3.4, 2.4, 1, 0)
    labels = []
    colors = ("#27815F", "#B9535A", "#D8DCE2")
    for y, (voter, arm) in zip(ys, order):
        row = one(data["long_study"]["curves"], voter=voter, arm=arm, round=8)
        left = 0
        for key, color in zip(("correct", "wrong", "abstained"), colors):
            value = row[key]
            ax.barh(y, value, left=left, height=.68, color=color, edgecolor="white", linewidth=1)
            ax.text(left + value / 2, y, str(value), ha="center", va="center", color="white" if key != "abstained" else "#252525", fontweight="bold", fontsize=10)
            left += value
        labels.append(f"{LABELS[arm]}\n{'Current vote' if voter == 'current_round' else 'Accumulated vote'}")
    ax.set_yticks(ys, labels)
    ax.set_xlim(0, 160)
    ax.set_xticks(range(0, 161, 20))
    ax.set_xlabel("Question-panel outcomes (same denominator for every bar)")
    ax.spines["left"].set_visible(False)
    handles = [plt.Rectangle((0, 0), 1, 1, color=color) for color in colors]
    fig.legend(handles, ("Correct", "Wrong delivered answer", "Abstention / no selected answer"), loc="lower center", bbox_to_anchor=(.5, .085), ncol=3, frameon=False, fontsize=9)
    fig.text(.07, .035, "Unique plurality can select a shared wrong value; ties/no eligible value cause abstention. Abstentions count as incorrect in the main accuracy.", fontsize=9)
    save(fig, "outcome_composition")

    write_json(OUT / "figure_data.json", data)
    files = ["figure_data.json", *(f"{name}.{ext}" for name in FIGURES for ext in ("png", "svg"))]
    manifest = {
        "schema_version": 1, "purpose": "Descriptive project-report figures from saved evidence; no new inference or endpoint selection",
        "model_calls": 0,
        "command": "python -m analysis.project_report_figures.render",
        "environment": {"python": platform.python_version(), "matplotlib": matplotlib.__version__, "numpy": np.__version__},
        "input_sha256": {p: sha256(ROOT / p) for p in sorted({*SOURCES.values(), *CODE})},
        "output_sha256": {p: sha256(OUT / p) for p in sorted(files)},
    }
    write_json(OUT / "manifest.json", manifest)
    verify(data)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify evidence, numbers and generated hashes without plotting or writing")
    args = parser.parse_args()
    data = extract_data()
    if args.check:
        verify(data)
    else:
        plot(data)


if __name__ == "__main__":
    main()
