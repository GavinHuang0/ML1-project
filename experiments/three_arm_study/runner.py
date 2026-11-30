"""Durable fixed three-arm confirmation study with separately journaled warm preloads.

Dry runs and audits never construct an inference client. Raw replies are fsynced
before scoring; a pending local evaluation is recovered without regeneration.
"""

import argparse
import ast
from datetime import datetime, timezone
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
from . import protocol, analysis

ROOT = Path(__file__).resolve().parents[2]
OUTPUT_ROOT = ROOT / "results/three-arm-study"
DEFAULT_OUTPUT = OUTPUT_ROOT / "windows-v1"
ENVIRONMENT = ROOT / "config/three_arm_environment.json"
INFERENCE_LOCK = ROOT / "results/.architecture-inference.lock"
JOURNALS = ("generations.jsonl", "answers.jsonl", "warmups.jsonl")
REPORTS = ("summary.json", "comparisons.csv", "per_question.csv")
ERRORS = (OSError, ValueError, KeyError, TypeError, RuntimeError)
SOURCE_FILES = (
    "experiments/three_arm_study/__init__.py", "experiments/three_arm_study/protocol.py",
    "experiments/three_arm_study/runner.py", "experiments/three_arm_study/analysis.py",
    "experiments/three_arm_study/bank.py", "config/three_arm_study.json",
    "config/three_arm_questions.json", "config/three_arm_environment.json",
    "tools/run_three_arm_study.ps1", "analysis/three_arm_design/audit_bank.py",
    "analysis/three_arm_design/bank_audit.json", "analysis/three_arm_design/size_plan.py",
    "analysis/three_arm_design/size_plan.json")


def now():
    return datetime.now(timezone.utc).isoformat()



def json_bytes(value):
    return (json.dumps(value, indent=2, allow_nan=False) + "\n").encode("utf-8")


def snapshot_plan(plan):
    return {key: value for key, value in plan.items() if key != "call_positions"}


def local_source_closure(paths):
    """Freeze all local Python imports, including pure scorer dependencies."""
    pending = [Path(path).resolve() for path in paths]
    found = set()
    while pending:
        path = pending.pop()
        if path in found:
            continue
        if not path.is_file():
            raise ValueError(f"Missing frozen source/input: {path}")
        found.add(path)
        if path.suffix != ".py":
            continue
        parent = path.parent
        while parent != ROOT and parent.is_relative_to(ROOT):
            initializer = parent / "__init__.py"
            if initializer.is_file():
                pending.append(initializer.resolve())
            parent = parent.parent
        tree = ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path))
        for node in ast.walk(tree):
            modules = []
            if isinstance(node, ast.Import):
                modules.extend(name.name for name in node.names)
            elif isinstance(node, ast.ImportFrom):
                if node.level:
                    base = path.parent
                    for _ in range(node.level - 1):
                        base = base.parent
                    prefix = base.relative_to(ROOT).parts
                    module = tuple((node.module or "").split(".")) if node.module else ()
                    modules.append(".".join((*prefix, *module)))
                    modules.extend(".".join((*prefix, *module, name.name)) for name in node.names)
                else:
                    modules.append(node.module or "")
                    modules.extend((node.module + "." + name.name) for name in node.names if node.module)
            for name in modules:
                target = ROOT.joinpath(*name.split("."))
                for candidate in (target.with_suffix(".py"), target / "__init__.py"):
                    if candidate.is_file():
                        pending.append(candidate.resolve())
    return found


def load_plan():
    plan = protocol.core_plan()
    environment = strict_json(ENVIRONMENT.read_text(encoding="utf-8"))
    if (environment.get("model") != protocol.PROTOCOL["model"]
            or environment.get("model_digest") != "a80c4f17acd55265feec403c7aef86be0c25983ab279d83f3bcd3abbcb5b8b72"
            or environment.get("keep_alive") != "30m" or environment.get("context_tokens") != 16384
            or not environment.get("hardware_snapshot") or not environment.get("ollama_version")):
        raise ValueError("Capture the active execution environment with the selected model/profile before setup")
    paths = local_source_closure(ROOT / name for name in SOURCE_FILES)
    baseline_path = (ROOT / environment["baseline_path"]).resolve()
    if digest(baseline_path.read_bytes()) != environment["baseline_sha256"]:
        raise ValueError("Prospective environment amendment lost its historical baseline binding")
    paths.add(baseline_path)
    planning = strict_json((ROOT / "analysis/three_arm_design/size_plan.json").read_text(encoding="utf-8"))
    design = planning["recommended_design"]
    if (design["groups"] != protocol.PLANNED_GROUPS or design["questions"] != protocol.PLANNED_QUESTIONS
            or design["physical_generation_calls"] != protocol.PLANNED_CALLS
            or planning["new_model_calls"] != 0):
        raise ValueError("Prospective precision/power plan differs from the fixed study")
    for binding in planning["input_bindings"]:
        path = ROOT / binding["path"]
        data = path.read_bytes()
        if digest(data) != binding["sha256"] or len(data) != binding["bytes"]:
            raise ValueError(f"Prospective planning input changed: {binding['path']}")
        paths.add(path.resolve())
    audit = strict_json((ROOT / "analysis/three_arm_design/bank_audit.json").read_text(encoding="utf-8"))
    if audit.get("independent_reference_mismatches") != 0 or audit.get("calculator_witness_mismatches") != 0:
        raise ValueError("Independent fresh-bank reference audit did not pass")
    for name, expected in audit["input_sha256"].items():
        path = ROOT / name
        if digest(path.read_bytes()) != expected:
            raise ValueError(f"Independent bank audit input changed: {name}")
        paths.add(path.resolve())
    plan.update(execution_environment=environment, model_digest=environment["model_digest"],
        ollama_version=environment["ollama_version"], hardware_snapshot=environment["hardware_snapshot"],
        source_sha256={str(path): digest(path.read_bytes()) for path in sorted(paths)},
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
        raise ValueError("Output must be a run folder beneath the three-arm namespace")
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
    values = []
    for row in rows:
        response = row["response"]
        if not all(response.get(key) is True for key in ("eligible", "json_valid", "required_fields_valid", "calculator_success")):
            continue
        try:
            value = Fraction(response["computed_fraction"])
        except (KeyError, TypeError, ValueError, ZeroDivisionError) as exc:
            raise ValueError("Eligible response lacks an exact calculator value") from exc
        if task["probability"] and not 0 <= value <= 1:
            raise ValueError("Eligible probability response is out of range")
        values.append(value)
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
    if len(generations) > plan["planned_calls"]:
        raise ValueError("Raw journal exceeds the fixed schedule")
    if not 0 <= len(generations) - len(answers) <= 1:
        raise ValueError("Raw/evaluated journals do not form one durable call prefix")
    if manifest["calls_completed"] != manifest["evidence_checkpoint"]["answers.jsonl"]["records"]:
        raise ValueError("Manifest answer counter differs from its checkpoint")
    if manifest["generations_saved"] != manifest["evidence_checkpoint"]["generations.jsonl"]["records"]:
        raise ValueError("Manifest raw counter differs from its checkpoint")
    sessions = {}
    previous_boundary = -1
    for index, row in enumerate(warmups):
        validate_preload(row)
        if row["warm_session_id"] != f"warm-{index + 1:04d}" or row["warm_session_id"] in sessions:
            raise ValueError("Warm-session sequence differs")
        if (type(row["call_index_before"]) is not int
                or not 0 <= row["call_index_before"] <= len(generations)
                or row["call_index_before"] >= plan["planned_calls"]):
            raise ValueError("Warm-session boundary is outside the durable prefix")
        if row["call_index_before"] < previous_boundary:
            raise ValueError("Warm-session boundaries are not chronological")
        previous_boundary = row["call_index_before"]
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
    if manifest["status"] == "complete":
        if len(answers) != plan["planned_calls"] or len(generations) != len(answers):
            raise ValueError("Completed study has missing calls")
        augmented = {**snapshot_plan(plan), **manifest}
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
            verify_runtime(client, plan)
            payloads = analysis.report_bytes({**snapshot_plan(plan), **manifest}, answers, warmups)
            if set(payloads) != set(REPORTS):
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
            manifest.update(status="complete", finished_at=now(), output_sha256={name: digest(data) for name, data in payloads.items()})
            progress.show(len(answers))
    except KeyboardInterrupt:
        manifest.update(status="interrupted", error="Durable replies remain available; resume audits before dispatch")
        code = 130
    except ERRORS as exc:
        manifest.update(status="failed", error=f"{type(exc).__name__}: {exc}")
        print(f"Three-arm study stopped: {exc}", file=sys.stderr)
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
                "confirmation_calls": plan["confirmation_calls"],
                "rounds": 8, "agents": 5, "panels": list(protocol.PANEL_IDS),
                "primary": "confirmation_current_round_R8_communication_minus_self_revision",
                "selection": "none", "arms": list(protocol.ARMS),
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
        print(f"Three-arm study setup/resume failed: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
