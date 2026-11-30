"""Durable, independently resumable development-only expression pilots.

Dry runs and offline audits never construct a model client. Raw replies are
fsynced before local evaluation; an orphan reply is recovered without inference.
"""

import argparse
import copy
import json
import math
import os
from pathlib import Path
import sys
import time

from experiment_runtime import FileLock, PauseController, hardware_identity
from local_llm import OllamaClient, OllamaError, validate_model_tag
from run_format_followup import (atomic_json, append_record, canonical, digest,
                                 installed_model, journal_records, snapshot_hash, strict_json)
from experiments.full_study_v2 import runner as selected
from experiments.full_study_v2.progress import Progress
from experiments.communication_pilot.protocol import context_budget
from . import protocol
from . import analysis

ROOT = Path(__file__).resolve().parents[2]
PILOTS = ("expression_fidelity", "fault_identification")
OUTPUT_ROOTS = {"expression_fidelity": ROOT / "results/expression-fidelity-pilot",
                "fault_identification": ROOT / "results/fault-identification-pilot"}
INFERENCE_LOCK = ROOT / "results/.architecture-inference.lock"
JOURNALS = ("generations.jsonl", "answers.jsonl")
REPORT_FILES = ("summary.json", "comparisons.csv", "per_question.csv")
SOURCE_FILES = ("experiments/expression_pilots/__init__.py",
                "experiments/expression_pilots/protocol.py", "experiments/expression_pilots/runner.py",
                "experiments/expression_pilots/analysis.py", "tools/run_expression_pilot.ps1",
                "tools/run_expression_fidelity_pilot.ps1", "tools/run_fault_identification_pilot.ps1",
                "experiments/__init__.py", "experiments/full_study_v2/__init__.py",
                "experiments/confirmation_pilot/__init__.py", "experiments/communication_pilot/__init__.py",
                "experiments/offline_policies/__init__.py", "experiments/architecture_pilots/__init__.py",
                "multi_agent_llm.py",
                *selected.SOURCE_FILES)
ERRORS = (OSError, ValueError, KeyError, TypeError, RuntimeError)
load_reference = selected.load_reference
load_environment = selected.load_environment
now = selected.now


class PilotClient(OllamaClient):
    def chat(self, model, messages, *, seed, temperature, max_tokens, format_value):
        validate_model_tag(model)
        if (model != "llama3.2:3b" or type(seed) is not int or temperature != 0.7
                or type(max_tokens) is not int or max_tokens != 1024
                or not isinstance(format_value, dict) or not isinstance(messages, list)
                or len(messages) != 2 or messages[0].get("role") != "system"
                or messages[1].get("role") != "user"):
            raise ValueError("Frozen expression-pilot request settings drifted")
        context_budget(messages)
        return self._request("/api/chat", {
            "model": model, "messages": messages, "stream": False, "format": format_value,
            "keep_alive": 0, "options": {"seed": seed, "temperature": 0.7,
                                          "num_predict": 1024, "num_ctx": 16384}})


def source_hashes(plan, reference):
    # Stable declared inventory includes the identity loader's transitive
    # dependencies; incidental imports by a test or interactive shell do not
    # change the experiment identity.
    paths = {str((ROOT / name).resolve()) for name in SOURCE_FILES}
    paths.add(str(Path(plan["configuration_path"]).resolve()))
    paths.update(reference.get("evidence_sha256", {}))
    paths.update(reference.get("source_sha256", {}))
    for name in plan.get("source_fingerprints", {}):
        candidate = Path(name)
        paths.add(str((candidate if candidate.is_absolute() else ROOT / candidate).resolve()))
    return {name: digest(Path(name).read_bytes()) for name in sorted(paths)}


def load_plan(pilot):
    if pilot not in PILOTS:
        raise ValueError("Unknown expression pilot")
    plan = copy.deepcopy(protocol.load_plan(pilot))
    reference = load_reference()
    environment = load_environment(reference)
    plan.update(pilot=pilot, profile_reference=reference, execution_environment=environment)
    plan["planned_new_calls"] = len(plan["call_positions"])
    plan["planned_initial_calls"] = sum(row["round"] == 0 for row in plan["call_positions"])
    plan["planned_revision_calls"] = plan["planned_new_calls"] - plan["planned_initial_calls"]
    expected = 200 if pilot == "expression_fidelity" else 1300
    if plan["planned_new_calls"] != expected or any(row["split"] != "development" for row in plan["call_positions"]):
        raise ValueError("Pilot schedule must contain the frozen development-only call budget")
    plan["source_sha256"] = source_hashes(plan, reference)
    return plan


def verify_sources(manifest):
    for name, expected in manifest["source_sha256"].items():
        if digest(Path(name).read_bytes()) != expected:
            raise ValueError(f"Frozen source/input changed: {name}")


def verify_hardware(expected):
    observed = hardware_identity()
    if observed != expected:
        raise ValueError("Hardware differs from the frozen expression-pilot environment: "
                         + json.dumps({"expected": expected, "observed": observed}, sort_keys=True))


def verify_runtime(client, manifest, check_hardware=True):
    verify_sources(manifest)
    health, model = installed_model(client)
    if health["version"] != manifest["ollama_version"] or model["digest"] != manifest["model_digest"]:
        raise ValueError("Model digest or Ollama version differs from the selected profile")
    if check_hardware:
        verify_hardware(manifest["hardware_snapshot"])


def checkpoint(directory, manifest):
    evidence = {}
    for name in JOURNALS:
        data = (directory / name).read_bytes()
        evidence[name] = {"records": len(data.splitlines()), "sha256": digest(data)}
    manifest["evidence_checkpoint"] = evidence
    manifest["calls_completed"] = evidence["answers.jsonl"]["records"]
    manifest["generations_saved"] = evidence["generations.jsonl"]["records"]
    atomic_json(directory / "run-manifest.json", manifest)


def evaluate_generation(plan, generation, task, answers):
    previous = protocol.previous_response(plan, generation, answers)
    evaluated = protocol.evaluate_call(generation, generation["raw"], task, previous=previous)
    return {**generation, **evaluated, "type": "answer"}


def audit_resume(directory, manifest, plan):
    # Every plan field participates in both a direct comparison and one snapshot
    # hash; adding new protocol/audit fields automatically strengthens binding.
    for field, expected in plan.items():
        if canonical(manifest.get(field)) != canonical(expected):
            raise ValueError(f"Resume snapshot/protocol differs: {field}")
    fields = list(plan) + ["hardware_snapshot", "model_digest", "ollama_version"]
    if manifest.get("snapshot_sha256") != snapshot_hash({name: manifest[name] for name in fields}):
        raise ValueError("Run snapshot hash mismatch")
    for name in ("model_digest", "ollama_version"):
        if manifest[name] != plan["profile_reference"][name]:
            raise ValueError(f"Selected-profile identity differs: {name}")
    if manifest["hardware_snapshot"] != plan["execution_environment"]["hardware_snapshot"]:
        raise ValueError("Saved hardware differs from the frozen environment")
    verify_sources(manifest)
    parsed = []
    for name in JOURNALS:
        records, lines = journal_records(directory / name)
        saved = manifest["evidence_checkpoint"][name]
        count = saved["records"]
        if (type(count) is not int or count < 0 or len(records) < count or len(records) > count + 1
                or digest(b"".join(lines[:count])) != saved["sha256"]):
            raise ValueError(f"Evidence prefix hash/count mismatch: {name}")
        parsed.append(records)
    if (manifest.get("calls_completed") != manifest["evidence_checkpoint"]["answers.jsonl"]["records"]
            or manifest.get("generations_saved") != manifest["evidence_checkpoint"]["generations.jsonl"]["records"]):
        raise ValueError("Manifest counters disagree with durable checkpoint")
    generations, answers = parsed
    if len(generations) > plan["planned_new_calls"] or not 0 <= len(generations) - len(answers) <= 1:
        raise ValueError("Journals do not form a durable canonical call prefix")
    tasks = {task["id"]: task for task in plan["tasks_snapshot"]}
    checked = []
    for index, generation in enumerate(generations):
        expected = protocol.build_call(plan, index, checked)
        if set(generation) != set(expected) | {"type", "raw", "elapsed_seconds"}:
            raise ValueError("Saved generation has unexpected audit fields")
        if generation.get("type") != "generation":
            raise ValueError("Unexpected raw journal record type")
        for name, value in expected.items():
            if canonical(generation.get(name)) != canonical(value):
                raise ValueError(f"Saved call violates canonical prompt/position/routing: {name}")
        elapsed = generation["elapsed_seconds"]
        if type(elapsed) not in (int, float) or not math.isfinite(elapsed) or elapsed < 0:
            raise ValueError("Invalid recorded model-request duration")
        answer = evaluate_generation(plan, generation, tasks[generation["question_id"]], checked)
        if index < len(answers) and canonical(answer) != canonical(answers[index]):
            raise ValueError("Saved answer disagrees with raw calculator evaluation")
        checked.append(answer)
    return generations, answers


def finish_reports(directory, manifest, answers):
    payloads = analysis.report_bytes(manifest, answers)
    if set(payloads) != set(REPORT_FILES):
        raise ValueError("Unexpected completed report inventory")
    for name, data in payloads.items():
        path = directory / name
        if path.exists():
            if path.read_bytes() != data:
                raise ValueError(f"Existing report differs; refusing overwrite: {name}")
        else:
            with path.open("xb") as output:
                output.write(data)
                output.flush()
                os.fsync(output.fileno())
    manifest["output_sha256"] = {name: digest(data) for name, data in payloads.items()}


def _eta_copy(row):
    return {**row, "phase": f"{row.get('profile', 'pilot')}|{row.get('condition', 'pilot')}"}


def execute(directory, plan, client, manifest, generations, answers, pause):
    total = plan["planned_new_calls"]
    tasks = {task["id"]: task for task in plan["tasks_snapshot"]}
    progress = Progress([_eta_copy(row) for row in plan["call_positions"]], [_eta_copy(row) for row in generations])
    manifest.update(status="running", last_started_at=now())
    manifest.pop("error", None)
    manifest.setdefault("segments", []).append({"started_at": now(), "calls_before": len(answers)})
    checkpoint(directory, manifest)
    code = 0
    try:
        with (directory / JOURNALS[0]).open("ab") as raw_output, (directory / JOURNALS[1]).open("ab") as answer_output:
            if len(generations) > len(answers):
                generation = generations[-1]
                answer = evaluate_generation(plan, generation, tasks[generation["question_id"]], answers)
                append_record(answer_output, answer)
                answers.append(answer)
                manifest.pop("active_call", None)
                checkpoint(directory, manifest)
            progress.display(len(answers))
            for index in range(len(generations), total):
                if pause.requested():
                    manifest["status"], code = "paused", 2
                    break
                verify_runtime(client, manifest)
                call = protocol.build_call(plan, index, answers)
                manifest["active_call"] = copy.deepcopy(plan["call_positions"][index])
                checkpoint(directory, manifest)
                # The final source check is immediately adjacent to dispatch.
                verify_sources(manifest)
                started = time.perf_counter()
                try:
                    raw = client.chat("llama3.2:3b", call["messages"], seed=call["seed"],
                                      temperature=0.7, max_tokens=1024, format_value=call["format"])
                except Exception:
                    manifest["request_outcome_uncertain"] = True
                    raise
                generation = {**copy.deepcopy(call), "type": "generation", "raw": raw,
                              "elapsed_seconds": time.perf_counter() - started}
                append_record(raw_output, generation)
                generations.append(generation)
                checkpoint(directory, manifest)
                try:
                    answer = evaluate_generation(plan, generation, tasks[call["question_id"]], answers)
                except ERRORS as exc:
                    atomic_json(directory / "failed-schema.json", {
                        "call_index": index, "error": f"{type(exc).__name__}: {exc}",
                        "raw_generation_sha256": snapshot_hash(generation), "raw_retained": True,
                        "retry": False})
                    manifest["schema_support_check"] = "failed"
                    raise
                append_record(answer_output, answer)
                answers.append(answer)
                manifest.pop("active_call", None)
                checkpoint(directory, manifest)
                progress.record(_eta_copy(generation))
                progress.display(len(answers))
                if pause.requested():
                    manifest["status"], code = "paused", 2
                    break
        if len(answers) == total:
            verify_runtime(client, manifest)
            finish_reports(directory, manifest, answers)
            manifest["status"], code = "complete", 0
    except KeyboardInterrupt:
        manifest.update(status="interrupted", error="Forced interruption; durable replies recover locally on resume")
        code = 130
    except ERRORS as exc:
        manifest.update(status="failed", error=f"{type(exc).__name__}: {exc}")
        print(f"Expression pilot stopped: {exc}", file=sys.stderr)
        code = 1
    finally:
        progress.close()
        manifest["segments"][-1].update(finished_at=now(), calls_after=len(answers), status=manifest["status"])
        manifest["updated_at"] = now()
        checkpoint(directory, manifest)
    print(f"{manifest['status']}: {len(answers)}/{total} calls saved in {directory}")
    return code


def validate_output(path, pilot):
    candidate = Path(path).absolute()
    directory = candidate.resolve()
    root = OUTPUT_ROOTS[pilot].resolve()
    if directory != candidate or root != OUTPUT_ROOTS[pilot].absolute():
        raise ValueError("Output must use a direct canonical path without links or junctions")
    if directory == root or not directory.is_relative_to(root):
        raise ValueError(f"Output must be a run folder beneath {root}")
    return directory


def analyze_run(directory, pilot):
    directory = validate_output(directory, pilot)
    if not directory.is_dir():
        raise ValueError("Saved run directory does not exist")
    with FileLock(directory / ".pilot.lock"):
        manifest = strict_json((directory / "run-manifest.json").read_text(encoding="utf-8"))
        if manifest.get("status") in {"running", "initializing"}:
            raise ValueError("Pause the active writer before analysis")
        plan = load_plan(pilot)
        generations, answers = audit_resume(directory, manifest, plan)
        result = {"offline_audit": "passed", "pilot": pilot, "status": manifest["status"],
                  "generations_saved": len(generations), "calls_completed": len(answers),
                  "pending_evaluation_recovery": len(generations) > len(answers),
                  "summary_reproduced": None, "analysis_model_calls": 0}
        if manifest.get("status") == "complete":
            if len(answers) != plan["planned_new_calls"] or len(generations) != len(answers):
                raise ValueError("Completed run has incomplete evidence")
            payloads = analysis.report_bytes(manifest, answers)
            if set(manifest.get("output_sha256", {})) != set(REPORT_FILES):
                raise ValueError("Completed output inventory differs")
            for name, expected in payloads.items():
                actual = (directory / name).read_bytes()
                if actual != expected or digest(actual) != manifest["output_sha256"][name]:
                    raise ValueError(f"Saved report differs from deterministic recomputation: {name}")
            result["summary_reproduced"] = True
        verify_sources(manifest)
        return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pilot", required=True, choices=PILOTS)
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--timeout", type=float, default=600)
    parser.add_argument("--dry-run", action="store_true")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--resume", action="store_true")
    mode.add_argument("--pause", action="store_true")
    mode.add_argument("--analyze-run", type=Path)
    args = parser.parse_args(argv)
    try:
        pilot = args.pilot
        if args.analyze_run:
            if args.output_dir or args.dry_run:
                raise ValueError("--analyze-run accepts only the saved run directory and pilot")
            print(json.dumps(analyze_run(args.analyze_run, pilot), indent=2, allow_nan=False))
            return 0
        directory = validate_output(args.output_dir or OUTPUT_ROOTS[pilot] / "windows-v1", pilot)
        if args.pause:
            if args.dry_run:
                raise ValueError("--pause cannot be a dry run")
            saved = strict_json((directory / "run-manifest.json").read_text(encoding="utf-8"))
            if saved.get("pilot") != pilot or saved.get("status") == "complete":
                raise ValueError("No incomplete matching expression pilot at this destination")
            (directory / ".pause-request").touch(exist_ok=True)
            print("Pause requested; the active call will be saved before stopping.")
            return 0
        if not math.isfinite(args.timeout) or args.timeout <= 0:
            raise ValueError("timeout must be positive and finite")
        if args.resume and args.dry_run:
            raise ValueError("--resume cannot be a dry run")
        if directory.exists() and not args.resume:
            raise ValueError("Output already exists; use --resume for this saved experiment")
        plan = load_plan(pilot)
        reference = plan["profile_reference"]
        hardware = plan["execution_environment"]["hardware_snapshot"]
        if args.dry_run:
            verify_sources(plan)
            verify_hardware(hardware)
            print(json.dumps({"pilot": pilot, "output_dir": str(directory), "cohort": plan["cohort"],
                              "planned_new_calls": plan["planned_new_calls"],
                              "planned_initial_calls": plan["planned_initial_calls"],
                              "planned_revision_calls": plan["planned_revision_calls"],
                              "model_digest": reference["model_digest"], "ollama_version": reference["ollama_version"],
                              "hardware_check": "passed", "service_contacted": False, "files_written": False,
                              "task_ids": [task["id"] for task in plan["tasks_snapshot"]]}, indent=2, allow_nan=False))
            return 0
        identity = {**plan, **{name: reference[name] for name in ("model_digest", "ollama_version")},
                    "hardware_snapshot": hardware}
        # Validate persisted evidence before constructing a client or touching
        # inference locks; malformed prefixes can never trigger a replacement.
        if args.resume:
            old = strict_json((directory / "run-manifest.json").read_text(encoding="utf-8"))
            if old.get("status") == "complete":
                raise ValueError("Experiment already complete; no inference will be replayed")
            audit_resume(directory, old, plan)
        client = PilotClient(timeout=args.timeout)
        verify_runtime(client, identity)
        INFERENCE_LOCK.parent.mkdir(parents=True, exist_ok=True)
        with FileLock(INFERENCE_LOCK):
            if not args.resume:
                directory.mkdir(parents=True, exist_ok=False)
            with FileLock(directory / ".pilot.lock"), PauseController(directory / ".pause-request") as pause:
                if args.resume:
                    manifest = strict_json((directory / "run-manifest.json").read_text(encoding="utf-8"))
                    generations, answers = audit_resume(directory, manifest, plan)
                    verify_runtime(client, manifest)
                    if manifest.pop("request_outcome_uncertain", False):
                        manifest.setdefault("uncertain_request_history", []).append({
                            "active_call": manifest.get("active_call"), "resumed_at": now(),
                            "cost": "unknown; timed-out request may have executed", "explicit_resume": True})
                        manifest.pop("active_call", None)
                else:
                    for name in JOURNALS:
                        (directory / name).touch(exist_ok=False)
                    manifest = {**identity, "status": "initializing", "started_at": now(),
                                "request_timeout": args.timeout, "calls_completed": 0, "generations_saved": 0}
                    fields = list(plan) + ["hardware_snapshot", "model_digest", "ollama_version"]
                    manifest["snapshot_sha256"] = snapshot_hash({name: manifest[name] for name in fields})
                    generations, answers = [], []
                    checkpoint(directory, manifest)
                pause.clear_request()
                return execute(directory, plan, client, manifest, generations, answers, pause)
    except KeyboardInterrupt:
        print("Setup interrupted; durable evidence remains available.", file=sys.stderr)
        return 130
    except ERRORS as exc:
        print(f"Expression pilot setup/resume failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
