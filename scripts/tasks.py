"""One-command tasks for BumpAhead that work the same on Windows, macOS and Linux.

Standard library only, so it runs before anything is installed:

    python scripts/tasks.py setup     # make .venv and install BumpAhead with dev + eval extras
    python scripts/tasks.py test      # ruff + pytest
    python scripts/tasks.py demo      # sample data + server at http://localhost:8000
    python scripts/tasks.py rebuild   # recompute hazards from stored rides
    python scripts/tasks.py eval      # regenerate eval/results/
    python scripts/tasks.py rehearsal # Ride 2 flow end to end on SYNTHETIC data
    python scripts/tasks.py zip       # submission ZIP in dist/
    python scripts/tasks.py clean     # remove caches and build output

The Makefile targets call this script: `make test` equals `python scripts/tasks.py test`.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VENV = ROOT / ".venv"
MIN_PY = (3, 11)


def check_python() -> None:
    """Stop with a clear message on Python older than 3.11."""
    if sys.version_info < MIN_PY:
        sys.exit(
            f"BumpAhead needs Python {MIN_PY[0]}.{MIN_PY[1]} or newer; this is "
            f"{sys.version.split()[0]}. Install it from https://www.python.org/downloads/."
        )


def venv_python() -> Path:
    """Path of the Python inside .venv (Scripts\\ on Windows, bin/ elsewhere)."""
    sub = "Scripts" if os.name == "nt" else "bin"
    exe = "python.exe" if os.name == "nt" else "python"
    return VENV / sub / exe


def py() -> str:
    """The venv Python if setup has run, else the Python running this script."""
    p = venv_python()
    return str(p) if p.exists() else sys.executable


def run(*args: str) -> None:
    """Run a command from the repo root; exit with its code if it fails."""
    print("$", " ".join(args), flush=True)
    code = subprocess.call(list(args), cwd=ROOT)
    if code:
        sys.exit(code)


def setup() -> None:
    if not venv_python().exists():
        print(f"creating {VENV}")
        venv.create(VENV, with_pip=True)
    run(str(venv_python()), "-m", "pip", "install", "--upgrade", "pip")
    run(str(venv_python()), "-m", "pip", "install", "-e", ".[dev,eval]")


def test() -> None:
    run(py(), "-m", "ruff", "check", ".")
    run(py(), "-m", "pytest", "-q")


def demo() -> None:
    run(py(), "-m", "bumpahead.cli", "demo")


def rebuild() -> None:
    run(py(), "-m", "bumpahead.cli", "rebuild")


def eval_() -> None:
    run(py(), "-m", "bumpahead.cli", "eval", "all")


def rehearsal() -> None:
    run(py(), str(ROOT / "scripts" / "rehearsal.py"))


def zip_() -> None:
    run(py(), str(ROOT / "scripts" / "package_zip.py"))


def clean() -> None:
    for name in ("dist", "build", ".pytest_cache", ".ruff_cache"):
        shutil.rmtree(ROOT / name, ignore_errors=True)
    for egg in ROOT.glob("*.egg-info"):
        shutil.rmtree(egg, ignore_errors=True)
    for cache in ROOT.rglob("__pycache__"):
        if ".venv" not in cache.parts:
            shutil.rmtree(cache, ignore_errors=True)
    print("clean")


TASKS = {"setup": setup, "test": test, "demo": demo, "rebuild": rebuild,
         "eval": eval_, "rehearsal": rehearsal, "zip": zip_, "clean": clean}


def main(argv: list[str]) -> None:
    check_python()
    if len(argv) != 1 or argv[0] not in TASKS:
        sys.exit(f"usage: python scripts/tasks.py {{{'|'.join(TASKS)}}}")
    TASKS[argv[0]]()


if __name__ == "__main__":
    main(sys.argv[1:])
