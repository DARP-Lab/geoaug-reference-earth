#!/usr/bin/env python3
from __future__ import annotations

import hashlib
import json
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def records(paths):
    output = {}
    for path in sorted(set(paths)):
        if path.is_file():
            output[str(path.relative_to(ROOT))] = {"bytes": path.stat().st_size, "sha256": sha256(path)}
    return output


def combined_digest(file_records):
    digest = hashlib.sha256()
    for name, metadata in sorted(file_records.items()):
        digest.update(name.encode("utf-8"))
        digest.update(metadata["sha256"].encode("ascii"))
    return digest.hexdigest()


def git_commit():
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True, stderr=subprocess.DEVNULL).strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None


def main():
    reports = {
        "buzios": ROOT / "outputs/quick_validation_npy/buzios/validation_v8_npy.json",
        "seal": ROOT / "outputs/quick_validation_npy/seal/validation_v8_npy.json",
    }
    full_reports = {
        "buzios": ROOT / "outputs/full_resolution_models/buzios/validation_v8_full.json",
        "seal": ROOT / "outputs/full_resolution_models/seal/validation_v8_full.json",
    }
    summary = {
        "benchmark_version": "8.0",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "scenarios": {name: json.loads(path.read_text(encoding="utf-8")) for name, path in reports.items()},
        "full_resolution_scenarios": {name: json.loads(path.read_text(encoding="utf-8")) for name, path in full_reports.items()},
    }
    summary_path = ROOT / "outputs/V8_QUICK_VALIDATION_SUMMARY.json"
    summary_path.write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    source_files = []
    for pattern in ("src/**/*.py", "scripts/*.py", "tests/*.py", "configs/*.json", "docs/*.md", "schemas/*.json", "*.md", "*.txt", "*.sh", "*.bat", "requirements.txt"):
        source_files.extend(ROOT.glob(pattern))
    evidence_files = [summary_path, *reports.values(), *full_reports.values()]
    evidence_files.extend((ROOT / "outputs/evidence").glob("**/*"))
    evidence_files.extend((ROOT / "outputs/report_figures_v8_pt").glob("*.png"))
    evidence_files.extend((ROOT / "outputs/report_figures_v8").glob("*.png"))
    evidence_files.extend((ROOT / "docs").glob("*.pdf"))
    array_files = list((ROOT / "outputs/quick_validation_npy").glob("**/*.npy"))
    source_records = records(source_files)
    evidence_records = records(evidence_files)
    array_records = records(array_files)
    manifest = {
        "benchmark_version": "8.0",
        "release_stage": "definitive",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "git_commit": git_commit(),
        "runtime": {"python": platform.python_version(), "numpy": np.__version__, "platform": platform.platform()},
        "validation_status": {
            "quick": {name: summary["scenarios"][name]["status"] for name in reports},
            "full_resolution": {name: summary["full_resolution_scenarios"][name]["status"] for name in full_reports},
        },
        "source_tree_sha256": combined_digest(source_records),
        "evidence_sha256": combined_digest(evidence_records),
        "quick_validation_arrays_sha256": combined_digest(array_records),
        "source_files": source_records,
        "evidence_files": evidence_records,
        "quick_validation_array_count": len(array_records),
        "quick_validation_arrays": array_records,
    }
    output = ROOT / "outputs/V8_BUILD_MANIFEST.json"
    output.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(output)
    print(json.dumps({
        "source_tree_sha256": manifest["source_tree_sha256"],
        "evidence_sha256": manifest["evidence_sha256"],
        "quick_validation_arrays_sha256": manifest["quick_validation_arrays_sha256"],
        "validation_status": manifest["validation_status"],
    }, indent=2))


if __name__ == "__main__":
    main()
