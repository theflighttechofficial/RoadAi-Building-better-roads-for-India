"""M3: synthetic demo seed, fix-first report, session list, replay through warn.py."""

from __future__ import annotations

import csv
import io

import pytest

from bumpahead import config, store
from bumpahead.db import init_db, session_scope
from bumpahead.demo import RIDES, seed_demo
from bumpahead.hazards import rebuild
from bumpahead.report import COLUMNS, fix_first_rows, to_csv, to_html
from bumpahead.warn import replay


@pytest.fixture(autouse=True)
def _media(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "MEDIA_DIR", tmp_path / "media")


@pytest.fixture
def seeded(db_path):
    init_db(db_path)
    with session_scope(db_path) as s:
        seed_demo(s)
        counts = rebuild(s)
    return counts


def test_seed_demo_shows_confirm_retire_and_direction(seeded, db_path):
    assert seeded == {"hazards": 7, "candidate": 0, "confirmed": 6, "retired": 1}
    with session_scope(db_path) as s:
        rows = fix_first_rows(s)
    assert len(rows) == 6  # retired one left out
    assert [r["rank"] for r in rows] == list(range(1, 7))
    assert [r["danger"] for r in rows] == sorted((r["danger"] for r in rows), reverse=True)


def test_seed_demo_is_repeatable(seeded, db_path):
    with session_scope(db_path) as s:
        first = [(r["hazard_id"], r["danger"]) for r in fix_first_rows(s)]
        seed_demo(s)
        rebuild(s)
        assert [(r["hazard_id"], r["danger"]) for r in fix_first_rows(s)] == first


def test_replay_ride_session_warns_before_confirmed_hazards(seeded, db_path):
    with session_scope(db_path) as s:
        track = store.export_session(s, "synthetic-ride-8")["track"]
        from bumpahead.server.routes.hazards import list_hazards

        hazards = list_hazards(bbox=None, status="all", db=s)
    warnings = replay(track, hazards, "en")
    eastbound_confirmed = [h for h in hazards if h["status"] == "confirmed"
                           and 45 < (h["heading_deg"] or 0) < 135]
    assert len({w["hazard_id"] for w in warnings}) == len(eastbound_confirmed) == 5
    assert all(w["distance_m"] <= w["d_warn"] for w in warnings)


def test_csv_and_html(seeded, db_path):
    with session_scope(db_path) as s:
        rows = fix_first_rows(s, "http://x")
    parsed = list(csv.DictReader(io.StringIO(to_csv(rows))))
    assert list(parsed[0]) == COLUMNS
    assert parsed[0]["osm_link"].startswith("https://www.openstreetmap.org/")
    page = to_html(rows, 1765440000.0)
    assert "fix-first" in page and "OpenStreetMap" in page


def test_api_report_and_session_list(client, db_path):
    with session_scope(db_path) as s:
        seed_demo(s)
        rebuild(s)
    r = client.get("/api/report.csv")
    assert r.status_code == 200 and r.text.startswith("rank,")
    assert client.get("/api/report.html").status_code == 200
    sessions = client.get("/api/sessions").json()
    assert len(sessions) == len(RIDES) and all(x["synthetic"] for x in sessions)
    for page in ("/map.html", "/replay.html", "/ride.html", "/tests.html",
                 "/vendor/leaflet/leaflet.js", "/fixtures/warn_cases.json"):
        assert client.get(page).status_code == 200, page


def test_stats_endpoint(client, db_path):
    assert client.get("/api/stats").json()["rides"] == 0
    with session_scope(db_path) as s:
        seed_demo(s)
        rebuild(s)
    st = client.get("/api/stats").json()
    assert st["rides"] == st["synthetic_rides"] == len(RIDES)
    assert st["hazards"] == {"confirmed": 6, "candidate": 0, "retired": 1}
    assert st["km"] > 10 and st["bumps"] > 20


def test_approach_profile_splits_modes(client, db_path):
    with session_scope(db_path) as s:
        seed_demo(s)
        rebuild(s)
    r = client.get("/api/analysis/approach").json()
    assert r["data_source"] == "synthetic"
    assert r["n_ride"] >= 1 and r["n_ride_control"] >= 1
    assert len(r["bins"]) == len(r["ride"]) == len(r["ride_control"])
    # The synthetic warned ride is programmed to slow near potholes; the chart must show it.
    assert r["ride"][0] < r["ride_control"][0]
