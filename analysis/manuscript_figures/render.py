"""Render compact manuscript figures from the saved project-report figure data.

Run from the repository root with a working Python interpreter:
    python -m analysis.manuscript_figures.render
    python -m analysis.manuscript_figures.render --check

The check uses only the standard library and writes no files. No model calls,
statistical tests, endpoint selection, or source-evidence changes are performed.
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
OUT = ROOT / "docs/assets/manuscript"
SOURCE = "docs/assets/project_report/figure_data.json"
CODE = ("analysis/manuscript_figures/render.py", "analysis/manuscript_figures/README.md")
FIGURES = ("round_trajectories", "warm_accuracy_time", "token_budget_resources", "outcome_composition")
ARMS = ("communication", "self_revision")
ALL_ARMS = (*ARMS, "independent")
VOTERS = ("current_round", "accumulated")
LABELS = {"communication": "Communication", "self_revision": "Self-revision", "independent": "Independent"}
COLORS = {"communication": "#2463A8", "self_revision": "#D97706", "independent": "#27815F"}
MARKERS = {"communication": "o", "self_revision": "s", "independent": "^"}
WIDTH_INCHES = 6.8
DPI = 300


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path: Path, value: object) -> None:
    path.write_bytes((json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8"))


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def one(rows: list, **keys: object) -> dict:
    found = [row for row in rows if all(row.get(key) == value for key, value in keys.items())]
    require(len(found) == 1, f"Expected one row for {keys}; found {len(found)}")
    return found[0]


def extract_data() -> dict:
    source = json.loads((ROOT / SOURCE).read_text(encoding="utf-8"))
    require(source["model_calls"] == 0, "Unexpected source inference provenance")
    long = source["long_study"]
    require(long["confirmation_questions"] == 80 and long["groups"] == 40, "Unexpected long-study cohort")
    require(len(long["panels"]) == 2, "Unexpected number of fixed seed panels")
    curves = []
    for voter in VOTERS:
        for arm in ARMS:
            for round_index in range(9):
                row = dict(one(long["curves"], voter=voter, arm=arm, round=round_index))
                require(row["outcomes"] == 160, "Unexpected outcome denominator")
                require(sum(row[key] for key in ("correct", "wrong", "abstained")) == 160, "Invalid outcome partition")
                require(all(row[key] >= 0 for key in ("correct", "wrong", "abstained")), "Negative outcome count")
                require(math.isclose(row["accuracy_percent"], 100 * row["correct"] / 160, abs_tol=1e-12), "Accuracy/count disagreement")
                require(row["operational_seconds_per_question_panel"] > 0, "Nonpositive operational time")
                curves.append(row)
    require(len(long["curves"]) == len(curves), "Unexpected curve inventory")
    for voter in VOTERS:
        require(one(curves, voter=voter, arm="communication", round=0) == {
            **one(curves, voter=voter, arm="self_revision", round=0), "arm": "communication"
        }, "Shared initialization differs between arms")
    expected_r8 = {
        ("current_round", "communication"): (26, 110, 24),
        ("current_round", "self_revision"): (28, 18, 114),
        ("accumulated", "communication"): (28, 124, 8),
        ("accumulated", "self_revision"): (39, 92, 29),
    }
    for (voter, arm), expected in expected_r8.items():
        row = one(curves, voter=voter, arm=arm, round=8)
        require(tuple(row[key] for key in ("correct", "wrong", "abstained")) == expected, "Unexpected R8 endpoint")
    resources = [dict(one(source["fresh_resources"], arm=arm)) for arm in ALL_ARMS]
    for row in resources:
        require(row["outcomes"] == 160, "Unexpected fresh-study denominator")
        require(row["input_tokens"] + row["output_tokens"] == row["total_tokens"], "Token components disagree")
        require(row["request_seconds"] > row["loading_seconds"] >= 0, "Invalid request/loading times")
    require([row["calls"] for row in resources] == [947, 1842, 3001], "Unexpected fresh additional calls")
    require([row["total_tokens"] for row in resources] == [1085697, 1065043, 1047914], "Unexpected fresh additional tokens")
    return {
        "schema_version": 1,
        "model_calls": 0,
        "source": SOURCE,
        "long_study": {
            "confirmation_questions": long["confirmation_questions"],
            "groups": long["groups"],
            "panels": long["panels"],
            "curves": curves,
            "timing_scope": long["timing_scope"],
        },
        "fresh_resources": resources,
        "fresh_shared_initialization": source["fresh_shared_initialization"],
        "fresh_resource_scope": source["fresh_resource_scope"],
        "accuracy_definition": source["accuracy_definition"],
        "figure_scope": "Descriptive saved outcomes only; no new inference, tests, confidence intervals, pooled effects, or endpoint selection.",
    }


def verify(data: dict) -> None:
    manifest = json.loads((OUT / "manifest.json").read_text(encoding="utf-8"))
    expected_inputs = {SOURCE, *CODE}
    require(set(manifest["input_sha256"]) == expected_inputs, "Input inventory changed")
    for name, digest in manifest["input_sha256"].items():
        require(sha256(ROOT / name) == digest, f"Input hash mismatch: {name}")
    expected_outputs = {"figure_data.json", *(f"{name}.{extension}" for name in FIGURES for extension in ("png", "svg"))}
    require(set(manifest["output_sha256"]) == expected_outputs, "Output inventory changed")
    for name, digest in manifest["output_sha256"].items():
        require(sha256(OUT / name) == digest, f"Output hash mismatch: {name}")
    require(json.loads((OUT / "figure_data.json").read_text(encoding="utf-8")) == data, "Extracted numerical data changed")
    require(manifest["model_calls"] == 0 and manifest["width_inches"] == WIDTH_INCHES and manifest["png_dpi"] == DPI, "Unexpected rendering provenance")
    for name in FIGURES:
        svg = (OUT / f"{name}.svg").read_bytes()
        require(b"\r" not in svg and svg.endswith(b"\n"), f"Noncanonical SVG newlines: {name}")
        require(all(line == line.rstrip() for line in svg.splitlines()), f"Trailing SVG whitespace: {name}")
        require(b"<dc:date>" not in svg, f"Unexpected SVG date: {name}")
    print(f"Verified {len(expected_inputs)} inputs, {len(expected_outputs)} outputs and all extracted numbers; no files changed.")


def plot(data: dict) -> None:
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
        raise SystemExit("Use the isolated dependencies described in analysis/manuscript_figures/README.md") from error
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 10,
        "axes.labelsize": 10, "axes.titlesize": 11, "axes.titleweight": "bold",
        "xtick.labelsize": 9, "ytick.labelsize": 9, "legend.fontsize": 9,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.edgecolor": "#999999", "axes.labelcolor": "#252525", "text.color": "#252525",
        "xtick.color": "#444444", "ytick.color": "#444444", "axes.linewidth": .7,
        "figure.facecolor": "white", "axes.facecolor": "white",
        "svg.fonttype": "none", "svg.hashsalt": "ml1-manuscript-figures-v1",
    })
    OUT.mkdir(parents=True, exist_ok=True)
    sizes = {}

    def save(fig, name):
        sizes[name] = {"width_inches": float(fig.get_figwidth()), "height_inches": float(fig.get_figheight())}
        fig.savefig(OUT / f"{name}.png", dpi=DPI, facecolor="white")
        path = OUT / f"{name}.svg"
        fig.savefig(path, metadata={"Date": None}, facecolor="white")
        path.write_bytes(("\n".join(line.rstrip() for line in path.read_text(encoding="utf-8").splitlines()) + "\n").encode("utf-8"))
        plt.close(fig)

    def series(voter, arm):
        return [one(data["long_study"]["curves"], voter=voter, arm=arm, round=round_index) for round_index in range(9)]

    def accuracy_axis(ax):
        ax.set_ylim(0, 30)
        ax.set_yticks(range(0, 31, 5))
        ax.yaxis.set_major_formatter(PercentFormatter(xmax=100, decimals=0))
        ax.grid(axis="y", color="#E5E5E5", linewidth=.6)
        ax.set_axisbelow(True)

    def arm_legend(fig):
        handles = [Line2D([], [], color=COLORS[arm], marker=MARKERS[arm], linewidth=1.5, markersize=4, label=LABELS[arm]) for arm in ARMS]
        fig.legend(handles=handles, loc="upper center", bbox_to_anchor=(.53, .995), ncol=2, frameon=False, columnspacing=2)

    # Matched trajectories use the same scales and candidate-pool definitions.
    fig, axes = plt.subplots(1, 2, figsize=(WIDTH_INCHES, 3.25), sharey=True)
    fig.subplots_adjust(left=.095, right=.985, bottom=.19, top=.81, wspace=.13)
    for ax, voter, title in zip(axes, VOTERS, ("(a) Current-round vote", "(b) Accumulated vote")):
        for arm in ARMS:
            rows = series(voter, arm)
            values = [row["accuracy_percent"] for row in rows]
            ax.plot(range(9), values, color=COLORS[arm], marker=MARKERS[arm], linewidth=1.5, markersize=4)
            offset = -15 if arm == "communication" else 14 if voter == "current_round" else 7
            ax.annotate(f"{rows[-1]['correct']}/160", (8, values[-1]), xytext=(-2, offset), textcoords="offset points", ha="right", fontsize=9, color=COLORS[arm])
        ax.set_title(title, pad=8)
        ax.set_xlim(-.25, 8.35)
        ax.set_xticks(range(9))
        ax.set_xlabel("Revision round")
        accuracy_axis(ax)
    axes[0].set_ylabel("Collective accuracy")
    arm_legend(fig)
    save(fig, "round_trajectories")

    # Round numbers are directly labeled with opposing offsets to avoid overlap.
    fig, axes = plt.subplots(1, 2, figsize=(WIDTH_INCHES, 3.45), sharey=True)
    fig.subplots_adjust(left=.095, right=.985, bottom=.23, top=.82, wspace=.13)
    for ax, voter, title in zip(axes, VOTERS, ("(a) Current-round vote", "(b) Accumulated vote")):
        for arm in ARMS:
            rows = series(voter, arm)
            xs = [row["operational_seconds_per_question_panel"] for row in rows]
            ys = [row["accuracy_percent"] for row in rows]
            ax.plot(xs, ys, color=COLORS[arm], marker=MARKERS[arm], linewidth=1.3, markersize=4)
            for round_index, x, y in zip(range(1, 9), xs[1:], ys[1:]):
                dy = -14 if arm == "communication" else 7
                if round_index in (1, 2):
                    dy = 7 if arm == "communication" else -14
                ax.annotate(str(round_index), (x, y), xytext=(0, dy), textcoords="offset points", ha="center", fontsize=9, color=COLORS[arm])
        r0 = series(voter, "communication")[0]
        ax.annotate("R0", (r0["operational_seconds_per_question_panel"], r0["accuracy_percent"]), xytext=(0, -14), textcoords="offset points", ha="center", fontsize=9)
        ax.set_title(title, pad=8)
        ax.set_xlim(0, 44)
        ax.set_xticks((0, 10, 20, 30, 40))
        ax.set_xlabel("Warm operational time\n(seconds / question-panel)")
        accuracy_axis(ax)
    axes[0].set_ylabel("Collective accuracy")
    arm_legend(fig)
    save(fig, "warm_accuracy_time")

    # Each zero-based resource axis retains its native units; shared R0 excluded.
    fig, axes = plt.subplots(1, 3, figsize=(WIDTH_INCHES, 3.0))
    fig.subplots_adjust(left=.08, right=.985, bottom=.19, top=.79, wspace=.48)
    resources = data["fresh_resources"]
    specs = (
        ("total_tokens", 1e6, "(a) Tokens", "Input + output tokens (millions)", 1.35, (0, .4, .8, 1.2)),
        ("calls", 1, "(b) Calls", "Additional calls", 3700, (0, 1000, 2000, 3000)),
        ("request_seconds", 60, "(c) Request time", "Cold request time (minutes)", 155, (0, 40, 80, 120)),
    )
    for ax, (key, scale, title, ylabel, ymax, ticks) in zip(axes, specs):
        values = [row[key] / scale for row in resources]
        bars = ax.bar(range(3), values, width=.62, color=[COLORS[row["arm"]] for row in resources], zorder=3)
        ax.set_title(title, pad=8)
        ax.set_xticks(range(3), ("C", "S", "I"))
        ax.set_ylabel(ylabel)
        ax.set_ylim(0, ymax)
        ax.set_yticks(ticks)
        ax.grid(axis="y", color="#E5E5E5", linewidth=.6)
        ax.set_axisbelow(True)
        for bar, value in zip(bars, values):
            label = f"{value:.3f}" if key == "total_tokens" else f"{value:,.0f}" if key == "calls" else f"{value:.1f}"
            ax.text(bar.get_x() + bar.get_width() / 2, value + .03 * ymax, label, ha="center", va="bottom", fontsize=9)
    handles = [Line2D([], [], color=COLORS[arm], marker=MARKERS[arm], linestyle="none", markersize=5, label=f"{short}: {LABELS[arm]}") for arm, short in zip(ALL_ARMS, ("C", "S", "I"))]
    fig.legend(handles=handles, loc="upper center", bbox_to_anchor=(.53, .995), ncol=3, frameon=False, columnspacing=1.3, handletextpad=.4)
    save(fig, "token_budget_resources")

    # Count labels and a percent scale keep the common denominator explicit.
    fig, ax = plt.subplots(figsize=(WIDTH_INCHES, 3.25))
    fig.subplots_adjust(left=.245, right=.96, bottom=.19, top=.82)
    categories = (("correct", "Correct", "#27815F"), ("wrong", "Wrong answer", "#B9535A"), ("abstained", "Abstention", "#D8DCE2"))
    positions = (3.25, 2.25, .75, -.25)
    order = [(voter, arm) for voter in VOTERS for arm in ARMS]
    tick_labels = []
    for y, (voter, arm) in zip(positions, order):
        row = one(data["long_study"]["curves"], voter=voter, arm=arm, round=8)
        left = 0
        for key, label, color in categories:
            count = row[key]
            ax.barh(y, count, left=left, height=.68, color=color, edgecolor="white", linewidth=.7)
            ax.text(left + count / 2, y, str(count), ha="center", va="center", fontsize=10, color="#252525" if key == "abstained" else "white")
            left += count
        tick_labels.append(f"{LABELS[arm]}\n{'Current round' if voter == 'current_round' else 'Accumulated'}")
    ax.set_yticks(positions, tick_labels)
    ax.set_xlim(0, 160)
    ax.set_xticks((0, 40, 80, 120, 160))
    ax.xaxis.set_major_formatter(PercentFormatter(xmax=160, decimals=0))
    ax.set_xlabel("Share of 160 question-panel outcomes")
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    for tick, (_, arm) in zip(ax.get_yticklabels(), order):
        tick.set_color(COLORS[arm])
    handles = [plt.Rectangle((0, 0), 1, 1, color=color) for key, label, color in categories]
    fig.legend(handles, [label for key, label, color in categories], loc="upper center", bbox_to_anchor=(.57, .99), ncol=3, frameon=False, columnspacing=1.7)
    save(fig, "outcome_composition")

    write_json(OUT / "figure_data.json", data)
    files = ["figure_data.json", *(f"{name}.{extension}" for name in FIGURES for extension in ("png", "svg"))]
    manifest = {
        "schema_version": 1,
        "purpose": "Publication-sized descriptive figures from saved source-bound project-report data",
        "model_calls": 0,
        "command": "python -m analysis.manuscript_figures.render",
        "width_inches": WIDTH_INCHES,
        "png_dpi": DPI,
        "figure_dimensions": sizes,
        "font_points": {"default": 10, "axes_title": 11, "tick_legend_annotation_minimum": 9},
        "svg_hashsalt": "ml1-manuscript-figures-v1",
        "svg_date": None,
        "environment": {"python": platform.python_version(), "matplotlib": matplotlib.__version__, "numpy": np.__version__},
        "input_sha256": {name: sha256(ROOT / name) for name in sorted({SOURCE, *CODE})},
        "output_sha256": {name: sha256(OUT / name) for name in sorted(files)},
    }
    write_json(OUT / "manifest.json", manifest)
    verify(data)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify source, code, extracted data and output hashes without plotting or writing")
    args = parser.parse_args()
    data = extract_data()
    if args.check:
        verify(data)
    else:
        plot(data)


if __name__ == "__main__":
    main()
