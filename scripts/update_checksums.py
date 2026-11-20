#!/usr/bin/env python3
"""Regenerate SHA256SUMS.json from tracked repository files."""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "SHA256SUMS.json"


def tracked_files() -> list[Path]:
    raw = subprocess.check_output(["git", "-C", str(ROOT), "ls-files", "-z"])
    paths = []
    for item in raw.decode("utf-8").split("\0"):
        if not item:
            continue
        path = ROOT / item
        if path == MANIFEST or not path.is_file():
            continue
        paths.append(path)
    return sorted(paths, key=lambda p: p.relative_to(ROOT).as_posix())


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main() -> None:
    files = []
    for path in tracked_files():
        rel = path.relative_to(ROOT).as_posix()
        files.append({"path": rel, "size_bytes": path.stat().st_size, "sha256": sha256(path)})
    payload = {"release_version": (ROOT / "VERSION").read_text(encoding="utf-8").strip(), "files": files}
    MANIFEST.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {MANIFEST} with {len(files)} tracked files.")


if __name__ == "__main__":
    main()
