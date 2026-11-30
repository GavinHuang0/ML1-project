# Expression construction and fault-identification pilot results

Verified November 21, 2026. **Both pilots are complete and their canonical offline audits pass. Neither intervention is ready for adoption or a larger confirmatory run in its current form.** Keep the selected current expression format. The fault requirement has an uncertain small self-revision benefit, no first-round collective gain, and poor instruction compliance; it has not established reliable protection of correct answers.

These are development experiments on twenty already inspected questions, four families and twelve structural groups, using fresh generations. They do not replace the frozen full-study result or provide a new structural holdout. The [prospective procedures](EXPRESSION_AND_REVISION_PILOTS.md) and [OS amendment](FAULT_PILOT_OS_CONTINUATION.md) remain available.

## Completion and preservation

| Run | Durable raw and evaluated calls | Status | Audit |
| --- | ---: | --- | --- |
| Expression fidelity, `results/expression-fidelity-pilot/windows-v1` | 200 / 200 planned | Complete | Canonical requests, source identities, evaluations and report bytes reproduce |
| Fault identification, `results/fault-identification-pilot/windows-os26300-v2` | 1,300 / 1,300 planned | Complete | Continuation audit passes, including the amendment, original parent and exact imported prefix |
| Original fault parent, `results/fault-identification-pilot/windows-v1` | 900 / 1,300 planned | Preserved paused checkpoint | Its manifest and two journals remain unchanged; the completed result is the child above |

The two pilots consumed **1,500 unique physical generations**, not 2,400: importing the original 900 fault responses did not generate them again. The completed fault child contains those 900 plus the 400 continuation responses. There is no pending evaluation recovery, active request or recorded uncertain request. Verification made **zero model calls**.

Both pilots retain Llama3.2:3b, the selected digest, temperature 0.7, output cap 1,024, context 16,384, the original exact-rational calculator and exact reference scoring. Fault identification uses five agents, one shared initial panel, communication with all four peers versus own-only self-revision, and four independent R1–R3 branches. Revisions receive only their branch's completed preceding-round snapshot. There is no automatic answer repair, correctness feedback or replacement of a noncompliant response with its predecessor.

The first 900 fault calls used Windows build 26200; the remaining 400 used build 26300 under the recorded amendment. The boundary divides families and revision depth: the suffix contains 100 algebra and 300 units revisions, balanced at 100 per branch. All initial responses preceded the change. This preserves the scheduled paired comparisons, but does not establish environment invariance or isolate an OS effect. Pooled timing is explicitly mixed-environment descriptive evidence.

Fidelity used 96,391 tokens and 635.99 summed request seconds. Fault identification used 1,296,158 tokens and 4,328.07 summed request seconds, split into 931,784 tokens / 3,010.91 seconds before the amendment and 364,374 / 1,317.16 after it. Combined expenditure was 1,392,549 tokens and about 82m44s of summed request time. These are request totals, not elapsed time including the pause. Fault loading time alone was 2,552.41 seconds because the frozen runtime unloads between calls; timing differences should not be described solely as reasoning overhead.

## Pilot 1: structured expression construction

The current format asks for explanation plus an arithmetic string. The intervention asks for a flat typed program of numeric literals and unary/binary operations, with zero-based references to earlier nodes. The final node is the root; every node must contribute to it. Serialization adds parentheses without solving, simplifying or repairing the program, then uses the same calculator.

| Outcome | Current format | Structured construction |
| --- | ---: | ---: |
| Correct individual responses | 20/100 | 0/100 |
| Eligible individual responses | 88/100 | 0/100 |
| Correct collective answers | 4/20 | 0/20 |
| Collective abstentions | 13/20 | 20/20 |
| Invalid construction | 0 | 91 |
| Output-cap invalid JSON | 0 | 9 |
| Tokens | 33,414 | 62,977 |
| Summed request seconds | 266.51 | 369.48 |

Structured construction reduced the primary family-balanced individual delivered accuracy by **20 percentage points**, with paired whole-structural-group bootstrap interval **[-43.75, -6.67] points**. Its collective difference was also -20 points, interval [-45, -5]. It cost **88.5% more tokens** and **38.6% more request time**. All failures remain in the denominators.

The stored first-failure counts are **79 backward-reference violations, ten invalid numeric literals and two unreachable-node/root violations**, plus nine truncated invalid-JSON replies. First failures are not mutually exclusive explanations of everything wrong with each program: an independent full scan found overlapping defects. In particular, the model often used operand values as node IDs, referenced the node currently being built, pointed to future nodes, or emitted unused calculations.

The [independent diagnostic](../analysis/expression_pilot_results_v1/structured_program_audit.json), reproduced by its [standalone script](../analysis/expression_pilot_results_v1/audit_structured_programs.py), agrees with the stored first failure for all 91 complete programs. It also finds backward-reference violations in the complete emitted prefix of each of the nine truncated programs. The compiler fully parenthesizes expansion; there is no evidence here that a compiler precedence bug caused these failures. This is not a systematic one-based-index problem, and increasing the output cap alone would not fix the observed programs. Diagnostic rebasing/pruning is never used in the official score.

For example, calls 154 and 157 on units-development-01 consist of binary nodes with references such as 38 and 60, or 71 and 60, without literal nodes. Those are values from the problem being placed where earlier-node IDs are required. This makes the interface failure concrete: arithmetic construction demands an additional graph bookkeeping task that this model did not execute reliably.

**Interpretation:** reject this particular indexed-program interface for the current model and budget. The result establishes worse delivered performance, not worse latent mathematical reasoning. No structured response reached the calculator, so this condition cannot tell us whether a valid constructed expression would better reflect the explanation. It adds a severe construction failure mode before that question can be answered.

The control also remains mathematically weak: among 100 current-format responses, twenty were correct, 68 were executable but wrong, six failed the calculator and six were out-of-range probabilities. Execution failure and delivered numerical error are therefore separable. Wrong mathematical setup, transcription and prose-expression inconsistency still require semantic inspection; an exact calculator cannot distinguish them automatically.

## Pilot 2: identify a specific fault before changing an answer

Both instruction conditions use the same six-field decision/fault reporting schema. The control permits generic reconsideration. The intervention requires an exact quote from the agent's own preceding candidate, a specific fault reason, and retention if it cannot identify a fault. Its audit fields are private and are not forwarded to peers or later rounds. This control is matched to the intervention's reporting format, not byte-identical to the original full study's two-field revision prompt.

The shared R0 contains **17 correct individual answers out of 100**, 94 eligible outputs and **3/20 correct collective answers**. The separate fidelity pilot has a different fresh seed panel; its 20 initial correct answers are not the fault pilot's shared starting point.

The prespecified main comparison is **R1**, when every branch revises the same initial candidates. Each branch has the same seventeen initially correct agent/question positions at risk.

| R1 outcome | Communication: generic | Communication: fault required | Self-revision: generic | Self-revision: fault required |
| --- | ---: | ---: | ---: | ---: |
| Correct collective answers /20 | 5 | 5 | 4 | 4 |
| Correct individual answers /100 | 20 | 19 | 14 | 18 |
| Eligible outputs /100 | 93 | 91 | 90 | 89 |
| Initially correct answers lost /17 | 3 | 3 | 7 | 6 |
| Initially correct answers retained /17 | 14 | 14 | 10 | 11 |
| Initially noncorrect answers corrected /83 | 6 | 5 | 4 | 7 |
| Collective abstentions /20 | 5 | 9 | 11 | 13 |
| Cumulative tokens, including R0 | 159,148 | 165,312 | 105,510 | 112,866 |

With communication, requiring a fault produces **no observed reduction in initial-answer loss**, one fewer correct individual answer and no collective accuracy gain. The two conditions solve different sets of five questions: one collective gain and one loss cancel. More abstentions do not turn into better overall correctness.

With self-revision, the requirement produces **one fewer loss and three additional corrections**, giving four more correct individuals. This is a small favorable signal, not a zero-effect result. It nevertheless leaves collective accuracy unchanged at the exact same four questions. A correct minority answer can be gained without changing the winning plurality, while ties and abstentions can still increase.

| Paired R1 difference: fault required minus generic | Communication | Self-revision |
| --- | ---: | ---: |
| Family-balanced individual accuracy | -1 point [-5, +5] | +4 points [-0.17, +11.25] |
| Family-balanced collective accuracy | 0 points [-10, +10] | 0 points [0, 0] |
| Fraction of initially correct answers lost | 0 points [-23.81, +40] | -5.88 points [-25, +37.5] |

These are exploratory 95% percentile intervals from 2,000 paired family-stratified whole-group resamples, using twelve structural groups. They are not intervals based on 100 independent agents. The self-revision collective [0, 0] occurs because these runs solve the same four questions; it does not demonstrate general equivalence. The accuracy and retention intervals do not establish a reliable improvement.

### Compliance and semantic validity

At R1, the treatment is mechanically compliant on **27/99 parseable communication replies** and **48/97 parseable self-revision replies**. The excluded one and three replies respectively are capped invalid JSON and remain failures in the numerical results. Exact own-candidate citations appear in 25/99 and 67/97. Among parseable treatment replies, **36 communication and twelve self-revision replies declare retention but change the expression**. Across all three rounds, treatment compliance is 84/296 communication and 145/291 self-revision parseable replies.

Thus this experiment evaluates the effect of *asking* for a fault, including failure to obey. It does not test a guaranteed correct-fault gate. Compliance diagnostics never override submitted expressions or manufacture retention.

Source-linked [qualitative examples](../analysis/expression_pilot_results_v1/fault_examples.json) show both useful and harmful fault claims:

- **False fault, correct answer destroyed:** reasoning-development-01, agent 4, R1 self-revision, call 118. The model changes `(4/7)*(3/6)` to `(4/7)*(3/7)` and claims the second denominator should be seven. Its exact citation and mechanical compliance do not make that claim mathematically true.
- **False fault in unit conversion:** units-development-05, agent 2, R1 self-revision, call 1249. It changes the correct `60/((60/81)+(9/60))` to `60/((60/81)+(9/(81*60)))`. The asserted problem with the pause term is false.
- **Useful localization:** units-development-03, agent 3, R1 self-revision, call 1134. It identifies `18*60` and changes `293/(18*60)` to the correct `293/18`, although the prose explanation of the unit issue is imprecise.
- **Useful precision correction:** units-development-01, agent 3, R1 self-revision, call 1012. It changes `71*0.633` to `71*(38/60)`, removing an approximation that fails exact scoring.

These are deliberately selected diagnostic examples, not an exhaustive semantic annotation or an estimated fraction of true versus invented faults. They demonstrate that a grounded quote is weaker than a valid criticism, and numerical correctness does not certify the explanation.

### Later rounds and cost

| Branch | Collective correct: R0 / R1 / R2 / R3 | Individual correct: R0 / R1 / R2 / R3 |
| --- | --- | --- |
| Generic communication | 3 / 5 / 5 / 4 | 17 / 20 / 22 / 19 |
| Fault-required communication | 3 / 5 / 5 / 4 | 17 / 19 / 22 / 19 |
| Generic self-revision | 3 / 4 / 2 / 2 | 17 / 14 / 14 / 14 |
| Fault-required self-revision | 3 / 4 / 5 / 4 | 17 / 18 / 21 / 19 |

The self-revision treatment has a more favorable late trajectory: R3 solves four versus two questions and has nineteen versus fourteen correct individuals. Its R3 collective difference is +10 points, exploratory interval [0, +25]; individual difference is +5 points [-2.5, +17.92]. This is a secondary signal worth recording, not grounds to replace R1 with a newly chosen primary. At R2/R3 the preceding candidates and correct-answer risk sets have diverged, so conditional revision rates are not comparisons of identical candidates.

Communication and self-revision under the requirement end with the same four collective and nineteen individual correct answers by count; their answers are not thereby identical. Generic communication ends above generic self-revision, but the small seen-question sample does not establish a universal ranking or overturn the full study.

The requirement adds 3.9% communication and 7.0% self-revision cumulative tokens through R1; through R3 the increases are 8.0% and 11.3%. Cumulative request time also increases in each arm, subject to the mixed-environment/loading caveat. There is no first-round collective improvement to offset that extra cost here.

## Decisions and next steps

1. **Close and preserve these two pilots.** Keep the current expression-string format. Do not promote the indexed program or fault-required revision into the main configuration. Preserve the completed child, original paused parent, sidecar, frozen code and diagnostics in the [results archive](../archive/2026-11-21-expression-pilot-results-v1/README.md). The completed full study and its validation-selected R0 primary remain unchanged.
2. **Prioritize the missing efficiency control.** For the next research experiment, compare communication and self-revision with additional independent samples under a prospectively fixed token budget. Keep the current model, expression format, exact scorer and voter. Freeze the allocation/overshoot rule and specify how initial and new candidates enter the terminal vote; count shared initialization once. Also predeclare a fixed R1 mechanism comparison, separate from choosing a cost-optimal operating policy. This directly tests whether discussion earns more than spending its prompt budget on fresh attempts.
3. **If expression fidelity remains the immediate goal, simplify before scaling.** Screen a separately versioned, much simpler arithmetic representation on roughly 5–10 development questions, with an explicit feasibility criterion before a new 200-call pilot. Remove node-ID bookkeeping; keep exact scoring and count every invalid response. Do not rescue this pilot by pruning nodes, relaxing its constraints or raising the cap after seeing the failures. A different construction interface is a new intervention.
4. **Treat fault gating as an unproven mechanism.** A prompt-only request was poorly followed, and even compliant exact quotes sometimes justified damaging changes. A future deterministic citation/decision gate would be a different intervention and must be declared as such; it can ensure mechanical consistency, not mathematical truth. A stronger critic or independent verifier would also introduce new model calls and costs. Neither should silently replace the treatment tested here.
5. **Use fresh structures for confirmation.** Repeat seeds on these questions only to assess stability or debug an interface. All current development, validation and test structures/outcomes have been inspected. Freeze a successful new procedure before using new structural holdout data and a single pinned environment for its confirmatory claim.

## Reproduce verification without inference

From PowerShell at the repository root:

```powershell
.\tools\run_expression_fidelity_pilot.ps1 -AnalyzeRun results/expression-fidelity-pilot/windows-v1
.\tools\resume_fault_identification_pilot.ps1 -AnalyzeRun
```

The first command reports complete 200 calls, deterministic summary reproduction and zero analysis model calls. The second reports complete 1,300 calls, mixed-environment provenance and zero model calls. Use the continuation audit for the child rather than treating its inherited build-26200 parent snapshot as the suffix's effective hardware. The independent structured diagnostic has a separate `--check` mode; no diagnostic correction enters the frozen numerical reports.
