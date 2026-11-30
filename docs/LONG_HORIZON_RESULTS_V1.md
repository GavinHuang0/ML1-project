# Eight-round debate versus self-revision: results

Verified November 23, 2026. **Eight complete debate rounds did not establish an accuracy advantage over self-revision.** At the frozen primary endpoint, current-round voting at R8, communication solved **26/160** question-panel outcomes and self-revision **28/160**. The paired communication-minus-self difference is **−1.25 percentage points**, with nominal 95% interval **[−6.875, +3.75]**. The data do not establish superiority, inferiority or equivalence at this primary endpoint.

The clearer secondary pattern concerns depth and aggregation: communication improves early and then fluctuates; self-revision benefits more from retaining candidates across additional rounds. At R8, accumulated voting gives communication **28/160** and self-revision **39/160**. Its paired interval includes zero at its boundary, so it remains suggestive secondary evidence rather than a replacement primary result.

## Completion and recovery

The original output is `results/long-horizon-study/windows-v1`. All **20,400** scheduled calls have a raw generation and evaluated answer; both seed panels and all R0–R8 trajectories are complete. Canonical replay passed and all three report files reproduce byte-for-byte. The validation lock remains bound before confirmation call 6800. All 105 original source/input hashes and four recovery-source bindings are unchanged.

The study generated 6,800 calls on forty previously inspected operational-validation questions, then 13,600 on eighty new confirmation questions. Each question/seed uses five shared initial candidates plus eight complete five-agent revisions in each arm. The primary uses only the eighty confirmation questions, forty template groups and two seed panels: **160 repeated question-panel outcomes, not 160 independent questions**.

The single-reset recovery preserved the first **18,108** replies and added exactly **2,292**, with no repeated abort at the recovered slot. Call 18108 returned using its original seed 913372993. No saved candidate was replaced, no scoring rule was changed and no automatic retry loop was introduced. Six empty preloads are recorded separately. The failed HTTP 500 request has no recovered assistant reply or exact token/client-time counters, so its work remains explicitly unknown.

Verify without inference:

```powershell
Set-Location D:\ML1-project
.\tools\run_long_horizon_study.ps1 -AnalyzeRun results/long-horizon-study/windows-v1
python -m analysis.long_horizon_results.audit --check
```

The [completed archive](../archive/2026-11-23-long-horizon-results-v1/README.md) preserves the run, source references, recovery receipt and interpretation. Large journals are exact ordered chunks with full reconstructed hashes and verified imported-prefix hashes. The [failed checkpoint archive](../archive/2026-11-23-long-horizon-interrupted-v1/README.md) remains unchanged.

## Accuracy through all eight rounds

Counts below are correct collective answers out of 160 confirmation question-panel outcomes. Abstentions count as incorrect. Both arms share R0 exactly.

| Round | Communication, current five | Self-revision, current five | Communication, accumulated | Self-revision, accumulated |
| --- | ---: | ---: | ---: | ---: |
| R0 | 13 | 13 | 13 | 13 |
| R1 | 26 | 21 | 25 | 21 |
| R2 | 29 | 23 | 25 | 24 |
| R3 | 26 | 26 | 26 | 27 |
| R4 | 22 | 26 | 23 | 30 |
| R5 | 22 | 27 | 24 | 32 |
| R6 | 27 | 29 | 25 | 33 |
| R7 | 25 | 30 | 27 | 36 |
| **R8** | **26 (16.25%)** | **28 (17.50%)** | **28 (17.50%)** | **39 (24.375%)** |

Communication's current-round point estimate peaks at R2, then fails to improve further by R8. Its R1, R3 and R8 totals are identical, although the individual questions need not be the same. Self-revision's current five improve more gradually, but are also nonmonotonic. The higher observed R2 or R7 point is not a newly selected primary stopping round.

Both arms improve over R0 in prespecified nominal secondary comparisons. Current-round R8 minus R0 is **+8.125 points [2.5, 14.375]** for communication and **+9.375 [3.125, 16.25]** for self-revision. This supports using some additional computation on this bank. Because both arms receive additional attempts and no independent-sampling arm was included here, it does not isolate a special benefit of peer information over simply trying again.

The average current-round accuracy over R1–R8 is communication **15.86%**, self-revision **16.41%**; the paired difference interval includes zero. Accumulated averages are **15.86%** and **18.91%**, also with an interval including zero.

## Does going beyond three rounds help?

The following extra depth contrasts are **posthoc exploratory**, computed from the fixed saved trajectories using the same whole-group draws. They do not change the primary endpoint or choose a new policy.

| R8 minus R3 accuracy | Difference, points | Nominal 95% interval |
| --- | ---: | ---: |
| Communication, current five | 0.00 | [−5.00, +4.375] |
| Self-revision, current five | +1.25 | [−3.75, +6.875] |
| Communication, accumulated | +1.25 | [−1.875, +5.00] |
| Self-revision, accumulated | **+7.50** | **[+3.125, +13.125]** |

Relative to R2, current-round R8 is communication −1.875 points [−7.5, +3.125] and self-revision +3.125 [−1.875, +8.75]. Accumulated self-revision gains +9.375 points [+3.75, +15.625] from R2 to R8. The observed late-round benefit therefore appears most clearly when earlier self-revision candidates are retained. These results provide no evidence that deeper debate rescues communication within the tested eight-round horizon, and no basis for conclusions about unlimited depth.

## How much does the voter change the comparison?

Both voters apply the same exact-value plurality rule; they differ in whether they count the current five candidates or all 45 candidates through R8. They were declared before generation and use the same calls.

At R8, current-round communication-minus-self is **−1.25 points [−6.875, +3.75]**. Accumulated communication-minus-self is **−6.875 [−13.75, 0]**. The original floating-point summary writes its latter upper endpoint as `−2.7755575615628914e−17`; an exact-Fraction reconstruction gives **zero**. That numerical residue is not evidence of strict negativity or a significant win.

Self-revision gains 11 correct outcomes by accumulation at R8, while communication gains two. The exploratory difference between their aggregation effects remains uncertain: the communication-minus-self contrast changes by **−5.625 points [−12.5, +1.25]**. A favorable within-arm accumulation contrast alone does not establish that the between-arm interaction is nonzero.

Accumulation preserves useful candidates even when the latest five disagree. It also repeatedly counts correlated wrong values. Consequently, these results concern complete policies combining information exposure and aggregation; they do not demonstrate that accumulated voting is universally optimal.

## Warm timing and resource trade-offs

These are confirmation costs at the R8 current-round endpoint, including shared initialization once per logical policy:

| Policy | Measured operational seconds per question | Returned tokens, both confirmation panels | Correct outcomes |
| --- | ---: | ---: | ---: |
| Communication | **40.451** | **8,207,034** | 26/160 |
| Self-revision | **36.395** | **4,099,530** | 28/160 |

At the same 45 calls per question/seed, communication uses approximately **twice the tokens** and **11% more measured operational time**. Peer prompts increase input work; time and tokens nevertheless remain different cost measures. Warm timing makes the contrast less extreme than token cost, and does not establish a late-round accuracy advantage for communication.

Early debate can still be a competitive operating point: communication R1 gives 26/160 in 8.582 seconds per question, compared with self-revision R3's same 26/160 in 16.619 seconds. Communication R2 gives 29/160 in 13.340 seconds. These are descriptive point comparisons; choosing those endpoints after observing confirmation would not create a new validated winner.

Across validation and confirmation, retained generation work totals **17,936,767 tokens** and **17,322.52 request seconds** (about 4.81 hours). Recorded request loading is **56.61 seconds**, about **0.33%**, versus the roughly 67% loading share in the earlier cold token-budget study. The warm procedure therefore changed the timing regime as intended. Six recorded preloads add 7.27 seconds; their loading subcomponent is unavailable. Reset maintenance is recorded separately in the recovery receipt.

Absolute physical resource totals remain incomplete because one aborted request lacks exact counters. That request belongs to **shared R0**. Under the declared shared-initialization accounting, its unknown positive cost is the same additive term in both logical policies and cancels their paired time and same-penalty utility differences. This permits interpreting relative contrasts under that accounting convention; it does not recover absolute costs or measure a parallel deployment's end-to-end latency.

## Validation-selected time policies

Validation selected 24 operational policies before confirmation, using the declared penalty grid. The fixed R8 primary is separate. The table shows selected rounds as implemented in the frozen lock:

| Penalty, accuracy points per second | Current: C round / S round | Accumulated: C round / S round |
| --- | --- | --- |
| 0 | 5 / 7* | 3 / 7 |
| 0.1 | 5 / 1 | 3 / 7 |
| 0.25 | 1 / 1 | 3 / 7 |
| 0.5 | 1 / 1 | 1 / 1 |
| 1 | 0 / 0 | 1 / 1 |
| 2 | 0 / 0 | 0 / 0 |

No communication-minus-self utility interval in this locked-policy grid strictly excludes zero in a scientifically meaningful direction. With moderate current-voter penalties 0.25 and 0.5, both select R1 and communication has a small uncertain observed accuracy/utility lead. With strong penalties, both stop at R0. The selected-policy comparisons therefore do not establish that communication is preferable once time is penalized.

**Implementation discrepancy at the starred zero-penalty cell:** self-revision current-round validation R1, R4, R6 and R7 all have exactly **17/80** correct outcomes. Floating-point family averaging represents some as `0.2125` and others as `0.21250000000000002`, causing the frozen selector to choose R7 instead of applying its declared fewer-round tie rule. The declared exact tie rule would choose R1. The locked R7 achieves 30/160 confirmation outcomes; the posthoc exact-tie illustration at R1 achieves 21/160. This materially affects that one secondary operating-policy comparison.

The original selection file, sources, raw data and reports are preserved unchanged. The [separate posthoc audit](../analysis/long_horizon_results/audit.json) records the discrepancy and exact-tie illustration. Neither is substituted for the locked result or primary. A future selector should compare exact accuracy counts for zero-penalty ties, with an explicit numerical policy for cost-valued ties. This issue does not affect generation depth, candidate scoring, fixed R8 comparisons or the other zero-penalty selections.

## What the model is doing

On confirmation, 11,958 of 13,600 replies (**87.93%**) are mechanically eligible: 1,777 correct and 10,181 wrong. The remaining failures comprise 1,010 calculator/expression failures, 598 probability-range failures and 34 invalid JSON replies. Executable mathematical errors remain the main limitation. Exact arithmetic verifies what the expression computes; it does not prove that the expression represents the problem or matches its explanation.

Communication also answers more often: at R8/current voting it answers **136/160** cases, with **110 wrong answers** and 24 abstentions. Self-revision answers **46/160**, with **18 wrong answers** and 114 abstentions. The primary counts abstentions as incorrect, so answered-only accuracy does not replace it. Debate's higher coverage often reflects agreement on incorrect candidates.

Examples selected after the experiment illustrate mechanisms, not population annotation rates:

- Panel 2 `long-v1-algebra-02-01`, correct value 58: communication's five R1 replies are all correct, but its R8 majority is wrong. Call 17254 explains the correct identity yielding 58 and then submits an expression yielding 51/2. Self-revision's five R8 replies are all correct. This shows an explanation/expression mismatch and deterioration; it does not prove peer copying caused the change.
- Panel 1 `long-v1-algebra-02-02`, correct value 97: communication unanimously selects 468 in every R1–R8, using a false identity. Self-revision's final five tie, but its accumulated pool selects 97 with eight votes. Repeated debate did not correct this shared mistake.
- Panel 1 `long-v1-reasoning-03-01`, correct value 57/25: communication eventually has no eligible current candidates, repeatedly emitting unsupported powers. Self-revision's final five tie, but accumulated correct candidates win with ten votes.

Results are strongly family-dependent. At R8/current voting, communication's correct counts by reasoning/evidence/algebra/units are **1/0/12/13**, and self-revision's **0/0/18/10**, each family out of forty outcomes. Accumulated counts are **1/0/16/11** and **1/0/25/13**. Neither arm solves an evidence-family collective outcome. Strict-dependency subgroup contrasts remain uncertain. The bank's low initial accuracy and near-failure on probability families limit broad conclusions about other tasks or stronger models.

## Project conclusion and next steps

This study directly addresses the previously missing longer, equal-round comparison while keeping the model and scoring fixed. **Some extra computation helps both arms relative to initialization; eight-round debate does not demonstrate superiority over eight-round self-revision.** Communication can improve answers quickly in early rounds and provide greater coverage. Its disadvantages are longer prompts, higher measured work, agreement on wrong candidates and limited additional benefit after early rounds. Self-revision's strongest late gains occur with candidate accumulation, suggesting that preserving earlier useful work matters.

These findings complement the earlier equal-token study, where self-revision and independent sampling tied numerically above communication. They are different resource comparisons and different question banks; raw accuracy levels should not be pooled across them. The original full study's selected R0 result also remains intact.

The next priority is to write up these three views together: equal rounds, equal tokens, and validation-selected time trade-offs. Do not extend beyond R8 merely to seek a winner. If further inference is justified, use one unchanged-design replication on a stronger model or a fresh cohort to test the severe probability-task limitation. Fix the numerical tie rule in a separately versioned future selector before any new policy-selection study. Mechanism or voter changes require their own declared development and confirmation roles.

Source evidence: [frozen study procedure](LONG_HORIZON_STUDY.md), [archived completed summary](../archive/2026-11-23-long-horizon-results-v1/results/long-horizon-study/windows-v1/summary.json), [all-round comparisons](../archive/2026-11-23-long-horizon-results-v1/results/long-horizon-study/windows-v1/comparisons.csv), [question-level outcomes](../archive/2026-11-23-long-horizon-results-v1/results/long-horizon-study/windows-v1/per_question.csv), [posthoc exact-arithmetic audit](../analysis/long_horizon_results/audit.json), and [recovery details](LONG_HORIZON_REPEAT_RECOVERY.md).
