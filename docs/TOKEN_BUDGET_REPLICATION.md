# Two additional seed panels for the three-arm design

**Completion:** both new panels are complete and the canonical audit reproduces their raw/evaluated records and aggregate reports: panel-02 855 calls, panel-03 856, total 1,711. Primary new-only accumulated-pool accuracy is self-revision 32.5% versus communication 22.5% and independent sampling 22.5%. [Results and interpretation](TOKEN_BUDGET_REPLICATION_RESULTS_V1.md). No inference remains; use the `-AnalyzeRun` command below. Launch/resume instructions document the original procedure.

Prepared November 21, 2026. This separately versioned extension runs **panel-02 and panel-03** of the [matched-token-budget procedure](TOKEN_BUDGET_PILOT.md). The [original 844-call pilot](TOKEN_BUDGET_RESULTS_V1.md) remains preserved as panel-01. Setup and verification make **zero real-model calls**.

**Runtime amendment before inference:** Ollama automatically updated from 0.40.16 to **0.40.17** before the replication began. The original preflight correctly rejected that mismatch before creating a replication directory. Read-only server metadata confirms the exact selected model digest is unchanged. The [replication-only environment amendment](../config/token_budget_replication_environment.json) now pins both new panels to exactly 0.40.17, with unchanged hardware, model, prompts, token allocation, calculator and scoring. The original environment and results retain their actual 0.40.16 identity. Comparisons of new panels with the original are therefore **cross-runtime descriptive evidence**; differences cannot be attributed solely to random seeds. The new-only primary compares arms under the same 0.40.17 runtime.

## Run both panels

With the selected model available through Ollama:

```powershell
Set-Location D:\ML1-project
.\tools\run_token_budget_replication.ps1
```

This runs panel-02 and then panel-03 sequentially. No performance-based early stop or panel replacement is allowed. The command shows the active panel and its approximate token-work progress/ETA. Based on the original run, plan for roughly **75 minutes and 0.84 million tokens for both**, with actual expenditure depending on generated lengths and adaptive targets. This is an estimate, not a fixed call/token/time cap.

Preview both plans without contacting Ollama or creating a result directory:

```powershell
.\tools\run_token_budget_replication.ps1 -DryRun
```

Press Ctrl+C once to stop after the active reply is durably saved. Resume the entire replication with:

```powershell
.\tools\run_token_budget_replication.ps1 -Resume
```

Resume audits both child folders, skips a completed panel and continues the incomplete panel at its next unsaved request. A completed panel is never regenerated. A second Ctrl+C forces interruption. From another terminal, `-Pause` requests a cooperative bundle pause; the active child also observes that marker.

After both finish, verify raw evidence, scheduling, per-panel reports and the aggregate without inference:

```powershell
.\tools\run_token_budget_replication.ps1 -AnalyzeRun results/token-budget-replication/windows-v1
```

The launcher finds Python 3.10+ and accepts `-Python C:\path\to\python.exe`. `-Timeout` changes only the transport timeout (default 600 seconds). `-OutputDir` selects a new bundle beneath `results/token-budget-replication`; repeat it when resuming. Changing directories does not create another seed panel: only the two declared panel identities may run. Do not edit the original pilot runner/configuration to obtain fresh seeds.

## What stays fixed

Both panels use the original twenty inspected development questions, five per family and twelve structural groups. They measure stochastic stability on those structures, not fresh structural generalization. There is no validation/test inference or new model selection.

The model remains **Llama3.2:3b**, digest `a80c4f17acd55265feec403c7aef86be0c25983ab279d83f3bcd3abbcb5b8b72`; both new panels use Ollama **0.40.17**; temperature 0.7; output cap 1,024; context 16,384; keep_alive=0. The original explanation/expression system instructions, strict two-field schema, exact-rational calculator, eligibility/range checks, exact scoring and tie-abstention rule are unchanged. The build-26300 hardware is identical to the [original environment](../config/token_budget_environment.json); the [new environment](../config/token_budget_replication_environment.json) permits only the declared runtime version change. Further hardware/model/runtime/source drift is rejected.

Each panel generates **100 fresh initial responses**, five per question, shared exactly across its three arms. No original answers are imported and no responses are shared between panels. Thus the replication generates 200 new initial responses in total.

| Arm | Information for each new request |
| --- | --- |
| Communication | Own response plus all four peers from its immediately preceding complete panel |
| Self-revision | Own response from its immediately preceding complete panel only |
| Fresh independent sampling | Original question and original initial system instruction only |

History remains the immediately preceding panel. Accumulated candidates enter the terminal voter, not the model context. Private reference answers, correctness flags, collective feedback and budget state never enter model prompts.

For each question **within each panel**, collect five new replies per arm, set **Bq = max(6,000, all three first-five additional input-plus-output token costs)**, and let each arm continue until it reaches or crosses Bq. The crossing reply is retained and charged. A final later panel may be partial; any revision within it still uses the preceding complete snapshot. Target adaptation uses token cost only, not correctness, eligibility or agreement. Targets can differ between seed panels because reply lengths differ; the allocation *rule* is fixed.

All three arms use the same primary plurality over **their shared five initial candidates plus every own new candidate**. Repeated answers contribute repeated votes, including correlated revisions. Secondary first-new-panel and latest-complete-panel endpoints match the original pilot. Initialization is counted once physically per panel and equally in logical arm costs.

The 10% aggregate additional-spending diagnostic, per-question overshoot reporting, 80-new-call-per-arm/question abort guard, output-cap failure admission, no repairs and no automatic retries are unchanged. An underfilled safety-bound stop is incomplete, not a successful experiment. An unreturned request retains unknown costs and prevents a fully accounted matched-spending claim.

## Seeds and panel identity

The new namespaces are frozen in [token_budget_replication.json](../config/token_budget_replication.json):

- `matched-token-budget-development-v1-replication-v1:panel-02`
- `matched-token-budget-development-v1-replication-v1:panel-03`

Generation seeds remain matched across the three arms at a question/round/agent position. Generation and peer-routing seeds differ between the two new panels and the original. An exhaustive audit checks **10,200 potential seed positions**, including conservative unused round-zero routing positions, and rejects any collision. Each panel's raw/evaluated records and manifests carry its panel ID. Cross-panel snapshots or copied replies are rejected on canonical replay.

Seed namespaces, their resulting stochastic outputs/peer order, explicit audit identity, and the prospective 0.40.16-to-0.40.17 runtime amendment change. Numerical procedures remain fixed. No global monkeypatch or mutation of the frozen pilot is used. The immutable historical profile remains 0.40.16; effective execution identity is explicitly 0.40.17 in the new manifests, reports and resume checks. The new per-panel runner preserves raw-first durable checkpoint/recovery behavior in a separate package.

## Prespecified replication analysis

The original result motivated this replication. Accordingly:

- **Primary evidence uses only the two new panels**, with equal panel weighting of family-balanced collective accuracy at the budget endpoint. Report all three paired arm contrasts, each panel's result, positive/tied/negative contrast counts and observed between-panel spread.
- **Structural bootstrap draws resample whole groups within family and preserve both panels together.** They retain all numerical variants and both seed outcomes for each sampled structure. The forty question-panel outcomes are not treated as forty independent questions. The intervals describe structural uncertainty conditional on these two panels; two seed panels do not establish a precise population distribution over seeds.
- **Original plus both new panels is a separate descriptive view.** It includes all three equally, but is not labeled a new three-panel confirmation or used to replace the new-panel primary. It now spans 0.40.16 and 0.40.17, so original-versus-new differences conflate seed and runtime effects. No new confidence interval is asserted for that retrospectively motivated all-three view.
- **The original three self-only gains are a descriptive recurrence check.** Rectangle perimeter, mixture and average speed with a pause were selected after seeing panel-01. Every question remains in the replication primary, regardless of whether these gains recur.
- Report token matching and unknown costs **for each panel and across both**. Cancellation in pooled totals cannot turn a panel that misses the declared tolerance into a matched-spending success. Count shared initialization once per panel. Historical original costs are separate from new replication expenditure.

The fixed first-new-panel diagnostic remains a matched-call mechanism comparison distinct from the token-policy endpoint. Pooled individual rates and later retention comparisons remain descriptive because candidate counts, dependence and preceding risk sets differ.

There is no automatic winner adoption, retuning, seed replacement, extra panel triggered by unfavorable results, or held-out progression. After both declared panels, inspect stability and decide whether a separately frozen fresh-structure confirmation is warranted. The original full study's validation-selected R0 primary remains unchanged.

## Outputs and preservation

Default layout:

```text
results/token-budget-replication/windows-v1/
  replication-manifest.json
  panel-02/
    run-manifest.json
    generations.jsonl
    answers.jsonl
    summary.json
    comparisons.csv
    per_question.csv
  panel-03/
    ...same six files...
  replication-summary.json
  replication-comparisons.csv
  replication-per-question.csv
```

The bundle freezes both panel plans and original archive identity before inference. The final aggregate binds the verified new child manifests and summaries by SHA256, plus the original preserved evidence. Canonical audit reproduces the child reports from raw replies before reproducing the aggregate. A bundle checkpoint may lag a completed child after interruption; resume reconciles the verified evidence and skips the completed child.

The original operational run, all 67 original bound inputs and all older archives remain byte-identical. The original archived summary is read only for the descriptive reference; its raw replies do not enter a new panel. New evidence stays under its own namespace and can be archived after completion.

Implementation: [protocol](../experiments/token_budget_replication/protocol.py), [panel runner](../experiments/token_budget_replication/panel_runner.py), [bundle runner](../experiments/token_budget_replication/runner.py), [analysis](../experiments/token_budget_replication/analysis.py), [configuration](../config/token_budget_replication.json), [launcher](../tools/run_token_budget_replication.ps1).
