"""M1: session API, privacy trim, export/import round trip, Sensor Logger importer."""

from __future__ import annotations

import csv
import io
import json
import math
import uuid
import zipfile

import pytest
from sqlmodel import select

from bumpahead import config, store
from bumpahead.db import TrackPoint, init_db, session_scope
from bumpahead.geo import offset_latlon
from bumpahead.importers.sensor_logger import import_zip

T0 = 1796000000.0  # 2026-11-29, inside the accepted time range
LAT0, LON0 = 13.0827, 80.2707


@pytest.fixture(autouse=True)
def _media(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "MEDIA_DIR", tmp_path / "media")


def B(items, batch_id=None):
    """Wrap rows in the batch envelope the phone sends."""
    return {"batch_id": batch_id or str(uuid.uuid4()), "items": items}


def _session(sid="sess-0001", mode="ride", consent="trial"):
    return {"id": sid, "device_id": "dev-abc", "mode": mode, "lang": "ta", "raining": False,
            "started_at": T0, "app_version": "test", "consent": consent}


def _track(n=60, speed=10.0):
    """n seconds heading north at `speed` m/s."""
    pts = []
    for i in range(n):
        lat, lon = offset_latlon(LAT0, LON0, 0.0, speed * i)
        pts.append({"t": T0 + i, "lat": lat, "lon": lon, "speed_mps": speed,
                    "heading_deg": 0.0, "accuracy_m": 4.0})
    return pts


def test_create_session_is_idempotent(client):
    assert client.post("/api/sessions", json=_session()).json() == {"id": "sess-0001"}
    assert client.post("/api/sessions", json=_session()).status_code == 200


def test_bad_mode_rejected(client):
    assert client.post("/api/sessions", json=_session(mode="race")).status_code == 422


def test_batches_skip_duplicates(client):
    client.post("/api/sessions", json=_session())
    body = B(_track(10))
    r = client.post("/api/sessions/sess-0001/track", json=body).json()
    assert r["added"] == 10 and r["duplicate"] is False
    # The phone retries the same batch after a dropped response.
    r = client.post("/api/sessions/sess-0001/track", json=body).json()
    assert r["added"] == 0 and r["duplicate"] is True
    # A new batch id with rows already stored (same timestamps) adds nothing either.
    assert client.post("/api/sessions/sess-0001/track", json=B(_track(10))).json()["added"] == 0


def test_unknown_session_404(client):
    assert client.post("/api/sessions/nope-0000/track", json=B(_track(2))).status_code == 404


def test_finish_trims_200m_at_both_ends(client, db_path):
    client.post("/api/sessions", json=_session())
    client.post("/api/sessions/sess-0001/track", json=B(_track(100, speed=10.0)))  # 990 m route
    r = client.post("/api/sessions/sess-0001/finish", json={"ended_at": T0 + 100})
    assert r.status_code == 200
    with session_scope(db_path) as s:
        ts = sorted(p.t for p in s.exec(select(TrackPoint)).all())
    # Points 0..20 (<=200 m from start) and 79..99 (<=200 m from end) are gone.
    assert len(ts) == 100 - 21 - 21
    assert ts[0] == T0 + 21


def test_export_import_round_trip(client, db_path, tmp_path):
    client.post("/api/sessions", json=_session())
    client.post("/api/sessions/sess-0001/track", json=B(_track(30)))
    ev = {**_track(30)[10], "peak": 9.5, "p2p": 15.0, "duration_ms": 50.0}
    client.post("/api/sessions/sess-0001/events", json=B([ev]))
    client.post("/api/sessions/sess-0001/markers",
                json=B([{"t": T0 + 10.2, "lat": ev["lat"], "lon": ev["lon"]}]))
    client.post("/api/sessions/sess-0001/warnings", json=B([{
        "t": T0 + 5, "hazard_id": 1, "distance_m": 47.0, "speed_mps": 10.0, "played": False}]))
    client.post("/api/sessions/sess-0001/finish", json={"ended_at": T0 + 30})
    data = client.get("/api/sessions/sess-0001/export").json()
    assert data["format"] == "bumpahead-session"
    assert data["session"]["trimmed"] is True
    assert len(data["events"]) == 1 and len(data["markers"]) == 1 and len(data["warnings"]) == 1

    other = tmp_path / "other.db"
    init_db(other)
    with session_scope(other) as s:
        store.import_session(s, data)
        again = store.export_session(s, "sess-0001")
    assert again["events"] == data["events"]
    assert again["track"] == data["track"]


def test_motion_chunks_saved_and_loaded(client):
    client.post("/api/sessions", json=_session(mode="collect"))
    client.post("/api/sessions/sess-0001/motion", json={"seq": 1, "samples": [[T0 + 1, 0, 0, 9.8]]})
    client.post("/api/sessions/sess-0001/motion", json={"seq": 0, "samples": [[T0, 0, 0, 9.8]]})
    rows = store.load_motion("sess-0001")
    assert [r[0] for r in rows] == [T0, T0 + 1]


def test_video_chunks_joined_on_finish(client):
    client.post("/api/sessions", json=_session(mode="collect"))
    client.post("/api/sessions/sess-0001/video?seq=1", content=b"world")
    client.post("/api/sessions/sess-0001/video?seq=0", content=b"hello ")
    client.post("/api/sessions/sess-0001/finish", json={})
    out = config.MEDIA_DIR / "sess-0001" / "video.webm"
    assert out.read_bytes() == b"hello world"


def _sensor_logger_zip(path, in_g=False):
    """A tiny synthetic Sensor Logger export: 20 s north at 30 km/h, one jolt at 10 s."""
    hz, v = 100, 30 / 3.6
    acc = io.StringIO()
    w = csv.writer(acc)
    w.writerow(["time", "seconds_elapsed", "z", "y", "x"])
    for i in range(20 * hz):
        t = i / hz
        z = 9.81
        if 10.0 <= t < 10.5:
            z += 14 * math.exp(-(t - 10) / 0.08) * math.sin(2 * math.pi * 15 * (t - 10))
        z += 0.3 * math.sin(i * 1.7)  # deterministic "road vibration"
        scale = 1 / 9.80665 if in_g else 1.0
        w.writerow([int((T0 + t) * 1e9), t, z * scale, 0.1 * scale, 0.05 * scale])
    loc = io.StringIO()
    w = csv.writer(loc)
    w.writerow(["time", "seconds_elapsed", "bearingAccuracy", "speedAccuracy", "verticalAccuracy",
                "horizontalAccuracy", "speed", "bearing", "altitude", "longitude", "latitude"])
    for s in range(21):
        lat, lon = offset_latlon(LAT0, LON0, 0, v * s)
        w.writerow([int((T0 + s) * 1e9), s, 5, 1, 3, 4.0, v, 0.0, 10, lon, lat])
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("TotalAcceleration.csv", acc.getvalue())
        zf.writestr("Location.csv", loc.getvalue())
    return path


@pytest.mark.parametrize("in_g", [False, True])
def test_sensor_logger_import_detects_jolt(db_path, tmp_path, in_g):
    init_db(db_path)
    z = _sensor_logger_zip(tmp_path / "ride.zip", in_g=in_g)
    with session_scope(db_path) as s:
        sess = import_zip(s, z)
        data = store.export_session(s, sess.id)
    assert len(data["events"]) == 1
    assert abs(data["events"][0]["t"] - (T0 + 10)) < 0.1
    assert data["session"]["mode"] == "collect"
    json.dumps(data)  # exportable


def test_import_of_untrimmed_phone_file_applies_trim(db_path):
    init_db(db_path)
    data = {"format": "bumpahead-session", "version": 1, "session": _session(),
            "track": _track(100), "events": [], "markers": [], "warnings": []}
    with session_scope(db_path) as s:
        store.import_session(s, data)
        again = store.export_session(s, "sess-0001")
    assert len(again["track"]) == 100 - 21 - 21
    assert again["session"]["trimmed"] is True
