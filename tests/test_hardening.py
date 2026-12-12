"""Part 2: health check, error format, input limits, batch ids, video upload safety."""

from __future__ import annotations

import time
import uuid

import pytest

from bumpahead import config

NOW = time.time()


@pytest.fixture(autouse=True)
def _media(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "MEDIA_DIR", tmp_path / "media")


def _session(client, sid="sess-hard-01"):
    r = client.post("/api/sessions", json={"id": sid, "device_id": "dev-test", "mode": "ride",
                                           "started_at": NOW - 60, "consent": "trial"})
    assert r.status_code == 200, r.text
    return sid


def _point(**kw):
    p = {"t": NOW - 30, "lat": 13.08, "lon": 80.27, "speed_mps": 10.0, "heading_deg": 90.0,
         "accuracy_m": 5.0}
    p.update(kw)
    return p


def _batch(items, batch_id=None):
    return {"batch_id": batch_id or str(uuid.uuid4()), "items": items}


def test_health(client):
    r = client.get("/api/health").json()
    assert r == {"status": "ok", "version": config.APP_VERSION, "db": "ok", "hazards": 0}


def test_error_shape_for_404_and_422(client):
    r = client.get("/api/hazards/999")
    assert r.status_code == 404
    assert r.json() == {"error": {"code": "not_found", "message": "unknown hazard"}}
    r = client.post("/api/sessions", json={"id": "x"})
    assert r.status_code == 422
    assert r.json()["error"]["code"] == "invalid_input"


@pytest.mark.parametrize("bad", [
    {"lat": 91.0}, {"lon": -181.0}, {"speed_mps": -1.0}, {"speed_mps": 100.0},
    {"heading_deg": 400.0}, {"t": NOW + 3600}, {"t": 1735689600.0},  # 2025-01-01
])
def test_row_limits(client, bad):
    sid = _session(client)
    r = client.post(f"/api/sessions/{sid}/track", json=_batch([_point(**bad)]))
    assert r.status_code == 422, bad


def test_too_many_items_rejected(client, monkeypatch):
    sid = _session(client)
    rows = [_point(t=NOW - 3000 + i) for i in range(config.MAX_BATCH_ITEMS + 1)]
    assert client.post(f"/api/sessions/{sid}/track", json=_batch(rows)).status_code == 422


def test_plain_list_without_batch_id_rejected(client):
    sid = _session(client)
    assert client.post(f"/api/sessions/{sid}/track", json=[_point()]).status_code == 422


def test_duplicate_batch_ignored(client):
    sid = _session(client)
    body = _batch([_point(t=NOW - 10)])
    first = client.post(f"/api/sessions/{sid}/markers", json={
        "batch_id": body["batch_id"], "items": [{"t": NOW - 10}]}).json()
    again = client.post(f"/api/sessions/{sid}/markers", json={
        "batch_id": body["batch_id"], "items": [{"t": NOW - 5}]}).json()
    assert first["added"] == 1 and again == {"received": 1, "added": 0, "duplicate": True}
    export = client.get(f"/api/sessions/{sid}/export").json()
    assert len(export["markers"]) == 1


@pytest.mark.parametrize("sid", ["..%2F..%2Fetc", "a/../../b", "short", "bad id!!x"])
def test_unsafe_session_ids_rejected(client, sid):
    r = client.post(f"/api/sessions/{sid}/video?seq=0", content=b"x")
    assert 400 <= r.status_code < 500  # refused (path may not even reach the API)
    assert not (config.MEDIA_DIR.parent / "etc").exists()


def test_video_chunk_size_limit(client, monkeypatch):
    sid = _session(client)
    monkeypatch.setattr(config, "VIDEO_CHUNK_MAX_MB", 0.001)  # about 1 KB
    assert client.post(f"/api/sessions/{sid}/video?seq=0", content=b"x" * 500).status_code == 200
    r = client.post(f"/api/sessions/{sid}/video?seq=1", content=b"x" * 5000)
    assert r.status_code == 413
    assert r.json()["error"]["code"] == "too_large"


def test_video_seq_must_be_integer(client):
    sid = _session(client)
    assert client.post(f"/api/sessions/{sid}/video?seq=../x", content=b"x").status_code == 422


def test_cors_off_by_default(client):
    r = client.options("/api/health", headers={"Origin": "https://evil.example",
                                               "Access-Control-Request-Method": "GET"})
    assert "access-control-allow-origin" not in r.headers


def test_service_worker_version_matches_app():
    import re

    from bumpahead import config

    sw = (config.WEB_DIR / "sw.js").read_text(encoding="utf-8")
    assert re.search(r'const VERSION = "([^"]+)"', sw).group(1) == config.APP_VERSION
    ride = (config.WEB_DIR / "ride.html").read_text(encoding="utf-8")
    assert f'const APP_VERSION = "{config.APP_VERSION}"' in ride


def test_outbox_sends_batch_ids():
    from bumpahead import config

    js = (config.WEB_DIR / "js" / "store.js").read_text(encoding="utf-8")
    assert "crypto.randomUUID()" in js and "batch_id: item.batchId" in js
