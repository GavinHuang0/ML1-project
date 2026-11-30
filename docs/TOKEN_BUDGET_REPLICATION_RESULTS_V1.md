# Three-arm token-budget replication: completed results

**Both new panels are complete and independently reproducible. Self-revision's directional advantage holds in all three panels, but its size and the particular successful questions are unstable.** In the two new panels, the prespecified accumulated-candidate endpoint gives self-revision **32.5%** versus **22.5%** for communication and independent sampling. Confidence intervals remain wide and include or touch zero. Treat self-revision with this pooling rule as the leading candidate for fresh-structure confirmation, not a generally established winner.

The run completed on November 21 Eastern. The [procedure](TOKEN_BUDGET_REPLICATION.md), [runtime amendment](../config/token_budget_replication_environment.json), [original result](TOKEN_BUDGET_RESULTS_V1.md) and [preserved replication](../archive/2026-11-21-token-budget-replication-v1/README.md) distinguish the new-panel primary from the historical descriptive comparison. Analysis and preservation added **zero model calls**.

## Completion and provenance

The canonical audit passed:

```powershell
Set-Location D:\ML1-project
.\tools\run_token_budget_replication.ps1 -AnalyzeRun results/token-budget-replication/windows-v1
```

It reports complete **panel-02: 855 raw/evaluated calls** and **panel-03: 856**, no pending evaluation recovery, both new panels complete, and deterministic aggregate reproduction. All saved prompts, seeds, peer routing, budget decisions, exact evaluations, source hashes and report bytes reproduce. The bundle binds the child manifests/summaries and the immutable original archive. There are no recorded errors, active requests or uncertain returned-cost histories.

The replication contains **1,711 new physical calls**, including 200 fresh initial responses. The original 844 calls were neither regenerated nor imported into new prompts. Across the three panels there are **2,555 unique physical generations**. Both new child source inventories contain 77 bound inputs; the bundle inventory covers 82. Frozen operational sources and all original evidence remain unchanged.

The two-panel bundle ran from **17:56:43 to 19:16:44 Eastern on November 21**, approximately **80 minutes elapsed**. New expenditure was **843,445 tokens** (654,066 input, 189,379 output), **4,592.06 summed request seconds**, and 3,283.73 loading seconds. Historical plus new expenditure is separately labeled: 1,261,117 tokens and 6,739.32 request seconds across 2,555 calls. It is not charged again to the replication.

The [independent quantitative audit](../analysis/token_budget_replication_results_v1/quant_audit.json) and its [reproduction script](../analysis/token_budget_replication_results_v1/quant_audit.py) recheck numerical results without importing the experiment's scoring/analysis implementation. [Source-linked cases](../analysis/token_budget_replication_results_v1/cases.json) document selected candidate/voting trajectories. Neither diagnostic repairs any answer or changes the frozen primary.

## Results across panels

The primary voter is identical in every arm: unique eligible exact-value plurality over the five shared initial answers plus every new answer from that branch, including a threshold-crossing reply and any final partial panel. Ties/no eligible answers abstain and count incorrect. The model context still contains only its immediately preceding complete snapshot; accumulated voting is not full prompt-history retention.

| Panel | Ollama | Physical calls | Communication | Self-revision | Fresh independent |
| --- | --- | ---: | ---: | ---: | ---: |
| Original panel-01 | 0.40.16 | 844 | 5/20 (25%) | **8/20 (40%)** | 5/20 (25%) |
| New panel-02 | 0.40.17 | 855 | 3/20 (15%) | **6/20 (30%)** | 4/20 (20%) |
| New panel-03 | 0.40.17 | 856 | 6/20 (30%) | **7/20 (35%)** | 5/20 (25%) |
| **New-panel primary** | **0.40.17 only** | **1,711** | **9/40 (22.5%)** | **13/40 (32.5%)** | **9/40 (22.5%)** |

The last row sums question-panel outcomes for readability. It represents **twenty repeated questions in twelve structural groups**, not forty independent questions. The estimator gives the two new panels equal weight and balances the four families.

Self-revision leads communication in all three panels, by +15, +15 and +5 percentage points. It leads independent sampling by +15, +10 and +10 points. Communication versus independent sampling is tied originally, -5 points in panel-02 and +5 in panel-03; there is no stable observed accuracy ordering between those two.

The primary comparison excludes the favorable original panel that motivated replication:

| New-panel contrast | Family-balanced difference | Prespecified 95% structural-group bootstrap interval |
| --- | ---: | --- |
| Self-revision minus communication | **+10 points** | **[0, +20]** |
| Self-revision minus independent sampling | **+10 points** | **[-2.5, +21.25]** |
| Communication minus independent sampling | 0 points | [-18.34, +8.75] |

Self-revision has six favorable and two unfavorable question-panel discordances against communication, and five favorable versus one unfavorable against independent sampling. Its new-panel primary is not the strict correct-question superset observed originally.

The bootstrap resamples whole structural groups within family, preserving numerical variants and **both panels together**. It does not resample two panels into a purported seed population or treat candidate outputs as independent replicates. The intervals quantify structural resampling conditional on two fixed new panels. The signs replicated, but statistical certainty and broad generalization did not become conclusive.

For the separately declared **all-three descriptive view**, self-revision averages **35% (21/60 question-panel outcomes)** versus **23.33% (14/60)** for each alternative. This combines repeated questions, an originally selected favorable panel and two runtime versions. No new confidence interval or confirmatory claim is attached to that view.

## Accounting for the Ollama update

The model digest remains exactly `a80c4f17acd55265feec403c7aef86be0c25983ab279d83f3bcd3abbcb5b8b72` in every panel. Model weights, hardware/build-26300 baseline, driver, temperature 0.7, output cap 1,024, context 16,384, keep_alive=0, prompts/schema, calculator, scoring and budget/pooling procedures remain fixed.

The runtime changed from **0.40.16 in the original** to **0.40.17 in both new panels**, under an explicit amendment before the first new inference. The historical profile was not relabeled. Both new manifests record effective 0.40.17 and the immutable historical 0.40.16 reference separately; source/runtime checks and aggregate provenance enforce that distinction.

Consequently:

- The two new panels provide **within-0.40.17 comparisons** of the three arms. Their self-revision lead cannot be dismissed as a simple difference in runtime *between arms*, because all three arms share the same pin in each panel.
- Differences between the original and new panels conflate **new seeds and runtime**. We cannot say that the update reduced accuracy, improved a particular arm, or caused a previously correct question to fail. The observed drop from original self-revision 40% to new 30%/35% is not an estimated runtime effect.
- The original-plus-two view remains cross-runtime descriptive evidence. A direct runtime-effect experiment would require matching seeds and requests across both isolated runtime versions. Such a bridge is optional if runtime attribution is the research question; it is not required to compare the current three arms under 0.40.17.

## Token matching, sample counts and time

Every question/panel applies the frozen cost-only rule: after the three mandatory first-five panels, use their common maximum with the 6,000-token floor, then retain and charge the first crossing request. Initialization counts once physically per panel. No correctness, eligibility, reference or agreement feedback determines allocation.

| Additional expenditure | Communication | Self-revision | Independent |
| --- | ---: | ---: | ---: |
| Panel-02 tokens | 129,869 | 131,515 | 127,892 |
| Panel-03 tokens | 130,664 | 128,979 | 127,303 |
| **Both new panels: tokens** | **260,533** | **260,494** | **255,195** |
| New calls across both | 248 | 485 | 778 |
| Mean new calls/question/panel | 6.20 | 12.125 | 19.45 |
| Additional request seconds | 683.57 | 1,305.53 | 2,069.10 |
| Additional request time | 11m24s | 21m46s | 34m29s |

Panel-02 and panel-03 pass the declared 10% aggregate spending diagnostic with maximum gaps of **2.83%** and **2.64%**. Pooled new-panel spending differs by at most **2.09%**, and all costs are accounted for. Communication and self-revision differ by just **39 pooled additional tokens**. Local per-question imbalances and overshoot remain visible; these are close target-based budgets, not exactly equal realized spending.

Communication again finishes its requests fastest, self-revision next, and fresh independent sampling slowest. Approximately **71.5%** of new request time is model loading under keep_alive=0. Extra cheap-token requests therefore have substantial time costs. We have not tested equal-time budgets, changed keep-alive, parallel serving, energy or API pricing; token efficiency and latency should remain separate conclusions.

## Does the original explanation of self-revision's benefit hold?

**The practical policy ranking recurs; the specific successful questions and stronger reasoning explanation do not reliably recur.** The original three self-only successes repeat as self-only wins in only **one of six** new panel/case opportunities:

| Original self-only success | Panel-02 | Panel-03 |
| --- | --- | --- |
| Rectangle perimeter, algebra-03 | No arm correct | Self-revision correct |
| Mixture, algebra-04 | No arm correct | No arm correct |
| Average speed with pause, units-05 | No arm correct | Communication correct; self abstains |

This check was explicitly retrospective: the cases were selected from the original result. They remain in the full primary alongside all other questions and do not define a success criterion after seeing outcomes.

Panel-02 self-revision gains evidence-01, algebra-02 and units-02 over communication with no losses. Panel-03 gains algebra-03, units-02 and units-04, but loses units-03 and units-05. Algebra-02/03 share a rectangle-perimeter structure; units-02/03 share an inflow/drain structure; units-04/05 share the average-speed-with-pause structure. Different numerical variants within a group are not independent demonstrations of improvement.

The shared initial plurality solves 3/20 in each new panel, and all six initial collective successes are retained by every arm's primary pool. Self-revision's mean improves from that 15% baseline to 32.5%, while communication and independent sampling reach 22.5%. These are within-panel development outcomes, not a retuning of the earlier held-out policy.

New-response individual correctness is **65/248 = 26.21% communication, 115/485 = 23.71% self-revision and 176/778 = 22.62% independent**. These output-weighted rates are descriptive: different questions produce different numbers of calls. They do not demonstrate that an individual self-revision response is more reliable. Shorter self prompts buy more attempts and interact with accumulated voting.

Two prespecified secondary comparisons qualify the primary:

| New-panel endpoint | Communication | Self-revision | Independent |
| --- | ---: | ---: | ---: |
| First five new answers only | 9/40 (22.5%) | 10/40 (25%) | 9/40 (22.5%) |
| Latest complete five-answer panel only | 9/40 (22.5%) | 11/40 (27.5%) | 11/40 (27.5%) |
| **Accumulated primary pool** | **9/40 (22.5%)** | **13/40 (32.5%)** | **9/40 (22.5%)** |

The self-minus-communication fixed-first-panel difference is only +2.5 points, interval [-5, +10]; self-minus-independent is +2.5, interval [-10.42, +15]. In the latest-complete-panel diagnostic, self-revision and independent sampling tie by count. Pooling increases self's count by two but decreases independent's by two across the new panels. Thus the strongest evidence is for **self-revision plus this accumulated-vote policy at this token target**, not universal superiority of self-revision regardless of aggregation.

Mechanical candidate preservation is also mixed. At R1, communication retains 32/37 initially correct individual candidates, self-revision 30/37 and independent sampling replaces all but 27/37 with correct values. Self-revision corrects more initially noncorrect candidates (18 versus communication's eight), but does not uniquely protect already correct ones. For independent sampling these are replacement outcomes, not harmful revisions: its requests never see the preceding answer.

The case review documents repeated wrong formulas, missed correct minorities, expression/prose mismatch and occasional correct numerical results from questionable reasoning. For example, a new units-04 self-revision candidate reaches the exact reference using two rounded intermediate values whose errors cancel. Exact numerical scoring is retained, but it does not verify the derivation.

Across the **1,711 new unique replies**, 1,590 are eligible: **393 numerically correct and 1,197 executable but wrong**. Remaining outcomes are 52 calculator errors, 66 out-of-range probabilities and three admitted output-cap invalid-JSON failures. Delivery failure remains relatively uncommon; formulation and aggregation are the larger unresolved problems. The difference from the original run's failure mix cannot be assigned to the runtime update without a matched-version control.

## Recommendation

1. **The directional advantage holds enough to advance self-revision with accumulated voting as a candidate.** It leads both alternatives in all three panels and both new same-runtime panels. Preserve the +10-point new-only estimate and its uncertainty. Do not describe it as a confirmed general advantage, assume the original three cases were reliably fixed, or replace the primary with whichever secondary voter looks best.
2. **Stop tuning or adding seed panels on these same twenty questions.** The planned replication is complete. More posthoc iterations on the inspected structures would not supply fresh structural evidence. Keep the present model, prompts, budget allocation and primary voter fixed for the next substantive comparison.
3. **If a stronger claim is needed, run a separately frozen fresh-structure confirmation under one pinned runtime.** Use genuinely new structural groups balanced across the four families, prospectively chosen seed panels and paired group-based uncertainty. Choose size before seeing answers, using a conservative effect near +10 points and realistic paired/group dependence; do not assume a small convenience sample guarantees power. A practical course-scale design could start from forty questions in twenty new groups with two seed panels, while explicitly checking whether its expected precision is sufficient. At the current observed cost scale that is roughly 1.7 million tokens and 2h40m, with actual expenditure variable.
4. **Retain communication and independent sampling as controls.** Communication remains the fastest local option; independent sampling is essential to the claim that revision earns more than extra fresh attempts. Keep the fixed-first-panel and latest-complete-panel diagnostics secondary so the new study can distinguish the token/pooling policy from the information-access mechanism.
5. **Treat runtime attribution as optional, separate work.** Use a matched-seed dual-runtime bridge only if the effect of the Ollama update itself matters. It is not necessary before a new within-0.40.17 arm comparison. Never change versions mid-study without another explicit provenance decision.
6. **For the existing project's write-up, no inference remains unfinished.** Report the original full study, subsequent development screens and this completed replication with their distinct endpoints and caveats. The full study's validation-selected R0 result remains unchanged; all forty/new and sixty/all-three denominators here are repeated development question-panel outcomes, not fresh held-out sample counts.
