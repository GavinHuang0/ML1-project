"""Build the English manuscript as readable GitHub Markdown and a PDF.

Requirements for rendering: Pandoc 3.x and pdflatex on PATH. Check mode is
standard-library-only, read-only, and makes no model or network calls.
"""

from __future__ import annotations

import argparse
import calendar
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs/manuscript/source.md"
MANIFEST = ROOT / "docs/manuscript/build_manifest.json"
FIGURE_INPUTS = (
    "analysis/three_arm_results/figures/round_curves.png",
    "analysis/three_arm_results/figures/decision_composition.png",
    "analysis/three_arm_results/figures/mixed_cost_optima.png",
    "docs/assets/manuscript/token_budget_resources.png",
)
INPUTS = (
    "tools/build_manuscript.py",
    "docs/manuscript/source.md",
    "docs/manuscript/paper.lua",
    "docs/manuscript/header.tex",
    "docs/manuscript/README.md",
    "docs/literature/references.bib",
    "docs/literature/additional_references.bib",
    "docs/literature/LITERATURE_REVIEW_ENGLISH.md",
    "docs/literature/REFERENCE_VERIFICATION.md",
    "analysis/three_arm_completion/audit.json",
    "analysis/three_arm_results/saved/summary.json",
    "analysis/three_arm_results/optimization.json",
    "analysis/three_arm_results/figure_manifest.json",
    "docs/assets/manuscript/manifest.json",
    *FIGURE_INPUTS,
)
OUTPUTS = ("docs/MANUSCRIPT.md", "output/pdf/peer_communication_manuscript.pdf")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_checks() -> None:
    source = SOURCE.read_text(encoding="utf-8")
    bib = "\n".join((ROOT / p).read_text(encoding="utf-8") for p in INPUTS if p.endswith(".bib"))
    defined = re.findall(r"@\w+\s*\{\s*([^,]+)", bib)
    used = set(re.findall(r"@([a-z][a-z0-9]+)", source))
    if len(defined) != len(set(defined)) or used - set(defined):
        raise ValueError(f"Duplicate or undefined bibliography keys: {used - set(defined)}")
    if len(used) != 12:
        raise ValueError(f"Expected 12 checked manuscript references, found {len(used)}")
    for name in ("source.md", "../literature/LITERATURE_REVIEW_ENGLISH.md"):
        text = (SOURCE.parent / name).read_text(encoding="utf-8")
        if re.search(r"[\u3400-\u9fff]", text):
            raise ValueError(f"Unexpected untranslated Chinese text: {name}")
    figures = [(ROOT / "docs" / path).resolve()
               for path in re.findall(r"!\[[^\]]*\]\(([^)]+)\)", source)]
    expected_figures = {(ROOT / path).resolve() for path in FIGURE_INPUTS}
    if (len(figures) != len(expected_figures) or set(figures) != expected_figures
            or any(not path.is_file() for path in figures)):
        raise ValueError("Missing manuscript figure or incorrect figure inventory")


def run(command: list[str], *, cwd: Path = ROOT, env: dict | None = None) -> str:
    result = subprocess.run(command, cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if result.returncode:
        raise RuntimeError(f"{Path(command[0]).name} failed:\n{result.stdout[-2000:]}\n{result.stderr[-4000:]}")
    if "not found in bibliography" in result.stderr:
        raise RuntimeError(result.stderr)
    return result.stdout + result.stderr


def check() -> None:
    source_checks()
    m = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if set(m["input_sha256"]) != set(INPUTS) or set(m["output_sha256"]) != set(OUTPUTS):
        raise ValueError("Build manifest inventory differs from renderer inventory")
    for path, digest in {**m["input_sha256"], **m["output_sha256"]}.items():
        if sha256(ROOT / path) != digest:
            raise ValueError(f"Build hash mismatch: {path}")
    if m["model_calls"] != 0:
        raise ValueError("Unexpected inference provenance")
    print(f"Verified {len(INPUTS)} document inputs, 2 published outputs and 12 reference keys; no files changed.")


def build() -> None:
    source_checks()
    pandoc, latex = shutil.which("pandoc"), shutil.which("pdflatex")
    if not pandoc or not latex:
        raise SystemExit("Rendering requires Pandoc and pdflatex on PATH; --check requires only Python.")
    common = [
        pandoc, str(SOURCE), "--standalone", "--citeproc", "--lua-filter", str(ROOT / "docs/manuscript/paper.lua"),
        "--bibliography", str(ROOT / "docs/literature/references.bib"),
        "--bibliography", str(ROOT / "docs/literature/additional_references.bib"),
        "--resource-path", str(ROOT / "docs"), "--wrap=none", "--metadata=link-citations:true",
    ]
    markdown = run([*common, "--to=gfm"])
    # Subprocess text mode normalizes line endings; always write canonical LF.
    (ROOT / OUTPUTS[0]).write_bytes(markdown.encode("utf-8"))
    temp_parent = ROOT / "tmp/pdfs"
    temp_parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="manuscript-build-", dir=temp_parent) as tmp:
        temp = Path(tmp)
        tex = temp / "manuscript.tex"
        run([
            *common, "--to=latex", "--number-sections", "--include-in-header", str(ROOT / "docs/manuscript/header.tex"),
            "--variable=documentclass:article", "--variable=fontsize:11pt", "--variable=papersize:letter",
            "--variable=geometry:margin=0.9in", "--variable=linestretch:1.03", "--variable=colorlinks:true",
            "--output", str(tex),
        ])
        env = os.environ.copy()
        env["SOURCE_DATE_EPOCH"] = str(calendar.timegm((2026, 12, 2, 0, 0, 0)))
        command = [latex, "-interaction=nonstopmode", "-halt-on-error", "-file-line-error", f"-output-directory={temp}", str(tex)]
        for _ in range(2):
            run(command, cwd=ROOT / "docs", env=env)
        log = (temp / "manuscript.log").read_text(encoding="utf-8", errors="replace")
        overfull = re.findall(r"Overfull \\[hv]box[^\n]*", log)
        if overfull:
            print("Layout warnings to inspect:", *overfull, sep="\n")
        target = ROOT / OUTPUTS[1]
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(temp / "manuscript.pdf", target)
    metadata = {
        "schema_version": 1, "model_calls": 0,
        "purpose": "English manuscript document build; no new experiments or statistical tests",
        "command": "python -m tools.build_manuscript",
        "source_review_sha256": "b2a114664972c9d63368c3469d2c6c999f6fbef6fc3151e68f88679cdcb800ce",
        "tools": {"pandoc": run([pandoc, "--version"]).splitlines()[0], "pdflatex": run([latex, "--version"]).splitlines()[0]},
        "input_sha256": {p: sha256(ROOT / p) for p in INPUTS},
        "output_sha256": {p: sha256(ROOT / p) for p in OUTPUTS},
        "source_date_epoch": env["SOURCE_DATE_EPOCH"],
    }
    MANIFEST.write_bytes((json.dumps(metadata, indent=2, sort_keys=True) + "\n").encode("utf-8"))
    check()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Read-only verification without Pandoc, TeX or plotting dependencies")
    args = parser.parse_args()
    check() if args.check else build()


if __name__ == "__main__":
    main()
