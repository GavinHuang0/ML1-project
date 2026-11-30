# Matched-token-budget development pilot

**November 21 completion:** all 844 raw/evaluated calls are saved and the canonical offline audit reproduces every report. Primary accumulated-pool accuracy is communication 5/20, self-revision 8/20 and independent sampling 5/20. Aggregate actual spending differs by at most 5.27%, within the declared 10% tolerance. [Results, source-linked cases and recommendations](TOKEN_BUDGET_RESULTS_V1.md). No inference remains for this pilot. The launch/resume instructions below record its original procedure; verify completion with `-AnalyzeRun results/token-budget-pilot/windows-v1`.

Prepared November 21, 2026 after the [expression/fault pilots](EXPRESSION_PILOT_RESULTS_V1.md). Setup, dry-run and verification use **zero real-model generations**. This is a new experiment; earlier results, frozen runners, source bindings and archives remain unchanged.

The question is whether communication or self-revision yields better delivered answers than spending a comparable input-plus-output token allowance on fresh independent samples. It is a development screen on the twenty already inspected development questions, four families and twelve structural groups. It does not use validation/test inference or claim a new structural holdout.

## Original launch procedure

With the selected model available through Ollama, from PowerShell:

```powershell
Set-Location D:\ML1-project
.\tools\run_token_budget_pilot.ps1
```

The default output is `results/token-budget-pilot/windows-v1`. It must not already exist for a new run. The runner displays a progress bar and an approximate remaining request-time estimate from observed tokens/durations. The number of calls is determined by measured token use, not a fixed round count. Provisional progress estimates can change as question budgets are established; pause hours are not treated as inference time.

Preview without contacting Ollama or creating a result folder:

```powershell
.\tools\run_token_budget_pilot.ps1 -DryRun
```

Press Ctrl+C once to pause after the current reply is durably saved. Resume without regenerating saved replies:

```powershell
.\tools\run_token_budget_pilot.ps1 -Resume
```

A second Ctrl+C forces interruption. A separate terminal can request a cooperative pause with the same launcher and `-Pause`. After completion, reproduce prompts, token stopping, exact evaluations and report bytes without inference:

```powershell
.\tools\run_token_budget_pilot.ps1 -AnalyzeRun results/token-budget-pilot/windows-v1
```

The launcher detects Python 3.10+ and accepts `-Python C:\path\to\python.exe`. `-Timeout` changes the transport timeout only (default 600 seconds), not model settings. `-OutputDir` selects a new folder beneath `results/token-budget-pilot`; repeat it when resuming a custom destination. There is no runtime budget/model/scoring override: a changed design requires a separately versioned configuration.

## Fixed components

| Component | Setting |
| --- | --- |
| Model | Selected Llama3.2:3b, digest `a80c4f17acd55265feec403c7aef86be0c25983ab279d83f3bcd3abbcb5b8b72`; weights unchanged |
| Runtime/sampling | Ollama 0.40.16; temperature 0.7; output cap 1,024; context 16,384; keep_alive=0; sequential local calls |
| Output | Original explanation/expression instruction and selected strict two-field schema; no structured-node program or fault-reporting requirement |
| Calculator/scoring | Same bounded exact-rational calculator, eligibility/range checks and exact reference equality; no tolerance or expression repair |
| Voter | Unique plurality of eligible exact rational values; ties/no eligible candidates abstain and count incorrect |
| Questions | Twenty existing development questions, five per family, twelve structural groups; no imported old answers |
| Uncertainty | 2,000 paired family-stratified whole-structural-group bootstrap draws; seed 20261121 |
| Environment | Prospective build-26300 machine record in [token_budget_environment.json](../config/token_budget_environment.json); all arms use this single baseline |

The selected historical profile is loaded from preserved identity evidence. The new environment record pins the currently tested Windows build 26300 and the same CPU/GPU/driver/model/runtime; it does not weaken an old experiment's resume check. Hardware/model/runtime/source drift is rejected before inference and at resume. Source/configuration/task/identity hashes are frozen when the run starts.

## Three branches

Generate **five fresh initial responses per question once**, using a new seed namespace. These exact five responses are shared across all three branches. All 100 initial calls are collected before branch inference.

| Arm | New requests |
| --- | --- |
| Communication | Each agent sees its own response and all four peers from its branch's immediately preceding complete five-agent panel |
| Self-revision | Each agent sees its own response from its branch's immediately preceding complete panel; no peers |
| Fresh independent sampling | Each request sees only the original question and original initial system prompt; no prior answers, calculator results or peer messages |

Communication and self-revision use the same original generic revision instruction and two-field schema, without the fault requirement. Shared fields are explanation, expression, computed_fraction and status. Neither references, correctness labels, collective answers nor budget state enter the model prompt. R1 uses the shared initialization; R2 and later use only that branch's preceding panel. Previous-round snapshots stay fixed while the next panel is generated. There is no within-round information leakage or retained full history.

New sample slots use question/round/agent seeds matched across the three arms, separate from R0 and every older experiment. Communication peer order is independently seeded. Agent IDs cycle 0–4; every complete panel contains all five. The three-arm execution order rotates with question and sample slot to distribute first/last positions. Inference is physically sequential and uses the same shared lock as earlier pilot runners.

## Common token allowance and stopping

The allowance counts **returned input tokens plus output tokens**, not output tokens alone. Charge every returned generation, including ineligible answers and truncated JSON. Cached/reused prompt tokens are counted as reported by Ollama; this is a token-work allowance, not a promise of equal wall time or GPU energy.

Initialization has the same cost in every logical arm. It is excluded from the additional allowance and counted **once** in physical expenditure.

For each question:

1. Collect exactly five new responses in each arm, interleaved at the call level. This guarantees a complete fixed-R1/matched-five-call diagnostic. All fifteen calls are paid for.
2. Set the common additional target to **Bq = max(6,000, communication first-five token cost, self-revision first-five token cost, independent first-five token cost)**.
3. An arm with cumulative additional tokens below Bq starts its next request. Retain and charge that reply. Stop that arm immediately when its cumulative additional tokens reach or exceed Bq.
4. Continue the remaining arms in rotating order until all three reach the same target. Move to the next question.

The 6,000 floor is anchored to the saved full-study development communication-R1 mean of **5,425.15 additional tokens per question**. The archived calibration bytes/hash are bound in the new protocol. That cost rationale does not select questions or instructions using their outcomes.

This is a **cost-adaptive common target**, not a promise that every question receives exactly 6,000 tokens. Raising Bq after the mandatory panels depends only on token usage, never correctness, eligibility, agreement or reference values. No first-panel calls are free. Because Bq is at least every first-panel cost, mandatory panels do not create hidden multi-call overruns.

Exact future prompt token counts are unavailable before dispatch. The stopping policy therefore permits **one threshold-crossing request per arm**, whose entire cost and answer remain included. It does not reduce the output cap, truncate a returned expression, discard the crossing answer or generate dummy top-ups. Report actual spend, target, overshoot and sample counts for every question/arm. Actual expenditure need not be exactly equal.

The summary has a predeclared spending diagnostic: maximum/minimum aggregate additional tokens across arms minus one must be at most **10%** for the observed totals to be considered close. Even passing does not establish exact equality. A larger gap requires interpreting this as a near-budget exploratory screen and improving budget control before confirmation; it does not authorize selecting a winner or rerunning unfavorable questions. Per-question overshoots remain visible even when aggregate gaps cancel.

There is a safety bound of **80 new calls per arm per question**, including the first five. Reaching it below Bq stops the run as incomplete; an underfilled branch is never labeled successfully complete. Minimum total calls are 400 (100 shared initials + 300 mandatory new calls); 4,900 is an abort guard, not a planned sample size. Total token/time/call expenditure is variable. The floor alone implies 360,000 additional tokens across the twenty questions and three arms, before initialization, adaptive increases and overshoot.

## Terminal vote and endpoints

The **primary terminal vote uses the same candidate-pool policy in every arm**: the five shared initial candidates plus every new response produced by that arm, including the threshold-crossing reply. Each eligible response contributes one exact-value vote. Repeated equivalent answers count as repeated votes; there is no deduplication, weighting, selection by explanation or gold-based retention.

This deliberately extends the old current-round candidate set while retaining the same exact-value plurality rule. Allowing only fresh sampling to accumulate answers would confound the information source with the aggregation policy. Revisions can produce correlated repeated votes, which is part of the behavior being measured; they are not independent statistical replicates.

The allowance can stop an arm partway through a later five-agent panel. Those returned answers enter its accumulated primary pool. Any revision request in that partial panel still uses the preceding *complete* panel as its prompt snapshot. A later incomplete panel is never represented as a complete round.

Prespecified endpoints:

- **Primary:** family-balanced collective exact accuracy of the accumulated pool at the common target, with coverage, actual spend, overshoot and candidate counts. Paired communication-minus-self, communication-minus-independent and self-minus-independent differences use the same group-resampling draws.
- **Secondary fixed R1:** plurality of exactly the first five *new* answers in each arm, without adding R0 to that vote. This is a matched-call comparison separate from the budget endpoint; communication/self-revision loss of initially correct candidates uses the identical R0 risk set.
- **Secondary latest complete panel:** the latest complete set of five new answers, charging the entire arm's expenditure even if a final partial panel is outside this diagnostic vote. Later retention comparisons are descriptive because trajectories differ.
- **Baseline:** shared R0 plurality. Report individual accuracy, eligibility, valid wrong expressions, calculator/range failures, output caps, completed panels, partial-panel size, request time and loading time. Pool individual accuracy is descriptive because pool sizes and dependence differ.

Pooled individual accuracy weights delivered outputs within each family, so questions producing more candidates contribute more to that diagnostic. The primary collective accuracy remains question-weighted within each family. An initially correct slot replaced by an independent sample is a replacement outcome, not a harmful *revision*: that request never saw the earlier answer.

No automatic profile/architecture/stopping selection, validation/test progression or learned judge is included. A successful screen would still need a separate frozen confirmatory design with fresh structural holdouts. Old validation/test outcomes have already been inspected.

## Evidence and recovery

Outputs are `generations.jsonl`, `answers.jsonl`, `run-manifest.json`, `summary.json`, `comparisons.csv` and `per_question.csv`. The manifest binds source identity, prospective environment, configuration, question snapshot, seeds, routing and checkpoints. Each call records the stage, current target when established, and prior branch token use. Canonical replay derives every next request and stopping decision from durable replies, independently of mutable counters.

The runner saves/fsyncs each unmodified response before local evaluation. It can recover an orphan raw response or evaluated checkpoint without calling the model again. Missing/invalid token metadata is fatal and preserved, because a budget cannot be estimated silently. The narrow previously declared output-cap invalid-JSON case is one ineligible outcome; other schema violations stop with raw evidence retained. There are no automatic retries, mathematical repairs or synthetic fallback answers.

An unreturned transport request can have unknown server cost. Explicit resume records that uncertainty before continuing at the next unsaved position. Durable returned-token totals remain available, but the report flags incomplete physical-cost accounting; unknown work is not assigned a fabricated zero or treated as proof of matched expenditure.

Implementation: [protocol](../experiments/token_budget_pilot/protocol.py), [runner](../experiments/token_budget_pilot/runner.py), [analysis](../experiments/token_budget_pilot/analysis.py), [configuration](../config/token_budget_pilot.json), [PowerShell launcher](../tools/run_token_budget_pilot.ps1).
