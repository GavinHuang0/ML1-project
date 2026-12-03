# English research manuscript

- [Read the manuscript on GitHub](../MANUSCRIPT.md).
- [Printable PDF](../../output/pdf/peer_communication_manuscript.pdf).
- [Editable manuscript source](source.md), with Pandoc author-date citation keys.
- [Full methodological supplement](../PROJECT_REPORT.md).
- [English translation of the supplied review](../literature/LITERATURE_REVIEW_ENGLISH.md).
- [Primary-source reference verification](../literature/REFERENCE_VERIFICATION.md).

The manuscript presents the original validation-selected stopping policy and the completed eight-round comparison of communication, private self-revision, and independent sampling. The joint strategy-and-depth optimization uses saved confirmation outcomes and is exploratory. The separate matched-token study evaluates a common token allowance.

From the repository root, use a working Python 3.10+ interpreter:

```powershell
python -m analysis.three_arm_results.optimize --check
python -m tools.build_manuscript --check
```

All checks are read-only and make no model or network calls. Document check mode uses only Python's standard library. To rebuild the readable Markdown and PDF, place Pandoc 3.x and a LaTeX distribution providing `pdflatex` on PATH, then run:

```powershell
python -m tools.build_manuscript
```

The checked outputs were built with Pandoc 3.4 and pdfTeX from TeX Live 2024. The build applies `paper.lua` to use the source title and abstract in a conventional article layout, renders citations from the two verified BibTeX files, and preserves visible figure captions in the GitHub Markdown. It fixes the TeX source date for stable metadata. Font and TeX/Pandoc versions can still affect exact document bytes; the build manifest records source and output SHA-256 values.

The three-arm figures use the audited aggregate results. The separate matched-token figure uses the earlier resource ledger. Their provenance is recorded in the [three-arm figure manifest](../../analysis/three_arm_results/figure_manifest.json), [optimization output](../../analysis/three_arm_results/optimization.json), and [matched-token figure manifest](../assets/manuscript/manifest.json). The article embeds PNGs. The repository also holds SVG exports.

The English translation preserves the supplied review’s claims and flags inconsistencies. The manuscript cites the verified primary records. The build works from the portable publication files, including the [audited aggregate results](../../analysis/three_arm_results/saved/summary.json).
