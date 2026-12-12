"""Write and read raw session data. Shared by the API, the importers and the CLI.

Uploads from phones are retried when the network drops, so every batch insert skips rows
that already exist (same session and time stamp). Sending a batch twice is harmless.
"""

from __future__ import annotations

import csv
import time
from pathlib import Path
from typing import Any

from sqlmodel import Session, SQLModel, delete, select

from bumpahead import config
from bumpahead.db import BumpEvent, Marker, RideSession, TrackPoint, WarningLog
from bumpahead.geo import haversine_m

EXPORT_FORMAT = "bumpahead-session"
EXPORT_VERSION = 1

_KINDS: dict[str, type[SQLModel]] = {
    "track": TrackPoint,
    "events": BumpEvent,
    "markers": Marker,
    "warnings": WarningLog,
}
_SESSION_FIELDS = ["id", "device_id", "mode", "lang", "raining", "started_at", "ended_at",
                   "app_version", "video_started_at", "trimmed"]
MODES = ("collect", "ride", "ride_control")


def upsert_session(db: Session, data: dict[str, Any]) -> RideSession:
    """Create a session, or return the existing one with the same id (idempotent)."""
    if data.get("mode") not in MODES:
        raise ValueError(f"mode must be one of {MODES}")
    existing = db.get(RideSession, data["id"])
    if existing is not None:
        if data.get("video_started_at") and not existing.video_started_at:
            existing.video_started_at = data["video_started_at"]
            db.add(existing)
            db.commit()
        return existing
    sess = RideSession(**{k: data[k] for k in _SESSION_FIELDS if k in data and data[k] is not None})
    db.add(sess)
    db.commit()
    db.refresh(sess)
    return sess


def batch_seen(db: Session, batch_id: str | None) -> bool:
    """True if a client batch with this id was already stored."""
    from bumpahead.db import UploadBatch

    return batch_id is not None and db.get(UploadBatch, batch_id) is not None


def add_rows(db: Session, session_id: str, kind: str, rows: list[dict[str, Any]],
             batch_id: str | None = None) -> int:
    """Insert a batch of track points, events, markers or warnings. Returns rows added.

    A batch whose `batch_id` was stored before is ignored (returns 0).
    """
    from bumpahead.db import UploadBatch

    model = _KINDS[kind]
    if db.get(RideSession, session_id) is None:
        raise KeyError(session_id)
    if batch_seen(db, batch_id):
        return 0
    if batch_id is not None:
        db.add(UploadBatch(batch_id=batch_id, session_id=session_id, kind=kind, rows=len(rows),
                           received_at=time.time()))
    if not rows:
        db.commit()
        return 0
    ts = [float(r["t"]) for r in rows]
    have = set(db.exec(select(model.t).where(model.session_id == session_id,  # type: ignore[attr-defined]
                                             model.t >= min(ts), model.t <= max(ts))).all())
    fields = set(model.model_fields) - {"id", "session_id"}
    added = 0
    for r in rows:
        if float(r["t"]) in have:
            continue
        have.add(float(r["t"]))
        db.add(model(session_id=session_id, **{k: v for k, v in r.items() if k in fields}))
        added += 1
    db.commit()
    return added


def trim_privacy(db: Session, session_id: str, radius_m: float = config.PRIVACY_TRIM_M) -> int:
    """Delete track points within `radius_m` of the session's first and last positions.

    This hides where a ride starts and ends (often home or work). Bump events are kept:
    they are hazard locations, not a path. Runs once per session: later calls do nothing.
    Returns the number of points deleted.
    """
    sess = db.get(RideSession, session_id)
    if sess is None or sess.trimmed:
        return 0
    pts = db.exec(select(TrackPoint).where(TrackPoint.session_id == session_id)
                  .order_by(TrackPoint.t)).all()
    if not pts:
        return 0
    first, last = pts[0], pts[-1]
    drop = [p.id for p in pts
            if haversine_m(p.lat, p.lon, first.lat, first.lon) <= radius_m
            or haversine_m(p.lat, p.lon, last.lat, last.lon) <= radius_m]
    if drop:
        db.exec(delete(TrackPoint).where(TrackPoint.id.in_(drop)))  # type: ignore[union-attr]
    sess.trimmed = True
    db.add(sess)
    db.commit()
    return len(drop)


def finish_session(db: Session, session_id: str, ended_at: float | None = None) -> RideSession:
    """Close a session and apply the privacy trim."""
    sess = db.get(RideSession, session_id)
    if sess is None:
        raise KeyError(session_id)
    sess.ended_at = ended_at or sess.ended_at or time.time()
    db.add(sess)
    db.commit()
    trim_privacy(db, session_id)
    db.refresh(sess)
    return sess


def _dump(row: SQLModel) -> dict[str, Any]:
    return row.model_dump(exclude={"id", "session_id"})


def export_session(db: Session, session_id: str) -> dict[str, Any]:
    """Full session as JSON-ready dict (format bumpahead-session v1), for replay and sharing."""
    sess = db.get(RideSession, session_id)
    if sess is None:
        raise KeyError(session_id)
    out: dict[str, Any] = {
        "format": EXPORT_FORMAT,
        "version": EXPORT_VERSION,
        "session": sess.model_dump(include=set(_SESSION_FIELDS)),
    }
    for kind, model in _KINDS.items():
        rows = db.exec(select(model).where(model.session_id == session_id)  # type: ignore[attr-defined]
                       .order_by(model.t)).all()  # type: ignore[attr-defined]
        out[kind] = [_dump(r) for r in rows]
    return out


def import_session(db: Session, data: dict[str, Any], replace: bool = True) -> RideSession:
    """Load a bumpahead-session export. replace=True replaces a session with the same id."""
    if data.get("format") != EXPORT_FORMAT:
        raise ValueError("not a bumpahead-session file")
    sid = data["session"]["id"]
    if replace and db.get(RideSession, sid) is not None:
        delete_session(db, sid)
    sess = upsert_session(db, data["session"])
    for kind in _KINDS:
        add_rows(db, sid, kind, data.get(kind, []))
    if data["session"].get("ended_at"):
        sess.ended_at = data["session"]["ended_at"]
        db.add(sess)
        db.commit()
    if not data["session"].get("trimmed"):
        trim_privacy(db, sid)  # e.g. a ride file downloaded straight from the phone
    db.refresh(sess)
    return sess


def delete_session(db: Session, session_id: str) -> None:
    """Remove a session and its raw rows. Derived hazards are fixed by the next rebuild."""
    from bumpahead.db import Detection, HazardObservation, UploadBatch

    for model in (*_KINDS.values(), Detection, HazardObservation, UploadBatch):
        db.exec(delete(model).where(model.session_id == session_id))  # type: ignore[attr-defined]
    db.exec(delete(RideSession).where(RideSession.id == session_id))  # type: ignore[arg-type]
    db.commit()


# --- Raw motion files (collect mode, for calibration) ---------------------------------------

def motion_dir(session_id: str) -> Path:
    """Folder holding raw motion and video for a session. Rejects unsafe ids."""
    import re

    if not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", session_id):
        raise ValueError("unsafe session id")
    return config.MEDIA_DIR / session_id


def save_motion_chunk(session_id: str, seq: int, samples: list[list[float]]) -> Path:
    """Write one chunk of raw accelerometer samples [t, ax, ay, az]. Re-sending a seq overwrites."""
    d = motion_dir(session_id)
    d.mkdir(parents=True, exist_ok=True)
    path = d / f"motion-{seq:06d}.csv"
    with path.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["t", "ax", "ay", "az"])
        w.writerows(samples)
    return path


def load_motion(session_id: str) -> list[tuple[float, float, float, float]]:
    """All raw motion samples of a session, sorted by time."""
    rows: list[tuple[float, float, float, float]] = []
    for path in sorted(motion_dir(session_id).glob("motion-*.csv")):
        with path.open(newline="") as f:
            r = csv.reader(f)
            next(r, None)
            rows.extend((float(a), float(b), float(c), float(d)) for a, b, c, d in r)
    rows.sort(key=lambda x: x[0])
    return rows
