"""Exploratory saved-pool diagnostics; never calls a model or selects a policy."""

import argparse
from collections import Counter
from fractions import Fraction
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / "results/fresh-structure-study/windows-unicode-v2"
OUTPUT = Path(__file__).with_name("diagnostics.json")
ARMS = ("communication", "self_revision", "independent")


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def generate():
    # Reuse the frozen public scoring representation; do not modify its rules.
    from experiments.fresh_structure_study import panel_analysis
    manifest, summary = load(RUN / "study-manifest.json"), load(RUN / "study-summary.json")
    tasks = {task["id"]: task for task in manifest["tasks_snapshot"]}
    paths = [RUN / "study-manifest.json", RUN / "study-summary.json", Path(__file__).resolve()]
    physical = Counter()
    additional = {arm: Counter() for arm in ARMS}
    cap_invalid = 0
    cases = []
    for panel in ("panel-01", "panel-02"):
        path = RUN / panel / "answers.jsonl"
        paths.append(path)
        rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        for row in rows:
            task = tasks[row["question_id"]]
            diagnostic = panel_analysis._vote(task, [row])["diagnostic_counts"]
            physical.update(diagnostic)
            is_correct = panel_analysis._value(row, task) == Fraction(task["gold_fraction"])
            if row["arm"] in additional:
                additional[row["arm"]].update(calls=1, correct=int(is_correct))
            if diagnostic["invalid_json"] and row["raw"].get("done_reason") == "length":
                cap_invalid += 1
            if panel == "panel-02" and row["call_index"] in (3031, 3032):
                cases.append({key: row[key] for key in ("call_index", "question_id", "arm", "round", "agent_id")}
                             | {"panel_id": panel, "gold_fraction": task["gold_fraction"],
                                "response": row["response"]})
    pooled = [row for row in summary["per_question"] if row["endpoint"] == "budget_pool"]
    baseline = {(row["panel_id"], row["question_id"]): row for row in summary["per_question"]
                if row["endpoint"] == "shared_initial"}
    selection, changes = {}, {}
    for arm in ARMS:
        rows = [row for row in pooled if row["arm"] == arm]
        selection[arm] = {"question_panel_outcomes": len(rows),
                          "any_correct_candidate": sum(row["correct_outputs"] > 0 for row in rows),
                          "correct_selected": sum(row["correct"] for row in rows),
                          "correct_present_but_not_selected": sum(row["correct_outputs"] > 0 and not row["correct"] for row in rows)}
        changes[arm] = dict(Counter(
            ("retained_correct" if row["correct"] else "lost_correct") if baseline[(row["panel_id"], row["question_id"])]["correct"]
            else ("gained_correct" if row["correct"] else "remained_incorrect") for row in rows))
    illustrative_pools = [{key: row[key] for key in (
        "panel_id", "question_id", "arm", "correct", "answer", "gold_fraction", "correct_outputs", "votes", "abstention_reason")}
        for row in pooled if (row["question_id"] == "fresh-v1-units-07-02"
                              or row["question_id"] == "fresh-v1-evidence-08-01" and row["panel_id"] == "panel-02")]
    return {"schema_version": 1, "analysis_role": "exploratory_saved_evidence_diagnostics",
            "model_calls": 0, "frozen_results_modified": False,
            "input_sha256": {str(path.relative_to(ROOT)).replace("\\", "/"): hashlib.sha256(path.read_bytes()).hexdigest()
                             for path in paths},
            "physical_reply_diagnostics": dict(sorted(physical.items())),
            "invalid_json_stopped_at_output_cap": cap_invalid,
            "additional_reply_quality": {arm: dict(value) for arm, value in additional.items()},
            "pool_selection": selection, "collective_initial_to_pool": changes,
            "illustrative_pool_votes": illustrative_pools, "illustrative_saved_responses": cases,
            "limitations": ["Any-correct diagnostics consult private references and are not an executable selector.",
                            "Eligible wrong expressions do not distinguish internal reasoning from expression fidelity.",
                            "Examples are posthoc illustrations, not a representative blinded annotation sample.",
                            "No candidate, question or primary endpoint is dropped or changed."]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    data = (json.dumps(generate(), sort_keys=True, indent=2, allow_nan=False) + "\n").encode("utf-8")
    if args.check:
        if OUTPUT.read_bytes() != data:
            raise SystemExit("Saved exploratory diagnostics do not reproduce")
        print("Exploratory diagnostics reproduced; no inference or output changes.")
    else:
        OUTPUT.write_bytes(data)
        print(f"Saved exploratory diagnostics to {OUTPUT}; no inference.")


if __name__ == "__main__":
    main()
