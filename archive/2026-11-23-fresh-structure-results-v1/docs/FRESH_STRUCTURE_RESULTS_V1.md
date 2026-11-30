# Fresh-template confirmation results

Interpreted November 23, 2026. **Self-revision's earlier advantage over fresh independent sampling did not generalize to the fresh-question primary endpoint.** Self-revision and independent sampling each solved 39 of 160 question-panel outcomes (24.375%); communication solved 34 (21.25%). Self-revision led communication in both panels, but its prespecified confidence interval includes zero. These results do not establish a winner or equivalence.

## Completion and provenance

The completed bundle is `results/fresh-structure-study/windows-unicode-v2`. Panel 1 has **3,313** raw generations and evaluated answers; panel 2 has **3,277**. Total physical evidence is **6,590 calls**, comprising 800 shared initial attempts, 947 additional communication attempts, 1,842 self-revision attempts and 3,001 independent attempts. The continuation imported 6,488 previously saved calls and added exactly **102**, without repeating completed panel 1 or any durable response.

The continuation audit replays canonical prompts, seeds, peer routes, token-target scheduling, stopping decisions and exact calculator evaluations. It verifies original and recovery source pins, parent hashes, imported byte prefixes, unchanged completed panel 1, inherited execution segments, child report bytes and aggregate report bytes. Both panels record the same selected `llama3.2:3b` digest, Ollama **0.40.17** and pinned hardware. There are no uncertain requests or unknown-cost requests. No model calls are made by the audit or this interpretation.

```powershell
Set-Location D:\ML1-project
.\tools\resume_fresh_structure_study.ps1 -AnalyzeRun
```

The original interrupted bundle remains unchanged at `results/fresh-structure-study/windows-v1`, preserved in [its archive](../archive/2026-11-22-fresh-structure-interrupted-v1/README.md). The [Unicode amendment](FRESH_STRUCTURE_UNICODE_RECOVERY.md) escaped unencodable code units in six outgoing prompts, all on panel 2 question `fresh-v1-units-09-02`: five communication prompts and one self-revision prompt. It did not change scoring or repair mathematics. All three arms were incorrect or abstained on that question in both panels, so it contributes zero to the observed paired correctness differences. This does not establish a causal counterfactual about an unamended run; the primary retains the question and all costs.

## Prespecified primary comparison

All arms share the same five initial attempts per question. Communication then revises with the previous own response and all four peers; self-revision uses only the previous own response; independent sampling generates new attempts from the original question without previous answers. The primary voter pools the shared initial candidates and all additional candidates available at the frozen token-budget endpoint. Abstentions count as incorrect.

| Policy | Panel 1, /80 | Panel 2, /80 | Correct outcomes, /160 | Accuracy |
| --- | ---: | ---: | ---: | ---: |
| Shared initial five only | 15 | 13 | 28 | 17.500% |
| Communication | 17 | 17 | 34 | 21.250% |
| Self-revision | 20 | 19 | 39 | 24.375% |
| Fresh independent sampling | 21 | 18 | 39 | 24.375% |

There are **80 distinct questions, 40 template groups and two seed panels**, not 160 independent questions. The frozen analysis resamples whole template groups within each of four families, keeping both variants, arms, endpoints and seed panels together. It uses 2,000 draws and equal panel weighting. Intervals are nominal and conditional on the two observed seed panels; seeds themselves are not resampled.

| Paired accuracy contrast | Difference, percentage points | Nominal 95% interval |
| --- | ---: | ---: |
| Self-revision minus communication — primary | +3.125 | −1.250 to +8.125 |
| Self-revision minus independent — key secondary | 0.000 | −7.500 to +7.500 |
| Communication minus independent — secondary | −3.125 | −8.125 to +1.250 |

The primary is directionally favorable to self-revision, with nine self-only correct outcomes versus four communication-only correct outcomes. It does **not** meet the frozen strictly positive interval criterion. The gated claim that self-revision beats both alternatives therefore fails. Against independent sampling, there are 13 self-only wins and 13 independent-only wins: the tied totals do not mean the arms solve the same cases, and the interval does not establish practical equivalence.

The strict fresh-dependency subset, declared before inference, does not hide an independent-sampling disadvantage: family-balanced accuracies on its 72 questions are communication **18.32%**, self-revision **22.64%** and independent **22.74%**. These are secondary macro-averages within the subgroup. The eight close-transfer questions also remain in the primary. Their four-group secondary intervals are fragile and should not drive policy selection.

## Cost and the common budget

| Policy | Additional calls | Additional input + output tokens | Sum of additional request time |
| --- | ---: | ---: | ---: |
| Communication | 947 | 1,085,697 | 41.8 minutes |
| Self-revision | 1,842 | 1,065,043 | 79.5 minutes |
| Independent sampling | 3,001 | 1,047,914 | 127.7 minutes |

The shared initialization adds 800 calls, 279,978 tokens and 34.4 minutes of request time once to physical study costs. Total physical cost is **3,478,632 tokens** and **4.72 hours of summed request time**, excluding idle time and the recovery interruption. The completed panels' additional-token gaps are **3.71%** and **3.50%**, within the prespecified 10% tolerance. There is no exact equal-spending claim.

More communication input tokens pay for peer histories, leaving fewer calls at the same token budget. Independent sampling uses short prompts and consequently buys many more attempts. These differences are part of the frozen policy comparison, not an execution imbalance.

Self-revision took about **38% less additional request time** than independent sampling while tying observed accuracy. This is a practical reason to retain it as an engineering baseline on this runtime, not evidence of superior accuracy. Communication was faster still but had lower observed accuracy. Approximately 67% of all request time was model loading under `keep_alive=0`; these timings describe this local serialized, per-call-loading setup and are not a general deployment-speed ranking. Any prospective loading-policy change should be declared before new inference and applied equally across arms.

## What the saved outcomes suggest

**Pooling matters, especially for independent sampling.** At the prespecified secondary latest-complete-five endpoint, communication solved 31/160, self-revision 33/160 and independent sampling 23/160. Pooling all candidates raises these to 34, 39 and 39. Self-revision's latest-five lead over independent sampling is +6.25 points, with interval −0.625 to +13.125; it still is not established superiority. The interaction between the pooled and latest-five self-minus-independent contrasts is −6.25 points, interval −11.875 to −0.625. This secondary pattern suggests that fresh samples supply useful diversity which a last-five-only voter discards. It is not permission to replace the primary endpoint after observing results.

**The main limitation is not JSON compliance.** Across the 6,590 physical replies, 6,131 (93.0%) were mechanically eligible: 943 correct and 5,188 wrong. The 459 ineligible replies comprise 308 calculator/expression failures, 137 probability-range failures and 14 invalid JSON replies; the latter all stopped at the output cap. An eligible wrong expression is evidence of a wrong submitted mathematical answer, not automatic proof of faulty internal reasoning. These traces cannot fully distinguish bad problem interpretation from incorrect expression construction despite a plausible explanation.

**Finding a correct candidate and selecting it are different problems.** In an exploratory, reference-based diagnosis of the frozen primary candidate pools:

| Arm | Outcomes with at least one correct candidate, /160 | Correct final votes | Correct candidate present but final vote fails |
| --- | ---: | ---: | ---: |
| Communication | 68 | 34 | 34 |
| Self-revision | 74 | 39 | 35 |
| Independent sampling | 92 | 39 | 53 |

This uses the private reference to locate correct candidates after the experiment. It is a diagnostic upper bound for these saved pools, not deployable oracle accuracy or a validated new selector. It suggests that plurality selection and repeated wrong candidates limit how much the larger independent pool helps. Selecting better candidates deserves more attention before simply buying more debate or revision rounds.

Two posthoc examples show why this is not simply a JSON problem. On panel 2 `fresh-v1-units-07-02`, the correct coating volume is 15 ml: convert 30,000 g to 30 kg, then evaluate `30*18/4/9`. Independent sampling contains six votes for 15, but nine votes for 15,000 win. Saved communication call 3031 describes the correct conversion and 15 ml result, but submits `(18*30000/1000)/4/(9*1000)`, which computes 0.015. The calculator executes faithfully; the submitted expression contradicts the explanation. On panel 2 `fresh-v1-evidence-08-01`, communication and self-revision prefer the wrong 16/27 over the correct 20/27, while independent sampling selects 20/27. The wrong candidate uses another state's likelihood in place of the required prior in the numerator. Both expressions are well formed, so syntax checks cannot resolve that modeling error.

Communication is not uniformly worse at producing individual revisions here: its additional replies are correct in 181/947 cases (19.1%), versus self-revision 279/1,842 (15.1%) and independent sampling 385/3,001 (12.8%). These are descriptive rates over different adaptive trajectory depths, not controlled causal per-call effects. Higher per-reply correctness does not overcome communication's longer prompts and smaller candidate pool at this budget. Collective pooling also loses some initially correct decisions in every arm: communication loses three of 28, self-revision four and independent sampling four. The data do not support attributing correctness loss uniquely to communication.

The [exploratory diagnostic artifact](../analysis/fresh_structure_results/diagnostics.json) records these counts, source hashes, votes and illustrative saved responses. Reproduce it without inference or output changes using `python -m analysis.fresh_structure_results.diagnostics --check`. This analysis does not change the frozen scorer or reports.

The family counts also caution against a universal policy claim. Across both panels, self-revision's 39 successes comprise algebra 19/40, evidence 6/40, urn reasoning 4/40 and units 10/40. Independent sampling gives 14, 9, 5 and 11 respectively; communication gives 14, 6, 5 and 9. Self-revision's advantage is concentrated in algebra, while independent sampling leads it in each other family. Family contrasts are descriptive, not additional primary claims.

## Connection to the earlier experiments

The original matched-token pilot on twenty repeatedly inspected development questions gave self 8/20 versus communication 5/20 and independent 5/20. Its two additional seed panels, both on Ollama 0.40.17, gave self 13/40 repeated question-panel outcomes versus 9/40 for both controls. Those runs supported replication onto fresh templates rather than a broad winner claim.

This fresh study weakens that earlier conclusion: self-revision still leads communication numerically, but its primary interval crosses zero, and its advantage over independent sampling disappears. The fresh study and the two recent development replications share runtime 0.40.17, so the earlier 0.40.16-to-0.40.17 update does not by itself explain this comparison. Different question banks and seeds prevent identifying a causal reason for the attenuation. The curated new templates support transfer beyond the old bank, not a claim about every mathematical task or unknown pretraining exposure.

The original full experiment remains a separate result. It compared fixed-round current-panel voting and selected shared R0 by validation; held-out primary accuracy was 12/40 for both shared branches. Its secondary final-round results numerically favored communication. The later token-budget experiments changed resource allocation, accumulated voting and, here, the question bank. There is no contradiction and no basis to overwrite the original primary with a later endpoint.

## Recommended next steps

1. **Close and report this confirmation.** State that self-revision has a small uncertain advantage over communication and no observed advantage over budget-matched independent sampling on the fresh bank. Preserve all primary results and the localized Unicode amendment. Do not run more panels until a favorable interval appears or retune the voter on this bank and continue calling it held out.
2. **Use the saved pools for exploratory selection-error analysis.** Inspect correct candidates that lost, confident wrong pluralities, numerical/domain violations and duplicated answers along one trajectory. Develop a reference-blind selector or verifier on data explicitly designated for development; keep reference-based oracle diagnostics separate from executable selection rules. This bank is now outcome-inspected for future design decisions.
3. **Make the next prospective experiment a selection test.** Prefer self-revision versus fresh independent sampling, each paired with the frozen plurality baseline and one frozen reference-blind verification/selection method. Charge both generation and verification tokens within the same total per-question budget. Freeze any rules for trajectory duplicates, tie handling and abstention before inference. Use new held-out template groups, paired seeds and a sample-size plan based on a meaningful target effect; more repeats of the same inspected questions do not provide new structural coverage. Retain communication as a reference arm only if its cost/coverage trade-off or the communication mechanism is a central research question.
4. **Treat broader model generalization separately.** A later unchanged-design replication with another model would test whether these findings depend on this small model. Combining a new model, a new selector and a new budget rule in one comparison would make the cause of any improvement unclear.

If a configuration must be used immediately, self-revision is a reasonable accuracy/time compromise on this exact runtime, with independent sampling retained as an equally accurate observed token-budget baseline. That is an operational choice, not a confirmed scientific winner.

Sources: [completed study summary](../results/fresh-structure-study/windows-unicode-v2/study-summary.json), [paired contrasts](../results/fresh-structure-study/windows-unicode-v2/study-comparisons.csv), [question-level outcomes](../results/fresh-structure-study/windows-unicode-v2/study-per-question.csv), [continuation provenance](../results/fresh-structure-study/windows-unicode-v2/unicode-continuation-summary.json), [frozen procedure](FRESH_STRUCTURE_STUDY.md), and [development replication](TOKEN_BUDGET_REPLICATION_RESULTS_V1.md).
