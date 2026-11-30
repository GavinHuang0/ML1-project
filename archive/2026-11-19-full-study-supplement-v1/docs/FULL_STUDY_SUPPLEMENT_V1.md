# Full-study supplement: penalties, Pareto trade-offs and saved-error review

Completed November 19, 2026. This is **posthoc supplementary analysis of the completed, now-inspected full study**, adding zero experimental model generations. Original questions, raw replies, scoring, calibration, selection and frozen experimental sources are unchanged. The original validation-selected primary remains R0, scoring 12/40 on test. [Original results](FULL_STUDY_RESULTS_V2.md) · [Methods and reproduction](FULL_STUDY_SUPPLEMENT_METHODS.md)

The new quantitative report reproduces byte-for-byte, the canonical 3,500-generation study audit passes, and before/after input hashes match. Qualitative annotation covers one question from each of the twenty test structural groups: **700 unique saved replies inspected and sixty source-linked records deeply annotated**. Corrections shown below are numerical illustrations checked against the reference; no correction was applied to a saved response or tested on the model.

## Penalty sensitivity and break-even

The objective remains family-balanced communication error plus delta times a composite normalized revision cost. Omega weights tokens; one minus omega weights request time. Development references and the original initialization-exclusion convention are retained.

| Cost penalty delta | Time only, omega=0 | Equal weights, omega=0.5 | Tokens only, omega=1 |
| --- | --- | --- | --- |
| 0 | R3 | R3 | R3 |
| 0.01 | R0 | R0 | R0 |
| **0.02, original primary** | **R0** | **R0** | **R0** |
| 0.05 | R0 | R0 | R0 |
| 0.1 | R0 | R0 | R0 |

This does **not** mean every positive cost penalty selects R0. The continuous lower envelope switches directly from R3 to R0:

| Token weight omega | R3/R0 break-even delta | Decision at the exact tie |
| --- | ---: | --- |
| 0, time only | 0.00811944 | R0 |
| 0.5, equal | **0.00818634** | R0 |
| 1, tokens only | 0.00825434 | R0 |

Below the relevant threshold, including zero, R3 wins. At or above it, R0 wins under the fewer-round tie rule. R1 and R2 never minimize the validation communication objective for a nonnegative penalty. Positive pairwise intersections involving them exist, but are not global optimum switches; the report distinguishes these cases.

At equal weighting, validation R3 gains just one correct question over R0 (14/40 versus 13/40) while using 3.05387 composite reference-cost units. The break-even is therefore 0.025/3.05387. The original 0.02 penalty is about 2.44 times that threshold. Changing token-versus-time weighting has little effect on the switch here. This is a preference boundary estimated from one observed validation curve, not an accurately known universal economic value or a confidence interval.

![Validation penalty sensitivity](../results/full-study-supplement/figures-v1/penalty_sensitivity.png)

Applying each grid's validation-selected round to both test arms gives R0: 12/40 versus 12/40, or R3: communication 14/40 versus self-revision 10/40. These are newly requested supplementary policy summaries of already-inspected data. They do not create a new prespecified endpoint or replace the primary.

## Pareto results

Dominance considers **three quantities together**: family-balanced error, revision tokens per question and revision request seconds per question. A candidate is dominated when another is no worse on all three and strictly better on at least one. Shared R0 is one pooled candidate with two branch aliases. These are observed point comparisons, without a statistical claim of population dominance.

| Phase | Communication-only frontier | Self-revision-only frontier | Pooled arm/round frontier |
| --- | --- | --- | --- |
| Development | R0, R1 | R0, R1 | Shared R0, communication R1, self-revision R1 |
| Validation | R0, R3 | R0, R1 | **Shared R0, self-revision R1** |
| Test, descriptive | R0, R1 | R0, R1 | **Shared R0, self-revision R1** |

The pooled finding is particularly useful for the next study. One self-revision round equals validation communication R3 accuracy and exceeds all nonzero communication test accuracies, with fewer tokens and less measured request time. On test, self-revision R1 solves 16/40 using 175,325 total trajectory tokens, versus communication R1's 15/40 and 280,130 tokens. Later self-revision rounds deteriorate.

This answers a different question from the original selection rule, which selects the communication round and evaluates both arms at that same round. The original rule did not allow choosing the control's own best round or jointly selecting an arm/round pair. We therefore retain R0 as primary and recommend including **self-revision R1 as a prespecified economical baseline in the next study**, rather than promoting it retroactively.

![Observed Pareto projection](../results/full-study-supplement/figures-v1/pareto_frontiers.png)

Prefix costs are counterfactual operating costs within trajectories that were fully generated. The completed study already spent 2,638,253 tokens and 9,434.15 summed request seconds; this supplement does not realize or reinvest any savings. Request time includes loading and excludes orchestration overhead. Loading under the original keep_alive=0 procedure limits generalization to other deployments.

## What the annotations establish

Within every test structural group, the lexicographically first question ID was selected independently of its outcomes. The resulting twenty questions cover all four families. All thirty-five positions per selected question were inspected: five shared initial outputs and fifteen revisions in each branch. Detailed examples favor errors, harmful/beneficial transitions and correct contrasts, so the sixty examples are deliberately error-enriched. Their overlapping label counts are not population error rates.

The review is assistant-assisted qualitative annotation, with exact evidence/corrections independently checked by code. It is not an independent human grading study; no inter-rater reliability is claimed. Confidence refers to the interpretation of the visible text, not a calibrated model confidence. Hidden reasoning and causal imitation cannot be inferred from answer agreement alone.

### Recurrent patterns and targeted fixes to test

| Visible pattern | Saved example and checked diagnosis | Targeted prospective fix |
| --- | --- | --- |
| Correct verbal operation, wrong executable expression | Urn test-01, call 0 says use a complement but emits a product without 1 minus; algebra test-09, call 140 explicitly derives x=5 but emits 6*(5-0)=30 | Separate expression construction from prose; tie operators and operands to a short plan, and test a structured expression representation serialized deterministically |
| Given values change during expression construction | Algebra test-01, call 100 uses 16/7 where the prompt gives 32/7, despite describing the correct subtraction/multiplication | A question-fact ledger and reference-free substitution into the original equation; no claim that a wording reminder alone solves this |
| Wrong Bayesian normalization or evidence inventory | Evidence test-01, call 501 adds an unsupported third denominator state; evidence test-09, call 744 describes odds/(1+odds) but emits no addition | Map each likelihood to a unique source and each denominator term to one exhaustive hidden state; explicitly normalize the requested state |
| Correct numerical score with questionable semantics | Evidence test-05, call 638 gets the gold 4/5 while falsely saying all observations come from S1; the expression simplifies to 4/5 through cancelling weights | Check source/factor attribution in addition to numerical outcomes when studying reasoning; keep the original correct score unchanged |
| Correct answer is unnecessarily revised away | Area test-01, call 1103 converts a correct area to a value 100 times larger; electricity test-07, call 1299 applies a second time-conversion factor after an exact predecessor | Test an explicit preserve-unless-a-specific-fault-is-demonstrated instruction or candidate ledger, plus dimensional/substitution checks; measure whether this also preserves wrong answers |
| Execution-valid schema still permits invalid arithmetic strings | Ticket test-05, call 932 introduces implicit multiplication; discount test-07 generates repeated products exceeding calculator limits | Test a grammar/structured-expression construction intervention; syntax checking alone would not fix the surrounding mathematics |
| Premature evaluation loses exactness | Fuel test-03, call 1183 replaces 119/9 by 13.222222222222223, producing an error of 7/9000000000000000 | Preserve fractions and unevaluated expressions; round only a separate display value if needed. This is a serialization/approximation failure, not a calculator bug |

Forty of the sixty selected records have an explanation-expression mismatch label; labels overlap and selection favors informative mistakes. A correct-looking explanation should therefore not be treated as evidence that the submitted computation implements it. Conversely, not every wrong expression is an established conceptual error: several annotations retain an ambiguous-formulation label because transcription, target extraction and mathematical setup cannot be uniquely separated.

There are also genuine recovery and preservation contrasts. Self-revision repairs a missing urn complement at call 223 and a missing non-red category at call 331. Communication evidence call 502 reaches and preserves the initially correct minority formulation. The staged-pump case has a correct self-revision at call 1360 as well as communication recovery. These examples prevent a one-sided claim that all revisions or all peer influence are harmful.

## All-test transition counts, separate from the review sample

These counts use all 1,200 saved test revisions, not just the selected annotation examples. A harmful transition is eligible correct to incorrect/ineligible; a beneficial transition is incorrect/ineligible to eligible correct. Individual agents and rounds remain dependent.

| Branch | R1 harmful / beneficial | R2 harmful / beneficial | R3 harmful / beneficial | Total harmful / beneficial |
| --- | ---: | ---: | ---: | ---: |
| Communication | 10 / 19 | 12 / 20 | 10 / 13 | **32 / 52** |
| Self-revision | 13 / 14 | 12 / 11 | 15 / 9 | **40 / 34** |

Of communication's 52 beneficial transitions, 44 match a correct value supplied by a preceding-round peer. Of its 32 harmful transitions, 14 match a preceding-round peer's wrong value. This is observable exposure/value agreement, not proof of copying. Many harmful changes are not matches to a wrong preceding peer; self-revision also loses correct work without any peer messages. A preservation mechanism is consequently a reasonable hypothesis, not an established remedy.

## Recommended next work

1. **Use the completed supplement in the write-up.** Report the original R0 primary, sensitivity boundary and pointwise Pareto comparisons together. Keep test-policy analyses labeled supplementary. Do not choose a penalty merely to obtain a desired winner.
2. **Make expression fidelity the first mechanism pilot.** Hold model, five-agent graph, scorer and voting fixed. Test one construction intervention, such as a structured expression representation or public-question fact/substitution checks. The earlier longer instruction failed to transfer, so another generic reminder is not a demonstrated fix.
3. **Test preservation separately.** Compare the existing generic reconsideration with an explicit change-justification/candidate-retention policy. Correctness checks must use public question information, not gold feedback. Retained history may help or reinforce errors; anchored/history voters were already tested in development and were not reliable solutions.
4. **Retain the missing budget-matched independent-sampling control.** Include self-revision R1 prospectively. Distinguish a fixed nonzero-round peer-effect comparison from validation-selected utility, so another R0 selection does not eliminate exposure from the mechanism endpoint.

Any input-changing fix requires new generations and a newly frozen protocol. The current validation/test outcomes are now inspected; a confirmatory claim needs fresh structural holdout. No fix has been applied to the completed study, and none of the illustrated corrections establishes an expected accuracy gain on new questions.

## Outputs

- [Quantitative report](../results/full-study-supplement/study-v2-v1/report.md), [all numeric results](../results/full-study-supplement/study-v2-v1/summary.json), [sensitivity CSV](../results/full-study-supplement/study-v2-v1/sensitivity.csv), [Pareto CSV](../results/full-study-supplement/study-v2-v1/pareto.csv), [break-even CSV](../results/full-study-supplement/study-v2-v1/break_even.csv).
- [Sixty annotated records and question trajectories](../results/full-study-supplement/annotations-v1/annotated_cases.md), [structured annotations](../results/full-study-supplement/annotations-v1/annotations.json), [all-test transition CSV](../results/full-study-supplement/annotations-v1/transitions.csv).
- [Review inputs](../analysis/full_study_v2_annotations/), [analysis implementation](../experiments/full_study_supplement/), [immutable supplement archive](../archive/2026-11-19-full-study-supplement-v1/README.md).
