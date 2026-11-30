"""Independent saved-data audit; no model calls or changes to frozen scores.

Run from any directory with Python 3.10+. --check compares deterministic JSON.
The first-ten pool is a posthoc diagnostic, not a replacement primary endpoint.
"""

import argparse
from collections import Counter
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import random
import statistics

ROOT = Path(__file__).resolve().parents[2]
RUN = "results/token-budget-pilot/windows-v1"
OUTPUT = Path(__file__).with_name("quant_audit.json")
ARMS = ("communication", "self_revision", "independent")
INPUTS = [f"{RUN}/{name}" for name in ("generations.jsonl", "answers.jsonl", "run-manifest.json", "summary.json")]
INPUTS += ["config/full_benchmark.json", "config/token_budget_pilot.json", "config/token_budget_environment.json"]


def vote(records, task):
    values = []
    for row in records:
        response = row["response"]
        value = Fraction(response["computed_fraction"]) if all(response.get(k) is True for k in
            ("eligible", "json_valid", "required_fields_valid", "calculator_success")) else None
        if value is not None and task["probability"]:
            assert 0 <= value <= 1
        values.append(value)
    counts = Counter(value for value in values if value is not None)
    high = max(counts.values(), default=0)
    leaders = [value for value, count in counts.items() if count == high]
    chosen = leaders[0] if len(leaders) == 1 else None
    return {"answer": str(chosen) if chosen is not None else None,
            "correct": chosen is not None and chosen == Fraction(task["gold_fraction"]),
            "votes": {str(k): v for k, v in sorted(counts.items())},
            "candidate_count": len(records), "eligible_outputs": len(values) - values.count(None),
            "correct_outputs": sum(value == Fraction(task["gold_fraction"]) for value in values)}


def cost(records):
    return {"calls": len(records),
            "input_tokens": sum(r["raw"]["prompt_eval_count"] for r in records),
            "output_tokens": sum(r["raw"]["eval_count"] for r in records),
            "total_tokens": sum(r["raw"]["prompt_eval_count"] + r["raw"]["eval_count"] for r in records),
            "request_seconds": sum(r["elapsed_seconds"] for r in records),
            "loading_seconds": sum(r["raw"]["load_duration"] for r in records) / 1e9}


def distribution(values):
    values = list(values)
    return {"n": len(values), "min": min(values), "median": statistics.median(values),
            "max": max(values), "mean": statistics.mean(values), "sum": sum(values)}


def percentile(values, p):
    values = sorted(values)
    index = (len(values) - 1) * p
    low, high = math.floor(index), math.ceil(index)
    return values[low] + (values[high] - values[low]) * (index - low)


def balanced(tasks, flags, indices):
    groups = {}
    for i in indices:
        groups.setdefault(tasks[i]["family"], []).append(flags[i])
    return statistics.mean(statistics.mean(values) for values in groups.values())


def build():
    manifest = json.loads((ROOT / RUN / "run-manifest.json").read_text())
    report = json.loads((ROOT / RUN / "summary.json").read_text())
    tasks = manifest["tasks_snapshot"]
    generations = [json.loads(line) for line in (ROOT / RUN / "generations.jsonl").read_text().splitlines()]
    answers = [json.loads(line) for line in (ROOT / RUN / "answers.jsonl").read_text().splitlines()]
    assert len(answers) == len(generations) == 844
    assert [r["call_index"] for r in answers] == list(range(844))
    assert [r["call_index"] for r in generations] == list(range(844))
    for raw, evaluated in zip(generations, answers):
        assert raw["raw"] == evaluated["raw"]
        assert raw["messages"] == evaluated["messages"]
        assert type(raw["raw"]["prompt_eval_count"]) is int and raw["raw"]["prompt_eval_count"] > 0
        assert type(raw["raw"]["eval_count"]) is int and 0 <= raw["raw"]["eval_count"] <= 1024
    bindings = [{"path": name, "bytes": (ROOT / name).stat().st_size,
                 "sha256": hashlib.sha256((ROOT / name).read_bytes()).hexdigest()} for name in INPUTS]
    task_lookup = {t["id"]: t for t in tasks}
    independent = {}
    budgets = []
    matched_report_rows = 0
    for task in tasks:
        qid = task["id"]
        initial = [r for r in answers if r["question_id"] == qid and r["arm"] == "shared"]
        new = {arm: [r for r in answers if r["question_id"] == qid and r["arm"] == arm] for arm in ARMS}
        first_cost = {arm: cost(rows[:5])["total_tokens"] for arm, rows in new.items()}
        target = max(6000, *first_cost.values())
        results = {("shared", "shared_initial"): vote(initial, task)}
        for arm, rows in new.items():
            whole = len(rows) // 5
            for endpoint, candidates in (("budget_pool", initial + rows), ("first_new_panel", rows[:5]),
                    ("latest_complete_panel", rows[(whole - 1) * 5:whole * 5]),
                    ("posthoc_first_ten_pool", initial + rows[:5])):
                results[arm, endpoint] = vote(candidates, task)
            assert cost(rows)["total_tokens"] >= target
            assert cost(rows[:-1])["total_tokens"] < target
        for (arm, endpoint), result in results.items():
            independent[qid, arm, endpoint] = result
            if endpoint.startswith("posthoc"):
                continue
            stored = next(row for row in report["per_question"] if row["question_id"] == qid
                          and row["arm"] == arm and row["endpoint"] == endpoint)
            for key in result:
                assert stored[key] == result[key], (qid, arm, endpoint, key)
            matched_report_rows += 1
        spends = {arm: cost(rows)["total_tokens"] for arm, rows in new.items()}
        budgets.append({"question_id": qid, "family": task["family"], "group_id": task["group_id"],
            "target": target, "first_panel_tokens": first_cost,
            "actual_additional_tokens": spends,
            "overshoot_tokens": {arm: spends[arm] - target for arm in ARMS},
            "max_relative_spending_gap": max(spends.values()) / min(spends.values()) - 1,
            "new_calls": {arm: len(rows) for arm, rows in new.items()},
            "complete_panels": {arm: len(rows) // 5 for arm, rows in new.items()},
            "partial_panel_calls": {arm: len(rows) % 5 for arm, rows in new.items()}})
    endpoints = {}
    initial_flags = [independent[t["id"], "shared", "shared_initial"]["correct"] for t in tasks]
    for arm in ARMS:
        for endpoint in ("budget_pool", "first_new_panel", "latest_complete_panel", "posthoc_first_ten_pool"):
            cases = [independent[t["id"], arm, endpoint] for t in tasks]
            wins = [task for task, row in zip(tasks, cases) if row["correct"]]
            endpoints[arm + ":" + endpoint] = {
                "correct_questions": len(wins), "abstentions": sum(r["answer"] is None for r in cases),
                "correct_question_ids": [t["id"] for t in wins],
                "gains_over_R0": [t["id"] for t, r, old in zip(tasks, cases, initial_flags) if r["correct"] and not old],
                "losses_from_R0": [t["id"] for t, r, old in zip(tasks, cases, initial_flags) if not r["correct"] and old],
                "by_family": {family: sum(row["correct"] for t, row in zip(tasks, cases) if t["family"] == family)
                              for family in sorted({t["family"] for t in tasks})}}
    # Reproduce the group-resampling design independently, without importing the
    # experiment's analysis, protocol or calculator modules.
    families = {}
    for i, task in enumerate(tasks):
        families.setdefault(task["family"], {}).setdefault(task["group_id"], []).append(i)
    rng = random.Random(20261121)
    draws = []
    for _ in range(2000):
        indices = []
        for family in sorted(families):
            names = sorted(families[family])
            for _ in names:
                indices.extend(families[family][rng.choice(names)])
        draws.append(indices)
    paired = []
    for endpoint in ("budget_pool", "first_new_panel"):
        for left, right in (("communication", "self_revision"), ("communication", "independent"),
                            ("self_revision", "independent")):
            a = [independent[t["id"], left, endpoint]["correct"] for t in tasks]
            b = [independent[t["id"], right, endpoint]["correct"] for t in tasks]
            diffs = [balanced(tasks, a, indices) - balanced(tasks, b, indices) for indices in draws]
            interval = [percentile(diffs, .025), percentile(diffs, .975)]
            saved = next(c for c in report["paired_comparisons"] if c["endpoint"] == endpoint
                         and c["contrast"] == left + "_minus_" + right)
            assert all(abs(x-y) < 1e-12 for x, y in zip(interval,
                saved["metrics"]["family_balanced_accuracy_difference"]["interval_95"]))
            gains = [t for t, x, y in zip(tasks, a, b) if x and not y]
            losses = [t for t, x, y in zip(tasks, a, b) if not x and y]
            paired.append({"contrast": left + "_minus_" + right, "endpoint": endpoint,
                "estimate": balanced(tasks, a, range(20)) - balanced(tasks, b, range(20)),
                "interval_95": interval, "gains": [t["id"] for t in gains], "losses": [t["id"] for t in losses],
                "gain_groups": sorted({t["group_id"] for t in gains}),
                "loss_groups": sorted({t["group_id"] for t in losses})})
    initial = [r for r in answers if r["arm"] == "shared"]
    physical = cost(answers)
    arms = {}
    for arm in ARMS:
        rows = [r for r in answers if r["arm"] == arm]
        c = cost(rows)
        arms[arm] = {"additional_cost": c, "logical_cost": cost(initial + rows),
            "new_response_correct_count": sum(vote([row], task_lookup[row["question_id"]])["correct"] for row in rows),
            "new_response_accuracy": sum(vote([row], task_lookup[row["question_id"]])["correct"] for row in rows) / len(rows),
            "individual_accuracy_scope": "Output-weighted descriptive rate; variable counts and correlated revisions are not independent replicates.",
            "mean_tokens_per_new_call": c["total_tokens"] / c["calls"],
            "mean_request_seconds_per_new_call": c["request_seconds"] / c["calls"],
            "loading_fraction_of_request_seconds": c["loading_seconds"] / c["request_seconds"],
            "input_share_of_additional_tokens": c["input_tokens"] / c["total_tokens"],
            "overshoot_tokens": distribution(row["overshoot_tokens"][arm] for row in budgets),
            "new_calls_per_question": distribution(row["new_calls"][arm] for row in budgets),
            "partial_panel_questions": sum(row["partial_panel_calls"][arm] > 0 for row in budgets)}
    different = [{"question_id": task["id"],
                  "communication": independent[task["id"], "communication", "budget_pool"]["answer"],
                  "independent": independent[task["id"], "independent", "budget_pool"]["answer"]}
                 for task in tasks if independent[task["id"], "communication", "budget_pool"]["answer"]
                 != independent[task["id"], "independent", "budget_pool"]["answer"]]
    return {"analysis_id": "token-budget-results-v1-independent-quant-audit", "source_bindings": bindings,
        "scope": "saved_data_only_no_new_model_calls_no_rescoring_or_primary_selection",
        "method": "Independent exact-value plurality, cost sums and paired whole-group bootstrap; no experiment modules imported.",
        "posthoc_first_ten_warning": "The shared-initial plus first-five-new pool is an unplanned diagnostic; not a replacement endpoint or a new budget comparison.",
        "canonical_report_rows_independently_matched": matched_report_rows,
        "physical_cost": physical, "initial_cost": cost(initial),
        "loading_fraction_of_all_request_seconds": physical["loading_seconds"] / physical["request_seconds"],
        "budget_target_distribution": distribution(row["target"] for row in budgets),
        "raised_target_questions": [row["question_id"] for row in budgets if row["target"] > 6000],
        "per_question_max_spending_gap": distribution(row["max_relative_spending_gap"] for row in budgets),
        "questions_exceeding_10_percent_local_spending_gap": [row["question_id"] for row in budgets
            if (max(row["actual_additional_tokens"].values()) - min(row["actual_additional_tokens"].values())) * 10
            > min(row["actual_additional_tokens"].values())],
        "arm_costs": arms, "endpoints": endpoints, "paired_collective_bootstrap": paired,
        "per_question_budgets": budgets,
        "communication_independent_primary_answer_agreement": {"same": 20 - len(different), "different": different,
            "same_correct_question_set": True,
            "warning": "Identical correct-question indicators do not imply identical final answers or general equivalence."},
        "primary_self_only_successes": [{"question_id": t["id"], "group_id": t["group_id"], "family": t["family"],
            "gold_fraction": t["gold_fraction"],
            "votes": {arm: independent[t["id"], arm, "budget_pool"] for arm in ARMS}}
            for t in tasks if independent[t["id"], "self_revision", "budget_pool"]["correct"]
            and not independent[t["id"], "communication", "budget_pool"]["correct"]]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    data = (json.dumps(build(), sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
    if args.check:
        assert OUTPUT.read_bytes() == data, "Diagnostic JSON differs from independent recomputation"
        print("PASS: 200 endpoint rows and six paired collective bootstrap intervals independently reproduced; JSON matches")
    else:
        OUTPUT.write_bytes(data)
        print(f"Wrote {OUTPUT}: {len(data)} bytes")


if __name__ == "__main__":
    main()
