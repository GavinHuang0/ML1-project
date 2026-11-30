# English Translation of User-Provided Literature-Review Notes

- **Source:** `ML1-group project literature review.pdf`
- **Source SHA-256:** `b2a114664972c9d63368c3469d2c6c999f6fbef6fc3151e68f88679cdcb800ce`
- **Source length:** 15 pages; the last page is blank.
- **Translation date:** 2026-11-30

**Translation status:** This document faithfully translates the user-provided review notes. Paper titles, author labels, dates, links, experimental descriptions, numerical claims, and interpretations are reproduced from those notes; this translation does not establish that they have been verified against the primary-source manuscripts. References to “our project” and recommendations below are commentary in the original review, not new instructions or independently verified conclusions. Redundant line and page breaks have been consolidated. Translator notes flag internal inconsistencies without silently correcting them.

## Becker et al. (2026) — Stay Focused: Problem Drift in Multi-Agent Debate

https://aclanthology.org/2026.findings-eacl.268.pdf

This paper mainly investigates why agents may perform worse after multiple rounds of debate. The authors introduce the concept of **Problem Drift**: as agents continue discussing and revising their answers, they may gradually move away from the original task, reducing answer quality. They use three agents with different roles and conduct seven rounds of discussion across several tasks, examining performance at different rounds. The experiments find that more rounds do not necessarily produce better answers. In particular, agents may repeatedly discuss issues that have already been resolved, or low-quality feedback may lead them to change originally correct reasoning into incorrect reasoning. The authors also try using an additional judge agent to identify and correct this deterioration, but its effectiveness remains limited and it increases computational cost. This paper is well suited to supporting our current research findings and explaining why we need to consider an optimal number of debate rounds instead of allowing agents to keep discussing indefinitely.

**Core questions:** Why might answer quality decline after agents undergo multiple rounds of debate? Does more discussion necessarily help solve a problem?

The authors propose **Problem Drift**: during multiple rounds of interaction, agents may gradually deviate from the original task or make unnecessary changes to an already correct answer, ultimately causing performance to deteriorate.

The main models used include **Llama 3.1 70B** and **Qwen2 7B**.

**Experimental setup:**

- Three agents with different expert roles.
- Seven rounds of discussion for each question.
- A comparison of two decision methods: **Voting** and **Consensus**.
- Ten datasets covering generative, knowledge, reasoning, and instruction-following tasks.

The authors find that approximately **99%** of cases reach their first agreement within the first two rounds. They therefore deliberately extend the discussion to seven rounds to observe whether continued discussion causes deterioration.

**Main experimental results (Tables 2 and 3):**

The incidence of Problem Drift differs across tasks:

- Generative tasks: approximately **76%–89%**.
- StrategyQA: **6.6%**.
- AQUA-RAT, a mathematical reasoning task: **8.4%**.
- MMLU-Pro: **13.1%**.
- GPQA: **13.3%**.

Drift occurs relatively less often in mathematical and knowledge reasoning tasks, but it still occurs.

The authors also ask **eight human experts** to analyze **170 discussion excerpts** in which drift occurred and determine what caused answer quality to decline, such as a lack of progress, low-quality feedback, or unclear explanations. They identify three main problems:

- **Lack of Progress:** Agents repeatedly discuss the same material without offering new, useful approaches.
- **Low-Quality Feedback:** Peers provide incorrect, ineffective, or mutually contradictory feedback.
- **Lack of Clarity:** Overanalysis and unnecessary revisions reduce the quality of the original answer.

The authors further propose two methods:

- **DRIFTJudge:** Use an additional LLM judge to detect whether Problem Drift has occurred.
- **DRIFTPolicy:** After deterioration is detected, use a feedback agent to help redirect the discussion.

DRIFTPolicy can mitigate approximately **30.6%** of drift cases, but detection accuracy remains limited and the method requires additional computation.

**Review commentary:**

More debate rounds do not necessarily mean better results. Even after agents reach agreement, continued discussion may damage the existing answer through low-quality feedback and unnecessary revisions.

## Li et al. (2024) — Improving Multi-Agent Debate with Sparse Communication Topology

https://aclanthology.org/2024.findings-emnlp.427.pdf

This paper mainly examines whether different agent communication structures affect debate performance. In conventional multi-agent debate (MAD), all agents can generally see everyone else's answers. The authors argue that this fully connected arrangement increases token costs and may not be the most effective structure. They therefore use a **Sparse Communication Topology**, in which each agent communicates with only some of the other agents, and compare accuracy at different connection densities. The experiments find that, on mathematical tasks such as GSM8K and MATH, certain sparse structures outperform full connectivity while reducing computational cost. However, fewer connections are not always better. This suggests that debate performance may depend on how information propagates among agents, rather than simply on increasing the amount of interaction. We can use this paper to explain why some MAD methods with improved communication structures do increase accuracy.

**Core questions:** Does the communication structure among agents affect debate accuracy and computational cost? Do all agents need to communicate with one another?

**Models used:** GPT-3.5, GPT-4, and Mistral 7B, with different models used for different tasks.

The main experiments use **six agents** and **five debate rounds**, comparing **Fully Connected** communication, in which all agents communicate with one another, against varying degrees of **Sparse Communication**, in which each agent receives answers from only some of the other agents.

**Tasks tested:**

- **MATH:** Mathematical reasoning, using subtasks related to linear algebra.
- **GSM8K:** Multistep mathematical word problems.
- **MathVista:** Mathematical and visual reasoning.
- **Anthropic-HH:** Evaluation of the helpfulness and harmlessness of AI responses.

**Main experimental results (Tables 1 and 2):**

On **MATH**:

- Fully Connected accuracy is **64%**.
- Sparse (**D = 0.8**) reaches **67.5%**, exceeding full connectivity.
- Sparse (**D = 0.4**) reaches **66%** while reducing input token costs by approximately **41.5%**.

On **GSM8K**:

- Fully Connected accuracy is **84.5%**.
- Sparse (**D = 0.6**) reaches **86.5%**.
- Sparse (**D = 0.4**) still reaches **84.5%** while reducing input token costs by approximately **43.6%**.

**Review commentary:**

Reducing communication among agents does not necessarily lower accuracy; certain sparse structures even perform better than full connectivity. Nevertheless, fewer connections are not always better, and the best structure depends on the task type.

This paper serves as a reference showing that debate can improve accuracy. At the same time, it indicates that the improvement may come from the design of the communication structure rather than simply from increasing the number of agents or discussion rounds.

## Hao et al. (2026) — Not All Flips Are Conformity: Decomposing Stance Convergence in Multi-Agent LLM Debate

**Venue label in the source:** arXiv

https://arxiv.org/abs/2606.00820

This paper goes beyond asking whether an agent's answer is correct or incorrect to examine whether an incorrect answer becomes closer to the correct answer after interaction. The authors use a two-dimensional grid reasoning task because it allows the distance between an agent's generated answer and the reference answer to be calculated directly. They first have agents generate answers independently, then control the answers from other agents that each agent sees, observing changes before and after revision. The study finds that some agents may produce revised answers that are closer to the correct solution even when those answers are still not completely correct. On the other hand, agents that were originally correct may also be led astray by incorrect answers that appear close to the correct answer.

> **Translator note:** The opening paragraph describes a grid task and distance-based analysis, whereas the detailed account below describes MMLU-Pro, GPQA, and three conditions involving self-reflection, peer stances, and full reasoning. This internal inconsistency is present in the source notes. Both accounts are preserved without deciding which describes the manuscript correctly. The neighboring Ha & Mitchell section contains a corresponding inconsistency.

**Core questions:** When agents change their answers during debate, does the change result from their own reconsideration or from the influence of other agents? Does an answer change actually indicate better reasoning?

**Main model:** GPT-4o, with **five agents**. Testing mainly uses **MMLU-Pro**, with supplementary experiments including **GPQA**.

Starting from the same initial answers, the authors design three parallel experimental conditions:

- **Self-reflection:** Agents reexamine only their own answers and receive no peer information.
- **Stance-only:** Agents can see the other agents' final answers, but not their detailed reasoning.
- **Full-reasoning:** Agents can see the other agents' answers and complete reasoning processes.

These three conditions distinguish changes arising from agents' own reconsideration, the influence of peer answers, and the additional influence of detailed reasoning.

**Main experimental results (Table 2):**

The **Answer Flip Rate** on MMLU-Pro is:

- Self-reflection: **36.98%**.
- Stance-only: **46.85%**.
- Full-reasoning: **50.56%**.

This indicates that, even without peer information, agents change their answers on their own in approximately **37%** of cases. Therefore, not every answer flip should be interpreted as conformity.

The authors further analyze the direction of answer changes:

- **Wrong → Correct:** Successful error correction.
- **Correct → Wrong:** An originally correct answer is overturned.
- **Wrong → Wrong:** The answer changes but remains incorrect.

**Table 4 results:**

Within the category of **reasoning-only peer adoption** events:

- Correct → Wrong: **34.09%**.
- Wrong → Correct: **29.98%**.
- Wrong → Wrong: **35.93%**.

This indicates that, even when agents are persuaded after seeing others' full reasoning, they do not necessarily become more correct.

**Group-level results in Table 6:**

- Initial Aggregation: **76.22%**.
- Self-reflection: **77.35%**.
- Stance-only: **77.18%**.
- Full-reasoning: **77.35%**.

Full-reasoning and Self-reflection have the same group accuracy, but the former consumes approximately **57% more tokens**.

The authors also find that, relative to Self-reflection, Full-reasoning changes **107 questions** from group-level incorrect to correct, while also changing **107 questions** from correct to incorrect. The two effects ultimately cancel out.

**Review commentary:**

An agent's answer change is not necessarily caused by conformity, nor does it necessarily represent error correction. Interaction may improve individual accuracy, but those improvements may not translate into higher group accuracy.

This paper is very close to our current **Communication vs. Self-revision** experiment and can serve as an important reference for explaining the lack of a clear improvement in the results. Because we currently rely mainly on accuracy to judge correctness, we could also examine whether the distance between incorrect numerical answers and the reference answer decreases during debate.

## Ha & Mitchell (2026) — Beyond Correctness: Distance-Based Social Dynamics of Multi-Agent Debate

**Venue label in the source:** ICML

https://proceedings.mlr.press/v306/ha26a.html

This paper mainly investigates whether agents change their answers during debate because they reconsider independently or because they are influenced by other agents. The authors use five agents and design three control conditions: **Self-reflection** lets agents reexamine only their own answers; **Stance-only** lets them see other agents' final answers; and **Full-reasoning** lets them see other agents' complete explanations. The experiments find that agents often change their answers on their own even without peer information. Seeing other agents' reasoning may improve individual accuracy, but it does not necessarily improve the final group accuracy. Some agents correct errors through interaction, while others abandon answers that were originally correct, so changes in the two directions may cancel out. Full reasoning also consumes more tokens. This paper can explain why additional discussion does not necessarily produce a clear accuracy improvement.

> **Translator note:** The opening paragraph describes five agents and three self-reflection/peer-information conditions, whereas the detailed account below describes ConceptARC grid reasoning and controlled peer-answer configurations. This internal inconsistency is present in the source notes. Both accounts are preserved without silently reassigning or correcting them.

**Core questions:** If an agent's answer is still incorrect but is closer to the correct answer than in the previous round, should that also count as an improvement? Might binary accuracy alone overlook these changes?

The authors argue that conventional MAD mainly evaluates results using **Correct / Incorrect** or **Agent Agreement**, but neither metric fully captures what happens during agents' discussions. The dataset is **ConceptARC**, a two-dimensional grid reasoning task that allows the distance between an agent's output and the correct grid to be calculated.

**Experimental setup:**

- First, have the model generate candidate answers independently.
- Then select a **Target Agent** and give it **Peer Answers** under different configurations.
- Control whether the other agents' answers are correct and how far incorrect answers are from the reference answer.
- Observe whether the Target Agent revises its answer and whether the revision moves it closer to or farther from the correct answer.

Unlike conventional MAD, this paper does not focus on having multiple agents continue discussing until a final outcome. Instead, it controls peer information to analyze specific **Answer Revision** behavior.

**Main experimental findings:**

- The farther an agent's initial answer is from the correct answer, the more likely it generally is to revise its answer after seeing peer information.
- Some incorrect answers remain incorrect after revision but move closer to the correct answer. The authors call this the **Contraction Effect**.
- Agents that were originally correct can also be influenced by incorrect peers, especially when a peer's incorrect answer is very close to the correct answer.

**Review commentary:**

Binary accuracy may not fully describe the changes brought about by debate. For example, if the correct answer is **0.5** and an agent changes its answer from **0.1** to **0.49**, both rounds are classified as Wrong, even though the numerical error has decreased substantially.

## Cui et al. (2026) — Free-MAD: Consensus-Free Multi-Agent Debate

https://aclanthology.org/2026.findings-acl.1600.pdf

This paper mainly discusses whether MAD necessarily requires agents to reach consensus. Conventional methods typically have multiple agents interact repeatedly and then choose an answer through majority voting, but this may allow an incorrect majority to override an originally correct answer held by a minority of agents. The authors propose **Free-MAD**. On one hand, an **Anti-Conformity Prompt** encourages agents to judge independently rather than blindly accept others' views. On the other hand, instead of relying only on the final round's majority vote, the method records which answers each agent retained, changed, or abandoned throughout the debate and scores candidate answers based on those changes. The experiments find that this method outperforms conventional MAD on several benchmarks and may obtain better results with fewer rounds. This indicates that accuracy depends not only on how agents discuss, but also on how their different answers are aggregated at the end.

**Core questions:** Does multi-agent debate necessarily require consensus? Can majority voting in the final round fully use the information generated in all preceding rounds?

The authors identify two relatively clear problems with conventional MAD:

- During discussion, agents may be influenced by an incorrect majority and abandon answers that were originally correct.
- Using only the final round's majority vote ignores previously proposed answers and the process through which agents revised their answers.

The authors therefore propose **Free-MAD**, which mainly contains two mechanisms.

**Method A: Anti-Conformity Debate**

Prompts encourage agents to judge independently. Rather than accepting a view simply because other agents share it, an agent should examine whether the specific reasoning is sound.

**Method B: Score-Based Decision**

Instead of looking only at the final round's vote, the method records the answers each agent proposed, retained, changed, and abandoned throughout the debate.

The authors add or subtract points from candidate answers based on these changes and ultimately select the answer with the highest cumulative score, without requiring all agents to reach consensus.

The models used include **Qwen1.5-7B**, **Qwen2.5-72B**, and **DeepSeek-V3**, with **three to four agents** used for different tasks.

The study tests **eight benchmarks**, including:

- **GSM-Ranges:** Mathematical reasoning at different difficulty levels.
- **AIME2024** and **AIME2025:** Competition mathematics.
- **MATH500:** Mathematical reasoning.
- **StrategyQA** and **MMLU Logical Fallacies:** Logical reasoning.
- **AICrypto:** Cryptography-related knowledge and reasoning.

**Main experimental comparisons (Tables 2 and 3):**

The authors use four methods in an ablation study:

- **Free-MAD-N:** Anti-Conformity + Score-Based Decision.
- **Free-MAD-C:** Standard conformity + Score-Based Decision.
- **Baseline 1:** Anti-Conformity + Majority Voting.
- **Baseline 2:** Standard Debate + Majority Voting (**SoM**).

With only **one debate round**, average accuracy aggregated across the eight benchmarks is:

- Free-MAD-N: **64.43%**.
- Free-MAD-C: **61.41%**.
- Baseline 1: **55.73%**.
- Baseline 2: **54.06%**.

This indicates that changing the final answer aggregation mechanism alone can produce substantial improvement, without necessarily requiring more rounds. However, anti-conformity is not effective on every task. Some models may become so persistent in maintaining their own incorrect answers that discussion can no longer help them correct errors.

**Review commentary:**

Debate performance depends not only on how agents communicate, but also on how answers from different rounds are aggregated at the end.

## Choi et al. (2025) — Debate or Vote: Which Yields Better Decisions in Multi-Agent Large Language Models?

**Venue label in the source:** NeurIPS

https://proceedings.neurips.cc/paper_files/paper/2025/file/934252acd87f254d5d4672fbde283bd2-Paper-Conference.pdf

**Core question:** Do improvements in multi-agent debate accuracy come from majority voting over multiple agents' independently generated answers, or from actual debate among agents?

The authors argue that many previous studies compared only the final accuracy of a single agent against MAD without separating the benefits of a multi-agent ensemble from those of multiple rounds of interaction.

The paper therefore divides MAD into two components:

- **Multi-Agent Ensembling:** Multiple agents independently generate initial answers, followed by majority voting.
- **Inter-Agent Debate:** Agents read peer answers, discuss and revise their answers over multiple rounds, and then vote again.

The aim is to determine whether debate provides additional benefit beyond the initial vote.

**Models used:** Mainly **Qwen2.5-7B-Instruct** and **Llama3.1-8B-Instruct**, with the larger **Qwen2.5-32B-Instruct** used for supplementary experiments.

**Experimental setup:** The main experiments use **five agents** and compare two experimental paths.

**Path A: Majority Voting**

Five agents answer the same question independently, without communicating. Their initial answers are directly aggregated to produce the final result.

**Path B: Multi-Agent Debate**

Five agents answer independently → read their peers' answers from the previous round → revise their answers → conduct a final vote after multiple debate rounds.

Debate is conducted for **two, three, or five rounds**, and three communication structures are compared:

- **Decentralized MAD:** Each agent can see all other agents' answers from the previous round.
- **Sparse MAD:** Each agent communicates with only some of the other agents.
- **Centralized MAD:** A central agent summarizes information from the other agents.

**Tasks tested:**

The study covers **six task categories** and **seven main benchmarks**:

1. **Arithmetics:** Arithmetic reasoning.
2. **Mathematical Reasoning:** GSM8K.
3. **Factual Question Answering:** MMLU Professional Medicine and Formal Logic.
4. **Natural Language Inference:** HellaSwag.
5. **Commonsense Reasoning:** CommonsenseQA.
6. **Alignment Labeling:** HH-RLHF.

The tasks closest to our mathematical experiments are:

- **Arithmetics:** **100** arithmetic-expression questions involving addition, subtraction, multiplication, and division.
- **GSM8K:** **300** multistep mathematical word problems.
- **MMLU Formal Logic:** **126** formal-logic questions.

Testing across tasks can help determine whether the benefits of debate generalize or apply only to certain question types or models.

**Main experimental results (Table 1):** Majority Voting matches or exceeds multiple rounds of debate in many cases.

For **Qwen2.5-7B-Instruct**, for example:

On **Arithmetics**:

- Single Agent: **81.4%**.
- Majority Voting: **99%**.
- Decentralized MAD, two rounds: **76%**.
- Decentralized MAD, three rounds: **67%**.
- Decentralized MAD, five rounds: **67%**.

On **GSM8K**:

- Majority Voting: **94%**.
- Decentralized MAD, two rounds: **88.67%**.
- Decentralized MAD, three rounds: **85.33%**.
- Decentralized MAD, five rounds: **83.33%**.

Average accuracy across the **seven benchmarks**:

- Single Agent: **72.05%**.
- Majority Voting: **76.91%**.
- Decentralized MAD, two rounds: **73.77%**.

**Main findings:**

- Having multiple agents generate answers independently and vote can itself substantially improve accuracy.
- Debate provides no additional benefit beyond Majority Voting on many tasks.
- More debate rounds are not necessarily better; accuracy may even decline as the number of rounds increases.
- However, not all models, tasks, and architectures exhibit exactly the same downward trend.

**Theoretical discussion: Dirichlet-Compound-Multinomial (DCM) and Martingales**

The authors build a probabilistic model describing how agents update their beliefs about different answers based on other agents' responses.

**Theorem 1: Majority Voting**

Under the conditions that agents' initial samples are independent and homogeneous, and that the correct answer has the highest probability, increasing the number of independent agents can improve the theoretical lower bound on the probability that Majority Voting is correct.

Therefore, when each agent has some probability of independently answering correctly, voting over multiple answers may be more reliable than a single response.

However, if multiple agents tend toward the same incorrect answer, voting may also reinforce the error.

**Theorem 2: The Martingale Property**

When the paper's specified belief-update model and conditions hold, an agent's expected belief probability for the correct answer after one debate round is the same as in the previous round.

In other words, one interaction may move an agent closer to the correct answer and another may move it farther away, with no systematic expected net improvement.

This does not prove that every real-world LLM debate is ineffective. Rather, it explains why ordinary exchanges of peer information may not continuously improve accuracy.

The authors further propose three intervention mechanisms.

**Method A: MAD-Oracle**

If an agent has already produced the correct answer, lock that answer so that subsequent discussion cannot turn it into an incorrect answer.

However, this method requires knowing the ground truth. It therefore mainly serves as an idealized experimental control and cannot be directly used for practical reasoning when the answer is unknown.

**Method B: MAD-Conformist**

If an agent's answer in the previous round agrees with the majority, retain the original answer.

The aim is to reduce the chance that an existing majority answer is overturned in subsequent discussion.

**Method C: MAD-Follower**

An agent directly adopts the previous round's majority answer with **30% probability**; otherwise, it generates an answer again.

The aim is to make answer updates more likely to follow the group's existing opinion.

**Intervention results (Table 2):**

Taking **two-round Decentralized MAD with Qwen2.5** as an example:

On **Arithmetics**:

- Vanilla MAD: **76%**.
- MAD-Conformist: **92%**.
- MAD-Follower: **92%**.
- MAD-Oracle: **94%**.

On **GSM8K**:

- Vanilla MAD: **88.67%**.
- MAD-Conformist: **92%**.
- MAD-Follower: **93%**.
- MAD-Oracle: **96.67%**.

This indicates that modifying agents' update rules can indeed improve the accuracy of standard MAD.

However, even after intervention, the Arithmetics results remain below the **99%** achieved by the initial Majority Voting.

In addition, both Conformist and Follower tend to retain or adopt the majority opinion. If the majority answer itself is wrong, they may also preserve or propagate errors.

**Review commentary:**

This paper mainly indicates that a large share of the benefit of standard MAD may come from multi-agent voting rather than multiple rounds of interaction themselves.

For debate to improve accuracy, an effective mechanism is needed that makes it easier for agents to retain correct answers and correct incorrect ones, rather than simply changing their judgments at random.

For our project, the initial **R0** consists of independent generation plus **Plurality Voting**, while only the subsequent **R1–R3** include **Communication**. This paper provides direct support for comparing R0 with subsequent rounds, studying **Wrong-to-Correct** and **Correct-to-Wrong** changes, and assessing whether the additional token cost is worthwhile.

## Zhu et al. (2026) — Demystifying Multi-Agent Debate: The Role of Confidence and Diversity

https://aclanthology.org/2026.findings-acl.1694.pdf

This paper can serve as supplementary literature explaining why some MAD studies improve accuracy. The authors argue that the diversity of agents' initial answers and their confidence in their own answers affect debate performance. If multiple agents begin with very similar incorrect answers, subsequent discussion may simply repeat the same reasoning. The authors therefore try selecting initial responses with greater diversity and improving agents' judgments during interaction through a confidence-related training mechanism. The experiments find that these designs improve performance on some tasks. However, this is not entirely standard inference-time debate, because it also involves additional training. This suggests that the accuracy improvements observed in some papers may come from improvements to agent initialization and update mechanisms, rather than simply from having agents discuss for a few more rounds.

**Core questions:** Why does conventional MAD often fail to outperform Majority Voting, while some improved MAD methods can continue to improve accuracy? What determines whether debate is effective?

The paper mainly investigates two aspects: **Initial Diversity** and **Confidence Communication**. The authors argue that agents in conventional MAD usually use the same model, without explicitly distinguishing how trustworthy different answers are. If multiple agents initially produce the same incorrect answer, subsequent discussion may further reinforce the error instead of finding a new, correct solution.

The authors therefore propose two improvements.

**Method A: Diversity-Aware Initialization**

First generate a larger set of candidate answers, then select a group of initial responses with greater diversity so that the debate begins with a wider range of problem-solving approaches.

This can increase the probability that at least one correct solution is present among the initial answers.

**Method B: Confidence-Modulated Debate**

In addition to answers and reasoning, agents communicate calibrated **Confidence**, so that different answers no longer exert the same degree of influence on other agents.

The authors aim to give high-confidence, reliable answers more weight during discussion, enabling agents to correct errors in a more directed way.

The study mainly uses **Qwen2.5-7B-Instruct** and **Llama3.1-8B-Instruct**, with **five agents** and **five debate rounds**.

It tests reasoning tasks including **GSM8K, CommonsenseQA, HellaSwag, MMLU, GPQA, and ARC-C**, comparing **Vanilla MAD, Majority Voting, High Diversity, and Confidence-based** methods.

**Main experimental results (Tables 1 and 3):**

- Diversity-Aware Initialization increases the diversity of initial answers and improves **Pass@5**, the probability that at least one of the five initial agents has a correct answer.
- Confidence-Modulated Debate outperforms standard MAD on several tasks.
- Combining diversity and confidence produces relatively consistent improvements across different models and benchmarks.

**Theoretical discussion:**

The authors follow Choi et al.'s discussion of martingales, arguing that, under certain assumptions, standard MAD does not systematically increase the expected probability of the correct answer.

**Review commentary:**

Whether MAD can improve accuracy may depend on whether a correct solution is present among the initial answers, the diversity of agents' answers, and the ability to identify reliable reasoning.

This paper is useful for explaining why MAD in some papers does improve accuracy while our current standard Communication structure may not be effective. It also suggests distinguishing two cases: a correct answer is already present among the initial agents but is not selected; or every agent initially answers incorrectly, requiring discussion to generate a new, correct solution.

## Hu et al. (2026) — The Flip-Test: A Behavioral Diagnostic for Multi-Agent Debate Failures

**Venue label in the source:** Insights from Negative Results in NLP

https://aclanthology.org/2026.insights-1.8/

**Core question:** When agents change their answers during debate, are they more likely to correct errors or damage answers that were already correct?

The authors propose the **Flip-Test**, specifically analyzing **Correct → Wrong** and **Wrong → Correct** changes from initial to final answers, rather than comparing only final accuracy.

The study mainly uses **Llama 3.1 8B** and **Ministral 3 8B**, testing on the **MuSiQue** multihop question-answering dataset with **2,417 questions per model**.

**Main experimental results:**

- Approximately **65%–70%** of debates involve an answer change.
- After accounting for whether a correct answer exists initially, the rate of destroying an existing correct answer is substantially higher than the rate of generating a new correct answer.
- Llama 3.1 8B: **48.9% vs. 20.3%**.
- Ministral 3 8B: **44.2% vs. 18.0%**.

The authors try **three prompt-level interventions** but obtain no clear improvement. Supplementary experiments with larger models find that **70B-class models** exhibit fewer flips and may obtain a net benefit from debate.

**Review commentary:**

This paper directly supports our focus on **Wrong-to-Correct** and **Correct-to-Wrong** analysis and suggests that model capability may affect the practical benefits of debate. However, answer changes are not necessarily caused by conformity, and the authors do not attribute all these phenomena to conformity.

## Smit et al. (2024) — Should We Be Going MAD? A Look at Multi-Agent Debate Strategies for LLMs

**Venue label in the source:** ICML

https://proceedings.mlr.press/v235/smit24a.html

**Core questions:** Which multi-agent debate strategies perform better? Compared with a single agent or directly voting over multiple independent answers, is debate really worth the additional computational cost?

The authors argue that MAD has two theoretical advantages:

- **Diversity:** Different agents can produce different reasoning paths and may identify errors that other agents miss.
- **Revision:** Agents can read peers' answers and explanations, reexamine their own answers, and correct them.

However, multiple rounds of interaction increase token use and runtime, and may also expose originally correct agents to the influence of incorrect answers.

**Models used:** Mainly **GPT-3.5-Turbo**, with **GPT-4** and **Mixtral 8×7B** used in some supplementary experiments.

**Experimental setup:** Rather than studying only one debate method, the authors compare multiple non-debate and debate methods within the same experimental framework.

**Non-debate methods:**

- **Single Agent:** Generate only one answer.
- **Self-Consistency:** Generate multiple independent reasoning paths and then choose the answer that appears most often.
- **Medprompt:** Combine few-shot chain-of-thought, question perturbation, and answer ensembling. This paper does not use the full kNN retrieval module.

**Debate / collaborative methods:**

- **Society of Minds (SoM):** Multiple agents answer independently, then read other agents' answers and discuss over multiple rounds.
- **Multi-Persona:** Set up **Angel, Devil, and Judge** roles to produce a final answer through support, opposition, and judging.
- **ChatEval:** Organize multi-agent interaction using different speaking orders, synchronous discussion, a summarizer, and other arrangements.
- **Ensemble Refinement:** First generate multiple reasoning paths, then summarize and revise using the existing results.

**Tasks tested:**

The study uses **seven datasets**:

- **MedQA, PubMedQA, and MMLU:** Medical and professional-knowledge question answering.
- **CosmosQA:** Commonsense and reading comprehension.
- **CIAR:** Counterintuitive arithmetic reasoning.
- **GPQA:** Difficult scientific reasoning.
- **Chess:** Reasoning about chessboard states.

Among these, **CIAR** is relatively close to our mathematical reasoning experiments.

The evaluation compares **Accuracy, API Calls, Tokens, Time, and Cost**.

The authors also test different hyperparameter configurations:

- The number of agents and debate rounds.
- Different system prompts and chain-of-thought prompts.
- Whether historical answers are summarized.
- Aggregation methods and other sampling parameters.

In addition, the paper selects configurations across datasets: it selects well-performing hyperparameters on other datasets within the same category, then evaluates them on the target dataset to examine whether a strategy is stable across tasks.

**Main experimental results (Table 2):**

- No single MAD architecture performs best on every dataset.
- MAD does not consistently outperform simpler methods such as Self-Consistency and Medprompt.
- MAD is sensitive to prompts, the number of rounds, and other hyperparameters.
- More agents or more complex debate do not necessarily produce higher accuracy, and the additional computational cost may not be worthwhile.

**Further investigation: Agreement Intensity**

The authors ask whether requiring the Devil Agent to continually oppose the Angel might damage an answer that is already correct.

They therefore modify the Devil Agent's system prompt to make it inclined to agree with other agents to different degrees.

Here, **Agreement Intensity** is controlled through natural-language prompts. The program does not force agents to agree at a fixed probability.

The experiments find:

- **MedQA and PubMedQA:** A greater tendency to agree generally helps improve accuracy.
- **CIAR:** A greater tendency to agree may instead lower accuracy; an appropriate degree of opposition is more helpful.
- On the **USMLE subset**, adjusting Agreement Intensity improves **Multi-Persona by approximately 15%** and **SoM by approximately 5%**, while **ChatEval** shows almost no clear improvement.

**Review commentary:**

Neither greater agreement nor greater opposition among agents is always better. Effective debate needs to produce actual error correction, rather than discussion aimed merely at achieving consensus or manufacturing disagreement. Different rounds, question types, and communication methods should be compared while considering both accuracy and computational cost. The authors do not propose a universally optimal number of debate rounds, nor do they prove that multiple rounds of discussion necessarily improve accuracy.
