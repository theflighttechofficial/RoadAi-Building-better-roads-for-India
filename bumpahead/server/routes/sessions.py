"""API routes: sessions and their raw data (PLAN 6.11)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlmodel import Session

from bumpahead import store
from bumpahead.db import RideSession
from bumpahead.server.app import get_db

router = APIRouter(prefix="/api/sessions", tags=["sessions"])


class SessionIn(BaseModel):
    id: str = Field(min_length=8, max_length=64)
    device_id: str = Field(min_length=4, max_length=64)
    mode: str
    lang: str = "en"
    raining: bool = False
    started_at: float
    app_version: str = ""
    video_started_at: float | None = None


class TrackIn(BaseModel):
    t: float
    lat: float
    lon: float
    speed_mps: float | None = None
    heading_deg: float | None = None
    accuracy_m: float | None = None


class EventIn(TrackIn):
    peak: float
    p2p: float
    duration_ms: float


class MarkerIn(BaseModel):
    t: float
    lat: float | None = None
    lon: float | None = None


class WarningIn(BaseModel):
    t: float
    hazard_id: int
    distance_m: float
    speed_mps: float
    played: bool
    lat: float | None = None
    lon: float | None = None


class FinishIn(BaseModel):
    ended_at: float | None = None


class MotionIn(BaseModel):
    seq: int = Field(ge=0)
    samples: list[list[float]]


def _add(db: Session, sid: str, kind: str, rows: list[BaseModel]) -> dict[str, int]:
    try:
        n = store.add_rows(db, sid, kind, [r.model_dump() for r in rows])
    except KeyError:
        raise HTTPException(404, "unknown session") from None
    return {"received": len(rows), "added": n}


@router.get("")
def list_sessions(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    """All sessions, newest first, with row counts (for replay mode)."""
    from sqlmodel import func, select

    from bumpahead.db import BumpEvent, TrackPoint, WarningLog

    def counts(model: Any) -> dict[str, int]:
        q = select(model.session_id, func.count()).group_by(model.session_id)
        return dict(db.exec(q).all())

    track, events, warnings = counts(TrackPoint), counts(BumpEvent), counts(WarningLog)
    rows = db.exec(select(RideSession).order_by(RideSession.started_at.desc())).all()  # type: ignore[attr-defined]
    return [{
        "id": s.id, "mode": s.mode, "lang": s.lang, "raining": s.raining,
        "started_at": s.started_at, "ended_at": s.ended_at, "app_version": s.app_version,
        "synthetic": s.app_version.startswith("synthetic"),
        "track_points": track.get(s.id, 0), "events": events.get(s.id, 0),
        "warnings": warnings.get(s.id, 0),
    } for s in rows]


@router.post("")
def create_session(body: SessionIn, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Create a session. The id comes from the phone; repeating the call is harmless."""
    try:
        s = store.upsert_session(db, body.model_dump())
    except ValueError as e:
        raise HTTPException(422, str(e)) from None
    return {"id": s.id}


@router.post("/{sid}/track")
def add_track(sid: str, body: list[TrackIn], db: Session = Depends(get_db)) -> dict[str, int]:
    """Batch of 1 Hz track points."""
    return _add(db, sid, "track", body)


@router.post("/{sid}/events")
def add_events(sid: str, body: list[EventIn], db: Session = Depends(get_db)) -> dict[str, int]:
    """Batch of bump events."""
    return _add(db, sid, "events", body)


@router.post("/{sid}/markers")
def add_markers(sid: str, body: list[MarkerIn], db: Session = Depends(get_db)) -> dict[str, int]:
    """Batch of pillion MARK taps (ground truth for evaluation)."""
    return _add(db, sid, "markers", body)


@router.post("/{sid}/warnings")
def add_warnings(sid: str, body: list[WarningIn], db: Session = Depends(get_db)) -> dict[str, int]:
    """Batch of warning logs (played or, in ride_control mode, silent)."""
    return _add(db, sid, "warnings", body)


@router.post("/{sid}/motion")
def add_motion(sid: str, body: MotionIn, db: Session = Depends(get_db)) -> dict[str, int]:
    """Raw accelerometer samples [t, ax, ay, az] (collect mode), kept for calibration."""
    if db.get(RideSession, sid) is None:
        raise HTTPException(404, "unknown session")
    store.save_motion_chunk(sid, body.seq, body.samples)
    return {"received": len(body.samples)}


@router.post("/{sid}/finish")
def finish(sid: str, request: Request, body: FinishIn | None = None,
           db: Session = Depends(get_db)) -> dict[str, Any]:
    """Close the session, trim the privacy zones, join video chunks and rebuild hazards."""
    try:
        s = store.finish_session(db, sid, body.ended_at if body else None)
    except KeyError:
        raise HTTPException(404, "unknown session") from None
    from bumpahead.server.routes.media import assemble_video

    assemble_video(db, sid)
    result: dict[str, Any] = {"id": s.id, "ended_at": s.ended_at}
    rebuild = getattr(request.app.state, "rebuild", None)
    if rebuild is not None:
        result["hazards"] = rebuild(db)
    return result


@router.get("/{sid}/export")
def export(sid: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Full session JSON (bumpahead-session v1), for replay mode and sharing."""
    try:
        return store.export_session(db, sid)
    except KeyError:
        raise HTTPException(404, "unknown session") from None
