# Fresh three-arm eight-round confirmation

Prepared November 30, 2026. This is a prospective fixed-candidate comparison of **communication, private self-revision and fresh independent sampling**. The selected model, mathematical scorer and output interface remain fixed. Setup, bank/reference audits and mocked tests make no experimental model generations.

## Run

From PowerShell, with Ollama available:

```powershell
Set-Location D:\ML1-project
.\tools\run_three_arm_study.ps1
```

The default destination is `results/three-arm-study/windows-v1`. The runner displays a saved-call progress bar, current panel/round/arm and measured ETA. Both voters use the identical paid-for responses. The schedule contains **72,000 retained answer slots**, plus separately journaled empty model-preload requests. Server attempts that fail without returning an answer can add unknown work; they are never invented as zero-cost responses.

Useful modes:

```powershell
# Offline setup/source/bank/hardware check; no service contact or result folder.
.\tools\run_three_arm_study.ps1 -DryRun

# Continue after a cooperative pause or interruption.
.\tools\run_three_arm_study.ps1 -Resume

# In another terminal, finish and save the active reply, then pause.
.\tools\run_three_arm_study.ps1 -Pause

# Canonical read-only replay of an existing run, without inference.
.\tools\run_three_arm_study.ps1 -AnalyzeRun results/three-arm-study/windows-v1
```

The launcher finds a working Python 3.10+ interpreter and accepts `-Python C:\path\to\python.exe`, `-Timeout 600` and a custom `-OutputDir` beneath the new study namespace. Repeat a custom directory on resume. First Ctrl+C requests a cooperative pause; a second forces interruption. Returned raw replies are fsynced before local scoring; orphan raw replies are scored locally on resume instead of generated again. A completed run refuses further inference.

## Controlled comparison

| Fixed design component | Declaration |
| --- | --- |
| Confirmation bank | 192 newly authored numerical questions in 96 template groups |
| Families | Urn reasoning, sensor evidence, algebra, units/rates; 24 groups per family |
| Variants | Two numerical variants per group; never separate structural replicates |
| Seed panels | Three fixed panels; all questions appear in all panels |
| Initial ensemble | Five R0 candidates generated once and shared identically among all three branches |
| Subsequent schedule | Eight complete blocks of five candidates per arm; no adaptive stopping |
| Logical candidates per arm | 45 through R8, including the shared five |
| Physical responses | 5 shared + 8 rounds/batches × 5 candidates × 3 arms = 125 per question-panel |
| Total responses | 192 × 3 × 125 = 72,000 |
| Primary evaluation denominator | 576 repeated question-panel outcomes in 96 structural groups |
| New validation generation | None; all endpoints are fixed prospectively |

At every update, **communication** receives the original question, its own preceding answer and all four peers' preceding answers from its communication branch. **Self-revision** receives the original question and only its own preceding answer from its self-revision branch. Both retain the same generic revision instruction. R1 uses shared R0; later rounds use the appropriate branch's immediately preceding complete snapshot.

**Independent sampling** receives only the original question and initial system instruction on every call. It receives no earlier answer, peer text, calculator result or voted outcome. Its R1–R8 labels index batches of five fresh samples rather than reasoning updates. Matching generation seeds across corresponding branch slots controls seed positions; it does not make different-prompt outputs identical or establish statistical independence between all trajectories.

The forwarded revision fields remain explanation, expression, exact computed fraction and status. Gold answers, correctness feedback, voted answers, the other branch and future/current-round replies are excluded. Physical calls are sequential; information is synchronous. The three arm blocks rotate position between rounds using a seeded starting order. New purpose-specific seed namespaces are checked for internal collisions before inference.

The comparison matches candidate counts and update opportunities for C/S. It **does not match token use or response time**. The previous three-arm study matched approximate tokens and therefore purchased different candidate counts and revision depths; these are distinct resource estimands.

## Fixed model and scoring

The study retains `llama3.2:3b`, selected digest `a80c4f17acd55265feec403c7aef86be0c25983ab279d83f3bcd3abbcb5b8b72`, temperature 0.7, maximum 1,024 output tokens, context 16,384, the original calculator instruction and strict two-field explanation/expression JSON schema. It reuses the existing exact-rational evaluator and narrow output-cap invalid-JSON admission policy. No weights, scoring tolerance, expression repair, probability gate or prompt cap is changed.

Executable exact values are eligible under the unchanged checks; probabilities must lie in [0,1], while appropriately declared expectations, signed quantities and other non-probability tasks may lie outside it. Wrong answers and abstentions both count as incorrect. Unsupported expressions are not repaired. An exact correct value does not establish faithful prose or internal reasoning.

## Both voters and endpoint roles

| Voter | Candidate pool at R8 | Interpretation |
| --- | --- | --- |
| `current_round` | The final five from that branch | Latest candidates after conditioning versus a final fresh batch |
| `accumulated` | Shared R0 plus all forty own-branch candidates | Return from the complete 45-candidate generation policy |

Both select the unique most frequent eligible exact rational value. A tied maximum or no eligible candidate causes abstention. Every eligible occurrence votes once, including repeated values from a single trajectory. There is no deduplication, private-reference filtering, winner-dependent voter selection or full-history prompting.

The **only primary contrast** is confirmation C−S family-balanced collective accuracy at **current-round R8**, preserving the previous main endpoint. Accuracy is family-balanced; equal bank allocation makes this equal the correct-outcome fraction over all 576 question-panel outcomes.

Five additional R8 contrasts form a separate prespecified secondary family: C−I and S−I with current voting, plus C−S, C−I and S−I with accumulated voting. They receive nominal 95% intervals and Bonferroni 99% intervals for that five-comparison family. The primary remains a separate 95% analysis; there is no gate or claim of project-wide familywise control. Bootstrap coverage is approximate.

All R0–R8 trajectories, R1–R8 gains relative to initialization/previous round, R8−R3 depth gains, direct between-arm differences in depth gains, R8 arm-by-voter interactions and paired R8 resource differences are **prespecified descriptive analyses with nominal intervals**. They do not supply a new selected primary or simultaneous confidence bands. A significant within-arm change and a nonsignificant change in another arm do not by themselves establish a difference between arms; the direct interactions are reported for that purpose.

Uncertainty uses 10,000 paired, family-stratified whole-template-group bootstrap draws, retaining both variants, all three fixed panels, arms, rounds and voters together. Panels are not independently resampled. Accuracy counts and percentile interpolation use exact integer/Fraction arithmetic so an endpoint equal to zero cannot become a strict effect through floating-point residue. Inference remains conditional on the observed three seed panels and declared template clusters. No equivalence test or equivalence claim is planned.

## Why 96 groups?

The [sample-size plan](../analysis/three_arm_design/size_plan.md), [full calculations](../analysis/three_arm_design/size_plan.json) and [reproducible code](../analysis/three_arm_design/size_plan.py) use archived main-study outcomes only. The effective within-family group SD for the historical current-R8 C−S contrast is 0.1835. Planning grants **no assumed precision credit for adding a third panel**, and includes variance-inflated SD 0.25 and 0.30 scenarios to reflect uncertain transfer to a larger fresh bank.

At 96 groups, approximate 95% half-widths are 3.67 points at the observed SD, **5.00 points at SD 0.25** and **6.00 points at SD 0.30**. Family-stratified whole-group residual simulations retain each archived group's variants, panels and full trajectory vector. They support the precision calculation without inventing an independent-arm outcome distribution.

| Planning scenario | Approximate 95% half-width | Two-sided power for 5pp | Two-sided power for 10pp |
| --- | ---: | ---: | ---: |
| Observed group SD 0.1835 | ±3.67pp | 76.1% | approximately 100% |
| Inflated SD 0.25 | ±5.00pp | 50.0% | 97.5% |
| Inflated SD 0.30 | ±6.00pp | 37.2% | 90.4% |

These are **known-variance normal planning sensitivities, not guarantees for a future bootstrap interval**. The 20,000-draw group-resampling simulation estimates 5pp power at 75.5%, 47.9% and 36.5%, respectively. The sample is a precision/resource compromise and does not promise 80% power for a five-point effect, especially for the adjusted secondary independent-arm comparisons. Detecting five points at 80% under SD 0.25/0.30 would require approximately 200/284 balanced groups, or 150,000/213,000 calls. The study is more informative for larger effects; a crossing interval will remain inconclusive, not equivalent.

N is fixed before any new model outcomes. Every question and all panels are included regardless of correctness, ranking, eligibility or observed uncertainty. There is no optional extension to obtain a preferred sign, and no outcome-based question replacement. Fresh numerical values are not counted as new independent templates; mathematical primitives can overlap between declared groups, and the bank's repository-relative novelty/transfer annotations remain explicit. The independent-arm contrasts have no old matched-candidate variance estimate, so no superiority-over-both power claim is made.

## Warm timing and environment

The selected digest was verified through local `/api/tags` without generation. Current Ollama is **0.40.19**, with **GPU driver 621.40**, on the same build-26300 machine. The [new environment declaration](../config/three_arm_environment.json) records these prospective runtime/driver changes relative to the earlier 0.40.17/621.24 study. All new arms share this baseline. The model is fixed; runtime is not silently described as historically unchanged, and a cross-study difference cannot identify the effect of the update.

An empty same-context preload precedes every execution session and panel block. Preloads and requests use `keep_alive: "30m"`. Before scored calls, only the selected model may be resident; any reported context length must be 16,384. Version/model checks precede dispatch; full hardware identity is checked at session boundaries. Unexpected source, model, runtime or hardware drift stops the runner. Preloads have no benchmark question or generated experimental answer and are saved separately.

Operational service time includes prompt construction, model request, local evaluation and only the chosen voter's preparation/aggregation. The output policy emits after each completed round, so its preceding voting work is included. All residual loading inside a scored request stays charged. Source/residency checks, journaling, checkpoints, reporting, idle time and pauses are excluded; cold preload overhead and both physically timed voters are separately accounted. Shared initialization is counted once physically and once in each logical policy. Summing three policy totals double-counts shared R0 twice.

The archived returned-work proxy is approximately **16.7 hours** and about **52 million returned tokens** for this sample. It prices independent calls using observed initial-generation costs, not a measured new warm-independent benchmark. Startup/checkpoints, driver/runtime changes, longer answers, idle periods and unknown failed requests can change elapsed time. The live ETA uses measured research-run throughput; timing is serial local work, not parallel deployment latency. Keep other GPU workloads out of the timing run.

## Fresh questions, audits and preservation

Inspect [all 192 questions](THREE_ARM_QUESTIONS.md) or the [gold-free JSON](THREE_ARM_QUESTIONS.json). The [bank](../config/three_arm_questions.json), [deterministic generator](../experiments/three_arm_study/bank.py) and [independent reference audit](../analysis/three_arm_design/bank_audit.json) freeze references, witness expressions, grouping and repository-relative transfer labels before inference. The inventory labels **31 groups distinct-dependency and 65 close-transfer** relative to prior banks; all 96 are included, and none has new model outcomes at setup. These labels do not claim pretraining novelty or statistical independence of every underlying mathematical primitive. The audit separately checks formula/reference reconstruction and unchanged calculator witness limits; all 192 references agree, with zero witness mismatches and maximum 179 AST nodes under the unchanged 200-node limit.

The new runner records raw replies before evaluation, canonical prompt/seed/peer provenance, warm sessions, measured timing, source hashes and append-only journal prefix bindings. Resume audits reconstruct every prompt, response evaluation and saved prefix. Reports are `summary.json`, `comparisons.csv` and `per_question.csv`; offline audit verifies their bytes after completion. Partial evidence remains partial; completed denominators cannot be manufactured from missing arms or responses.

All older experiments, question banks, selected-profile evidence and archived results remain unchanged. This study creates a new namespace and does not import any old answers. Its group planning is based on old evidence, while all actual confirmation responses will be newly generated.

Before launch, the default PowerShell dry run passed; 39 focused bank/protocol/runner/analysis tests passed; all 192 independent references and calculator witnesses matched; and a full-size synthetic 72,000-record analysis completed with the declared 10,000 bootstrap draws. The synthetic check is software verification, not experimental evidence. All 109 earlier final-study/recovery source bindings remain unchanged. The [setup audit](../analysis/three_arm_design/setup_audit.json) records the new 56-file source/input binding and zero experimental generations.
