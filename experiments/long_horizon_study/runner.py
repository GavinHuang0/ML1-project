"""Durable eight-round paired study with separately journaled warm preloads.

Setup and audits never construct an inference client. Raw replies are fsynced
before scoring; a pending local evaluation is recovered without regeneration.
"""

import argparse
from collections import Counter
import copy
from fractions import Fraction
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time

from experiment_runtime import FileLock, PauseController, hardware_identity
from local_llm import OllamaClient
from run_format_followup import atomic_json, canonical, digest, installed_model, journal_records, snapshot_hash, strict_json
from experiments.fresh_structure_study import panel_runner as baseline
from experiments.fresh_structure_study import panel_analysis as frozen_analysis
from . import protocol, analysis

ROOT = Path(__file__).resolve().parents[2]
OUTPUT_ROOT = ROOT / "results/long-horizon-study"
DEFAULT_OUTPUT = OUTPUT_ROOT / "windows-v1"
ENVIRONMENT = ROOT / "config/long_horizon_environment.json"
INFERENCE_LOCK = ROOT / "results/.architecture-inference.lock"
JOURNALS = ("generations.jsonl", "answers.jsonl", "warmups.jsonl")
REPORTS = ("summary.json", "comparisons.csv", "per_question.csv")
ERRORS = (OSError, ValueError, KeyError, TypeError, RuntimeError)
SOURCE_FILES = (*baseline.SOURCE_FILES,
    "experiments/long_horizon_study/__init__.py", "experiments/long_horizon_study/protocol.py",
    "experiments/long_horizon_study/runner.py", "experiments/long_horizon_study/analysis.py",
    "experiments/long_horizon_study/bank.py", "config/long_horizon_study.json",
    "config/long_horizon_questions.json", "config/long_horizon_environment.json",
    "tools/run_long_horizon_study.ps1", "analysis/long_horizon_design/audit_bank.py",
    "analysis/long_horizon_design/bank_audit.json")
now = baseline.now


def json_bytes(value):
    return (json.dumps(value, indent=2, allow_nan=False) + "\n").encode("utf-8")


def snapshot_plan(plan):
    return {key: value for key, value in plan.items() if key != "call_positions"}


def load_plan():
    plan = protocol.core_plan()
    reference = baseline.load_reference()
    old_environment = baseline.load_environment(reference)
    environment = strict_json(ENVIRONMENT.read_text(encoding="utf-8"))
    if (environment["model_digest"] != reference["model_digest"]
            or environment["ollama_version"] != old_environment["ollama_version"]
            or environment["hardware_snapshot"] != old_environment["hardware_snapshot"]
            or environment["keep_alive"] != "30m" or environment["context_tokens"] != 16384
            or environment["baseline_sha256"] != digest((ROOT / "config/fresh_structure_environment.json").read_bytes())):
        raise ValueError("Warm study must preserve the selected model/runtime/hardware baseline")
    paths = {str((ROOT / name).resolve()) for name in SOURCE_FILES}
    paths.update(reference.get("evidence_sha256", {}))
    audit = strict_json((ROOT / "analysis/long_horizon_design/bank_audit.json").read_text(encoding="utf-8"))
    if audit.get("independent_reference_mismatches") != 0 or audit.get("calculator_witness_mismatches") != 0:
        raise ValueError("Independent new-bank reference audit did not pass")
    for name, expected in audit["input_sha256"].items():
        path = ROOT / name
        if digest(path.read_bytes()) != expected:
            raise ValueError(f"Independent bank audit input changed: {name}")
        paths.add(str(path.resolve()))
    plan.update(execution_environment=environment, model_digest=environment["model_digest"],
        ollama_version=environment["ollama_version"], hardware_snapshot=environment["hardware_snapshot"],
        source_sha256={name: digest(Path(name).read_bytes()) for name in sorted(paths)},
        schedule_sha256=snapshot_hash(plan["call_positions"]))
    return plan


def verify_sources(plan):
    for name, expected in plan["source_sha256"].items():
        if digest(Path(name).read_bytes()) != expected:
            raise ValueError(f"Frozen source/input changed: {name}")


def validate_output(path):
    candidate = Path(path).absolute()
    if candidate.resolve() != candidate or OUTPUT_ROOT.resolve() != OUTPUT_ROOT.absolute():
        raise ValueError("Use canonical output paths without links or junctions")
    if candidate == OUTPUT_ROOT or not candidate.is_relative_to(OUTPUT_ROOT):
        raise ValueError("Output must be a run folder beneath the long-horizon namespace")
    return candidate


class StudyClient(OllamaClient):
    def preload(self):
        return self._request("/api/generate", {"model": "llama3.2:3b", "stream": False,
            "keep_alive": "30m", "options": {"num_ctx": 16384}})

    def residency(self):
        return self._request("/api/ps")

    def chat(self, call):
        return self._request("/api/chat", {"model": "llama3.2:3b", "messages": call["messages"],
            "stream": False, "format": call["format"], "keep_alive": "30m",
            "options": {"seed": call["seed"], "temperature": .7, "num_predict": 1024, "num_ctx": 16384}})


def verify_runtime(client, plan):
    verify_sources(plan)
    health, model = installed_model(client)
    if health["version"] != plan["ollama_version"] or model["digest"] != plan["model_digest"]:
        raise ValueError("Model digest or Ollama version differs from the frozen warm-study baseline")
    if hardware_identity() != plan["hardware_snapshot"]:
        raise ValueError("Hardware differs from the prospective warm-study environment")


def validate_preload(row):
    raw = row["raw"]
    if (row.get("type") != "preload" or raw.get("done") is not True
            or raw.get("model", "llama3.2:3b") != "llama3.2:3b"
            or raw.get("response", "") != "" or raw.get("message", {}).get("content", "") != ""
            or any(type(raw.get(key, 0)) is not int or raw.get(key, 0) != 0
                   for key in ("prompt_eval_count", "eval_count"))):
        raise ValueError("Warm preload must return no generated experimental answer or tokens")
    duration(row["elapsed_seconds"])
    if row["operational_seconds"] != row["elapsed_seconds"]:
        raise ValueError("Preload overhead must be recorded separately without alteration")
    if row["panel_id"] not in protocol.PANEL_IDS or row["split"] not in protocol.PHASES:
        raise ValueError("Preload belongs to an undeclared panel/phase")


def loaded_model(raw, plan):
    models = raw.get("models")
    if not isinstance(models, list) or len(models) != 1:
        raise ValueError("Warm timing requires only the selected model resident; stop other local models first")
    model = models[0]
    if model.get("digest") != plan["model_digest"] or model.get("name", model.get("model")) != "llama3.2:3b":
        raise ValueError("Selected model is not resident; resume explicitly to preload it")
    if "context_length" in model and model["context_length"] != 16384:
        raise ValueError("Loaded model context differs from the frozen 16384 setting")
    return copy.deepcopy(model)


def duration(value):
    if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
        raise ValueError("Timing must be finite and nonnegative")
    return value


def vote_without_reference(task, rows):
    values = [frozen_analysis._value(row, task) for row in rows]
    votes = Counter(value for value in values if value is not None)
    maximum = max(votes.values(), default=0)
    winners = [value for value, count in votes.items() if count == maximum]
    return winners[0] if len(winners) == 1 else None


def score_generation(generation, task, previous, recovered=False):
    started = time.perf_counter()
    evaluated = protocol.evaluate_call(generation, generation["raw"], task)
    seconds = time.perf_counter() - started
    voting = {"current_round": 0.0, "accumulated": 0.0}
    if generation["agent_id"] == 4:
        for method in voting:
            started = time.perf_counter()
            rows = [*previous, evaluated]
            candidates = [row for row in rows if (
                row["round"] == generation["round"] and row["arm"] == generation["arm"]
                if method == "current_round" else row["arm"] in ("shared", generation["arm"]))]
            vote_without_reference(task, candidates)
            voting[method] = time.perf_counter() - started
    return {**evaluated, "evaluation_seconds": seconds,
            "operational_seconds": generation["prompt_seconds"] + generation["elapsed_seconds"] + seconds,
            "voting_seconds": voting, "evaluation_recovered": recovered}


class Journal:
    def __init__(self, path):
        data = path.read_bytes()
        self.hash = hashlib.sha256(data)
        self.records, self.bytes = len(data.splitlines()), len(data)
        self.stream = path.open("ab")

    def append(self, record):
        data = (json.dumps(record, allow_nan=False) + "\n").encode("utf-8")
        self.stream.write(data)
        self.stream.flush()
        os.fsync(self.stream.fileno())
        self.hash.update(data)
        self.records += 1
        self.bytes += len(data)

    def binding(self):
        return {"records": self.records, "bytes": self.bytes, "sha256": self.hash.hexdigest()}

    def close(self):
        self.stream.close()


def checkpoint(directory, manifest, writers):
    manifest["evidence_checkpoint"] = {name: writer.binding() for name, writer in writers.items()}
    manifest["calls_completed"] = writers["answers.jsonl"].records
    manifest["generations_saved"] = writers["generations.jsonl"].records
    manifest["updated_at"] = now()
    atomic_json(directory / "run-manifest.json", manifest)


def selection_bytes(plan, answers):
    validation = [row for row in answers if row["split"] == "validation"]
    if len(validation) != plan["validation_calls"]:
        raise ValueError("Both validation panels must finish before operational selection")
    return json_bytes(analysis.select_policies(snapshot_plan(plan), validation))


def verify_selection(directory, plan, answers, manifest, required=False):
    path = directory / "selection.json"
    confirmation = any(row["split"] == "confirmation" for row in answers)
    if path.exists():
        data = path.read_bytes()
        if data != selection_bytes(plan, answers):
            raise ValueError("Frozen validation selection does not reproduce")
        if manifest.get("selection_sha256") != digest(data):
            raise ValueError("Validation selection lost its manifest binding")
        if manifest.get("selection_locked_before_call_index") != plan["validation_calls"]:
            raise ValueError("Validation selection was not locked at the declared phase boundary")
        return strict_json(data.decode("utf-8"))
    if required or confirmation or manifest.get("selection_sha256") is not None:
        raise ValueError("Confirmation requires the prelocked validation selection")
    return None


def audit_state(directory, plan):
    verify_sources(plan)
    plan_data = (directory / "plan.json").read_bytes()
    if plan_data != json_bytes(snapshot_plan(plan)):
        raise ValueError("Saved prospective plan/schedule/source snapshot differs")
    manifest = strict_json((directory / "run-manifest.json").read_text(encoding="utf-8"))
    if manifest.get("plan_sha256") != digest(plan_data):
        raise ValueError("Manifest plan binding differs")
    parsed = {}
    for name in JOURNALS:
        rows, lines = journal_records(directory / name)
        saved = manifest["evidence_checkpoint"][name]
        count = saved["records"]
        prefix = b"".join(lines[:count])
        if (type(count) is not int or not 0 <= count <= len(rows) <= count + 1
                or digest(prefix) != saved["sha256"] or len(prefix) != saved["bytes"]):
            raise ValueError(f"Durable evidence prefix differs: {name}")
        parsed[name] = rows
    generations, answers, warmups = (parsed[name] for name in JOURNALS)
    if not 0 <= len(generations) - len(answers) <= 1:
        raise ValueError("Raw/evaluated journals do not form one durable call prefix")
    if manifest["calls_completed"] != manifest["evidence_checkpoint"]["answers.jsonl"]["records"]:
        raise ValueError("Manifest answer counter differs from its checkpoint")
    if manifest["generations_saved"] != manifest["evidence_checkpoint"]["generations.jsonl"]["records"]:
        raise ValueError("Manifest raw counter differs from its checkpoint")
    sessions = {}
    for index, row in enumerate(warmups):
        validate_preload(row)
        if row["warm_session_id"] != f"warm-{index + 1:04d}" or row["warm_session_id"] in sessions:
            raise ValueError("Warm-session sequence differs")
        if (type(row["call_index_before"]) is not int
                or not 0 <= row["call_index_before"] <= len(generations)
                or row["call_index_before"] >= plan["planned_calls"]):
            raise ValueError("Warm-session boundary is outside the durable prefix")
        boundary = plan["call_positions"][row["call_index_before"]]
        if (row["panel_id"], row["split"]) != (boundary["panel_id"], boundary["split"]):
            raise ValueError("Warm preload was not recorded at its declared panel/phase boundary")
        sessions[row["warm_session_id"]] = row
    checked = {}
    tasks = {task["id"]: task for task in plan["tasks_snapshot"]}
    generation_extras = {"type", "raw", "elapsed_seconds", "prompt_seconds", "warm_session_id", "residency_before"}
    timing_extras = {"evaluation_seconds", "operational_seconds", "voting_seconds", "evaluation_recovered"}
    for index, generation in enumerate(generations):
        question_key = generation["panel_id"], generation["question_id"]
        prior = checked.setdefault(question_key, [])
        expected = protocol.build_call(plan, index, prior)
        if set(generation) != set(expected) | generation_extras or generation["type"] != "generation":
            raise ValueError("Unexpected generation fields")
        if any(canonical(generation.get(key)) != canonical(value) for key, value in expected.items()):
            raise ValueError("Canonical call/seed/peer/history replay differs")
        session = sessions.get(generation["warm_session_id"])
        if (session is None or session["call_index_before"] > index
                or session["panel_id"] != generation["panel_id"] or session["split"] != generation["split"]):
            raise ValueError("Generation lacks a preceding matching warm-session admission")
        loaded_model({"models": [generation["residency_before"]]}, plan)
        duration(generation["elapsed_seconds"])
        duration(generation["prompt_seconds"])
        if type(generation["raw"].get("load_duration")) is not int or generation["raw"]["load_duration"] < 0:
            raise ValueError("Generation loading time must remain known")
        evaluated = protocol.evaluate_call(generation, generation["raw"], tasks[generation["question_id"]])
        if index < len(answers):
            answer = answers[index]
            if set(answer) != set(evaluated) | timing_extras:
                raise ValueError("Unexpected evaluated answer fields")
            if any(canonical(answer.get(key)) != canonical(value) for key, value in evaluated.items()):
                raise ValueError("Saved answer differs from exact raw-response evaluation")
            seconds = duration(answer["evaluation_seconds"])
            if (not isinstance(answer["evaluation_recovered"], bool)
                    or abs(answer["operational_seconds"] - generation["elapsed_seconds"] - generation["prompt_seconds"] - seconds) > 1e-8
                    or set(answer["voting_seconds"]) != {"current_round", "accumulated"}):
                raise ValueError("Measured operational timing components differ")
            duration(answer["operational_seconds"])
            for value in answer["voting_seconds"].values():
                duration(value)
            if generation["agent_id"] != 4 and any(answer["voting_seconds"].values()):
                raise ValueError("Voting time can only be charged at complete round boundaries")
        prior.append(evaluated)
    selection_path = directory / "selection.json"
    if selection_path.exists() and manifest.get("selection_sha256") is None:
        # A crash may occur after the immutable file fsync but before its
        # checkpoint binding. Recover only at the exact unexposed boundary.
        active = manifest.get("active_call")
        if (len(answers) != plan["validation_calls"] or len(generations) != len(answers)
                or any(row["split"] == "confirmation" for row in generations)
                or active and active["call_index"] >= plan["validation_calls"]
                or selection_path.read_bytes() != selection_bytes(plan, answers)):
            raise ValueError("Unbound selection cannot be recovered after confirmation exposure")
        manifest.update(selection_sha256=digest(selection_path.read_bytes()),
            selection_locked_before_call_index=plan["validation_calls"],
            selection_binding_recovery="exact durable validation-only selection reconciled before confirmation dispatch")
    selection = verify_selection(directory, plan, answers, manifest)
    if manifest["status"] == "complete":
        if len(answers) != plan["planned_calls"] or len(generations) != len(answers):
            raise ValueError("Completed study has missing calls")
        augmented = {**snapshot_plan(plan), **manifest, "selection_snapshot": selection}
        expected = analysis.report_bytes(augmented, answers, warmups)
        if set(manifest.get("output_sha256", {})) != set(REPORTS):
            raise ValueError("Completed report inventory differs")
        for name, data in expected.items():
            if (directory / name).read_bytes() != data or digest(data) != manifest["output_sha256"][name]:
                raise ValueError(f"Completed report does not reproduce: {name}")
    return manifest, generations, answers, warmups


class Progress:
    def __init__(self, total, stream=None):
        self.total, self.stream = total, stream or sys.stderr
        self.started = time.perf_counter()
        self.baseline = None

    def show(self, count, position=None):
        if self.baseline is None:
            self.baseline = count
        completed = count - self.baseline
        remaining = self.total - count
        elapsed = time.perf_counter() - self.started
        eta = f"{int(remaining*elapsed/max(1,completed)//60)}m" if completed else "warming up"
        fraction = count / self.total
        bar = "#" * int(24 * fraction) + "-" * (24 - int(24 * fraction))
        stage = "complete" if position is None else f"{position['split']} {position['panel_id']} R{position['round']} {position['arm']}"
        line = f"[{bar}] {fraction:5.1%} | {count}/{self.total} saved | {stage} | ETA {eta}"
        tty = getattr(self.stream, "isatty", lambda: False)()
        self.stream.write(("\r" if tty else "") + line + ("    " if tty else "\n"))
        self.stream.flush()


def execute(directory, plan, manifest, generations, answers, warmups, client, pause):
    writers = {name: Journal(directory / name) for name in JOURNALS}
    tasks = {task["id"]: task for task in plan["tasks_snapshot"]}
    progress = Progress(plan["planned_calls"])
    segments = manifest.setdefault("segments", [])
    if segments and "finished_at" not in segments[-1]:
        segments[-1].update(status="interrupted_recovered", calls_after=len(answers), finished_at=None)
    segments.append({"started_at": now(), "calls_before": len(answers)})
    manifest.update(status="running", last_started_at=now())
    manifest.pop("error", None)
    session = None
    by_question = {}
    for answer in answers:
        by_question.setdefault((answer["panel_id"], answer["question_id"]), []).append(answer)
    code = 0
    try:
        if len(generations) > len(answers):
            generation = generations[-1]
            prior = by_question.setdefault((generation["panel_id"], generation["question_id"]), [])
            answer = score_generation(generation, tasks[generation["question_id"]], prior, recovered=True)
            writers["answers.jsonl"].append(answer)
            answers.append(answer)
            prior.append(answer)
            manifest.pop("active_call", None)
        checkpoint(directory, manifest, writers)
        progress.show(len(answers), plan["call_positions"][len(answers)] if len(answers) < plan["planned_calls"] else None)
        while len(answers) < plan["planned_calls"]:
            if pause.requested():
                manifest["status"], code = "paused", 2
                break
            position = plan["call_positions"][len(answers)]
            if position["split"] == "confirmation":
                if not (directory / "selection.json").exists():
                    data = selection_bytes(plan, answers)
                    with (directory / "selection.json").open("xb") as output:
                        output.write(data)
                        output.flush()
                        os.fsync(output.fileno())
                    manifest["selection_sha256"] = digest(data)
                    manifest["selection_locked_before_call_index"] = len(answers)
                    checkpoint(directory, manifest, writers)
                if digest((directory / "selection.json").read_bytes()) != manifest["selection_sha256"]:
                    raise ValueError("Frozen validation selection changed before dispatch")
            verify_sources(plan)
            if session is None or (session["panel_id"], session["split"]) != (position["panel_id"], position["split"]):
                verify_runtime(client, plan)
                manifest["active_preload"] = {"warm_session_id": f"warm-{len(warmups)+1:04d}",
                                               "call_index_before": len(answers)}
                checkpoint(directory, manifest, writers)
                started = time.perf_counter()
                try:
                    raw = client.preload()
                except BaseException:
                    manifest["preload_outcome_uncertain"] = True
                    raise
                elapsed = time.perf_counter() - started
                session = {"type": "preload", "warm_session_id": f"warm-{len(warmups)+1:04d}",
                    "panel_id": position["panel_id"], "split": position["split"],
                    "call_index_before": len(answers), "raw": raw, "elapsed_seconds": elapsed,
                    "operational_seconds": elapsed, "started_at": now()}
                writers["warmups.jsonl"].append(session)
                warmups.append(session)
                manifest.pop("active_preload", None)
                checkpoint(directory, manifest, writers)
                validate_preload(session)
            residency = loaded_model(client.residency(), plan)
            prior = by_question.setdefault((position["panel_id"], position["question_id"]), [])
            started = time.perf_counter()
            call = protocol.build_call(plan, len(answers), prior)
            prompt_seconds = time.perf_counter() - started
            manifest["active_call"] = {key: call[key] for key in ("call_index", "panel_id", "question_id", "round", "arm", "agent_id")}
            checkpoint(directory, manifest, writers)
            # All expensive research integrity and checkpoint work precedes timing.
            verify_sources(plan)
            health, model = installed_model(client)
            if health["version"] != plan["ollama_version"] or model["digest"] != plan["model_digest"]:
                raise ValueError("Runtime identity changed before dispatch")
            started = time.perf_counter()
            try:
                raw = client.chat(call)
            except BaseException:
                manifest["request_outcome_uncertain"] = True
                raise
            generation = {**copy.deepcopy(call), "type": "generation", "raw": raw,
                "elapsed_seconds": time.perf_counter() - started, "prompt_seconds": prompt_seconds,
                "warm_session_id": session["warm_session_id"], "residency_before": residency}
            writers["generations.jsonl"].append(generation)
            generations.append(generation)
            checkpoint(directory, manifest, writers)
            if type(raw.get("load_duration")) is not int or raw["load_duration"] < 0:
                raise ValueError("Raw loading-duration metadata is missing; reply retained without retry")
            answer = score_generation(generation, tasks[call["question_id"]], prior)
            writers["answers.jsonl"].append(answer)
            answers.append(answer)
            prior.append(answer)
            manifest.pop("active_call", None)
            checkpoint(directory, manifest, writers)
            progress.show(len(answers), call)
        else:
            selection = verify_selection(directory, plan, answers, manifest, required=True)
            verify_runtime(client, plan)
            payloads = analysis.report_bytes({**snapshot_plan(plan), **manifest, "selection_snapshot": selection}, answers, warmups)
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
            manifest.update(status="complete", finished_at=now(), output_sha256={name: digest(data) for name, data in payloads.items()})
            progress.show(len(answers))
    except KeyboardInterrupt:
        manifest.update(status="interrupted", error="Durable replies remain available; resume audits before dispatch")
        code = 130
    except ERRORS as exc:
        manifest.update(status="failed", error=f"{type(exc).__name__}: {exc}")
        print(f"Eight-round study stopped: {exc}", file=sys.stderr)
        code = 1
    finally:
        segments[-1].update(finished_at=now(), calls_after=len(answers), status=manifest["status"])
        checkpoint(directory, manifest, writers)
        for writer in writers.values():
            writer.close()
        print(f"\n{manifest['status']}: {len(answers)} answers saved in {directory}")
    return code


def analyze_run(directory):
    directory = validate_output(directory)
    with FileLock(directory / ".study.lock"):
        plan = load_plan()
        manifest, generations, answers, warmups = audit_state(directory, plan)
    return {"offline_audit": "passed", "status": manifest["status"], "calls_completed": len(answers),
            "generations_saved": len(generations), "planned_calls": plan["planned_calls"],
            "preload_requests": len(warmups), "aggregate_reproduced": manifest["status"] == "complete",
            "model_calls": 0, "primary_round": 8, "primary_voter": "current_round"}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--timeout", type=float, default=600)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true")
    mode.add_argument("--resume", action="store_true")
    mode.add_argument("--pause", action="store_true")
    mode.add_argument("--analyze-run", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.analyze_run:
            print(json.dumps(analyze_run(args.analyze_run), indent=2))
            return 0
        directory = validate_output(args.output_dir)
        if args.pause:
            saved = strict_json((directory / "run-manifest.json").read_text(encoding="utf-8"))
            if saved["status"] == "complete":
                raise ValueError("Study already complete")
            (directory / ".pause-request").touch(exist_ok=True)
            print("Pause requested; the active reply will be saved before stopping.")
            return 0
        if not math.isfinite(args.timeout) or args.timeout <= 0:
            raise ValueError("Timeout must be positive and finite")
        plan = load_plan()
        if args.dry_run:
            verify_sources(plan)
            if hardware_identity() != plan["hardware_snapshot"]:
                raise ValueError("Hardware differs from the prospective environment")
            print(json.dumps({"study_id": plan["study_id"], "planned_calls": plan["planned_calls"],
                "validation_calls": plan["validation_calls"], "confirmation_calls": plan["confirmation_calls"],
                "rounds": 8, "agents": 5, "panels": list(protocol.PANEL_IDS),
                "primary": "confirmation_current_round_R8_communication_minus_self_revision",
                "voters": ["current_round", "accumulated"], "keep_alive": "30m",
                "warmup": "recorded_empty_preload_each_session_and_phase_panel_block",
                "output_dir": str(directory), "hardware_check": "passed", "model_calls": 0,
                "service_contacted": False, "files_written": False}, indent=2))
            return 0
        if directory.exists() and not args.resume:
            raise ValueError("Output exists; use --resume for its durable prefix")
        if not directory.exists() and args.resume:
            raise ValueError("Resume directory does not exist")
        if args.resume:
            saved = strict_json((directory / "run-manifest.json").read_text(encoding="utf-8"))
            if saved["status"] == "complete":
                raise ValueError("Study already complete; use --analyze-run without inference")
        client = StudyClient(timeout=args.timeout)
        verify_runtime(client, plan)
        INFERENCE_LOCK.parent.mkdir(parents=True, exist_ok=True)
        with FileLock(INFERENCE_LOCK):
            if not args.resume:
                directory.mkdir(parents=True, exist_ok=False)
            with FileLock(directory / ".study.lock"), PauseController(directory / ".pause-request") as pause:
                if args.resume:
                    manifest, generations, answers, warmups = audit_state(directory, plan)
                    active = manifest.get("active_call")
                    uncertain = manifest.pop("request_outcome_uncertain", False)
                    if uncertain or active and active["call_index"] >= len(generations):
                        manifest.setdefault("uncertain_request_history", []).append({"active_call": active,
                            "resumed_at": now(), "explicit_resume": True,
                            "cost": "unknown unreturned request may have executed; excluded from durable token/time sums"})
                    manifest.pop("active_call", None)
                    active_preload = manifest.pop("active_preload", None)
                    unreturned_preload = active_preload and not any(
                        row["warm_session_id"] == active_preload["warm_session_id"] for row in warmups)
                    if manifest.pop("preload_outcome_uncertain", False) or unreturned_preload:
                        manifest.setdefault("uncertain_preload_history", []).append({
                            "active_preload": active_preload, "resumed_at": now(), "explicit_resume": True,
                            "cost": "unknown unreturned empty preload overhead; no experimental answer requested"})
                else:
                    data = json_bytes(snapshot_plan(plan))
                    with (directory / "plan.json").open("xb") as output:
                        output.write(data)
                        output.flush()
                        os.fsync(output.fileno())
                    for name in JOURNALS:
                        (directory / name).touch(exist_ok=False)
                    manifest = {"study_id": protocol.STUDY_ID, "plan_sha256": digest(data),
                        "status": "prepared", "started_at": now(), "calls_completed": 0,
                        "generations_saved": 0, "request_timeout": args.timeout}
                    generations, answers, warmups = [], [], []
                pause.clear_request()
                return execute(directory, plan, manifest, generations, answers, warmups, client, pause)
    except KeyboardInterrupt:
        print("Setup interrupted; existing evidence remains available.", file=sys.stderr)
        return 130
    except ERRORS as exc:
        print(f"Eight-round study setup/resume failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
