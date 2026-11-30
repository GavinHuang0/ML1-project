# Completed long-horizon study preserved November 23, 2026

This snapshot preserves **29 physical files totaling 227,390,328 bytes** from the completed **20,400 durable study generations and 20,400 evaluated answers**, six separately recorded warmups, the frozen plan, validation-locked selection and all three final reports. It includes the [clean-model-reset recovery receipt](results/long-horizon-study/recovery-repeat-reset-v1/recovery.json), frozen recovery sources and seven long-horizon test modules. Analysis and preservation made **zero model calls**.

The continuation retained the first **18,108 saved generations and answers byte for byte**, then added **2,292 durable calls**. The [interrupted checkpoint](../2026-11-23-long-horizon-interrupted-v1/README.md) remains unchanged. The receipt records one empty selected-model unload, followed by the unchanged original runner resuming the same pending question, seed and request content. It records no automatic retry loop and no edited original experiment source.

One earlier HTTP 500 abort has **unknown token and time cost**. The completed manifest retains that request in its uncertainty history, and the saved summary correctly reports incomplete total and warm-policy cost accounting. Durable study responses record **17,936,767 tokens**; these measured totals exclude the unreturned request's unknown work. Six warmups and the reset maintenance overhead remain separately scoped. Completion does not turn the aborted request into a zero-cost response.

The [inventory](SHA256_INVENTORY.json) covers **105 original frozen inputs and four recovery inputs**, through three new recovery-source copies and 106 verified source references. Twelve further prior-archive references bind the interrupted checkpoint and its inventory, giving **118 prior references** overall. All **571 earlier archived files** were SHA256-verified unchanged during preservation.

The [results interpretation](docs/LONG_HORIZON_RESULTS_V1.md), [posthoc audit code](analysis/long_horizon_results/audit.py), [saved audit output](analysis/long_horizon_results/audit.json) and its tests are included. The audit makes exact utility ties and confidence-interval boundary behavior explicit. It preserves the original reports and validation-locked decisions; its additional diagnostics do not replace the frozen primary analysis or repair recorded model responses.

## Byte-exact journal chunks

Both completed journals are preserved in ordered binary `.chunk` files, each at most **32 MiB**:

| Logical original file | Original bytes | Records | Chunks |
| --- | ---: | ---: | ---: |
| `answers.jsonl` | 121,024,346 | 20,400 | 4 |
| `generations.jsonl` | 101,144,149 | 20,400 | 4 |

The inventory records each physical chunk's size and SHA256, plus each reconstructed journal's full size, SHA256, LF count and terminal-newline status. Its `imported_prefix` metadata also records the exact original 18,108-record prefix size and SHA256. The verifier streams the ordered bytes to check the complete journal and imported prefix without creating reconstructed files. Text conversion, record rewriting and compression are absent. Chunks can split a JSON record or UTF-8 character; concatenate their **binary bytes in the listed order** before parsing a restored journal.

The `.chunk` filenames avoid the repository's `*.bin` ignore rule and use `-text` Git attributes. Every preserved physical file is below GitHub's 100 MiB limit. Runtime locks, pause markers and caches are excluded. This README and the generated inventory are excluded from the 29-physical-file inventory. Run `python -m tools.archive_project_history --check` from the workspace root to verify all eighteen snapshots, referenced inputs, reconstructed journals, imported prefixes and the local model backup without inference, downloads or writes.
