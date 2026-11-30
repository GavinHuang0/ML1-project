# Frozen-study supplementary analysis

Posthoc supplementary analysis; zero model calls. The frozen validation-selected primary remains R0. Every grid round uses communication validation only and is applied unchanged to both test arms.

Objective: E + delta * [omega * (revision tokens / frozen development reference) + (1 - omega) * (revision request seconds / frozen development reference)]. Lower is better; exact ties prefer fewer rounds.

| delta | omega | validation-selected round | validation objective | test communication accuracy | test self-revision accuracy |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 0 | R3 | 0.650000000 | 0.350 | 0.250 |
| 0 | 0.5 | R3 | 0.650000000 | 0.350 | 0.250 |
| 0 | 1 | R3 | 0.650000000 | 0.350 | 0.250 |
| 0.01 | 0 | R0 | 0.675000000 | 0.300 | 0.300 |
| 0.01 | 0.5 | R0 | 0.675000000 | 0.300 | 0.300 |
| 0.01 | 1 | R0 | 0.675000000 | 0.300 | 0.300 |
| 0.02 | 0 | R0 | 0.675000000 | 0.300 | 0.300 |
| 0.02 | 0.5 | R0 | 0.675000000 | 0.300 | 0.300 |
| 0.02 | 1 | R0 | 0.675000000 | 0.300 | 0.300 |
| 0.05 | 0 | R0 | 0.675000000 | 0.300 | 0.300 |
| 0.05 | 0.5 | R0 | 0.675000000 | 0.300 | 0.300 |
| 0.05 | 1 | R0 | 0.675000000 | 0.300 | 0.300 |
| 0.1 | 0 | R0 | 0.675000000 | 0.300 | 0.300 |
| 0.1 | 0.5 | R0 | 0.675000000 | 0.300 | 0.300 |
| 0.1 | 1 | R0 | 0.675000000 | 0.300 | 0.300 |

## Actual globally optimal validation intervals

Intervals are open; endpoints are evaluated separately. Infinity means no upper bound. Pairwise ties outside the global lower envelope are listed in break_even.csv, not treated as switches.

omega=0:
- delta in (0, 0.00811944363708): R3.
- delta in (0.00811944363708, infinity): R0.
- delta=0 (exact 0): optimal rounds [3]; choose R3.
- delta=0.00811944363708 (exact 6782662137507577/835360455799731435): optimal rounds [0, 3]; choose R0.

omega=0.5:
- delta in (0, 0.00818633729788): R3.
- delta in (0.00818633729788, infinity): R0.
- delta=0 (exact 0): optimal rounds [3]; choose R3.
- delta=0.00818633729788 (exact 1471878379811969254462/179796938026689859253725): optimal rounds [0, 3]; choose R0.

omega=1:
- delta in (0, 0.0082543423487): R3.
- delta in (0.0082543423487, infinity): R0.
- delta=0 (exact 0): optimal rounds [3]; choose R3.
- delta=0.0082543423487 (exact 108503/13144960): optimal rounds [0, 3]; choose R0.

## Pareto sets

Minimize family-balanced error, revision tokens per question and revision request seconds per question simultaneously. Shared R0 is one pooled alternative with an explicit alias.

- development, communication: communication:R0, communication:R1.
- development, self_revision: self_revision:R0, self_revision:R1, self_revision:R3.
- development, pooled: communication:R0, communication:R1, self_revision:R1.
- validation, communication: communication:R0, communication:R3.
- validation, self_revision: self_revision:R0, self_revision:R1.
- validation, pooled: communication:R0, self_revision:R1.
- test, communication: communication:R0, communication:R1.
- test, self_revision: self_revision:R0, self_revision:R1.
- test, pooled: communication:R0, self_revision:R1.

## Cost accounting and interpretation

Actual all-study cost already incurred: 3500 calls, 2,638,253 tokens, 9434.149534 summed request seconds (including loading). Shared initial generations are counted once.

curves.csv separately reports revision-only costs and total trajectory costs including initial generation. Alternative trajectories are not additive. No grid setting changes the physical cost already incurred.

## Reproducibility

The manifest binds all 21 original evidence/artifact files, frozen source/config/archive identity files, the new analysis code and configuration, and before/after snapshots. The canonical study analyzer first verifies the completed evidence, reports, frozen calibration and selection. Replay recomputes report bytes and checks all output checksums. Decimal measurement spellings are converted to exact rational arithmetic; this does not increase timer measurement accuracy.
