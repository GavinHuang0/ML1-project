# Fresh-template confirmation of three token-budget policies

Prepared November 22, 2026. **The remaining main question is transfer beyond the twenty development questions already inspected repeatedly.** This study freezes the present model, prompts, scorer, token-allocation rule and accumulated voter, then compares the three policies on newly authored questions before any model outcomes are observed. Setup and all technical verification use **zero real-model inference**.

The primary question is: **at approximately equal additional input-plus-output token expenditure, does self-revision with accumulated voting outperform communication with the same voter on this new bank?** Fresh independent sampling remains the key efficiency control. The existing full study and all completed pilot results remain unchanged.

## Run

**Completed and audited, November 23:** the [fresh-study results](FRESH_STRUCTURE_RESULTS_V1.md) cover all 6,590 calls and both seed panels. Verify using `.\tools\resume_fresh_structure_study.ps1 -AnalyzeRun`. The original run stopped at 6,488 calls before dispatch; the separate [Unicode continuation](FRESH_STRUCTURE_UNICODE_RECOVERY.md) preserved them and added 102. The original runner and evidence remain frozen; the commands below describe the original setup.

With Ollama running:

```powershell
Set-Location D:\ML1-project
.\tools\run_fresh_structure_study.ps1
```

This runs both declared seed panels sequentially and writes to `results/fresh-structure-study/windows-v1`. Based on the completed replication's measured rate, expect approximately **5h20m and 3.4 million tokens**, with variable actual expenditure. Prompt lengths, failures, common-target increases and per-call loading may change that estimate. The terminal shows panel identity, saved-call count, a progress bar and measured token-work ETA.

Preview plans and hardware/source checks without contacting Ollama or creating a result directory:

```powershell
.\tools\run_fresh_structure_study.ps1 -DryRun
```

Press Ctrl+C once to pause after the active reply is saved. Resume with:

```powershell
.\tools\run_fresh_structure_study.ps1 -Resume
```

A completed panel is audited and skipped; durable replies in an incomplete panel are not regenerated. A second Ctrl+C forces interruption. A separate terminal can request a cooperative pause using `-Pause`. After completion:

```powershell
.\tools\run_fresh_structure_study.ps1 -AnalyzeRun results/fresh-structure-study/windows-v1
```

The audit is read-only and makes no inference requests. The launcher detects Python 3.10+ and accepts `-Python C:\path\to\python.exe`, `-Timeout` for transport timeout only, and `-OutputDir` for a new destination under the study namespace. Repeat a custom destination when resuming. An existing complete study cannot be rerun or used to obtain extra seeds by changing its directory.

## Questions and scope of novelty

Inspect the [eighty question texts](FRESH_STRUCTURE_QUESTIONS.md) or [question-only JSON](FRESH_STRUCTURE_QUESTIONS.json). These exports omit the references. The bank is fixed at **80 questions, 40 declared generative-template groups, two numerical variants per group**, balanced across the same four broad families. Both seed panels use all eighty questions.

| Family | Questions | Template groups | Examples of new assumptions or queries |
| --- | ---: | ---: | --- |
| Urn reasoning | 20 | 10 | Replacement/reinforcement, latent urn choice, transfers, stopping expectations and weighted selection |
| Evidence/Bayesian inference | 20 | 10 | Asymmetric errors, coarsened observations, supplied dependence and dynamic hidden states |
| Algebra | 20 | 10 | Inverse constraints, rational systems, interpolation and geometric identities |
| Units/rates | 20 | 10 | Latent current inference, periodic/composite rates and dimensionally coupled quantities |

The [bank generator](../experiments/fresh_structure_study/bank.py) deterministically reproduces the [manifest](../config/fresh_structure_questions.json). The [independent audit](../analysis/fresh_structure_design/bank_audit.json), reproduced by its [separate script](../analysis/fresh_structure_design/audit_bank.py), derives references using finite-state probability enumeration, latent-state likelihood enumeration, equation solving and dimensional/SI checks rather than accepting the official witness expression. It checks all eighty exact answers, prompt assumptions and unchanged calculator grammar/resource bounds. The largest witness expression uses 140 AST nodes and 203 characters, within the existing 200-node/1,000-character bounds.

“Fresh” means **newly authored, outcome-unobserved generative templates relative to this repository's earlier banks**. It does not mean forty unrelated mathematical skills, a random sample of all mathematics, or proof the underlying model never encountered similar problems during training. Human inspection of the fixed bank and references does not turn it into a model-outcome development set; no real-model smoke calls or outcome-based item filtering are performed.

Novelty classification is frozen before inference:

- **36 distinct-dependency groups / 72 questions:** new declared update, conditioning, constraint or query dependencies relative to inspected templates.
- **Four close-transfer groups / eight questions:** dependent-pair evidence, line interpolation, rain collection and delayed overtaking. Their relation to old formulas is explicitly recorded. One context-only opposing-motion item was replaced with inverse river-current inference during technical review.

All eighty remain in the primary. A prespecified secondary analysis reports the 72/8 strata separately. The close-transfer subset contains evidence, algebra and units groups, with no urn group; its rates balance only represented families and are not a four-family estimate. A stronger new-dependency transfer interpretation must also consider the 72-question subset. No class or question can be dropped after seeing model performance.

Four urn-reasoning questions ask expected counts rather than probabilities. They correctly use the unchanged exact scorer without the probability-range gate; actual probability questions still require results in [0,1]. This is a declared new query type, not a tolerance/scoring change.

## Components kept fixed

| Component | Setting |
| --- | --- |
| Model | Llama3.2:3b, digest `a80c4f17acd55265feec403c7aef86be0c25983ab279d83f3bcd3abbcb5b8b72` |
| Runtime | Exact Ollama 0.40.17 and the completed replication's build-26300 hardware baseline |
| Sampling | Temperature 0.7, output cap 1,024, context 16,384, keep_alive=0, sequential local inference |
| Output | Original explanation/expression instructions and strict two-field schema |
| Calculator/scorer | Same bounded exact-rational evaluation, eligibility/range checks and exact reference equality |
| Voter | Unique eligible exact-value plurality; ties/no eligible answers abstain and count incorrect |
| Panel | Five fresh initial agent samples per question, shared exactly across the three arms within that seed panel |

The [environment record](../config/fresh_structure_environment.json) adopts the already completed 0.40.17 runtime without changing it. The older selected-model artifact reference remains historically accurate; effective execution identity is recorded separately. Hardware/model/runtime/source drift is refused, including a further Ollama update. No old configuration or frozen runner is edited to bypass its identity check.

## Three arms and common token target

Each seed panel generates 400 new initial responses (five per question), collected once and shared across its three branches. No old answers enter the new study. Across both panels there are 800 new shared initial responses.

- **Communication:** original question, own response and all four peers from the immediately preceding complete branch panel.
- **Self-revision:** original question and own immediately preceding response only.
- **Independent sampling:** original question and original initial system instruction only; no prior answers or calculator feedback.

Communication and self-revision use the same generic reconsideration instruction. Shared snapshot fields remain explanation, expression, computed_fraction and status. References, correctness labels, collective winners, novelty metadata and budget state never enter model prompts. The model sees short history only; accumulated voting is not full prompt-history retention.

For each question/panel, collect five new replies per arm and set **Bq = max(6,000, each arm's first-five additional input-plus-output token cost)**. Continue an arm only while its measured additional tokens are below Bq. Retain and charge its threshold-crossing reply, then stop it. Target increases depend on measured token cost only. Final partial panels enter the accumulated primary vote, while their prompts still use the preceding complete panel.

The primary pool includes the five shared initial candidates plus **all** new candidates from that arm. Equivalent repeated answers receive repeated votes, so correlated revision trajectories can reinforce correct or wrong values. All three arms follow the same pool policy; no deduplication, reference-based retention or learned judge is introduced.

Initialization counts once physically per panel and equally within each logical arm. The 10% aggregate additional-spending tolerance, visible per-question overshoot and 80-new-call-per-arm/question safety bound are unchanged. A safety-bound underfill is incomplete, not a valid endpoint. Minimum calls are **3,200 across both panels**; 39,200 is only the abort guard, not the planned sample count. Actual calls depend on returned token use.

Panel IDs are `panel-01` and `panel-02` under the new study namespace. Generation seeds match corresponding positions across arms and differ across panels. The exhaustive collision audit checks **37,400 potential positions**: 27,200 new generation/routing seeds and 10,200 positions from the three relevant legacy budget panels. No collisions occur. This is a fresh namespace; changing output folders does not authorize extra panels or replacement seeds.

## Frozen endpoints and interpretation

**One primary contrast:** self-revision minus communication in family-balanced collective exact accuracy at the accumulated-budget endpoint. Use a two-sided nominal 95% interval; a negative difference is a valid possible result and must be reported.

**Key secondary:** self-revision minus independent sampling at the same endpoint. Interpret superiority to fresh sampling only after a strictly positive primary interval. A “better than both” statement requires both prespecified nominal lower bounds to be positive and spending fully accounted within tolerance. This is an interpretation gate, not automatic model adoption or a finite-sample error guarantee for percentile bootstrap intervals.

Other prespecified diagnostics:

- First five new answers only: matched generation counts, separate from the token-policy endpoint.
- Latest complete five-answer panel: charged the full branch expenditure even if a partial panel is outside this diagnostic vote.
- Pooling interaction: `(self − independent with accumulated voting) − (self − independent with latest-panel voting)`, using the same trajectories and paired draws.
- Accuracy gain and actual additional cost versus **shared R0**. This connects to the original question of whether extra computation earns its cost. It selects no new stopping round or accuracy/time preference from test outcomes.
- Eligibility, executable wrong answers, calculator/range failures, truncation, individual accuracy, harmful/beneficial changes, candidate counts, panel counts, token overshoot, request time and loading time. Individual rates are descriptive because arms produce different numbers and dependent sequences of answers.
- All-family primary and predeclared novelty-stratum sensitivity results, with explicit family weighting.

Aggregate accuracy gives both seed panels equal weight and balances four families. The **2,000 paired family-stratified whole-group bootstrap draws** retain both variants and both panels together. There are forty declared template clusters, not 160 independent question-panel outcomes or thousands of independent agent replies. Seed panels are not resampled; the intervals condition on two seed panels and do not establish precise seed-population uncertainty.

All questions and both panels must complete irrespective of observed accuracy, agreement or arm ranking. There is no validation-driven retuning, automatic winner choice, early success stopping, seed replacement or expansion after an unfavorable result. If nominal uncertainty remains wide, report it. The original full study's held-out R0 result remains unchanged.

## Why this size?

The [prespecified planning artifact](../analysis/fresh_structure_design/size_plan.json), reproduced by [size_plan.py](../analysis/fresh_structure_design/size_plan.py), compares twenty, forty and sixty-four template-group designs. At a target ten-point difference and the **pilot-estimated family-stratified variance**, forty groups give approximately **83% primary power** and **65% marginal secondary power** under a normal approximation; the twenty-group option is substantially weaker. The secondary figure is before the interpretation gate, so it is not the probability of establishing superiority over both controls. The planning artifact also shows adverse discordance/correlation scenarios in which power is much lower.

These are conditional planning estimates, not an 80% power guarantee. Prior favorable development effects/variance can be optimistic, new templates may have different difficulty and heterogeneity, and the two-seed sample is limited. The forty-group calculation applies to the full eighty-question primary, not the smaller 36-group sensitivity subset. Forty groups balance information against the roughly five-hour local budget; no globally optimal sample size is claimed.

## Outputs and recovery

```text
results/fresh-structure-study/windows-v1/
  study-manifest.json
  panel-01/   # run manifest, raw/evaluated journals and three reports
  panel-02/   # same six files
  study-summary.json
  study-comparisons.csv
  study-per-question.csv
```

The manifest freezes the complete question bank, source/configuration/design-audit identities, runtime, seeds and analysis rules before inference. Raw replies are fsynced before evaluation. Canonical replay derives prompts and stopping positions from durable evidence, not mutable budget counters. Interrupted orphan replies recover locally without regeneration, and completed child panels are verified and skipped on resume. Bundle aggregates bind the question-bank bytes plus verified child manifests/summaries by SHA256.

Malformed token metadata is fatal and preserved. The previously declared narrow output-cap invalid-JSON case remains one ineligible answer without retry; other schema violations stop with raw evidence retained. An unreturned request can have unknown costs; explicit resume records them and prevents an unqualified matched-spending claim. Model/scoring changes, repairs and synthetic fallback answers are absent.

Implementation: [bank](../experiments/fresh_structure_study/bank.py), [protocol](../experiments/fresh_structure_study/protocol.py), [panel runner](../experiments/fresh_structure_study/panel_runner.py), [bundle runner](../experiments/fresh_structure_study/runner.py), [analysis](../experiments/fresh_structure_study/analysis.py), [configuration](../config/fresh_structure_study.json), [launcher](../tools/run_fresh_structure_study.ps1).
