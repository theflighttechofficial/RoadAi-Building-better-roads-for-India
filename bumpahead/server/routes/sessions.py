"""API routes: sessions and their raw data (PLAN 6.11).

Every batch endpoint takes `{"batch_id": "<uuid>", "items": [...]}`. A batch id that was stored
before is ignored, so the phone can safely retry an upload whose response was lost. Each row is
range-checked (coordinates, speed, time) before anything is written.

Rider-level sessions (docs/privacy.md) may not upload tracks, raw motion or video: those
endpoints answer 403.
"""

from __future__ import annotations

import time
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Path, Request
from pydantic import BaseModel, Field, field_validator
from sqlmodel import Session

from bumpahead import config, store
from bumpahead.db import RideSession
from bumpahead.server.app import get_db

router = APIRouter(prefix="/api/sessions", tags=["sessions"])

SESSION_ID_PATTERN = r"^[A-Za-z0-9_-]{8,64}$"
Sid = Annotated[str, Path(pattern=SESSION_ID_PATTERN, description="session id")]
Lat = Annotated[float, Field(ge=-90, le=90)]
Lon = Annotated[float, Field(ge=-180, le=180)]
Speed = Annotated[float | None, Field(default=None, ge=0, le=config.MAX_SPEED_MPS)]
Heading = Annotated[float | None, Field(default=None, ge=0, le=360)]
Accuracy = Annotated[float | None, Field(default=None, ge=0, le=10000)]


def check_time(t: float) -> float:
    """Reject times before 2026 or more than FUTURE_SLACK_S in the future."""
    if t < config.EARLIEST_T:
        raise ValueError("timestamp is before 2026-01-01")
    if t > time.time() + config.FUTURE_SLACK_S:
        raise ValueError("timestamp is in the future")
    return t


class Stamped(BaseModel):
    t: float

    @field_validator("t")
    @classmethod
    def _t(cls, v: float) -> float:
        return check_time(v)


class SessionIn(BaseModel):
    id: str = Field(pattern=SESSION_ID_PATTERN)
    device_id: str = Field(min_length=4, max_length=64)
    mode: str = Field(pattern=r"^(collect|ride|ride_control)$")
    lang: str = Field(default="en", pattern=r"^(en|ta)$")
    raining: bool = False
    started_at: float
    app_version: str = Field(default="", max_length=40)
    video_started_at: float | None = None
    consent: str = Field(default="rider", pattern=r"^(rider|trial)$")
    consent_version: str = Field(default="", max_length=16)
    vehicle_type: str = Field(default="two_wheeler", pattern=r"^(two_wheeler|car|bicycle)$")

    @field_validator("started_at")
    @classmethod
    def _started(cls, v: float) -> float:
        return check_time(v)


class TrackIn(Stamped):
    lat: Lat
    lon: Lon
    speed_mps: Speed = None
    heading_deg: Heading = None
    accuracy_m: Accuracy = None


class EventIn(TrackIn):
    peak: float = Field(ge=0, le=500)
    p2p: float = Field(ge=0, le=1000)
    duration_ms: float = Field(ge=0, le=60000)


class MarkerIn(Stamped):
    lat: Lat | None = None
    lon: Lon | None = None
    type: str = Field(default="pothole", pattern=r"^(pothole|speed_breaker|other)$")


class WarningIn(Stamped):
    hazard_id: int = Field(ge=0)
    distance_m: float = Field(ge=0, le=10000)
    speed_mps: float = Field(ge=0, le=config.MAX_SPEED_MPS)
    played: bool
    lat: Lat | None = None
    lon: Lon | None = None
    heard: bool | None = None

    @field_validator("heard")
    @classmethod
    def _heard(cls, v: bool | None) -> bool | None:
        # Only a tap is evidence. No tap means unknown, never "not heard".
        return True if v else None


class CleanPassIn(Stamped):
    hazard_id: int = Field(ge=0)
    lat: Lat
    lon: Lon
    heading_deg: Heading = None
    speed_mps: Speed = None


BatchId = Annotated[str, Field(pattern=r"^[A-Za-z0-9-]{8,64}$")]
Items = Field(max_length=config.MAX_BATCH_ITEMS)


class TrackBatch(BaseModel):
    batch_id: BatchId
    items: list[TrackIn] = Items


class EventBatch(BaseModel):
    batch_id: BatchId
    items: list[EventIn] = Items


class MarkerBatch(BaseModel):
    batch_id: BatchId
    items: list[MarkerIn] = Items


class WarningBatch(BaseModel):
    batch_id: BatchId
    items: list[WarningIn] = Items


class CleanPassBatch(BaseModel):
    batch_id: BatchId
    items: list[CleanPassIn] = Items


class FinishIn(BaseModel):
    ended_at: float | None = None
    distance_m: float | None = Field(default=None, ge=0, le=2_000_000)


class MotionIn(BaseModel):
    seq: int = Field(ge=0, le=1_000_000)
    samples: list[Annotated[list[float], Field(min_length=4, max_length=4)]] = Field(
        max_length=config.MAX_MOTION_SAMPLES)


def _add(db: Session, sid: str, kind: str, batch: BaseModel) -> dict[str, Any]:
    items = batch.items  # type: ignore[attr-defined]
    duplicate = store.batch_seen(db, batch.batch_id)  # type: ignore[attr-defined]
    try:
        n = store.add_rows(db, sid, kind, [r.model_dump() for r in items],
                           batch_id=batch.batch_id)  # type: ignore[attr-defined]
    except KeyError:
        raise HTTPException(404, "unknown session") from None
    return {"received": len(items), "added": n, "duplicate": duplicate}


@router.get("")
def list_sessions(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    """All sessions, newest first, with row counts (for replay mode)."""
    from sqlmodel import func, select

    from bumpahead.db import BumpEvent, TrackPoint, WarningLog

    def counts(model: Any) -> dict[str, int]:
        q = select(model.session_id, func.count()).group_by(model.session_id)
        return dict(db.exec(q).all())

    track, events, warnings = counts(TrackPoint), counts(BumpEvent), counts(WarningLog)
    order = RideSession.started_at.desc()  # type: ignore[attr-defined]
    rows = db.exec(select(RideSession).order_by(order)).all()
    return [{
        "id": s.id, "mode": s.mode, "lang": s.lang, "raining": s.raining, "consent": s.consent,
        "vehicle_type": s.vehicle_type,
        "started_at": s.started_at, "ended_at": s.ended_at, "app_version": s.app_version,
        "synthetic": s.app_version.startswith("synthetic"),
        "track_points": track.get(s.id, 0), "events": events.get(s.id, 0),
        "warnings": warnings.get(s.id, 0),
    } for s in rows]


@router.post("")
def create_session(body: SessionIn, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Create a session. The id comes from the phone; repeating the call is harmless."""
    s = store.upsert_session(db, body.model_dump())
    return {"id": s.id}


@router.post("/{sid}/track")
def add_track(sid: Sid, body: TrackBatch, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Batch of 1 Hz track points."""
    return _add(db, sid, "track", body)


@router.post("/{sid}/events")
def add_events(sid: Sid, body: EventBatch, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Batch of bump events."""
    return _add(db, sid, "events", body)


@router.post("/{sid}/markers")
def add_markers(sid: Sid, body: MarkerBatch, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Batch of pillion MARK taps (ground truth for evaluation)."""
    return _add(db, sid, "markers", body)


@router.post("/{sid}/warnings")
def add_warnings(sid: Sid, body: WarningBatch, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Batch of warning logs (played or, in ride_control mode, silent)."""
    return _add(db, sid, "warnings", body)


@router.post("/{sid}/clean_passes")
def add_clean_passes(sid: Sid, body: CleanPassBatch,
                     db: Session = Depends(get_db)) -> dict[str, Any]:
    """Batch of clean passes found on the phone (hazard passed with no jolt)."""
    return _add(db, sid, "clean_passes", body)


@router.post("/{sid}/motion")
def add_motion(sid: Sid, body: MotionIn, db: Session = Depends(get_db)) -> dict[str, int]:
    """Raw accelerometer samples [t, ax, ay, az] (collect mode), kept for calibration."""
    if db.get(RideSession, sid) is None:
        raise HTTPException(404, "unknown session")
    store.check_consent(db, sid, "motion")
    store.save_motion_chunk(sid, body.seq, body.samples)
    return {"received": len(body.samples)}


@router.post("/{sid}/finish")
def finish(sid: Sid, request: Request, body: FinishIn | None = None,
           db: Session = Depends(get_db)) -> dict[str, Any]:
    """Close the session, trim the privacy zones, join video chunks and rebuild hazards."""
    try:
        s = store.finish_session(db, sid, body.ended_at if body else None,
                                 body.distance_m if body else None)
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
def export(sid: Sid, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Full session JSON (bumpahead-session v1), for replay mode and sharing."""
    try:
        return store.export_session(db, sid)
    except KeyError:
        raise HTTPException(404, "unknown session") from None
