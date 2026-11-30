"""Independent saved-reply replication audit; no experiment modules or model calls.

--check reproduces the deterministic JSON without altering any experimental file.
The first-ten pool is explicitly posthoc and never replaces a primary endpoint.
"""

import argparse
from collections import Counter
from datetime import datetime, timedelta, timezone
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import random
import statistics

ROOT = Path(__file__).resolve().parents[2]
BUNDLE = "results/token-budget-replication/windows-v1"
PATHS = {"panel-01": "results/token-budget-pilot/windows-v1",
         "panel-02": BUNDLE + "/panel-02", "panel-03": BUNDLE + "/panel-03"}
NEW = ("panel-02", "panel-03")
ARMS = ("communication", "self_revision", "independent")
PAIRS = (("communication", "self_revision"), ("communication", "independent"),
         ("self_revision", "independent"))
ENDPOINTS = ("budget_pool", "first_new_panel", "latest_complete_panel", "posthoc_first_ten_pool")
OUTPUT = Path(__file__).with_name("quant_audit.json")


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def value(row, task):
    response = row["response"]
    if not all(response.get(k) is True for k in
               ("eligible", "json_valid", "required_fields_valid", "calculator_success")):
        return None
    result = Fraction(response["computed_fraction"])
    assert not task["probability"] or 0 <= result <= 1
    return result


def vote(rows, task):
    vals = [value(row, task) for row in rows]
    counts = Counter(v for v in vals if v is not None)
    high = max(counts.values(), default=0)
    winners = [v for v, n in counts.items() if n == high]
    answer = winners[0] if len(winners) == 1 else None
    gold = Fraction(task["gold_fraction"])
    return {"answer": str(answer) if answer is not None else None,
            "correct": answer is not None and answer == gold,
            "votes": {str(v): n for v, n in sorted(counts.items())},
            "candidate_count": len(rows), "eligible_outputs": sum(v is not None for v in vals),
            "correct_outputs": sum(v == gold for v in vals)}


def cost(rows):
    return {"calls": len(rows), "input_tokens": sum(r["raw"]["prompt_eval_count"] for r in rows),
            "output_tokens": sum(r["raw"]["eval_count"] for r in rows),
            "total_tokens": sum(r["raw"]["prompt_eval_count"] + r["raw"]["eval_count"] for r in rows),
            "request_seconds": sum(r["elapsed_seconds"] for r in rows),
            "loading_seconds": sum(r["raw"]["load_duration"] for r in rows) / 1e9}


def distribution(items):
    values = list(items)
    return {"n": len(values), "min": min(values), "max": max(values),
            "median": statistics.median(values), "mean": statistics.mean(values), "sum": sum(values)}


def percentile(items, p):
    values = sorted(items)
    position = (len(values) - 1) * p
    lo, hi = math.floor(position), math.ceil(position)
    return values[lo] + (values[hi] - values[lo]) * (position - lo)


def balanced(tasks, flags, indices):
    families = {}
    for i in indices:
        families.setdefault(tasks[i]["family"], []).append(flags[i])
    return sum(sum(v) / len(v) for v in families.values()) / len(families)


def group_draws(tasks):
    grouped = {}
    for i, task in enumerate(tasks):
        grouped.setdefault(task["family"], {}).setdefault(task["group_id"], []).append(i)
    assert len(grouped) == 4 and sum(map(len, grouped.values())) == 12
    rng = random.Random(20261121)
    for _ in range(2000):
        indices = []
        for family in sorted(grouped):
            groups = grouped[family]
            names = sorted(groups)
            for _ in names:
                indices.extend(groups[rng.choice(names)])
        yield indices


def audit_panel(panel_id):
    path = PATHS[panel_id]
    manifest, report = read(path + "/run-manifest.json"), read(path + "/summary.json")
    answers = [json.loads(line) for line in (ROOT / path / "answers.jsonl").read_text().splitlines()]
    generations = [json.loads(line) for line in (ROOT / path / "generations.jsonl").read_text().splitlines()]
    assert manifest["status"] == "complete"
    assert len(answers) == len(generations) == manifest["calls_completed"] == manifest["generations_saved"]
    assert [r["call_index"] for r in answers] == list(range(len(answers)))
    for generation, answer in zip(generations, answers):
        assert generation["raw"] == answer["raw"] and generation["messages"] == answer["messages"]
        assert type(answer["raw"]["prompt_eval_count"]) is int and answer["raw"]["prompt_eval_count"] > 0
        assert type(answer["raw"]["eval_count"]) is int and 0 <= answer["raw"]["eval_count"] <= 1024
    tasks = manifest["tasks_snapshot"]
    by_id = {t["id"]: t for t in tasks}
    outcomes, budgets, matches = {}, [], 0
    for task in tasks:
        qrows = [r for r in answers if r["question_id"] == task["id"]]
        initial = [r for r in qrows if r["arm"] == "shared"]
        assert len(initial) == 5
        new = {arm: [r for r in qrows if r["arm"] == arm] for arm in ARMS}
        target = max(6000, *(cost(rows[:5])["total_tokens"] for rows in new.values()))
        results = {("shared", "shared_initial"): vote(initial, task)}
        for arm, rows in new.items():
            count = len(rows) // 5
            assert cost(rows)["total_tokens"] >= target > cost(rows[:-1])["total_tokens"]
            for endpoint, candidates in (("budget_pool", initial + rows), ("first_new_panel", rows[:5]),
                    ("latest_complete_panel", rows[(count - 1) * 5:count * 5]),
                    ("posthoc_first_ten_pool", initial + rows[:5])):
                results[arm, endpoint] = vote(candidates, task)
        for key, outcome in results.items():
            outcomes[task["id"], *key] = outcome
            if key[1].startswith("posthoc"):
                continue
            saved = next(row for row in report["per_question"] if row["question_id"] == task["id"]
                         and (row["arm"], row["endpoint"]) == key)
            assert all(outcome[k] == saved[k] for k in outcome), (panel_id, task["id"], key)
            matches += 1
        spending = {arm: cost(rows)["total_tokens"] for arm, rows in new.items()}
        budgets.append({"question_id": task["id"], "family": task["family"], "group_id": task["group_id"],
            "target": target, "additional_tokens": spending,
            "overshoot_tokens": {arm: spending[arm] - target for arm in ARMS},
            "local_spending_gap": max(spending.values()) / min(spending.values()) - 1,
            "local_gap_exceeds_10_percent": (max(spending.values()) - min(spending.values())) * 10 > min(spending.values()),
            "new_calls": {arm: len(rows) for arm, rows in new.items()},
            "partial_panel_calls": {arm: len(rows) % 5 for arm, rows in new.items()}})
    endpoints = {}
    initial_flags = [outcomes[t["id"], "shared", "shared_initial"]["correct"] for t in tasks]
    for arm, endpoint in [("shared", "shared_initial"), *[(a, e) for a in ARMS for e in ENDPOINTS]]:
        rows = [outcomes[t["id"], arm, endpoint] for t in tasks]
        endpoints[f"{arm}:{endpoint}"] = {
            "correct_questions": sum(row["correct"] for row in rows),
            "abstentions": sum(row["answer"] is None for row in rows),
            "correct_question_ids": [t["id"] for t, row in zip(tasks, rows) if row["correct"]],
            "by_family": {f: sum(row["correct"] for t, row in zip(tasks, rows) if t["family"] == f)
                          for f in sorted({t["family"] for t in tasks})},
            "gains_over_R0": [t["id"] for t, row, old in zip(tasks, rows, initial_flags) if row["correct"] and not old],
            "losses_from_R0": [t["id"] for t, row, old in zip(tasks, rows, initial_flags) if not row["correct"] and old]}
    arm_diagnostics = {}
    for arm in ARMS:
        new = [r for r in answers if r["arm"] == arm]
        correct = sum(value(r, by_id[r["question_id"]]) == Fraction(by_id[r["question_id"]]["gold_fraction"]) for r in new)
        available = [t["id"] for t in tasks if outcomes[t["id"], arm, "budget_pool"]["correct_outputs"] > 0]
        arm_diagnostics[arm] = {"additional_cost": cost(new), "new_correct_outputs": correct,
            "new_output_accuracy": correct / len(new), "new_output_weighting": "descriptive_output_weighted",
            "oracle_candidate_availability_questions": available,
            "oracle_candidate_availability_count": len(available)}
    physical = cost(answers)
    assert physical["total_tokens"] == report["physical_generation_cost"]["total_tokens"]
    status = Counter(row["response"]["status"] for row in answers)
    status["eligible_correct"] = sum(value(r, by_id[r["question_id"]]) == Fraction(by_id[r["question_id"]]["gold_fraction"]) for r in answers)
    status["eligible_wrong"] = status["eligible"] - status["eligible_correct"]
    times = {name: manifest.get(name) for name in ("started_at", "updated_at")}
    times["local_timezone"] = "America/New_York (UTC-05:00 on these November dates)"
    for name in ("started_at", "updated_at"):
        times[name + "_eastern"] = datetime.fromisoformat(times[name]).astimezone(timezone(timedelta(hours=-5))).isoformat()
    return {"panel_id": panel_id, "runtime": manifest["ollama_version"], "model_digest": manifest["model_digest"],
            "hardware_snapshot": manifest["hardware_snapshot"], "physical_cost": physical,
            "loading_fraction": physical["loading_seconds"] / physical["request_seconds"],
            "initial_cost": cost([r for r in answers if r["arm"] == "shared"]),
            "physical_status_counts": dict(status),
            "output_cap_stops": sum(r["raw"].get("done_reason") == "length" for r in answers),
            "request_costs_complete": report["cost_accounting_complete"], "times": times,
            "matched_endpoint_rows": matches, "endpoints": endpoints, "arms": arm_diagnostics,
            "budget_target_distribution": distribution(b["target"] for b in budgets),
            "local_gap_distribution": distribution(b["local_spending_gap"] for b in budgets),
            "questions_with_local_gap_above_10_percent": [b["question_id"] for b in budgets if b["local_gap_exceeds_10_percent"]],
            "per_question_budgets": budgets}, outcomes, tasks


def build():
    aggregate = read(BUNDLE + "/replication-summary.json")
    panels, results, tasks = {}, {}, None
    for panel in PATHS:
        panels[panel], results[panel], panel_tasks = audit_panel(panel)
        assert tasks is None or tasks == panel_tasks
        tasks = panel_tasks
    assert len({p["model_digest"] for p in panels.values()}) == 1
    assert all(panels[p]["hardware_snapshot"] == panels["panel-01"]["hardware_snapshot"] for p in NEW)
    assert [panels[p]["runtime"] for p in PATHS] == ["0.40.16", "0.40.17", "0.40.17"]
    draws = list(group_draws(tasks))
    paired = []
    for endpoint in ("budget_pool", "first_new_panel"):
        for left, right in PAIRS:
            flags = {p: {arm: [results[p][t["id"], arm, endpoint]["correct"] for t in tasks]
                         for arm in (left, right)} for p in NEW}
            def difference(indices):
                return sum(balanced(tasks, flags[p][left], indices) - balanced(tasks, flags[p][right], indices)
                           for p in NEW) / len(NEW)
            samples = [difference(indices) for indices in draws]
            point, interval = difference(range(20)), [percentile(samples, .025), percentile(samples, .975)]
            saved = next(row for row in aggregate["primary"]["paired_comparisons"]
                         if row["contrast"] == left + "_minus_" + right and row["endpoint"] == endpoint)
            metric = saved["metrics"]["family_balanced_accuracy_difference"]
            assert abs(point - metric["estimate"]) < 1e-12
            assert all(abs(x-y) < 1e-12 for x, y in zip(interval, metric["interval_95"]))
            discordance = {p: {"gains": [t["id"] for t, a, b in zip(tasks, flags[p][left], flags[p][right]) if a and not b],
                               "losses": [t["id"] for t, a, b in zip(tasks, flags[p][left], flags[p][right]) if not a and b]}
                           for p in NEW}
            paired.append({"contrast": left + "_minus_" + right, "endpoint": endpoint,
                           "estimate": point, "interval_95": interval, "per_panel_discordance": discordance})
    input_paths = []
    for path in PATHS.values():
        input_paths += [path + "/" + name for name in ("run-manifest.json", "generations.jsonl", "answers.jsonl", "summary.json")]
    input_paths += [BUNDLE + "/replication-manifest.json", BUNDLE + "/replication-summary.json",
                    "config/full_benchmark.json", "config/token_budget_replication.json",
                    "config/token_budget_replication_environment.json"]
    bindings = [{"path": path, "bytes": (ROOT/path).stat().st_size,
                 "sha256": hashlib.sha256((ROOT/path).read_bytes()).hexdigest()} for path in input_paths]
    new_cost = {key: sum(panels[p]["physical_cost"][key] for p in NEW) for key in panels[NEW[0]]["physical_cost"]}
    assert new_cost["calls"] == aggregate["new_physical_generation_cost"]["calls"] == 1711
    assert new_cost["total_tokens"] == aggregate["new_physical_generation_cost"]["total_tokens"] == 843445
    return {"analysis_id": "token-budget-replication-results-v1-independent-quant-audit",
            "scope": "saved_replies_only_no_model_calls_no_primary_retuning",
            "source_bindings": bindings,
            "method": "No experiment modules imported. Exact-value plurality, token stopping, costs and shared-group two-panel bootstrap independently reproduced.",
            "posthoc_warnings": {"first_ten_pool": "Unplanned shared-R0-plus-first-five diagnostic; not the primary or a newly selected cheap policy.",
                                 "oracle_availability": "Uses gold offline only, not a deployable voter or new judge."},
            "canonical_endpoint_rows_matched": sum(p["matched_endpoint_rows"] for p in panels.values()),
            "runtime_comparability": {"original": "0.40.16", "both_new_panels": "0.40.17",
                "model_digest_and_hardware_unchanged": True, "within_new_panel_three_arm_runtime_matched": True,
                "original_to_new_seed_and_runtime_effects_not_isolated": True},
            "new_only_physical_cost": new_cost,
            "all_three_unique_calls": sum(p["physical_cost"]["calls"] for p in panels.values()),
            "new_only_paired_collective_bootstrap": paired,
            "panels": panels,
            "new_only_budget_equivalence": aggregate["budget_equivalence"],
            "original_gain_recurrence": aggregate["original_gain_recurrence"],
            "inference_limit": "Twelve inspected structural groups, two new fixed seed panels; neither forty nor sixty question-panel outcomes are independent fresh questions."}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    data = (json.dumps(build(), sort_keys=True, indent=2, allow_nan=False) + "\n").encode("utf-8")
    if args.check:
        assert OUTPUT.read_bytes() == data, "Independent saved-data audit differs"
        print("PASS: 600 endpoint rows and six new-only paired collective intervals independently reproduced; JSON matches")
    else:
        OUTPUT.write_bytes(data)
        print(f"Wrote {OUTPUT}: {len(data)} bytes")


if __name__ == "__main__":
    main()
