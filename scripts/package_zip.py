"""Build the submission ZIP: dist/bumpahead-submission.zip.

    python scripts/package_zip.py            # or: make zip / python scripts/tasks.py zip
    python scripts/package_zip.py --list     # print what would go in, write nothing

Stdlib only, so it runs on Windows, macOS and Linux without the venv. Includes code, config, web
app, docs, tests, evaluation results, the judges' sample in data/sample/ and BumpAhead's own trained
weights (ml/weights/bumpahead_*.pt) if present. Leaves out the venv, raw field data, media, local
databases, prepared datasets, training runs, Road-AI baseline weights, caches and git metadata.
"""

from __future__ import annotations

import argparse
import fnmatch
import sys
import zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "dist" / "bumpahead-submission.zip"
PREFIX = "bumpahead"

# Folders skipped wherever they appear.
SKIP_DIRS = {".git", ".venv", "venv", "env", "__pycache__", ".pytest_cache", ".ruff_cache",
             "node_modules", ".playwright", ".idea", ".vscode", ".claude", "dist", "build"}
# Paths (relative, POSIX) skipped with everything under them.
SKIP_PATHS = ["data/raw", "data/media", "data/external", "ml/datasets", "ml/runs", "ml/logs",
              "runs", "ml/weights/baselines"]
# Whole-path patterns skipped: machine-specific lists and pages written by the ml/ scripts.
SKIP_GLOBS = ["ml/data/*.txt", "ml/data/*.html", "ml/preflight.json"]
# File patterns skipped.
SKIP_FILES = ["*.db", "*.db-wal", "*.db-shm", "*.log", "*.pyc", "*.pyd", "*.zip", "*.pt", "*.pth",
              "*.onnx", "*.mp4", "*.webm", "*.mov", ".DS_Store", "Thumbs.db"]
# Exceptions to SKIP_FILES.
KEEP_FILES = ["ml/weights/bumpahead_*.pt", "ml/weights/bumpahead_*.onnx", "data/sample/*.mp4",
              "data/sample/*.webm"]


def skipped(rel: PurePosixPath) -> bool:
    """True if this relative path stays out of the ZIP."""
    parts = rel.parts
    if any(p in SKIP_DIRS or p.endswith(".egg-info") for p in parts[:-1]):
        return True
    text = rel.as_posix()
    if any(text == p or text.startswith(p + "/") for p in SKIP_PATHS):
        return True
    if any(fnmatch.fnmatch(text, g) for g in SKIP_GLOBS):
        return True
    # Prepared datasets: ml/data/<name>/... (the YAML and summary files beside them are kept).
    if len(parts) > 3 and parts[0] == "ml" and parts[1] == "data":
        return True
    if any(fnmatch.fnmatch(text, k) for k in KEEP_FILES):
        return False
    return any(fnmatch.fnmatch(rel.name, p) for p in SKIP_FILES)


def collect(root: Path = ROOT) -> list[Path]:
    """Every file that goes in the ZIP, sorted."""
    files = []
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        rel = PurePosixPath(path.relative_to(root).as_posix())
        if not skipped(rel):
            files.append(path)
    return sorted(files)


def build(out: Path = OUT, root: Path = ROOT) -> Path:
    """Write the ZIP and return its path."""
    files = collect(root)
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        names = set()
        for path in files:
            name = path.relative_to(root).as_posix()
            names.add(name)
            zf.write(path, f"{PREFIX}/{name}")
        # Keep the data folders the app and the Dockerfile expect, even when empty.
        for empty in ("data/raw/.gitkeep", "data/media/.gitkeep", "data/sample/.gitkeep"):
            if empty not in names:
                zf.writestr(f"{PREFIX}/{empty}", "")
    return out


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--list", action="store_true", help="print the file list and exit")
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args(argv)
    if args.list:
        for path in collect():
            print(path.relative_to(ROOT).as_posix())
        return
    out = build(Path(args.out))
    size_mb = out.stat().st_size / 1e6
    print(f"wrote {out} ({size_mb:.1f} MB, {len(collect())} files)")
    if not list((ROOT / "ml" / "weights").glob("bumpahead_*.pt")):
        print("note: no ml/weights/bumpahead_*.pt yet; add the trained model or a Drive link",
              file=sys.stderr)


if __name__ == "__main__":
    main()
