"""The A/B test segment (D19): a stretch of road whose confirmed hazards E5 scores.

A hazard is inside the segment when it lies within config.AB_SEGMENT_HALF_WIDTH_M of the straight
line between the segment's two ends (measured in a local x/y plane, clamped to the ends).
"""

from __future__ import annotations

import time

from sqlmodel import Session, select

from bumpahead import config
from bumpahead.db import AbSegment, Hazard
from bumpahead.geo import haversine_m, point_segment_xy, to_local_xy


def save_segment(db: Session, name: str, from_lat: float, from_lon: float,
                 to_lat: float, to_lon: float) -> AbSegment:
    """Store a segment as the newest one. A segment with the same name is replaced."""
    for old in db.exec(select(AbSegment).where(AbSegment.name == name)).all():
        db.delete(old)
    seg = AbSegment(name=name, from_lat=from_lat, from_lon=from_lon, to_lat=to_lat,
                    to_lon=to_lon, created_at=time.time())
    db.add(seg)
    db.commit()
    db.refresh(seg)
    return seg


def current_segment(db: Session) -> AbSegment | None:
    """The newest stored segment, or None (then E5 scores every confirmed hazard)."""
    order = AbSegment.created_at.desc()  # type: ignore[attr-defined]
    return db.exec(select(AbSegment).order_by(order)).first()


def length_m(seg: AbSegment) -> float:
    """Straight-line length of the segment in metres."""
    return haversine_m(seg.from_lat, seg.from_lon, seg.to_lat, seg.to_lon)


def inside(seg: AbSegment, lat: float, lon: float,
           half_width_m: float = config.AB_SEGMENT_HALF_WIDTH_M) -> bool:
    """True if the point is within half_width_m of the segment line."""
    bx, by = to_local_xy(seg.from_lat, seg.from_lon, seg.to_lat, seg.to_lon)
    px, py = to_local_xy(seg.from_lat, seg.from_lon, lat, lon)
    return point_segment_xy(px, py, 0.0, 0.0, bx, by) <= half_width_m


def confirmed_hazards(db: Session, seg: AbSegment | None) -> list[Hazard]:
    """Confirmed hazards, only those inside the segment when one is given."""
    hazards = db.exec(select(Hazard).where(Hazard.status == "confirmed")).all()
    return [h for h in hazards if seg is None or inside(seg, h.lat, h.lon)]
