# Project report figures

These five descriptive scientific figures read three versioned archived summaries and the exact-arithmetic endpoint audit. They run no model inference, recompute no bootstrap draws, select no new endpoints and leave frozen experimental code and evidence unchanged. All plotted values are extracted into `docs/assets/project_report/figure_data.json`.

From the repository root, a working Python 3.12+ interpreter can install the optional plotting packages in an isolated, Git-ignored directory, separate from the experiment environments:

```powershell
python -m pip install --target .venv/report_plot_packages -r analysis/project_report_figures/requirements.txt
python -m analysis.project_report_figures.render
python -m analysis.project_report_figures.render --check
```

Use your working interpreter's full path in place of `python` if needed. The renderer first uses `.venv/report_plot_packages` when present; an already configured plotting environment also works. Python 3.12.14, Matplotlib 3.10.7 and NumPy 2.5.5 produced the checked-in figures. Exact graphic bytes can depend on the rendering environment; `--check` verifies the checked-in bytes without importing plotting dependencies or rewriting artifacts. Checking alone works on Python 3.10+ with the standard library.

The manifest binds four evidence files, the renderer and requirements file, and every generated PNG, SVG and data file by SHA-256. Rendering writes only `docs/assets/project_report/`; its input extraction checks unique comparison rows, shared initialization, denominators, count/accuracy agreement, and audited R8 endpoints. The accumulated R8 interval retains its exact upper endpoint of zero. The forest plot reverses the fresh study's saved self-minus-communication contrast so every row displays communication minus self-revision, without pooling studies or changing their primary/secondary status.

The report embeds PNGs for broad Markdown compatibility. SVGs are available beside them for scalable export. Round/time plots are descriptive trajectories, not newly validated stopping policies. Cold and warm timing measurements stay in separate figures, and serial operational time is not parallel deployment latency.
