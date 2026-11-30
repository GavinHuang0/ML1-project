# Expression pilots preserved on November 20, 2026

This immutable snapshot preserves **22 original files totaling 14,833,321 bytes**: the completed expression-fidelity pilot, the paused fault-identification pilot's exact saved prefix, nine new frozen implementation/configuration/launcher files, three focused test files, and the original pilot guide. Archiving added **zero model calls**. Both operational runs and all 389 earlier archive files were SHA256-verified unchanged.

| Preserved run | Status and evidence |
| --- | --- |
| [Expression fidelity](results/expression-fidelity-pilot/windows-v1/run-manifest.json) | **Complete: 200/200** raw generations and evaluated answers; manifest, both journals and all three reports preserved |
| [Fault identification](results/fault-identification-pilot/windows-v1/run-manifest.json) | **Paused: 900/1,300** raw generations and evaluated answers; manifest and both journals preserved; next call index **900**, with **400 calls remaining** |

The paused fault run contains 100 shared initial generations and 800 revisions. It has no completed reports and must not be presented as a completed 1,300-call experiment. Every preserved generation belongs to the original recorded **Windows-11-10.0.26200-SP0** environment, with Ollama 0.40.16, NVIDIA driver 621.24 and the exact Llama digest recorded in both manifests. A later operating-system environment is a separate execution boundary; this snapshot does not rewrite that recorded identity or infer missing responses.

The [inventory](SHA256_INVENTORY.json) covers every frozen input: each manifest binds **60 files**, and their union is **61** because each pilot binds its own configuration. **Nine** new source/configuration/launcher files are copied here; **52** byte-identical dependencies refer to verified earlier archives. Earlier raw full-study results and model weights are not duplicated. The inventory also records hashes for all earlier archive files present at preservation time.

The [tested implementation](experiments/expression_pilots/), [configurations](config/), [PowerShell launchers](tools/), [focused tests](tests/), and [original guide](docs/EXPRESSION_AND_REVISION_PILOTS.md) retain their tested bytes. The guide is a historical setup document and predates these completed/paused statuses; use the manifests and this inventory for the preserved run state.

Runtime locks, pause-request markers and Python caches are excluded. This README and the generated inventory are excluded from the 22-original-file count. `tools/archive_project_history.py --check` verifies this snapshot, all referenced preserved inputs, earlier snapshots, and the separate local model backup without inference or downloads.
