"""Explicit Windows-build continuation, preserving the frozen 900-call parent.

The frozen engine's hardware_snapshot remains its immutable parent reference.
This independently bound adapter records and enforces the effective environment
for the appended suffix. It never relaxes arbitrary hardware/source checks.
"""

import argparse
from contextlib import contextmanager
import copy
import hashlib
import json
import math
from pathlib import Path
import sys

from experiment_runtime import FileLock, PauseController, hardware_identity
from . import runner as engine


ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "config/fault_os_continuation.json"
DEFAULT_OUTPUT = ROOT / "results/fault-identification-pilot/windows-os26300-v2"
SIDECAR = "environment-continuation.json"
IDENTIFIER = "fault-identification-os26300-continuation-v1"
SOURCE_FILES = (Path(__file__), ROOT / "tools/resume_fault_identification_pilot.ps1", CONFIG)
PARENT_NAMES = ("run-manifest.json", "generations.jsonl", "answers.jsonl")
ORIGINAL_PLATFORM = "Windows-11-10.0.26200-SP0"
AMENDED_PLATFORM = "Windows-11-10.0.26300-SP0"


def json_bytes(value):
    return (json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def validate_environment_change(original, amended):
    if not isinstance(original, dict) or not isinstance(amended, dict) or set(original) != set(amended):
        raise ValueError("Hardware field inventory must remain unchanged")
    changes = {key for key in set(original) | set(amended) if original.get(key) != amended.get(key)}
    if (changes != {"platform"} or original.get("platform") != ORIGINAL_PLATFORM
            or amended.get("platform") != AMENDED_PLATFORM):
        raise ValueError("Only the explicitly declared Windows build 26200 -> 26300 change is allowed")
    return {"platform": {"before": original["platform"], "after": amended["platform"]}}


def load_amendment(config_path=None):
    config = json.loads(Path(config_path or CONFIG).read_text(encoding="utf-8"))
    if (config.get("schema_version") != 1 or config.get("continuation_id") != IDENTIFIER
            or config.get("pilot") != "fault_identification"
            or (config.get("prefix_calls"), config.get("planned_total_calls"), config.get("remaining_calls")) != (900, 1300, 400)
            or set(config.get("parent_files", {})) != set(PARENT_NAMES)):
        raise ValueError("Unexpected continuation identity, prefix or call budget")
    changes = validate_environment_change(config["original_hardware"], config["amended_hardware"])
    if config.get("allowed_change") != changes:
        raise ValueError("Amendment changed-field declaration differs")
    parent = (ROOT / config["source_run"]).resolve()
    if parent != (ROOT / "results/fault-identification-pilot/windows-v1").resolve():
        raise ValueError("Continuation must preserve the named original fault pilot")
    return config


def validate_output(path):
    output = engine.validate_output(Path(path), "fault_identification")
    if output == (ROOT / "results/fault-identification-pilot/windows-v1").resolve():
        raise ValueError("Continuation cannot overwrite the original run")
    return output


def verify_parent(config):
    parent = (ROOT / config["source_run"]).resolve()
    for name, expected in config["parent_files"].items():
        path = parent / name
        if path.stat().st_size != expected["bytes"] or sha(path) != expected["sha256"]:
            raise ValueError(f"Original parent evidence changed: {name}")
    manifest = json.loads((parent / "run-manifest.json").read_text(encoding="utf-8"))
    if (manifest["status"] != "paused" or manifest["calls_completed"] != 900
            or manifest["generations_saved"] != 900 or manifest.get("active_call")
            or manifest.get("request_outcome_uncertain") or (parent / "failed-schema.json").exists()
            or manifest["hardware_snapshot"] != config["original_hardware"]):
        raise ValueError("Parent must be the exact clean paused 900/900 checkpoint")
    return parent, manifest


def new_sources():
    return {str(path.resolve()): sha(path) for path in SOURCE_FILES}


def verify_effective_hardware(config):
    observed = hardware_identity()
    if observed != config["amended_hardware"]:
        raise ValueError("Hardware differs from the explicitly amended 26300 environment: "
                         + json.dumps({"expected": config["amended_hardware"], "observed": observed}, sort_keys=True))


def metadata(sidecar_path, sidecar):
    return {"continuation_id": IDENTIFIER, "sidecar": SIDECAR, "sidecar_sha256": sha(sidecar_path),
            "mixed_environment": True, "hardware_snapshot_role": "immutable_parent_reference_only",
            "prefix_calls": sidecar["amendment"]["prefix_calls"],
            "effective_suffix_hardware": sidecar["amendment"]["amended_hardware"]}


def verify_state(output, sidecar, manifest, allow_segment_recovery=False):
    config = load_amendment()
    if (sidecar.get("amendment") != config or sidecar.get("continuation_id") != IDENTIFIER
            or sidecar.get("schema_version") != 1 or sidecar.get("new_calls_at_amendment") != 0
            or sidecar.get("amendment_declared_before_remaining_inference") is not True):
        raise ValueError("Continuation sidecar differs from the explicit amendment")
    if sidecar.get("recovery_source_sha256") != new_sources():
        raise ValueError("Continuation source/config/launcher changed")
    if manifest.get("environment_continuation") != metadata(output / SIDECAR, sidecar):
        raise ValueError("Legacy checkpoint does not bind the continuation sidecar")
    parent, original = verify_parent(config)
    if sidecar.get("parent_snapshot_sha256") != original["snapshot_sha256"]:
        raise ValueError("Parent snapshot binding differs")
    if manifest["hardware_snapshot"] != config["original_hardware"]:
        raise ValueError("Original hardware reference must not be rewritten")
    for name in engine.JOURNALS:
        expected = config["parent_files"][name]
        path = output / name
        with path.open("rb") as stream:
            prefix = stream.read(expected["bytes"])
        if len(prefix) != expected["bytes"] or hashlib.sha256(prefix).hexdigest() != expected["sha256"]:
            raise ValueError(f"Imported parent prefix differs: {name}")
    inherited = original["segments"]
    segments = manifest.get("segments", [])
    if segments[:len(inherited)] != inherited:
        raise ValueError("Inherited execution segments were altered")
    boundary = 900
    suffix = segments[len(inherited):]
    if manifest.get("generations_saved", 0) > 900 and not suffix:
        raise ValueError("Appended generations require an amended execution segment")
    for segment in suffix:
        start, end = segment.get("calls_before"), segment.get("calls_after", manifest["calls_completed"])
        if (type(start) is not int or type(end) is not int or start != boundary or not 900 <= start <= end <= 1300
                or segment.get("effective_hardware_snapshot") != config["amended_hardware"]
                or segment.get("environment_continuation_id") != IDENTIFIER):
            raise ValueError("Continuation segment lacks correct boundary/environment provenance")
        boundary = end
    pending = (allow_segment_recovery and manifest["status"] != "complete"
               and boundary <= manifest["calls_completed"] <= boundary + 1)
    if suffix and boundary != manifest["calls_completed"] and not pending:
        raise ValueError("Amended segments do not cover the completed suffix")
    return config


def segment_reports(manifest, generations, sidecar):
    from .analysis import _cost
    config = sidecar["amendment"]
    prefix = config["prefix_calls"]
    return {"schema_version": 1, "continuation_id": IDENTIFIER, "status": manifest["status"],
            "mixed_environment": True, "legacy_hardware_snapshot_role": "immutable_parent_reference_only",
            "original_run": config["source_run"], "imported_calls": prefix,
            "new_generations_saved": len(generations) - prefix,
            "calls_completed": manifest["calls_completed"], "planned_total_calls": 1300,
            "remaining_calls": 1300 - manifest["calls_completed"],
            "environment_segments": [
                {"range": [0, 899], "hardware": config["original_hardware"],
                 "generation_cost": _cost(generations[:prefix])},
                {"range": [900, len(generations) - 1] if len(generations) > prefix else None,
                 "hardware": config["amended_hardware"], "generation_cost": _cost(generations[prefix:])}],
            "legacy_pooled_report_sha256": manifest.get("output_sha256", {}),
            "uncertain_request_history": manifest.get("uncertain_request_history", []),
            "notes": ["Model, prompts, sampling, seeds, routes, calculator and numerical scoring are unchanged.",
                      "The original 900 raw and evaluated replies are imported byte-for-byte, not regenerated.",
                      "The frozen legacy hardware field is the parent reference; suffix hardware is explicitly amended.",
                      "Legacy reports retain the unchanged numeric-rule summaries; pooled timings describe mixed OS builds.",
                      "The OS boundary is confounded with task family and revision depth; no homogeneous-environment timing claim is valid.",
                      "Remaining 400 calls comprise 100 algebra and 300 units, balanced at 100 per condition/arm.",
                      "All saved generations count once; copying the parent does not create another 900 physical calls.",
                      "Unreturned requests may consume unknown work; reported request costs cover durable returned replies."]}


def write_reports(output, sidecar):
    manifest = json.loads((output / "run-manifest.json").read_text(encoding="utf-8"))
    generations, _ = engine.journal_records(output / "generations.jsonl")
    data = json_bytes(segment_reports(manifest, generations, sidecar))
    engine.atomic_json(output / "continuation-summary.json", json.loads(data))


def prepare(output=DEFAULT_OUTPUT):
    output = validate_output(output)
    if output.exists():
        raise ValueError("Continuation destination exists; use --dry-run, --analyze-run or resume")
    config = load_amendment()
    parent, original = verify_parent(config)
    verify_effective_hardware(config)
    plan = engine.load_plan("fault_identification")
    with FileLock(parent / ".pilot.lock"):
        generations, answers = engine.audit_resume(parent, original, plan)
        if len(generations) != 900 or len(answers) != 900:
            raise ValueError("Parent canonical replay must cover exactly 900 complete replies")
        sources = new_sources()
        sidecar = {"schema_version": 1, "continuation_id": IDENTIFIER, "prepared_at": engine.now(),
                   "amendment": config, "parent_snapshot_sha256": original["snapshot_sha256"],
                   "recovery_source_sha256": sources, "new_calls_at_amendment": 0,
                   "amendment_declared_before_remaining_inference": True}
        output.mkdir(parents=True, exist_ok=False)
        for name in PARENT_NAMES:
            (output / name).write_bytes((parent / name).read_bytes())
        (output / SIDECAR).write_bytes(json_bytes(sidecar))
        original["environment_continuation"] = metadata(output / SIDECAR, sidecar)
        engine.atomic_json(output / "run-manifest.json", original)
        verify_state(output, sidecar, original)
        if sources != new_sources():
            raise ValueError("Continuation sources changed during preparation")
        write_reports(output, sidecar)
    return {"status": "prepared", "output_dir": str(output), "saved_calls_imported": 900,
            "remaining_calls": 400, "parent_unchanged": True, "model_calls": 0}


@contextmanager
def engine_adapter(output, sidecar):
    """Scoped, versioned environment/provenance adapter; frozen code untouched."""
    original_sources, original_runtime, original_checkpoint = engine.verify_sources, engine.verify_runtime, engine.checkpoint

    def check_sources(manifest):
        original_sources(manifest)
        verify_state(output, sidecar, manifest)

    def runtime(client, manifest, check_hardware=True):
        original_runtime(client, manifest, check_hardware=False)
        if check_hardware:
            verify_effective_hardware(sidecar["amendment"])

    def checkpoint(directory, manifest):
        parent = json.loads(((ROOT / sidecar["amendment"]["source_run"]) / "run-manifest.json").read_text(encoding="utf-8"))
        for segment in manifest.get("segments", [])[len(parent["segments"]):]:
            segment["effective_hardware_snapshot"] = copy.deepcopy(sidecar["amendment"]["amended_hardware"])
            segment["environment_continuation_id"] = IDENTIFIER
        check_sources(manifest)
        original_checkpoint(directory, manifest)

    engine.verify_sources, engine.verify_runtime, engine.checkpoint = check_sources, runtime, checkpoint
    try:
        yield
    finally:
        engine.verify_sources, engine.verify_runtime, engine.checkpoint = original_sources, original_runtime, original_checkpoint


def audit(output=DEFAULT_OUTPUT, check_hardware=False, allow_pending_report=False):
    output = validate_output(output)
    sidecar = json.loads((output / SIDECAR).read_text(encoding="utf-8"))
    manifest = json.loads((output / "run-manifest.json").read_text(encoding="utf-8"))
    config = verify_state(output, sidecar, manifest, allow_segment_recovery=allow_pending_report)
    plan = engine.load_plan("fault_identification")
    generations, answers = engine.audit_resume(output, manifest, plan)
    if check_hardware:
        verify_effective_hardware(config)
    if manifest["status"] == "complete":
        if len(generations) != 1300 or len(answers) != 1300:
            raise ValueError("Complete continuation has incomplete journals")
        payloads = engine.analysis.report_bytes(manifest, answers)
        for name, data in payloads.items():
            if (output / name).read_bytes() != data or manifest["output_sha256"].get(name) != hashlib.sha256(data).hexdigest():
                raise ValueError("Legacy numeric reports do not reproduce")
    expected = segment_reports(manifest, generations, sidecar)
    report_path = output / "continuation-summary.json"
    saved_report = json.loads(report_path.read_text(encoding="utf-8")) if report_path.exists() else None
    if saved_report != expected and not allow_pending_report:
        raise ValueError("Environment-aware continuation report differs; resume can recover a pending report")
    return sidecar, manifest, plan, generations, answers


def reconcile_interrupted_segment(output, sidecar, manifest, generations, answers):
    """Close an interrupted suffix from audited journals, without fabricating a finish time."""
    _, parent = verify_parent(sidecar["amendment"])
    suffix = manifest.get("segments", [])[len(parent["segments"]):]
    if suffix:
        last = suffix[-1]
        if "calls_after" not in last or last["calls_after"] != len(answers):
            if "calls_after" in last and not 0 <= len(answers) - last["calls_after"] <= 1:
                raise ValueError("Segment cannot be reconciled to the audited durable answer prefix")
            last["interruption_reconciliation"] = {"previous_calls_after": last.get("calls_after"),
                "durable_calls_after": len(answers), "recorded_at": engine.now(),
                "finish_time_inferred": False}
            last["calls_after"] = len(answers)
            last["status"] = "interrupted_recovered"
    manifest["calls_completed"], manifest["generations_saved"] = len(answers), len(generations)
    if manifest["status"] in {"running", "initializing", "interrupted"}:
        manifest["status"] = "paused"
    engine.checkpoint(output, manifest)


def run(output=DEFAULT_OUTPUT, timeout=600):
    output = validate_output(output)
    sidecar, manifest, plan, generations, answers = audit(output, check_hardware=True, allow_pending_report=True)
    if manifest["status"] == "complete":
        write_reports(output, sidecar)
        return 0
    with FileLock(engine.INFERENCE_LOCK), FileLock(output / ".pilot.lock"), PauseController(output / ".pause-request") as pause:
        sidecar, manifest, plan, generations, answers = audit(output, check_hardware=True, allow_pending_report=True)
        with engine_adapter(output, sidecar):
            reconcile_interrupted_segment(output, sidecar, manifest, generations, answers)
            write_reports(output, sidecar)
            try:
                client = engine.PilotClient(timeout=timeout)
                engine.verify_runtime(client, manifest)
                if manifest.pop("request_outcome_uncertain", False):
                    manifest.setdefault("uncertain_request_history", []).append({"active_call": manifest.get("active_call"),
                        "resumed_at": engine.now(), "cost": "unknown; timed-out request may have executed", "explicit_resume": True})
                    manifest.pop("active_call", None)
                pause.clear_request()
                return engine.execute(output, plan, client, manifest, generations, answers, pause)
            finally:
                write_reports(output, sidecar)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--timeout", type=float, default=600)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--prepare", action="store_true")
    modes.add_argument("--dry-run", action="store_true")
    modes.add_argument("--analyze-run", action="store_true")
    modes.add_argument("--pause", action="store_true")
    modes.add_argument("--resume", action="store_true")
    args = parser.parse_args(argv)
    try:
        if not math.isfinite(args.timeout) or args.timeout <= 0:
            raise ValueError("Request timeout must be positive and finite")
        output = validate_output(args.output_dir)
        if args.prepare:
            result = prepare(output)
        elif args.dry_run:
            if output.exists():
                _, manifest, _, generations, _ = audit(output, check_hardware=True)
                count = len(generations)
            else:
                config = load_amendment()
                parent, manifest = verify_parent(config)
                plan = engine.load_plan("fault_identification")
                generations, _ = engine.audit_resume(parent, manifest, plan)
                verify_effective_hardware(config)
                count = len(generations)
            result = {"status": "ready", "output_dir": str(output), "saved_calls": count,
                      "remaining_calls": 1300 - count, "mixed_environment": True,
                      "effective_platform": AMENDED_PLATFORM, "model_calls": 0, "files_written": False}
        elif args.analyze_run:
            with FileLock(output / ".pilot.lock"):
                _, manifest, _, generations, answers = audit(output)
                if manifest["status"] in {"running", "initializing"}:
                    raise ValueError("Pause the continuation writer before read-only analysis")
            result = {"offline_audit": "passed", "status": manifest["status"], "generations_saved": len(generations),
                      "calls_completed": len(answers), "mixed_environment": True, "model_calls": 0}
        elif args.pause:
            sidecar = json.loads((output / SIDECAR).read_text(encoding="utf-8"))
            manifest = json.loads((output / "run-manifest.json").read_text(encoding="utf-8"))
            verify_state(output, sidecar, manifest)
            if manifest["status"] == "complete":
                raise ValueError("Continuation is already complete")
            (output / ".pause-request").touch(exist_ok=True)
            result = {"status": "pause_requested"}
        else:
            return run(output, args.timeout)
        print(json.dumps(result, indent=2))
        return 0
    except (OSError, ValueError, KeyError, TypeError, RuntimeError) as exc:
        print(f"OS continuation failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
