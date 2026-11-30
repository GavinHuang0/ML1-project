# Supplementary analysis methods and reproduction

This analysis was specified and run after the full-study outcomes had been inspected. It adds zero experimental model calls, leaves the original primary selection/scoring unchanged, and records its own sources and outputs separately. [Results and interpretation](FULL_STUDY_SUPPLEMENT_V1.md)

## Completed outputs and safe replay

From the repository root, using a working Python 3.10+ interpreter:

```powershell
Set-Location D:\ML1-project
py -3 -B -m experiments.full_study_supplement.runner --analyze-run results/full-study-supplement/study-v2-v1
py -3 -B -m experiments.full_study_supplement.annotations --analyze-run results/full-study-supplement/annotations-v1
py -3 -B -m experiments.full_study_supplement.figures --check
```

If the py launcher is unavailable on this machine, the tested installed interpreter is `C:\Users\Gavin Huang\AppData\Local\Programs\Python\Python313\python.exe`; invoke it with PowerShell's `&` followed by the quoted path and the same arguments. The repository's bundled interpreter also runs the standard-library numeric/annotation stages. Figure creation uses the already installed Matplotlib; figure byte verification needs only the standard library.

Creation invocations, using the same modules and options as this run, are:

```powershell
py -3 -B -m experiments.full_study_supplement.runner
py -3 -B -m experiments.full_study_supplement.annotations
py -3 -B -m experiments.full_study_supplement.figures
```

Those output directories now exist. Creation refuses to overwrite them. Use the replay/check commands above; choose a distinct `--output-dir` if deliberately creating another copy. Output paths are protected from input/archive overwrites. Numeric and annotation stages independently invoke the existing canonical full-study audit and compare input identities before and after processing. They require no Ollama service.

## Objective and sensitivity

For each validation communication round r, calculate equally weighted family means of exact correctness and per-question cumulative revision costs. Initialization is excluded from the penalty, but remains included in the separately reported total trajectory and actual physical costs.

```text
J(r; delta, omega) = 1 - family_balanced_accuracy(r)
  + delta * [omega * revision_tokens_mean(r) / frozen_token_reference
             + (1-omega) * revision_request_seconds_mean(r) / frozen_time_reference]
```

Use delta `[0,0.01,0.02,0.05,0.1]` and omega `[0,0.5,1]`, selecting the global minimum over all R0–R3, with fewer rounds winning objective ties. For every setting, apply that validation-selected round to both test branches. Test is never used to select a new round or preference. Newly reporting these inspected-test endpoints is supplementary.

Arithmetic uses exact rational representations of the saved decimal spellings, with readable numeric companions. Exact arithmetic prevents artificial tie instability in the supplement; it does not make request-timer measurements infinitely precise. The saved development mean can differ from its frozen floating calibration reference by approximately 9e-16 seconds. The frozen reference is retained. Original objective values reproduce within floating representation precision, at most about 1.1e-16 here.

## Break-even and the global envelope

For fixed omega, write each objective as error plus delta times composite normalized cost. For two rounds a and b, their pairwise tie is:

```text
delta = (error_b - error_a) / (cost_a - cost_b)
```

The output distinguishes finite positive, zero and negative crossings, parallel unequal lines and identical lines. Only nonnegative penalties belong to the optimization domain. A pairwise tie may occur above another candidate's objective, so it need not change the global optimum. The implementation evaluates all crossings and open intervals, merges intervals with unchanged winners, and lists exact endpoint ties separately. Null upper bounds indicate infinity. The fewer-round tie rule applies at endpoints.

No statistical confidence interval for the switch is estimated. One-question validation changes could materially alter its location.

## Pareto and cost conventions

Within each phase, compare each arm separately and both arms pooled. Minimize three family-balanced per-question metrics: error, revision tokens and revision request seconds. Dominance requires weak improvement on all three and strict improvement on at least one. Metric duplicates do not dominate each other; the shared R0 is collapsed to one pooled candidate with branch aliases.

Pooled arm/round comparison is a descriptive extension, not the original communication-only round selector. The test frontier describes observed points without retuning a policy or claiming population dominance. Plots project tokens versus accuracy; the black outlines are calculated from all three criteria, including request time. Figures omit uncertainty intervals and say so explicitly.

Prefix/alternative trajectory costs do not represent additional realized savings. Physical expenditure counts shared initialization once across branches; logical branch trajectories each include that same initialization. All full trajectories were already generated. Request time includes model loading and excludes orchestration overhead; it is not the full elapsed study duration or an API price.

## Qualitative sampling, labels and verification

Select the first question ID lexicographically within every test structural group, covering twenty questions and all twenty test groups. Inspect all thirty-five unique replies per selected question, including raw explanations/expressions, evaluated records, question snapshots and preceding-round self/peer snapshots: 700 replies total.

Within each panel, choose the first eligible wrong initial answer, then the earliest harmful revision in each branch when available. Where these do not exist, use beneficial revisions, explicit explanation-expression mismatches or correct-preservation contrasts. A small number of extra informative contrasts are identified in the saved selection reasons. Sixty records receive detailed annotations. This is a purposeful, error-enriched selection within a group-complete panel, not a random sample of error types.

Labels distinguish mathematical setup, conditioning/evidence, explanation-expression mismatch, supported transcription/operator errors, delivery/expression failure, probability range, numerical approximation, ambiguous formulation, harmful/beneficial revision and correct-preservation/minority contrasts. Labels overlap. Numerical approximation was added to describe the observed exact-fraction-to-decimal fuel case. Ambiguity is retained when visible evidence cannot distinguish causes. Qualitative confidence is not a calibrated probability.

The two assistant reviewers' structured files are versioned inputs. The independent validator checks every selected question/position, exact copied explanation/expression/value/eligibility, original numerical score, predecessor identity and every illustrative correction using the unchanged exact calculator. Both question-level formulations and record-level corrections must equal the private reference. This checks numerical consistency, not the quality of a proposed future intervention. It does not prove annotations are free of interpretive error or supply human inter-rater agreement.

All-test transition counts are recomputed separately from all 1,200 revisions. Harmful means eligible correct to incorrect/ineligible; beneficial means the reverse. Value matches consider only the actual four peers' eligible values from the preceding completed snapshot. They indicate observable agreement with supplied information, not causal copying. Repeated agents/rounds are dependent.

One separate exact scan of all eligible wrong test replies found only one with positive absolute error at most 1e-12: fuel call 1183. This is a posthoc diagnostic threshold, not a tolerance change or a new accuracy score. It supports treating that example as a real but isolated near-exact serialization failure, not an explanation for widespread incorrect answers. Reproduce the scan from the saved answers and task snapshots:

```python
from fractions import Fraction
import json
from pathlib import Path
p = Path('results/full-experiment/study-v2/phases/test')
tasks = {t['id']: t for t in json.loads((p/'run-manifest.json').read_text())['tasks_snapshot']}
for line in (p/'answers.jsonl').read_text().splitlines():
    row = json.loads(line)
    answer = row['response']
    if answer['eligible']:
        difference = abs(Fraction(answer['computed_fraction']) - Fraction(tasks[row['question_id']]['gold_fraction']))
        if 0 < difference <= Fraction(1, 10**12):
            print(row['call_index'], row['question_id'], difference)
```

## Focused checks and preservation

```powershell
py -3 -B -m unittest tests.test_full_study_supplement tests.test_full_study_annotations -q
py -3 -B -m tools.archive_project_history --check
```

The numeric tests cover global versus pairwise crossings, nonconsecutive switches, parallel/identical cases, negative domain exclusions, exact ties, family imbalance, duplicate Pareto metrics and R0 aliasing. Annotation tests reject altered quotes/scores, wrong correction expressions, invalid predecessor links and incomplete panels, and independently check branch-specific transition/value-match behavior. The three output bundles have separate manifests. The [supplement archive](../archive/2026-11-19-full-study-supplement-v1/README.md) preserves these reports and their exact analysis/review sources while referencing prior raw evidence without duplicating it.
