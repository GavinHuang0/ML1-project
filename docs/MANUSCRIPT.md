# When Is Peer Communication Worth Its Cost? A Three-Arm Study of Round Depth, Voting, and Resources

December 2026

## Abstract

We ask whether peer access improves collective numerical accuracy and how many communication rounds justify their cost. The main **Fixed-Depth Strategy Comparison** tests communication, private self-revision and independent sampling on 192 questions across three fixed seed panels, with eight rounds or batches and 72,000 scheduled candidate slots. At the prespecified round-eight endpoint, the final five communication candidates solved 70/576 outcomes and private revision solved 63/576, a difference of +1.22 percentage points (paired 95% interval \[-1.74, +3.99\]). Accumulated voting favored private revision in the observed data, with 112/576 correct outcomes versus 97/576 for independent sampling and 90/576 for communication. All five adjusted secondary intervals include zero. Communication used twice the tokens and 9% more measured warm time than private revision. Exploratory optimization of these same trajectories shows how the preferred strategy and round depend on the voter and resource penalty. A separate **Held-Out Stopping-Policy Evaluation** assesses a round chosen on validation under a fixed penalty. It selected round zero and solved 12/40 test questions using shared initialization, before any peer exchange.

## Introduction

Peer debate can improve reasoning and factuality in language models ([Du et al. 2024](#ref-du2024debate)). A comparison against one initial answer bundles peer access with more samples, opportunities to revise and a different aggregation policy. Independent sampling with answer aggregation can itself improve reasoning benchmarks ([Wang et al. 2023](#ref-wang2023consistency)). Broader comparisons find that debate performance depends on protocol configuration ([Smit et al. 2024](#ref-smit2024mad)). The resources spent on communication could also buy more private or independent attempts.

**Objective 1** is to identify which communication depth is worth its cost under a specified penalty. **Objective 2** is to test whether peer access adds collective accuracy beyond private revision and fresh sampling, and to use the observed voting and resource patterns to explain the trade-off.

The **Fixed-Depth Strategy Comparison** provides the paper’s main evidence. It prespecifies the round-eight accuracy contrast, holds candidate opportunities and voting rules constant across strategies, and uses independent sampling to measure what fresh attempts can deliver under the same schedule. An exploratory analysis of these trajectories addresses Objective 1 by varying the voter, the resource penalty and the set of eligible strategies.

The **Held-Out Stopping-Policy Evaluation** supplies complementary evidence for Objective 1. It chooses a communication round on validation under one preset resource preference and measures its accuracy on separate test questions. This procedure can stop at shared initialization, as it did here, so its endpoint measures performance before agents exchange answers. The **Matched-Token Comparison** provides a separate budget check in which the common token allowance buys different numbers of attempts across strategies.

## Related work

Choi et al. separate initial ensembling from debate and find that initial voting accounts for much of the improvement in their evaluated settings ([Choi, Zhu, and Li 2025](#ref-choi2025debate)). Their theoretical analysis assumes specified belief-update dynamics. Li et al. show that sparse communication can reduce input-token costs while matching or improving selected fully connected configurations ([Li et al. 2024](#ref-li2024sparse)). The evidence motivates stating both the aggregation baseline and the topology. We evaluate five sampled trajectories with access to all four peers in the communication condition.

Huang et al. document difficulties with intrinsic self-correction without external feedback ([Huang et al. 2024](#ref-huang2024selfcorrect)). Hao et al. compare private self-reflection, peer stances and full peer reasoning from matched initial answers ([Hao et al. 2026](#ref-hao2026flips)). They report that revisions also occur without peer exposure and that improved individual accuracy can leave group voting unchanged. We extend the comparison to eight updates with exact numerical scoring, matched fresh sampling and warm resource measurements.

Becker et al. identify problem drift in extended debate ([Becker et al. 2026](#ref-becker2026stay)). Hu et al. distinguish harmful and beneficial changes after debate ([Hu, Shen, and Lakshmipathi 2026](#ref-hu2026flip)), and Ha and Mitchell use controlled peer configurations and graded distance to study revisions on grid problems ([Ha and Mitchell 2026](#ref-ha2026beyond)). In our numerical setting, saved transitions and agreement counts provide behavioral evidence. Identifying a specific copying or influence mechanism would require a controlled intervention on the peer messages.

Free-MAD combines prompts intended to reduce conformity with trajectory-based selection ([Cui et al. 2026](#ref-cui2026free)). Zhu et al. study diversity-aware initialization and confidence-modulated updates, with additional training for confidence components ([Zhu et al. 2026](#ref-zhu2026demystifying)). Our study varies peer access and applies two simple voters to the same generations, separating aggregation from prompt construction and training.

## Methods

The Fixed-Depth Strategy Comparison uses the protocol below. The Held-Out Stopping-Policy Evaluation uses a separate development, validation and test design, described at the end of this section.

### Model, scorer and information conditions

We use the pinned Llama 3.2 3B artifact at temperature 0.7, with a 1,024-token output cap and a 16,384-token context. The model returns an explanation and an arithmetic expression in a strict JSON schema. A deterministic calculator executes supported operations as exact fractions. Invalid expressions, unsupported syntax and out-of-range probability values are ineligible. An eligible value is correct when it equals the private reference exactly. The mathematical quality of prose and its fidelity to the expression are separate from numerical scoring.

Each question and seed panel starts with the same five sampled responses at round zero (R0). At each later round or batch, all candidates receive the original question. **Communication (C)** sees its own and all four peers’ preceding branch responses. **Private self-revision (S)** sees only its own previous response. Both receive the same generic revision instruction. **Independent sampling (I)** receives the initial instruction and original question on every fresh attempt. Each forwarded response contains its explanation, expression, computed value and delivery status. Gold answers, correctness flags and voted decisions are excluded.

The calls execute serially, using complete preceding-round snapshots for synchronous information flow. Corresponding question, panel, round and agent positions share generation seeds across arms. Peer ordering uses separate seeds, and the arm-block order rotates. The schedule fixes five shared initial slots and eight blocks of five additional candidates per arm. This gives 125 physical slots per question-panel and 45 scheduled candidate positions per arm at R8.

### Cohort, voting and uncertainty

The Fixed-Depth Strategy Comparison uses 192 authored questions in 96 groups across urn reasoning, sensor evidence, algebra and units/rates, with 24 groups per family and two numerical variants per group. Three fixed seed panels give 576 question-panel outcomes. Independent reference and calculator-witness checks agreed on all 192 tasks. The bank contains 31 distinct-dependency groups and 65 close-transfer groups relative to the earlier repository banks. The sample-size plan targeted an approximate five-percentage-point interval half-width at a group standard deviation of 0.25, with about 50% power for a true five-point effect under that planning scenario.

Both voters select the unique most frequent eligible exact value. Ties and empty eligible sets produce abstention, which counts as incorrect. **Current-round voting** uses the current five candidates. **Accumulated voting** includes shared R0 and every branch candidate through the current round, counting each eligible occurrence. Both voters use the same replies. Family-balanced accuracy equals the correct fraction out of 576 on this balanced bank.

The single prespecified primary contrast is C minus S with current voting at R8. The five other R8 contrasts constitute a separate family with Bonferroni-adjusted 99% intervals. Round gains and depth and voter interactions use descriptive nominal 95% intervals. Intervals use 10,000 paired family-stratified bootstrap draws of whole template groups, with both variants and all three fixed panels carried together. They describe uncertainty conditional on those seed panels.

### Resource measurements and completion

The Fixed-Depth Strategy Comparison uses Ollama 0.40.19 on a Windows RTX 4070 SUPER system. Empty preloads precede recorded warm sessions, and the model stays resident under a 30-minute setting. Warm operational time sums prompt construction, returned requests including any residual loading, local evaluation and the selected voter’s work. Preloads, recovery maintenance, audits, journaling and pauses fall outside this timing scope. Time represents serial service work on the study hardware. Logical costs include the common R0 once per policy. Physical totals count R0 once across the three branches.

The offline audit verified 72,000 resolved slots, 71,999 replies and 14 preloads. After a persistent repetition-limit error, an operational amendment allowed an exhausted request to occupy its scheduled slot as an ineligible candidate following one clean same-seed retry. The scorer processed returned replies under the original rules. The only exhausted slot was in I at R2. Holding all other saved replies fixed, any single eligible vote at that slot leaves the affected accumulated R8 winner unchanged (five votes versus three for the runner-up). Current R8 excludes the slot. Eight unreturned historical requests, all in I, lack exact usage and client-time measurements. Cost comparisons involving I use measured returned work.

### Exploratory strategy and depth optimization

We use the saved trajectories from the Fixed-Depth Strategy Comparison to evaluate a family of cost preferences. For each voter separately, we solve

``` math

(a^*,R^*)\in\arg\min_{a\in\{C,S,I\},\,R\in\{0,\dots,8\}}
\left[L_a(R)+\delta\left(\omega\widetilde C_{T,a}(R)
+(1-\omega)\widetilde C_{W,a}(R)\right)\right].
```

Here $`L_a(R)=1-A_a(R)`$ for family-balanced accuracy $`A_a(R)`$. $`\delta\geq0`$ is the cost penalty in fractional accuracy units and $`\omega\in[0,1]`$ weights tokens relative to warm operational time. For resource $`k\in\{T,W\}`$, $`\widetilde C_{k,a}(R)=[\overline C_{k,a}(R)-\overline C_k(0)]/\overline C_k(0)`$, where each bar denotes a mean per question-panel. Shared R0 therefore has zero incremental penalty. Its reference costs are about 1,766 tokens and 4.093 seconds.

For fixed $`\omega`$, we find the lower envelope of the objective lines over $`\delta`$ and retain exact ties. We evaluate five token weights with two choice sets, communication-only depth and joint strategy and depth. This is **exploratory optimization on the observed confirmation trajectories**. The selected policies and switch points remain in-sample, and affected I policies use the available returned-work costs.

### Held-Out Stopping-Policy Evaluation

This evaluation used 20 development, 40 validation and 40 test questions with five agents and current-round plurality. Development communication R1 supplied the normalization references for tokens and summed request time. Validation selected a single communication round $`R\in\{0,\ldots,3\}`$ by minimizing family-balanced error plus a penalty on cumulative additional revision cost. The penalty was fixed at $`\delta=0.02`$ with equal resource weights, and exact ties favored fewer rounds. The round was locked before testing and applied to both communication and private revision. This evaluation’s development-R1 references and request-time scope give $`\delta=0.02`$ a different cost interpretation from the same number in the exploratory analysis.

## Results

### Fixed-Depth Strategy Comparison (Objective 2)

Communication solved 70/576 outcomes at the primary current-round R8 endpoint, compared with 63/576 for private revision. The paired difference is **+1.22 percentage points (95% interval \[-1.74, +3.99\])**. The interval leaves the direction uncertain. On a separate bank, the two-arm fixed-depth study estimated a corresponding contrast of -1.25 points \[-6.875, +3.75\] across 160 question-panel outcomes.

| Strategy              |      Current R8 |   Accumulated R8 |
|:----------------------|----------------:|-----------------:|
| Communication         | 70/576 (12.15%) |  90/576 (15.63%) |
| Private self-revision | 63/576 (10.94%) | 112/576 (19.44%) |
| Independent sampling  |  47/576 (8.16%) |  97/576 (16.84%) |

Balanced collective accuracy at R8. Wrong answers and abstentions both count as incorrect.

The observed C-S difference reverses with accumulated voting to -3.82 points. Its nominal 95% interval is \[-6.94, -0.69\], and the adjusted 99% interval is \[-7.81, +0.35\]. The current C-I contrast is +3.99 points, with an adjusted interval of \[-0.52, +8.68\]. All five adjusted secondary intervals include zero. The descriptive change in C-S when switching to accumulation is -5.03 points, with nominal 95% interval \[-8.16, -1.91\]. This interaction compares two voting rules applied to identical generations.

![Collective accuracy across eight rounds or fresh sampling batches under both voters. Shared R0 accuracy is 7.12%. Rates use the same 576 question-panel outcomes.](../analysis/three_arm_results/figures/round_curves.png)

**Figure 1.** Collective accuracy across eight rounds or fresh sampling batches under both voters. Shared R0 accuracy is 7.12%. Rates use the same 576 question-panel outcomes.

Current communication reaches its observed peak at R5 (86/576) and falls to 70 at R8. All three nominal current-vote R8-minus-R3 intervals include zero. With accumulation, the late gain is +1.74 points \[-0.35, +4.17\] for C, +3.65 \[1.04, +6.42\] for S, and +2.26 \[0.35, +4.51\] for I. Direct between-arm contrasts of late gains remain uncertain. The independent arm’s pooled gain demonstrates that fresh sampling with aggregation can improve collective outcomes without revisions.

### Agreement and coverage help explain the optimization

![Correct decisions, wrong decisions and abstentions at R8. The left panel uses the final five candidates and the right panel uses the accumulated pool. Every bar partitions the same 576 question-panel outcomes.](../analysis/three_arm_results/figures/decision_composition.png)

**Figure 2.** Correct decisions, wrong decisions and abstentions at R8. The left panel uses the final five candidates and the right panel uses the accumulated pool. Every bar partitions the same 576 question-panel outcomes.

With current voting, C gives 489 decisions versus 148 for S and 170 for I. It produces 251 unanimous five-agent decisions, 198 of them wrong. S produces one unanimous decision and ties on 413 outcomes. C has more correct occurrences within the final-five candidate sets (358 versus 241 for S and 204 for I), but they appear in fewer question-panels (93 versus 145 and 117). In the full pools, at least one correct candidate appears in 171 question-panels for C, 243 for S and 277 for I. S converts its correct candidates into correct collective outcomes more often than I on this bank, even though I offers greater correct-candidate coverage.

Two selected saved cases illustrate the difference. On a removed-value mean problem, communication starts from a correct shared plurality and converges by R2 on 66, the value of an expression missing parentheses around a subtraction. Private revision and independent sampling both abstain with current R8, while their accumulated pools recover the correct value 10. On a congruence problem, two agents change from the correct answer 53 to the same wrong expression present in three of their peers’ previous outputs. These observations document when correct alternatives disappear or persist, with the causal source of a particular revision remaining uncertain.

### Resource costs at equal candidate count

| R8 strategy           | Mean measured tokens | Mean warm operational seconds |
|:----------------------|---------------------:|------------------------------:|
| Communication         |               50,880 |                         41.37 |
| Private self-revision |               25,322 |                         37.95 |
| Independent sampling  |               15,959 |                         36.87 |

Logical policy costs per question-panel, with shared R0 included once and current-round voting timing.

At equal candidate count, C uses 2.01 times S’s tokens and 1.09 times its warm time. The paired increases are 25,558 tokens \[24,457, 26,819\] and 3.42 seconds \[2.11, 4.87\]. Forwarding peer text accounts for most of the token overhead, while output volumes are similar. Cost preferences based on waiting time assign a smaller relative premium to communication than preferences based on token use.

### Exploratory strategy and depth optimization (Objective 1)

On the Fixed-Depth Strategy Comparison trajectories, the optimum depends on both the voter and the range of eligible strategies. At equal resource weights and $`\delta=0.02`$, the observed minimum within communication is **C at R1**, and the joint minimum is **S at R1**, under either voter. At $`\delta=0.05`$, shared R0 is preferred in all four balanced comparisons. Without a cost penalty, the joint point optimum is C at R5 with current voting and S at R8 with accumulated voting.

| Voter and choice set | Sequence of observed optima | Penalties at switches |
|:---|:---|:---|
| Current, C only | C5, C2, C1, R0 | 0.00298, 0.00443, 0.02035 |
| Current, joint | C5, C2, S1, R0 | 0.00298, 0.00319, 0.03374 |
| Accumulated, C only | C5, C2, C1, R0 | 0.00298, 0.00664, 0.02185 |
| Accumulated, joint | S8, S4, S1, I1, R0 | 0.00196, 0.01524, 0.03328, 0.03729 |

Exploratory optima as the penalty increases, at equal token and time weights. Labels combine the strategy with its round or batch. Exact ties are retained in the saved analysis.

![Observed minimizers across resource weights and penalties. Each strip fixes the token weight. The horizontal axis shows the penalty in accuracy percentage points per normalized cost unit. Colors and labels give the minimizing policy. Independent-sampling costs describe measured returned work.](../analysis/three_arm_results/figures/mixed_cost_optima.png)

**Figure 3.** Observed minimizers across resource weights and penalties. Each strip fixes the token weight. The horizontal axis shows the penalty in accuracy percentage points per normalized cost unit. Colors and labels give the minimizing policy. Independent-sampling costs describe measured returned work.

At $`\delta=0.02`$ with accumulated voting, valuing only time selects S at R1, while valuing only tokens selects I at R2 using the available costs. For every nonzero communication depth under accumulation, some private-revision depth attains equal or higher observed accuracy with strictly lower token and warm-time costs. Thus none of these communication policies minimizes the joint accumulated objective at positive penalties for any resource weight. This comparison uses observed C and S costs and holds even without I in the choice set.

### Held-Out Stopping-Policy Evaluation (supporting evidence for Objective 1)

Communication solved 13/40 validation questions at R0 and 14/40 at R3. Under the preset preference, the incremental cost penalty outweighed the 2.5-point accuracy gain. Validation selected **R0**, and the locked policy solved **12/40** on the held-out test. At R0 both arms use exactly the same five initial answers. The score therefore estimates the selected policy’s performance before any peer exchange. A sensitivity analysis on the validation data placed the switch from R3 to R0 near $`\delta=0.00819`$ under this evaluation’s equal weights and reference scales.

### Matched-Token Comparison

The Matched-Token Comparison used 80 questions in 40 groups and two fixed panels. After five shared initial responses, each arm generated five additional candidates. The common additional allowance was the maximum of 6,000 tokens and the three observed first-five token totals. Each arm retained and paid for its first complete crossing reply. At that accumulated endpoint, C solved 34/160 and S and I each solved 39/160. The primary S-C contrast was +3.125 points \[-1.25, +8.125\] and the gated S-I contrast was 0 \[-7.5, +7.5\]. Earlier development token-budget panels had favored S more strongly. The fresh results leave the relative accuracy uncertain.

![Resources used by the separate fresh matched-token confirmation, excluding shared R0 equally for each arm. Additional token spending is similar, while the number of additional calls and measured request time differ. The runtime unloaded the model between requests.](assets/manuscript/token_budget_resources.png)

**Figure 4.** Resources used by the separate fresh matched-token confirmation, excluding shared R0 equally for each arm. Additional token spending is similar, while the number of additional calls and measured request time differ. The runtime unloaded the model between requests.

The token allowance purchased 947 additional C requests, 1,842 S requests and 3,001 I requests. Cold request time was lowest for C in this comparison, where loading made up about two-thirds of measured request time. The Fixed-Depth Strategy Comparison measures the warm service cost of equal scheduled candidate counts.

## Discussion and limitations

The Fixed-Depth Strategy Comparison provides the common basis for interpreting peer access and the cost of continuing. Its exploratory optimization maps observed trade-offs across strategies and depths. Current voting can favor communication when cost carries a small penalty. Under accumulated voting, a private policy can match or exceed each communication depth at lower observed cost. Evaluating one of these choices out of sample would require locking the policy before seeing a separate test set, as in the Held-Out Stopping-Policy Evaluation.

The prespecified R8 result leaves the peer-access accuracy effect uncertain. Strong agreement and narrower correct-answer coverage coexist in communication, giving a behavioral explanation for the ranking shift when retaining earlier candidates. The independent control shows that additional computation can help through sampling and aggregation alone. Access to the full preceding peer snapshot also increases context length. Testing which peer information helps would require varying the contents of those messages.

Accuracy is low for this model and interface. The best observed aggregate rate is 19.44%, and sensor-evidence performance is near the floor. Algebra makes the largest contribution to the observed accumulated advantage of private revision. The 96 groups still share mathematical primitives, and the three fixed panels do not characterize all generation seeds. The study did not specify an equivalence margin. The bootstrap provides paired uncertainty under the declared grouping, and the optimization remains exploratory because it uses observed confirmation accuracy with preference-dependent normalization. Warm timing and the missing independent-request costs limit deployment and full resource comparisons.

## Conclusion

The Fixed-Depth Strategy Comparison leaves the accuracy effect of peer access uncertain at the prespecified round-eight endpoint. Communication produces substantially more agreement at higher token cost, and retaining prior candidates yields the best observed collective accuracy for private self-revision. The exploratory analysis identifies which strategies and rounds minimize the observed objective for different resource preferences. The Held-Out Stopping-Policy Evaluation establishes the performance of one policy under one fixed preference, which selected zero rounds.

## Data, code and supplementary material

The repository publishes the aggregate reports, the exploratory optimizer, figures, completion audit, question bank and frozen protocols. Full canonical replay was performed in the study workspace, where the complete journals are held. The report and methods appendix document historical development decisions and the selected validation policies. Drafting and literature translation were AI-assisted. The updated manuscript uses completed results and saved-data calculations.

[Final project report](https://github.com/GavinHuang0/ML1-project/blob/524847e934146adf8ccfd19301dd0f7edcb45ceb/docs/PROJECT_REPORT.md) · [Audited aggregate results](https://github.com/GavinHuang0/ML1-project/blob/524847e934146adf8ccfd19301dd0f7edcb45ceb/analysis/three_arm_results/saved/summary.json) · [Three-arm question bank](https://github.com/GavinHuang0/ML1-project/blob/main/docs/THREE_ARM_QUESTIONS.md)

## References

<div id="refs" class="references csl-bib-body hanging-indent" entry-spacing="0">

<div id="ref-becker2026stay" class="csl-entry">

Becker, Jonas, Lars Benedikt Kaesberg, Andreas Stephan, Jan Philip Wahle, Terry Ruas, and Bela Gipp. 2026. “Stay Focused: Problem Drift in Multi-Agent Debate.” In *Findings of the Association for Computational Linguistics: EACL 2026*, edited by Vera Demberg, Kentaro Inui, and Lluís Marquez, 5068–5102. Rabat, Morocco: Association for Computational Linguistics. <https://doi.org/10.18653/v1/2026.findings-eacl.268>.

</div>

<div id="ref-choi2025debate" class="csl-entry">

Choi, Hyeong Kyu, Xiaojin Zhu, and Sharon Li. 2025. “Debate or Vote: Which Yields Better Decisions in Multi-Agent Large Language Models?” In *Advances in Neural Information Processing Systems*. Vol. 38. <https://doi.org/10.52202/085713-3405>.

</div>

<div id="ref-cui2026free" class="csl-entry">

Cui, Yu, Hang Fu, Haibin Zhang, Licheng Wang, and Cong Zuo. 2026. “Free-MAD: Consensus-Free Multi-Agent Debate.” In *Findings of the Association for Computational Linguistics: ACL 2026*, edited by Maria Liakata, Viviane P. Moreira, Jiajun Zhang, and David Jurgens, 31977–97. San Diego, California, United States: Association for Computational Linguistics. <https://doi.org/10.18653/v1/2026.findings-acl.1600>.

</div>

<div id="ref-du2024debate" class="csl-entry">

Du, Yilun, Shuang Li, Antonio Torralba, Joshua B. Tenenbaum, and Igor Mordatch. 2024. “Improving Factuality and Reasoning in Language Models Through Multiagent Debate.” In *Proceedings of the 41st International Conference on Machine Learning*, 235:11733–63. Proceedings of Machine Learning Research. PMLR. <https://proceedings.mlr.press/v235/du24e.html>.

</div>

<div id="ref-ha2026beyond" class="csl-entry">

Ha, Seungwoong, and Melanie Mitchell. 2026. “Beyond Correctness: Distance-Based Social Dynamics of Multi-Agent Debate.” In *Proceedings of the 43rd International Conference on Machine Learning*, edited by Tong Zhang, Miroslav Dudik, Martin Jaggi, Alekh Agarwal, Sharon Li, Dale Schuurmans, Jerry Zhu, Felix Berkenkamp, Hanze Dong, and Alberto Bietti, 306:39080–107. Proceedings of Machine Learning Research. PMLR. <https://proceedings.mlr.press/v306/ha26a.html>.

</div>

<div id="ref-hao2026flips" class="csl-entry">

Hao, Xiqi, Zengqing Wu, Yu-Xuan Qiu, Chuan Xiao, Ruiqi Xu, Shuyuan Zheng, and Jianbin Qin. 2026. “Not All Flips Are Conformity: Decomposing Stance Convergence in Multi-Agent LLM Debate.” <https://doi.org/10.48550/arXiv.2606.00820>.

</div>

<div id="ref-hu2026flip" class="csl-entry">

Hu, Julia, Alfred Shen, and Kumar Lakshmipathi. 2026. “The Flip-Test: A Behavioral Diagnostic for Multi-Agent Debate Failures.” In *Proceedings of the Seventh Workshop on Insights from Negative Results in NLP*, edited by João Sedoc, Raphael Shu, Aleksandr Drozd, Arjun Akula, Anna Rogers, Salvatore Giorgi, and Adrian Benton, 70–75. Budapest, Hungary: Association for Computational Linguistics. <https://doi.org/10.18653/2026.insights-1.8>.

</div>

<div id="ref-huang2024selfcorrect" class="csl-entry">

Huang, Jie, Xinyun Chen, Swaroop Mishra, Huaixiu Steven Zheng, Adams Wei Yu, Xinying Song, and Denny Zhou. 2024. “Large Language Models Cannot Self-Correct Reasoning Yet.” In *The Twelfth International Conference on Learning Representations*. <https://arxiv.org/abs/2310.01798>.

</div>

<div id="ref-li2024sparse" class="csl-entry">

Li, Yunxuan, Yibing Du, Jiageng Zhang, Le Hou, Peter Grabowski, Yeqing Li, and Eugene Ie. 2024. “Improving Multi-Agent Debate with Sparse Communication Topology.” In *Findings of the Association for Computational Linguistics: EMNLP 2024*, edited by Yaser Al-Onaizan, Mohit Bansal, and Yun-Nung Chen, 7281–94. Miami, Florida, USA: Association for Computational Linguistics. <https://doi.org/10.18653/v1/2024.findings-emnlp.427>.

</div>

<div id="ref-smit2024mad" class="csl-entry">

Smit, Andries Petrus, Nathan Grinsztajn, Paul Duckworth, Thomas D Barrett, and Arnu Pretorius. 2024. “Should We Be Going MAD? A Look at Multi-Agent Debate Strategies for LLMs.” In *Proceedings of the 41st International Conference on Machine Learning*, edited by Ruslan Salakhutdinov, Zico Kolter, Katherine Heller, Adrian Weller, Nuria Oliver, Jonathan Scarlett, and Felix Berkenkamp, 235:45883–905. Proceedings of Machine Learning Research. PMLR. <https://proceedings.mlr.press/v235/smit24a.html>.

</div>

<div id="ref-wang2023consistency" class="csl-entry">

Wang, Xuezhi, Jason Wei, Dale Schuurmans, Quoc Le, Ed Chi, Sharan Narang, Aakanksha Chowdhery, and Denny Zhou. 2023. “Self-Consistency Improves Chain of Thought Reasoning in Language Models.” In *The Eleventh International Conference on Learning Representations*. <https://arxiv.org/abs/2203.11171>.

</div>

<div id="ref-zhu2026demystifying" class="csl-entry">

Zhu, Xiaochen, Caiqi Zhang, Yizhou Chi, Tom Stafford, Nigel Collier, and Andreas Vlachos. 2026. “Demystifying Multi-Agent Debate: The Role of Confidence and Diversity.” In *Findings of the Association for Computational Linguistics: ACL 2026*, edited by Maria Liakata, Viviane P. Moreira, Jiajun Zhang, and David Jurgens, 33909–30. San Diego, California, United States: Association for Computational Linguistics. <https://doi.org/10.18653/v1/2026.findings-acl.1694>.

</div>

</div>
