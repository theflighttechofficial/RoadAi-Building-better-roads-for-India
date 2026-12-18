"""Speed of riders approaching confirmed hazards, split by ride mode.

Shared by the replay page's "Compare" chart (GET /api/analysis/approach) and E5 (eval_ab.py).
A track point counts as approaching a hazard when the hazard is ahead (within AHEAD_BEARING_DEG
of the rider's heading), the rider travels the hazard's direction (SAME_DIRECTION_DEG), and the
hazard is at most APPROACH_MAX_M away.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any

from sqlmodel import Session, select

from bumpahead import config
from bumpahead.analysis.calibrate import data_source
from bumpahead.db import AbSegment, Hazard, RideSession, TrackPoint
from bumpahead.geo import bearing_deg, haversine_m, heading_diff
from bumpahead.segment import confirmed_hazards

MODES = ("ride", "ride_control")


def approach_points(track: list[TrackPoint], hazards: list[Hazard],
                    max_m: float = config.APPROACH_MAX_M) -> list[tuple[int, float, float]]:
    """(hazard_id, metres before the hazard, speed m/s) for every approaching track point."""
    out = []
    for p in track:
        if p.speed_mps is None or p.heading_deg is None:
            continue
        for h in hazards:
            d = haversine_m(p.lat, p.lon, h.lat, h.lon)
            if d > max_m:
                continue
            ahead = heading_diff(bearing_deg(p.lat, p.lon, h.lat, h.lon), p.heading_deg)
            if ahead > config.AHEAD_BEARING_DEG:
                continue
            if (h.heading_deg is not None
                    and heading_diff(h.heading_deg, p.heading_deg) > config.SAME_DIRECTION_DEG):
                continue
            out.append((h.id, d, p.speed_mps))
    return out


def collect(db: Session, segment: AbSegment | None = None) -> dict[str, Any]:
    """Approach points for every ride and ride_control session over confirmed hazards.

    With a segment, only the confirmed hazards inside it count (D19).
    """
    hazards = confirmed_hazards(db, segment)
    sessions = db.exec(select(RideSession).where(RideSession.mode.in_(MODES))).all()  # type: ignore[attr-defined]
    points: dict[str, list[tuple[str, int, float, float]]] = {m: [] for m in MODES}
    sources = set()
    for s in sessions:
        track = db.exec(select(TrackPoint).where(TrackPoint.session_id == s.id)
                        .order_by(TrackPoint.t)).all()
        pts = approach_points(track, hazards)
        if pts:
            sources.add(data_source(s.app_version))
            points[s.mode].extend((s.id, hid, d, v) for hid, d, v in pts)
    src = sources.pop() if len(sources) == 1 else ("mixed" if sources else "none")
    return {"points": points, "data_source": src, "hazards": len(hazards)}


def profile(db: Session, bin_m: float = config.APPROACH_BIN_M,
            segment: AbSegment | None = None) -> dict[str, Any]:
    """Mean speed (km/h) per distance bin before the hazard, for each mode."""
    data = collect(db, segment)
    nbins = int(config.APPROACH_MAX_M // bin_m)
    edges = [round(i * bin_m, 1) for i in range(nbins + 1)]
    out: dict[str, Any] = {"bin_m": bin_m, "bins": edges[:-1],
                           "data_source": data["data_source"], "hazards": data["hazards"]}
    for mode in MODES:
        sums: dict[int, list[float]] = defaultdict(list)
        for _sid, _hid, d, v in data["points"][mode]:
            sums[min(nbins - 1, int(d // bin_m))].append(v * 3.6)
        out[mode] = [round(sum(sums[i]) / len(sums[i]), 2) if sums[i] else None
                     for i in range(nbins)]
        out[f"n_{mode}"] = len({sid for sid, *_ in data["points"][mode]})
    return out
