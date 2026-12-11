"""M0: config, database and server basics."""

from __future__ import annotations

import sqlite3

from bumpahead import config
from bumpahead.db import init_db


def test_warning_distance_at_40_kmh_matches_plan():
    v = 40 / 3.6
    d = max(config.D_MIN_M, v * config.T_REACT + v**2 / (2 * config.A_DECEL) + config.GPS_BUFFER_M)
    assert 46.5 < d < 48.0  # PLAN 6.5: "about 47 m"


def test_public_config_has_only_known_keys():
    pub = config.public_config()
    assert pub["A_MIN"] == config.A_MIN
    assert "DB_PATH" not in pub


def test_init_db_creates_plan_tables(db_path):
    init_db(db_path)
    names = {r[0] for r in sqlite3.connect(db_path).execute(
        "SELECT name FROM sqlite_master WHERE type='table'")}
    for t in ["session", "trackpoint", "bumpevent", "marker", "hazard", "hazardobservation",
              "warning", "detection"]:
        assert t in names


def test_api_config(client):
    r = client.get("/api/config")
    assert r.status_code == 200
    assert r.json()["D_MIN_M"] == config.D_MIN_M


def test_web_index_served(client):
    r = client.get("/")
    assert r.status_code == 200
    assert "BumpAhead" in r.text
