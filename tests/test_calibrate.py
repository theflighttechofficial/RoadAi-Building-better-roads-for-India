"""bumpahead calibrate on a synthetic pillion-marked ride."""

from __future__ import annotations

import csv
import random

from typer.testing import CliRunner

from bumpahead import config, store
from bumpahead.analysis import calibrate as cal
from bumpahead.analysis.matching import match_events
from bumpahead.cli import app
from bumpahead.db import init_db, session_scope
from bumpahead.geo import offset_latlon

SID = "calib-test-0001"
T0 = 1796000000.0
BUMPS_AT = [8.0, 14.0, 20.0, 26.0]
HZ = 50
SMALL_GRID = ([3.0, 4.0, 6.0], [4.0, 6.0, 8.0])  # keeps the test fast; real runs use config


def make_ride(db_path, media_dir) -> None:
    """30 s at 30 km/h with four sharp jolts and a MARK tap 0.3 s after each."""
    rng = random.Random(42)
    init_db(db_path)
    with session_scope(db_path) as s:
        store.upsert_session(s, {"id": SID, "device_id": "dev-calib", "mode": "collect",
                                 "started_at": T0, "app_version": config.SYNTHETIC_APP_VERSION})
        track = []
        for i in range(31):
            lat, lon = offset_latlon(13.0, 80.25, 8.33 * i, 0.0)
            track.append({"t": T0 + i, "lat": lat, "lon": lon, "speed_mps": 8.33,
                          "heading_deg": 0.0, "accuracy_m": 5.0})
        store.add_rows(s, SID, "track", track)
        store.add_rows(s, SID, "markers", [{"t": T0 + b + 0.3} for b in BUMPS_AT])
    samples = []
    for i in range(30 * HZ):
        t = i / HZ
        az = 9.81 + rng.gauss(0, 0.3)
        if any(0 <= t - b < 0.04 for b in BUMPS_AT):
            az += 15.0
        samples.append([T0 + t, rng.gauss(0, 0.2), rng.gauss(0, 0.2), az])
    store.save_motion_chunk(SID, 0, samples)


def test_match_events_one_to_one():
    m = match_events([1.0, 1.2, 5.0], [1.1, 9.0], window_s=1.5)
    assert (m.tp, m.fp, m.fn) == (1, 2, 1)
    assert m.precision == 1 / 3 and m.recall == 0.5


def test_sweep_finds_the_jolts(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "MEDIA_DIR", tmp_path / "media")
    db = tmp_path / "c.db"
    make_ride(db, tmp_path / "media")
    with session_scope(db) as s:
        ride = cal.load_ride(s, SID)
    assert ride.data_source == "synthetic"
    rows = cal.sweep(ride, *SMALL_GRID)
    assert len(rows) == 9
    default = next(r for r in rows if r["is_default"])
    assert default["tp"] == len(BUMPS_AT) and default["fp"] == 0
    assert cal.best(rows)["f1"] == 1.0


def test_cli_writes_csv_and_leaves_config(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "MEDIA_DIR", tmp_path / "media")
    monkeypatch.setattr(config, "CALIBRATE_A_MIN", [4.0])
    monkeypatch.setattr(config, "CALIBRATE_K_MAD", [6.0, 8.0])
    db = tmp_path / "c.db"
    make_ride(db, tmp_path / "media")
    before = (config.ROOT_DIR / "bumpahead" / "config.py").read_bytes()
    res = CliRunner().invoke(app, ["calibrate", "--session", SID, "--out", str(tmp_path / "out"),
                                   "--db", str(db)])
    assert res.exit_code == 0, res.output
    path = tmp_path / "out" / f"calibration_{SID}.csv"
    rows = list(csv.DictReader(path.open(encoding="utf-8")))
    assert rows and set(cal.COLUMNS) == set(rows[0])
    assert all(r["data_source"] == "synthetic" for r in rows)
    assert (config.ROOT_DIR / "bumpahead" / "config.py").read_bytes() == before
    assert "was not changed" in res.output


def test_cli_refuses_ride_without_markers(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "MEDIA_DIR", tmp_path / "media")
    db = tmp_path / "c.db"
    init_db(db)
    with session_scope(db) as s:
        store.upsert_session(s, {"id": SID, "device_id": "d", "mode": "ride", "started_at": T0})
    res = CliRunner().invoke(app, ["calibrate", "--session", SID, "--db", str(db)])
    assert res.exit_code == 1
