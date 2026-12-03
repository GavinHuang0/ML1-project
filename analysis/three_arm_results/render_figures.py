"""Plot completed saved results without inference or modifying study evidence."""

from pathlib import Path
import hashlib
import json
from decimal import Decimal, ROUND_HALF_UP

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "results/three-arm-study/failure-aware-v3/summary.json"
PUBLISHED_SUMMARY = Path(__file__).with_name("saved") / "summary.json"
OUT = ROOT / "analysis/three_arm_results/figures"
ARMS = ("communication", "self_revision", "independent")
LABELS = {"communication": "Communication", "self_revision": "Self-revision", "independent": "Independent"}
COLORS = {"communication": "#2463A8", "self_revision": "#D97706", "independent": "#27815F"}
MARKERS = {"communication": "o", "self_revision": "s", "independent": "^"}


def main():
    source = SOURCE if SOURCE.is_file() else PUBLISHED_SUMMARY
    summary = json.loads(source.read_text(encoding="utf-8"))
    audit = json.loads((ROOT / "analysis/three_arm_completion/audit.json").read_text(encoding="utf-8"))
    source_hash = hashlib.sha256(source.read_bytes()).hexdigest()
    assert source_hash == audit["output_sha256"]["summary.json"]
    assert summary["question_panel_outcomes"] == 576 and len(summary["comparisons"]) == 54
    OUT.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11,
                         "axes.spines.top": False, "axes.spines.right": False,
                         "svg.hashsalt": "ml1-three-arm-results-v1"})
    assets = []

    def save(fig, name):
        for suffix in ("png", "svg"):
            path = OUT / f"{name}.{suffix}"
            metadata = {"Date": None} if suffix == "svg" else None
            fig.savefig(path, dpi=180, facecolor="white", metadata=metadata)
            assets.append({"path": str(path.relative_to(ROOT)).replace("\\", "/"),
                           "sha256": hashlib.sha256(path.read_bytes()).hexdigest()})
        plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(11.8, 4.9), sharey=True)
    for ax, voter, title in zip(axes, ("current_round", "accumulated"),
                                ("Current five — primary voter", "Accumulated candidates — secondary voter")):
        for arm in ARMS:
            rows = sorted((row for row in summary["comparisons"]
                           if row["arm"] == arm and row["voter"] == voter), key=lambda row: row["round"])
            assert [row["round"] for row in rows] == list(range(9))
            ys = [100 * row["accuracy"] for row in rows]
            ax.plot(range(9), ys, color=COLORS[arm], marker=MARKERS[arm],
                    linewidth=2.1, markersize=4.8, label=LABELS[arm])
            endpoint = Decimal(str(ys[-1])).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            ax.annotate(f"{endpoint}%", (8, ys[-1]), xytext=(8, 0),
                        textcoords="offset points", va="center", color=COLORS[arm], fontsize=10)
        ax.axvline(3, color="#A7AFBA", linestyle="--", linewidth=.9)
        ax.set(title=title, xlabel="Round / independent batch", xlim=(-.2, 9.05), ylim=(0, 22))
        ax.set_xticks(range(9))
        ax.set_yticks(range(0, 21, 5))
        ax.yaxis.set_major_formatter(PercentFormatter(100, decimals=0))
        ax.grid(axis="y", alpha=.2)
    axes[0].set_ylabel("Correct collective answers / 576 outcomes")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=3, bbox_to_anchor=(.5, .94), frameon=False)
    fig.suptitle("Round depth and voting change the observed ranking", fontsize=15, y=.995)
    fig.text(.5, .018, "R0 is shared. Curves are descriptive; R8 current C–S is the primary test.\n"
             "192 questions × 3 fixed seed panels; uncertainty clusters 96 template groups.", ha="center", fontsize=9)
    fig.subplots_adjust(left=.07, right=.96, top=.80, bottom=.21, wspace=.13)
    save(fig, "round_curves")

    fig, axes = plt.subplots(1, 2, figsize=(11.8, 4.5), sharex=True, sharey=True)
    for ax, voter, title in zip(axes, ("current_round", "accumulated"), ("Current five at R8", "Accumulated at R8")):
        rows = [next(row for row in summary["comparisons"]
                     if row["arm"] == arm and row["voter"] == voter and row["round"] == 8) for arm in ARMS]
        correct = [row["correct_question_panel_outcomes"] for row in rows]
        wrong = [row["wrong_delivered_answers"] for row in rows]
        abstain = [row["abstentions"] for row in rows]
        assert all(a + b + c == 576 for a, b, c in zip(correct, wrong, abstain))
        left = [0] * 3
        for values, color, label in ((correct, "#27815F", "Correct decision"),
                                      (wrong, "#CB5B51", "Wrong decision"),
                                      (abstain, "#DDE2E9", "Abstention")):
            ax.barh(range(3), values, left=left, color=color, height=.58, label=label)
            for i, (base, value) in enumerate(zip(left, values)):
                if value >= 25:
                    ax.text(base + value/2, i, str(value), ha="center", va="center", fontsize=10,
                            color="#253041" if label == "Abstention" else "white")
            left = [a+b for a, b in zip(left, values)]
        ax.set(title=title, xlabel="Question-panel outcomes", xlim=(0, 576))
        ax.set_yticks(range(3), [LABELS[arm] for arm in ARMS])
        ax.set_xticks((0, 144, 288, 432, 576))
        ax.spines["left"].set_visible(False)
    axes[0].invert_yaxis()
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=3, bbox_to_anchor=(.5, .92), frameon=False)
    fig.suptitle("Communication resolves more votes — often to a wrong answer", fontsize=15, y=.995)
    fig.text(.5, .025, "Abstention means a tied maximum or no eligible vote; it counts as incorrect.\n"
             "Both voters use the same generated replies. These are descriptive outcome counts.", ha="center", fontsize=9)
    fig.subplots_adjust(left=.14, right=.98, top=.76, bottom=.20, wspace=.12)
    save(fig, "decision_composition")
    manifest = {"source": str(SOURCE.relative_to(ROOT)).replace("\\", "/"), "source_sha256": source_hash,
                "renderer_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                "matplotlib_version": matplotlib.__version__, "model_calls": 0, "figures": assets}
    (OUT.parent / "figure_manifest.json").write_bytes((json.dumps(manifest, indent=2) + "\n").encode("utf-8"))
    print(json.dumps({"figures": [item["path"] for item in assets], "model_calls": 0}, indent=2))


if __name__ == "__main__":
    main()
