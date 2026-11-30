"""Versioned transport recovery for the interrupted fresh-template study.

The frozen runner and parent evidence are never edited. Only isolated surrogate
code units in outgoing messages are rendered as JSON escapes before the original
context guard and dispatch. Journals, numerical evaluation and budgets retain
their original rules. Use this entry point for subsequent audits and resumes.
"""

import argparse
from contextlib import ExitStack, contextmanager
import json
import math
from pathlib import Path
import sys

from experiment_runtime import FileLock
from run_format_followup import atomic_json, canonical, digest, strict_json
from . import panel_runner, protocol, runner

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "config/fresh_structure_unicode_continuation.json"
DEFAULT_OUTPUT = runner.OUTPUT_ROOT / "windows-unicode-v2"
SIDECAR = "unicode-continuation.json"
REPORT = "unicode-continuation-summary.json"
IDENTIFIER = "fresh-structure-surrogate-escape-v1"
SOURCE_FILES = ("experiments/fresh_structure_study/unicode_continuation.py",
                "config/fresh_structure_unicode_continuation.json",
                "tools/resume_fresh_structure_study.ps1")
FROZEN_VERIFY_SOURCES = panel_runner.verify_sources


def escape_surrogates(text):
    """Leave valid Unicode identical; escape only unencodable code units."""
    return text.encode("utf-8", errors="backslashreplace").decode("utf-8")


def load_config():
    value = strict_json(CONFIG.read_text(encoding="utf-8"))
    if (value.get("continuation_id") != IDENTIFIER
            or value.get("source_run") != "results/fresh-structure-study/windows-v1"
            or value.get("default_output") != "results/fresh-structure-study/windows-unicode-v2"
            or value.get("prefix_calls") != {"panel-01": 3313, "panel-02": 3175}
            or value.get("escaping_rule") != "only_U+D800_through_U+DFFF_to_literal_lowercase_JSON_unicode_escape"
            or value.get("first_pending_call") != {"call_index": 3175, "panel_id": "panel-02",
                "question_id": "fresh-v1-units-09-02", "round": 1, "agent_id": 0, "arm": "communication"}):
        raise ValueError("Unexpected Unicode continuation amendment")
    return value


def recovery_sources():
    return {name: digest((ROOT / name).read_bytes()) for name in SOURCE_FILES}


def validate_output(path):
    output = runner.validate_output(path)
    parent = ROOT / load_config()["source_run"]
    if output == parent or output.is_relative_to(parent) or parent.is_relative_to(output):
        raise ValueError("Continuation must be separate from the immutable parent")
    return output


def verify_parent(config):
    parent = runner.validate_output(ROOT / config["source_run"])
    for name, binding in config["parent_files"].items():
        path = parent / name
        if (path.resolve() != path.absolute() or not path.resolve().is_relative_to(parent)
                or path.stat().st_size != binding["bytes"] or digest(path.read_bytes()) != binding["sha256"]):
            raise ValueError(f"Immutable interrupted parent changed: {name}")
    manifest = strict_json((parent / runner.MANIFEST).read_text(encoding="utf-8"))
    if manifest["status"] != "failed":
        raise ValueError("Expected the exact interrupted parent bundle")
    FROZEN_VERIFY_SOURCES(manifest)
    return parent, manifest


def metadata(sidecar):
    return {"continuation_id": IDENTIFIER, "sidecar": SIDECAR,
            "sidecar_sha256": digest((json.dumps(sidecar, indent=2, allow_nan=False) + "\n").encode("utf-8"))}


def verify_state(output, sidecar):
    """Check source pins, immutable parent, copied panel and journal prefixes."""
    output = validate_output(output)
    config = load_config()
    if (sidecar.get("continuation_id") != IDENTIFIER
            or canonical(sidecar.get("amendment")) != canonical(config)
            or sidecar.get("recovery_source_sha256") != recovery_sources()
            or sidecar.get("new_calls_at_amendment") != 0
            or sidecar.get("declared_before_remaining_inference") is not True):
        raise ValueError("Unicode amendment/source binding differs")
    sidecar_bytes = (output / SIDECAR).read_bytes()
    if strict_json(sidecar_bytes.decode("utf-8")) != sidecar or digest(sidecar_bytes) != metadata(sidecar)["sidecar_sha256"]:
        raise ValueError("Unicode continuation sidecar changed")
    parent, _ = verify_parent(config)
    binding = metadata(sidecar)
    for name in (runner.MANIFEST, "panel-02/run-manifest.json"):
        saved = strict_json((output / name).read_text(encoding="utf-8"))
        if saved.get("unicode_continuation") != binding:
            raise ValueError("Continuation manifest lost its amendment binding")
    original_child = strict_json((parent / "panel-02/run-manifest.json").read_text(encoding="utf-8"))
    continued_child = strict_json((output / "panel-02/run-manifest.json").read_text(encoding="utf-8"))
    inherited_segments = original_child.get("segments", [])
    segments = continued_child.get("segments", [])
    if segments[:len(inherited_segments)] != inherited_segments:
        raise ValueError("Inherited execution segments changed")
    boundary = config["prefix_calls"]["panel-02"]
    for segment in segments[len(inherited_segments):]:
        if segment.get("calls_before") != boundary:
            raise ValueError("Continuation segment does not start at the durable boundary")
        boundary = segment.get("calls_after", continued_child["calls_completed"])
    for name, expected in config["parent_files"].items():
        path = output / name
        if name.startswith("panel-01/"):
            data = path.read_bytes()
            if len(data) != expected["bytes"] or digest(data) != expected["sha256"]:
                raise ValueError(f"Completed copied panel changed: {name}")
        elif name.endswith(".jsonl"):
            with path.open("rb") as stream:
                prefix = stream.read(expected["bytes"])
            if digest(prefix) != expected["sha256"]:
                raise ValueError(f"Imported durable journal prefix changed: {name}")
    return config


@contextmanager
def engine_adapter(output, sidecar):
    """Scope the transport amendment; restore frozen module hooks on exit."""
    original_guard, original_sources = protocol.context_budget, panel_runner.verify_sources

    def guard(messages):
        for message in messages:
            message["content"] = escape_surrogates(message["content"])
        return original_guard(messages)

    def sources(manifest):
        original_sources(manifest)
        verify_state(output, sidecar)

    protocol.context_budget, panel_runner.verify_sources = guard, sources
    try:
        yield
    finally:
        protocol.context_budget, panel_runner.verify_sources = original_guard, original_sources


def _surrogate_count(value):
    if isinstance(value, str):
        return sum(0xD800 <= ord(char) <= 0xDFFF for char in value)
    if isinstance(value, dict):
        return sum(_surrogate_count(item) for item in value.values())
    if isinstance(value, list):
        return sum(_surrogate_count(item) for item in value)
    return 0


def continuation_report(output, sidecar):
    config = sidecar["amendment"]
    manifest = strict_json((output / runner.MANIFEST).read_text(encoding="utf-8"))
    panels = {}
    affected = []
    for panel_id, prefix in config["prefix_calls"].items():
        generations, _ = panel_runner.journal_records(output / panel_id / "generations.jsonl")
        for row in generations[prefix:]:
            if row["round"] > 0 and row["arm"] != "independent":
                count = _surrogate_count(strict_json(row["messages"][-1]["content"]))
                if count:
                    affected.append({key: row[key] for key in ("panel_id", "call_index", "question_id", "arm", "round", "agent_id")}
                                    | {"surrogate_code_units_escaped": count})
        panels[panel_id] = {"calls_imported": prefix, "total_durable_calls": len(generations),
                            "additional_durable_calls": len(generations) - prefix}
    return {"continuation_id": IDENTIFIER, "status": manifest["status"], "panels": panels,
            "imported_calls_are_not_new_inference": True, "parent_unchanged": True,
            "transport_escaped_calls": affected, "scoring_changed": False,
            "model_runtime_changed": False, "initial_failure_occurred_before_dispatch": True,
            "note": "Only otherwise unencodable surrogate code units become visible JSON escapes in outgoing messages; valid Unicode is identical. Actual returned token counts remain charged. Copied calls count once."}


def write_report(output, sidecar):
    atomic_json(output / REPORT, continuation_report(output, sidecar))


def prepare(output=DEFAULT_OUTPUT):
    output = validate_output(output)
    if output.exists():
        raise ValueError("Continuation already exists; use --resume or --analyze-run")
    config = load_config()
    parent, parent_manifest = verify_parent(config)
    plan = runner.load_plan()
    with ExitStack() as locks:
        locks.enter_context(FileLock(panel_runner.INFERENCE_LOCK))
        locks.enter_context(FileLock(parent / ".study.lock"))
        staging = output.with_name(output.name + ".preparing")
        if output.exists() or staging.exists():
            raise ValueError("Continuation destination or preparation staging directory already exists")
        # audit_bundle acquires each child lock while reconstructing its prefix.
        states, _ = runner.audit_bundle(parent, parent_manifest, plan)
        if {key: state["calls_completed"] for key, state in states.items()} != config["prefix_calls"]:
            raise ValueError("Parent call counts differ from the recovery boundary")
        child = strict_json((parent / "panel-02/run-manifest.json").read_text(encoding="utf-8"))
        if child.get("active_call") or child.get("request_outcome_uncertain"):
            raise ValueError("This amendment expects a failure before request dispatch")
        # Reproduce the failure before changing its prospective transport representation.
        rows, _ = panel_runner.journal_records(parent / "panel-02/answers.jsonl")
        try:
            protocol.next_call(plan["panel_plans"]["panel-02"], rows)
        except UnicodeEncodeError as exc:
            if ord(exc.object[exc.start]) != 0xDEDE:
                raise ValueError("Unexpected Unicode failure boundary") from exc
        else:
            raise ValueError("Expected pending-prompt Unicode failure did not reproduce")
        sidecar = {"continuation_id": IDENTIFIER, "prepared_at": panel_runner.now(),
                   "amendment": config, "recovery_source_sha256": recovery_sources(),
                   "new_calls_at_amendment": 0, "declared_before_remaining_inference": True}
        staging.mkdir(parents=True, exist_ok=False)
        for name in config["parent_files"]:
            destination = staging / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            with destination.open("xb") as stream:
                stream.write((parent / name).read_bytes())
                stream.flush()
                panel_runner.os.fsync(stream.fileno())
        atomic_json(staging / SIDECAR, sidecar)
        for name in (runner.MANIFEST, "panel-02/run-manifest.json"):
            saved = strict_json((staging / name).read_text(encoding="utf-8"))
            saved["unicode_continuation"] = metadata(sidecar)
            atomic_json(staging / name, saved)
        verify_state(staging, sidecar)
        with engine_adapter(staging, sidecar):
            call = protocol.next_call(plan["panel_plans"]["panel-02"], rows)
            if {key: call[key] for key in config["first_pending_call"]} != config["first_pending_call"]:
                raise ValueError("Continuation changed the next canonical call")
        write_report(staging, sidecar)
        staging.rename(output)
    return {"status": "prepared", "output_dir": str(output), "saved_calls_imported": 6488,
            "next_call_index": call["call_index"], "parent_unchanged": True, "model_calls": 0}


def audit(output=DEFAULT_OUTPUT):
    output = validate_output(output)
    with FileLock(output / ".unicode.lock"):
        sidecar = strict_json((output / SIDECAR).read_text(encoding="utf-8"))
        verify_state(output, sidecar)
        with engine_adapter(output, sidecar):
            result = runner.analyze_run(output)
        with FileLock(output / ".study.lock"):
            expected = continuation_report(output, sidecar)
            if not (output / REPORT).exists() or strict_json((output / REPORT).read_text(encoding="utf-8")) != expected:
                raise ValueError("Continuation report is pending; --resume regenerates it from saved evidence")
    return {**result, "continuation_id": IDENTIFIER, "parent_unchanged": True,
            "calls_imported": 6488, "calls_after_amendment": result["new_calls_completed"] - 6488,
            "transport_escaped_calls": len(expected["transport_escaped_calls"])}


def run(output=DEFAULT_OUTPUT, timeout=600):
    output = validate_output(output)
    with FileLock(output / ".unicode.lock"):
        sidecar = strict_json((output / SIDECAR).read_text(encoding="utf-8"))
        verify_state(output, sidecar)
        with engine_adapter(output, sidecar):
            manifest = strict_json((output / runner.MANIFEST).read_text(encoding="utf-8"))
            if manifest["status"] == "complete":
                # Recover a report interrupted after the final durable checkpoint.
                runner.analyze_run(output)
                with FileLock(output / ".study.lock"):
                    verify_state(output, sidecar)
                    write_report(output, sidecar)
                print("Completed continuation verified; no inference replayed.")
                return 0
            try:
                return runner.main(["--output-dir", str(output), "--resume", "--timeout", str(timeout)])
            finally:
                with FileLock(output / ".study.lock"):
                    verify_state(output, sidecar)
                    write_report(output, sidecar)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--timeout", type=float, default=600)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--prepare", action="store_true")
    mode.add_argument("--analyze-run", action="store_true")
    mode.add_argument("--resume", action="store_true")
    mode.add_argument("--pause", action="store_true")
    args = parser.parse_args(argv)
    try:
        if not math.isfinite(args.timeout) or args.timeout <= 0:
            raise ValueError("Timeout must be positive and finite")
        output = validate_output(args.output_dir)
        if args.prepare:
            result = prepare(output)
        elif args.analyze_run:
            result = audit(output)
        elif args.pause:
            sidecar = strict_json((output / SIDECAR).read_text(encoding="utf-8"))
            verify_state(output, sidecar)
            manifest = strict_json((output / runner.MANIFEST).read_text(encoding="utf-8"))
            if manifest["status"] == "complete":
                raise ValueError("Continuation already complete")
            (output / ".pause-request").touch(exist_ok=True)
            result = {"status": "pause_requested"}
        else:
            return run(output, args.timeout)
        print(json.dumps(result, indent=2, allow_nan=False))
        return 0
    except KeyboardInterrupt:
        print("Recovery interrupted; saved evidence remains available.", file=sys.stderr)
        return 130
    except runner.ERRORS as exc:
        print(f"Unicode continuation failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
