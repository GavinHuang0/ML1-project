"""Read-only supplementary analysis of completed study-v2 evidence.

Create: python -B -m experiments.full_study_supplement.runner
Replay: python -B -m experiments.full_study_supplement.runner --analyze-run PATH
No model clients are constructed, and original evidence is never rewritten.
"""

import argparse
import hashlib
import json
from pathlib import Path
import sys

from . import analysis


ROOT = Path(__file__).resolve().parents[2]
DEFAULT_STUDY = ROOT / "results/full-experiment/study-v2"
OUTPUT_ROOT = ROOT / "results/full-study-supplement"
DEFAULT_OUTPUT = OUTPUT_ROOT / "study-v2-v1"
ANALYSIS_FILES = ("experiments/full_study_supplement/__init__.py",
                  "experiments/full_study_supplement/analysis.py",
                  "experiments/full_study_supplement/runner.py")
STUDY_FILES = ("study-manifest.json", "artifacts/calibration.json", "artifacts/selection.json",
               *(f"phases/{phase}/{name}" for phase in analysis.PHASES for name in
                 ("run-manifest.json", "generations.jsonl", "answers.jsonl", "summary.json",
                  "comparisons.csv", "per_question.csv")))


def digest(data):
    return hashlib.sha256(data).hexdigest()


def load_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def snapshot(study):
    """Bind exactly 21 original files plus every manifest-frozen dependency."""
    manifest = load_json(study / "study-manifest.json")
    frozen = {}
    for name, expected in sorted(manifest["source_sha256"].items()):
        observed = digest(Path(name).read_bytes())
        if observed != expected:
            raise ValueError(f"Frozen source/config/archive identity changed: {name}")
        frozen[name] = observed
    return {"study_files": {name: digest((study / name).read_bytes()) for name in STUDY_FILES},
            "frozen_sources": frozen,
            "analysis_sources": {name: digest((ROOT / name).read_bytes()) for name in ANALYSIS_FILES},
            "analysis_configuration_sha256": digest(analysis.json_bytes(analysis.CONFIG))}


def validate_output(output):
    output = output.resolve()
    if output == OUTPUT_ROOT.resolve() or OUTPUT_ROOT.resolve() not in output.parents:
        raise ValueError("Supplement output must be a child of results/full-study-supplement")
    if any(parent.is_symlink() for parent in (output, *output.parents)):
        raise ValueError("Supplement output cannot use symlink paths")
    return output


def compute(study):
    before = snapshot(study)
    # The canonical audit is intentionally called once, before deriving any
    # supplementary result. It recomputes the existing full study reports and
    # frozen artifacts, checks journals/dependencies, and makes zero model calls.
    from experiments.full_study_v2.runner import analyze_run as canonical_audit
    audit = canonical_audit(study)
    if (audit.get("offline_audit") != "passed" or audit.get("status") != "complete"
            or audit.get("completed_phases") != list(analysis.PHASES)
            or not audit.get("summary_reproduced") or audit.get("pending_artifact_recovery")
            or audit.get("analysis_model_calls") != 0):
        raise ValueError("A complete, canonically audited full study is required")
    summaries = {phase: load_json(study / "phases" / phase / "summary.json") for phase in analysis.PHASES}
    calibration = load_json(study / "artifacts/calibration.json")
    selection = load_json(study / "artifacts/selection.json")
    summary = analysis.analyze(summaries, calibration, selection)
    reports = analysis.report_bytes(summary)
    after = snapshot(study)
    if before != after:
        raise ValueError("Source/config/evidence changed while supplementary analysis was running")
    reports.update({"canonical-audit.json": analysis.json_bytes(audit),
                    "source-audit-before.json": analysis.json_bytes(before),
                    "source-audit-after.json": analysis.json_bytes(after)})
    manifest = {"schema_version": 1, "analysis_id": analysis.CONFIG["analysis_id"],
                "study_directory": str(study.resolve()),
                "canonical_analyzer": "experiments.full_study_v2.runner.analyze_run",
                "canonical_audit_calls": 1, "canonical_audit": audit,
                "analysis_model_calls": 0, "frozen_primary_round": selection["primary_round"],
                "test_retuning": False, "posthoc_supplementary": True,
                "source_audit_unchanged": before == after,
                "original_evidence_artifact_files": len(STUDY_FILES),
                "input_binding": before,
                "output_sha256": {name: digest(data) for name, data in sorted(reports.items())},
                "independent_extensions": "Annotations and figures may have their own manifests; this manifest covers only its listed quantitative outputs."}
    reports["manifest.json"] = analysis.json_bytes(manifest)
    reports["checksums.sha256"] = "".join(f"{digest(data)}  {name}\n" for name, data in sorted(reports.items())).encode("ascii")
    return reports, summary


def create_run(study=DEFAULT_STUDY, output=DEFAULT_OUTPUT):
    study = Path(study).resolve()
    output = validate_output(Path(output))
    if output.exists():
        raise ValueError("Supplement output already exists; use --analyze-run for read-only replay")
    reports, summary = compute(study)
    output.mkdir(parents=True, exist_ok=False)
    for name, data in reports.items():
        with (output / name).open("xb") as handle:
            handle.write(data)
    return {"status": "created", "output_directory": str(output),
            "files": len(reports), "analysis_model_calls": 0,
            "source_audit_unchanged": True,
            "primary_round_unchanged": summary["primary_round_unchanged"],
            "sensitivity_settings": len(summary["sensitivity"])}


def analyze_run(output):
    output = validate_output(Path(output))
    manifest = load_json(output / "manifest.json")
    reports, summary = compute(Path(manifest["study_directory"]))
    for name, expected in reports.items():
        if (output / name).read_bytes() != expected:
            raise ValueError(f"Supplement replay differs from saved bytes: {name}")
    return {"offline_audit": "passed", "status": "reproduced",
            "output_directory": str(output), "reproduced_files": len(reports),
            "source_audit_unchanged": True, "analysis_model_calls": 0,
            "primary_round_unchanged": summary["primary_round_unchanged"]}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--study-dir", type=Path)
    parser.add_argument("--output-dir", type=Path)
    parser.add_argument("--analyze-run", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.analyze_run:
            if args.study_dir or args.output_dir:
                raise ValueError("--analyze-run accepts only the saved supplement directory")
            result = analyze_run(args.analyze_run)
        else:
            result = create_run(args.study_dir or DEFAULT_STUDY, args.output_dir or DEFAULT_OUTPUT)
        print(json.dumps(result, indent=2, allow_nan=False))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"Supplementary analysis failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
