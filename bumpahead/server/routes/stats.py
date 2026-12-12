"""API routes: network summary for the homepage."""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from fastapi import APIRouter, Depends
from sqlmodel import Session, func, select

from bumpahead.db import BumpEvent, Hazard, RideSession, TrackPoint, WarningLog
from bumpahead.geo import haversine_m
from bumpahead.server.app import get_db

router = APIRouter(prefix="/api", tags=["stats"])

MAX_GAP_S = 10.0  # do not count distance across GPS gaps longer than this


@router.get("/stats")
def stats(db: Session = Depends(get_db)) -> dict[str, Any]:
    """Counts across all rides: sessions, distance, bumps, hazards by status, warnings."""
    sessions = db.exec(select(RideSession)).all()
    synthetic = sum(1 for s in sessions if s.app_version.startswith("synthetic"))

    km = 0.0
    last: dict[str, TrackPoint] = {}
    for p in db.exec(select(TrackPoint).order_by(TrackPoint.session_id, TrackPoint.t)).all():
        prev = last.get(p.session_id)
        if prev is not None and p.t - prev.t <= MAX_GAP_S:
            km += haversine_m(prev.lat, prev.lon, p.lat, p.lon) / 1000.0
        last[p.session_id] = p

    by_status: dict[str, int] = defaultdict(int)
    for status, n in db.exec(select(Hazard.status, func.count()).group_by(Hazard.status)).all():
        by_status[status] = n
    played = db.exec(select(func.count()).select_from(WarningLog)
                     .where(WarningLog.played == True)).one()  # noqa: E712
    return {
        "rides": len(sessions),
        "synthetic_rides": synthetic,
        "km": round(km, 1),
        "bumps": db.exec(select(func.count()).select_from(BumpEvent)).one(),
        "hazards": {k: by_status.get(k, 0) for k in ("confirmed", "candidate", "retired")},
        "warnings_played": played,
        "last_ride_at": max((s.started_at for s in sessions), default=None),
    }


@router.get("/analysis/approach")
def approach(db: Session = Depends(get_db)) -> dict[str, Any]:
    """Mean approach speed before confirmed hazards, warned rides against control rides."""
    from bumpahead.analysis.approach import profile

    return profile(db)
