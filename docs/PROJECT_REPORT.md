# How Many Communication Rounds Are Worth Doing?

Final ML1 project report · December 2026

## Abstract

We ask how many rounds of peer communication are worth their cost, and whether peer access improves numerical accuracy beyond private self-revision or fresh independent sampling. The original study selected zero revision rounds under its prespecified penalty on validation and solved 12 of 40 held-out questions at that shared endpoint. The final three-arm study resolved 72,000 scheduled slots on 192 fresh questions across three seed panels. At the prespecified round-eight endpoint, the final five candidates solved 70 of 576 outcomes with communication and 63 with private self-revision, a difference of **+1.22 percentage points** with a **95% paired interval of −1.74 to +3.99**. Accumulating candidates reversed the observed ranking. Self-revision solved 112 outcomes, independent sampling 97, and communication 90. All five multiplicity-adjusted secondary intervals included zero. Communication generated much more unanimous agreement, including 198 unanimously wrong round-eight decisions. It used about twice the tokens and 9% more warm service time than self-revision. A new exploratory optimization of the saved trajectories shows how the preferred strategy and round vary with the voter and resource preference.

## 1. Research objectives

1. **Mathematical optimization.** Determine the communication depth that minimizes a penalized accuracy–cost objective. First report the original validation-selected operating point. Then extend the objective to choose jointly among communication, private self-revision and fresh independent sampling at any tested depth.
2. **Empirical investigation.** Test whether peer communication adds accuracy beyond the two controls, then use the round trajectories, voting behavior and resource measurements to explain the observed optimization results.

The objectives require different evidence. The optimization compares fixed policies under a stated resource preference. The peer-access test compares communication with private revision at a common, prespecified nonzero depth, where both arms can express their differences. Shared R0 contains no peer exchange. The matched-token experiments answer a separate allocation question by permitting the same allowance to buy different numbers of candidates. [Original design reconciliation](DESIGN_RECONCILIATION.md) · [Earlier experiments and methods](THREE_ARM_REPORT_EVIDENCE.md)

Multi-agent debate has improved reasoning on some tested benchmarks, while benchmarking against ensembling shows substantial dependence on the debate configuration. Independent sampling followed by answer aggregation has its own empirical basis. Matched peer-access experiments also show that revisions and agreement can occur without an accuracy gain. These observations motivate the two controls and separate analyses of agreement and correctness. [Du et al., 2024](https://proceedings.mlr.press/v235/du24e.html) · [Smit et al., 2024](https://proceedings.mlr.press/v235/smit24a.html) · [Wang et al., 2023](https://arxiv.org/abs/2203.11171) · [Hao et al., 2026](https://arxiv.org/abs/2606.00820v2) · [English literature review and source checks](literature/REFERENCE_VERIFICATION.md)

## 2. Final three-arm experimental design

The study uses a single pinned Llama 3.2 3B model artifact, sampled at temperature 0.7 with a 1,024-output-token cap and a 16,384-token context. The structured reply contains an explanation and an arithmetic expression. A deterministic calculator evaluates supported expressions exactly as rational numbers, with probability range checks where required. An eligible value is correct when it equals the private reference exactly. A wrong delivered collective answer and an abstention both count as incorrect. Prose correctness and expression fidelity are separate diagnostics.

Each question and seed panel begins with **the same five R0 responses** for all three arms. For eight subsequent blocks of five candidates, the model receives the following information.

| Strategy | Information available for each candidate |
| --- | --- |
| Communication (C) | Original question, own preceding response and all four preceding peer responses from the communication branch |
| Private self-revision (S) | Original question and own preceding response from the private branch |
| Fresh independent sampling (I) | Original question with the initial instruction, on every fresh attempt |

Responses forwarded to revision agents contain explanation, expression, computed exact value and delivery status. Gold answers, reference feedback and voted answers are excluded. The five updates in a block use the same complete preceding snapshot, even though requests execute serially. Corresponding agent, round and question positions have matched generation seeds across arms. For I, the round index denotes a fresh batch of five. Each question-panel has 5 shared slots plus 8 × 5 × 3 additional slots, for 125 physical slots and 45 scheduled candidates per arm through R8. [Frozen procedure and seeds](THREE_ARM_STUDY.md) · [Exact questions](THREE_ARM_QUESTIONS.md)

The bank has **192 questions in 96 groups**, with two numerical variants per group and 24 groups from each of urn reasoning, sensor evidence, algebra and units/rates. Each question appears in three fixed seed panels, giving **576 question-panel outcomes**. Independent reference and calculator-witness checks agreed on all 192 questions. Relative to earlier repository banks, 31 groups have distinct dependencies and 65 are close transfers. The sample-size plan targeted a roughly five-point 95% half-width at a group standard deviation of 0.25. At that variance, approximate two-sided power for a true five-point effect was 50%. The 96 groups reflect a precision and compute compromise. [Bank audit](../analysis/three_arm_design/bank_audit.json) · [Sample-size justification](../analysis/three_arm_design/size_plan.md)

Both voters use unique plurality among eligible exact values, with ties and empty eligible pools producing abstention. The **current-round voter** uses only the five candidates in the selected round. The **accumulated voter** uses the same saved responses from R0 through that round, counting each eligible occurrence. The only prespecified primary contrast is current-round **R8 C minus S**. Five additional R8 contrasts form a separate secondary family with nominal 99% intervals for the Bonferroni adjustment. Round, depth and voter interactions are prespecified descriptive comparisons with nominal 95% intervals. The 10,000 paired family-stratified bootstrap draws resample whole template groups, carrying both variants and all three panels together. Intervals condition on the three observed seed panels. [Original analysis plan](THREE_ARM_STUDY.md#both-voters-and-endpoint-roles)

All 72,000 slots resolved, with **71,999 returned replies**, one terminal operational failure and 14 empty preloads. A continuation amendment allowed a request that hit Ollama’s repetition limit twice, including one clean same-seed retry, to occupy its scheduled slot without a vote. The original mathematical scorer handled all returned replies. The completion audit verified the saved trajectories and report outputs. [Completion audit](../analysis/three_arm_completion/audit.json) · [Failure sensitivity](../analysis/three_arm_results/failure_sensitivity.json)

## 3. Objective 1 — Optimal depth under an accuracy–cost penalty

### 3.1 The original validation-selected result

The original five-agent full study evaluated R0–R3 using family-balanced loss and normalized **additional revision** resources. Development communication R1 supplied the reference token and request-time costs. The frozen preference gave tokens and time equal weight and used a cost penalty of 0.02. Validation chose **R0**. Communication had 13/40 correct at R0 and 14/40 at R3, a 2.5-point gain that was smaller than the added penalty. At equal cost weights, the observed validation switch occurs at a penalty of approximately 0.00819, with the shorter policy selected at the exact tie. The locked R0 policy solved **12/40** held-out questions. Its identical scores under both branch labels follow from shared initialization. [Original locked study](FULL_STUDY_RESULTS_V2.md) · [Validation sensitivity and Pareto analysis](FULL_STUDY_SUPPLEMENT_V1.md)

### 3.2 Joint strategy-and-round extension on the completed trajectories

We extend the original objective to choose a strategy and depth jointly. We solve the following problem for each voter on the completed trajectories.

$$
(a^*,R^*) \in \arg\min_{a\in\{C,S,I\},\;R\in\{0,\ldots,8\}}
\left[
L_a(R)+\delta\left(\omega\widetilde C_{T,a}(R)
+(1-\omega)\widetilde C_{W,a}(R)\right)
\right].
$$

Here $L_a(R)=1-\mathrm{accuracy}_a(R)$, $\delta\ge 0$ is the penalty in fractional accuracy units, and $\omega\in[0,1]$ is the token weight. $T$ counts input and output tokens. $W$ measures warm operational seconds. For either resource $k$, the normalized cost is the policy’s increment beyond shared R0 divided by the corresponding R0 cost:

$$
\widetilde C_{k,a}(R) =
\frac{\overline C_{k,a}(R)-\overline C_k(0)}{\overline C_k(0)} .
$$

The costs are means per question-panel, including shared R0 once per logical policy before subtraction. The reference is about 1,766 tokens and 4.093 warm seconds for either voter. This puts the two resources on dimensionless R0 scales. For example, with $\delta=0.02$, one full unit of the weighted cost offsets two percentage points of accuracy. The new analysis uses R0 references. The earlier calibration used development R1 costs. The same numerical penalty therefore expresses different absolute preferences in the two studies.

For a fixed voter and token weight, each arm–round policy is a line in $\delta$. The lowest line gives the observed optimum. We evaluate communication-only depth and joint strategy and depth, count R0 once in the joint problem, and retain all exact ties. The calculations use the completed confirmation outcomes and are **exploratory policy selection on observed data**. Changing the cost scales or the benchmark can change the preferences and the switch points. The saved objective values use measured returned work, with full independent-arm costs unavailable. [Reproducible optimization](../analysis/three_arm_results/optimize.py) · [Exact switches and ties](../analysis/three_arm_results/optimization.json)

At equal token and time weights, the following policies minimize the observed objective. Values in parentheses mark the approximate penalty at which the next policy starts to win. The rows describe positive-width intervals, with the exact tie sets in the analysis.

| Voter | Choice set | Policies as the penalty increases |
| --- | --- | --- |
| Current five | Communication only | C5 → (0.00298) C2 → (0.00443) C1 → (0.02035) R0 |
| Current five | All three strategies | C5 → (0.00298) C2 → (0.00319) S1 → (0.03374) R0 |
| Accumulated | Communication only | C5 → (0.00298) C2 → (0.00664) C1 → (0.02185) R0 |
| Accumulated | All three strategies | S8 → (0.00196) S4 → (0.01524) S1 → (0.03328) I1 → (0.03729) R0 |

At the illustrative balanced penalty of 0.02, **one communication round** minimizes the objective within communication, and **one private round** minimizes it across strategies, for either voter. At 0.05, shared R0 wins in all four balanced cases. If the penalty is 0.02 and only tokens are valued, the observed joint choice is S1 with current voting and I2 with accumulated voting. If only warm time is valued at the same penalty, S1 is the joint choice with either voter. Cases involving I are conditional on its measured returned-work costs.

![Observed minimizing strategy and round for five token weights and a range of cost penalties, with both voters and both choice sets](../analysis/three_arm_results/figures/mixed_cost_optima.png)

**Figure 1.** Each row fixes the token weight. Colors and labels identify the minimizing policy as the overall penalty increases. The horizontal axis shows $100\delta$, measured in accuracy percentage points per normalized cost unit. Narrow intervals and exact ties are recorded in the optimization data.

For accumulated voting, every nonzero communication round has a private-revision alternative with at least the same observed accuracy and strictly lower measured token and warm-time costs. For example, S3 already scores 91/576 versus C8’s 90/576 and uses about 10,720 tokens and 17.28 seconds compared with 50,880 tokens and 41.37 seconds. This rules out nonzero communication as an observed joint minimizer under accumulated voting for positive penalties at any token weight. The comparison uses C and S only, whose returned warm-policy request costs are observed within the defined scope. These are sample-level dominance comparisons and do not establish dominance on new questions.

## 4. Objective 2 — What peer access contributes

### 4.1 Accuracy at the fixed endpoint

| Strategy | R8 current five | R8 accumulated candidates |
| --- | ---: | ---: |
| Communication | 70/576 (12.15%) | 90/576 (15.63%) |
| Private self-revision | 63/576 (10.94%) | 112/576 (19.44%) |
| Independent sampling | 47/576 (8.16%) | 97/576 (16.84%) |

The primary C−S difference is **+1.22 points, 95% interval [−1.74, +3.99]**. The interval spans both directions. The earlier two-arm warm study estimated −1.25 points [−6.875, +3.75] at the same current R8 endpoint. The two studies both leave a small peer effect uncertain. Their point estimates come from different question banks, seed panels and runtime versions. [Completed three-arm estimates](../analysis/three_arm_results/inference_checks.json) · [Earlier two-arm warm study](LONG_HORIZON_RESULTS_V1.md)

The table gives all planned secondary differences in percentage points. The nominal intervals show the strength of the individual contrasts. The adjusted column is the appropriate reference for the five-comparison secondary family.

| R8 contrast | Voter | Difference | Nominal 95% interval | Adjusted 99% interval |
| --- | --- | ---: | ---: | ---: |
| C−I | Current | +3.99 | [+0.35, +7.64] | [−0.52, +8.68] |
| S−I | Current | +2.78 | [−1.74, +7.12] | [−3.13, +8.51] |
| C−S | Accumulated | −3.82 | [−6.94, −0.69] | [−7.81, +0.35] |
| C−I | Accumulated | −1.22 | [−5.38, +2.95] | [−6.60, +4.34] |
| S−I | Accumulated | +2.60 | [−1.56, +6.94] | [−2.95, +8.16] |

All adjusted intervals include zero. The descriptive change in the C−S difference when switching to accumulated voting is **−5.03 points [−8.16, −1.91]** at nominal 95%. This contrast isolates a change in aggregation on identical generations and helps explain why the point estimate favors a different strategy under each voter.

### 4.2 Round depth and independent sampling

![Correct collective accuracy through eight rounds for communication, private revision and independent sampling, shown separately for the two voters](../analysis/three_arm_results/figures/round_curves.png)

**Figure 2.** Shared R0 accuracy is 41/576 (7.12%). The curves use the fixed question-panel denominator and show observed performance at every tested depth.

Current-round communication peaked at R5 (86/576) and fell to 70 at R8. Current-round self-revision reached 68 at R1 and 63 at R8. For I, the latest five are fresh samples each time, and batch-to-batch fluctuations therefore provide a useful reference for interpreting the other curves. None of the current-round R8−R3 differences had a nominal interval excluding zero.

| R8 minus R3 | Current five, points [nominal 95% interval] | Accumulated, points [nominal 95% interval] |
| --- | ---: | ---: |
| Communication | −0.69 [−2.96, +1.56] | +1.74 [−0.35, +4.17] |
| Self-revision | +0.69 [−2.08, +3.47] | +3.65 [+1.04, +6.42] |
| Independent sampling | 0.00 [−1.91, +1.74] | +2.26 [+0.35, +4.51] |

The accumulated late gains are clearest for self-revision and independent sampling. Direct between-arm differences in the late gains still span zero. The independent control’s pooled improvement requires no earlier reasoning in its prompts. Repeated sampling and aggregation alone can improve the collective answer. This helps explain why preserving useful candidates can matter more than continuing an already converged conversation. [Round and interaction checks](../analysis/three_arm_results/inference_checks.json)

### 4.3 Agreement, coverage and saved cases

![Counts of correct decisions, wrong decisions and abstentions for all arms with both voters](../analysis/three_arm_results/figures/decision_composition.png)

**Figure 3.** At R8, communication has fewer abstentions and more wrong collective decisions under either voter.

With current voting, C delivers 489 collective decisions versus 148 for S and 170 for I. C has 251 unanimous five-candidate decisions, of which 198 are wrong. S has one unanimous decision and 413 tied pluralities. Most of the difference in delivered decisions appears as additional wrong answers. At R8, the final-five communication pool contains more correct candidate occurrences than the other arms (358 versus 241 for S and 204 for I), yet those correct values occur on only 93 question-panels, compared with 145 for S and 117 for I. Communication’s correct candidates are concentrated on fewer cases.

Across the accumulated pools, the number of question-panels containing at least one correct candidate is **171 for C, 243 for S and 277 for I**. The actual collective scores are 90, 112 and 97. Correct-answer coverage measures what the pool makes available. Plurality measures how often that correct value has enough support to win. Both help explain why private revision has the strongest observed pooled result and why simply finding a correct candidate more often does not guarantee the best voter output. [Saved-output diagnostics](../analysis/three_arm_results/inference_checks.json)

On a removed-value mean problem (panel 02, algebra-22-01), the correct removed mean is $(84-54)/3=10$. Shared R0 gave it three votes. By R2, communication had converged on 66 and repeated that value through R8. The expression `(12*7)-(9*6)/3` evaluates to 66 because the subtraction is outside the division. Even two explanations that gave the correct value emitted the wrong expression. The final self-revision and independent voters abstained, while their accumulated pools recovered 10 with 17 and 19 votes respectively. This case connects a concrete expression error, repeated agreement, and the value of retaining alternatives.

On a congruence problem (panel 03, algebra-02-02), two communication agents correctly returned 53 at R7 while three peers returned −46. In R8, both former correct agents emitted the exact wrong expression available from those peers, `25+7*4-11*9`, and the group was unanimously wrong. The trace establishes a switch after exposure and a repeated expression. The relative contributions of the peer text and other context remain unidentified. The examples were selected after examining the trajectories. [Case vote counts and call indices](../analysis/three_arm_results/case_checks.json)

### 4.4 Tokens, warm time and the budget boundary

| R8 policy | Mean measured tokens | Mean warm operational seconds |
| --- | ---: | ---: |
| Communication | 50,880 | 41.37 |
| Self-revision | 25,322 | 37.95 |
| Independent sampling | 15,959 | 36.87 |

Means are per question-panel with R0 included once and current-round voting timing. The two voters use the same generations. Communication costs **2.01 times the tokens** and **1.09 times the measured warm time** of self-revision. It adds 25,558 tokens [24,457, 26,819] and 3.42 seconds [2.11, 4.87] in paired R8 comparisons. Output volume is similar across the arms. The large token difference comes mainly from forwarding more prompt text.

Warm time sums prompt construction, returned requests, local evaluation and the selected voter’s work. The model is kept resident with a 30-minute setting and checked against its pinned digest. The recorded Ollama version is 0.40.19 with GPU driver 621.40. Residual loading inside a request is charged. Empty preloads, resets, verification, journaling and pauses are outside this timing measure. The result describes serial work on this machine. A parallel deployment would require a separate latency benchmark. Eight unreturned historical attempts, all in I, have unknown token and client-time costs. I comparisons and study-wide totals therefore use measured subsets. [Resource calculations](../analysis/three_arm_results/resource_checks.json) · [Environment](../config/three_arm_environment.json)

The fresh matched-token study asked what happens when each policy spends approximately the same budget. Its accumulated endpoint gave **34/160 for C and 39/160 each for S and I**, with uncertainty spanning zero for the planned contrasts. Under its unload-heavy runtime, policies making fewer calls sometimes used less serial request time. The present study matches candidate opportunities, holds the model warm, and measures a different resource trade-off. Together, the studies show why a small communication lead at equal candidate count cannot settle whether communication is worth the attempts it displaces under a fixed token budget. [Fresh matched-token results](FRESH_STRUCTURE_RESULTS_V1.md)

## 5. Limits and conclusions

The three-arm results apply to one small model, a strict expression interface, the tested prompts and topology, and the four benchmark families. The best observed accuracy is 19.44%. At accumulated R8, self-revision’s 22-outcome lead over communication includes a 31-outcome advantage on algebra offset by results in the other families. Sensor-evidence outcomes stay near the floor for every arm. Template families and close-transfer groups also differ in composition. Combined with the fixed seed panels, these differences limit generalization. The calculator verifies the submitted expression’s value, leaving prose-to-expression errors, wrong mathematical setups and server failures as distinct explanations for an incorrect collective outcome.

The one terminal failure is in independent R2. Current R8 excludes it, and the affected accumulated R8 answer has five votes against three for the runner-up. Adding any one eligible vote leaves the winner unchanged when the other replies are held fixed. Under that check, all R8 outcomes and contrasts are invariant. The result retains the operational amendment and eight unknown-cost attempts. [Failure sensitivity](../analysis/three_arm_results/failure_sensitivity.json)

The original optimization gives a defensible, held-out result for one frozen preference, **R0**. The new optimization gives a preference map within the eight-round horizon, with a cheaper private-revision alternative to each communication depth whenever earlier candidates retain their vote and cost has positive weight. The primary current-R8 comparison leaves a small accuracy effect uncertain. The strongest empirical distinction is the combination of more agreement under communication, broader coverage from the private and fresh-sampling alternatives, and a substantially higher token bill for forwarding peer reasoning. The matched-token and fixed-candidate studies each address a specific decision about how to spend additional computation.

## Reproduction and evidence index

The optimizer check and figure renderer run offline from the repository root. They read byte-identical copies of the completed aggregate results. Figure rendering requires Matplotlib. The full canonical replay ran in the original workspace, which retains the reply and scoring journals. [Published summary](../analysis/three_arm_results/saved/summary.json) · [Comparison table](../analysis/three_arm_results/saved/comparisons.csv) · [Completion audit](../analysis/three_arm_completion/audit.json)

```powershell
python -m analysis.three_arm_results.optimize --check
python -m analysis.three_arm_results.render_figures
```

The detailed experimental history includes the original calibration and validation lock, development and architecture screens, unadopted expression interventions, eight-round two-arm comparison, token-budget studies and scope of early stopping proposals. [Historical evidence and methods](THREE_ARM_REPORT_EVIDENCE.md) · [Previous full methodological report](https://github.com/GavinHuang0/ML1-project/blob/b465bc9388485da2a2c6796a11cc3eb40e861081/docs/PROJECT_REPORT.md) · [Experiment catalog](EXPERIMENT_CATALOG.md)
