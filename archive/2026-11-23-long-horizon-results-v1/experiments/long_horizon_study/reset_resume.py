"""One clean selected-model reset, then the frozen runner's explicit resume.

This does not change scoring, generation settings, candidates or failure
admission. It never retries a returned reply and never loops on server errors.
"""

import argparse
import json
import math
from pathlib import Path
import sys
import time

from experiment_runtime import FileLock
from run_format_followup import atomic_json, canonical, digest, strict_json, snapshot_hash
from . import protocol, runner as engine

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "config/long_horizon_reset_resume.json"
RECOVERY_ID = "long-horizon-single-clean-reset-v1"
RECOVERY_ROOT = ROOT / "results/long-horizon-study/recovery-repeat-reset-v1"
RECEIPT = RECOVERY_ROOT / "recovery.json"
SOURCES = ("experiments/long_horizon_study/reset_resume.py", "config/long_horizon_reset_resume.json",
           "tools/resume_long_horizon_study.ps1", "analysis/long_horizon_recovery/server_abort_evidence.json")
ERROR_TEXT = 'OllamaError: Ollama HTTP 500: {"error":"prediction aborted, token repeat limit reached"}'


def load_config():
    config = strict_json(CONFIG.read_text(encoding="utf-8"))
    if (config.get("recovery_id") != RECOVERY_ID
            or config.get("source_run") != "results/long-horizon-study/windows-v1"
            or config.get("saved_calls") != 18108 or config.get("planned_calls") != 20400
            or config.get("pending_call", {}).get("seed") != 913372993
            or config.get("policy") != "one_empty_selected_model_unload_then_original_same_seed_explicit_resume"):
        raise ValueError("Unexpected targeted reset amendment")
    return config


def sources():
    return {name: digest((ROOT / name).read_bytes()) for name in SOURCES}


def archive_check(config):
    from tools.archive_project_history import check_inventory
    path = ROOT / config["archive"]
    if digest((path / "SHA256_INVENTORY.json").read_bytes()) != config["archive_inventory_sha256"]:
        raise ValueError("Preserved checkpoint inventory changed")
    return check_inventory(path)


def boundary_check(config, canonical_replay=True):
    directory = engine.validate_output(ROOT / config["source_run"])
    for name, expected in config["parent_files"].items():
        path = directory / name
        data = path.read_bytes()
        if len(data) != expected["bytes"] or digest(data) != expected["sha256"]:
            raise ValueError(f"Interrupted checkpoint changed: {name}")
    plan = engine.load_plan()
    engine.verify_sources(plan)
    manifest = strict_json((directory / "run-manifest.json").read_text(encoding="utf-8"))
    if (manifest.get("status") != "failed" or manifest.get("error") != ERROR_TEXT
            or manifest.get("calls_completed") != config["saved_calls"]
            or manifest.get("generations_saved") != config["saved_calls"]
            or manifest.get("request_outcome_uncertain") is not True
            or manifest.get("active_call") != config["active_call"]):
        raise ValueError("This helper applies only to the preserved repeat-abort boundary")
    if canonical_replay:
        _, generations, answers, _ = engine.audit_state(directory, plan)
        if len(generations) != config["saved_calls"] or len(answers) != len(generations):
            raise ValueError("Expected an exact complete raw/evaluated prefix")
        prior = [row for row in answers if row["panel_id"] == config["pending_call"]["panel_id"]
                 and row["question_id"] == config["pending_call"]["question_id"]]
        call = protocol.build_call(plan, len(answers), prior)
        if any(call[key] != value for key, value in config["pending_call"].items()):
            raise ValueError("Pending call identity or seed differs")
        if snapshot_hash(call["messages"]) != config["pending_messages_sha256"]:
            raise ValueError("Pending prompt differs from the failed request")
    return directory, plan, manifest


def receipt_check(receipt, config):
    if (receipt.get("recovery_id") != RECOVERY_ID or receipt.get("amendment") != config
            or receipt.get("recovery_source_sha256") != sources()):
        raise ValueError("Recovery receipt or source binding differs")


def prepare():
    config = load_config()
    if RECEIPT.exists():
        raise ValueError("Recovery already prepared; use --check or --resume")
    directory = ROOT / config["source_run"]
    with FileLock(engine.INFERENCE_LOCK), FileLock(directory / ".study.lock"):
        archive_check(config)
        _, _, _ = boundary_check(config)
        RECOVERY_ROOT.mkdir(parents=True, exist_ok=False)
        receipt = {"recovery_id": RECOVERY_ID, "amendment": config,
            "recovery_source_sha256": sources(), "prepared_at": engine.now(), "status": "prepared",
            "model_generations_during_preparation": 0, "reset_requests_during_preparation": 0,
            "automatic_retry_loop": False, "original_experiment_sources_edited": False,
            "aborted_request_cost": "unknown; original resume records this explicitly, never as zero"}
        atomic_json(RECEIPT, receipt)
    return {"status": "prepared", "saved_calls": 18108, "remaining_slots": 2292,
            "pending_seed": 913372993, "receipt": str(RECEIPT), "model_calls": 0}


def reset_selected(client, plan):
    """Unload only this model; no prompts, seed changes or answer requests."""
    state = client.residency()
    models = state.get("models")
    if not isinstance(models, list):
        raise ValueError("Invalid model-residency metadata")
    for model in models:
        if (model.get("digest") != plan["model_digest"]
                or model.get("name", model.get("model")) != "llama3.2:3b"):
            raise ValueError("Another resident model is present; this helper will not unload it")
    if not models:
        return {"action": "already_unloaded", "request_sent": False, "elapsed_seconds": 0,
                "note": "No reset request was needed; this does not assign zero cost to the failed inference."}
    started = time.perf_counter()
    raw = client._request("/api/generate", {"model": "llama3.2:3b", "stream": False, "keep_alive": 0})
    elapsed = time.perf_counter() - started
    if (raw.get("done") is not True or raw.get("response", "") != ""
            or raw.get("message", {}).get("content", "") != ""
            or any(type(raw.get(key, 0)) is not int or raw.get(key, 0) != 0
                   for key in ("prompt_eval_count", "eval_count"))):
        raise ValueError("Empty unload returned unexpected generated content")
    after = client.residency()
    if not isinstance(after.get("models"), list) or any(
            model.get("digest") == plan["model_digest"] for model in after["models"]):
        raise ValueError("Selected model is still resident after the unload request")
    return {"action": "selected_model_unloaded", "request_sent": True, "raw": raw,
            "elapsed_seconds": elapsed, "residency_after": after,
            "cost_scope": "separate recovery maintenance overhead, outside warm policy time"}


def run(timeout=600):
    config = load_config()
    if not RECEIPT.exists():
        raise ValueError("Prepare and audit this recovery before running it")
    with FileLock(RECOVERY_ROOT / ".recovery.lock"):
        receipt = strict_json(RECEIPT.read_text(encoding="utf-8"))
        receipt_check(receipt, config)
        if receipt["status"] != "prepared":
            raise ValueError("The single reset attempt has already been used. Do not loop retries; inspect recovery.json and the current checkpoint.")
        directory = ROOT / config["source_run"]
        with FileLock(engine.INFERENCE_LOCK), FileLock(directory / ".study.lock"):
            directory, plan, before = boundary_check(config)
            archive_check(config)
            client = engine.StudyClient(timeout=timeout)
            engine.verify_runtime(client, plan)
            receipt.update(status="reset_requested", reset_requested_at=engine.now())
            atomic_json(RECEIPT, receipt)
            try:
                receipt["reset"] = reset_selected(client, plan)
            except BaseException as exc:
                receipt.update(status="reset_failed_or_uncertain", error=f"{type(exc).__name__}: {exc}")
                atomic_json(RECEIPT, receipt)
                raise
            receipt.update(status="reset_complete", reset_finished_at=engine.now())
            atomic_json(RECEIPT, receipt)
        # The frozen runner acquires the same project/experiment locks itself.
        receipt.update(status="resuming", original_resume_invoked_at=engine.now())
        atomic_json(RECEIPT, receipt)
        print("Selected-model reset recorded. Starting original same-seed resume; no retry loop.", flush=True)
        return_code = None
        try:
            return_code = engine.main(["--output-dir", str(directory), "--resume", "--timeout", str(timeout)])
            return return_code
        finally:
            current = strict_json((directory / "run-manifest.json").read_text(encoding="utf-8"))
            started = len(current.get("segments", [])) > len(before.get("segments", []))
            receipt.update(status="attempt_finished", original_runner_status=current["status"],
                saved_calls_after=current["calls_completed"], finished_at=engine.now(),
                original_runner_exit_code=return_code, original_execution_segment_started=started,
                same_position_repeat_abort=started and current["calls_completed"] == config["saved_calls"]
                    and current.get("error") == ERROR_TEXT,
                unknown_request_history_entries=len(current.get("uncertain_request_history", [])))
            atomic_json(RECEIPT, receipt)


def check():
    config = load_config()
    receipt = strict_json(RECEIPT.read_text(encoding="utf-8"))
    receipt_check(receipt, config)
    archive_check(config)
    if receipt["status"] == "prepared":
        boundary_check(config)
    return {"status": receipt["status"], "source_bindings": "passed", "archive": "passed",
            "single_reset_only": True, "model_calls": 0}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--prepare", action="store_true")
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--resume", action="store_true")
    parser.add_argument("--timeout", type=float, default=600)
    args = parser.parse_args(argv)
    try:
        if not math.isfinite(args.timeout) or args.timeout <= 0:
            raise ValueError("Timeout must be positive and finite")
        if args.prepare:
            result = prepare()
        elif args.check:
            result = check()
        else:
            return run(args.timeout)
        print(json.dumps(result, indent=2, allow_nan=False))
        return 0
    except KeyboardInterrupt:
        print("Recovery interrupted. Inspect the receipt before any additional reset attempt.", file=sys.stderr)
        return 130
    except engine.ERRORS as exc:
        print(f"Clean-reset recovery stopped: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
