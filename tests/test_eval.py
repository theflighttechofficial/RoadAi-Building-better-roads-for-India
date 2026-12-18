"""Evaluation scripts E1, E3, E4, E5 on the SYNTHETIC fixture, plus the real-data path."""

from __future__ import annotations

import csv
import shutil

import pytest

from bumpahead import config, store
from bumpahead.analysis import run_eval
from bumpahead.analysis.common import bootstrap_ci
from bumpahead.analysis.eval_map import FIELD_COLUMNS
from bumpahead.db import RideSession, init_db, session_scope

FILES = ["e1_bumps.csv", "e3_map.csv", "e4_warn.csv", "e5_ab.csv"]


@pytest.fixture(scope="module")
def synthetic_run(tmp_path_factory):
    out = tmp_path_factory.mktemp("results")
    summary = run_eval.run(None, out)
    return out, summary["two_wheeler"]


def test_every_csv_is_tagged_synthetic(synthetic_run):
    out, _ = synthetic_run
    for name in FILES:
        rows = list(csv.DictReader((out / name).open(encoding="utf-8")))
        assert rows, name
        assert {r["data_source"] for r in rows} == {"synthetic"}, name


def test_charts_and_summary_written(synthetic_run):
    out, _ = synthetic_run
    assert (out / "e4_lead_time.png").stat().st_size > 1000
    assert (out / "e5_approach.png").stat().st_size > 1000
    text = (out / "summary.md").read_text(encoding="utf-8")
    assert "SYNTHETIC" in text and "must not be" in text
    assert "E2 camera model" in text


def test_summaries_have_n(synthetic_run):
    _, s = synthetic_run
    assert s["e1"]["rides"] > 0 and s["e1"]["markers"] > 0
    assert s["e3"]["field_potholes"] == 7
    assert s["e4"]["passes"] > 0
    assert s["e5"]["paired_hazards"] > 0 and s["e5"]["sessions"] >= 2
    assert s["e5"]["ci95_low"] <= s["e5"]["mean_difference_kmh"] <= s["e5"]["ci95_high"]


def test_synthetic_run_is_repeatable(synthetic_run, tmp_path):
    _, first = synthetic_run
    again = run_eval.run(None, tmp_path, steps=("e5",))["two_wheeler"]
    assert again["e5"] == first["e5"]


def test_bootstrap_fixed_seed():
    vals = [1.0, 2.0, 3.0, 4.0, 5.0]
    assert bootstrap_ci(vals) == bootstrap_ci(vals)
    lo, hi = bootstrap_ci(vals)
    assert lo < 3.0 < hi
    assert bootstrap_ci([1.0]) is None


def test_real_rides_are_used_and_db_untouched(tmp_path):
    db = tmp_path / "live.db"
    init_db(db)
    with session_scope(db) as s:
        from bumpahead.demo import seed_demo

        seed_demo(s)
        store.upsert_session(s, {"id": "real-ride-0001", "device_id": "d", "mode": "collect",
                                 "started_at": 1796000000.0, "app_version": "0.2.0"})
        store.add_rows(s, "real-ride-0001", "markers", [{"t": 1796000010.0}])
    before = db.read_bytes()
    out = tmp_path / "out"
    summary = run_eval.run(db, out, steps=("e1",))["two_wheeler"]
    assert summary["e1"]["data_source"] == "real"
    assert summary["e1"]["rides"] == 1 and summary["e1"]["fn"] == 1
    assert db.read_bytes() == before
    with session_scope(db) as s:  # synthetic rides still in the live database
        assert s.get(RideSession, "synthetic-ride-1") is not None


def test_field_log_template_has_the_agreed_columns():
    path = config.ROOT_DIR / "eval" / "field_log.csv"
    header = path.read_text(encoding="utf-8").splitlines()[0]
    assert header.split(",") == FIELD_COLUMNS


def test_cli_rejects_unknown_step(tmp_path):
    from typer.testing import CliRunner

    from bumpahead.cli import app

    res = CliRunner().invoke(app, ["eval", "e9", "--out", str(tmp_path)])
    assert res.exit_code == 1
    shutil.rmtree(tmp_path, ignore_errors=True)


def test_results_split_by_vehicle_type(tmp_path):
    db = tmp_path / "live.db"
    init_db(db)
    with session_scope(db) as s:
        store.upsert_session(s, {"id": "bike-ride-0001", "device_id": "d", "mode": "collect",
                                 "started_at": 1796000000.0, "app_version": "0.2.0"})
        store.add_rows(s, "bike-ride-0001", "markers", [{"t": 1796000010.0}])
        store.upsert_session(s, {"id": "car-ride-00001", "device_id": "d", "mode": "collect",
                                 "started_at": 1796001000.0, "app_version": "0.2.0",
                                 "vehicle_type": "car"})
        store.add_rows(s, "car-ride-00001", "markers",
                       [{"t": 1796001010.0}, {"t": 1796001020.0}])
    out = tmp_path / "out"
    by_vehicle = run_eval.run(db, out, steps=("e1", "cost"))
    assert set(by_vehicle) == {"two_wheeler", "car"}
    assert by_vehicle["two_wheeler"]["e1"]["fn"] == 1
    assert by_vehicle["car"]["e1"]["fn"] == 2
    assert by_vehicle["car"]["e1"]["vehicle_label"] == "car proxy"
    for name in ("e1_bumps.csv", "data_cost.csv"):
        rows = list(csv.DictReader((out / name).open(encoding="utf-8")))
        assert {r["vehicle_type"] for r in rows} == {"two_wheeler", "car"}, name
    assert "car proxy" in (out / "summary.md").read_text(encoding="utf-8")


def test_unknown_vehicle_type_is_rejected(tmp_path):
    db = tmp_path / "v.db"
    init_db(db)
    with session_scope(db) as s, pytest.raises(ValueError):
        store.upsert_session(s, {"id": "boat-ride-0001", "device_id": "d", "mode": "collect",
                                 "started_at": 1796000000.0, "vehicle_type": "boat"})
