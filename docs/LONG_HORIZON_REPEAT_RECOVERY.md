# Single clean-reset recovery for the eight-round study

**Recovery completed successfully:** the original runner finished all 20,400 slots after adding exactly 2,292 replies. The same pending seed returned normally, no repeated abort occurred, and all saved prefixes and source hashes match. Do not run the one-use helper again. Use the original `-AnalyzeRun` command for read-only verification. [Completed results](LONG_HORIZON_RESULTS_V1.md). The procedure below records the recovery as prepared before execution.

Prepared November 23, 2026 after the original runner stopped with HTTP 500, `prediction aborted, token repeat limit reached`. The checkpoint contains **18,108 raw replies and 18,108 evaluated answers**, with **2,292 scheduled slots remaining**. There is no orphan returned reply. The validation selection remains locked before confirmation call 6800, and all 105 original source/input hashes match.

The next unsaved slot is global call **18108**, panel 2 confirmation question `long-v1-algebra-07-02`, shared initial R0 agent 3, seed **913372993**. It is shared initialization for both arms. The saved prefix is not regenerated or re-evaluated into different answers.

## What failed

Ollama's [pinned-version implementation](https://github.com/ollama/ollama/blob/v0.40.17/llm/llama_server.go#L1763-L1774) aborts when repeated trimmed output chunks trigger its repetition guard. This is an output-side server abort, not the experiment's round limit or calculator scoring. It does not identify exactly what text the model was producing, and it does not establish a root cause such as corrupted weights or a particular mathematical mistake.

The [preserved server metadata](../analysis/long_horizon_recovery/server_abort_evidence.json) identifies the corresponding HTTP 500 and a **rounded** server duration of 1.12 seconds. It does not recover an assistant response, official prompt/output token counters or exact client timing. Token-position counters are not substituted for official token usage, and the rounded duration is not inserted into measured policy times.

The failed request executed some work, but its exact token/time cost is unknown. The original explicit-resume procedure records it in `uncertain_request_history`, and the frozen reports label those resource totals as measured returned work rather than complete physical expenditure. This affects strict time/token-efficiency claims; it does not erase any completed response.

## Recovery command

With Ollama running:

```powershell
Set-Location D:\ML1-project
.\tools\resume_long_horizon_study.ps1 -Resume
```

This new helper performs **one** selected-model reset and invokes the **unchanged original runner** with `--resume`. It verifies the checkpoint, frozen model/runtime/hardware and archived evidence first. If the selected model is resident, it sends an empty unload request for `llama3.2:3b` only; if already unloaded, it records that no reset request was necessary. It then lets the original runner perform its normal recorded warm preload before retrying the pending slot with the same seed, prompt, JSON schema, temperature, context and output cap.

There is no change to model weights, scoring, voting, validation selection, question inclusion or error eligibility. There is no automatic retry loop and no new seed. Only an unreturned request is attempted again, using the original authorized session-resume policy. Model residency is transient runtime state; the helper neither upgrades Ollama nor changes a repetition-penalty setting.

A clean reset may clear transient inference state; it **cannot guarantee success** if the same request deterministically repeats. If the same slot fails again, the helper records the outcome and refuses another reset attempt. Preserve the new checkpoint and investigate a separately versioned, uniform server-failure policy before continuing. Do not repeatedly change seeds or caps to obtain a successful answer.

Startup can be quiet while the complete prefix is canonically replayed and the archived chunks are checked. The original progress/ETA resumes afterward.

## Evidence and later commands

Preparation makes no service requests or model generations. It creates a source-bound receipt in `results/long-horizon-study/recovery-repeat-reset-v1/recovery.json`. The receipt records the exact failed boundary, recovery source hashes, selected-model reset response and duration, original-runner invocation and whether execution actually started. A preflight failure is not mislabeled as a second inference abort. Empty unload maintenance overhead stays separate from warm policy timing; it is never described as cost-free failed inference.

The interrupted evidence and all frozen inputs are preserved in [the dated archive](../archive/2026-11-23-long-horizon-interrupted-v1/README.md). Journals use verified ordered chunks below GitHub's individual-file size limit, with reconstructed full-file hashes, byte lengths and line counts. The original operational files and experimental source files remain at their original paths.

Verify the prepared helper without inference:

```powershell
.\tools\resume_long_horizon_study.ps1 -Check
```

After this single recovery, ordinary cooperative pauses resume through the original launcher, without another clean reset:

```powershell
.\tools\run_long_horizon_study.ps1 -Resume
.\tools\run_long_horizon_study.ps1 -AnalyzeRun results/long-horizon-study/windows-v1
```

Use an ordinary resume after a cooperative pause or unrelated interruption. A repeated server abort at the same slot requires investigation rather than a sequence of manual retries. No inference is started by preparing or checking this recovery.
