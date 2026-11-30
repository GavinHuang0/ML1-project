# Three-arm fixed-candidate sample-size plan

Planning only: zero new model calls; all inputs are archived or this planning script.

Fix **96 fresh structural groups**, 24 in each of four families, with two numerical variants per group and three fixed panels. This gives **192 questions, 576 question-panel outcomes per endpoint and 72,000 physical generation calls**. All are confirmation questions; no new validation, round selection or outcome-based stopping is planned.

The practical effect magnitude is **5 percentage points**. The choice prioritizes clustered precision and feasible authoring of fresh structures; it does **not** promise 80% power for that difference. A nonsignificant result would not establish equivalence.

The archived current-R8 communication-minus-self comparison has effective within-family group SD 0.1835. Resampling retains each entire group vector: both variants, both old fixed panels, arms, voters and R0–R8. Family-centered contrast residuals remove the archived effect, and variance-inflated scenarios use SD .25 and .30. The third panel receives no assumed variance-reduction credit. No independent-arm response distribution is invented.

| Assumed group SD | 95% normal half-width at 96 groups | 5pp normal power | 5pp resampling power | 10pp normal power |
|---|---:|---:|---:|---:|
| 0.1835 | ±3.67pp | 76.1% | 75.5% | 100.0% |
| 0.2500 | ±5.00pp | 50.0% | 47.9% | 97.5% |
| 0.3000 | ±6.00pp | 37.2% | 36.5% | 90.4% |

Power uses a two-sided .05 known-variance normal cutoff. Resampling uses 20,000 family-stratified whole-group draws per group count, with maximum Monte Carlo standard error 0.36 percentage points. These are planning sensitivities rather than power or coverage guarantees for future percentile-bootstrap intervals. The JSON also includes .025-alpha sensitivity, null rejection rates, centered empirical error intervals and all retained archived group vectors.

| Fresh groups | Questions | Calls, 3 fixed panels | SD .25 half-width | SD .30 half-width | Warm returned-call proxy |
|---:|---:|---:|---:|---:|---:|
| 40 | 80 | 30,000 | ±7.75pp | ±9.30pp | 7.0 hours |
| 64 | 128 | 48,000 | ±6.12pp | ±7.35pp | 11.1 hours |
| 96 | 192 | 72,000 | ±5.00pp | ±6.00pp | 16.7 hours |
| 144 | 288 | 108,000 | ±4.08pp | ±4.90pp | 25.0 hours |
| 192 | 384 | 144,000 | ±3.54pp | ±4.24pp | 33.4 hours |
| 284 | 568 | 213,000 | ±2.91pp | ±3.49pp | 49.4 hours |

At SD .25/.30, reaching at least 80% normal-approximation power for a 5pp difference would require respectively 200/284 balanced groups. The 144-group alternative improves precision but costs 108,000 calls and still falls short of 80% power at both inflated SDs.

Warm cost uses archived mean C45 + S45 − shared5 + independent40. Forty independent requests are priced as eight archived R0 panels. This estimates serial operational work, with no claim about deployment latency or unknown incident costs. The archived aborted shared R0 request has unknown time/tokens, so the projection uses returned calls only.

The independent-arm contrasts have no empirical variance estimate here. No joint-superiority power claim follows. All three new fixed panels remain part of each sampled group; results condition on these panels. Fresh structures can have greater variance or shared primitives, so empirical planning can be optimistic.

Reproduce from the repository root with `python -m analysis.three_arm_design.size_plan --check`. This check reads sources and compares both artifacts without writing files or making model calls. Full source SHA-256 bindings and limitations are recorded in `size_plan.json`.
