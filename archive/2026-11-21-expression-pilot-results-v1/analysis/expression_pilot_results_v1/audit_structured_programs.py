"""Reproduce the independent, offline structured-output diagnostic audit.

Run with Python 3.10+: python -B analysis/expression_pilot_results_v1/audit_structured_programs.py
Add --check to compare deterministic bytes against structured_program_audit.json.
No experiment code is imported, no model is called, and no primary score is changed.
"""

import argparse
from collections import Counter
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re
import statistics


ROOT = Path(__file__).resolve().parents[2]
OUTPUT = Path(__file__).with_name("structured_program_audit.json")
INPUTS = [
    "results/expression-fidelity-pilot/windows-v1/answers.jsonl",
    "results/expression-fidelity-pilot/windows-v1/generations.jsonl",
    "results/expression-fidelity-pilot/windows-v1/run-manifest.json",
    "config/full_benchmark.json",
    "config/expression_fidelity_pilot.json",
    "experiments/expression_pilots/protocol.py",
    "calculator.py",
]
NUMBER = re.compile(r"(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)\Z")
REF_ERROR = "Every reference must point strictly backward"
LITERAL_ERROR = "Literal must use calculator plain-number grammar and 64-character bound"
ROOT_ERROR = "Every node must be reachable from the final root node"
LENGTH_ERROR = "Expanded expression exceeds the 1000-character calculator limit"
FLAGS = ("invalid_literals", "invalid_references", "self_references", "forward_references",
         "negative_references", "out_of_range_references", "unreachable_nodes")


def histogram(items):
    return dict(sorted(Counter(items).items()))


def stats(items):
    return {"n": len(items), "sum": sum(items), "mean": statistics.mean(items),
            "median": statistics.median(items), "min": min(items), "max": max(items)}


def typed_program(prediction):
    if not isinstance(prediction, dict) or set(prediction) != {"explanation", "program"}:
        return False
    if not isinstance(prediction["explanation"], str) or not isinstance(prediction["program"], list):
        return False
    for node in prediction["program"]:
        if not isinstance(node, dict):
            return False
        kind = node.get("kind")
        if kind == "literal":
            if set(node) != {"kind", "value"} or not isinstance(node["value"], str):
                return False
        elif kind == "unary":
            if set(node) != {"kind", "op", "arg"} or node["op"] not in ("+", "-") or type(node["arg"]) is not int:
                return False
        elif kind == "binary":
            if (set(node) != {"kind", "op", "left", "right"} or node["op"] not in ("+", "-", "*", "/")
                    or type(node["left"]) is not int or type(node["right"]) is not int):
                return False
        else:
            return False
    return True


def inspect(program, reference_offset=0):
    """Independent full scan; overlapping defects are retained rather than short-circuited."""
    result = {key: [] for key in FLAGS}
    result.update(node_count=len(program), reference_count=0, uses_reference_zero=False,
                  first_failure=None, expanded_root_expression=None, oversized_expansions=[])
    dependencies, expansions = [], []
    for index, node in enumerate(program):
        if node["kind"] == "literal":
            refs = []
            value = node["value"]
            valid = len(value) <= 64 and NUMBER.fullmatch(value) is not None
            expression = value if valid else None
            if not valid:
                result["invalid_literals"].append({"node": index, "value": value})
                result["first_failure"] = result["first_failure"] or LITERAL_ERROR
        else:
            fields = ["arg"] if node["kind"] == "unary" else ["left", "right"]
            refs = [node[field] - reference_offset for field in fields]
            for field, ref in zip(fields, refs):
                detail = {"node": index, "field": field, "reference": ref}
                result["reference_count"] += 1
                result["uses_reference_zero"] |= ref == 0
                for name, condition in (
                    ("invalid_references", ref < 0 or ref >= index),
                    ("self_references", ref == index),
                    ("forward_references", ref > index),
                    ("negative_references", ref < 0),
                    ("out_of_range_references", ref >= len(program)),
                ):
                    if condition:
                        result[name].append(detail)
            if any(ref < 0 or ref >= index for ref in refs):
                result["first_failure"] = result["first_failure"] or REF_ERROR
                expression = None
            elif any(expansions[ref] is None for ref in refs):
                expression = None
            elif node["kind"] == "unary":
                expression = "(" + node["op"] + expansions[refs[0]] + ")"
            else:
                expression = "(" + expansions[refs[0]] + node["op"] + expansions[refs[1]] + ")"
        if expression is not None and len(expression) > 1000:
            result["oversized_expansions"].append(index)
            result["first_failure"] = result["first_failure"] or LENGTH_ERROR
            expression = None
        dependencies.append(refs)
        expansions.append(expression)
    reachable, pending = set(), [len(program) - 1] if program else []
    while pending:
        index = pending.pop()
        if 0 <= index < len(program) and index not in reachable:
            reachable.add(index)
            pending.extend(dependencies[index])
    result["unreachable_nodes"] = sorted(set(range(len(program))) - reachable)
    if not 1 <= len(program) <= 199:
        result["first_failure"] = "Program must contain 1 through 199 nodes"
    elif result["unreachable_nodes"]:
        result["first_failure"] = result["first_failure"] or ROOT_ERROR
    result["expanded_root_expression"] = expansions[-1] if expansions else None
    result["construction_valid"] = result["first_failure"] is None
    return result


def prefix_nodes(content):
    """Read complete emitted nodes only; never close or repair the truncated JSON."""
    match = re.search(r'"program"\s*:\s*\[', content)
    if match is None:
        return []
    position, nodes, decoder = match.end(), [], json.JSONDecoder()
    while position < len(content):
        while position < len(content) and (content[position].isspace() or content[position] == ","):
            position += 1
        try:
            node, position = decoder.raw_decode(content, position)
        except json.JSONDecodeError:
            break
        if not isinstance(node, dict):
            break
        nodes.append(node)
    return nodes


def root_subgraph_diagnostic(program, audit, offset=0):
    """Hypothetical pruning only. Exact arithmetic here is NOT primary rescoring."""
    ignored = set(audit["unreachable_nodes"])
    valid = (bool(program) and not audit["oversized_expansions"]
             and not any(item["node"] not in ignored for item in audit["invalid_references"])
             and not any(item["node"] not in ignored for item in audit["invalid_literals"]))
    result = {"hypothetically_constructible": valid, "ignored_node_count": len(ignored)}
    if not valid:
        return result

    def evaluate(index):
        node = program[index]
        if node["kind"] == "literal":
            return Fraction(node["value"])
        if node["kind"] == "unary":
            value = evaluate(node["arg"] - offset)
            return -value if node["op"] == "-" else value
        left, right = evaluate(node["left"] - offset), evaluate(node["right"] - offset)
        if node["op"] == "+":
            return left + right
        if node["op"] == "-":
            return left - right
        if node["op"] == "*":
            return left * right
        return left / right

    result["hypothetical_expression"] = audit["expanded_root_expression"]
    try:
        result["independent_exact_fraction"] = str(evaluate(len(program) - 1))
    except ZeroDivisionError:
        result["independent_arithmetic_error"] = "Division by zero"
    return result


def make_audit():
    records = [json.loads(line) for line in (ROOT / INPUTS[0]).read_text(encoding="utf-8").splitlines() if line]
    tasks = {task["id"]: task for task in json.loads((ROOT / "config/full_benchmark.json").read_text(encoding="utf-8"))["tasks"]}
    structured = [row for row in records if row["profile"] == "structured_expression"]
    per_output = []
    for row in structured:
        item = {"call_index": row["call_index"], "question_id": row["question_id"], "agent_id": row["agent_id"],
                "stored_status": row["response"]["status"], "stored_compiler_error": row["response"].get("compiler_error"),
                "done_reason": row["raw"]["done_reason"], "output_tokens": row["raw"]["eval_count"]}
        content = row["raw"]["message"]["content"]
        try:
            prediction = json.loads(content)
        except json.JSONDecodeError as error:
            nodes = prefix_nodes(content)
            prefix = inspect(nodes)
            item.update(independent_json_valid=False,
                        independent_parse_error={"message": error.msg, "line": error.lineno, "column": error.colno},
                        complete_prefix_node_count=len(nodes),
                        prefix_invalid_references=prefix["invalid_references"],
                        prefix_invalid_literals=prefix["invalid_literals"],
                        prefix_note="Complete emitted nodes only; no repair and no presumed final root.")
        else:
            schema_valid = typed_program(prediction)
            item.update(independent_json_valid=True, independent_schema_valid=schema_valid)
            if not schema_valid:
                raise ValueError(f"Unexpected independently malformed schema at call {row['call_index']}")
            program = prediction["program"]
            audit, rebased = inspect(program), inspect(program, 1)
            prune = root_subgraph_diagnostic(program, audit)
            rebase_prune = root_subgraph_diagnostic(program, rebased, 1)
            gold = tasks[row["question_id"]]["gold_fraction"]
            for diagnostic in (prune, rebase_prune):
                if "independent_exact_fraction" in diagnostic:
                    diagnostic["diagnostic_gold_equality_only"] = diagnostic["independent_exact_fraction"] == gold
            question_numbers = set(re.findall(r"[0-9]+(?:\.[0-9]+)?", row["messages"][1]["content"]))
            item.update(independent_audit=audit,
                        stored_first_failure_matches=audit["first_failure"] == item["stored_compiler_error"],
                        has_literal_node=any(node["kind"] == "literal" for node in program),
                        root_kind=program[-1]["kind"] if program else None,
                        out_of_range_reference_matches_question_number=any(str(ref["reference"]) in question_numbers for ref in audit["out_of_range_references"]),
                        diagnostic_only={"subtract_one_from_all_references": rebased,
                                         "prune_unused_nodes": prune,
                                         "subtract_one_and_prune": rebase_prune})
        per_output.append(item)
    complete = [item for item in per_output if item["independent_json_valid"]]
    capped = [item for item in per_output if not item["independent_json_valid"]]
    def calls(predicate):
        return [item["call_index"] for item in complete if predicate(item)]
    examples = {1: "Root node zero references itself and a later node; fraction strings are invalid literals.",
                2: "Node one references node three, node three references itself, and final literal 3 orphans the computation.",
                5: "Literal And is invalid; 15 nodes are unreachable; actual root subgraph is (2*2), not the correct expression in the prose.",
                6: "References 6 and 7 exceed the five-node array; references also point forward.",
                94: "Only orphan failure: final literal 0.85 disconnects all thirteen prior nodes; its value is 17/20 versus gold 2/51.",
                113: "Pruning would leave literal 3, the sole diagnostic gold match; this is a manually evaluated answer, not a faithful setup.",
                154: "Single binary node uses left=38/right=60 as operand values instead of indices; no literal nodes and no 71 operand.",
                157: "Single binary node uses left=71/right=60 as operand values instead of indices and omits 38 minutes.",
                197: "Only orphan failure: final literal 9 disconnects eight earlier nodes; gold is 32400/481."}
    costs = {}
    for profile in ("current_format", "structured_expression"):
        rows = [row for row in records if row["profile"] == profile]
        costs[profile] = {
            "input_tokens": stats([row["raw"]["prompt_eval_count"] for row in rows]),
            "output_tokens": stats([row["raw"]["eval_count"] for row in rows]),
            "request_seconds": stats([row["elapsed_seconds"] for row in rows]),
            "loading_seconds": stats([row["raw"]["load_duration"] / 1e9 for row in rows]),
            "decode_seconds": stats([row["raw"]["eval_duration"] / 1e9 for row in rows]),
            "stop_reasons": histogram(row["raw"]["done_reason"] for row in rows),
            "max_prompt_plus_output_tokens": max(row["raw"]["prompt_eval_count"] + row["raw"]["eval_count"] for row in rows),
            "over_60_word_explanations": sum(row["response"].get("explanation_words", 0) is not None and row["response"].get("explanation_words", 0) > 60 for row in rows),
        }
    return {
        "audit_version": 1,
        "scope": "Independent standard-library offline diagnostics of all 100 structured outputs; no model calls or primary score changes.",
        "input_sha256": {name: hashlib.sha256((ROOT / name).read_bytes()).hexdigest() for name in INPUTS},
        "method": {"independence": "No experiment/compiler/calculator modules are imported. JSON, schema, graph, literal and exact rational checks are implemented here.",
                   "contract": "Unsigned plain-number literals <=64 characters; 1..199 nodes; zero-based strictly backward indices; final root reaches all nodes; expanded text <=1000 characters.",
                   "counterfactual_warning": "Reference rebasing and pruning are diagnostic hypothetical transformations only. They do not alter answers.jsonl, comparisons, eligibility, correctness, or primary scoring. Arithmetic comparisons after pruning do not check all calculator resource limits or provenance.",
                   "unreachable_warning": "Overlapping unreachable-node counts scan the stated root graph even when other references are invalid; only two programs have reachability as their sole construction defect.",
                   "partial_json": "For cap failures only complete already-emitted node objects are inspected. Missing JSON is never completed."},
        "summary": {
            "structured_outputs": len(structured), "complete_typed_programs": len(complete),
            "invalid_json_outputs": len(capped),
            "independently_valid_complete_programs": sum(item["independent_audit"]["construction_valid"] for item in complete),
            "first_failure_reasons": histogram(item["independent_audit"]["first_failure"] for item in complete),
            "first_failure_matches": sum(item["stored_first_failure_matches"] for item in complete),
            "first_failure_mismatch_calls": calls(lambda item: not item["stored_first_failure_matches"]),
            "overlapping_program_defect_counts": {key: sum(bool(item["independent_audit"][key]) for item in complete) for key in FLAGS},
            "overlapping_occurrence_counts": {key: sum(len(item["independent_audit"][key]) for item in complete) for key in FLAGS},
            "programs_using_reference_zero": sum(item["independent_audit"]["uses_reference_zero"] for item in complete),
            "programs_without_literal_node": sum(not item["has_literal_node"] for item in complete),
            "out_of_range_programs_matching_question_number": sum(item["out_of_range_reference_matches_question_number"] for item in complete),
            "root_kinds": histogram(item["root_kind"] for item in complete),
            "program_node_stats": stats([item["independent_audit"]["node_count"] for item in complete]),
            "capped_calls": [item["call_index"] for item in capped],
            "capped_outputs_with_already_invalid_backward_references": sum(bool(item["prefix_invalid_references"]) for item in capped),
            "zero_based_all_references_valid_calls": calls(lambda item: not item["independent_audit"]["invalid_references"]),
            "rebased_all_references_valid_calls": calls(lambda item: not item["diagnostic_only"]["subtract_one_from_all_references"]["invalid_references"]),
            "rebased_complete_construction_valid_calls": calls(lambda item: item["diagnostic_only"]["subtract_one_from_all_references"]["construction_valid"]),
            "prune_only_hypothetically_constructible_calls": calls(lambda item: item["diagnostic_only"]["prune_unused_nodes"]["hypothetically_constructible"]),
            "prune_only_diagnostic_gold_match_calls": calls(lambda item: item["diagnostic_only"]["prune_unused_nodes"].get("diagnostic_gold_equality_only", False)),
            "rebase_and_prune_hypothetically_constructible_calls": calls(lambda item: item["diagnostic_only"]["subtract_one_and_prune"]["hypothetically_constructible"]),
            "rebase_and_prune_diagnostic_gold_match_calls": calls(lambda item: item["diagnostic_only"]["subtract_one_and_prune"].get("diagnostic_gold_equality_only", False)),
        },
        "cost_and_cap_metadata": costs,
        "representative_cases": [{"call_index": index, "reason": reason,
                                  "question_id": next(row["question_id"] for row in structured if row["call_index"] == index),
                                  "program": next(row["response"]["program"] for row in structured if row["call_index"] == index)}
                                 for index, reason in examples.items()],
        "per_output": per_output,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Compare deterministic output without writing it")
    args = parser.parse_args()
    report = make_audit()
    content = (json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False) + "\n").encode("utf-8")
    if args.check:
        if not OUTPUT.is_file() or OUTPUT.read_bytes() != content:
            raise SystemExit("FAIL: saved diagnostic JSON differs from independent recomputation")
        print("PASS: all 100 outputs independently re-audited; diagnostic JSON matches byte-for-byte")
    else:
        OUTPUT.write_bytes(content)
        print(f"Wrote {OUTPUT.relative_to(ROOT).as_posix()}")
    print(json.dumps(report["summary"], sort_keys=True))


if __name__ == "__main__":
    main()
