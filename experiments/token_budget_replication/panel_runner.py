"""Durable panel runner for two prospectively declared seed replications.

Setup/dry-run and canonical replay never make inference requests. Evidence is
fsynced before evaluation; token accounting, scheduling and prompts replay from
the raw journal rather than a mutable budget counter.
"""

import argparse
import copy
import json
import math
import os
from pathlib import Path
import sys
import time

from experiment_runtime import FileLock, PauseController as BasePauseController, hardware_identity
from run_format_followup import (atomic_json, append_record, canonical, digest,
                                 installed_model, journal_records, snapshot_hash, strict_json)
from experiments.token_budget_pilot import runner as frozen
from . import protocol, analysis

ROOT = Path(__file__).resolve().parents[2]
OUTPUT_ROOT = ROOT / "results/token-budget-replication"
DEFAULT_OUTPUT = OUTPUT_ROOT / "windows-v1" / "panel-02"
ENVIRONMENT_PATH = ROOT / "config/token_budget_replication_environment.json"
INFERENCE_LOCK = ROOT / "results/.architecture-inference.lock"
JOURNALS = ("generations.jsonl", "answers.jsonl")
REPORT_FILES = ("summary.json", "comparisons.csv", "per_question.csv")
SOURCE_FILES = (*frozen.SOURCE_FILES,
                "experiments/token_budget_replication/__init__.py",
                "experiments/token_budget_replication/protocol.py",
                "experiments/token_budget_replication/panel_runner.py",
                "experiments/token_budget_replication/runner.py",
                "experiments/token_budget_replication/analysis.py",
                "config/token_budget_replication.json", "config/token_budget_replication_environment.json",
                "tools/run_token_budget_replication.ps1")
ERRORS = (OSError, ValueError, KeyError, TypeError, RuntimeError)
PilotClient = frozen.PilotClient
load_reference = frozen.load_reference
now = frozen.now


class PauseController(BasePauseController):
    def request(self):
        super().request()
        # Keep a Ctrl+C at the last child call from starting the next panel.
        (self.request_file.parent.parent / ".pause-request").touch(exist_ok=True)

    def requested(self):
        parent_request = self.request_file.parent.parent / ".pause-request"
        return super().requested() or parent_request.exists()


def load_environment(reference):
    raw = ENVIRONMENT_PATH.read_bytes()
    value = strict_json(raw.decode("utf-8"))
    baseline = frozen.load_environment(reference)
    if (value.get("environment_id") != "matched-token-budget-replication-windows26300-ollama0.40.17-v1"
            or value.get("amendment_id") != "replication-prospective-ollama-0.40.17-v1"
            or value.get("model_digest") != reference["model_digest"]
            or value.get("model") != "llama3.2:3b"
            or reference["ollama_version"] != "0.40.16"
            or value.get("original_ollama_version") != reference["ollama_version"]
            or value.get("ollama_version") != "0.40.17"
            or value.get("allowed_change") != {"ollama_version": {"before": "0.40.16", "after": "0.40.17"}}
            or value.get("hardware_snapshot") != baseline["hardware_snapshot"]
            or value.get("original_environment_path") != "config/token_budget_environment.json"
            or value.get("original_environment_sha256") != baseline["manifest_sha256"]
            or type(value.get("new_model_calls_at_amendment")) is not int
            or value.get("new_model_calls_at_amendment") != 0
            or value.get("original_comparison_runtime_confounded") is not True
            or value.get("model_unchanged") is not True):
        raise ValueError("Replication environment differs from the exact prospective runtime-only amendment")
    return {**value, "manifest_path": str(ENVIRONMENT_PATH), "manifest_sha256": digest(raw),
            "original_environment_reference": baseline}


def execution_identity(plan):
    reference, environment = plan["profile_reference"], plan["execution_environment"]
    if (environment["model_digest"] != reference["model_digest"]
            or environment["original_ollama_version"] != reference["ollama_version"]):
        raise ValueError("Effective runtime amendment disagrees with the immutable original profile")
    return {**plan, "model_digest": reference["model_digest"],
            "ollama_version": environment["ollama_version"],
            "hardware_snapshot": environment["hardware_snapshot"]}


def load_plan(panel_id):
    plan = copy.deepcopy(protocol.load_plan(panel_id))
    reference = load_reference()
    environment = load_environment(reference)
    plan.update(profile_reference=reference, execution_environment=environment,
                runtime_amendment=copy.deepcopy(environment))
    paths = {str((ROOT / name).resolve()) for name in SOURCE_FILES}
    paths.add(str(Path(plan["configuration_path"]).resolve()))
    paths.update(reference.get("evidence_sha256", {}))
    paths.update(reference.get("source_sha256", {}))
    for name in plan.get("source_fingerprints", {}):
        path = Path(name)
        paths.add(str((path if path.is_absolute() else ROOT / path).resolve()))
    plan["source_sha256"] = {name: digest(Path(name).read_bytes()) for name in sorted(paths)}
    return plan


def verify_sources(manifest):
    for name, expected in manifest["source_sha256"].items():
        if digest(Path(name).read_bytes()) != expected:
            raise ValueError(f"Frozen source/input changed: {name}")


def verify_hardware(expected):
    observed = hardware_identity()
    if observed != expected:
        raise ValueError("Hardware differs from the prospective token-budget environment: "
                         + json.dumps({"expected": expected, "observed": observed}, sort_keys=True))


def verify_runtime(client, manifest):
    verify_sources(manifest)
    health, model = installed_model(client)
    if model["digest"] != manifest["model_digest"]:
        raise ValueError(f"Model digest differs: expected {manifest['model_digest']}, observed {model['digest']}")
    if health["version"] != manifest["ollama_version"]:
        raise ValueError(f"Ollama version differs from the replication runtime pin: expected "
                         f"{manifest['ollama_version']}, observed {health['version']}")
    verify_hardware(manifest["hardware_snapshot"])


def validate_output(path):
    candidate = Path(path).absolute()
    directory, root = candidate.resolve(), OUTPUT_ROOT.resolve()
    if directory != candidate or root != OUTPUT_ROOT.absolute():
        raise ValueError("Output must use a direct canonical path without links or junctions")
    if directory == root or not directory.is_relative_to(root):
        raise ValueError(f"Output must be a run folder beneath {root}")
    return directory


def checkpoint(directory, manifest):
    evidence = {}
    for name in JOURNALS:
        data = (directory / name).read_bytes()
        evidence[name] = {"records": len(data.splitlines()), "sha256": digest(data)}
    manifest["evidence_checkpoint"] = evidence
    manifest["calls_completed"] = evidence["answers.jsonl"]["records"]
    manifest["generations_saved"] = evidence["generations.jsonl"]["records"]
    atomic_json(directory / "run-manifest.json", manifest)


def evaluate_generation(generation, task):
    result = protocol.evaluate_call(generation, generation["raw"], task)
    return {**generation, **result, "type": "answer"}


def audit_resume(directory, manifest, plan):
    for field, expected in plan.items():
        if canonical(manifest.get(field)) != canonical(expected):
            raise ValueError(f"Resume snapshot/protocol differs: {field}")
    fields = list(plan) + ["hardware_snapshot", "model_digest", "ollama_version"]
    if manifest.get("snapshot_sha256") != snapshot_hash({name: manifest[name] for name in fields}):
        raise ValueError("Run snapshot hash mismatch")
    if manifest["hardware_snapshot"] != plan["execution_environment"]["hardware_snapshot"]:
        raise ValueError("Saved hardware differs from the prospective environment")
    identity = execution_identity(plan)
    for name in ("model_digest", "ollama_version"):
        if manifest[name] != identity[name]:
            raise ValueError(f"Effective execution identity differs: {name}")
    verify_sources(manifest)
    parsed = []
    for name in JOURNALS:
        records, lines = journal_records(directory / name)
        saved = manifest["evidence_checkpoint"][name]
        count = saved["records"]
        if (type(count) is not int or count < 0 or not count <= len(records) <= count + 1
                or digest(b"".join(lines[:count])) != saved["sha256"]):
            raise ValueError(f"Evidence prefix hash/count mismatch: {name}")
        parsed.append(records)
    if (manifest.get("calls_completed") != manifest["evidence_checkpoint"]["answers.jsonl"]["records"]
            or manifest.get("generations_saved") != manifest["evidence_checkpoint"]["generations.jsonl"]["records"]):
        raise ValueError("Manifest counters disagree with durable checkpoint")
    generations, answers = parsed
    if not 0 <= len(generations) - len(answers) <= 1:
        raise ValueError("Journals do not form a durable canonical call prefix")
    tasks = {task["id"]: task for task in plan["tasks_snapshot"]}
    checked = []
    for index, generation in enumerate(generations):
        expected = protocol.next_call(plan, checked)
        if expected is None:
            raise ValueError("Saved call occurs after the token-budget stopping rule")
        if set(generation) != set(expected) | {"type", "raw", "elapsed_seconds"}:
            raise ValueError("Saved generation has unexpected audit fields")
        if generation.get("type") != "generation":
            raise ValueError("Unexpected raw journal record type")
        for name, value in expected.items():
            if canonical(generation.get(name)) != canonical(value):
                raise ValueError(f"Saved call violates canonical prompt/budget/routing: {name}")
        elapsed = generation["elapsed_seconds"]
        if type(elapsed) not in (int, float) or not math.isfinite(elapsed) or elapsed < 0:
            raise ValueError("Model-request durations must be finite and nonnegative")
        answer = evaluate_generation(generation, tasks[generation["question_id"]])
        if index < len(answers) and canonical(answer) != canonical(answers[index]):
            raise ValueError("Saved answer disagrees with raw calculator evaluation")
        checked.append(answer)
    return generations, answers


def finish_reports(directory, manifest, answers):
    if protocol.next_call(manifest, answers) is not None:
        raise ValueError("Cannot complete reports before every budget endpoint")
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


class BudgetProgress:
    """Approximate token-work ETA; provisional targets can rise after first panels."""

    def __init__(self, plan, stream=None):
        self.plan, self.stream, self.open_line = plan, stream or sys.stderr, False

    def display(self, answers, complete=False):
        floor = self.plan["protocol_snapshot"]["additional_token_floor"]
        initial = [row for row in answers if row["round"] == 0]
        init_rate = sum(protocol.token_cost(row) for row in initial) / len(initial) if initial else 340
        initial_total = len(self.plan["tasks_snapshot"]) * 5
        work, total = len(initial) * init_rate, initial_total * init_rate
        remaining_seconds = 0.0
        all_rate = sum(row["elapsed_seconds"] for row in answers) / max(1, sum(protocol.token_cost(row) for row in answers))
        rates = {}
        for arm in ("shared", *protocol.ARMS):
            rows = [row for row in answers if row["arm"] == arm]
            rates[arm] = sum(row["elapsed_seconds"] for row in rows) / max(1, sum(protocol.token_cost(row) for row in rows)) if rows else all_rate
        remaining_seconds += max(0, initial_total - len(initial)) * init_rate * rates["shared"]
        for task in self.plan["tasks_snapshot"]:
            rows = [row for row in answers if row["question_id"] == task["id"]]
            target = protocol.branch_target(self.plan, rows) or floor
            for arm in protocol.ARMS:
                spent = sum(protocol.token_cost(row) for row in rows if row["arm"] == arm)
                work += min(spent, target)
                total += target
                remaining_seconds += max(0, target - spent) * rates[arm]
        fraction = 1 if complete else min(.999, work / max(1, total))
        bar = "#" * int(24 * fraction) + "-" * (24 - int(24 * fraction))
        eta = f"{int(remaining_seconds // 60)}m{int(remaining_seconds % 60):02d}s" if answers else "warming up"
        line = (f"{self.plan['panel_id']} [{bar}] {fraction:5.1%} | {len(answers)} calls saved | "
                f"ETA {eta} (approximate token work; targets may rise)")
        tty = bool(getattr(self.stream, "isatty", lambda: False)())
        self.stream.write(("\r" if tty else "") + line + ("        " if tty else "\n"))
        self.stream.flush()
        self.open_line = tty

    def close(self):
        if self.open_line:
            self.stream.write("\n")
            self.stream.flush()
            self.open_line = False


def reconcile_interrupted_segment(manifest, calls):
    segments = manifest.setdefault("segments", [])
    if segments and "finished_at" not in segments[-1]:
        segments[-1].update(calls_after=calls, status="interrupted_recovered", finished_at=None,
                            reconciled_at=now(), finished_time_known=False)


def execute(directory, plan, client, manifest, generations, answers, pause):
    tasks = {task["id"]: task for task in plan["tasks_snapshot"]}
    progress = BudgetProgress(plan)
    reconcile_interrupted_segment(manifest, len(answers))
    manifest.update(status="running", last_started_at=now())
    manifest.pop("error", None)
    manifest.setdefault("segments", []).append({"started_at": now(), "calls_before": len(answers)})
    checkpoint(directory, manifest)
    code = 0
    try:
        with (directory / JOURNALS[0]).open("ab") as raw_output, (directory / JOURNALS[1]).open("ab") as answer_output:
            if len(generations) > len(answers):
                generation = generations[-1]
                answer = evaluate_generation(generation, tasks[generation["question_id"]])
                append_record(answer_output, answer)
                answers.append(answer)
                manifest.pop("active_call", None)
                checkpoint(directory, manifest)
            progress.display(answers)
            while True:
                call = protocol.next_call(plan, answers)
                if call is None:
                    verify_runtime(client, manifest)
                    finish_reports(directory, manifest, answers)
                    manifest["status"], code = "complete", 0
                    progress.display(answers, complete=True)
                    break
                if pause.requested():
                    manifest["status"], code = "paused", 2
                    break
                verify_runtime(client, manifest)
                manifest["active_call"] = {key: call[key] for key in ("call_index", "question_id", "round", "agent_id", "arm")}
                checkpoint(directory, manifest)
                verify_sources(manifest)
                started = time.perf_counter()
                try:
                    raw = client.chat("llama3.2:3b", call["messages"], seed=call["seed"],
                                      temperature=.7, max_tokens=1024, format_value=call["format"])
                except BaseException:
                    manifest["request_outcome_uncertain"] = True
                    raise
                generation = {**copy.deepcopy(call), "type": "generation", "raw": raw,
                              "elapsed_seconds": time.perf_counter() - started}
                append_record(raw_output, generation)
                generations.append(generation)
                checkpoint(directory, manifest)
                try:
                    answer = evaluate_generation(generation, tasks[call["question_id"]])
                except ERRORS as exc:
                    atomic_json(directory / "failed-response.json", {
                        "call_index": call["call_index"], "error": f"{type(exc).__name__}: {exc}",
                        "raw_generation_sha256": snapshot_hash(generation), "raw_retained": True, "retry": False})
                    raise
                append_record(answer_output, answer)
                answers.append(answer)
                manifest.pop("active_call", None)
                checkpoint(directory, manifest)
                progress.display(answers)
    except KeyboardInterrupt:
        manifest.update(status="interrupted", error="Forced interruption; durable replies recover locally on resume")
        code = 130
    except ERRORS as exc:
        manifest.update(status="failed", error=f"{type(exc).__name__}: {exc}")
        print(f"Token-budget pilot stopped: {exc}", file=sys.stderr)
        code = 1
    finally:
        progress.close()
        manifest["segments"][-1].update(finished_at=now(), calls_after=len(answers), status=manifest["status"])
        manifest["updated_at"] = now()
        checkpoint(directory, manifest)
    print(f"{manifest['status']}: {len(answers)} calls saved in {directory}")
    return code


def analyze_run(directory, panel_id=None):
    directory = validate_output(directory)
    if not directory.is_dir():
        raise ValueError("Saved run directory does not exist")
    with FileLock(directory / ".pilot.lock"):
        manifest = strict_json((directory / "run-manifest.json").read_text(encoding="utf-8"))
        if manifest.get("status") in {"running", "initializing"}:
            raise ValueError("Pause the active writer before analysis")
        plan = load_plan(panel_id or manifest["panel_id"])
        generations, answers = audit_resume(directory, manifest, plan)
        result = {"offline_audit": "passed", "status": manifest["status"],
                  "generations_saved": len(generations), "calls_completed": len(answers),
                  "pending_evaluation_recovery": len(generations) > len(answers),
                  "summary_reproduced": None, "analysis_model_calls": 0}
        if manifest.get("status") == "complete":
            if len(generations) != len(answers) or protocol.next_call(plan, answers) is not None:
                raise ValueError("Completed run has incomplete budget endpoints")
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
    parser.add_argument("--panel", required=True, choices=protocol.PANEL_IDS)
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
                raise ValueError("--analyze-run accepts the saved directory directly")
            print(json.dumps(analyze_run(args.analyze_run, args.panel), indent=2, allow_nan=False))
            return 0
        directory = validate_output(args.output_dir or OUTPUT_ROOT / "windows-v1" / args.panel)
        if args.pause:
            saved = strict_json((directory / "run-manifest.json").read_text(encoding="utf-8"))
            if saved.get("status") == "complete":
                raise ValueError("Experiment already complete")
            (directory / ".pause-request").touch(exist_ok=True)
            print("Pause requested; the active reply will be saved before stopping.")
            return 0
        if not math.isfinite(args.timeout) or args.timeout <= 0:
            raise ValueError("timeout must be positive and finite")
        if directory.exists() and not args.resume:
            raise ValueError("Output already exists; use --resume for the saved experiment")
        plan = load_plan(args.panel)
        reference, hardware = plan["profile_reference"], plan["execution_environment"]["hardware_snapshot"]
        if args.dry_run:
            verify_sources(plan)
            verify_hardware(hardware)
            print(json.dumps({"experiment_id": plan["experiment_id"], "output_dir": str(directory),
                              "cohort": plan["cohort"], "initial_calls": 100,
                              "additional_token_floor_per_question_arm": 6000,
                              "common_target_rule": "max(6000, each arm's first-five-call token cost)",
                              "arms": list(protocol.ARMS), "minimum_calls": 400,
                              "maximum_calls_safety_bound": 4900,
                              "final_call_count": "token-dependent, not fixed",
                              "model_digest": reference["model_digest"],
                              "ollama_version": plan["execution_environment"]["ollama_version"],
                              "original_ollama_version": reference["ollama_version"],
                              "hardware_check": "passed", "service_contacted": False,
                              "model_calls": 0, "files_written": False}, indent=2, allow_nan=False))
            return 0
        identity = execution_identity(plan)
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
                    active = manifest.get("active_call")
                    unknown = manifest.pop("request_outcome_uncertain", False)
                    if active and active["call_index"] >= len(generations):
                        unknown = True
                    if unknown:
                        manifest.setdefault("uncertain_request_history", []).append({
                            "active_call": active, "resumed_at": now(), "explicit_resume": True,
                            "cost": "unknown; an unreturned request may have executed and is not included in durable token totals"})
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
        print(f"Token-budget pilot setup/resume failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
