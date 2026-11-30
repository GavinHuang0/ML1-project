"""Render standalone supplementary figures from the audited numeric report."""

import argparse
import hashlib
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_INPUT = ROOT / "results/full-study-supplement/study-v2-v1"
DEFAULT_OUTPUT = ROOT / "results/full-study-supplement/figures-v1"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    try:
        source, output = args.input_dir.resolve(), args.output_dir.resolve()
        if not output.is_relative_to((ROOT / "results/full-study-supplement").resolve()) or output.is_symlink():
            raise ValueError("Figure outputs must use results/full-study-supplement")
        if args.check:
            saved = json.loads((output / "manifest.json").read_text(encoding="utf-8"))
            for path, expected in saved["input_sha256"].items():
                if sha(Path(path)) != expected:
                    raise ValueError("Figure source or input identity differs")
            for name, expected in saved["output_sha256"].items():
                if sha(output / name) != expected:
                    raise ValueError("Figure bytes differ")
            print(json.dumps({"status": "verified", "figures": len(saved["output_sha256"]), "analysis_model_calls": 0}))
            return 0
        if output.exists():
            raise ValueError("Figure output exists; use --check for read-only byte verification")
        import matplotlib
        matplotlib.use("Agg")
        from matplotlib import pyplot as plt
        from matplotlib.colors import ListedColormap
        from matplotlib.ticker import PercentFormatter
        data = json.loads((source / "summary.json").read_text(encoding="utf-8"))
        quantitative_manifest = json.loads((source / "manifest.json").read_text(encoding="utf-8"))
        if sha(source / "summary.json") != quantitative_manifest["output_sha256"]["summary.json"]:
            raise ValueError("Quantitative summary does not match its manifest")
        bound = {str(path): sha(path) for path in (source / "summary.json", source / "manifest.json", Path(__file__).resolve())}
        curves = data["curves"]
        plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False,
                             "axes.spines.right": False, "svg.hashsalt": "ml1-supplement-v1", "axes.titleweight": "bold"})
        output.mkdir(parents=True)
        colors = ["#173D5D", "#208B91", "#D08A37", "#A34258"]

        def save(fig, name):
            fig.savefig(output / (name + ".png"), dpi=180, bbox_inches="tight", facecolor="white")
            fig.savefig(output / (name + ".svg"), bbox_inches="tight", facecolor="white", metadata={"Date": None})
            plt.close(fig)

        # Validation-only selection and its continuous preference boundary.
        fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), gridspec_kw={"width_ratios": [1.05, 1.4]})
        deltas = data["configuration"]["delta_grid"]
        omegas = data["configuration"]["omega_grid"]
        grid = [[next(row["selected_round"] for row in data["sensitivity"]
                      if row["delta_exact"] == str(__import__('fractions').Fraction(delta))
                      and row["omega_exact"] == str(__import__('fractions').Fraction(omega)))
                 for delta in deltas] for omega in omegas]
        axes[0].imshow(grid, cmap=ListedColormap([colors[0], colors[1], colors[2], colors[3]]), vmin=0, vmax=3, aspect="auto")
        axes[0].set_xticks(range(len(deltas)), deltas)
        axes[0].set_yticks(range(len(omegas)), ["0 · time", "0.5 · equal", "1 · tokens"])
        axes[0].set_xlabel("Cost penalty δ")
        axes[0].set_ylabel("Token weight ω")
        axes[0].set_title("Validation-selected round")
        for y, row in enumerate(grid):
            for x, round_index in enumerate(row):
                axes[0].text(x, y, f"R{round_index}", ha="center", va="center", color="white", fontweight="bold", fontsize=13)
        validation = sorted((row for row in curves if row["phase"] == "validation" and row["arm"] == "communication"), key=lambda row: row["round"])
        xs = [i / 20000 for i in range(1001)]
        for row in validation:
            slope = 0.5 * (row["normalized_tokens"] + row["normalized_request_time"])
            axes[1].plot(xs, [row["family_balanced_error"] + x * slope for x in xs],
                         color=colors[row["round"]], label=f"R{row['round']}", linewidth=2)
        boundary = next(row for row in data["break_even"] if row["omega"] == 0.5)["optimal_endpoints"][1]["delta"]
        axes[1].axvline(boundary, color="#555555", linestyle=":", linewidth=1.5)
        axes[1].axvline(0.02, color="#555555", linestyle="--", linewidth=1)
        axes[1].annotate(f"R3 → R0 at δ={boundary:.5f}\nExact tie selects R0", xy=(boundary, 0.675),
                         xytext=(0.011, 0.76), arrowprops={"arrowstyle": "->", "color": "#555555"}, fontsize=9)
        axes[1].text(0.0208, 0.652, "Frozen δ=0.02", rotation=90, fontsize=9, color="#555555")
        axes[1].set(xlabel="Cost penalty δ, with ω=0.5", ylabel="Error + normalized revision-cost penalty", ylim=(0.64, 0.82))
        axes[1].set_title("Only R3 and R0 reach the lower envelope")
        axes[1].legend(ncol=4, loc="upper left", frameon=False)
        axes[1].grid(axis="y", alpha=0.18)
        fig.suptitle("Supplementary penalty sensitivity · validation communication only", fontsize=14, fontweight="bold")
        fig.text(0.01, -0.015, "Primary δ=0.02, ω=0.5 and R0 remain frozen. This posthoc analysis adds zero model generations.", fontsize=9)
        fig.tight_layout()
        save(fig, "penalty_sensitivity")

        # Projection of a three-criterion frontier; time still determines dominance.
        fig, axes = plt.subplots(1, 2, figsize=(12, 4.8), sharey=True)
        for ax, phase in zip(axes, ("validation", "test")):
            for arm, color, marker in (("communication", colors[1], "o"), ("self_revision", colors[3], "s")):
                rows = sorted((row for row in curves if row["phase"] == phase and row["arm"] == arm), key=lambda row: row["round"])
                ax.plot([row["family_balanced_revision_tokens_per_question"] / 1000 for row in rows],
                        [row["family_balanced_accuracy"] for row in rows], color=color, alpha=0.4, linewidth=1)
                for row in rows:
                    candidate = next(p for p in data["pareto"] if p["phase"] == phase and p["scope"] == "pooled"
                                     and (p["candidate_id"] == row["candidate_id"] or row["candidate_id"] in p["aliases"]))
                    ax.scatter(row["family_balanced_revision_tokens_per_question"] / 1000, row["family_balanced_accuracy"],
                               marker=marker, color=color, s=75, edgecolors="#111111" if candidate["pareto_efficient"] else "none",
                               linewidths=1.7, zorder=3)
                    if row["round"] > 0:
                        ax.annotate(f"R{row['round']}", (row["family_balanced_revision_tokens_per_question"] / 1000,
                                                        row["family_balanced_accuracy"]), xytext=(6, 6), textcoords="offset points", color=color)
                ax.plot([], [], color=color, marker=marker, label=arm.replace("_", " "))
            ax.annotate("Shared R0", (0, 0.325 if phase == "validation" else 0.30), xytext=(5, -17), textcoords="offset points")
            ax.set_title(phase.capitalize() + (" · descriptive, no reselection" if phase == "test" else " · descriptive pooled candidates"))
            ax.set_xlabel("Revision tokens per question (thousands)")
            ax.yaxis.set_major_formatter(PercentFormatter(1))
            ax.set(ylim=(0.22, 0.44), xlim=(-0.7, 18))
            ax.grid(alpha=0.18)
            ax.legend(frameon=False, loc="upper right")
        axes[0].set_ylabel("Observed family-balanced accuracy")
        fig.suptitle("Pareto projection · pooled frontier is shared R0 plus self-revision R1", fontsize=14, fontweight="bold")
        fig.text(0.01, -0.015, "Black outlines: nondominated using error, revision tokens AND request time. Plot shows token/accuracy projection; no uncertainty intervals.", fontsize=9)
        fig.tight_layout()
        save(fig, "pareto_frontiers")
        files = sorted(output.glob("*.png")) + sorted(output.glob("*.svg"))
        if any(sha(Path(path)) != value for path, value in bound.items()):
            raise ValueError("Figure input changed during rendering")
        manifest = {"schema_version": 1, "analysis_model_calls": 0, "input_sha256": bound,
                    "output_sha256": {path.name: sha(path) for path in files},
                    "renderer": {"python": sys.version, "matplotlib": matplotlib.__version__},
                    "interpretation": "Posthoc supplementary observed points, original selection unchanged."}
        (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"status": "created", "files": [path.name for path in files], "analysis_model_calls": 0}))
        return 0
    except (OSError, ValueError, KeyError, TypeError, ImportError) as exc:
        print(f"Figure rendering failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
