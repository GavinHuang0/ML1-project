"""Offline checks for the narrowly scoped Windows continuation amendment.

These tests never construct an Ollama client or dispatch model requests.
"""

import copy
from contextlib import redirect_stdout
import hashlib
import io
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import Mock, patch

from experiments.expression_pilots import os_continuation as continuation
from tests.test_expression_pilot_runner import FixtureClient, response


class EnvironmentChangeTests(unittest.TestCase):
    def setUp(self):
        self.original = {
            "platform": "Windows-11-10.0.26200-SP0",
            "architecture": "AMD64",
            "cpu_count": 16,
            "cpu": "AMD64 Family 25 Model 97 Stepping 2, AuthenticAMD",
            "memory_bytes": 33514393600,
            "hostname_sha256": "fixture-host",
            "nvidia_gpu_and_driver": "NVIDIA GeForce RTX 4070 SUPER, 12282 MiB, 621.24",
        }
        self.effective = {**self.original, "platform": "Windows-11-10.0.26300-SP0"}

    def test_only_declared_windows_build_transition_is_accepted(self):
        original, effective = copy.deepcopy(self.original), copy.deepcopy(self.effective)
        continuation.validate_environment_change(original, effective)
        self.assertEqual(original, self.original)
        self.assertEqual(effective, self.effective)

    def test_every_other_hardware_field_remains_frozen(self):
        for name in set(self.original) - {"platform"}:
            with self.subTest(field=name):
                changed = copy.deepcopy(self.effective)
                changed[name] = "unexpected hardware change"
                with self.assertRaises(ValueError):
                    continuation.validate_environment_change(self.original, changed)
        for name in set(self.original):
            with self.subTest(missing_field=name):
                changed = copy.deepcopy(self.effective)
                del changed[name]
                with self.assertRaises(ValueError):
                    continuation.validate_environment_change(self.original, changed)
        with self.assertRaises(ValueError):
            continuation.validate_environment_change(self.original, {**self.effective, "extra": "field"})

    def test_unchanged_reversed_and_unlisted_windows_builds_are_rejected(self):
        for platform in ("Windows-11-10.0.26200-SP0", "Windows-11-10.0.26400-SP0", "Linux"):
            with self.subTest(platform=platform):
                with self.assertRaises(ValueError):
                    continuation.validate_environment_change(self.original, {**self.effective, "platform": platform})
        with self.assertRaises(ValueError):
            continuation.validate_environment_change(self.effective, self.original)


class ContinuationIntegrityTests(unittest.TestCase):
    """Exercise the actual frozen prefix using isolated, disposable copies."""

    @classmethod
    def setUpClass(cls):
        cls.output_root = continuation.ROOT / "results/fault-identification-pilot"
        cls.temporary = tempfile.TemporaryDirectory(prefix=".os-continuation-test-", dir=cls.output_root)
        cls.scratch = Path(cls.temporary.name).resolve()
        if not cls.scratch.is_relative_to(cls.output_root.resolve()):
            raise AssertionError("Test scratch directory escaped the pilot output root")
        cls.template = cls.scratch / "prepared"
        cls.amendment = continuation.load_amendment()
        with patch.object(continuation, "hardware_identity", return_value=cls.amendment["amended_hardware"]), \
                patch.object(continuation.engine, "PilotClient", side_effect=AssertionError("offline test constructed a client")):
            cls.prepared = continuation.prepare(cls.template)

    @classmethod
    def tearDownClass(cls):
        if not cls.scratch.is_relative_to(cls.output_root.resolve()):
            raise AssertionError("Refusing to remove a scratch directory outside pilot outputs")
        cls.temporary.cleanup()

    def setUp(self):
        self.output = self.scratch / self._testMethodName
        shutil.copytree(self.template, self.output)
        self.no_client = patch.object(continuation.engine, "PilotClient", side_effect=AssertionError("offline test constructed a client"))
        self.no_client.start()
        self.addCleanup(self.no_client.stop)

    def read_json(self, name):
        return json.loads((self.output / name).read_text(encoding="utf-8"))

    def write_json(self, name, value):
        (self.output / name).write_bytes(continuation.json_bytes(value))

    def replace_sidecar_and_binding(self, sidecar):
        self.write_json(continuation.SIDECAR, sidecar)
        manifest = self.read_json("run-manifest.json")
        manifest["environment_continuation"] = continuation.metadata(self.output / continuation.SIDECAR, sidecar)
        self.write_json("run-manifest.json", manifest)

    def test_preparation_and_offline_audit_preserve_exact_900_call_prefix(self):
        self.assertEqual(self.prepared["model_calls"], 0)
        sidecar, manifest, _, generations, answers = continuation.audit(self.output)
        self.assertEqual((len(generations), len(answers)), (900, 900))
        self.assertEqual(manifest["hardware_snapshot"], self.amendment["original_hardware"])
        self.assertEqual(manifest["environment_continuation"]["hardware_snapshot_role"], "immutable_parent_reference_only")
        self.assertTrue(sidecar["amendment_declared_before_remaining_inference"])
        parent, original = continuation.verify_parent(self.amendment)
        self.assertEqual(manifest["segments"], original["segments"])
        for name in continuation.engine.JOURNALS:
            self.assertEqual((self.output / name).read_bytes(), (parent / name).read_bytes())

    def test_forged_sidecar_is_rejected_even_after_rebinding_its_hash(self):
        sidecar = self.read_json(continuation.SIDECAR)
        sidecar["amendment"]["reason"] = "a substituted amendment"
        self.replace_sidecar_and_binding(sidecar)
        with self.assertRaisesRegex(ValueError, "explicit amendment"):
            continuation.run(self.output)

    def test_recovery_source_binding_is_rejected_after_sidecar_rehash(self):
        sidecar = self.read_json(continuation.SIDECAR)
        name = next(iter(sidecar["recovery_source_sha256"]))
        sidecar["recovery_source_sha256"][name] = "0" * 64
        self.replace_sidecar_and_binding(sidecar)
        with self.assertRaisesRegex(ValueError, "source/config/launcher"):
            continuation.run(self.output)

    def test_changed_recovery_source_bytes_are_rejected_without_editing_source(self):
        source = Path(continuation.__file__).resolve()
        original_read = Path.read_bytes

        def changed_read(path):
            data = original_read(path)
            return data + b"\n# simulated source drift\n" if path.resolve() == source else data

        with patch.object(Path, "read_bytes", changed_read):
            with self.assertRaisesRegex(ValueError, "source/config/launcher"):
                continuation.run(self.output)

    def test_raw_parent_prefix_is_rejected_even_with_a_rehashed_checkpoint(self):
        path = self.output / "generations.jsonl"
        data = path.read_bytes()
        self.assertIn(b'"elapsed_seconds":', data)
        changed = data.replace(b'"elapsed_seconds":', b'"elapsed_seconds" :', 1)
        path.write_bytes(changed)
        manifest = self.read_json("run-manifest.json")
        manifest["evidence_checkpoint"]["generations.jsonl"]["sha256"] = hashlib.sha256(changed).hexdigest()
        self.write_json("run-manifest.json", manifest)
        with self.assertRaisesRegex(ValueError, "Imported parent prefix"):
            continuation.run(self.output)

    def test_inherited_segment_metadata_cannot_be_rewritten(self):
        manifest = self.read_json("run-manifest.json")
        manifest["segments"][0]["calls_after"] = 899
        self.write_json("run-manifest.json", manifest)
        with self.assertRaisesRegex(ValueError, "Inherited execution segments"):
            continuation.run(self.output)

    def test_new_segment_requires_declared_suffix_environment(self):
        for change in ("missing", "driver", "boundary"):
            with self.subTest(change=change):
                manifest = self.read_json("run-manifest.json")
                manifest["segments"] = manifest["segments"][:1]
                segment = {
                    "calls_before": 900, "calls_after": 900,
                    "effective_hardware_snapshot": copy.deepcopy(self.amendment["amended_hardware"]),
                    "environment_continuation_id": continuation.IDENTIFIER,
                }
                if change == "missing":
                    del segment["effective_hardware_snapshot"]
                elif change == "driver":
                    segment["effective_hardware_snapshot"]["nvidia_gpu_and_driver"] = "unexpected driver"
                else:
                    segment["calls_before"] = 899
                manifest["segments"].append(segment)
                self.write_json("run-manifest.json", manifest)
                with self.assertRaisesRegex(ValueError, "boundary/environment provenance"):
                    continuation.run(self.output)

    def test_effective_gpu_drift_is_rejected_before_client_creation(self):
        changed = {**self.amendment["amended_hardware"], "nvidia_gpu_and_driver": "unexpected driver"}
        with patch.object(continuation, "hardware_identity", return_value=changed):
            with self.assertRaisesRegex(ValueError, "amended 26300 environment"):
                continuation.run(self.output)

    def test_scoped_adapter_restores_all_engine_functions_after_exception(self):
        sidecar = self.read_json(continuation.SIDECAR)
        names = ("verify_sources", "verify_runtime", "checkpoint")
        originals = {name: getattr(continuation.engine, name) for name in names}
        with self.assertRaisesRegex(RuntimeError, "fixture interruption"):
            with continuation.engine_adapter(self.output, sidecar):
                for name, original in originals.items():
                    self.assertIsNot(getattr(continuation.engine, name), original)
                raise RuntimeError("fixture interruption")
        for name, original in originals.items():
            self.assertIs(getattr(continuation.engine, name), original)

    def test_adapter_tags_only_the_new_segment_with_effective_hardware(self):
        sidecar = self.read_json(continuation.SIDECAR)
        manifest = self.read_json("run-manifest.json")
        inherited = copy.deepcopy(manifest["segments"])
        manifest["segments"].append({"calls_before": 900})
        with continuation.engine_adapter(self.output, sidecar):
            continuation.engine.checkpoint(self.output, manifest)
        saved = self.read_json("run-manifest.json")
        self.assertEqual(saved["segments"][:-1], inherited)
        self.assertEqual(saved["segments"][-1]["effective_hardware_snapshot"], self.amendment["amended_hardware"])
        self.assertEqual(saved["segments"][-1]["environment_continuation_id"], continuation.IDENTIFIER)
        self.assertEqual(saved["hardware_snapshot"], self.amendment["original_hardware"])
        continuation.audit(self.output)

    def test_adapter_keeps_model_identity_checks_and_enforces_current_hardware(self):
        sidecar = self.read_json(continuation.SIDECAR)
        manifest = self.read_json("run-manifest.json")
        health = {"version": manifest["ollama_version"], "models": [{"name": "llama3.2:3b", "digest": manifest["model_digest"]}]}
        client = Mock()
        client.health.return_value = health
        with continuation.engine_adapter(self.output, sidecar):
            with patch.object(continuation, "hardware_identity", return_value=self.amendment["amended_hardware"]):
                continuation.engine.verify_runtime(client, manifest)
                client.health.return_value = {**health, "version": "unexpected-runtime"}
                with self.assertRaisesRegex(ValueError, "Model digest or Ollama version"):
                    continuation.engine.verify_runtime(client, manifest)
                client.health.return_value = health
            changed = {**self.amendment["amended_hardware"], "memory_bytes": 1}
            with patch.object(continuation, "hardware_identity", return_value=changed):
                with self.assertRaisesRegex(ValueError, "amended 26300 environment"):
                    continuation.engine.verify_runtime(client, manifest)

    def test_pending_derived_report_can_be_recovered_after_an_interruption(self):
        summary = self.read_json("continuation-summary.json")
        summary["status"] = "stale-before-last-durable-checkpoint"
        self.write_json("continuation-summary.json", summary)
        with self.assertRaisesRegex(ValueError, "continuation report differs"):
            continuation.audit(self.output)
        sidecar, _, _, generations, answers = continuation.audit(self.output, allow_pending_report=True)
        self.assertEqual((len(generations), len(answers)), (900, 900))
        continuation.write_reports(self.output, sidecar)
        continuation.audit(self.output)

    def test_pause_request_does_not_require_a_fresh_derived_report(self):
        manifest = self.read_json("run-manifest.json")
        manifest["status"] = "running"
        self.write_json("run-manifest.json", manifest)
        with redirect_stdout(io.StringIO()):
            self.assertEqual(continuation.main(["--output-dir", str(self.output), "--pause"]), 0)
        self.assertTrue((self.output / ".pause-request").exists())

    def test_resume_closes_an_unfinished_suffix_segment_before_appending(self):
        manifest = self.read_json("run-manifest.json")
        manifest["status"] = "running"
        manifest["segments"].append({
            "calls_before": 900,
            "effective_hardware_snapshot": copy.deepcopy(self.amendment["amended_hardware"]),
            "environment_continuation_id": continuation.IDENTIFIER,
        })
        self.write_json("run-manifest.json", manifest)
        client = FixtureClient(self.output)
        client.version, client.digest = manifest["ollama_version"], manifest["model_digest"]
        client.stop_after = 1
        with patch.object(continuation, "hardware_identity", return_value=self.amendment["amended_hardware"]), \
                patch.object(continuation.engine, "PilotClient", return_value=client), \
                redirect_stdout(io.StringIO()):
            self.assertEqual(continuation.run(self.output), 2)
        self.assertEqual(len(client.calls), 1)
        _, saved, _, generations, answers = continuation.audit(self.output)
        self.assertEqual((len(generations), len(answers)), (901, 901))
        self.assertEqual(saved["segments"][-2]["calls_after"], 900)
        self.assertEqual(saved["segments"][-1]["calls_before"], 900)
        self.assertEqual(saved["segments"][-1]["calls_after"], 901)

    def _resume_with_one_durable_reply_beyond_the_checkpoint(self, evaluated):
        _, manifest, plan, _, answers = continuation.audit(self.output)
        manifest["status"] = "running"
        manifest["segments"].append({
            "calls_before": 900,
            "effective_hardware_snapshot": copy.deepcopy(self.amendment["amended_hardware"]),
            "environment_continuation_id": continuation.IDENTIFIER,
        })
        self.write_json("run-manifest.json", manifest)
        call = continuation.engine.protocol.build_call(plan, 900, answers)
        prediction = {"explanation": "Use the givens.", "expression": "1/2", "decision": "retain",
                      "fault_target": "none", "fault_quote": "", "fault_reason": ""}
        generation = {**call, "type": "generation", "raw": response(json.dumps(prediction)), "elapsed_seconds": 0.2}
        with (self.output / "generations.jsonl").open("ab") as output:
            continuation.engine.append_record(output, generation)
        if evaluated:
            task = next(task for task in plan["tasks_snapshot"] if task["id"] == call["question_id"])
            answer = continuation.engine.evaluate_generation(plan, generation, task, answers)
            with (self.output / "answers.jsonl").open("ab") as output:
                continuation.engine.append_record(output, answer)
        client = FixtureClient(self.output)
        client.version, client.digest = manifest["ollama_version"], manifest["model_digest"]
        client.stop_after = 1
        with patch.object(continuation, "hardware_identity", return_value=self.amendment["amended_hardware"]), \
                patch.object(continuation.engine, "PilotClient", return_value=client), \
                redirect_stdout(io.StringIO()):
            self.assertEqual(continuation.run(self.output), 2)
        self.assertEqual(len(client.calls), 1)
        _, saved, _, generations, answers = continuation.audit(self.output)
        self.assertEqual((len(generations), len(answers)), (902, 902))
        self.assertEqual(generations[900], generation)
        self.assertEqual(saved["segments"][-2]["calls_after"], 901 if evaluated else 900)
        self.assertEqual(saved["segments"][-1]["calls_before"], 901 if evaluated else 900)
        self.assertEqual(saved["segments"][-1]["calls_after"], 902)

    def test_raw_orphan_is_evaluated_locally_without_regeneration(self):
        self._resume_with_one_durable_reply_beyond_the_checkpoint(evaluated=False)

    def test_durable_answer_beyond_checkpoint_is_reconciled_before_resuming(self):
        self._resume_with_one_durable_reply_beyond_the_checkpoint(evaluated=True)


if __name__ == "__main__":
    unittest.main()
