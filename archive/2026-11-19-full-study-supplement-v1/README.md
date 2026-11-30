# Full-study supplement preserved on November 19, 2026

This immutable snapshot preserves **37 original files**: sixteen quantitative outputs, five annotation outputs, five figure outputs, five supplementary implementation files, two source-linked qualitative review inputs, two focused test files, and two methods/results documents. Every original and copied byte is SHA256-checked. The generated README and inventory are excluded from the original-file count.

This is a **posthoc supplement with zero model calls**. It does not change the completed study, its frozen calibration or validation selection, any score, source/configuration file, raw generation, or earlier archive. The [inventory](SHA256_INVENTORY.json) resolves **79 distinct manifest-bound input paths**. Nine are copied supplementary sources/reviews/quantitative inputs; **70 verified references** resolve the original study's 21 evidence/artifact files and 49 frozen source/input files through earlier immutable archives. Raw study journals, the roughly 36 MB original study snapshot, and model weights are not duplicated here.

| Preserved material | Contents |
| --- | --- |
| [Quantitative report](results/full-study-supplement/study-v2-v1/report.md) and [summary](results/full-study-supplement/study-v2-v1/summary.json) | All development/validation/test round curves; fifteen penalty settings; revision-only and total trajectory costs; actual cost already incurred; canonical audit and unchanged before/after source identities |
| [Pairwise break-even table](results/full-study-supplement/study-v2-v1/break_even.csv), [global intervals](results/full-study-supplement/study-v2-v1/optimal_intervals.csv), and [tie endpoints](results/full-study-supplement/study-v2-v1/optimal_endpoints.csv) | Exact rational arithmetic distinguishes pairwise ties from globally optimal switches on the nonnegative penalty domain |
| [Pareto table](results/full-study-supplement/study-v2-v1/pareto.csv) | Error, revision tokens and revision request time, separately by phase/arm and pooled alternatives; shared R0 is one pooled alternative with an explicit alias |
| [Annotated cases](results/full-study-supplement/annotations-v1/annotated_cases.md), [structured annotations](results/full-study-supplement/annotations-v1/annotations.json), and [transitions](results/full-study-supplement/annotations-v1/transitions.csv) | One first-ID question from each of twenty test structural groups, covering 700 unique saved generations, with selected detailed annotations and separate all-test transition counts |
| [Penalty sensitivity figure](results/full-study-supplement/figures-v1/penalty_sensitivity.png) and [Pareto figure](results/full-study-supplement/figures-v1/pareto_frontiers.png) | Four figure files, PNG and SVG for each plot, plus a checksum-bound figure manifest |
| [Results interpretation](docs/FULL_STUDY_SUPPLEMENT_V1.md) and [methods](docs/FULL_STUDY_SUPPLEMENT_METHODS.md) | Supplementary design, equations, findings, limits and reproducibility commands |
| [Supplement implementation](experiments/full_study_supplement/), [review inputs](analysis/full_study_v2_annotations/), and [tests](tests/) | Exact analyzed source/review bytes and focused checks; no copied generation client or changed scorer |

The objective uses family-balanced error plus delta times a mixture of revision tokens and revision request seconds normalized by the **frozen development references**. Omega is the token weight. Communication validation alone selects the round for each setting; that round is applied unchanged to **both test arms**. All sensitivity evaluations are explicitly supplementary. The frozen primary remains **R0**, with 12/40 correct in each test branch.

Across omega = 0, 0.5 and 1, delta = 0 selects R3, and every positive grid value (0.01, 0.02, 0.05, 0.1) selects R0. The global switch from R3 to R0 occurs at delta approximately **0.008119443637, 0.008186337298 and 0.008254342349**, respectively. Exact switch ties prefer R0. The R1/R2 pairwise ties do not create additional globally optimal intervals. Under the zero-penalty supplementary selection, test R3 accuracy is 14/40 for communication and 10/40 for self-revision; positive grid penalties apply shared R0, 12/40 each. These are not test-selected rounds.

Validation communication has Pareto-efficient R0 and R3. Pooling arm-round alternatives yields R0 and self-revision R1 for both validation and test. Shared R0 is counted once as an alternative. Three-metric Pareto dominance is descriptive; it does not replace the frozen validation objective or retune the test analysis.

The study's already incurred physical cost remains **3,500 model calls, 2,638,253 tokens and 9,434.149534 summed request seconds**, including loading and counting shared initial generations once. A hypothetical earlier stopping choice does not recover that completed cost. Revision-only objective costs exclude initial generation; total trajectory costs include it. Request seconds are not whole-study wall-clock duration.

Qualitative labels are assistant-assisted interpretations of saved explanations and expressions. No human inter-rater reliability is established. Detailed examples are deliberately selected within the fixed question panels and are not population error-rate estimates. All-test transition counts remain descriptive and dependent across agents/rounds. Exact previous-peer value agreement does not establish copying or causation. Illustrative corrections calculate to the existing exact reference; they are not tested interventions or repaired model outputs.

The inventory records the before/after SHA256 identities of **all 350 older archive files**, including local optional model backup blobs; every older archive byte remained unchanged. Operational input paths also remain in place. Historical absolute path strings inside saved manifests are preserved as data, with source-to-archive resolution supplied by the inventory.

The operational read-only quantitative and annotation replays passed, and figure source/output checksums verified. The archive checker verifies the copied originals and all referenced earlier-archive members without inference:

```powershell
python -B tools/archive_project_history.py --check
```

Use the same working Python interpreter as the study launcher if `python` is unavailable. See the [archive index](../README.md) and [completed study archive](../2026-11-19-full-study-v2/README.md). The operational supplementary commands require the saved original paths; the archive preserves their bytes and complete source bindings rather than rewriting manifests.
