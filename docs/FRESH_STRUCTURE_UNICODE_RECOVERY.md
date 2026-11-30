# Fresh-study Unicode continuation

**Complete and audited November 23, 2026:** 6,590 durable calls, including 102 new continuation calls. All child and aggregate reports reproduce. Use `-AnalyzeRun` for read-only verification; no inference remains. See [results and interpretation](FRESH_STRUCTURE_RESULTS_V1.md). The procedure below records the recovery prepared before those calls.

Prepared November 22, 2026 after the original runner stopped with `UnicodeEncodeError` while preparing panel 2 call index 3175. This was a transport failure before dispatch, with no missing response or uncertain request.

The original bundle in `results/fresh-structure-study/windows-v1` remains unchanged. Panel 1 completed 3,313 calls. Panel 2 saved 3,175 raw replies and exactly 3,175 evaluated answers. All 6,488 durable calls are imported once into the continuation; copying them does not create additional experimental observations or token expenditure. The interrupted bundle and all 89 frozen inputs are preserved by [the dated archive](../archive/2026-11-22-fresh-structure-interrupted-v1/README.md).

## Cause and amendment

Panel 2 initial answer index 388, agent 3 on `fresh-v1-units-09-02`, contains two lone `U+DEDE` surrogate code units in its explanation. The model returned these as JSON escapes, which the raw and evaluated journals can preserve. When the explanation was inserted into a revision payload, the existing `ensure_ascii=False` serialization produced characters that UTF-8 cannot encode. The original context admission check raised before a new request was sent.

The [versioned adapter](../experiments/fresh_structure_study/unicode_continuation.py) escapes only `U+D800` through `U+DFFF` in outgoing message text as literal JSON `\uXXXX` sequences, then applies the unchanged context admission check. Valid Unicode, including mathematical symbols and emoji, is byte-for-byte identical. Parsing the amended revision JSON reconstructs the same stored explanation and expression. The model sees an escaped representation of otherwise unencodable content; this narrowly scoped transport amendment is recorded explicitly rather than described as identical input text for affected requests.

The adapter preserves saved evidence, the numerical scorer, model digest, Ollama pin, sampling settings, seed schedule, peer selection, candidate history, voter and token allocation. Actual returned input/output token counts are charged by the original budget rule, including any effect of the escapes. It does not replace the malformed character with an inferred mathematical symbol, correct expressions, invalidate a saved response, retry a durable call or change references. Only subsequent prompts that contain surrogate code units are affected. The separate continuation report lists every affected returned request by arm and question.

The [amendment configuration](../config/fresh_structure_unicode_continuation.json) pins all ten parent result files. The continuation sidecar binds the amendment, adapter and new launcher; both the study and incomplete child manifests pin that sidecar. Every dispatch checks the original frozen inputs, recovery sources, parent hashes, imported byte prefixes, completed panel bytes and inherited execution segments. The original source files and source inventories are untouched. Preparation uses a staging directory and publishes the new directory after validation.

## Resume

The continuation has been prepared in `results/fresh-structure-study/windows-unicode-v2`. With Ollama running, use:

```powershell
Set-Location D:\ML1-project
.\tools\resume_fresh_structure_study.ps1 -Resume
```

This audits the copied evidence, skips all completed panel 1 inference, and starts with panel 2 call index 3175. The original progress bar and ETA remain available. The percentage estimates token work rather than a fixed number of remaining requests.

Use this new launcher for later resumptions and audits. The frozen original launcher remains available to reproduce the original run and its failure.

```powershell
.\tools\resume_fresh_structure_study.ps1 -Pause
.\tools\resume_fresh_structure_study.ps1 -AnalyzeRun
```

The audit is read-only and uses no model inference. A completed continuation can recover a pending continuation report using `-Resume` without generating additional replies. The launcher also accepts `-Python`, `-Timeout` and `-OutputDir`. `-Prepare` is for creating a fresh, separately named recovery copy when needed; it must not overwrite an existing continuation.

Primary study reports retain their original definitions. The extra `unicode-continuation-summary.json` records imported versus new calls and affected requests. Report the transport amendment when interpreting results, particularly any arm differences on the affected heat-equilibrium question. Do not exclude that question or retune the primary after observing outcomes.
