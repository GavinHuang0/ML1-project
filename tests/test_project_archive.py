"""Preserved evidence and local model backup verification; no inference."""

from contextlib import redirect_stderr, redirect_stdout
import copy
import csv
import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import archive_project_history as history


class ProjectArchiveTests(unittest.TestCase):
    def test_completed_long_horizon_keeps_prefix_reset_receipt_and_unknown_cost(self):
        archive = history.ROOT / "archive/2026-11-23-long-horizon-results-v1"
        inventory = json.loads((archive / "SHA256_INVENTORY.json").read_text(encoding="utf-8"))
        self.assertEqual((inventory["file_count"], inventory["total_bytes"]), (29, 227390328))
        self.assertEqual((inventory["new_model_calls"], inventory["analysis_model_calls"]), (0, 0))
        self.assertEqual((inventory["unique_durable_generations"], inventory["evaluated_answers"],
                          inventory["warmup_generations"]), (20400, 20400, 6))
        self.assertEqual((inventory["imported_prefix_calls"], inventory["new_continuation_generations"]), (18108, 2292))
        self.assertEqual(inventory["unknown_request_count"], 1)
        self.assertEqual((inventory["original_frozen_input_count"], inventory["recovery_source_count"]), (105, 4))
        self.assertEqual(len(inventory["source_inputs"]), 109)
        self.assertEqual(len(inventory["referenced_sources"]), 118)
        self.assertEqual(len(inventory["parent_archive_provenance"]), 12)
        self.assertEqual(len(inventory["prior_archive_preservation"]), 571)
        run = archive / "results/long-horizon-study/windows-v1"
        manifest = json.loads((run / "run-manifest.json").read_text(encoding="utf-8"))
        plan = json.loads((run / "plan.json").read_text(encoding="utf-8"))
        receipt = json.loads((archive / inventory["recovery_receipt"]).read_text(encoding="utf-8"))
        self.assertEqual((manifest["status"], manifest["calls_completed"], manifest["generations_saved"]),
                         ("complete", 20400, 20400))
        self.assertEqual(len(manifest["uncertain_request_history"]), 1)
        self.assertEqual(manifest["uncertain_request_history"][0]["active_call"]["call_index"], 18108)
        self.assertEqual(receipt["original_runner_status"], "complete")
        self.assertEqual(receipt["saved_calls_after"], 20400)
        self.assertEqual(receipt["unknown_request_history_entries"], 1)
        self.assertEqual(receipt["reset"]["action"], "selected_model_unloaded")
        self.assertFalse(receipt["automatic_retry_loop"])
        self.assertFalse(receipt["original_experiment_sources_edited"])
        self.assertEqual(receipt["model_generations_during_preparation"], 0)
        expected = {**plan["source_sha256"], **{
            str(history.ROOT / relative): digest for relative, digest in receipt["recovery_source_sha256"].items()}}
        inputs = {entry["original_absolute_path"]: entry for entry in inventory["source_inputs"]}
        self.assertEqual(set(inputs), set(expected))
        for name, digest in expected.items():
            self.assertEqual(inputs[name]["sha256"], digest)
            self.assertEqual(history.sha256(history.safe_member(history.ROOT, inputs[name]["workspace_archive_path"])),
                             digest)
        for name, digest in manifest["output_sha256"].items():
            self.assertEqual(history.sha256(run / name), digest)
        chunked = inventory["chunked_sources"]
        self.assertEqual(len(chunked), 2)
        self.assertEqual([len(source["chunks"]) for source in chunked], [4, 4])
        for source in chunked:
            name = Path(source["logical_archive_path"]).name
            self.assertEqual({key: source[key] for key in ("records", "bytes", "sha256")},
                             manifest["evidence_checkpoint"][name])
            self.assertEqual(source["imported_prefix"],
                             {**receipt["amendment"]["parent_files"][name], "records": 18108})
            self.assertFalse((run / name).exists())
            self.assertTrue(all(chunk["archive_path"].endswith(".chunk") for chunk in source["chunks"]))
        self.assertEqual(len((run / "warmups.jsonl").read_bytes().splitlines()), 6)
        summary = json.loads((run / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["physical_generation_cost"]["calls"], 20400)
        self.assertEqual(summary["physical_generation_cost"]["total_tokens"], 17936767)
        self.assertEqual(summary["unknown_request_count"], 1)
        self.assertFalse(summary["cost_accounting_complete"])
        self.assertFalse(summary["total_physical_cost_accounting_complete"])
        report = history.check_inventory(archive)
        self.assertEqual(report["imported_prefixes_verified"], 2)
        self.assertEqual(report["reconstructed_bytes_verified"], 222168495)
        self.assertEqual(report["reconstructed_records_verified"], 40800)
        self.assertTrue(all(entry["bytes"] <= 32 * 1024 * 1024 for entry in inventory["files"]))
        self.assertFalse((run / ".study.lock").exists())
        self.assertEqual(inventory["posthoc_audit_model_calls"], 0)
        self.assertTrue(inventory["frozen_primary_analysis_unchanged"])
        files = {entry["archive_path"] for entry in inventory["files"]}
        self.assertTrue({"docs/LONG_HORIZON_RESULTS_V1.md", "analysis/long_horizon_results/audit.py",
                         "analysis/long_horizon_results/audit.json", "tests/test_long_horizon_result_audit.py"}
                        .issubset(files))

    def test_interrupted_long_horizon_keeps_exact_chunked_journals_and_unknown_request(self):
        archive = history.ROOT / "archive/2026-11-23-long-horizon-interrupted-v1"
        inventory = json.loads((archive / "SHA256_INVENTORY.json").read_text(encoding="utf-8"))
        self.assertEqual((inventory["new_model_calls"], inventory["analysis_model_calls"]), (0, 0))
        self.assertEqual((inventory["file_count"], inventory["total_bytes"]), (26, 197940830))
        self.assertEqual((inventory["unique_durable_generations"], inventory["evaluated_answers"],
                          inventory["warmup_generations"]), (18108, 18108, 5))
        self.assertEqual(inventory["original_run_files"], 6)
        self.assertEqual(len(inventory["prior_archive_preservation"]), 543)
        self.assertEqual(len(inventory["source_inputs"]), 105)
        self.assertEqual(len(inventory["referenced_sources"]), 91)
        self.assertTrue(inventory["request_outcome_uncertain"])
        self.assertEqual(inventory["pending_call"]["call_index"], 18108)
        self.assertIn("token repeat limit reached", inventory["error"])
        run = archive / "results/long-horizon-study/windows-v1"
        manifest = json.loads((run / "run-manifest.json").read_text(encoding="utf-8"))
        plan = json.loads((run / "plan.json").read_text(encoding="utf-8"))
        self.assertEqual((manifest["status"], manifest["calls_completed"], manifest["generations_saved"]),
                         ("failed", 18108, 18108))
        self.assertEqual(manifest["active_call"], inventory["pending_call"])
        self.assertTrue(manifest["request_outcome_uncertain"])
        inputs = {entry["original_absolute_path"]: entry for entry in inventory["source_inputs"]}
        self.assertEqual(set(inputs), set(plan["source_sha256"]))
        for name, expected in plan["source_sha256"].items():
            entry = inputs[name]
            self.assertEqual(entry["sha256"], expected)
            self.assertEqual(history.sha256(history.safe_member(history.ROOT, entry["workspace_archive_path"])),
                             expected)
        chunked = inventory["chunked_sources"]
        self.assertEqual(len(chunked), 2)
        self.assertEqual(sorted(len(source["chunks"]) for source in chunked), [3, 4])
        for source in chunked:
            name = Path(source["logical_archive_path"]).name
            saved = manifest["evidence_checkpoint"][name]
            self.assertEqual({key: source[key] for key in ("records", "bytes", "sha256")}, saved)
            self.assertFalse((run / name).exists())
            self.assertTrue(source["terminal_newline"])
            self.assertTrue(all(chunk["bytes"] <= 32 * 1024 * 1024 for chunk in source["chunks"]))
            self.assertTrue(all(chunk["archive_path"].endswith(".chunk") for chunk in source["chunks"]))
        warmups = run / "warmups.jsonl"
        self.assertEqual(history.sha256(warmups), manifest["evidence_checkpoint"]["warmups.jsonl"]["sha256"])
        self.assertEqual(len(warmups.read_bytes().splitlines()), 5)
        report = history.check_inventory(archive)
        self.assertEqual(report["chunked_sources_verified"], 2)
        self.assertEqual(report["reconstructed_bytes_verified"], 197255517)
        self.assertEqual(report["reconstructed_records_verified"], 36216)
        self.assertTrue(all(entry["bytes"] <= 32 * 1024 * 1024 for entry in inventory["files"]))
        self.assertFalse((run / ".study.lock").exists())
        self.assertTrue((archive / inventory["supporting_abort_evidence"]).is_file())

    def test_completed_fresh_structure_preserves_unicode_suffix_and_bound_inputs(self):
        archive = history.ROOT / "archive/2026-11-23-fresh-structure-results-v1"
        inventory = json.loads((archive / "SHA256_INVENTORY.json").read_text(encoding="utf-8"))
        self.assertEqual((inventory["new_model_calls"], inventory["analysis_model_calls"]), (0, 0))
        self.assertEqual((inventory["file_count"], inventory["total_bytes"]), (25, 61310562))
        self.assertEqual((inventory["unique_generations"], inventory["imported_prefix_calls"],
                          inventory["new_continuation_generations"]), (6590, 6488, 102))
        self.assertEqual((inventory["original_frozen_input_count"], inventory["recovery_source_count"]), (89, 3))
        self.assertTrue(inventory["source_and_evidence_unchanged"])
        self.assertTrue(inventory["prior_archives_unchanged"])
        self.assertEqual(len(inventory["prior_archive_preservation"]), 516)
        inputs = {entry["original_absolute_path"]: entry for entry in inventory["source_inputs"]}
        self.assertEqual(len(inputs), 92)
        self.assertEqual(len(inventory["referenced_sources"]), 99)
        self.assertEqual(len(inventory["parent_provenance"]), 10)
        for entry in inputs.values():
            preserved = history.safe_member(history.ROOT, entry["workspace_archive_path"])
            self.assertEqual(preserved.stat().st_size, entry["bytes"])
            self.assertEqual(history.sha256(preserved), entry["sha256"])
        run = archive / "results/fresh-structure-study/windows-unicode-v2"
        bundle = json.loads((run / "study-manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(bundle["status"], "complete")
        for original, digest in bundle["source_sha256"].items():
            self.assertEqual(inputs[original]["sha256"], digest)
        sidecar = json.loads((run / "unicode-continuation.json").read_text(encoding="utf-8"))
        self.assertEqual(sidecar["new_calls_at_amendment"], 0)
        self.assertTrue(sidecar["declared_before_remaining_inference"])
        for relative, digest in sidecar["recovery_source_sha256"].items():
            self.assertEqual(history.sha256(archive / relative), digest)
        for relative, entry in sidecar["amendment"]["parent_files"].items():
            if relative.endswith(".jsonl"):
                prefix = (run / relative).read_bytes()[:entry["bytes"]]
                self.assertEqual(hashlib.sha256(prefix).hexdigest(), entry["sha256"])
        total, tokens = 0, 0
        for panel, count in (("panel-01", 3313), ("panel-02", 3277)):
            child = run / panel
            manifest = json.loads((child / "run-manifest.json").read_text(encoding="utf-8"))
            self.assertEqual((manifest["status"], manifest["calls_completed"], manifest["generations_saved"]),
                             ("complete", count, count))
            self.assertIsNone(manifest.get("active_call"))
            self.assertFalse(manifest.get("request_outcome_uncertain"))
            for name, saved in manifest["evidence_checkpoint"].items():
                path = child / name
                self.assertEqual(history.sha256(path), saved["sha256"])
                records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
                self.assertEqual(len(records), count)
                self.assertEqual([row["call_index"] for row in records], list(range(count)))
                if name == "generations.jsonl":
                    total += len(records)
                    tokens += sum(row["raw"]["prompt_eval_count"] + row["raw"]["eval_count"] for row in records)
            for name, digest in manifest["output_sha256"].items():
                self.assertEqual(history.sha256(child / name), digest)
            self.assertFalse((child / ".pilot.lock").exists())
        self.assertEqual((total, tokens), (6590, 3478632))
        for name, digest in bundle["output_sha256"].items():
            self.assertEqual(history.sha256(run / name), digest)
        summary = json.loads((run / "study-summary.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["physical_generation_cost"]["calls"], total)
        self.assertEqual(summary["physical_generation_cost"]["total_tokens"], tokens)
        self.assertTrue(summary["budget_equivalence"]["every_panel_within_predeclared_10_percent"])
        self.assertTrue(summary["budget_equivalence"]["cost_accounting_complete"])
        continuation = json.loads((run / "unicode-continuation-summary.json").read_text(encoding="utf-8"))
        self.assertEqual(continuation["status"], "complete")
        self.assertTrue(continuation["parent_unchanged"])
        self.assertFalse(continuation["scoring_changed"])
        self.assertFalse(continuation["model_runtime_changed"])
        self.assertEqual(len(continuation["transport_escaped_calls"]), 6)
        self.assertEqual(sum(row["additional_durable_calls"] for row in continuation["panels"].values()), 102)
        self.assertFalse((run / ".study.lock").exists())
        self.assertFalse((run / ".unicode.lock").exists())
        files = {entry["archive_path"] for entry in inventory["files"]}
        self.assertIn("docs/FRESH_STRUCTURE_RESULTS_V1.md", files)
        self.assertIn("analysis/fresh_structure_results/diagnostics.py", files)
        self.assertIn("analysis/fresh_structure_results/diagnostics.json", files)
        self.assertEqual(inventory["posthoc_diagnostics_model_calls"], 0)
        self.assertTrue(inventory["frozen_primary_analysis_unchanged"])

    def test_interrupted_fresh_structure_preserves_both_panels_and_unicode_boundary(self):
        archive = history.ROOT / "archive/2026-11-22-fresh-structure-interrupted-v1"
        inventory = json.loads((archive / "SHA256_INVENTORY.json").read_text(encoding="utf-8"))
        self.assertEqual((inventory["new_model_calls"], inventory["analysis_model_calls"]), (0, 0))
        self.assertEqual((inventory["file_count"], inventory["total_bytes"]), (34, 52337815))
        self.assertEqual(inventory["unique_generations"], 6488)
        self.assertTrue(inventory["source_and_evidence_unchanged"])
        self.assertTrue(inventory["prior_archives_unchanged"])
        self.assertEqual(len(inventory["prior_archive_preservation"]), 480)
        inputs = {entry["original_absolute_path"]: entry for entry in inventory["source_inputs"]}
        self.assertEqual(len(inputs), 89)
        self.assertEqual(len(inventory["referenced_sources"]), 73)
        for entry in inputs.values():
            preserved = history.safe_member(history.ROOT, entry["workspace_archive_path"])
            self.assertEqual(preserved.stat().st_size, entry["bytes"])
            self.assertEqual(history.sha256(preserved), entry["sha256"])
        run = archive / "results/fresh-structure-study/windows-v1"
        bundle = json.loads((run / "study-manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(bundle["status"], "failed")
        self.assertEqual(set(bundle["source_sha256"]), set(inputs))
        for original, digest in bundle["source_sha256"].items():
            self.assertEqual(inputs[original]["sha256"], digest)
        total = 0
        for panel, status, count in (("panel-01", "complete", 3313), ("panel-02", "failed", 3175)):
            child = run / panel
            manifest = json.loads((child / "run-manifest.json").read_text(encoding="utf-8"))
            self.assertEqual((manifest["status"], manifest["calls_completed"], manifest["generations_saved"]),
                             (status, count, count))
            self.assertIsNone(manifest.get("active_call"))
            self.assertFalse(manifest.get("request_outcome_uncertain"))
            for name, saved in manifest["evidence_checkpoint"].items():
                path = child / name
                self.assertEqual(history.sha256(path), saved["sha256"])
                records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
                self.assertEqual(len(records), count)
                self.assertEqual([row["call_index"] for row in records], list(range(count)))
                if name == "generations.jsonl":
                    total += len(records)
            for name, digest in manifest.get("output_sha256", {}).items():
                self.assertEqual(history.sha256(child / name), digest)
            self.assertFalse((child / ".pilot.lock").exists())
        answers = [json.loads(line) for line in (run / "panel-02/answers.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual((answers[388]["question_id"], answers[388]["agent_id"], answers[388]["arm"]),
                         ("fresh-v1-units-09-02", 3, "shared"))
        self.assertEqual(answers[388]["response"]["explanation"].count(chr(0xdede)), 2)
        self.assertEqual(total, 6488)
        self.assertFalse((run / ".study.lock").exists())

    def test_completed_token_budget_replication_preserves_two_panels_and_runtime_amendment(self):
        archive = history.ROOT / "archive/2026-11-21-token-budget-replication-v1"
        inventory = json.loads((archive / "SHA256_INVENTORY.json").read_text(encoding="utf-8"))
        self.assertEqual((inventory["analysis_model_calls"], inventory["new_model_calls"]), (0, 0))
        self.assertEqual((inventory["new_replication_generations"], inventory["historical_original_generations"],
                          inventory["all_three_unique_generations"]), (1711, 844, 2555))
        self.assertEqual(inventory["new_shared_initial_generations"], 200)
        self.assertEqual(inventory["file_count"], 33)
        self.assertTrue(inventory["source_and_evidence_unchanged"])
        self.assertTrue(inventory["prior_archives_unchanged"])
        self.assertEqual(len(inventory["prior_archive_preservation"]), 457)
        for relative, entry in inventory["prior_archive_preservation"].items():
            preserved = history.safe_member(history.ROOT, relative)
            if relative.startswith(history.MODEL_ARCHIVE + "/blobs/") and not preserved.exists():
                continue
            self.assertEqual(preserved.stat().st_size, entry["bytes"])
            self.assertEqual(history.sha256(preserved), entry["sha256"])
        inputs = {entry["original_absolute_path"]: entry for entry in inventory["source_inputs"]}
        self.assertEqual(len(inputs), 82)
        self.assertEqual(len(inventory["referenced_sources"]), 74)
        for entry in inputs.values():
            preserved = history.safe_member(history.ROOT, entry["workspace_archive_path"])
            self.assertEqual(preserved.stat().st_size, entry["bytes"])
            self.assertEqual(history.sha256(preserved), entry["sha256"])
        run = archive / "results/token-budget-replication/windows-v1"
        bundle = json.loads((run / "replication-manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(bundle["status"], "complete")
        self.assertEqual(bundle["panel_ids"], ["panel-02", "panel-03"])
        self.assertEqual(set(bundle["source_sha256"]), set(inputs))
        for original, digest in bundle["source_sha256"].items():
            self.assertEqual(inputs[original]["sha256"], digest)
        amendment = bundle["runtime_amendment"]
        self.assertEqual((amendment["original_ollama_version"], amendment["ollama_version"]),
                         ("0.40.16", "0.40.17"))
        self.assertTrue(amendment["original_comparison_runtime_confounded"])
        self.assertEqual(amendment["new_model_calls_at_amendment"], 0)
        self.assertEqual(amendment["allowed_change"],
                         {"ollama_version": {"before": "0.40.16", "after": "0.40.17"}})
        total_calls, initial_calls, tokens = 0, 0, 0
        primary = {}
        for panel_id, calls in (("panel-02", 855), ("panel-03", 856)):
            child = run / panel_id
            manifest = json.loads((child / "run-manifest.json").read_text(encoding="utf-8"))
            self.assertEqual((manifest["status"], manifest["calls_completed"], manifest["generations_saved"]),
                             ("complete", calls, calls))
            self.assertEqual(manifest["panel_id"], panel_id)
            self.assertEqual(manifest["ollama_version"], "0.40.17")
            self.assertEqual(manifest["profile_reference"]["ollama_version"], "0.40.16")
            self.assertEqual(manifest["model_digest"], amendment["model_digest"])
            self.assertEqual(manifest["hardware_snapshot"], amendment["hardware_snapshot"])
            self.assertEqual(len(manifest["source_sha256"]), 77)
            for original, digest in manifest["source_sha256"].items():
                self.assertEqual(inputs[original]["sha256"], digest)
            for filename, checkpoint in manifest["evidence_checkpoint"].items():
                path = child / filename
                self.assertEqual(history.sha256(path), checkpoint["sha256"])
                records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
                self.assertEqual(len(records), calls)
                self.assertEqual([row["call_index"] for row in records], list(range(calls)))
                self.assertTrue(all(row["panel_id"] == panel_id for row in records))
                if filename == "generations.jsonl":
                    total_calls += len(records)
                    initial_calls += sum(row["arm"] == "shared" for row in records)
                    tokens += sum(row["raw"]["prompt_eval_count"] + row["raw"]["eval_count"] for row in records)
            for filename, digest in manifest["output_sha256"].items():
                self.assertEqual(history.sha256(child / filename), digest)
            binding = bundle["input_binding"]["new_panels"][panel_id]
            self.assertEqual(history.sha256(child / "run-manifest.json"), binding["manifest_sha256"])
            self.assertEqual(history.sha256(child / "summary.json"), binding["summary_sha256"])
            summary = json.loads((child / "summary.json").read_text(encoding="utf-8"))
            primary[panel_id] = {row["arm"]: row["correct_questions"] for row in summary["comparisons"]
                                 if row["endpoint"] == "budget_pool"}
            self.assertTrue(summary["budget_equivalence"]["within_predeclared_10_percent"])
            self.assertTrue(summary["cost_accounting_complete"])
            self.assertFalse((child / ".pilot.lock").exists())
            self.assertFalse((child / ".pause-request").exists())
        self.assertEqual((total_calls, initial_calls, tokens), (1711, 200, 843445))
        self.assertEqual(primary, {"panel-02": {"communication": 3, "self_revision": 6, "independent": 4},
                                   "panel-03": {"communication": 6, "self_revision": 7, "independent": 5}})
        for filename, digest in bundle["output_sha256"].items():
            self.assertEqual(history.sha256(run / filename), digest)
        summary = json.loads((run / "replication-summary.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["primary_panel_ids"], ["panel-02", "panel-03"])
        self.assertEqual(summary["new_physical_generation_cost"]["calls"], 1711)
        self.assertEqual(summary["historical_original_generation_cost"]["calls"], 844)
        self.assertEqual(summary["all_three_unique_generation_cost"]["calls"], 2555)
        self.assertEqual(summary["new_physical_generation_cost"]["total_tokens"], 843445)
        self.assertTrue(summary["environment_comparability"]["new_panels_same_recorded_runtime"])
        self.assertTrue(summary["environment_comparability"]["original_comparison_runtime_confounded"])
        self.assertEqual(summary["environment_comparability"]["original_ollama_version"], "0.40.16")
        primary_counts = {row["arm"]: row["correct_question_panel_outcomes"]
                          for row in summary["primary"]["comparisons"] if row["endpoint"] == "budget_pool"}
        self.assertEqual(primary_counts, {"communication": 9, "self_revision": 13, "independent": 9})
        self.assertFalse(summary["selection_performed"])
        files = {entry["archive_path"] for entry in inventory["files"]}
        self.assertIn("docs/TOKEN_BUDGET_REPLICATION_RESULTS_V1.md", files)
        self.assertIn("config/token_budget_replication_environment.json", files)
        self.assertFalse((run / ".replication.lock").exists())
        self.assertFalse((archive / "results/token-budget-pilot").exists())

    def test_completed_token_budget_pilot_preserves_evidence_and_all_frozen_inputs(self):
        archive = history.ROOT / "archive/2026-11-21-token-budget-pilot-v1"
        inventory = json.loads((archive / "SHA256_INVENTORY.json").read_text(encoding="utf-8"))
        self.assertEqual((inventory["analysis_model_calls"], inventory["new_model_calls"]), (0, 0))
        self.assertEqual((inventory["unique_generations"], inventory["shared_initial_generations"],
                          inventory["branch_generations"]), (844, 100, 744))
        self.assertEqual(inventory["branch_generation_counts"],
                         {"communication": 126, "self_revision": 235, "independent": 383})
        self.assertTrue(inventory["source_and_evidence_unchanged"])
        self.assertTrue(inventory["prior_archives_unchanged"])
        self.assertEqual(len(inventory["prior_archive_preservation"]), 434)
        for relative, entry in inventory["prior_archive_preservation"].items():
            preserved = history.safe_member(history.ROOT, relative)
            if relative.startswith(history.MODEL_ARCHIVE + "/blobs/") and not preserved.exists():
                continue
            self.assertEqual(preserved.stat().st_size, entry["bytes"])
            self.assertEqual(history.sha256(preserved), entry["sha256"])
        inputs = {entry["original_absolute_path"]: entry for entry in inventory["source_inputs"]}
        self.assertEqual(len(inputs), 67)
        self.assertEqual(len(inventory["referenced_sources"]), 60)
        for entry in inputs.values():
            preserved = history.safe_member(history.ROOT, entry["workspace_archive_path"])
            self.assertEqual(preserved.stat().st_size, entry["bytes"])
            self.assertEqual(history.sha256(preserved), entry["sha256"])
        run = archive / "results/token-budget-pilot/windows-v1"
        manifest = json.loads((run / "run-manifest.json").read_text(encoding="utf-8"))
        self.assertEqual((manifest["status"], manifest["calls_completed"], manifest["generations_saved"]),
                         ("complete", 844, 844))
        self.assertEqual(manifest["hardware_snapshot"]["platform"], "Windows-11-10.0.26300-SP0")
        self.assertEqual(set(manifest["source_sha256"]), set(inputs))
        for original, digest in manifest["source_sha256"].items():
            self.assertEqual(inputs[original]["sha256"], digest)
        journals = {}
        for filename, checkpoint in manifest["evidence_checkpoint"].items():
            path = run / filename
            self.assertEqual(history.sha256(path), checkpoint["sha256"])
            records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(len(records), checkpoint["records"])
            self.assertEqual([row["call_index"] for row in records], list(range(844)))
            journals[filename] = records
        self.assertEqual(sum(row["arm"] == "shared" for row in journals["generations.jsonl"]), 100)
        self.assertEqual(sum(row["raw"]["prompt_eval_count"] + row["raw"]["eval_count"]
                             for row in journals["generations.jsonl"]), 417672)
        for filename, digest in manifest["output_sha256"].items():
            self.assertEqual(history.sha256(run / filename), digest)
        summary = json.loads((run / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(summary["physical_generation_cost"]["calls"], 844)
        self.assertTrue(summary["cost_accounting_complete"])
        self.assertTrue(summary["budget_equivalence"]["within_predeclared_10_percent"])
        primary = {row["arm"]: row["correct_questions"] for row in summary["comparisons"]
                   if row["endpoint"] == "budget_pool"}
        self.assertEqual(primary, {"communication": 5, "self_revision": 8, "independent": 5})
        files = {entry["archive_path"] for entry in inventory["files"]}
        self.assertIn("docs/TOKEN_BUDGET_RESULTS_V1.md", files)
        self.assertIn("docs/TOKEN_BUDGET_PILOT.md", files)
        self.assertFalse((run / ".pilot.lock").exists())
        self.assertFalse((run / ".pause-request").exists())

    def test_completed_expression_continuation_preserves_prefix_amendment_and_bound_inputs(self):
        archive = history.ROOT / "archive/2026-11-21-expression-pilot-results-v1"
        inventory = json.loads((archive / "SHA256_INVENTORY.json").read_text(encoding="utf-8"))
        self.assertEqual((inventory["analysis_model_calls"], inventory["new_model_calls"]), (0, 0))
        self.assertEqual((inventory["unique_generations"], inventory["imported_prefix_calls"],
                          inventory["new_continuation_generations"]), (1500, 900, 400))
        self.assertTrue(inventory["source_and_evidence_unchanged"])
        self.assertTrue(inventory["prior_archives_unchanged"])
        self.assertEqual(len(inventory["prior_archive_preservation"]), 413)
        for relative, entry in inventory["prior_archive_preservation"].items():
            preserved = history.safe_member(history.ROOT, relative)
            if relative.startswith(history.MODEL_ARCHIVE + "/blobs/") and not preserved.exists():
                continue
            self.assertEqual(preserved.stat().st_size, entry["bytes"])
            self.assertEqual(history.sha256(preserved), entry["sha256"])
        inputs = {entry["original_absolute_path"]: entry for entry in inventory["source_inputs"]}
        self.assertEqual(len(inputs), 64)
        for entry in inputs.values():
            preserved = history.safe_member(history.ROOT, entry["workspace_archive_path"])
            self.assertEqual(preserved.stat().st_size, entry["bytes"])
            self.assertEqual(history.sha256(preserved), entry["sha256"])
        run = archive / "results/fault-identification-pilot/windows-os26300-v2"
        manifest = json.loads((run / "run-manifest.json").read_text(encoding="utf-8"))
        amendment = json.loads((run / "environment-continuation.json").read_text(encoding="utf-8"))
        continuation = json.loads((run / "continuation-summary.json").read_text(encoding="utf-8"))
        self.assertEqual((manifest["status"], manifest["calls_completed"], manifest["generations_saved"]),
                         ("complete", 1300, 1300))
        self.assertEqual((continuation["imported_calls"], continuation["new_generations_saved"],
                          continuation["remaining_calls"]), (900, 400, 0))
        self.assertTrue(continuation["mixed_environment"])
        self.assertEqual(history.sha256(run / "environment-continuation.json"),
                         manifest["environment_continuation"]["sidecar_sha256"])
        self.assertEqual(manifest["environment_continuation"]["hardware_snapshot_role"],
                         "immutable_parent_reference_only")
        self.assertTrue(amendment["amendment_declared_before_remaining_inference"])
        self.assertEqual(amendment["new_calls_at_amendment"], 0)
        bound = {**manifest["source_sha256"], **amendment["recovery_source_sha256"]}
        self.assertEqual(len(bound), 63)
        for original, digest in bound.items():
            self.assertEqual(inputs[original]["sha256"], digest)
        parent = history.ROOT / "archive/2026-11-20-expression-pilots-v1/results/fault-identification-pilot/windows-v1"
        for filename, expected in amendment["amendment"]["parent_files"].items():
            preserved = parent / filename
            self.assertEqual(preserved.stat().st_size, expected["bytes"])
            self.assertEqual(history.sha256(preserved), expected["sha256"])
        for filename, checkpoint in manifest["evidence_checkpoint"].items():
            path = run / filename
            self.assertEqual(history.sha256(path), checkpoint["sha256"])
            rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(len(rows), 1300)
            self.assertEqual([row["call_index"] for row in rows], list(range(1300)))
            prefix = (parent / filename).read_bytes()
            self.assertEqual(path.read_bytes()[:len(prefix)], prefix)
        for filename, digest in manifest["output_sha256"].items():
            self.assertEqual(history.sha256(run / filename), digest)
        for filename, digest in continuation["legacy_pooled_report_sha256"].items():
            self.assertEqual(history.sha256(run / filename), digest)
        self.assertEqual([segment["range"] for segment in continuation["environment_segments"]],
                         [[0, 899], [900, 1299]])
        self.assertEqual([segment["hardware"]["platform"] for segment in continuation["environment_segments"]],
                         ["Windows-11-10.0.26200-SP0", "Windows-11-10.0.26300-SP0"])
        files = {entry["archive_path"] for entry in inventory["files"]}
        self.assertIn("docs/EXPRESSION_PILOT_RESULTS_V1.md", files)
        self.assertFalse((run / ".pilot.lock").exists())
        self.assertFalse((run / ".pause-request").exists())

    def test_experiment_snapshots_match_every_recorded_byte(self):
        reports = [history.check_inventory(history.ROOT / name) for name in history.EXPERIMENT_ARCHIVES]
        self.assertEqual([item["files_verified"] for item in reports], [39, 74, 69, 27, 33, 12, 15, 22, 29, 37, 22, 19, 21, 33, 34, 25, 26, 29])

    def test_expression_pilots_preserve_completed_fidelity_and_paused_fault_prefix(self):
        archive = history.ROOT / "archive/2026-11-20-expression-pilots-v1"
        inventory = json.loads((archive / "SHA256_INVENTORY.json").read_text(encoding="utf-8"))
        self.assertEqual((inventory["file_count"], inventory["total_bytes"]), (22, 14833321))
        self.assertEqual((inventory["new_model_calls"], inventory["analysis_model_calls"]), (0, 0))
        self.assertTrue(inventory["prior_archives_unchanged"])
        self.assertTrue(inventory["source_and_evidence_unchanged"])
        self.assertEqual(len(inventory["prior_archive_preservation"]), 389)
        for relative, entry in inventory["prior_archive_preservation"].items():
            preserved = history.safe_member(history.ROOT, relative)
            if relative.startswith(history.MODEL_ARCHIVE + "/blobs/") and not preserved.exists():
                continue
            self.assertEqual(preserved.stat().st_size, entry["bytes"])
            self.assertEqual(history.sha256(preserved), entry["sha256"])
        inputs = {entry["original_absolute_path"]: entry for entry in inventory["source_inputs"]}
        references = {entry["workspace_archive_path"] for entry in inventory["referenced_sources"]}
        self.assertEqual((len(inputs), len(references)), (61, 52))
        for entry in inputs.values():
            preserved = history.safe_member(history.ROOT, entry["workspace_archive_path"])
            self.assertEqual(preserved.stat().st_size, entry["bytes"])
            self.assertEqual(history.sha256(preserved), entry["sha256"])
        bindings = []
        for pilot, status, calls, planned in (("expression-fidelity-pilot", "complete", 200, 200),
                                              ("fault-identification-pilot", "paused", 900, 1300)):
            run = archive / "results" / pilot / "windows-v1"
            manifest = json.loads((run / "run-manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["status"], status)
            self.assertEqual((manifest["calls_completed"], manifest["generations_saved"]), (calls, calls))
            self.assertEqual(manifest["planned_new_calls"], planned)
            self.assertEqual(manifest["hardware_snapshot"]["platform"], "Windows-11-10.0.26200-SP0")
            self.assertEqual(manifest["execution_environment"]["hardware_snapshot"]["platform"],
                             "Windows-11-10.0.26200-SP0")
            self.assertEqual(len(manifest["source_sha256"]), 60)
            bindings.append(set(manifest["source_sha256"]))
            for original, digest in manifest["source_sha256"].items():
                self.assertEqual(inputs[original]["sha256"], digest)
            for filename, checkpoint in manifest["evidence_checkpoint"].items():
                path = run / filename
                self.assertEqual(history.sha256(path), checkpoint["sha256"])
                records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
                self.assertEqual(len(records), checkpoint["records"])
                self.assertEqual([row["call_index"] for row in records], list(range(calls)))
            for filename, digest in manifest.get("output_sha256", {}).items():
                self.assertEqual(history.sha256(run / filename), digest)
            self.assertFalse((run / ".pilot.lock").exists())
            self.assertFalse((run / ".pause-request").exists())
        self.assertEqual(bindings[0] | bindings[1], set(inputs))
        fault = inventory["fault_identification"]
        self.assertEqual((fault["next_call_index"], fault["remaining_calls"]), (900, 400))
        for filename in ("summary.json", "comparisons.csv", "per_question.csv"):
            self.assertFalse((archive / "results/fault-identification-pilot/windows-v1" / filename).exists())
        files = {entry["archive_path"] for entry in inventory["files"]}
        self.assertEqual(sum(path.startswith("experiments/expression_pilots/") for path in files), 4)
        self.assertEqual(sum(path.startswith("tests/test_expression_pilot_") for path in files), 3)
        self.assertIn("docs/EXPRESSION_AND_REVISION_PILOTS.md", files)
        self.assertFalse((archive / "results/full-experiment").exists())

    def test_full_study_supplement_preserves_reports_reviews_and_references_without_raw_duplication(self):
        archive = history.ROOT / "archive/2026-11-19-full-study-supplement-v1"
        inventory = json.loads((archive / "SHA256_INVENTORY.json").read_text(encoding="utf-8"))
        self.assertEqual(inventory["file_count"], 37)
        self.assertEqual(inventory["analysis_model_calls"], 0)
        self.assertEqual(inventory["validation_selected_primary_round"], 0)
        self.assertTrue(inventory["prior_archives_unchanged"])
        self.assertEqual(len(inventory["prior_archive_preservation"]), 350)
        for relative, entry in inventory["prior_archive_preservation"].items():
            preserved = history.safe_member(history.ROOT, relative)
            if relative.startswith(history.MODEL_ARCHIVE + "/blobs/") and not preserved.exists():
                # Optional ignored model blobs are absent from ordinary clones.
                continue
            self.assertEqual(preserved.stat().st_size, entry["bytes"])
            self.assertEqual(history.sha256(preserved), entry["sha256"])
        self.assertFalse((archive / "results/full-experiment").exists())
        files = {entry["original_absolute_path"]: entry for entry in inventory["files"]}
        inputs = {entry["original_absolute_path"]: entry for entry in inventory["source_inputs"]}
        references = {entry["workspace_archive_path"] for entry in inventory["referenced_sources"]}
        self.assertEqual(len(references), len(inventory["referenced_sources"]))
        self.assertEqual(len(references), 70)
        for entry in inputs.values():
            preserved = history.safe_member(history.ROOT, entry["workspace_archive_path"])
            self.assertEqual(preserved.stat().st_size, entry["bytes"])
            self.assertEqual(history.sha256(preserved), entry["sha256"])
        quant_path = archive / "results/full-study-supplement/study-v2-v1"
        manifest = json.loads((quant_path / "manifest.json").read_text(encoding="utf-8"))
        study_root = Path(manifest["study_directory"])
        bound = manifest["input_binding"]
        self.assertEqual(len(bound["study_files"]), 21)
        self.assertEqual(len(bound["frozen_sources"]), 49)
        for relative, digest in bound["study_files"].items():
            self.assertEqual(inputs[str(study_root / relative)]["sha256"], digest)
        for original, digest in bound["frozen_sources"].items():
            self.assertEqual(inputs[original]["sha256"], digest)
        for name, digest in manifest["output_sha256"].items():
            self.assertEqual(history.sha256(quant_path / name), digest)
        summary = json.loads((quant_path / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual((len(summary["sensitivity"]), summary["primary_round_unchanged"]), (15, 0))
        self.assertEqual({row["selected_round"] for row in summary["sensitivity"] if row["delta"] == 0}, {3})
        self.assertEqual({row["selected_round"] for row in summary["sensitivity"] if row["delta"] > 0}, {0})
        for subdir, manifest_name in (("annotations-v1", "run-manifest.json"), ("figures-v1", "manifest.json")):
            directory = archive / "results/full-study-supplement" / subdir
            sidecar = json.loads((directory / manifest_name).read_text(encoding="utf-8"))
            for original, digest in sidecar["input_sha256"].items():
                self.assertEqual(inputs[original]["sha256"], digest)
            for name, digest in sidecar["output_sha256"].items():
                self.assertEqual(history.sha256(directory / name), digest)
        annotations = json.loads((archive / "results/full-study-supplement/annotations-v1/annotations.json").read_text(encoding="utf-8"))
        self.assertEqual((annotations["reviewed_questions"], annotations["reviewed_unique_generations"]), (20, 700))
        for relative in ("analysis/full_study_v2_annotations/reasoning_evidence.json",
                         "analysis/full_study_v2_annotations/algebra_units.json",
                         "docs/FULL_STUDY_SUPPLEMENT_V1.md", "docs/FULL_STUDY_SUPPLEMENT_METHODS.md"):
            self.assertIn(str(history.ROOT / relative), files)

    def test_completed_full_study_preserves_phases_selection_and_every_frozen_input(self):
        archive = history.ROOT / "archive/2026-11-19-full-study-v2"
        run = archive / "results/full-experiment/study-v2"
        inventory = json.loads((archive / "SHA256_INVENTORY.json").read_text(encoding="utf-8"))
        study = json.loads((run / "study-manifest.json").read_text(encoding="utf-8"))
        self.assertEqual((inventory["file_count"], inventory["total_bytes"]), (29, 36486082))
        self.assertEqual((inventory["unique_generations"], inventory["shared_initial_generations"],
                          inventory["revision_generations"]), (3500, 500, 3000))
        self.assertEqual(study["status"], "complete")
        self.assertEqual((study["calls_completed"], study["generations_saved"]), (3500, 3500))
        self.assertEqual((len(inventory["source_inputs"]), len(inventory["referenced_sources"])), (49, 41))
        inputs = {entry["original_absolute_path"]: entry for entry in inventory["source_inputs"]}
        self.assertEqual(set(inputs), set(study["source_sha256"]))
        for original, digest in study["source_sha256"].items():
            self.assertEqual(inputs[original]["sha256"], digest)
            preserved = history.safe_member(history.ROOT, inputs[original]["workspace_archive_path"])
            self.assertEqual(history.sha256(preserved), digest)
        calibration_path = run / "artifacts/calibration.json"
        selection_path = run / "artifacts/selection.json"
        calibration = json.loads(calibration_path.read_text(encoding="utf-8"))
        selection = json.loads(selection_path.read_text(encoding="utf-8"))
        self.assertEqual(selection["primary_round"], 0)
        self.assertEqual(selection["self_revision_primary_round"], 0)
        self.assertFalse(selection["test_feedback_used"])
        self.assertEqual(study["artifact_sha256"]["calibration.json"], history.sha256(calibration_path))
        self.assertEqual(study["artifact_sha256"]["selection.json"], history.sha256(selection_path))
        self.assertEqual(min(selection["candidates"], key=lambda row: (row["objective"], row["round"]))["round"], 0)
        phase_groups = []
        total_initial = total_revisions = 0
        for phase, questions, calls in (("development", 20, 700), ("validation", 40, 1400), ("test", 40, 1400)):
            directory = run / "phases" / phase
            path = directory / "run-manifest.json"
            manifest = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(manifest["status"], "complete")
            self.assertEqual((manifest["calls_completed"], manifest["generations_saved"]), (calls, calls))
            self.assertEqual(len(manifest["tasks_snapshot"]), questions)
            self.assertTrue(all(task["split"] == phase for task in manifest["tasks_snapshot"]))
            phase_groups.append({task["group_id"] for task in manifest["tasks_snapshot"]})
            self.assertEqual(manifest["source_sha256"], study["source_sha256"])
            self.assertEqual(study["phases"][phase]["manifest_sha256"], history.sha256(path))
            for filename, checkpoint in manifest["evidence_checkpoint"].items():
                self.assertEqual(history.sha256(directory / filename), checkpoint["sha256"])
                self.assertEqual(len((directory / filename).read_bytes().splitlines()), checkpoint["records"])
            answers = [json.loads(line) for line in (directory / "answers.jsonl").read_text(encoding="utf-8").splitlines()]
            initial = sum(row["round"] == 0 and row["arm"] == "shared_initial" for row in answers)
            self.assertEqual(initial, questions * 5)
            total_initial += initial
            total_revisions += sum(row["round"] > 0 for row in answers)
            for filename, digest in manifest["output_sha256"].items():
                self.assertEqual(history.sha256(directory / filename), digest)
            summary = json.loads((directory / "summary.json").read_text(encoding="utf-8"))
            self.assertEqual(summary["phase"], phase)
            self.assertEqual(summary["source_generation_cost_including_initial_once"]["unique_calls"], calls)
            self.assertFalse(summary["test_round_selection_performed"])
            self.assertEqual(summary["comparison_rows"], 8)
            self.assertEqual(summary["per_question_rows"], questions * 8)
            if phase != "development":
                self.assertEqual(manifest["calibration_snapshot"], calibration)
                self.assertEqual(manifest["artifact_dependencies"]["calibration.json"]["sha256"], history.sha256(calibration_path))
            if phase == "test":
                self.assertEqual(manifest["selection_snapshot"], selection)
                self.assertEqual(manifest["artifact_dependencies"]["selection.json"]["sha256"], history.sha256(selection_path))
                self.assertEqual(summary["primary_round"], 0)
                self.assertEqual(summary["primary_comparison"]["round"], 0)
        self.assertEqual((total_initial, total_revisions), (500, 3000))
        for index, groups in enumerate(phase_groups):
            self.assertTrue(all(not groups & other for other in phase_groups[index + 1:]))

    def test_completed_architecture_runs_preserve_every_call_route_and_frozen_input(self):
        archive = history.ROOT / "archive/2026-11-18-architecture-pilots-v1"
        inventory = json.loads((archive / "SHA256_INVENTORY.json").read_text(encoding="utf-8"))
        self.assertEqual((inventory["file_count"], inventory["total_bytes"]), (22, 12841694))
        self.assertEqual((inventory["unique_generations"], inventory["shared_initial_generations"],
                          inventory["revision_generations"]), (1260, 180, 1080))
        self.assertEqual((len(inventory["source_inputs"]), len(inventory["referenced_sources"])), (52, 42))
        inputs = {entry["original_absolute_path"]: entry for entry in inventory["source_inputs"]}
        for run_name, agents, peers, calls in (("five-agent-pilot", 5, 4, 420),
                                             ("sparse-peer-pilot", 10, 2, 840)):
            run = archive / "results" / run_name / "windows-v1"
            manifest = json.loads((run / "run-manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["status"], "complete")
            self.assertEqual((manifest["calls_completed"], manifest["generations_saved"]), (calls, calls))
            self.assertEqual(manifest["configuration_snapshot"]["num_agents"], agents)
            self.assertEqual(manifest["configuration_snapshot"]["peer_count"], peers)
            self.assertEqual(set(inputs), set(manifest["source_sha256"]))
            for original, digest in manifest["source_sha256"].items():
                self.assertEqual(inputs[original]["sha256"], digest)
                preserved = history.safe_member(history.ROOT, inputs[original]["workspace_archive_path"])
                self.assertEqual(history.sha256(preserved), digest)
            for filename, checkpoint in manifest["evidence_checkpoint"].items():
                self.assertEqual(history.sha256(run / filename), checkpoint["sha256"])
                self.assertEqual(len((run / filename).read_bytes().splitlines()), checkpoint["records"])
            answers = [json.loads(line) for line in (run / "answers.jsonl").read_text(encoding="utf-8").splitlines()]
            self.assertEqual(sum(row["arm"] == "shared_initial" for row in answers), 12 * agents)
            self.assertEqual(sum(row["arm"] == "communication" for row in answers), 36 * agents)
            self.assertEqual(sum(row["arm"] == "self_revision" for row in answers), 36 * agents)
            for answer, position in zip(answers, manifest["call_positions"]):
                self.assertEqual(answer["peer_ids"], position["peer_ids"])
                self.assertEqual(answer["routing_seed"], position["routing_seed"])
                if answer["arm"] == "communication":
                    self.assertEqual(len(set(answer["peer_ids"])), peers)
                    self.assertNotIn(answer["agent_id"], answer["peer_ids"])
            for filename, digest in manifest["output_sha256"].items():
                self.assertEqual(history.sha256(run / filename), digest)
            for filename, count in (("comparisons.csv", 8), ("per_question.csv", 96)):
                with (run / filename).open(encoding="utf-8", newline="") as stream:
                    self.assertEqual(len(list(csv.DictReader(stream))), count)
            summary = json.loads((run / "summary.json").read_text(encoding="utf-8"))
            self.assertFalse(summary["selection_performed"])
            self.assertEqual(summary["source_generation_cost_including_initial_once"]["unique_calls"], calls)
            self.assertEqual(summary["semantic_groups"], 8)

    def test_completed_confirmation_preserves_raw_evidence_and_all_frozen_source_inputs(self):
        archive = history.ROOT / "archive/2026-11-18-confirmation-pilot-v1"
        run = archive / "results/confirmation-pilot/windows-v1"
        manifest = json.loads((run / "run-manifest.json").read_text(encoding="utf-8"))
        inventory = json.loads((archive / "SHA256_INVENTORY.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["status"], "complete")
        self.assertEqual((manifest["generations_saved"], manifest["calls_completed"]), (840, 840))
        self.assertEqual(len(manifest["source_sha256"]), 43)
        self.assertEqual((inventory["file_count"], len(inventory["referenced_sources"])), (15, 34))
        inputs = {entry["original_absolute_path"]: entry for entry in inventory["source_inputs"]}
        self.assertEqual(set(inputs), set(manifest["source_sha256"]))
        for original, digest in manifest["source_sha256"].items():
            self.assertEqual(inputs[original]["sha256"], digest)
            preserved = history.safe_member(history.ROOT, inputs[original]["workspace_archive_path"])
            self.assertEqual(history.sha256(preserved), digest)
        for name, checkpoint in manifest["evidence_checkpoint"].items():
            self.assertEqual(history.sha256(run / name), checkpoint["sha256"])
            self.assertEqual(len((run / name).read_bytes().splitlines()), checkpoint["records"])
        answers = [json.loads(line) for line in (run / "answers.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertEqual(sum(row["arm"] == "shared_initial" for row in answers), 120)
        self.assertEqual(sum(row["arm"] == "communication" for row in answers), 360)
        self.assertEqual(sum(row["arm"] == "self_revision" for row in answers), 360)
        self.assertEqual(manifest["hardware_snapshot"], manifest["execution_environment"]["hardware_snapshot"])
        self.assertIn("621.24", manifest["hardware_snapshot"]["nvidia_gpu_and_driver"])
        self.assertTrue(manifest["execution_environment"]["amendment"]["declared_before_confirmation_inference"])
        for name, digest in manifest["output_sha256"].items():
            self.assertEqual(history.sha256(run / name), digest)
        for name, count in (("comparisons.csv", 36), ("per_question.csv", 432)):
            with (run / name).open(encoding="utf-8", newline="") as stream:
                self.assertEqual(len(list(csv.DictReader(stream))), count)
        summary = json.loads((run / "summary.json").read_text(encoding="utf-8"))
        self.assertFalse(summary["selection_performed"])
        self.assertEqual(summary["questions"], 12)
        self.assertEqual(summary["semantic_groups"], 8)

    def test_completed_offline_snapshot_keeps_reports_and_exact_frozen_sources(self):
        archive = history.ROOT / "archive/2026-11-18-offline-policies-v1"
        run = archive / "results/offline-comparison/pilot-v1"
        manifest = json.loads((run / "run-manifest.json").read_text(encoding="utf-8"))
        inventory = json.loads((archive / "SHA256_INVENTORY.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["status"], "complete")
        self.assertEqual(manifest["additional_model_calls"], 0)
        self.assertEqual(manifest["analysis_scope"], "post_hoc_exploratory_eight_development_groups")
        self.assertFalse(manifest["selection_performed"])
        self.assertEqual(len(manifest["source_sha256"]), 8)
        copies = {item["original_absolute_path"]: item for item in inventory["files"]}
        for original, digest in manifest["source_sha256"].items():
            self.assertEqual(copies[original]["sha256"], digest)
            self.assertEqual(history.sha256(archive / copies[original]["archive_path"]), digest)
        for name, digest in manifest["output_sha256"].items():
            self.assertEqual(history.sha256(run / name), digest)
        for name, count in (("comparisons.csv", 36), ("per_question.csv", 288)):
            with (run / name).open(encoding="utf-8", newline="") as stream:
                self.assertEqual(len(list(csv.DictReader(stream))), count)

    def test_completed_recovery_keeps_every_revision_and_the_failed_prefix(self):
        run = history.ROOT / "archive/2026-11-17-communication-recovery-v2/results/communication-pilot/windows-v2"
        failed = history.ROOT / "archive/2026-11-17-communication-pilot-v1-failed/results/communication-pilot/windows-v1"
        manifest = json.loads((run / "run-manifest.json").read_text(encoding="utf-8"))
        summary = json.loads((run / "summary.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["status"], "complete")
        self.assertEqual(summary["imported_revision_calls"], 146)
        self.assertEqual(summary["new_calls"], 334)
        self.assertEqual(summary["total_revision_calls"], 480)
        self.assertEqual(summary["physical_unique_model_calls_including_initial"], 560)
        self.assertTrue(summary["protocol_amendment"]["post_failure"])
        self.assertFalse(summary["protocol_amendment"]["generation_protocol_changed"])
        self.assertEqual((run / "initial_panel.jsonl").read_bytes(), (failed / "initial_panel.jsonl").read_bytes())
        for name in ("generations.jsonl", "answers.jsonl"):
            self.assertTrue((run / name).read_bytes().startswith((failed / name).read_bytes()))
            self.assertEqual(len((run / name).read_bytes().splitlines()), 480)
            self.assertEqual(history.sha256(run / name), manifest["evidence_checkpoint"][name]["sha256"])
        answers = [json.loads(line) for line in (run / "answers.jsonl").read_text(encoding="utf-8").splitlines()]
        self.assertTrue(answers[145]["output_truncation_failure"])
        self.assertFalse(answers[145]["response"]["eligible"])
        self.assertEqual(answers[145]["response"]["status"], "invalid_json")
        self.assertEqual(history.sha256(run / "summary.json"), manifest["summary_sha256"])
        self.assertEqual(summary["primary_comparison_round"], 3)
        self.assertEqual(summary["primary_comparison"]["metrics"]["collective_accuracy"]["difference"], -0.125)

    def test_failed_snapshot_keeps_truncated_raw_without_inventing_an_answer(self):
        run = history.ROOT / "archive/2026-11-17-communication-pilot-v1-failed/results/communication-pilot/windows-v1"
        manifest = json.loads((run / "run-manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["status"], "failed")
        records = {}
        for name, count in (("initial_panel.jsonl", 80), ("generations.jsonl", 146), ("answers.jsonl", 145)):
            path = run / name
            records[name] = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(len(records[name]), count)
            self.assertEqual(manifest["evidence_checkpoint"][name]["records"], count)
            self.assertEqual(history.sha256(path), manifest["evidence_checkpoint"][name]["sha256"])
        failed = records["generations.jsonl"][-1]
        self.assertEqual(failed["call_index"], 145)
        self.assertEqual(failed["raw"]["done_reason"], "length")
        self.assertEqual(failed["raw"]["eval_count"], 1024)
        with self.assertRaises(json.JSONDecodeError):
            json.loads(failed["raw"]["message"]["content"])
        self.assertEqual(records["answers.jsonl"][-1]["call_index"], 144)
        self.assertFalse((run / "summary.json").exists())

    def test_available_local_model_blobs_match_manifest_and_tested_metadata(self):
        model = history.ROOT / history.MODEL_ARCHIVE
        inventory = json.loads((model / "SHA256_INVENTORY.json").read_text())
        if not all((model / item["archive_path"]).is_file() for item in inventory["files"]):
            self.skipTest("Optional local model blobs are not included in an ordinary Git clone")
        reports = history.check_all()
        self.assertEqual(reports[-1]["files_verified"], 8)
        self.assertEqual(reports[-1]["bytes_verified"], 2019395363)

    def test_checker_rejects_tampering_missing_members_and_path_traversal(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            artifact = root / "raw.jsonl"
            artifact.write_bytes(b"original\n")
            inventory = {"files": [{"archive_path": "raw.jsonl", "bytes": 9,
                                    "sha256": history.sha256(artifact)}]}
            (root / "SHA256_INVENTORY.json").write_text(json.dumps(inventory))
            self.assertEqual(history.check_inventory(root)["files_verified"], 1)
            artifact.write_bytes(b"modified\n")
            with self.assertRaisesRegex(ValueError, "differs"):
                history.check_inventory(root)
            artifact.unlink()
            with self.assertRaisesRegex(ValueError, "differs"):
                history.check_inventory(root)
            for path in ("../outside", "/absolute", "C:/outside", "a/../b", "a\\b", ".", ""):
                with self.subTest(path=path), self.assertRaises(ValueError):
                    history.safe_member(root, path)

    def chunked_fixture(self, root):
        data = '{"text":"caf\u00e9"}\n{"text":"\u0394"}\n'.encode("utf-8")
        # Deliberately split a UTF-8 character and a JSON record across chunks.
        boundary = data.index(b"\xc3") + 1
        chunks = []
        for index, block in enumerate((data[:boundary], data[boundary:])):
            path = root / f"chunk-{index}.bin"
            path.write_bytes(block)
            chunks.append({"archive_path": path.name, "bytes": len(block),
                           "sha256": hashlib.sha256(block).hexdigest()})
        source = {"logical_archive_path": "journals/original.jsonl", "bytes": len(data),
                  "sha256": hashlib.sha256(data).hexdigest(), "records": 2, "record_separator": "LF",
                  "terminal_newline": True, "chunk_size_limit": 32, "chunks": copy.deepcopy(chunks)}
        return data, {"schema_version": 2, "files": chunks, "file_count": 2,
                      "total_bytes": len(data), "chunked_sources": [source]}

    def test_chunked_checker_reconstructs_binary_utf8_without_writes(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            data, inventory = self.chunked_fixture(root)
            path = root / "SHA256_INVENTORY.json"
            path.write_text(json.dumps(inventory), encoding="utf-8")
            before = {p.name: p.read_bytes() for p in root.iterdir()}
            result = history.check_inventory(root)
            self.assertEqual(result["chunked_sources_verified"], 1)
            self.assertEqual(result["reconstructed_bytes_verified"], len(data))
            self.assertEqual(result["reconstructed_records_verified"], 2)
            self.assertEqual({p.name: p.read_bytes() for p in root.iterdir()}, before)

    def test_chunked_checker_verifies_imported_prefix_across_chunk_boundary(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            data, baseline = self.chunked_fixture(root)
            prefix = data[:data.index(b"\n") + 1]
            baseline["chunked_sources"][0]["imported_prefix"] = {
                "bytes": len(prefix), "sha256": hashlib.sha256(prefix).hexdigest(), "records": 1}
            path = root / "SHA256_INVENTORY.json"
            path.write_text(json.dumps(baseline), encoding="utf-8")
            self.assertEqual(history.check_inventory(root)["imported_prefixes_verified"], 1)
            for field, wrong in (("sha256", "0" * 64), ("records", 2), ("bytes", len(data) + 1)):
                changed = copy.deepcopy(baseline)
                changed["chunked_sources"][0]["imported_prefix"][field] = wrong
                path.write_text(json.dumps(changed), encoding="utf-8")
                with self.subTest(field=field), self.assertRaises(ValueError):
                    history.check_inventory(root)

    def test_chunked_checker_rejects_wrong_order_hash_counts_reuse_and_bounds(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            _, baseline = self.chunked_fixture(root)
            path = root / "SHA256_INVENTORY.json"
            changes = {
                "wrong_order": lambda source: source["chunks"].reverse(),
                "wrong_full_hash": lambda source: source.update(sha256="0" * 64),
                "wrong_full_bytes": lambda source: source.update(bytes=source["bytes"] + 1),
                "wrong_record_count": lambda source: source.update(records=3),
                "wrong_terminal_newline": lambda source: source.update(terminal_newline=False),
                "reused_chunk": lambda source: source["chunks"].append(copy.deepcopy(source["chunks"][0])),
                "missing_chunk": lambda source: source["chunks"].pop(),
                "unlisted_chunk": lambda source: source["chunks"][0].update(archive_path="unlisted.bin"),
                "oversized_chunk": lambda source: source.update(chunk_size_limit=1),
                "invalid_limit": lambda source: source.update(chunk_size_limit=history.MAX_ARCHIVE_CHUNK_BYTES + 1),
                "invalid_records": lambda source: source.update(records=True),
                "empty_chunks": lambda source: source.update(chunks=[]),
            }
            for name, mutate in changes.items():
                inventory = copy.deepcopy(baseline)
                mutate(inventory["chunked_sources"][0])
                path.write_text(json.dumps(inventory), encoding="utf-8")
                with self.subTest(name=name), self.assertRaises(ValueError):
                    history.check_inventory(root)

    def test_chunked_checker_rejects_tampering_even_when_component_hash_is_updated(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            _, inventory = self.chunked_fixture(root)
            member = root / inventory["files"][0]["archive_path"]
            member.write_bytes(b"X" + member.read_bytes()[1:])
            replacement = history.sha256(member)
            inventory["files"][0]["sha256"] = replacement
            inventory["chunked_sources"][0]["chunks"][0]["sha256"] = replacement
            (root / "SHA256_INVENTORY.json").write_text(json.dumps(inventory), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Reconstructed chunked source differs"):
                history.check_inventory(root)

    def test_chunked_checker_rejects_logical_and_component_path_traversal(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            _, baseline = self.chunked_fixture(root)
            path = root / "SHA256_INVENTORY.json"
            for unsafe in ("../outside", "/absolute", "C:/outside", "a/../b", "a\\b", ".", ""):
                for target in ("logical", "chunk"):
                    inventory = copy.deepcopy(baseline)
                    source = inventory["chunked_sources"][0]
                    if target == "logical":
                        source["logical_archive_path"] = unsafe
                    else:
                        source["chunks"][0]["archive_path"] = unsafe
                    path.write_text(json.dumps(inventory), encoding="utf-8")
                    with self.subTest(target=target, path=unsafe), self.assertRaises(ValueError):
                        history.check_inventory(root)

    def test_checker_rejects_tampered_or_escaping_referenced_sources(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            snapshot = root / "archive/new"
            snapshot.mkdir(parents=True)
            raw = snapshot / "raw.jsonl"
            raw.write_bytes(b"original\n")
            dependency = root / "archive/prior/source.py"
            dependency.parent.mkdir()
            dependency.write_bytes(b"source\n")
            reference = {"workspace_archive_path": "archive/prior/source.py", "bytes": 7,
                         "sha256": history.sha256(dependency)}
            inventory = {"files": [{"archive_path": "raw.jsonl", "bytes": 9,
                                     "sha256": history.sha256(raw)}],
                         "referenced_sources": [reference]}
            inventory_path = snapshot / "SHA256_INVENTORY.json"
            inventory_path.write_text(json.dumps(inventory))
            dependency.write_bytes(b"changed\n")
            with patch.object(history, "EXPERIMENT_ARCHIVES", ("archive/new",)):
                with self.assertRaisesRegex(ValueError, "Referenced preserved source differs"):
                    history.check_all(root)
                for relative in ("outside.py", "archive/../outside.py"):
                    reference["workspace_archive_path"] = relative
                    inventory_path.write_text(json.dumps(inventory))
                    with self.subTest(relative=relative), self.assertRaises(ValueError):
                        history.check_all(root)

    def test_check_cli_is_read_only_and_reports_failure_without_writes(self):
        with patch.object(history, "check_all", return_value=[{"files_verified": 69}]), \
                patch.object(Path, "write_bytes", side_effect=AssertionError("No writes")), \
                patch.object(Path, "write_text", side_effect=AssertionError("No writes")), \
                redirect_stdout(io.StringIO()) as output:
            self.assertEqual(history.main(["--check"]), 0)
        self.assertEqual(json.loads(output.getvalue())["status"], "verified")
        with patch.object(history, "check_all", side_effect=ValueError("Changed evidence")), \
                redirect_stderr(io.StringIO()) as errors:
            self.assertEqual(history.main(["--check"]), 1)
        self.assertIn("Changed evidence", errors.getvalue())

    def test_registry_distinguishes_available_weights_from_historical_metadata(self):
        registry = json.loads((history.ROOT / "archive/model-artifacts/registry.json").read_text())
        models = {item["tag"]: item for item in registry["models"]}
        self.assertEqual(set(models), {"llama3.2:3b", "qwen2.5:3b"})
        self.assertTrue(all(item["tested"] for item in models.values()))
        self.assertTrue(models["llama3.2:3b"]["physical_backup"]["available"])
        self.assertFalse(models["qwen2.5:3b"]["physical_backup"]["available"])
        self.assertNotIn("directory", models["qwen2.5:3b"]["physical_backup"])
        self.assertFalse(models["llama3.2:3b"]["physical_backup"]["large_blobs_versioned"])


if __name__ == "__main__":
    unittest.main()
