"""Run two fixed seed replications sequentially without altering the first pilot.

The child journals are authoritative. Bundle checkpoints can lag a completed
child after interruption; resume verifies and skips it rather than replaying it.
"""

import argparse
import copy
import json
import math
import os
from pathlib import Path
import sys

from experiment_runtime import FileLock, PauseController
from run_format_followup import atomic_json, canonical, digest, snapshot_hash, strict_json
from experiments.token_budget_pilot import runner as original_runner
from . import protocol, panel_runner, analysis

ROOT = Path(__file__).resolve().parents[2]
OUTPUT_ROOT = ROOT / "results/token-budget-replication"
DEFAULT_OUTPUT = OUTPUT_ROOT / "windows-v1"
MANIFEST = "replication-manifest.json"
REPORT_FILES = ("replication-summary.json", "replication-comparisons.csv", "replication-per-question.csv")
ERRORS = (OSError, ValueError, KeyError, TypeError, RuntimeError)


def load_original():
    reference = protocol.original_reference()
    directory = Path(reference["directory"])
    archive = Path(reference["archive_inventory_path"]).parent
    inventory_path = Path(reference["archive_inventory_path"])
    inventory = strict_json(inventory_path.read_text(encoding="utf-8"))
    inventory_rows = {row["archive_path"]: row for row in inventory["files"]}
    manifest = strict_json(Path(reference["manifest_path"]).read_text(encoding="utf-8"))
    paths = [directory / name for name in (*original_runner.JOURNALS, "run-manifest.json", *original_runner.REPORT_FILES)]
    bindings = {str(inventory_path): digest(inventory_path.read_bytes())}
    for path in paths:
        raw = path.read_bytes()
        entry = inventory_rows[path.relative_to(archive).as_posix()]
        if len(raw) != entry["bytes"] or digest(raw) != entry["sha256"]:
            raise ValueError(f"Preserved original evidence differs: {path.name}")
        bindings[str(path)] = digest(raw)
    original_runner.verify_sources(manifest)
    for name in original_runner.JOURNALS:
        raw = (directory / name).read_bytes()
        point = manifest["evidence_checkpoint"][name]
        if digest(raw) != point["sha256"] or len(raw.splitlines()) != point["records"]:
            raise ValueError("Original panel journal checkpoint differs")
    for name in original_runner.REPORT_FILES:
        if digest((directory / name).read_bytes()) != manifest["output_sha256"][name]:
            raise ValueError("Original panel report hash differs")
    summary = strict_json((directory / "summary.json").read_text(encoding="utf-8"))
    reference = {**reference, "source_sha256": bindings, "original_calls": 844,
                 "imported_generations": 0, "role": "descriptive_reference_only"}
    return reference, summary


def load_plan():
    panels = {panel: panel_runner.load_plan(panel) for panel in protocol.PANEL_IDS}
    reference, _ = load_original()
    sources = dict(reference["source_sha256"])
    for plan in panels.values():
        for name, value in plan["source_sha256"].items():
            if name in sources and sources[name] != value:
                raise ValueError("Panel plans disagree about a frozen source")
            sources[name] = value
    environments = [panel["execution_environment"] for panel in panels.values()]
    if any(canonical(value) != canonical(environments[0]) for value in environments[1:]):
        raise ValueError("Both additional panels must use the same amended runtime environment")
    return {"schema_version": 1, "replication_id": protocol.EXPERIMENT_ID,
            "configuration_snapshot": protocol.load_config(),
            "tasks_snapshot": copy.deepcopy(panels[protocol.PANEL_IDS[0]]["tasks_snapshot"]),
            "panel_ids": list(protocol.PANEL_IDS), "panel_plans": panels,
            "original_reference": reference, "source_sha256": sources,
            "runtime_amendment": copy.deepcopy(environments[0]),
            "primary_evidence": "two_new_panels_only_equal_panel_mean",
            "original_plus_two": "descriptive_not_reclassified_as_new_confirmation"}


def validate_output(path):
    candidate = Path(path).absolute()
    directory, root = candidate.resolve(), OUTPUT_ROOT.resolve()
    if directory != candidate or root != OUTPUT_ROOT.absolute():
        raise ValueError("Output must use a direct canonical path without links or junctions")
    if directory == root or not directory.is_relative_to(root):
        raise ValueError(f"Output must be a run folder beneath {root}")
    return directory


def verify_plan(manifest, plan):
    for key, value in plan.items():
        if canonical(manifest.get(key)) != canonical(value):
            raise ValueError(f"Replication snapshot/source binding differs: {key}")
    if manifest.get("snapshot_sha256") != snapshot_hash(plan):
        raise ValueError("Replication snapshot hash mismatch")
    panel_runner.verify_sources(manifest)


def inspect_panel(directory, panel_id, plan):
    if not directory.exists():
        return {"status": "not_started", "calls_completed": 0, "generations_saved": 0}, None
    with FileLock(directory / ".pilot.lock"):
        path = directory / "run-manifest.json"
        manifest = strict_json(path.read_text(encoding="utf-8"))
        generations, answers = panel_runner.audit_resume(directory, manifest, plan)
        state = {"status": manifest["status"], "calls_completed": len(answers),
                 "generations_saved": len(generations),
                 "pending_evaluation_recovery": len(generations) != len(answers)}
        summary = None
        if manifest["status"] == "complete":
            if len(answers) != len(generations) or protocol.next_call(plan, answers) is not None:
                raise ValueError("Completed child has incomplete token-budget endpoints")
            payloads = analysis.report_bytes(manifest, answers)
            if set(manifest.get("output_sha256", {})) != set(panel_runner.REPORT_FILES):
                raise ValueError("Completed child output inventory differs")
            for name, expected in payloads.items():
                actual = (directory / name).read_bytes()
                if actual != expected or digest(actual) != manifest["output_sha256"][name]:
                    raise ValueError(f"Saved panel report differs: {panel_id}/{name}")
            summary = strict_json(payloads["summary.json"].decode("utf-8"))
            state["manifest_sha256"] = digest(path.read_bytes())
        return state, summary


def audit_bundle(directory, manifest, plan):
    verify_plan(manifest, plan)
    states, summaries = {}, {}
    earlier_complete = True
    for panel_id in protocol.PANEL_IDS:
        child = directory / panel_id
        if child.exists() and not earlier_complete:
            raise ValueError("A later panel exists before the preceding panel completed")
        state, summary = inspect_panel(child, panel_id, plan["panel_plans"][panel_id])
        previous = manifest.get("panels", {}).get(panel_id, {})
        if previous.get("status") == "complete" and previous.get("manifest_sha256") != state.get("manifest_sha256"):
            raise ValueError("A previously completed panel checkpoint changed")
        states[panel_id] = state
        earlier_complete = state["status"] == "complete"
        if summary is not None:
            summaries[panel_id] = summary
    if manifest.get("status") == "complete":
        if len(summaries) != len(protocol.PANEL_IDS):
            raise ValueError("Completed replication is missing a completed panel")
        _, original = load_original()
        if canonical(manifest.get("input_binding")) != canonical(aggregate_binding(directory, plan)):
            raise ValueError("Replication report input binding differs")
        payloads = analysis.aggregate_bytes(manifest, summaries, original)
        if set(manifest.get("output_sha256", {})) != set(REPORT_FILES):
            raise ValueError("Replication output inventory differs")
        for name, expected in payloads.items():
            actual = (directory / name).read_bytes()
            if actual != expected or digest(actual) != manifest["output_sha256"][name]:
                raise ValueError(f"Saved replication report differs: {name}")
    return states, summaries


def aggregate_binding(directory, plan):
    return {"original_reference": copy.deepcopy(plan["original_reference"]),
            "new_panels": {panel_id: {
                "directory": str(directory / panel_id),
                "manifest_sha256": digest((directory / panel_id / "run-manifest.json").read_bytes()),
                "summary_sha256": digest((directory / panel_id / "summary.json").read_bytes())}
                for panel_id in protocol.PANEL_IDS}}


def finish_reports(directory, manifest, summaries, original):
    manifest["input_binding"] = aggregate_binding(directory, manifest)
    payloads = analysis.aggregate_bytes(manifest, summaries, original)
    if set(payloads) != set(REPORT_FILES):
        raise ValueError("Unexpected replication report inventory")
    for name, data in payloads.items():
        path = directory / name
        if path.exists():
            if path.read_bytes() != data:
                raise ValueError(f"Existing replication report differs: {name}")
        else:
            with path.open("xb") as output:
                output.write(data)
                output.flush()
                os.fsync(output.fileno())
    manifest["output_sha256"] = {name: digest(data) for name, data in payloads.items()}


def analyze_run(directory):
    directory = validate_output(directory)
    if not directory.is_dir():
        raise ValueError("Replication directory does not exist")
    with FileLock(directory / ".replication.lock"):
        manifest = strict_json((directory / MANIFEST).read_text(encoding="utf-8"))
        states, summaries = audit_bundle(directory, manifest, load_plan())
        return {"offline_audit": "passed", "status": manifest["status"],
                "panels": states, "completed_new_panels": len(summaries),
                "new_calls_completed": sum(state["calls_completed"] for state in states.values()),
                "original_calls_imported": 0,
                "aggregate_reproduced": manifest["status"] == "complete", "analysis_model_calls": 0}


def execute(directory, manifest, plan, states, summaries, timeout, pause):
    try:
        manifest.update(status="running", last_started_at=panel_runner.now())
        manifest.pop("error", None)
        atomic_json(directory / MANIFEST, manifest)
        for panel_id in protocol.PANEL_IDS:
            if pause.requested():
                manifest["status"] = "paused"
                return 2
            if states[panel_id]["status"] == "complete":
                print(f"{panel_id}: verified complete; skipping all saved inference")
                manifest.setdefault("panels", {})[panel_id] = states[panel_id]
                continue
            panel_runner.verify_sources(manifest)
            manifest["active_panel"] = panel_id
            atomic_json(directory / MANIFEST, manifest)
            child = directory / panel_id
            arguments = ["--panel", panel_id, "--output-dir", str(child), "--timeout", str(timeout)]
            if child.exists():
                arguments.append("--resume")
            print(f"Running {panel_id} ({protocol.PANEL_IDS.index(panel_id) + 1}/2 new panels)", flush=True)
            code = panel_runner.main(arguments)
            if code != 0:
                manifest["status"] = "paused" if code == 2 else "interrupted" if code == 130 else "failed"
                manifest["child_exit_code"] = code
                return code
            state, summary = inspect_panel(child, panel_id, plan["panel_plans"][panel_id])
            if state["status"] != "complete" or summary is None:
                raise ValueError("Child exited successfully without a completed panel")
            states[panel_id], summaries[panel_id] = state, summary
            manifest.setdefault("panels", {})[panel_id] = state
            manifest.pop("active_panel", None)
            atomic_json(directory / MANIFEST, manifest)
        panel_runner.verify_sources(manifest)
        _, original = load_original()
        finish_reports(directory, manifest, summaries, original)
        manifest.update(status="complete", finished_at=panel_runner.now())
        manifest.pop("active_panel", None)
        manifest.pop("child_exit_code", None)
        print("Both additional panels complete; replication reports saved.")
        return 0
    except KeyboardInterrupt:
        manifest.update(status="interrupted", error="Interrupted; resume audits child evidence before continuing")
        return 130
    except ERRORS as exc:
        manifest.update(status="failed", error=f"{type(exc).__name__}: {exc}")
        print(f"Replication stopped: {exc}", file=sys.stderr)
        return 1
    finally:
        manifest["updated_at"] = panel_runner.now()
        atomic_json(directory / MANIFEST, manifest)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--timeout", type=float, default=600)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--resume", action="store_true")
    mode.add_argument("--pause", action="store_true")
    mode.add_argument("--analyze-run", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.analyze_run:
            if args.output_dir:
                raise ValueError("--analyze-run accepts its saved directory directly")
            print(json.dumps(analyze_run(args.analyze_run), indent=2, allow_nan=False))
            return 0
        directory = validate_output(args.output_dir or DEFAULT_OUTPUT)
        if args.pause:
            manifest = strict_json((directory / MANIFEST).read_text(encoding="utf-8"))
            if manifest.get("status") == "complete":
                raise ValueError("Replication already complete")
            (directory / ".pause-request").touch(exist_ok=True)
            print("Pause requested; the active reply will be durably saved before stopping.")
            return 0
        if not math.isfinite(args.timeout) or args.timeout <= 0:
            raise ValueError("timeout must be positive and finite")
        if directory.exists() and not args.resume:
            raise ValueError("Output already exists; use --resume for this replication")
        plan = load_plan()
        if args.dry_run:
            panel_runner.verify_sources(plan)
            first = plan["panel_plans"][protocol.PANEL_IDS[0]]
            panel_runner.verify_hardware(first["execution_environment"]["hardware_snapshot"])
            print(json.dumps({"replication_id": plan["replication_id"], "output_dir": str(directory),
                              "panels": list(protocol.PANEL_IDS), "questions_per_panel": 20,
                              "new_initial_calls": 200, "minimum_new_calls": 800,
                              "maximum_new_calls_safety_bound": 9800,
                              "additional_token_floor_per_question_arm": 6000,
                              "seed_validation": first["seed_validation"],
                              "original_ollama_version": first["profile_reference"]["ollama_version"],
                              "effective_ollama_version": first["execution_environment"]["ollama_version"],
                              "original_comparison_runtime_confounded": True,
                              "primary": "two new panels only; original plus both descriptive",
                              "original_preserved": True, "original_calls_imported": 0,
                              "hardware_check": "passed", "service_contacted": False,
                              "model_calls": 0, "files_written": False}, indent=2, allow_nan=False))
            return 0
        if args.resume:
            manifest = strict_json((directory / MANIFEST).read_text(encoding="utf-8"))
            if manifest.get("status") == "complete":
                raise ValueError("Replication already complete; use --analyze-run, not another inference run")
            audit_bundle(directory, manifest, plan)
        first = plan["panel_plans"][protocol.PANEL_IDS[0]]
        identity = panel_runner.execution_identity(first)
        panel_runner.verify_runtime(panel_runner.PilotClient(timeout=args.timeout), identity)
        if not args.resume:
            directory.mkdir(parents=True, exist_ok=False)
        with FileLock(directory / ".replication.lock"), PauseController(directory / ".pause-request") as pause:
            if args.resume:
                manifest = strict_json((directory / MANIFEST).read_text(encoding="utf-8"))
                if manifest.get("status") == "complete":
                    raise ValueError("Replication already complete")
                states, summaries = audit_bundle(directory, manifest, plan)
            else:
                manifest = {**copy.deepcopy(plan), "snapshot_sha256": snapshot_hash(plan),
                            "status": "prepared", "started_at": panel_runner.now(), "panels": {}}
                atomic_json(directory / MANIFEST, manifest)
                states = {key: {"status": "not_started", "calls_completed": 0, "generations_saved": 0}
                          for key in protocol.PANEL_IDS}
                summaries = {}
            pause.clear_request()
            return execute(directory, manifest, plan, states, summaries, args.timeout, pause)
    except KeyboardInterrupt:
        print("Replication setup interrupted; existing evidence is preserved.", file=sys.stderr)
        return 130
    except ERRORS as exc:
        print(f"Replication setup/resume failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
