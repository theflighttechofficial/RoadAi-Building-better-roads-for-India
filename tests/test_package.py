"""Submission ZIP rules (scripts/package_zip.py) and the idea exporter's Markdown subset."""

from __future__ import annotations

import importlib.util
import sys
import zipfile
from pathlib import Path, PurePosixPath

import pytest

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"


def load(name: str):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


pkg = load("package_zip")
idea = load("export_idea")


@pytest.mark.parametrize("path", [
    ".venv/Lib/site.py", "bumpahead.db", "data/bumpahead.db-wal", "data/raw/a.json",
    "data/media/s1/frame.jpg", "ml/data/rdd_india/images/x.jpg", "ml/runs/train/best.pt",
    "ml/weights/baselines/roadai_may2026_best.pt", "bumpahead/__pycache__/x.pyc",
    "bumpahead.egg-info/PKG-INFO", "dist/bumpahead-submission.zip", "clip.mp4", ".git/HEAD",
    "data/external/mwpd/mwpd_v2.zip", "ml/data/mwpd_all.txt", "ml/data/mwpd_review.html",
    "ml/data/mwpd/images/valid_x.jpg", "ml/logs/pipeline.log", "ml/preflight.json", "yolo26n.pt",
])
def test_left_out(path):
    assert pkg.skipped(PurePosixPath(path))


@pytest.mark.parametrize("path", [
    "README.md", "bumpahead/config.py", "web/ride.html", "ml/data/rdd_india.yaml",
    "ml/weights/bumpahead_yolo11n.pt", "data/sample/session-1.json", "data/sample/clip.mp4",
    "ml/weights/bumpahead_camera.onnx", "ml/data/mwpd_conditions.csv", "ml/data/train_mix.yaml",
    "eval/results/summary.md", "tests/fixtures/warn_cases.json",
])
def test_kept(path):
    assert not pkg.skipped(PurePosixPath(path))


def test_build_small_tree(tmp_path):
    root = tmp_path / "repo"
    (root / "bumpahead").mkdir(parents=True)
    (root / "bumpahead" / "x.py").write_text("x = 1\n")
    (root / "local.db").write_text("")
    out = pkg.build(tmp_path / "out.zip", root)
    names = set(zipfile.ZipFile(out).namelist())
    assert "bumpahead/bumpahead/x.py" in names
    assert "bumpahead/local.db" not in names
    assert {"bumpahead/data/raw/.gitkeep", "bumpahead/data/sample/.gitkeep"} <= names


def test_idea_markdown_subset():
    body = idea.to_html("# T\n\nPara **bold** `code`.\n\n1. One\n   more\n2. Two\n\n- a\n")
    assert "<h1>T</h1>" in body
    assert "<strong>bold</strong>" in body and "<code>code</code>" in body
    assert body.count("<ol>") == 1 and body.count("</ol>") == 1
    assert "One more" in " ".join(body.split())
    assert body.count("<ul>") == 1 and body.count("</ul>") == 1
