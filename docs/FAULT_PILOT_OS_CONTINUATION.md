# Fault pilot: Windows-build continuation

**November 21 completion:** the child is complete at 1,300/1,300; its canonical continuation audit passes with zero model calls. It preserves the exact original 900-record prefix and contains all 400 planned suffix calls. The parent remains paused and unchanged. [Both pilot results and recommendations](EXPRESSION_PILOT_RESULTS_V1.md). No continuation calls remain; use `-AnalyzeRun` below for read-only verification. The preparation instructions record the historical procedure.

Prepared November 20, 2026. The reported Windows platform changed from `Windows-11-10.0.26200-SP0` to `Windows-11-10.0.26300-SP0` after the fault-identification pilot paused at **900/1,300** durable generations and evaluated answers. CPU, memory, machine identity, GPU and NVIDIA driver match the original record. The original strict resume check correctly stopped before making another model request.

The expression-fidelity pilot is already complete at 200/200. Its files and the original fault pilot remain unchanged and are preserved in the [expression-pilots archive](../archive/2026-11-20-expression-pilots-v1/README.md).

## Continue the remaining 400 calls

The new folder was prepared and audited with zero model calls. The following was the continuation command, now complete:

```powershell
Set-Location D:\ML1-project
.\tools\resume_fault_identification_pilot.ps1 -Resume
```

This operates on `results/fault-identification-pilot/windows-os26300-v2`, not the original `windows-v1`. The exact first 900 raw/evaluated records were copied without regeneration. Continuation began at canonical call 900, algebra-development-04, R2, agent 0, require_fault/self_revision, and added 400 calls, balanced at 100 per condition/information arm. The model, sampling settings, prompt/schema definitions, seeds, peer routing, calculator and exact scoring are unchanged.

Preview without inference or result writes:

```powershell
.\tools\resume_fault_identification_pilot.ps1 -DryRun
```

Pause using Ctrl+C once and wait for the current reply to be saved; run the same resume command afterward. From another terminal, `-Pause` requests a cooperative pause. Read-only audit after pausing or completing:

```powershell
.\tools\resume_fault_identification_pilot.ps1 -AnalyzeRun
```

The launcher detects Python 3.10+ and accepts `-Python C:\path\to\python.exe`. `-Timeout` changes the request timeout only. `-OutputDir` selects another already-prepared child folder beneath the fault-pilot namespace. `-Prepare` is an explicit creation mode and refuses the already-existing prepared folder; it is not needed now.

## What is pinned and preserved

- The original `results/fault-identification-pilot/windows-v1` manifest and both 900-record journals remain byte-identical. The preserved parent is still paused; it is not relabeled as complete.
- [The amendment](../config/fault_os_continuation.json) permits only the exact declared build transition. Other hardware changes, changed model digest/Ollama version, altered sources, changed parent bytes and modified imported prefixes are rejected.
- The original runner, configurations and three original pilot launchers remain unchanged because the completed and partial experiments bind their hashes. No generic ignore-hardware flag was added.
- [The new adapter](../experiments/expression_pilots/os_continuation.py) uses the frozen engine under a separately bound environment amendment. The legacy `hardware_snapshot` remains an **immutable parent reference**, with that role explicitly labeled in the child manifest. The effective build-26300 suffix hardware is stored in the sidecar and every appended execution segment.
- The child manifest binds `environment-continuation.json`; the sidecar binds the amendment, parent checkpoint and three new recovery source/configuration/launcher files. Its exact prefix and execution-segment provenance are checked on replay and before inference.
- Raw replies are durably saved before evaluation. Recovery handles pending local evaluation and interrupted segment checkpoints without regenerating durable replies. No automatic retries or response repairs are introduced. Unreturned requests can still have unknown server costs, which remain recorded separately.

## Interpretation of the continued run

This is an **environment-amended development continuation**, not a claim that all 1,300 calls used one unchanged OS environment. The remaining 400 calls comprise 100 algebra and 300 units revisions. All initial responses were generated before the OS change; the boundary also divides task families and revision depth. OS effects therefore cannot be isolated from those differences.

The original numerical report definitions remain intact. `continuation-summary.json` additionally separates prefix/suffix request, token and loading costs, identifies the effective hardware for each portion, and labels pooled timing as mixed-environment descriptive data. Importing the 900 records does not incur another 900 model calls. Use the **new continuation audit** so this provenance accompanies the numerical results.

Preparation, hardware preflight and canonical replay passed with no model calls. Nineteen focused continuation tests cover exact-prefix/source binding, sidecar and segment tampering, rejection of other hardware changes, adapter restoration, pause/report recovery, and interrupted/orphan response recovery using mocked model replies. The original environment check remains strict; a later confirmatory study can use a fresh single-environment run if required.
