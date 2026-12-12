"""ADDENDUM_C (strategy C): consent levels, HEARD, marker types, open feed, device delete,
retention purge, crash cross-check, data cost, trial summary and the column migration."""

from __future__ import annotations

import csv
import io
import sqlite3
import uuid

import pytest
from sqlmodel import Session, select

from bumpahead import config, store
from bumpahead.analysis import eval_data_cost, trial_summary
from bumpahead.db import (
    BumpEvent,
    CleanPass,
    CrashPoint,
    Hazard,
    Marker,
    RideSession,
    TrackPoint,
    UploadStat,
    WarningLog,
    init_db,
)
from bumpahead.geo import offset_latlon
from bumpahead.hazards import rebuild

T0 = 1796000000.0
LAT0, LON0 = 13.0827, 80.2707


@pytest.fixture(autouse=True)
def _media(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "MEDIA_DIR", tmp_path / "media")
    monkeypatch.setattr(config, "WARD_BOUNDARIES", tmp_path / "no-wards.geojson")


def B(items):
    return {"batch_id": str(uuid.uuid4()), "items": items}


def _new(client, sid, consent=None, device="dev-a", mode="ride"):
    body = {"id": sid, "device_id": device, "mode": mode, "started_at": T0}
    if consent:
        body["consent"] = consent
    r = client.post("/api/sessions", json=body)
    assert r.status_code == 200, r.text
    return sid


def _event(t, along=0.0):
    lat, lon = offset_latlon(LAT0, LON0, 0.0, along)
    return {"t": t, "lat": lat, "lon": lon, "speed_mps": 11.0, "heading_deg": 0.0,
            "accuracy_m": 4.0, "peak": 14.0, "p2p": 20.0, "duration_ms": 80.0}


# --- Consent levels -------------------------------------------------------------------------

def test_api_default_is_rider_and_blocks_trial_only_uploads(client):
    sid = _new(client, "rider-sess-01")
    r = client.post(f"/api/sessions/{sid}/track",
                    json=B([{"t": T0 + 1, "lat": LAT0, "lon": LON0}]))
    assert r.status_code == 403 and r.json()["error"]["code"] == "forbidden"
    assert client.post(f"/api/sessions/{sid}/motion",
                       json={"seq": 0, "samples": [[T0, 0, 0, 9.8]]}).status_code == 403
    assert client.post(f"/api/sessions/{sid}/video?seq=0", content=b"x").status_code == 403
    assert client.post(f"/api/sessions/{sid}/events", json=B([_event(T0 + 2)])).status_code == 200
    listed = {s["id"]: s for s in client.get("/api/sessions").json()}
    assert listed[sid]["consent"] == "rider"


def test_collect_mode_needs_trial(client):
    r = client.post("/api/sessions", json={"id": "rider-collect", "device_id": "dev-a",
                                           "mode": "collect", "started_at": T0})
    assert r.status_code == 422
    _new(client, "trial-collect", consent="trial", mode="collect")


def test_trial_session_uploads_track(client):
    sid = _new(client, "trial-sess-01", consent="trial")
    r = client.post(f"/api/sessions/{sid}/track",
                    json=B([{"t": T0 + 1, "lat": LAT0, "lon": LON0}]))
    assert r.status_code == 200 and r.json()["added"] == 1


# --- Markers, HEARD, clean passes, finish distance --------------------------------------------

def test_marker_types_and_heard_and_clean_passes(client, db_path):
    sid = _new(client, "rider-sess-02")
    ok = client.post(f"/api/sessions/{sid}/markers", json=B([
        {"t": T0 + 1, "lat": LAT0, "lon": LON0, "type": "speed_breaker"},
        {"t": T0 + 2, "lat": LAT0, "lon": LON0},
    ]))
    assert ok.status_code == 200
    bad = client.post(f"/api/sessions/{sid}/markers", json=B([{"t": T0 + 3, "type": "cow"}]))
    assert bad.status_code == 422
    client.post(f"/api/sessions/{sid}/warnings", json=B([
        {"t": T0 + 4, "hazard_id": 1, "distance_m": 45, "speed_mps": 11, "played": True,
         "heard": True},
        {"t": T0 + 5, "hazard_id": 2, "distance_m": 45, "speed_mps": 11, "played": True,
         "heard": False},  # "not heard" is never stored: only a tap is evidence
        {"t": T0 + 6, "hazard_id": 3, "distance_m": 45, "speed_mps": 11, "played": True},
    ]))
    r = client.post(f"/api/sessions/{sid}/clean_passes", json=B([
        {"t": T0 + 7, "hazard_id": 1, "lat": LAT0, "lon": LON0, "heading_deg": 0.0,
         "speed_mps": 10.0}]))
    assert r.status_code == 200 and r.json()["added"] == 1
    fin = client.post(f"/api/sessions/{sid}/finish", json={"ended_at": T0 + 60,
                                                           "distance_m": 2500})
    assert fin.status_code == 200
    data = client.get(f"/api/sessions/{sid}/export").json()
    assert [m["type"] for m in data["markers"]] == ["speed_breaker", "pothole"]
    assert [w["heard"] for w in data["warnings"]] == [True, None, None]
    assert len(data["clean_passes"]) == 1
    assert data["session"]["distance_m"] == 2500 and data["session"]["consent"] == "rider"


def test_upload_sizes_are_recorded(client, db_path):
    sid = _new(client, "rider-sess-03")
    client.post(f"/api/sessions/{sid}/events", json=B([_event(T0 + 1)]))
    client.post(f"/api/sessions/{sid}/track", json=B([{"t": T0, "lat": LAT0, "lon": LON0}]))
    with Session(init_db(db_path)) as db:
        stats = db.exec(select(UploadStat)).all()
    assert [(u.session_id, u.kind) for u in stats] == [(sid, "events")]  # 403 not counted
    assert stats[0].bytes > 100


# --- Hazard type from markers ------------------------------------------------------------------

def _two_hits(db, extra_marker_types=()):
    for i in (1, 2):
        sid = f"hit-sess-{i}"
        store.upsert_session(db, {"id": sid, "device_id": f"dev-{i}", "mode": "ride",
                                  "started_at": T0})
        store.add_rows(db, sid, "events", [_event(T0 + i)])
    for j, typ in enumerate(extra_marker_types):
        store.add_rows(db, "hit-sess-1", "markers",
                       [{"t": T0 + 10 + j, "lat": LAT0, "lon": LON0, "type": typ}])
    rebuild(db)


def test_hazard_type_majority_marker_else_pothole(db_path):
    with Session(init_db(db_path)) as db:
        _two_hits(db)
        assert db.exec(select(Hazard)).one().type == "pothole"
        _two_hits(db, ["speed_breaker", "speed_breaker", "pothole"])
        h = db.exec(select(Hazard)).one()
        assert h.type == "speed_breaker" and h.status == "confirmed"


# --- Open feed ------------------------------------------------------------------------------------

def test_feed_confirmed_only(client, db_path):
    with Session(init_db(db_path)) as db:
        _two_hits(db)
        store.upsert_session(db, {"id": "lone-sess", "device_id": "dev-9", "mode": "ride",
                                  "started_at": T0})
        store.add_rows(db, "lone-sess", "events", [_event(T0 + 50, along=500)])  # candidate
        rebuild(db)
    gj = client.get("/api/feed/hazards.geojson")
    assert gj.status_code == 200 and gj.headers["content-type"].startswith("application/geo+json")
    body = gj.json()
    assert body["type"] == "FeatureCollection"
    assert body["properties"]["schema_version"] == config.FEED_SCHEMA_VERSION
    assert "generated_at" in body["properties"]
    assert len(body["features"]) == 1
    props = body["features"][0]["properties"]
    for key in ("id", "type", "danger", "severity", "sessions_hit", "first_seen", "last_seen",
                "status", "heading_deg", "photo_url"):
        assert key in props
    assert "crash_cluster_m" not in props  # no crash data imported
    rows = list(csv.DictReader(io.StringIO(client.get("/api/feed/hazards.csv").text)))
    assert len(rows) == 1 and rows[0]["status"] == "confirmed" and rows[0]["type"] == "pothole"


def test_fix_first_page_groups_by_grid_without_ward_file(client, db_path):
    with Session(init_db(db_path)) as db:
        _two_hits(db)
    page = client.get("/api/report.html").text
    assert "no ward boundary file" in page and "1 km cell" in page
    assert "area" in client.get("/api/report.csv").text.splitlines()[0]


# --- Delete my data -----------------------------------------------------------------------------

def test_delete_device_removes_its_rides_and_rebuilds(client, db_path):
    for i in (1, 2):
        sid = _new(client, f"mine-sess-{i}", device="dev-mine")
        client.post(f"/api/sessions/{sid}/events", json=B([_event(T0 + i)]))
    other = _new(client, "other-sess-1", device="dev-other")
    client.post(f"/api/sessions/{other}/events", json=B([_event(T0 + 9, along=300)]))
    r = client.delete("/api/devices/dev-mine")
    assert r.status_code == 200 and r.json()["sessions"] == 2
    with Session(init_db(db_path)) as db:
        assert {s.id for s in db.exec(select(RideSession)).all()} == {other}
        assert {e.session_id for e in db.exec(select(BumpEvent)).all()} == {other}
        assert len(db.exec(select(Hazard)).all()) == 1  # only the other device's hazard
    assert client.delete("/api/devices/x").status_code == 422  # id too short


# --- Retention purge ----------------------------------------------------------------------------

def test_purge_deletes_raw_data_but_keeps_clean_pass_evidence(db_path):
    with Session(init_db(db_path)) as db:
        _two_hits(db)
        sid = "trial-pass-1"
        store.upsert_session(db, {"id": sid, "device_id": "dev-7", "mode": "ride",
                                  "started_at": T0, "consent": "trial"})
        track = []
        for s in range(75):  # 400 m before to 420 m after: survives the 200 m privacy trim
            lat, lon = offset_latlon(LAT0, LON0, 0.0, -400 + 11 * s)
            track.append({"t": T0 + 100 + s, "lat": lat, "lon": lon, "speed_mps": 11.0,
                          "heading_deg": 0.0})
        store.add_rows(db, sid, "track", track)
        store.finish_session(db, sid, T0 + 200)
        store.save_motion_chunk(sid, 0, [[T0, 0.0, 0.0, 9.8]])
        rebuild(db)
        assert db.exec(select(Hazard)).one().passes_clean == 1
        counts = store.purge(db, older_than_days=30, now=T0 + 31 * 86400)
        assert counts["sessions"] == 1 and counts["clean_passes_kept"] == 1
        assert counts["files"] == 1
        assert not db.exec(select(TrackPoint).where(TrackPoint.session_id == sid)).all()
        rebuild(db)
        assert db.exec(select(Hazard)).one().passes_clean == 1  # evidence survived
        assert db.exec(select(CleanPass)).one().session_id == sid
        # Not old enough: nothing happens.
        assert store.purge(db, older_than_days=30, now=T0 + 31 * 86400)["sessions"] == 0


# --- Crash cross-check --------------------------------------------------------------------------

def test_import_crashes_flags_nearby_hazards(tmp_path, db_path):
    from bumpahead.crashes import import_csv

    csv_path = tmp_path / "crashes.csv"
    lat1, lon1 = offset_latlon(LAT0, LON0, 30.0, 0.0)
    lat2, lon2 = offset_latlon(LAT0, LON0, 60.0, 10.0)
    far_lat, far_lon = offset_latlon(LAT0, LON0, 5000.0, 0.0)
    csv_path.write_text(f"lat,lon,date\n{lat1},{lon1},2026-01-01\n{lat2},{lon2},\n"
                        f"{far_lat},{far_lon},\n", encoding="utf-8")
    with Session(init_db(db_path)) as db:
        _two_hits(db)
        assert db.exec(select(Hazard)).one().crash_cluster_m is None
        assert import_csv(db, csv_path, "test file") == 3
        rebuild(db)
        h = db.exec(select(Hazard)).one()
        assert h.crash_cluster_m is not None and h.crash_cluster_m <= config.CRASH_NEAR_M
        assert {c.source for c in db.exec(select(CrashPoint)).all()} == {"test file"}
    bad = tmp_path / "bad.csv"
    bad.write_text("x,y\n1,2\n", encoding="utf-8")
    with Session(init_db(db_path)) as db, pytest.raises(ValueError):
        import_csv(db, bad, "x")


# --- Data cost and trial summary ---------------------------------------------------------------

def test_data_cost_per_level(tmp_path, db_path):
    with Session(init_db(db_path)) as db:
        for sid, consent, size in (("cost-rider-1", "rider", 20_000),
                                   ("cost-trial-1", "trial", 400_000)):
            store.upsert_session(db, {"id": sid, "device_id": "d1", "mode": "ride",
                                      "started_at": T0, "consent": consent})
            store.finish_session(db, sid, T0 + 600, distance_m=4000)
            db.add(UploadStat(session_id=sid, kind="events", bytes=size, t=T0))
        db.commit()
        summary = eval_data_cost.run(db, tmp_path, "real")
    assert summary["rider_kb_per_km"] == pytest.approx(5.0)
    assert summary["trial_kb_per_km"] == pytest.approx(100.0)
    rows = list(csv.DictReader((tmp_path / "data_cost.csv").open(encoding="utf-8")))
    assert {r["level"] for r in rows} == {"rider", "trial"}
    assert all(r["price_source"] for r in rows)


def test_trial_summary_counts_second_riders(tmp_path, db_path):
    with Session(init_db(db_path)) as db:
        _two_hits(db)  # two devices hit the same hazard
        row = trial_summary.run(db, tmp_path, "real")
    assert row["riders"] == 2 and row["sessions"] == 2
    assert row["hazards_confirmed"] == 1 and row["confirmed_by_second_rider"] == 1
    assert (tmp_path / "trial_summary.csv").exists()


# --- Migration of databases made by older code ------------------------------------------------

def test_old_database_gets_new_columns(tmp_path):
    path = tmp_path / "old.db"
    con = sqlite3.connect(path)
    con.executescript("""
        CREATE TABLE session (id VARCHAR PRIMARY KEY, device_id VARCHAR NOT NULL,
          mode VARCHAR NOT NULL, lang VARCHAR NOT NULL, raining BOOLEAN NOT NULL,
          started_at FLOAT NOT NULL, ended_at FLOAT, app_version VARCHAR NOT NULL,
          video_started_at FLOAT, video_path VARCHAR, trimmed BOOLEAN NOT NULL);
        INSERT INTO session VALUES ('old-sess-1', 'd', 'collect', 'en', 0, 1796000000.0, NULL,
          '0.1.0', NULL, NULL, 0);
        CREATE TABLE marker (id INTEGER PRIMARY KEY, session_id VARCHAR NOT NULL, t FLOAT NOT NULL,
          lat FLOAT, lon FLOAT);
        INSERT INTO marker VALUES (1, 'old-sess-1', 1796000001.0, NULL, NULL);
    """)
    con.commit()
    con.close()
    with Session(init_db(path)) as db:
        s = db.get(RideSession, "old-sess-1")
        assert s.consent == "trial"  # old rides were all field-trial rides with tracks
        assert db.exec(select(Marker)).one().type == "pothole"
        db.add(WarningLog(session_id="old-sess-1", t=1796000002.0, hazard_id=1, distance_m=40,
                          speed_mps=10, played=True))
        db.commit()
        assert db.exec(select(WarningLog)).one().heard is None
