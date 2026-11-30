# Matched-token-budget pilot: verified results

Verified November 21, 2026. **The pilot is complete: all 844 raw responses and evaluated answers reproduce, with all budget endpoints reached and no pending recovery.** Self-revision with the accumulated-candidate voter is the leading token-budget candidate in this development panel: **8/20 correct versus 5/20 for communication and 5/20 for fresh independent sampling**. This is favorable pilot evidence, not a new held-out result or a reason to rewrite the completed full study.

The [prospective procedure](TOKEN_BUDGET_PILOT.md) fixed the model, original two-field output format, exact calculator/scorer, common cost-only token-target rule and common accumulated-candidate plurality. All twenty questions were already inspected development questions, spanning twelve structural groups and four families. Every generation is fresh under the new seed namespace.

## Completion and identity

The canonical read-only audit passed:

```powershell
Set-Location D:\ML1-project
.\tools\run_token_budget_pilot.ps1 -AnalyzeRun results/token-budget-pilot/windows-v1
```

It verifies source/input hashes, canonical prompts/seeds/peer routing, every token-based scheduling decision, exact evaluations and all three report byte streams. It reports `status=complete`, 844 generations saved, 844 calls completed, no pending evaluation recovery, deterministic summary reproduction and **zero analysis model calls**.

The run contains **100 shared initial calls**, **126 communication calls**, **235 self-revision calls** and **383 fresh independent calls**. Initialization counts once physically. All 67 frozen source/input identities match. The selected model is Llama3.2:3b with digest `a80c4f17acd55265feec403c7aef86be0c25983ab279d83f3bcd3abbcb5b8b72`, Ollama 0.40.16, temperature 0.7, output cap 1,024, context 16,384 and keep_alive=0. All arms ran under the same prospective Windows-build-26300 environment. There is no uncertain request history, active request, recorded error or mixed-OS continuation in this pilot.

One execution segment ran from 05:28:38 to 06:05:59 UTC on November 21 (00:28–01:05 Eastern), approximately **37m21s elapsed**. Durable expenditure was **417,672 tokens** (324,444 input and 93,228 output) and **2,147.26 summed request seconds**, about 35m47s. Loading accounted for 1,503.24 seconds, approximately **70%** of request time.

The [completed archive](../archive/2026-11-21-token-budget-pilot-v1/README.md) preserves raw evidence, deterministic reports and frozen sources. The [independent quantitative audit](../analysis/token_budget_results_v1/quant_audit.json), reproduced by its [script](../analysis/token_budget_results_v1/quant_audit.py), matches all 200 per-question endpoint rows and six paired collective bootstrap comparisons. It adds no model calls or score repairs.

## Did the token budgets match?

Every question has one common additional token target for all three arms. After five new calls per arm, the target is the maximum of 6,000 and those three first-panel token costs. Each arm then stops after the first reply that reaches or crosses that target. Returned input and output tokens, including failed answers, are charged. Shared initialization is outside the additional allowance and enters each logical arm equally.

| Additional expenditure | Communication | Self-revision | Independent sampling |
| --- | ---: | ---: | ---: |
| Input tokens | 118,072 | 99,510 | 84,412 |
| Output tokens | 14,128 | 26,934 | 41,173 |
| Total tokens | 132,200 | 126,444 | 125,585 |
| New calls | 126 | 235 | 383 |
| Average new calls/question | 6.30 | 11.75 | 19.15 |
| Charged overshoot tokens | 9,004 | 3,248 | 2,389 |
| Summed request seconds | 326.73 | 603.44 | 963.53 |

The maximum aggregate spending gap is **5.27%**, within the predeclared 10% tolerance. Communication spends 4.55% more tokens than self-revision and 5.27% more than independent sampling; self-revision spends 0.68% more than independent sampling. Physical-cost accounting is complete: no unreturned request has unknown costs.

This satisfies the planned *close-spending* diagnostic, not exact equality. Per-question targets average 6,159.8 and range from 6,000 to 7,741. Five targets rose above the floor, all because communication's mandatory first panel cost more: reasoning question 04 and evidence questions 02–05. The common target totals 123,196 additional tokens per arm before overshoot.

At the question level, eight of twenty questions have a maximum/minimum spending gap above 10%; the largest is **14.34%**. The prespecified criterion was aggregate, and it passed, but local imbalances must remain visible. Self-revision's three extra successes occur at the unchanged 6,000 target. It spends fewer tokens than communication on each of those three questions, so its observed advantage is not explained by receiving more tokens than communication there.

Tokens do not equal latency. Communication makes fewer requests with larger prompts, while independent sampling makes many short requests. Under the frozen unload-between-calls policy, repeated loading dominates time. Communication's additional requests take **5m27s**, self-revision **10m03s**, and independent sampling **16m04s**. Including the same shared initialization, logical request times are approximately 9m40s, 14m17s and 20m17s. This pilot does not establish performance under matched time, energy, parallel serving or a different keep-alive policy.

## Primary results: accumulated-candidate plurality

Every arm's terminal pool consists of the same five shared initial candidates plus all its own new candidates, including its threshold-crossing reply and any final partial panel. The voter is unchanged exact-value plurality: each eligible response contributes one vote, ties/no eligible answers abstain, and exact reference equality determines correctness. The model still sees only its immediately preceding complete panel; accumulating votes does **not** give it full conversation history.

| Primary outcome | Communication | Self-revision | Independent sampling |
| --- | ---: | ---: | ---: |
| Correct questions /20 | **5 (25%)** | **8 (40%)** | **5 (25%)** |
| Wrong delivered answers /20 | 12 | 6 | 12 |
| Abstentions /20 | 3 | 6 | 3 |
| Total candidates, including shared initial copies logically | 226 | 335 | 483 |
| Correct candidate outputs | 55 | 85 | 100 |
| Eligible candidate outputs | 216 | 316 | 445 |

The shared five-agent initialization solves **4/20** questions. All four remain correct in every terminal pool. Communication and independent sampling each add the same one success; self-revision adds that success plus three others. Thus self-revision's eight correct questions are a superset of the five solved by either alternative.

The prespecified paired family-balanced collective differences are:

| Contrast | Difference | 95% whole-structural-group bootstrap interval |
| --- | ---: | --- |
| Self-revision minus communication | +15 percentage points | [+6.25, +22.5] |
| Self-revision minus independent sampling | +15 points | [+6.25, +22.5] |
| Communication minus independent sampling | 0 points | [0, 0] |

The last interval is zero because the two arms solve the exact same five questions in this panel, not because their behavior is generally equivalent. Their terminal answers agree on only **12/20** questions; eight wrong/abstaining outcomes differ.

These are the frozen 2,000-draw paired family-stratified bootstrap intervals over **twelve structural groups**, not 844 independent observations. The favorable self-revision interval comes from only three discordant questions, in three distinct groups: two algebra groups and one units group. It is meaningful within this saved panel, but cannot establish stability across random seeds, fresh structures, models or repeated development choices. No multiple-panel confirmation or automatic winner selection occurred.

| Family, five questions each | Communication | Self-revision | Independent |
| --- | ---: | ---: | ---: |
| Urn reasoning | 1 | 1 | 1 |
| Evidence/Bayesian inference | 1 | 1 | 1 |
| Algebra | 1 | 3 | 1 |
| Units | 2 | 3 | 2 |

The self-revision advantage is concentrated in **rectangle perimeter, mixture and average speed with a pause**, not a general improvement across all four families. All arms remain weak on reasoning and evidence tasks.

## What generated the difference?

Correctness per *new response* is almost identical for communication and self-revision: **35/126 = 27.78%** and **65/235 = 27.66%**. Independent sampling gives **80/383 = 20.89%**. These are descriptive output-weighted rates, not independent-trial estimates or the primary question-level endpoint. The family-balanced pooled individual difference between self-revision and communication is only +0.68 points, interval [-4.62, +3.89].

Self-revision buys nearly twice as many new attempts as communication at slightly lower token cost. Accumulating those attempts changes support for candidate values and retains correct earlier work. The policy advantage does not require every successive revision to be a better piece of reasoning.

The prespecified latest-complete-panel diagnostic solves **4/20 communication, 6/20 self-revision and 4/20 independent** questions. Their full accumulated pools solve 5, 8 and 5. Historical votes and partial final panels therefore matter to the delivered result; a current-panel-only deployment is not the policy that achieved 40% here.

An additional **posthoc, zero-call diagnostic** votes on just the shared five plus the first five new candidates in every arm. It gives **4/20 communication, 5/20 self-revision and 5/20 independent**, versus 5/8/5 at the full budget. Self-revision's three extra final successes were not already won by that ten-candidate pool. This diagnostic is not a replacement primary, newly selected stopping rule or validated cheap operating policy.

The [source-linked case review](../analysis/token_budget_results_v1/cases.json) contains six purposively selected examples, exact expressions, call IDs, votes and panel trajectories:

- **Rectangle perimeter, algebra-development-03:** gold 5 receives four self-revision votes, versus two for the wrong value 8. Communication has two gold votes but three for 8; independent sampling never emits the gold value. Self-revision's final partial panel actually changes two previously correct agents to wrong answers. Its pool still succeeds by retaining their earlier correct responses (calls 532, 537, 548 and 550). This is evidence for the tested retention/voting policy, not monotonic reasoning improvement.
- **Mixture, algebra-development-04:** gold 8 wins the self pool with three votes, while competing wrong values have at most two. An initial correct minority is reinforced by the same agent in later panels (shared call 67 and calls 577/591). Communication has two gold votes but a wrong plurality of three; independent sampling has one gold vote and a wrong plurality of two. The initial expression happens to evaluate correctly despite questionable formulation, so numerical preservation is not a certificate of sound mathematical reasoning.
- **Average speed with a pause, units-development-05:** self-revision gives gold `32400/481` four votes, beating a wrong value with three. Communication never produces the gold value. Independent sampling produces it twice, but a wrong value receives eight votes.
- **Unit-conversion failure, units-development-02:** the correct `128/15` appears in all three pools, but a wrong `512` wins with nine communication votes, twelve self votes and nine independent votes. The expression `(128/15)*60` introduces an unnecessary conversion. The exact calculator evaluates the submitted expression correctly; it cannot reject a mathematically wrong setup based on the question.
- **Prose-expression mismatch, reasoning-development-05:** communication call 246 explains the correct `36/165 = 12/55`, but submits `(6*3*2)/(11*10*9)`, yielding `2/55` because it omits the six possible orderings. That wrong value receives five communication votes, while a later correct candidate has only one. Correct prose does not ensure faithful expression delivery or successful selection.

The examples are nonblind and nonexhaustive; they illustrate mechanisms rather than estimate their prevalence. All official scoring remains unchanged.

Across the 844 unique physical replies, **791 are eligible: 200 numerically correct and 591 executable but wrong**. The remaining 53 comprise 22 calculator errors and 31 out-of-range probabilities. There are no invalid-JSON outcomes or output-cap stops. Formatting delivery is therefore reliable in this run, while mathematical setup, expression fidelity and selection remain unresolved. Numerical equality still does not grade the truth of an explanation or the validity of its derivation.

As a separate **offline oracle diagnostic**, at least one eligible gold answer exists in **10/20 communication pools, 11/20 self pools and 9/20 independent pools**, but plurality selects only 5, 8 and 5. A correct candidate is absent entirely on ten, nine and eleven questions respectively. Both generation/formulation and selection are bottlenecks. The oracle reads the reference only offline; it is not an available voter or an extra model component.

## Fixed first-round comparison

The prespecified first-new-panel diagnostic votes on exactly five new answers per arm, excluding R0 from that vote. It compares matched generation counts rather than matched tokens.

| R1 outcome | Communication | Self-revision | Independent sampling |
| --- | ---: | ---: | ---: |
| Collective correct /20 | 4 | 6 | 3 |
| Individual correct /100 | 25 | 26 | 18 |
| Eligible /100 | 97 | 95 | 92 |
| Initially correct slots retained /20 | 18 | 18 | 13 |
| Initially correct slots lost/replaced /20 | 2 | 2 | 7 |
| Initially noncorrect slots corrected /80 | 7 | 8 | 5 |
| Additional tokens | 107,788 | 54,234 | 33,067 |

Communication and self-revision preserve the same number of initially correct outputs and have nearly identical individual correctness, while self-revision does better collectively. The self-minus-communication collective difference is +10 points, interval [0, +20]; self-minus-independent is +15, interval [0, +32.52]. These remain secondary small-panel comparisons. Independent replacement of an initially correct slot is not a harmful *revision*: those requests never saw the preceding response.

The generic instruction/schema here is the original two-field profile, not the six-field matched reporting control used in the fault-identification pilot. Differences between pilot totals are not causal comparisons of otherwise identical runs.

## Decisions and next steps

1. **Use self-revision plus accumulated voting as the leading candidate for token-budget follow-up.** It has higher collective accuracy at approximately the same token use, with gains across three groups and no primary losses against the alternatives. Communication remains an essential comparator and the fastest observed local option. Independent sampling is a necessary efficiency control, but is not the preferred observed policy: it consumes nearly the same tokens as self-revision, solves fewer questions and takes substantially longer here. Do not claim strict three-axis Pareto dominance, because its token total is slightly smaller.
2. **Replicate the unchanged three-arm design with two additional seed panels before a larger confirmatory study.** Keep model, prompts/schema, calculator/scorer, common budget rule, pooling and question set fixed. A separately versioned multi-panel extension must declare distinct panel IDs and disjoint seeds; simply changing this frozen runner's output directory would reuse its seeds. Preserve the current runner and evidence. Report all panels and paired group/seed stability, including how often the three current gains recur. Extra seeds on these questions test stochastic stability, not fresh structural generalization. No new inference has been launched as part of this interpretation.
3. **Then freeze a fresh-structure confirmation.** If the advantage persists, evaluate the same procedure on a new balanced question bank containing genuinely new structural groups, with sample size and seed panels chosen before outcomes are seen. Compare all three arms if resources permit; retain at least communication versus self-revision as the central information-access question. Keep a fixed-R1 mechanism endpoint distinct from the token-policy endpoint and from any cost-optimal stopping choice.
4. **Do not add more format, fault, voter and stopping changes simultaneously.** This pilot already suggests a concrete explanation: shorter self prompts buy more attempts, and accumulated candidates can preserve useful earlier responses. Any one-vote-per-lineage, deduplication, verifier or different pooling rule is a separate intervention. Saved-data diagnostics may characterize it, but must not retune the current primary or substitute for fresh confirmation.
5. **Keep the completed full-study conclusion unchanged and finish the write-up.** That study selected R0 under its frozen validation accuracy/token/time objective, used current-round voting and evaluated held-out test data. This development pilot changes the candidate-pool policy, budget allocation, seed panel and endpoint. Its 40% is not held-out test accuracy, nor evidence that the original R0 selection was incorrect. Full prompt-history retention and stronger models remain untested extensions.

The most defensible present conclusion is that **self-revision with accumulated voting is promising under a close token budget on these inspected development questions; communication provides no observed accuracy advantage over fresh sampling at that budget, while being much faster on this unload-heavy runtime**. Neither equality between the latter two nor universal self-revision superiority is established.
