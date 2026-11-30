# Prepared pilots: expression construction and fault identification

**November 21 update:** both pilots are complete and audited: expression fidelity 200/200 and fault identification 1,300/1,300 in the [explicit build-26300 continuation](FAULT_PILOT_OS_CONTINUATION.md). The original paused 900-call parent and frozen runner remain unchanged. [Results and next steps](EXPRESSION_PILOT_RESULTS_V1.md): keep the current format; neither intervention is adopted. The commands below document the original procedure, not a request for further inference.

Prepared November 19, 2026 after the [saved-error supplement](FULL_STUDY_SUPPLEMENT_V1.md). **No real-model inference has been launched during setup.** These are two independent development experiments, not a combined format-by-revision intervention or a new held-out study. Completed experiments, sources, archives and scores remain unchanged.

## Commands

From PowerShell, with the selected local model available through Ollama:

```powershell
Set-Location D:\ML1-project
.\tools\run_expression_fidelity_pilot.ps1
```

Run the second pilot separately:

```powershell
.\tools\run_fault_identification_pilot.ps1
```

Each launcher finds Python 3.10+ and accepts `-Python C:\path\to\python.exe` if needed. The default request timeout is 600 seconds; `-Timeout` changes only that timeout. Run the commands sequentially. The pilots use a shared inference lock, so they cannot compete for the model during these comparisons.

To preview without contacting Ollama or writing a result directory:

```powershell
.\tools\run_expression_fidelity_pilot.ps1 -DryRun
.\tools\run_fault_identification_pilot.ps1 -DryRun
```

Default outputs are `results/expression-fidelity-pilot/windows-v1` and `results/fault-identification-pilot/windows-v1`. Existing destinations are refused for new runs. The terminal reports progress and an estimated remaining time based on observed request durations.

Press Ctrl+C once to request a pause after the current reply has been durably saved. Resume the same directory without regenerating saved replies:

```powershell
.\tools\run_expression_fidelity_pilot.ps1 -Resume
.\tools\run_fault_identification_pilot.ps1 -Resume
```

Use the appropriate command for the pilot being resumed. A second Ctrl+C forces interruption and may lose an in-flight reply. A separate terminal can request a cooperative pause using the relevant launcher with `-Pause`. Repeat `-OutputDir` when using a custom destination.

There are no automatic request retries. If a transport failure returns no durable reply, an explicit resume audits the saved prefix and continues at the next unsaved position. The manifest retains any uncertain request history: that request may have consumed unmeasured server work. Token/request-time totals cover durable returned generations and do not invent a zero cost for unreturned work. A saved fatal schema response is never replaced by another generation.

After completion, replay prompts, raw evaluations and report bytes without the model:

```powershell
.\tools\run_expression_fidelity_pilot.ps1 -AnalyzeRun results/expression-fidelity-pilot/windows-v1
.\tools\resume_fault_identification_pilot.ps1 -AnalyzeRun
```

## Settings shared by both pilots

| Component | Fixed setting |
| --- | --- |
| Model | Same selected Llama3.2:3b artifact; no training or weight change |
| Sampling/runtime | Temperature 0.7, output cap 1,024, context 16,384, sequential local Ollama requests, keep_alive=0 |
| Agent panel | Five separately seeded samples |
| Questions | All twenty development questions from the existing benchmark, balanced across four families and covering twelve structural groups |
| Freshness | Question definitions and structures have been inspected; all pilot generations are fresh, with new seed namespaces |
| Held-out data | No validation/test requests, selection, or automatic progression |
| Calculator | Same bounded exact-rational calculator; one evaluation of the submitted/serialized expression, without repair |
| Numerical scoring | Same eligibility and probability-range checks, exact reference equality, unique exact-value plurality; ties/no eligible answers abstain and count incorrect |
| Explanation | Same short explanation instruction; mathematical explanation quality is not automatically graded |
| References | Local scoring only; no gold answers or correctness feedback enter prompts |
| Uncertainty | Paired family-stratified whole-structural-group resampling; twelve clusters, not 100 independent agents |

The selected model/runtime and driver-621.24 environment are loaded from versioned preservation records. New sources, configuration, question snapshots, hardware and model/runtime identity are frozen when a real run starts. Resume rejects drift rather than silently changing the experiment. A narrow proven output-cap invalid-JSON response is one ineligible outcome without retry; other transport/schema violations preserve raw evidence and stop. Ordinary arithmetic/construction failures are retained as ineligible outcomes.

## Pilot 1: expression fidelity

**Question:** does constructing an explicit arithmetic structure improve delivered expression correctness over writing an arithmetic string?

| Condition | Output construction |
| --- | --- |
| Current format | Unchanged original initial system instruction and selected strict explanation/expression schema |
| Structured construction | Short explanation plus typed nodes: numeric literals, unary signs, and binary arithmetic operations referring to earlier nodes |

The final node is the result. References must point backward; unused nodes are rejected. Reuse of a previous node is allowed, but serialization expands it into ordinary arithmetic rather than evaluating intermediate values. Numbers remain strings so decimal spellings are preserved. The compiler adds parentheses and produces the arithmetic string deterministically. It supplies no mathematical answer, simplifies nothing and performs no arithmetic. The unchanged calculator then evaluates that string.

For example, the intended construction for `x/7 + 4 = 32/7` would combine the literal values and operations to serialize an expression equivalent to `(32/7-4)*7`. It would not have a separate component solve the equation or replace an incorrect model program with that example.

Both conditions use the same permitted arithmetic and calculator limits. The node program has explicit representation bounds, and the compiled expression remains subject to the existing 1,000-character, syntax, depth, resource and probability checks. Malformed references, orphan nodes or compilation overflow are construction failures, not opportunities to repair a model response. Original raw programs, compiled expressions and failure reasons are all saved.

This is an **R0-only** screen: twenty questions × five agents × two formats = **200 calls**. It does not yet change communication or revision prompts. Matched question/agent seeds and alternating paired order reduce avoidable execution differences; different formats still require separate fresh calls and are not assumed to produce identical samples.

The primary comparison is paired family-balanced individual delivered exact correctness, clustered by question structure. Report collective plurality accuracy, eligibility, construction/calculator failures, output-cap failures and costs alongside it. Expression/prose semantic consistency still needs qualitative review; structured syntax alone does not certify the mathematical setup. Larger JSON output may consume more of the unchanged cap and worsen truncation, which is part of the measured trade-off. There is no automatic profile adoption.

The structured schema uses a nonrecursive flat node representation. Offline checks establish the planned requests and local validation/compiler behavior; actual runtime enforcement of the new schema cannot be demonstrated without generation. A runtime schema failure is preserved and reported, never silently worked around by changing the profile.

## Pilot 2: identify a fault before changing the candidate

**Question:** does requiring a specific, source-linked fault claim reduce loss of correct candidates while retaining useful corrections?

This pilot uses the current arithmetic-expression format, not the structured-construction intervention. It generates five current-format initial responses per question once and shares their exact bytes between four revision branches:

| Revision instruction | Information received |
| --- | --- |
| Generic reconsideration | Own preceding response plus all four peers |
| Fault required before changing | Own preceding response plus all four peers |
| Generic reconsideration | Own preceding response only |
| Fault required before changing | Own preceding response only |

Both revision instructions use the **same reporting schema**: explanation, expression, retain/revise decision, fault target, quoted text and fault reason. Thus the control is generic revision with matched decision reporting; it is not a byte-identical rerun of the old two-field revision format. This matching prevents a schema difference from being mistaken for the effect of the requirement.

The generic condition may revise without identifying a fault. The treatment must identify a specific fault in its own prior candidate, quote the relevant preceding explanation/expression/status exactly, and explain why it conflicts with the original question before changing the expression. Otherwise it must copy the prior expression exactly. If the prior candidate is unavailable, it may cite its delivery status and construct a new answer. A probability result or calculator status is mechanical feedback, never reference correctness.

The runner checks citation grounding, decision consistency and whether the expression actually changed. An exact quote with a reason does **not** establish that the claimed mathematical fault is real. Semantic fault validity remains a qualitative follow-up diagnostic. Raw expression changes and numerical answer changes are distinguished, since equivalent rewrites need not change the answer.

**Compliance never changes the numerical score.** A valid but noncompliant changed expression is scored as submitted. The runner does not replace it with the old expression, forgive a wrong answer, make a new judge call or retry it. This prevents artificial preservation gains from a hidden fallback. The same structural reporting schema applies to both conditions.

Each branch uses only its own completed preceding-round state. Communication sees the four current branch peers; self-revision sees no peers. Audit fields are saved privately and are not forwarded in later snapshots. Paired seed positions and peer ordering match across prompt conditions. All R1–R3 trajectories are collected; no adaptive stopping or reference-based retention occurs.

The budget is **1,300 fresh calls**: 100 shared initial replies plus four branches × twenty questions × five agents × three rounds = 1,200 revisions. Initialization counts once in physical expenditure and within each logical branch prefix.

The primary comparison is at **R1**, within each information arm: loss/preservation of initially correct answers on the identical shared-initial risk set, together with delivered accuracy. Counts and denominators are explicit; an empty initially-correct risk set yields an unknown rate rather than a fabricated zero. R2/R3 curves are secondary. Later branches have different preceding-correct risk sets, so conditional harmful-revision rates are descriptive and must not be treated as a randomized comparison of identical candidates. Report recoveries, collective results, ineligibility, claimed faults, mechanically grounded citations, noncompliance, same-value rewrites, tokens and measured request/loading time.

## Interpretation after running

These are development screens motivated by inspected errors. They do not establish fresh generalization or guarantee an improvement. A construction change might improve syntax but harm formulation; a retention rule might preserve a correct answer or entrench an initial mistake. Keep all failures and the full cost comparison. Do not combine the two interventions automatically based on these runs. Any later combined or confirmatory experiment needs its own frozen design and fresh structural holdout.

Implementation: [protocol/compiler](../experiments/expression_pilots/protocol.py), [durable runner](../experiments/expression_pilots/runner.py), [paired reports](../experiments/expression_pilots/analysis.py). Configurations: [expression fidelity](../config/expression_fidelity_pilot.json) and [fault identification](../config/fault_identification_pilot.json).
