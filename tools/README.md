# Repository maintenance tools

The [eight-round warm study](../docs/LONG_HORIZON_RESULTS_V1.md) is complete at 20,400 calls. Verify with `.\tools\run_long_horizon_study.ps1 -AnalyzeRun results/long-horizon-study/windows-v1`; no inference remains. The one-use [reset helper](../docs/LONG_HORIZON_REPEAT_RECOVERY.md) already succeeded and must not be rerun. Reproduce the separate exact-CI and zero-penalty tie audit with `python -m analysis.long_horizon_results.audit --check`; it changes no frozen result. The original launcher remains available for its declared dry-run and analysis modes.

The [fresh-template confirmation](../docs/FRESH_STRUCTURE_RESULTS_V1.md) is complete at 6,590 calls. Use `.\tools\resume_fresh_structure_study.ps1 -AnalyzeRun` to replay all evidence and reproduce child/aggregate reports without inference. No calls remain. The [recovery amendment](../docs/FRESH_STRUCTURE_UNICODE_RECOVERY.md) preserves 6,488 imported calls and adds 102; the original launcher and failed parent remain frozen. Exploratory saved-pool diagnostics reproduce with `python -m analysis.fresh_structure_results.diagnostics --check`. The [eighty question texts](../docs/FRESH_STRUCTURE_QUESTIONS.md) remain available for inspection.

The [two additional seed panels](../docs/TOKEN_BUDGET_REPLICATION_RESULTS_V1.md) are complete. Use `.\tools\run_token_budget_replication.ps1 -AnalyzeRun results/token-budget-replication/windows-v1` to verify all 1,711 new raw/evaluated calls, child report bytes and the aggregate without inference. Both panels record 0.40.17; the original 0.40.16 evidence is preserved separately. No inference remains for this replication.

The three-arm [matched-token-budget pilot](../docs/TOKEN_BUDGET_RESULTS_V1.md) is complete at 844 calls. Use `.\tools\run_token_budget_pilot.ps1 -AnalyzeRun results/token-budget-pilot/windows-v1` for read-only replay without Ollama. No inference remains. The [original procedure](../docs/TOKEN_BUDGET_PILOT.md) documents launch/pause/resume and its approximate progress/ETA bar.

Run these modules from the repository root. They use the Python standard library.

| Command | Purpose |
| --- | --- |
| `python -m tools.archive_project_history --check` | Read-only byte verification of all dated snapshots, referenced inputs and available local model backup |
| `python -m tools.fix_windows_checkout --check` | Read-only LF/configuration diagnosis |
| `python -m tools.fix_windows_checkout` | Restore verified configuration line endings with original-byte backups; run before an experiment |
| `python -m tools.setup_models --check` | Check the local Ollama model installation |
| `python -m tools.setup_models` | Install the configured model; `--smoke` additionally makes a test generation |

These replaced root-level script paths during repository organization. Existing source snapshots under `archive/` keep their original paths and bytes. See [repository layout](../docs/REPOSITORY_LAYOUT.md) and [Windows setup](../docs/WINDOWS_RUN_GUIDE.md).

## Completed development-pilot audits

Both pilots are complete. Verify without inference using `.\tools\run_expression_fidelity_pilot.ps1 -AnalyzeRun results/expression-fidelity-pilot/windows-v1` and `.\tools\resume_fault_identification_pilot.ps1 -AnalyzeRun`. The child contains all 1,300 fault calls and the original 900-call parent remains unchanged. [Results and recommendations](../docs/EXPRESSION_PILOT_RESULTS_V1.md) · [Recovery design and audit](../docs/FAULT_PILOT_OS_CONTINUATION.md)

From the repository root, `.\tools\run_expression_fidelity_pilot.ps1` runs the 200-call format comparison and `.\tools\run_fault_identification_pilot.ps1` runs the separate 1,300-call revision-policy comparison. Both use the shared `run_expression_pilot.ps1` launcher, detect a working Python interpreter, and accept `-DryRun`, `-Resume`, `-Pause`, `-AnalyzeRun`, `-OutputDir`, `-Timeout` and `-Python`. [Design and commands](../docs/EXPRESSION_AND_REVISION_PILOTS.md)
