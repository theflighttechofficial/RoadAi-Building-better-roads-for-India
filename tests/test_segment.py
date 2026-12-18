"""A/B segment (D19): which hazards E5 scores, the CLI, and the end-to-end rehearsal."""

from __future__ import annotations

import subprocess
import sys

from sqlmodel import select
from typer.testing import CliRunner

from bumpahead import config
from bumpahead.cli import app
from bumpahead.db import AbSegment, init_db, session_scope
from bumpahead.geo import offset_latlon
from bumpahead.segment import current_segment, inside, length_m, save_segment

A = (13.0, 80.2)
B = offset_latlon(*A, 1500.0, 0.0)  # 1.5 km due east


def seg() -> AbSegment:
    return AbSegment(name="t", from_lat=A[0], from_lon=A[1], to_lat=B[0], to_lon=B[1],
                     created_at=0.0)


def test_inside_is_a_corridor_clamped_to_the_ends():
    s = seg()
    assert abs(length_m(s) - 1500.0) < 1.0
    assert inside(s, *offset_latlon(*A, 700.0, 40.0))
    assert not inside(s, *offset_latlon(*A, 700.0, 60.0))
    assert inside(s, *offset_latlon(*A, -30.0, 0.0))
    assert not inside(s, *offset_latlon(*A, -80.0, 0.0))
    assert not inside(s, *offset_latlon(*A, 1600.0, 0.0))


def test_newest_segment_wins_and_same_name_is_replaced(tmp_path):
    db = tmp_path / "s.db"
    init_db(db)
    with session_scope(db) as s:
        save_segment(s, "one", *A, *B)
        save_segment(s, "two", *A, *B)
        assert current_segment(s).name == "two"
        save_segment(s, "two", *B, *A)
        assert len(s.exec(select(AbSegment)).all()) == 2
        assert current_segment(s).from_lat == B[0]


def test_cli_warns_when_segment_breaks_the_protocol(tmp_path):
    db = tmp_path / "c.db"
    res = CliRunner().invoke(app, ["segment", "--name", "ab", "--from-lat", str(A[0]),
                                   "--from-lon", str(A[1]), "--to-lat", str(B[0]),
                                   "--to-lon", str(B[1]), "--db", str(db)])
    assert res.exit_code == 0, res.output
    assert "1.50 km" in res.output and "0 confirmed hazards" in res.output
    assert f"at least {config.AB_MIN_HAZARDS}" in res.output
    assert "1-2 km segment" not in res.output


def test_rehearsal_passes():
    res = subprocess.run([sys.executable, "scripts/rehearsal.py"], cwd=config.ROOT_DIR,
                         capture_output=True, text=True, timeout=300)
    assert res.returncode == 0, res.stdout + res.stderr
    assert "ALL PASS" in res.stdout
