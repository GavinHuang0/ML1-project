# Manuscript figures

These four figures reuse the numeric dataset in `docs/assets/project_report/figure_data.json`, whose provenance is documented beside that file. They change the presentation for a manuscript printed at 6.8 inches wide. The renderer makes no model calls, performs no new statistical tests, changes no endpoints, and writes only `docs/assets/manuscript/`.

Use a working Python 3.12+ interpreter from the repository root. The renderer first loads the optional isolated packages in `.venv/report_plot_packages`, already used for the report figures. To install those dependencies in a fresh workspace, use the existing report requirements:

```powershell
python -m pip install --target .venv/report_plot_packages -r analysis/project_report_figures/requirements.txt
python -m analysis.manuscript_figures.render
python -m analysis.manuscript_figures.render --check
```

Replace `python` with the configured bundled interpreter's full path when necessary. Python 3.12.14, Matplotlib 3.10.7 and NumPy 2.5.5 produced these outputs. PNGs are 300 dpi and SVGs preserve text. The renderer fixes the SVG hash salt, omits the SVG date, and normalizes SVG line endings and trailing whitespace. Exact graphic bytes can depend on the rendering environment.

The standard-library-only `--check` verifies the source dataset, renderer and this README by SHA-256; the extracted numeric dataset; and all eight graphic outputs. It also checks the outcome denominators, count/accuracy agreement, shared initialization, R8 outcome partitions and fresh resource totals. Check mode writes no files and does not import plotting packages.

The plots are descriptive. The two trajectory panels and warm time panels reuse the same saved responses. Resource bars show additional cold-run work and exclude shared initialization. The outcome-composition bars retain a common 160-outcome denominator and label observed counts. Main-text captions carry experimental roles, uncertainty, timing limitations and the difference between plurality and majority.

For byte-identical checkout of generated assets, the repository should include this Git attribute:

```gitattributes
docs/assets/manuscript/** -text
```
