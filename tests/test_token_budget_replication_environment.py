"""Exact prospective Ollama amendment; historical identities are never rewritten."""

import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from experiments.token_budget_replication import panel_runner


ROOT = Path(__file__).resolve().parents[1]
AMENDMENT = ROOT / "config/token_budget_replication_environment.json"
ORIGINAL = ROOT / "config/token_budget_environment.json"


class HealthOnlyClient:
    def __init__(self, version, model_digest):
        self.version, self.model_digest = version, model_digest

    def health(self):
        return {"version": self.version,
                "models": [{"name": "llama3.2:3b", "digest": self.model_digest}]}


class ReplicationEnvironmentTests(unittest.TestCase):
    def setUp(self):
        self.reference = panel_runner.load_reference()
        self.reference_before = copy.deepcopy(self.reference)
        self.amendment = json.loads(AMENDMENT.read_text(encoding="utf-8"))
        self.original_bytes = ORIGINAL.read_bytes()
        self.original = json.loads(self.original_bytes)

    def tearDown(self):
        self.assertEqual(self.reference, self.reference_before)
        self.assertEqual(ORIGINAL.read_bytes(), self.original_bytes)

    def load_copy(self, value):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "environment.json"
            path.write_text(json.dumps(value), encoding="utf-8")
            with patch.object(panel_runner, "ENVIRONMENT_PATH", path):
                return panel_runner.load_environment(self.reference)

    def test_runtime_amendment_preserves_historical_reference_and_hardware(self):
        environment = panel_runner.load_environment(self.reference)
        self.assertEqual(self.reference["ollama_version"], "0.40.16")
        self.assertEqual(environment["original_ollama_version"], "0.40.16")
        self.assertEqual(environment["ollama_version"], "0.40.17")
        self.assertEqual(environment["model_digest"], self.reference["model_digest"])
        self.assertEqual(environment["hardware_snapshot"], self.original["hardware_snapshot"])
        self.assertEqual(self.load_copy(self.amendment)["ollama_version"], "0.40.17")

    def test_other_runtime_changes_are_not_admitted(self):
        for key, version in (("ollama_version", "0.40.18"),
                             ("ollama_version", "0.40.16"),
                             ("original_ollama_version", "0.40.15")):
            with self.subTest(key=key, version=version):
                value = copy.deepcopy(self.amendment)
                value[key] = version
                with self.assertRaises(ValueError):
                    self.load_copy(value)

    def test_model_and_hardware_changes_are_rejected(self):
        value = copy.deepcopy(self.amendment)
        value["model_digest"] = "different-model"
        with self.assertRaises(ValueError):
            self.load_copy(value)
        for field, replacement in (("cpu_count", 32),
                                   ("platform", "Windows-11-10.0.26400-SP0"),
                                   ("nvidia_gpu_and_driver", "different driver")):
            with self.subTest(field=field):
                value = copy.deepcopy(self.amendment)
                value["hardware_snapshot"][field] = replacement
                with self.assertRaises(ValueError):
                    self.load_copy(value)

    def test_amendment_cannot_expand_its_allowed_change(self):
        value = copy.deepcopy(self.amendment)
        self.assertIn("allowed_change", value)
        value["allowed_change"] = {"ollama_version": {"before": "0.40.16", "after": "0.40.18"}}
        with self.assertRaises(ValueError):
            self.load_copy(value)

    def test_execution_identity_uses_effective_runtime_not_relabelled_reference(self):
        plan = panel_runner.load_plan("panel-02")
        identity = panel_runner.execution_identity(plan)
        self.assertEqual(plan["profile_reference"]["ollama_version"], "0.40.16")
        self.assertEqual(identity["profile_reference"]["ollama_version"], "0.40.16")
        self.assertEqual(identity["ollama_version"], "0.40.17")
        self.assertEqual(identity["model_digest"], self.reference["model_digest"])
        self.assertEqual(identity["hardware_snapshot"], self.original["hardware_snapshot"])
        for panel_id in ("panel-02", "panel-03"):
            other = panel_runner.execution_identity(panel_runner.load_plan(panel_id))
            self.assertEqual(other["ollama_version"], "0.40.17")

    def test_runtime_verification_accepts_only_declared_effective_version(self):
        plan = panel_runner.load_plan("panel-02")
        identity = panel_runner.execution_identity(plan)
        identity["source_sha256"] = {}  # Runtime-only unit test; full replay tests source hashes.
        with patch.object(panel_runner, "hardware_identity", return_value=identity["hardware_snapshot"]):
            panel_runner.verify_runtime(HealthOnlyClient("0.40.17", identity["model_digest"]), identity)
            for version in ("0.40.16", "0.40.18"):
                with self.subTest(version=version), self.assertRaises(ValueError):
                    panel_runner.verify_runtime(HealthOnlyClient(version, identity["model_digest"]), identity)
            with self.assertRaises(ValueError):
                panel_runner.verify_runtime(HealthOnlyClient("0.40.17", "different-model"), identity)

    def test_empty_journal_audit_separates_effective_and_historical_runtime(self):
        plan = panel_runner.load_plan("panel-02")
        identity = panel_runner.execution_identity(plan)
        fields = list(plan) + ["hardware_snapshot", "model_digest", "ollama_version"]
        manifest = {**identity, "status": "paused", "calls_completed": 0, "generations_saved": 0,
                    "evidence_checkpoint": {name: {"records": 0, "sha256": panel_runner.digest(b"")}
                                            for name in panel_runner.JOURNALS}}
        manifest["snapshot_sha256"] = panel_runner.snapshot_hash({key: manifest[key] for key in fields})
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)
            for filename in panel_runner.JOURNALS:
                (path / filename).write_bytes(b"")
            self.assertEqual(panel_runner.audit_resume(path, manifest, plan), ([], []))
            manifest["ollama_version"] = "0.40.16"
            manifest["snapshot_sha256"] = panel_runner.snapshot_hash({key: manifest[key] for key in fields})
            with self.assertRaises(ValueError):
                panel_runner.audit_resume(path, manifest, plan)


if __name__ == "__main__":
    unittest.main()
