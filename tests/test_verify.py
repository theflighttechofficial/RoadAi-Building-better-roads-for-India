"""bumpahead verify with a fake detector and fake frames (no model, video or OpenCV)."""

from __future__ import annotations

import pytest
from sqlmodel import func, select

from bumpahead import config, store
from bumpahead.db import Detection, Hazard, RideSession, init_db, session_scope
from bumpahead.hazards import hazard_dict, rebuild
from bumpahead.verify import Det, frame_times, verify_session

SID = "verify-test-01"
T0 = 1796000000.0


def fake_reader(video, seconds):
    """A 'frame' is just its time; one frame is missing (None) to test the skip."""
    return [None if i == 0 else round(s, 2) for i, s in enumerate(seconds)]


def fake_detector(frame):
    # The middle frame of each burst sees a clear pothole, the others a weak crack.
    if abs((frame % 1) - 0.7) < 0.01:
        return [Det("pothole", 0.82, (10, 20, 110, 90))]
    return [Det("crack", 0.3, (0, 0, 5, 5)), Det("car", 0.99, (0, 0, 1, 1))]


def saved(frame, path):
    path.write_bytes(b"jpeg")


@pytest.fixture
def ride(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "MEDIA_DIR", tmp_path / "media")
    db = tmp_path / "v.db"
    init_db(db)
    video = tmp_path / "ride.webm"
    video.write_bytes(b"x")
    with session_scope(db) as s:
        store.upsert_session(s, {"id": SID, "device_id": "d", "mode": "collect", "started_at": T0,
                                 "video_started_at": T0})
        store.add_rows(s, SID, "events", [
            {"t": T0 + 10.0, "lat": 13.0, "lon": 80.25, "speed_mps": 8, "heading_deg": 90,
             "accuracy_m": 5, "peak": 9, "p2p": 15, "duration_ms": 50},
            {"t": T0 + 0.5, "lat": 13.01, "lon": 80.25, "speed_mps": 8, "heading_deg": 90,
             "accuracy_m": 5, "peak": 9, "p2p": 15, "duration_ms": 50},  # before the video
        ])
        sess = s.get(RideSession, SID)
        sess.video_path = str(video)
        s.add(sess)
        s.commit()
    return db


def test_frame_times_follow_plan():
    assert frame_times(T0 + 10, T0) == pytest.approx([9.2, 9.45, 9.7, 9.95, 10.2])
    assert frame_times(T0 + 10, T0, offset_s=2.0)[0] == pytest.approx(11.2)


def test_verify_labels_events_and_hazards(ride):
    with session_scope(ride) as s:
        counts = verify_session(s, SID, fake_detector, fake_reader, saved)
        assert counts == {"events": 2, "checked": 1, "labelled": 1}
        rebuild(s)
        labelled = [hazard_dict(h) for h in s.exec(select(Hazard)).all() if h.label]
    assert len(labelled) == 1
    h = labelled[0]
    assert h["label"] == "pothole" and h["label_conf"] == 0.82
    assert h["status"] == "confirmed"  # camera label >= CAMERA_CONFIRM_CONF confirms
    assert h["photo_url"] == f"/api/hazards/{h['id']}/photo"


def test_verify_is_repeatable(ride):
    with session_scope(ride) as s:
        verify_session(s, SID, fake_detector, fake_reader, saved)
        verify_session(s, SID, fake_detector, fake_reader, saved)
        assert s.exec(select(func.count()).select_from(Detection)).one() == 1


def test_verify_needs_video(ride, tmp_path):
    with session_scope(ride) as s:
        with pytest.raises(ValueError, match="no video"):
            verify_session(s, SID, fake_detector, fake_reader, saved, video=str(tmp_path / "none"))
