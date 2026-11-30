# Eight-round communication versus self-revision study

**Completed and audited November 23:** all 20,400 calls and reports reproduce. See [results and interpretation](LONG_HORIZON_RESULTS_V1.md). The [single clean-reset recovery](LONG_HORIZON_REPEAT_RECOVERY.md) preserved the 18,108-call prefix and added 2,292 with unchanged settings; no inference remains. One aborted shared-R0 request retains unknown absolute resource usage. A numerical tie issue in one secondary validation selection is documented without rewriting the frozen lock or primary.

Prepared November 23, 2026. This prospective study returns to the main mechanism question: **does communication improve the evolving group's accuracy compared with equally many self-revision updates, and how does that trade off against response time?** It uses the selected model and exact scorer unchanged. No real-model experimental generations are made during setup.

## Run and recovery

With Ollama running, from PowerShell:

```powershell
Set-Location D:\ML1-project
.\tools\run_long_horizon_study.ps1
```

The default destination is `results/long-horizon-study/windows-v1`. The runner collects **20,400 scored model calls** plus separately recorded empty preload requests. Both voters use the same calls. A fixed-count progress bar displays phase, seed panel, round, arm and a measured full-run ETA. Initial cold-study timings are not used to promise a warm-run duration; the estimate becomes informative after generation begins and may vary as prompt sizes change.

```powershell
# Offline plan/source/hardware preview: no service contact or result directory.
.\tools\run_long_horizon_study.ps1 -DryRun

# After a cooperative pause or interruption.
.\tools\run_long_horizon_study.ps1 -Resume

# From another terminal: finish/save the active reply, then stop.
.\tools\run_long_horizon_study.ps1 -Pause

# Read-only canonical replay and report verification, without inference.
.\tools\run_long_horizon_study.ps1 -AnalyzeRun results/long-horizon-study/windows-v1
```

Ctrl+C once requests a cooperative pause. A second Ctrl+C forces interruption. Every returned raw response is fsynced before scoring. A raw reply awaiting local evaluation is recovered locally rather than regenerated. An unreturned request has unknown work and requires explicit resume; retained request/time totals are labeled incomplete when such work is unknown. Each resume preloads again and records that startup overhead. Source, runtime or hardware drift stops dispatch rather than silently changing the experiment.

The launcher detects Python 3.10+ and accepts `-Python C:\path\to\python.exe`, transport `-Timeout`, and a new `-OutputDir` within the study namespace. Repeat a custom directory when resuming. A completed run rejects further inference. Use the new launcher rather than editing or replacing a completed experiment's source.

## Cohorts and fixed depth

| Role | Questions | Template groups | Seed panels | Scored calls |
| --- | ---: | ---: | ---: | ---: |
| Operational validation on inspected questions | 40 | 20 | 2 | 6,800 |
| New confirmation | 80 | 40 | 2 | 13,600 |
| Total | 120 | 60 | 2 | 20,400 |

The validation set is selected without using outcomes: take the lexicographically first five groups in each family from `config/fresh_structure_questions.json`, retaining both numeric variants. These questions have been inspected previously and are explicitly development/operational-selection data. Their old responses and cold timings are **not imported**; the study generates fresh, warm, eight-round trajectories.

Confirmation uses the [new eighty-question list](LONG_HORIZON_QUESTIONS.md), also available as [question-only JSON](LONG_HORIZON_QUESTIONS.json). There are ten groups per family and two variants per group. Both seed panels use every question. The [new deterministic bank](../experiments/long_horizon_study/bank.py) and [independent reference/prompt audit](../analysis/long_horizon_design/bank_audit.json) reproduce all eighty exact references and verify expression bounds. Maximum witness size is 168 characters and 119 AST nodes, within the unchanged 1,000-character and 200-node limits.

The bank labels **26 groups as distinct-dependency and 14 as close-transfer** relative to prior repository templates. All 40 remain in confirmation. New questions and independently audited references do not imply unrelated mathematical primitives or unknown model-pretraining exposure. Twenty-eight close-transfer questions are explicitly identified; no outcome-based exclusion, replacement or adaptive sample-size increase is allowed. Expectation questions correctly omit the probability-range gate; probability questions retain it.

For every question and seed panel, generate five independent R0 candidates once. Both arms reuse this exact initial ensemble. Then generate **eight complete synchronous revision rounds, R1 through R8**, with five new responses per arm per round:

- Communication receives the original question, its own previous response and all four peers from its own branch's immediately preceding complete round.
- Self-revision receives the original question and only its own previous response from its own branch.

Forwarded fields remain explanation, expression, exact calculator value and status. References, correctness labels, voted answers and the other branch are never fed back. Each round uses the preceding completed snapshot even though calls execute sequentially. A seeded initial arm order alternates between rounds; each arm's five-call round is a block. Matched question/panel/round/agent positions use paired seeds, with a new namespace. All 10,800 distinct paired generation positions have unique seeds and no collision with the 9,122 distinct seeds found in the twenty archived generation journals checked at setup.

There are **85 scored calls per question per seed**: five shared initial calls plus eight rounds times two arms times five agents. Collection has no token, time, agreement or correctness stopping rule. It intentionally matches update opportunities, not resources. Tokens and response times remain measured outcomes. Independent sampling is absent from this focused two-arm study; its completed comparisons remain preserved separately.

## Voting and primary inference

Both methods use the unchanged exact-rational plurality rule: only eligible values vote; a unique largest count wins; ties or no eligible candidates abstain; abstentions count as incorrect.

| Voter | Candidates at round r | Role |
| --- | --- | --- |
| `current_round` | The five responses from round r only | **Primary at R8** |
| `accumulated` | Shared R0 plus every response from that arm through r | Prespecified secondary |

At R8 the accumulated pool contains 45 candidates per arm. Each delivered candidate votes once, including repeated values from the same trajectory. There is no hindsight deduplication or switch to whichever voter favors an arm. Neither voter controls prompts or ends collection.

The primary is **confirmation family-balanced accuracy at R8/current-round voting, communication minus self-revision**. It always includes exposure to eight revisions. Operational validation cannot replace this endpoint with R0 or another voter. Report both seed panels, all R0–R8 curves, the prespecified mean over R1–R8, within-arm gains relative to R0 and the preceding round, and accumulated-voter results as secondary analyses. These reveal improvement, deterioration and whether retained candidates change the conclusion.

Uncertainty uses 2,000 paired, family-stratified whole-template-group bootstrap draws. Both variants, seed panels, arms, rounds and voters stay together. The 160 confirmation question-panel outcomes are repetitions of eighty questions in forty groups, not 160 independent tasks. Intervals are nominal and conditional on the two seed panels; the secondary grid is not a search for a replacement primary. The fixed sample size does not guarantee power for small effects.

## Warm-model response timing

The generation contract is unchanged: `llama3.2:3b`, selected digest `a80c4f17acd55265feec403c7aef86be0c25983ab279d83f3bcd3abbcb5b8b72`, temperature 0.7, 1,024 output tokens, 16,384 context, original calculator instruction and strict two-field explanation/expression JSON schema. Exact evaluation, expression bounds, probability gates and the existing output-cap invalid-JSON handling remain unchanged. The new [environment pin](../config/long_horizon_environment.json) retains Ollama 0.40.17 and the previous hardware baseline.

Before scored calls in each execution session and phase/panel block, send an empty `/api/generate` preload at the same context size. Keep the model resident with `keep_alive: "30m"` on preload and every chat request. Retain each preload response and measured duration in `warmups.jsonl`, outside experimental accuracy counts. No problem text or generated answer is used for warming. This follows [Ollama's documented empty-request preload and keep-alive controls](https://docs.ollama.com/faq#how-can-i-preload-a-model-into-ollama-to-get-faster-response-times).

Before every scored call, `/api/ps` must show only the selected digest resident; if context length is reported, it must equal 16,384. Model/version metadata and frozen sources are checked before dispatch, and hardware is checked at each warm session and finalization. Actual per-request loading, prompt-evaluation and generation metadata are retained. Unexpected residual loading remains charged in request time; the runner never subtracts an assumed load time or replaces a reply to improve timing. Use the GPU for this study alone while measuring.

Operational time for a policy is cumulative prompt construction, measured model requests, local response validation/calculator evaluation, and **only that chosen voter's** candidate preparation and reference-blind aggregation. Shared R0 is included once in each policy's logical cost, but once physically. Candidate lookup uses a question-local history index so an ever-growing research journal is not billed as prompt construction. Each timed voter receives no gold value.

The timing policy emits a collective answer after every completed round through its stopping point, so the selected voter's prior-round aggregation work is included. It measures an anytime sequence of answers rather than a final-only implementation that could skip intermediate votes. The two descriptions must not be mixed when comparing latency.

Source audits, residency/version checks, filesystem checkpoints, offline statistical reports, pauses and idle time are excluded from policy service time. Cold preload overhead, total returned request time, actual residual loading and both voters' physically executed timing are reported separately. The ETA includes actual research-run overhead. This is serialized local service work on the pinned hardware, not measured latency of a parallel five-agent deployment. Keeping model weights warm is a prospective timing change; historical cold timings are not rewritten or treated as warm benchmarks.

## Time penalties and validation locks

For each arm and voter, operational validation selects a round from R0–R8 separately for each declared penalty. Maximize:

`accuracy_fraction - (lambda_pp_per_second / 100) * cumulative_operational_seconds_per_question`

The fixed penalty grid is **0, 0.1, 0.25, 0.5, 1 and 2 percentage points per additional second**. For example, 0.1 charges one accuracy point for ten seconds. Initialization is included; its common cost does not change comparisons between arms. Exact utility ties choose fewer rounds. These are declared sensitivity preferences, not weights calibrated to produce a particular winner.

All validation work in both seed panels finishes before any confirmation generation. The deterministic `selection.json` locks 24 policies (two arms times two voters times six penalties), and its hash is checkpointed before the first confirmation request. Their selected rounds, accuracy, time and utility are then evaluated on confirmation as **secondary operational-policy results**. Both arms can select their own best round under the same preference; R0 is allowed here. A selected R0 policy answers the stopping question, while the separate fixed R8 primary still tests communication versus self-revision after exposure.

Confirmation also reports raw accuracy–time frontiers and the declared penalty grid descriptively, without new selection or extrapolation beyond R8. Unknown unreturned request costs prevent a complete cost-accounting claim and are explicitly marked; accuracy on retained complete trajectories remains separately reported. No preferred penalty, stopping round or voter may be chosen by inspecting confirmation outcomes and then relabeled primary.

## Evidence and reproducibility

The immutable `plan.json` binds configuration, tasks, schedule hash, exact model/runtime/hardware and all transitive source/reference inputs. `run-manifest.json` checkpoints append-only raw/evaluated/preload journals with prefix counts, byte lengths and SHA256 hashes. Rolling append hashes avoid rescanning the growing journal inside every checkpoint. Canonical replay reconstructs every prompt, seed, peer route, evaluation and phase boundary before resume.

The output reports are `summary.json`, `comparisons.csv` and `per_question.csv`. They contain confirmation primary/secondary curves, within-arm effects, validation-locked operating policies, whole-group uncertainty and physical/logical timing/token accounts. Complete report bytes must reproduce during the offline audit. A copied or reanalyzed response does not count as new physical inference.

The bank/audit scripts, mocked transport/recovery tests and offline dry run are used before launch. All completed experiments, original question banks, source manifests and archives stay unchanged. This study creates a new result namespace rather than modifying an old full-study or token-budget runner.
