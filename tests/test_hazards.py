"""Hazard rebuild: clustering, heading split, clean passes, status, ids, danger, API."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from sqlmodel import select

from bumpahead import config, store
from bumpahead.danger import danger_breakdown
from bumpahead.db import Hazard, init_db, session_scope
from bumpahead.geo import offset_latlon
from bumpahead.hazards import is_night, rebuild, status_for

LAT0, LON0 = 13.0827, 80.2707
# 12:00 IST on 1 Dec 2026 = 06:30 UTC (daytime in Chennai)
NOON = datetime(2026, 12, 1, 6, 30, tzinfo=UTC).timestamp()


@pytest.fixture(autouse=True)
def _media(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "MEDIA_DIR", tmp_path / "media")


def _add_ride(db, sid, heading=0.0, bumps_at=(), t0=NOON, length_m=600, speed=10.0,
              cross=0.0, raining=False, peak=10.0):
    """A straight ride from 300 m before the origin to 300 m past it. Bumps at metres along."""
    store.upsert_session(db, {"id": sid, "device_id": "dev-test", "mode": "collect",
                              "started_at": t0, "raining": raining})
    import math

    th = math.radians(heading)

    def at(along):
        east = along * math.sin(th) + cross * math.cos(th)
        north = along * math.cos(th) - cross * math.sin(th)
        return offset_latlon(LAT0, LON0, east, north)

    track = []
    n = int(length_m / speed)
    for i in range(n + 1):
        lat, lon = at(-length_m / 2 + speed * i)
        track.append({"t": t0 + i, "lat": lat, "lon": lon, "speed_mps": speed,
                      "heading_deg": heading, "accuracy_m": 4.0})
    store.add_rows(db, sid, "track", track)
    evs = []
    for along in bumps_at:
        lat, lon = at(along)
        evs.append({"t": t0 + (along + length_m / 2) / speed, "lat": lat, "lon": lon,
                    "speed_mps": speed, "heading_deg": heading, "accuracy_m": 4.0,
                    "peak": peak, "p2p": peak * 1.6, "duration_ms": 60.0})
    store.add_rows(db, sid, "events", evs)
    # Mark as trimmed so the test track is not cut (privacy trim is tested elsewhere).
    sess = db.get(store.RideSession, sid)
    sess.trimmed = True
    db.add(sess)
    db.commit()


def _hazards(db):
    return db.exec(select(Hazard).order_by(Hazard.id)).all()


@pytest.fixture
def db(db_path):
    init_db(db_path)
    with session_scope(db_path) as s:
        yield s


def test_single_ride_makes_candidate(db):
    _add_ride(db, "ride-a", bumps_at=[0])
    assert rebuild(db)["candidate"] == 1
    (h,) = _hazards(db)
    assert h.sessions_hit == 1 and h.status == "candidate"


def test_two_rides_confirm(db):
    _add_ride(db, "ride-a", bumps_at=[0])
    _add_ride(db, "ride-b", bumps_at=[4], t0=NOON + 3600)  # 4 m away: same pothole
    rebuild(db)
    (h,) = _hazards(db)
    assert h.sessions_hit == 2 and h.hits == 2
    assert h.confidence == pytest.approx(0.75)
    assert h.status == "confirmed"


def test_far_apart_bumps_are_separate_hazards(db):
    _add_ride(db, "ride-a", bumps_at=[0, 40])
    assert rebuild(db)["hazards"] == 2


def test_opposite_directions_split(db):
    """Same spot, hit going north and going south: two hazards (one per carriageway)."""
    _add_ride(db, "ride-n", heading=0, bumps_at=[0])
    _add_ride(db, "ride-s", heading=180, bumps_at=[0], t0=NOON + 600)
    rebuild(db)
    hs = _hazards(db)
    assert len(hs) == 2
    assert sorted(round(h.heading_deg) for h in hs) == [0, 180]


def test_clean_passes_retire_a_repaired_pothole(db):
    _add_ride(db, "ride-a", bumps_at=[0])
    for i in range(4):  # four later rides pass the same spot without a jolt
        _add_ride(db, f"clean-{i}", t0=NOON + 3600 * (i + 1))
    rebuild(db)
    (h,) = _hazards(db)
    assert h.passes_clean == 4
    assert h.confidence == pytest.approx(2 / 7, abs=1e-4)  # stored to 4 decimals
    assert h.status == "retired"


def test_opposite_direction_pass_is_not_clean_pass(db):
    _add_ride(db, "ride-a", heading=0, bumps_at=[0])
    _add_ride(db, "ride-s", heading=180, t0=NOON + 600)
    rebuild(db)
    (h,) = _hazards(db)
    assert h.passes_clean == 0


def test_pass_far_to_the_side_is_not_clean_pass(db):
    _add_ride(db, "ride-a", bumps_at=[0])
    _add_ride(db, "ride-b", cross=20, t0=NOON + 600)  # parallel road 20 m away
    rebuild(db)
    assert _hazards(db)[0].passes_clean == 0


def test_ids_stable_across_rebuilds(db):
    _add_ride(db, "ride-a", bumps_at=[0, 100])
    rebuild(db)
    first = [(h.id, round(h.lat, 6)) for h in _hazards(db)]
    _add_ride(db, "ride-b", bumps_at=[2], t0=NOON + 600)
    rebuild(db)
    second = [(h.id, round(h.lat, 6)) for h in _hazards(db)]
    assert [i for i, _ in first] == [i for i, _ in second]


def test_rain_and_night_raise_danger(db):
    _add_ride(db, "day", bumps_at=[0], peak=9.0)
    _add_ride(db, "wet-night", bumps_at=[200], peak=9.0, raining=True,
              t0=datetime(2026, 12, 1, 15, 0, tzinfo=UTC).timestamp(), length_m=900)
    rebuild(db)
    by_wet = {h.wet_hits: h for h in _hazards(db)}
    assert by_wet[1].night_hits == 1
    assert by_wet[1].danger > by_wet[0].danger


def test_night_flag():
    assert not is_night(LAT0, LON0, NOON)
    assert is_night(LAT0, LON0, datetime(2026, 12, 1, 15, 0, tzinfo=UTC).timestamp())  # 20:30 IST


@pytest.mark.parametrize(("sh", "pc", "label", "expected"), [
    (1, 0, None, "candidate"),
    (2, 0, None, "confirmed"),
    (1, 0, 0.8, "confirmed"),
    (2, 3, None, "candidate"),   # conf 3/7 = 0.43
    (2, 7, None, "retired"),     # conf 3/11 = 0.27
    (1, 4, 0.9, "retired"),      # repaired even if the camera once saw it
])
def test_status_rules(sh, pc, label, expected):
    conf = (sh + 1) / (sh + pc + 2)
    assert status_for(sh, pc, conf, label) == expected


def test_danger_breakdown_example():
    b = danger_breakdown(median_peak=12.0, sessions_hit=2, night_hits=1, wet_hits=0)
    # severity 0.8, exposure 0.7, condition 1.3 -> 0.728
    assert b == {"severity": 0.8, "exposure": 0.7, "condition": 1.3, "danger": 73}


def test_api_lists_confirmed_and_finish_rebuilds(client):
    sess = {"device_id": "dev-test", "mode": "ride", "started_at": NOON}
    for i, sid in enumerate(["sess-aaaa", "sess-bbbb"]):
        client.post("/api/sessions", json={"id": sid, **sess})
        lat, lon = offset_latlon(LAT0, LON0, 0, 2 * i)
        client.post(f"/api/sessions/{sid}/events", json={"batch_id": f"b-{sid}", "items": [{
            "t": NOON + i, "lat": lat, "lon": lon, "speed_mps": 10, "heading_deg": 0,
            "peak": 11, "p2p": 18, "duration_ms": 50}]})
        r = client.post(f"/api/sessions/{sid}/finish", json={})
    assert r.json()["hazards"]["confirmed"] == 1
    hz = client.get("/api/hazards").json()
    assert len(hz) == 1 and hz[0]["status"] == "confirmed"
    assert set(hz[0]["breakdown"]) == {"severity", "exposure", "condition", "danger"}
    detail = client.get(f"/api/hazards/{hz[0]['id']}").json()
    assert [o["kind"] for o in detail["observations"]] == ["hit", "hit"]
    s, w, n, e = LAT0 + 0.01, LON0 + 0.01, LAT0 + 0.02, LON0 + 0.02
    assert client.get(f"/api/hazards?bbox={s},{w},{n},{e}").json() == []
