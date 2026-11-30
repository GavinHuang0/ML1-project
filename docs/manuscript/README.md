# English research manuscript

- [Read the manuscript on GitHub](../MANUSCRIPT.md).
- [Printable PDF](../../output/pdf/peer_communication_manuscript.pdf).
- [Editable manuscript source](source.md), with Pandoc author-date citation keys.
- [Full methodological supplement](../PROJECT_REPORT.md).
- [English translation of the supplied review](../literature/LITERATURE_REVIEW_ENGLISH.md).
- [Primary-source reference verification](../literature/REFERENCE_VERIFICATION.md).

The manuscript is an English research-paper draft, not a claim of peer review or venue acceptance. No author names, affiliations or publication venue have been invented. Its main result is the fixed eight-round communication-versus-private-revision comparison. The separately completed token-budget experiment and the proposed equal-candidate three-arm extension remain distinct.

From the repository root, use a working Python 3.10+ interpreter:

```powershell
python -m analysis.project_report_figures.render --check
python -m analysis.manuscript_figures.render --check
python -m tools.build_manuscript --check
```

All checks are read-only and make no model or network calls. Document check mode uses only Python's standard library. To rebuild the readable Markdown and PDF, place Pandoc 3.x and a LaTeX distribution providing `pdflatex` on PATH, then run:

```powershell
python -m tools.build_manuscript
```

The checked outputs were built with Pandoc 3.4 and pdfTeX from TeX Live 2024. The build applies `paper.lua` to use the source title and abstract in a conventional article layout, renders citations from the two verified BibTeX files, and preserves visible figure captions in the GitHub Markdown. It fixes the TeX source date for stable metadata. Font and TeX/Pandoc versions can still affect exact document bytes; the build manifest records source and output SHA-256 values.

Figures have their own [renderer and provenance](../../analysis/manuscript_figures/README.md). They reuse the saved report dataset at a printed width of 6.8 inches with larger lettering, without recomputing uncertainty or changing an endpoint. PNGs are embedded for compatibility; SVG versions are retained for export. Only a document rebuild is required after editing prose; figure edits require their separate regeneration and checks first.

The source Chinese PDF is not republished. Its SHA-256 and translation notes identify the supplied input. The English translation preserves its claims, including flagged inconsistencies; manuscript claims instead follow primary-source verification. This manuscript adds no model generations and leaves historical experimental code, archived data and selection locks unchanged.
