# Peer Communication versus Private Self-Revision: Round Depth, Voting, and Cost in a Calculator-Assisted Language Model

30 November 2026

## Abstract

Multi-agent debate can improve language-model answers, but comparisons with a single response confound peer information with additional computation and answer aggregation. We evaluate whether peer access improves collective mathematical accuracy beyond matched private self-revision. Five sampled trajectories of a fixed `llama3.2:3b` model share identical initial candidates and then complete eight synchronous updates with either their own preceding answer or their own and four peers’ answers. A deterministic calculator evaluates submitted expressions exactly. On 80 confirmation questions in 40 structural groups and two fixed seed panels, the primary current-round R8 comparison yields 26/160 correct communication outcomes and 28/160 self-revision outcomes: a communication-minus-self-revision difference of -1.25 percentage points, with nominal 95% paired group-bootstrap interval \[-6.875, +3.75\]. Accumulated voting yields 28/160 versus 39/160, but its secondary difference interval includes zero at the boundary. Both policies improve over shared initialization; current-round late gains remain uncertain. Communication uses approximately twice the tokens and 11% more measured warm operational time at R8. A separate fresh-question confirmation under approximately matched token allowances yields 34/160 for communication and 39/160 each for self-revision and independent sampling, without an established accuracy winner. These results do not demonstrate added collective accuracy from peer exposure in this setting. They show why revision depth, candidate retention and resource allocation must be distinguished when evaluating debate, while leaving practical equivalence and broader model generalization unresolved.

## Introduction

Multiple language-model instances can propose solutions, examine one another’s answers and revise before producing a collective decision. Early work demonstrates that such debate can improve reasoning and factuality ([Du et al. 2024](#ref-du2024debate)). However, a comparison against one initial model response changes several factors simultaneously: the number of sampled candidates, opportunities to revise, access to peers and the final aggregation rule. A gain for the complete system does not identify which factor helped. Independent sampling with answer aggregation can itself improve performance ([Wang et al. 2023](#ref-wang2023consistency)), while broad evaluations find that debate does not consistently outperform simpler alternatives ([Smit et al. 2024](#ref-smit2024mad)).

Our central question is whether **access to peer solutions improves collective numerical accuracy beyond private revision by the same model**. A matched self-revision control is necessary because an agent can change its answer without seeing anyone else’s response. We further ask whether additional rounds help, whether earlier candidates should retain a vote, and whether any benefit justifies additional tokens or response time. These questions concern related but distinct operating conditions. Equal update depth does not imply equal token expenditure; a common token allowance need not permit equal numbers of attempts.

We study a calculator-assisted system in which the model constructs an arithmetic expression and a separate deterministic evaluator computes its exact rational value. This separates arithmetic execution from the model’s mathematical formulation, without claiming access to internal reasoning. Five sampled trajectories of the same fixed model begin from identical initial candidates. Communication then supplies each agent with its own and four peers’ preceding responses; private revision supplies only its own. All branches complete eight updates. Current-round and accumulated voters are evaluated on identical saved trajectories, enabling us to distinguish the latest candidates from the entire generated candidate pool.

The main evidence is the prospectively fixed current-round R8 endpoint of the final eight-round study. It does not demonstrate a communication advantage: the estimated difference is -1.25 percentage points, with an interval allowing advantages in either direction. Both policies improve from shared initialization, showing that improvement after extra computation and improvement attributable to peers are different claims. Accumulated voting benefits self-revision more numerically, but the direct between-arm aggregation interaction remains uncertain. Communication also consumes substantially more tokens.

A separate fresh-question study examines how to allocate approximately the same token allowance among communication, private revision and fresh independent sampling. This provides a resource-boundary test rather than an interchangeable replication of the equal-depth experiment. Its point estimates favor the alternatives, but the declared superiority gate fails. We retain each study’s original primary, avoid pooling different banks, and place the earlier development and stopping-policy experiments in a reproducibility supplement.

Our contribution is a controlled empirical case study of peer exposure, not a new debate algorithm or a universal verdict on debate. It combines a long revision horizon, two aggregation horizons, exact numerical scoring and explicit token/time accounting. The resulting evidence clarifies which benefits are identified by the controls and which remain unresolved.

## Related work

### Debate, ensembling and topology

Du et al. demonstrate gains from multiple model instances exchanging proposed answers and reasoning ([Du et al. 2024](#ref-du2024debate)). Self-consistency instead samples multiple reasoning paths and aggregates their answers without peer interaction ([Wang et al. 2023](#ref-wang2023consistency)). Smit et al. compare several debate and non-debate systems, finding substantial sensitivity to configuration and no consistently dominant debate strategy ([Smit et al. 2024](#ref-smit2024mad)). These studies motivate controls that distinguish information exchange from generating and selecting more candidates.

Choi et al. explicitly separate initial ensembling from subsequent debate and find that voting accounts for much of the improvement in their evaluated settings ([Choi, Zhu, and Li 2025](#ref-choi2025debate)). Their martingale analysis concerns a specified probabilistic belief-update model and assumptions; it is not a proof that every real language-model debate protocol is ineffective. Our experiment measures delivered decisions without assuming those update dynamics. Li et al. show that sparse communication can reduce input-token costs while matching or improving selected fully connected configurations ([Li et al. 2024](#ref-li2024sparse)). Topology therefore defines a treatment, rather than a neutral implementation detail. Our principal study uses five agents with all four peers and makes no claim that this topology is optimal.

### Private revision, stance changes and problem drift

Huang et al. report difficulties with intrinsic reasoning self-correction in the absence of external feedback ([Huang et al. 2024](#ref-huang2024selfcorrect)). Private revision is consequently an empirical control, not an assumed superior method. Most directly related, Hao et al. compare self-reflection, peer stances and full peer reasoning from matched initial responses in an arXiv preprint. They find that answer changes occur without peers and that additional individual improvements need not yield better collective voting ([Hao et al. 2026](#ref-hao2026flips)). Our study complements this comparison with an eight-update, calculator-assisted scaffold and explicit candidate-retention and warm-cost analyses.

Becker et al. study deterioration over extended debate and identify problem drift, while Hu et al. distinguish harmful and beneficial answer changes ([Becker et al. 2026](#ref-becker2026stay); [Hu, Shen, and Lakshmipathi 2026](#ref-hu2026flip)). These findings motivate examining complete trajectories rather than only the final mean accuracy. A changed answer, a match to a peer value or a correct-to-wrong transition does not by itself identify conformity or copying. We accordingly treat selected saved cases as illustrations, without attributing a causal mechanism to particular messages.

Ha and Mitchell use ConceptARC grid tasks and controlled peer answers to study changes in distance to a correct solution, including changes that binary accuracy misses ([Ha and Mitchell 2026](#ref-ha2026beyond)). Our exact-answer outcome addresses delivered numerical correctness rather than such graded progress. Distance measures could be supplementary diagnostics, but would require task-specific normalization and should not replace the frozen scoring rule.

### Aggregation and modified debate policies

Free-MAD combines anti-conformity prompting with trajectory-based candidate scoring ([Cui et al. 2026](#ref-cui2026free)). Zhu et al. examine diversity-aware initialization and confidence-modulated debate, with confidence-learning components that include additional training ([Zhu et al. 2026](#ref-zhu2026demystifying)). These approaches show that interaction, initialization, learning and selection are distinct design choices. We do not implement their scoring rules or training procedures. Our accumulated voter is a simpler multiset plurality over all saved candidates, evaluated alongside current-round plurality without changing model generation.

## Methods

### Model, calculator and output protocol

The final studies use `llama3.2:3b` at the same selected model digest, temperature 0.7, output cap 1,024 tokens and context setting 16,384. There is no fine-tuning or weight update. An agent is a separately indexed sampled trajectory, not an independently trained expert. The selected system instruction requests a brief explanation and an unevaluated arithmetic expression in a strict two-field JSON object.

The calculator supports integer and decimal literals, parentheses, addition, subtraction, multiplication, division and unary signs, using exact fractions. Powers, names, functions, scientific notation, division by zero and expressions exceeding frozen resource limits are rejected. A delivered candidate is eligible only if its fields and expression are valid; genuine probability tasks also require a value in \[0,1\]. Expectation and count tasks can exceed one. Eligible values are correct only on exact equality with the private reference. No reference, correctness flag or corrective mathematical feedback is shown to an agent.

The system reduces ambiguity about arithmetic execution, but an executable wrong expression can reflect conceptual error, transcription, unit conversion or a mismatch with correct prose. Conversely, a correct value does not establish explanation fidelity. Output-cap invalid-JSON replies admitted under the frozen narrow rule remain charged and ineligible; arbitrary schema or context failures halt the run rather than trigger mathematical repair. Complete prompts, calculator bounds, admission rules and model identity are retained in the [supplement](https://github.com/GavinHuang0/ML1-project/blob/2928f826c82d196d7c607db8cc7875d72006f547/docs/PROJECT_REPORT.md).

### Main study: matched information conditions through eight updates

For every question and seed panel, five initial R0 candidates are sampled once and shared exactly between the two branches. At update $`r`$, agent $`i`$ always receives the original question. Communication also receives its own and the other four agents’ completed round-$`r-1`$ responses from the communication branch. Self-revision receives only its own round-$`r-1`$ response from the self-revision branch. Forwarded fields are explanation, expression, computed fraction and delivery status.

The generic reconsideration instruction is identical between arms. It does not assign opposing roles, require a specific objection or appoint a judge. Only the immediately preceding complete snapshot is included; accumulated voting does not expand prompt history. Branches never exchange responses. Calls execute serially, but all prompts for a round depend on the completed preceding round, so the information schedule is synchronous. Corresponding arm/round/agent positions share generation seeds, peer order has separate seeded routing, and the initial arm order alternates across rounds.

Every branch completes R1-R8 regardless of accuracy, agreement or expenditure. Each question-panel therefore contains five shared initial responses plus forty communication and forty self-revision responses: 85 physical response slots. Each logical branch has 45 candidates through R8. Equal candidate counts and update depth do not match tokens or runtime. The treatment adds the full peer snapshot and its longer context; it does not isolate useful semantic content from all consequences of that exposure.

### Cohorts and inferential unit

The main study uses four authored task families: urn reasoning, sensor evidence, algebra and units/rates. Forty inspected validation questions in twenty structural groups, evaluated under two seed panels, support operational-policy selection. Confirmation uses eighty newly authored questions in forty groups, ten groups per family and two numerical variants per group, under two fixed seed panels. Both validation panels and their selection lock were completed before confirmation generation.

The main study retains 6,800 validation and 13,600 confirmation responses, or 20,400 in total. Confirmation novelty was audited before inference: 26 groups were labeled distinct-dependency and fourteen close-transfer relative to earlier repository templates. All forty groups remain in the primary. References and prompt assumptions were independently reconstructed before inference. Novelty is repository-relative, not a claim about the model’s pretraining exposure.

The 160 confirmation outcomes are eighty questions evaluated under two panels, not 160 independent mathematical structures. Family-balanced accuracy equally averages accuracy across the four families. On this balanced bank it equals correct outcomes divided by 160. All outcomes, including abstentions, contribute to the denominator.

### Voting, endpoints and uncertainty

Eligible answers are canonicalized to exact rational values. The voter selects the unique value with the largest count; a tied maximum or no eligible candidate produces abstention. This is plurality, not a requirement for a strict majority. Current-round voting uses the five responses in the indicated round. Accumulated voting uses the five shared initial candidates and every own-branch response through that round. Every occurrence contributes a vote, including repeated values from one trajectory; there is no deduplication, reference filtering or hindsight selection.

Let $`A_{a,v,r}`$ denote family-balanced collective accuracy for arm $`a`$, voter $`v`$ and round $`r`$. The main study’s fixed primary is

``` math
\Delta_{\mathrm{current},8}=A_{C,\mathrm{current},8}-A_{S,\mathrm{current},8}.
```

Accumulated voting, round trajectories, mean R1-R8 accuracy and locked operational policies are secondary. The R8-minus-R3, selected additional depth contrasts and direct arm-by-voter interaction reported below are explicitly posthoc exploratory analyses. Presentation of this study as the manuscript’s main evidence does not alter the historical primaries of earlier studies.

Nominal 95% percentile intervals use 2,000 paired, family-stratified bootstrap draws of whole template groups, seed 20261123. Both variants, both fixed panels, arms, rounds and voters stay together within a sampled group. These intervals condition on the two observed panels and are not simultaneous over all secondary endpoints. They do not estimate variation over a broad population of seed panels. We report an exact-arithmetic reconstruction of the accumulated-R8 endpoint, whose original floating-point upper bound contained a negligible negative residue.

### Complementary fresh token-budget confirmation

A separate eighty-question bank in forty groups, with two variants and two seed panels, evaluates communication, self-revision and fresh independent sampling under a common additional token-allocation rule. It uses the same selected model, exact scorer, output interface and Ollama 0.40.17, but permits different candidate counts and revision depths. No previous model responses are imported.

After five shared initial candidates, each arm produces five additional replies. The common allowance for that question is $`B_q=\max(6000,T_{C,5},T_{S,5},T_{I,5})`$, where each $`T`$ is returned additional input-plus-output tokens for the first five replies. An arm dispatches another request while its cumulative spending is below $`B_q`$, retains and charges the complete first crossing reply, then stops. Allowance selection uses costs, not correctness or agreement. Partial panels can contribute to accumulated voting, while subsequent revision prompts use the preceding complete snapshot. An eighty-new-call guard per arm aborts an incomplete run rather than create a valid underspent endpoint.

Independent sampling always receives only the original question and initial system instruction. It sees no previous answers or calculator results. Its batches index additional samples, not iterative reasoning rounds. The primary accumulated pool contains shared R0 and every delivered own-arm reply, including the crossing reply. The declared closeness diagnostic requires each panel’s largest-to-smallest aggregate additional spending ratio minus one to be at most 10%; it establishes approximate spending, not exact matching or equal time.

This study’s original primary is self-revision minus communication. Self-revision minus independent sampling is a gated key secondary: superiority over both alternatives requires strictly positive nominal intervals and complete within-tolerance cost accounting. Group-bootstrap draws retain variants and panels together. This separate bank is not pooled with the main experiment or treated as an equal-depth replication.

### Resource measurement and execution accounting

The main study runs on the pinned Windows build-26300 environment with Ollama 0.40.17 and an RTX 4070 SUPER, reported memory 12,282 MiB, driver 621.24. Empty requests preload the selected model before execution-session and phase/panel blocks; chat and preload requests use `keep_alive="30m"`. Residency checks require the selected model, and any reported context length must match 16,384. Actual residual loading is retained rather than assumed away.

Warm operational time sums prompt construction, model requests, local validation/calculation and the selected voter’s preparation and aggregation. The policy emits after every completed round, so earlier selected-voter work is also charged. Source audits, residency checks, journaling, checkpointing, reporting, idle periods and empty preloads are excluded and accounted for separately. These are serialized local service measurements, not parallel end-user latency, monetary charges, energy or FLOPs. Logical policy costs include shared initialization once; physical totals count it only once across branches.

The main runner stopped after 18,108 saved responses when the server aborted an R0 request at a repetition limit. One recorded model reset preceded continuation with unchanged seeds and settings; the remaining 2,292 scheduled responses completed without regenerating saved replies. The aborted request lacks exact tokens and client timing. Its unknown common initial cost cancels paired logical policy differences under the declared convention, but absolute expenditure remains incomplete. The token-budget study instead uses cold requests with substantial loading; its timings are not reinterpreted as warm measurements.

## Results

### Peer access does not demonstrate an equal-depth accuracy advantage

At the main current-round R8 endpoint, communication solves 26/160 outcomes (16.25%) and self-revision 28/160 (17.50%). The communication-minus-self-revision estimate is -1.25 percentage points, with nominal 95% paired interval \[-6.875, +3.75\]. The comparison establishes neither superiority nor equivalence. Per-panel counts are 11/80 versus 13/80 in panel 1 and 15/80 versus 15/80 in panel 2.

| Main confirmation endpoint | Communication | Self-revision | C-S, percentage points | Nominal 95% interval |
|:---|---:|---:|---:|:---|
| Current R8, primary | 26/160 | 28/160 | -1.25 | \[-6.875, +3.75\] |
| Accumulated R8, secondary | 28/160 | 39/160 | -6.875 | \[-13.75, 0\] |

Main-study confirmation endpoints. Both policies share initialization; abstentions count as incorrect. The secondary accumulated interval includes zero exactly.

Both policies improve from their shared R0 score of 13/160. Current-round R8-minus-R0 differences are +8.125 points \[2.5, 14.375\] for communication and +9.375 \[3.125, 16.25\] for self-revision, in nominal prespecified secondary comparisons. These gains concern complete policies after additional computation. They do not isolate a peer-information benefit or establish superiority over additional fresh samples.

![Observed confirmation accuracy through R8 under current-round and accumulated voting. Both branches share R0; each plotted rate is correct outcomes divided by 160. Lines connect the same saved trajectories and are descriptive, not independent tests at each round. The current-R8 C-S comparison is primary; accumulated voting is secondary.](assets/manuscript/round_trajectories.png)

**Figure 1.** Observed confirmation accuracy through R8 under current-round and accumulated voting. Both branches share R0; each plotted rate is correct outcomes divided by 160. Lines connect the same saved trajectories and are descriptive, not independent tests at each round. The current-R8 C-S comparison is primary; accumulated voting is secondary.

Communication rises early and then fluctuates: current-round R1, R3 and R8 each solve 26 outcomes, although not necessarily the same cases. Self-revision changes more gradually and also fluctuates. Mean current-round accuracy over R1-R8 is 15.86% for communication and 16.41% for self-revision, with a difference interval including zero. Neither an observed intermediate peak nor crossing trajectories select a new stopping policy.

### More updates have different returns under the two voters

Exploratory late-depth contrasts compare R8 with the original three-update horizon on the same saved trajectories.

| R8 minus R3 | Difference, percentage points | Nominal 95% interval |
|:---|---:|:---|
| Communication, current | 0 | \[-5, +4.375\] |
| Self-revision, current | +1.25 | \[-3.75, +6.875\] |
| Communication, accumulated | +1.25 | \[-1.875, +5\] |
| Self-revision, accumulated | +7.5 | \[+3.125, +13.125\] |

Posthoc late-depth contrasts on the main-study trajectories. Intervals are nominal paired whole-group bootstrap intervals, conditional on the two observed panels.

Additional debate beyond R3 therefore does not reveal a clear current-vote gain. Accumulated self-revision has a positive nominal late-depth interval, but this is posthoc evidence about the tested horizon and voter. A positive within-arm interval and a crossing interval in the other arm do not themselves establish a between-arm difference in depth gains.

At accumulated R8, communication solves 28 outcomes and self-revision 39. The exact C-S interval is \[-13.75, 0\] points. Its upper bound is zero; the original floating-point value of approximately $`-2.8\times10^{-17}`$ in accuracy-fraction units is not strict significance. Relative to current voting, accumulation adds two correct communication outcomes and eleven self-revision outcomes. However, the posthoc direct arm-by-voter interaction, the accumulated C-S contrast minus the current C-S contrast, is -5.625 points \[-12.5, +1.25\]. Differential aggregation benefit remains uncertain.

These results distinguish two returns from the same computation. Current voting evaluates the latest five candidates; accumulation evaluates the full candidate multiset. Preserving older candidates can improve a collective decision without improving the latest candidates or demonstrating better internal reasoning.

### Greater coverage includes many wrong delivered answers

Current-round R8 communication answers 136/160 cases: 26 correct and 110 wrong, with 24 abstentions. Self-revision answers 46: 28 correct and eighteen wrong, with 114 abstentions. Accumulated voting reduces abstention in both arms, producing correct/wrong/abstention compositions of 28/124/8 for communication and 39/92/29 for self-revision.

![R8 outcomes under the two information policies and voters. Every bar partitions the same 160 question-panel outcomes into correct answers, wrong delivered answers and abstentions. Wrong answers and abstentions both count as incorrect in primary accuracy. The bars reuse matched trajectories; they are not independent samples.](assets/manuscript/outcome_composition.png)

**Figure 2.** R8 outcomes under the two information policies and voters. Every bar partitions the same 160 question-panel outcomes into correct answers, wrong delivered answers and abstentions. Wrong answers and abstentions both count as incorrect in primary accuracy. The bars reuse matched trajectories; they are not independent samples.

Communication’s greater agreement and coverage consequently do not establish greater accuracy. Answered-only accuracy conditions on different sets of questions and cannot replace the common-denominator comparison. The main confirmation contains 11,958 mechanically eligible replies out of 13,600, including 1,777 correct and 10,181 wrong. Calculator support, JSON delivery and numerical correctness are distinct outcomes.

Posthoc examples illustrate possible failure paths. For `long-v1-algebra-02-02` in panel 1, communication repeatedly selects the wrong value 468 from R1-R8 when the reference is 97; accumulated self-revision selects 97 while its final five tie. In panel 2 of `long-v1-algebra-02-01`, a communication reply explains a valid route to 58 but submits an expression evaluating to 51/2. Such cases show persistence, selection failure and expression/prose mismatch. They are deliberately selected, assistant-assisted examples rather than prevalence estimates or proof of causal copying.

### Communication costs more at equal depth

At R8/current voting, the logical communication policy uses 8,207,034 returned input-plus-output tokens across confirmation, compared with 4,099,530 for self-revision. Mean warm operational time is 40.451 versus 36.395 seconds per question-panel. Both policies use 45 calls per question-panel, including initialization. Communication therefore uses approximately twice the tokens and 11% more measured operational time.

![Observed accuracy against mean cumulative warm operational seconds per question-panel. Markers identify completed rounds of the same trajectories. Current and accumulated voters are shown separately. These are descriptive operating points, not an equal-deadline experiment or a newly selected optimal policy; serial operational work is not parallel deployment latency.](assets/manuscript/warm_accuracy_time.png)

**Figure 3.** Observed accuracy against mean cumulative warm operational seconds per question-panel. Markers identify completed rounds of the same trajectories. Current and accumulated voters are shown separately. These are descriptive operating points, not an equal-deadline experiment or a newly selected optimal policy; serial operational work is not parallel deployment latency.

Earlier communication can nevertheless be an economical observed operating point. Communication R1 solves 26/160 in 8.582 seconds per question-panel, matching self-revision R3’s observed 26/160 in 16.619 seconds. Communication R2 solves 29/160 in 13.340 seconds. These comparisons suggest useful regions but do not validate choices selected after confirmation inspection.

The prospectively locked warm policies select each arm/voter’s round on validation for penalties of 0, 0.1, 0.25, 0.5, 1 and 2 accuracy points per operational second. No same-penalty C-S utility interval strictly excludes zero. A secondary zero-penalty self-revision/current selection contains a floating-point tie discrepancy: equal validation counts should prefer R1, but the frozen implementation chooses R7. We retain and disclose the lock rather than substitute a new selected result. It does not affect the fixed-R8 primary or model generations.

### Common-token confirmation does not establish a communication benefit

On the separate fresh token-budget bank, communication solves 34/160 outcomes, while self-revision and independent sampling each solve 39/160. The primary S-C difference is +3.125 points \[-1.25, +8.125\]; the gated S-independent difference is 0 \[-7.5, +7.5\]. The superiority gate fails. Equal totals for the latter two methods do not mean identical successes: each has thirteen successes absent from the other.

| Fresh common-token policy | Correct outcomes | Accuracy | Additional calls | Additional tokens |
|:---|---:|---:|---:|---:|
| Communication | 34/160 | 21.25% | 947 | 1,085,697 |
| Self-revision | 39/160 | 24.375% | 1,842 | 1,065,043 |
| Independent sampling | 39/160 | 24.375% | 3,001 | 1,047,914 |

Fresh common-token confirmation on a separate bank. Calls and tokens exclude shared initialization equally from each arm; candidate counts and revision depth are not matched.

The panel-wise aggregate token gaps are 3.71% and 3.50%, within the declared 10% tolerance. Longer prompts purchase fewer attempts: communication completes only R1 in every case, sometimes beginning but never completing R2. Self-revision completes R1 in six outcomes, R2 in 151 and R3 in three. The experiment is therefore a short common-token allocation test, not eight rounds at equal spending.

![Additional resource expenditure in fresh common-token confirmation, excluding shared initialization equally from all arms. Token, call and cold request-time panels use separate native units. Shared R0 costs another 800 calls, 279,978 tokens and 2,061.59 request seconds. Cold request times include substantial model loading and do not establish warm latency rankings.](assets/manuscript/token_budget_resources.png)

**Figure 4.** Additional resource expenditure in fresh common-token confirmation, excluding shared initialization equally from all arms. Token, call and cold request-time panels use separate native units. Shared R0 costs another 800 calls, 279,978 tokens and 2,061.59 request seconds. Cold request times include substantial model loading and do not establish warm latency rankings.

Cold additional request time is 2,507.11, 4,768.45 and 7,664.44 seconds respectively. Loading constitutes approximately 67% of total request time in this study, explaining why the observed time ordering must not be generalized to warm or parallel serving. A localized Unicode transport continuation preserves the original 6,488 replies and adds 102; six outgoing prompts escape otherwise unencodable surrogate code units without changing scoring. All outcomes remain in the analysis.

Earlier token-budget development panels favored self-revision more clearly, including over independent sampling. The fresh confirmation does not establish that stronger conclusion. Nor does its uncertainty establish equivalence. Its result is compatible with the main finding that peer access has not demonstrated added accuracy, while remaining a different policy comparison on another bank.

## Discussion

### What is identified by the controls?

The main experiment controls initialization, candidate count, update depth, scoring and voter while changing access to the preceding peer snapshot. It directly addresses the incremental value of that information policy relative to private revision. Improvement from R0 is a separate property of the complete multi-call system. The absence of an equal-candidate independent branch prevents attributing that improvement specifically to iterative conditioning rather than additional attempts.

Candidate generation and selection also require separate interpretation. Accumulated voting can retain a useful older answer discarded by the final five, but can also count the same correlated error repeatedly. Its numerical self-revision lead does not prove a superior reasoning process or a significant difference in aggregation gains. Trajectory-aware selection and initialization changes in other work concern different interventions ([Cui et al. 2026](#ref-cui2026free); [Zhu et al. 2026](#ref-zhu2026demystifying)).

The observed harmful revisions and wrong agreement are consistent with concerns raised by drift and flip analyses, but our treatment does not independently manipulate peer correctness, answer distance or social pressure ([Becker et al. 2026](#ref-becker2026stay); [Hu, Shen, and Lakshmipathi 2026](#ref-hu2026flip); [Ha and Mitchell 2026](#ref-ha2026beyond)). Selected examples cannot identify a copying mechanism. The closest matched-control literature also cautions against equating individual answer changes with a collective accuracy gain ([Hao et al. 2026](#ref-hao2026flips)).

### Relation to the original stopping objective

The project’s original full study selected one global communication round on validation under a frozen mixed token/time penalty, then evaluated both arms at that round. It selected shared R0 and solved 12/40 held-out questions. That primary tests the selected stopping policy without exposing either arm to peers; it cannot measure a communication effect. Its uncertain secondary R3 communication lead, +10 points \[-2.5, +22.5\], is not an opposite verdict from an interchangeable replication. Its bank, horizon, runtime/timing policy and endpoint differ.

The later warm policies separate the fixed mechanism endpoint from validation-selected operation. An early communication point can be competitive even when its eight-round accuracy advantage is unestablished. A time penalty expresses a preference for waiting; it does not create an equal-time experiment. Likewise, approximate token matching evaluates how a budget is allocated, not a pure peer-content effect at equal numbers of candidates. These distinctions permit a joint answer without pooling raw accuracy across experiments.

### A focused three-arm extension

A useful prospective extension would retain the main model, scorer, prompts, shared initialization and R0-R8 schedule, while adding forty fresh independent samples on the same new bank. Each question-panel would require five shared initial replies plus forty replies in each of three arms, or 125 physical calls. At R8, every arm would have a latest batch of five and a complete pool of 45 candidates. Current voting would compare iterative conditioning with fresh final-batch answers; accumulated voting would compare complete candidate-generation policies.

This would fill a specific gap left by the separate token-budget control: the value of conditioning on previous answers at equal candidate count and a common warm timing regime. The C-S current-R8 primary should remain unchanged, with a limited prespecified hierarchy for comparisons against independent sampling, depth and aggregation. Fresh groups, additional fixed panels, practical-effect targets and clustered precision/power simulations should be specified before inference. More candidates do not guarantee narrower uncertainty over new structures, and a nonsignificant result is not an equivalence test. The extension is proposed, not completed, and is not required for the present conditional conclusion.

## Limitations

The results concern one small model, one expression interface, generic peer snapshots and four curated mathematical families. They do not establish behavior of stronger models, specialist agents, adversarial roles, full-history discussion or trained critics. The confirmation bank begins at only 13/160 collective successes; neither arm solves an evidence-family collective case at current R8. Task difficulty and floor effects limit interpretation of the pooled accuracy difference.

Related variants and repeated panels are correlated. Whole-group resampling respects the declared clusters, but forty groups and two fixed panels do not characterize all tasks or seeds, and distinct groups can share mathematical primitives. The main interval permits practically relevant differences. There is no prospectively specified equivalence margin. Secondary intervals are nominal, depth contrasts are posthoc, and the project-wide development sequence is not one multiplicity-controlled confirmatory test. Internally frozen protocols and selection hashes should not be mistaken for an external preregistration.

Exact scoring measures delivered values, not explanation quality or hidden reasoning. Expression transcription, unsupported syntax and conceptual errors can overlap. The numerical error distance between heterogeneous tasks has no single natural scale. Qualitative cases were selected after observation and reviewed with AI assistance rather than through blinded independent human annotation.

Token counts are returned input-plus-output counters, including failed candidates, not verified FLOPs, monetary API charges or energy. Warm operational time measures serial local work under an anytime-output convention; cache behavior and background effects are not fully controlled. One aborted shared-initial request leaves absolute costs incomplete, and a disclosed numerical tie affects one secondary operational lock. The cold token study has a different residency policy and a documented localized transport amendment. None of these limitations is removed by treating the studies as replications of one estimand.

## Conclusion

Peer communication does not demonstrate a collective numerical accuracy advantage over matched private self-revision in the tested calculator-assisted setting. Both policies improve from shared initialization, while current-round performance fluctuates and accumulated voting changes the return from earlier candidates. Communication uses substantially more tokens and modestly more measured warm time at equal depth. A separate fresh common-token confirmation also fails to establish its superiority, without establishing either alternative as universally better.

The central empirical lesson is to distinguish the benefit of additional computation from the incremental value of peer access, and to hold aggregation and resource conditions explicit. The present evidence supports that conditional conclusion; it does not show practical equivalence, universal harm from debate or a causal explanation of particular answer changes.

## Data, code and supplementary material

The [repository](https://github.com/GavinHuang0/ML1-project) provides gold-free question exports, versioned references and witness expressions, configurations, protocols, raw-response archives, selection locks, source hashes, deterministic scoring/replay tools and figure data. The [detailed project report](https://github.com/GavinHuang0/ML1-project/blob/2928f826c82d196d7c607db8cc7875d72006f547/docs/PROJECT_REPORT.md) serves as the methodological supplement, preserving complete final designs and development history. Source question lists include the [main confirmation bank](https://github.com/GavinHuang0/ML1-project/blob/main/docs/LONG_HORIZON_QUESTIONS.md) and [fresh token bank](https://github.com/GavinHuang0/ML1-project/blob/main/docs/FRESH_STRUCTURE_QUESTIONS.md).

This manuscript adds no model generations and does not replace historical scores, endpoints or locks. Drafting and translation were AI-assisted. The English review translation is supplied as translated working notes; manuscript literature claims follow independently checked primary publications. Reproduction commands, figure provenance and document-build instructions accompany the manuscript source.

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
