# Interrupted long-horizon study preserved November 23, 2026

This immutable checkpoint preserves **18,108 raw generations and 18,108 evaluated answers**, five separately recorded warmups, the frozen plan, the validation-locked selection and the failed manifest **before the clean-model-reset continuation**. All six original run files are retained as four complete files and two byte-exact chunked journals. Preservation made **zero model calls** and did not change any prompt, score, selection, response or source.

The archive contains **26 physical files totaling 197,940,830 bytes**. Fourteen new frozen input/source copies and **91 verified prior archive references** cover all **105 frozen inputs**. A [supporting server-abort evidence file](analysis/long_horizon_recovery/server_abort_evidence.json) records the diagnostic evidence without changing the checkpoint. All **543 earlier archived files** were SHA256-verified unchanged during preservation.

The failed manifest records an Ollama HTTP 500 error: `prediction aborted, token repeat limit reached`. The pending, zero-based call index **18108** is panel-02, `long-v1-algebra-07-02`, shared round 0, agent 3. No durable reply exists for that pending request; `request_outcome_uncertain` remains true. Its possible computation has **unknown cost** and must not be presented as a completed zero-cost call. Warmups remain separate from the 18,108 scored study generations.

## Large-journal preservation

The original answers journal exceeds GitHub's 100 MiB file limit. Both journals are therefore stored as ordered binary chunks, each at most **32 MiB**, without compression, text conversion or line rewriting:

| Logical original file | Original bytes | Records | Chunks |
| --- | ---: | ---: | ---: |
| `answers.jsonl` | 107,463,435 | 18,108 | 4 |
| `generations.jsonl` | 89,792,082 | 18,108 | 3 |

The [inventory](SHA256_INVENTORY.json) lists each physical `.chunk` file's size and SHA256 under `files`. These filenames are not covered by the repository's `*.bin` ignore rule, and Git attributes preserve their bytes without text conversion. The inventory's `chunked_sources` entries list the original logical path, full original size and SHA256, exact LF record count, terminal-newline status and ordered chunk entries. Chunks can split a JSON record or UTF-8 character; concatenate their **binary bytes in the listed order** before interpreting the restored journal. Each reconstructed byte stream matches its original manifest checkpoint hash. The unchunked large journals are intentionally absent from this archive.

The archive verifier streams the ordered chunks without writing a reconstructed copy. It verifies the reconstructed full SHA256, total bytes, LF count and final newline, in addition to each individual chunk's hash and size. Traversal paths, reused chunks, unlisted chunks, oversized chunks and mismatched metadata are rejected.

Runtime locks, pause markers and caches are excluded. This README and the generated inventory are excluded from the 26-physical-file count. No recovery helper is included in this pre-amendment checkpoint. Run `python -m tools.archive_project_history --check` from the workspace root to verify all seventeen snapshots, referenced inputs, reconstructed journals and the local model backup without inference, downloads or writes.
