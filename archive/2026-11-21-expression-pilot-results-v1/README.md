# Completed expression pilot results preserved November 21, 2026

This immutable snapshot preserves **19 original files totaling 20,309,269 bytes**: all eight completed fault-continuation evidence/report files, its three bound recovery source/configuration/launcher files, the continuation tests, both current pilot guides, the results interpretation, and four saved-response diagnostic artifacts. Archiving and analysis added **zero model calls**. All **413** earlier archived files and the operational frozen inputs/evidence were SHA256-verified unchanged.

| Completed pilot | Preserved evidence |
| --- | --- |
| Expression fidelity | **200/200** generations and evaluations; [original completed snapshot](../2026-11-20-expression-pilots-v1/results/expression-fidelity-pilot/windows-v1/run-manifest.json) remains referenced without duplicating its raw evidence |
| Fault identification | **1,300/1,300** generations and evaluations; [completed child manifest](results/fault-identification-pilot/windows-os26300-v2/run-manifest.json), both journals and all reports copied here |

The fault child preserves the exact **900-call** original prefix and adds **400** generations under the prospective Windows-build amendment. The unchanged [original paused parent](../2026-11-20-expression-pilots-v1/results/fault-identification-pilot/windows-v1/run-manifest.json) remains a separate provenance anchor, not another 900 physical calls. Together the completed pilots contain **1,500 unique physical generations**.

[The environment sidecar](results/fault-identification-pilot/windows-os26300-v2/environment-continuation.json) binds the original parent hashes, the declared build-26200 to build-26300 change and the three separately versioned recovery inputs. [Continuation summary](results/fault-identification-pilot/windows-os26300-v2/continuation-summary.json) records calls 0–899 under the original build and 900–1299 under the amended build, separates their costs, and labels pooled timing as mixed-environment descriptive data. The OS boundary is confounded with task family and revision depth. Neither the archive nor the interpretation relabels those calls as one unchanged execution environment.

[The inventory](SHA256_INVENTORY.json) covers all **64 unique frozen inputs**: 61 inputs across the two legacy pilots, plus three recovery inputs. The new recovery files are copied here; the 61 legacy inputs refer to verified earlier archived copies. The inventory also references all six completed fidelity files and the three original parent files. All referenced files are byte-verified, including dependencies preserved before these pilots.

Read [the results report](docs/EXPRESSION_PILOT_RESULTS_V1.md) for primary comparisons, secondary round trajectories, uncertainty, delivery failures, compliance limits and suggested next steps. The [saved-response diagnostics](analysis/expression_pilot_results_v1/) preserve the independent structured-program audit and source-linked fault examples/tables. They do not repair outputs, change scores or add model judgments. The [current pilot guide](docs/EXPRESSION_AND_REVISION_PILOTS.md) and [continuation guide](docs/FAULT_PILOT_OS_CONTINUATION.md) supply interpretation and audit commands.

Runtime locks, pause markers and Python caches are excluded. This README and the generated inventory are excluded from the 19-original-file count. `tools/archive_project_history.py --check` verifies this snapshot, prior snapshots, referenced evidence and the separate local model backup without inference, downloads or writes.
