# Operational experiment evidence

The [eight-round warm-model study](../docs/LONG_HORIZON_RESULTS_V1.md) is complete and audited at `long-horizon-study/windows-v1`: **20,400** raw/evaluated calls and six preloads. Current-round R8 gives C26/S28 of160 repeated confirmation outcomes; accumulated R8 gives C28/S39. The primary interval crosses zero. All original report bytes reproduce; the [completed archive](../archive/2026-11-23-long-horizon-results-v1/README.md) includes exact journal chunks, source references and the successful reset receipt. One aborted shared-R0 request retains unknown absolute cost; the zero-penalty selector tie discrepancy is recorded in a separate posthoc audit. No experimental calls remain. Use `.\tools\run_long_horizon_study.ps1 -AnalyzeRun results/long-horizon-study/windows-v1` for verification.

The [fresh-template confirmation](../docs/FRESH_STRUCTURE_RESULTS_V1.md) is complete and audited in `fresh-structure-study/windows-unicode-v2`: **3,313 + 3,277 = 6,590** unique physical calls; both panels and aggregate reports reproduce. Pooled self and independent each solve **39/160** repeated question-panel outcomes versus communication **34/160**. The self-versus-independent development advantage did not generalize and no superiority claim passes. Verify without inference using `.\tools\resume_fresh_structure_study.ps1 -AnalyzeRun`. The [transport amendment](../docs/FRESH_STRUCTURE_UNICODE_RECOVERY.md) imports 6,488 calls and adds 102; the original failed bundle remains unchanged in its [archive](../archive/2026-11-22-fresh-structure-interrupted-v1/README.md).

The [two additional seed panels](../docs/TOKEN_BUDGET_REPLICATION_RESULTS_V1.md) are complete and audited at `token-budget-replication/windows-v1/{panel-02,panel-03}`: 855 and 856 calls, both pinned to Ollama 0.40.17. New-only primary accuracy is self-revision 32.5%, communication 22.5% and independent 22.5%. The original 0.40.16 evidence is unchanged and enters only the all-three descriptive view. [Procedure and read-only audit](../docs/TOKEN_BUDGET_REPLICATION.md)

The [matched-token-budget pilot](../docs/TOKEN_BUDGET_RESULTS_V1.md) is complete at `token-budget-pilot/windows-v1`: all 844 raw/evaluated calls and report bytes reproduce. Accumulated-pool accuracy is self-revision 8/20, communication 5/20 and independent sampling 5/20, with a 5.27% maximum aggregate additional-token gap. These are inspected-development results; no automatic winner selection or validation/test progression occurred. [Procedure and read-only audit](../docs/TOKEN_BUDGET_PILOT.md)

Both expression pilots are complete and audited: `expression-fidelity-pilot/windows-v1` (200 calls) and `fault-identification-pilot/windows-os26300-v2` (1,300 calls). The original fault parent remains paused at `fault-identification-pilot/windows-v1` (900 calls); the child preserves that exact prefix and adds all 400 planned calls under an explicit Windows-build amendment. [Results, examples and decisions](../docs/EXPRESSION_PILOT_RESULTS_V1.md) · [Continuation provenance and timing limits](../docs/FAULT_PILOT_OS_CONTINUATION.md)

The two pilots use 1,500 unique physical calls in total; imported prefix records count once. Structured construction and the fault requirement are not adopted. [Separate designs, budgets and read-only audit commands](../docs/EXPRESSION_AND_REVISION_PILOTS.md)

The completed [saved-data full-study supplement](../docs/FULL_STUDY_SUPPLEMENT_V1.md) is under `results/full-study-supplement/`: quantitative `study-v2-v1`, qualitative `annotations-v1` and standalone `figures-v1`. These have separate manifests, add zero experimental model generations, and preserve the original primary selection. [Methods and read-only replay](../docs/FULL_STUDY_SUPPLEMENT_METHODS.md)

The completed full-study v2 is in `results/full-experiment/study-v2`: 100 questions, 3,500 audited generations and all three phase reports reproduced. Validation selected R0 before test; its held-out accuracy is 12/40 in both shared-initial branches. Secondary R3 gives communication 14/40 versus self-revision 10/40. [Results and interpretation](../docs/FULL_STUDY_RESULTS_V2.md) · [Frozen procedure and audit](../docs/FULL_EXPERIMENT.md) · [Archive](../archive/2026-11-19-full-study-v2/README.md)

The completed and audited architecture runs are `results/five-agent-pilot/windows-v1` (five agents/all four peers, 420 calls) and `results/sparse-peer-pilot/windows-v1` (ten agents/two sampled peers, 840 calls). Each includes a matched self-revision control on the twelve inspected development cases. Five-agent R3 gives 3/12 versus 3/12; sparse R3 gives 2/12 versus 3/12. [Results and full-study decision](../docs/ARCHITECTURE_RESULTS_V1.md) · [Frozen procedures and audit commands](../docs/ARCHITECTURE_PILOTS.md)

The completed and audited confirmation is in `results/confirmation-pilot/windows-v1`: twelve development questions, 840 unique calls with shared initialization, then all three voters and both stopping rules plus fixed-round controls. [Results and full-study decision](../docs/CONFIRMATION_RESULTS_V1.md) · [Frozen procedure and audit command](../docs/CONFIRMATION_PILOT.md)

The completed and audited offline voting/stopping comparison is in `results/offline-comparison/pilot-v1`, with a [byte-preserved archive](../archive/2026-11-18-offline-policies-v1/README.md). It replays the completed recovery traces with zero model calls. [Results and next-stage recommendation](../docs/OFFLINE_POLICY_RESULTS_V1.md) · [Command and candidate definitions](../docs/OFFLINE_POLICY_COMPARISON.md)

The current explicit recovery writes to `results/communication-pilot/windows-v2` by default. It preserves and audits failed v1's 146 raw responses, records its truncated response as ineligible without retry, and makes 334 more calls under the same generation settings. [Current commands and procedure](../docs/COMMUNICATION_RECOVERY.md)

| Location | Status |
| --- | --- |
| `token-budget-replication/windows-v1/` | Complete and audited: two new 0.40.17 panels, 1,711 calls, all child/aggregate reports reproduce; new-only self 13/40 versus communication 9/40 and independent 9/40 repeated question-panel outcomes |
| `token-budget-pilot/windows-v1/` | Complete and audited: 844 calls, common cost-only targets, same accumulated-candidate plurality; self8/20 versus communication5/20 and independent5/20; maximum aggregate additional-token gap 5.27% |
| `expression-fidelity-pilot/windows-v1/` | Complete and audited: 200 calls; current format 20/100 individual and 4/20 collective correct, indexed construction 0/100 eligible |
| `fault-identification-pilot/windows-v1/` | Preserved paused 900-call pre-OS-change checkpoint; not the completed result |
| `fault-identification-pilot/windows-os26300-v2/` | Complete and audited: 1,300 calls including exact 900-call prefix and 400-call amended suffix; no R1 collective gain from requiring a fault |
| `five-agent-pilot/windows-v1/` | Completed and audited: 420 calls, R3 communication 3/12 and self-revision 3/12; eight round summaries, 96 question rows |
| `sparse-peer-pilot/windows-v1/` | Completed and audited: 840 calls, R3 communication 2/12 and self-revision 3/12; eight round summaries, 96 question rows |
| `confirmation-pilot/windows-v1/` | Completed and audited: 840 calls, 36 comparisons, 432 decisions; plurality R3 communication 1/12 versus self-revision 4/12; no policy selected |
| `offline-comparison/pilot-v1/` | Completed and audited exploratory replay: 36 policy/branch rows, 288 question decisions, zero new calls; no winner selected |
| `communication-pilot/windows-v1/` | Failed original pilot: 146 raw responses, 145 evaluated; original evidence remains unchanged |
| `communication-pilot/windows-v2/` | Current explicit recovery: all 146 existing revisions plus 334 new calls, shared initial panel, amended manifest and summary |
| `format-followup/windows-v2/` | Completed 320-call format follow-up; selected parent for the current pilot |
| `followup-pilot/windows-v1/` | Completed 160-call baseline-JSON versus schema comparison |
| [baseline/](baseline/README.md) | Preserved single-agent historical reference, not a newly generated result |
| `windows-checkout-backup-*/` | Original configuration-byte backups from checkout normalization |
| `full-experiment/study-v2/` | Complete and audited: root study manifest, phase journals/reports, frozen calibration and validation selection; all 3,500 fresh calls saved |

Completed Windows runs have immutable copies under [the November 17 archive](../archive/2026-11-17-development-pilots/README.md). Operational originals remain in place because the audit/import manifests retain absolute paths. Do not move, edit, or overwrite parent evidence. Earlier experiments are indexed in [the archive catalog](../archive/README.md); original archives remain unchanged.

New runs remain local and ignored by Git until deliberately archived. Preserve the entire run folder, including raw responses, evaluated records, shared initial evidence, configuration/provenance snapshots, checkpoints, and summaries. Cooperative pause/resume skips durable calls and excludes pause hours. Offline analysis rechecks prompts, hashes, calculator evaluation, and scores without contacting Ollama.
