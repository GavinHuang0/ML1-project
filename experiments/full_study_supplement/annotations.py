"""Source-linked qualitative review and descriptive transition counts; no inference."""

import argparse
from collections import Counter, defaultdict
import csv
from fractions import Fraction
import hashlib
import io
import json
from pathlib import Path
import sys

from calculator import evaluate_expression
from experiments.full_study_v2.runner import analyze_run as audit_study


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_SOURCE = ROOT / "results/full-experiment/study-v2"
DEFAULT_OUTPUT = ROOT / "results/full-study-supplement/annotations-v1"
REVIEWS = (ROOT / "analysis/full_study_v2_annotations/reasoning_evidence.json",
           ROOT / "analysis/full_study_v2_annotations/algebra_units.json")
ARMS = ("communication", "self_revision")
LABELS = {"conceptual_setup_error", "conditioning_or_evidence_error",
          "explanation_expression_mismatch", "transcription_or_operator_error",
          "delivery_or_expression_syntax_failure", "probability_range_failure",
          "numerical_approximation_error",
          "harmful_revision", "beneficial_revision", "correct_preservation",
          "correct_minority_adoption", "ambiguous_formulation_error", "no_issue"}


def json_bytes(value):
    return (json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def identity(row):
    return row["question_id"], row["arm"], row["round"], row["agent_id"]


def is_correct(row, task):
    response = row["response"]
    return bool(response["eligible"] and Fraction(response["computed_fraction"]) == Fraction(task["gold_fraction"]))


def preceding(row, lookup):
    if row["round"] == 0:
        return None
    return lookup[(row["question_id"], "shared_initial" if row["round"] == 1 else row["arm"],
                   row["round"] - 1, row["agent_id"])]


def selected_tasks(tasks):
    groups = defaultdict(list)
    for task in tasks:
        groups[task["group_id"]].append(task)
    return sorted((min(group, key=lambda task: task["id"]) for group in groups.values()), key=lambda task: task["id"])


def validate_reviews(tasks, answers, reviews):
    """Check quotes, panel coverage, linked transitions and numerical corrections."""
    task_map = {task["id"]: task for task in tasks}
    lookup = {identity(row): row for row in answers}
    expected = {task["id"] for task in selected_tasks(tasks)}
    questions = [question for review in reviews for question in review["questions"]]
    if len(questions) != len(expected) or {q["question_id"] for q in questions} != expected:
        raise ValueError("Review sample must contain exactly the first question from every structural group")
    annotations = []
    for question in sorted(questions, key=lambda item: item["question_id"]):
        task = task_map[question["question_id"]]
        if (question["family"], question["group_id"]) != (task["family"], task["group_id"]):
            raise ValueError("Review question metadata differs from the saved task")
        if evaluate_expression(question["correct_formulation"]["expression"]) != Fraction(task["gold_fraction"]):
            raise ValueError("Reviewer formulation does not calculate to the exact reference")
        positions = question["reviewed_positions"]
        actual = {(p["arm"], p["round"], p["agent_id"], p["call_index"]) for p in positions}
        required = {(r["arm"], r["round"], r["agent_id"], r["call_index"])
                    for r in answers if r["question_id"] == task["id"]}
        if len(positions) != len(required) or actual != required:
            raise ValueError("Review must identify every unique saved position in its question panel")
        seen = set()
        for annotation in question["annotations"]:
            key = identity(annotation)
            if key in seen or key[0] != task["id"]:
                raise ValueError("Duplicate or wrong-question qualitative annotation")
            seen.add(key)
            row = lookup[key]
            response = row["response"]
            if annotation["call_index"] != row["call_index"]:
                raise ValueError("Annotation call index differs from saved evidence")
            for name in ("explanation", "expression", "computed_fraction", "eligible"):
                if annotation[name] != response[name]:
                    raise ValueError(f"Annotation {name} differs from the saved response")
            correct = is_correct(row, task)
            if type(annotation["correct"]) is not bool or annotation["correct"] != correct:
                raise ValueError("Annotation must preserve the original exact numerical score")
            if not annotation["labels"] or not set(annotation["labels"]) <= LABELS:
                raise ValueError("Unknown or missing annotation label")
            if annotation["confidence"] not in {"high", "medium", "low"}:
                raise ValueError("Unknown qualitative confidence")
            for name in ("evidence", "selection_reason", "proposed_fix", "caveat"):
                if not isinstance(annotation[name], str) or not annotation[name].strip():
                    raise ValueError(f"Annotation needs a substantive {name}")
            previous = preceding(row, lookup)
            if previous is not None:
                linked = annotation.get("previous_record")
                if not isinstance(linked, dict) or any(linked.get(name) != previous[name]
                                                     for name in ("arm", "round", "agent_id", "call_index")):
                    raise ValueError("Revision annotation must link the same agent's actual preceding response")
                previous_correct = is_correct(previous, task)
                if "harmful_revision" in annotation["labels"] and not (previous_correct and not correct):
                    raise ValueError("Harmful-revision label contradicts exact scores")
                if "beneficial_revision" in annotation["labels"] and not (not previous_correct and correct):
                    raise ValueError("Beneficial-revision label contradicts exact scores")
            elif annotation.get("previous_record") is not None:
                raise ValueError("Initial answer cannot have a preceding response")
            correction = annotation.get("corrected_expression")
            if correction is not None and evaluate_expression(correction) != Fraction(task["gold_fraction"]):
                raise ValueError("Illustrative correction does not calculate to the exact reference")
            annotations.append(annotation)
    return sorted(questions, key=lambda q: q["question_id"]), annotations


def transition_counts(tasks, answers):
    """All test replies, separate from the selected qualitative examples."""
    task_map = {task["id"]: task for task in tasks}
    lookup = {identity(row): row for row in answers}
    counts = defaultdict(Counter)
    matches = []
    for row in answers:
        if row["round"] == 0:
            continue
        task = task_map[row["question_id"]]
        previous = preceding(row, lookup)
        was, now = is_correct(previous, task), is_correct(row, task)
        event = ("correct" if was else "incorrect") + "_to_" + ("correct" if now else "incorrect")
        for family in ("all", task["family"]):
            counter = counts[(row["arm"], row["round"], family)]
            counter["transitions"] += 1
            counter[event] += 1
            counter["eligible_now"] += int(row["response"]["eligible"])
            counter["ineligible_now"] += int(not row["response"]["eligible"])
        if row["arm"] == "communication" and was != now:
            value = row["response"]["computed_fraction"] if row["response"]["eligible"] else None
            peers = [lookup[(row["question_id"], "shared_initial" if row["round"] == 1 else row["arm"],
                             row["round"] - 1, peer)] for peer in row["peer_ids"]]
            matched = [peer["agent_id"] for peer in peers if value is not None and peer["response"]["eligible"]
                       and Fraction(peer["response"]["computed_fraction"]) == Fraction(value)]
            matches.append({"question_id": row["question_id"], "family": task["family"],
                            "round": row["round"], "agent_id": row["agent_id"], "call_index": row["call_index"],
                            "event": event, "matching_previous_peer_ids": matched,
                            "matches_previous_peer_value": bool(matched), "current_answer": value})
    rows = []
    fields = ("transitions", "correct_to_correct", "correct_to_incorrect", "incorrect_to_correct",
              "incorrect_to_incorrect", "eligible_now", "ineligible_now")
    for (arm, round_index, family), counter in sorted(counts.items()):
        rows.append({"arm": arm, "round": round_index, "family": family,
                     **{name: counter[name] for name in fields}})
    match_totals = []
    for event in ("correct_to_incorrect", "incorrect_to_correct"):
        subset = [row for row in matches if row["event"] == event]
        match_totals.append({"event": event, "transitions": len(subset),
                             "matches_previous_peer_value": sum(row["matches_previous_peer_value"] for row in subset)})
    return rows, matches, match_totals


def csv_bytes(rows):
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue().encode("utf-8")


def source_files(source, reviews):
    study = json.loads((source / "study-manifest.json").read_text(encoding="utf-8"))
    files = {str(path.resolve()): digest(path) for path in source.rglob("*")
             if path.is_file() and path.suffix in {".json", ".jsonl", ".csv"}}
    for name, expected in study["source_sha256"].items():
        if digest(name) != expected:
            raise ValueError("Frozen study input differs")
        files[name] = expected
    for path in (*reviews, Path(__file__), ROOT / "calculator.py"):
        files[str(path.resolve())] = digest(path)
    return dict(sorted(files.items()))


def create_payload(source, review_paths):
    reviews = [json.loads(path.read_text(encoding="utf-8")) for path in review_paths]
    for review in reviews:
        if review.get("schema_version") != 1:
            raise ValueError("Unsupported review schema")
    phase = source / "phases/test"
    tasks = json.loads((phase / "run-manifest.json").read_text(encoding="utf-8"))["tasks_snapshot"]
    answers = [json.loads(line) for line in (phase / "answers.jsonl").read_text(encoding="utf-8").splitlines()]
    questions, annotations = validate_reviews(tasks, answers, reviews)
    transitions, matches, totals = transition_counts(tasks, answers)
    counts = Counter(label for row in annotations for label in set(row["labels"]))
    payload = {"schema_version": 1, "scope": "posthoc_supplementary_qualitative_review_of_inspected_test_data",
               "analysis_model_calls": 0, "original_scores_modified": False,
               "sampling": "Lexicographically first task ID within each test structural group; outcomes not used to choose question panels.",
               "reviewer_type": "assistant-assisted qualitative annotation; no human inter-rater reliability established",
               "reviewed_questions": len(questions), "reviewed_structural_groups": len(questions),
               "reviewed_unique_generations": sum(len(q["reviewed_positions"]) for q in questions),
               "deeply_annotated_records": len(annotations),
               "annotation_label_counts": dict(sorted(counts.items())),
               "annotation_count_interpretation": "Selected errors/transitions and contrasting correct records; labels overlap and are not population error rates.",
               "reviewers": [review["reviewer"] for review in reviews], "questions": questions,
               "all_test_transition_counts": transitions, "communication_peer_value_matches": totals,
               "peer_match_interpretation": "Exact agreement with a previously exposed peer value is observable; it does not prove copying or a causal mechanism.",
               "limitations": ["Posthoc qualitative descriptions; no scorer or model change.",
                               "A numerically valid suggested correction is an illustration, not a tested intervention.",
                               "Conceptual versus transcription labels can remain ambiguous; confidence is qualitative.",
                               "Rounds and agents are dependent; transition counts are descriptive."]}
    lines = ["# Saved-error and revision annotations", "",
             f"Reviewed {len(questions)} questions / structural groups and {payload['reviewed_unique_generations']} unique saved replies; {len(annotations)} records receive detailed annotations.", "",
             "One first-ID question per test group; within-panel examples deliberately include errors, transitions and correct contrasts. This is assistant-assisted qualitative review, not an unbiased error-rate estimate or an independent human grading study. Original exact numerical scores remain unchanged.", "",
             "## All-test transitions (separate from qualitative sample)", "",
             "| Branch | Round | Correct → incorrect | Incorrect → correct |", "| --- | ---: | ---: | ---: |"]
    for row in transitions:
        if row["family"] == "all":
            lines.append(f"| {row['arm']} | {row['round']} | {row['correct_to_incorrect']} | {row['incorrect_to_correct']} |")
    lines.extend(["", "Exact previous-peer value matches are recorded separately; matching does not establish causation.", ""])
    for question in questions:
        task = next(task for task in tasks if task["id"] == question["question_id"])
        lines.extend([f"## {task['id']}", "", task["prompt"], "",
                      f"Exact reference: `{task['gold_fraction']}`. Valid illustrative formulation: `{question['correct_formulation']['expression']}`.",
                      "", question["correct_formulation"]["derivation"], ""])
        for arm in ARMS:
            lines.append(f"- {arm}: {question['trajectory_notes'][arm]}")
        lines.append("")
        for record in question["annotations"]:
            lines.extend([f"### {record['arm']}, R{record['round']}, agent {record['agent_id']}, call {record['call_index']}", "",
                          f"Source: `phases/test/answers.jsonl`, line {record['call_index'] + 1}; question ID and call identity are checked against the saved record.", "",
                          f"- Selection: {record['selection_reason']}",
                          f"- Saved explanation: {record['explanation']}",
                          f"- Saved expression: `{record['expression']}` → `{record['computed_fraction']}`; eligible={record['eligible']}, exact correct={record['correct']}.",
                          f"- Labels: {', '.join(record['labels'])}; confidence: {record['confidence']}.",
                          f"- Observable evidence: {record['evidence']}",
                          f"- Mechanism hypothesis: {record.get('mechanism_hypothesis') or 'Not inferred.'}",
                          f"- Proposed fix: {record['proposed_fix']}",
                          f"- Illustrative corrected expression: `{record.get('corrected_expression')}`.",
                          f"- Limit: {record['caveat']}", ""])
    return {"annotations.json": json_bytes(payload), "transitions.csv": csv_bytes(transitions),
            "peer_value_matches.csv": csv_bytes(matches), "annotated_cases.md": ("\n".join(lines) + "\n").encode("utf-8")}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-run", type=Path, default=DEFAULT_SOURCE)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--analyze-run", type=Path)
    args = parser.parse_args(argv)
    try:
        directory = (args.analyze_run or args.output_dir).resolve()
        if not directory.is_relative_to((ROOT / "results/full-study-supplement").resolve()) or directory.is_symlink():
            raise ValueError("Annotation outputs must use a new directory under results/full-study-supplement")
        if args.analyze_run:
            manifest = json.loads((directory / "run-manifest.json").read_text(encoding="utf-8"))
            source, reviews = Path(manifest["source_run"]), [Path(path) for path in manifest["review_inputs"]]
        else:
            if directory.exists():
                raise ValueError("Output already exists; use --analyze-run for read-only verification")
            source, reviews = args.source_run.resolve(), list(REVIEWS)
        before = source_files(source, reviews)
        audit = audit_study(source)
        if audit["offline_audit"] != "passed" or audit["status"] != "complete":
            raise ValueError("Completed-study replay must pass")
        outputs = create_payload(source, reviews)
        if before != source_files(source, reviews):
            raise ValueError("Source/review inputs changed while analyzing")
        hashes = {name: hashlib.sha256(data).hexdigest() for name, data in outputs.items()}
        if args.analyze_run:
            if manifest["input_sha256"] != before or manifest["output_sha256"] != hashes:
                raise ValueError("Annotation input/output identity differs")
            for name, data in outputs.items():
                if (directory / name).read_bytes() != data:
                    raise ValueError("Saved annotation report does not reproduce")
        else:
            directory.mkdir(parents=True)
            for name, data in outputs.items():
                (directory / name).write_bytes(data)
            manifest = {"schema_version": 1, "status": "complete", "source_run": str(source),
                        "review_inputs": [str(path) for path in reviews], "input_sha256": before,
                        "output_sha256": hashes, "source_audit": audit, "analysis_model_calls": 0}
            (directory / "run-manifest.json").write_bytes(json_bytes(manifest))
        payload = json.loads(outputs["annotations.json"])
        print(json.dumps({"status": "verified" if args.analyze_run else "complete", "source_audit": "passed",
                          "reviewed_questions": payload["reviewed_questions"],
                          "reviewed_unique_generations": payload["reviewed_unique_generations"],
                          "deeply_annotated_records": payload["deeply_annotated_records"],
                          "analysis_model_calls": 0, "output_dir": str(directory)}, indent=2))
        return 0
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"Annotation analysis failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
