"""E4: are warnings early enough? Replays the warning rule over every ride past confirmed hazards.

A pass is a ride coming within PASS_M of a confirmed hazard while travelling its direction.
For each pass: was it warned, how far before, and how many seconds before at the speed then
(lead time). The warner is the same code the phone runs (warn.py mirrors warner.js).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from sqlmodel import Session, select

from bumpahead import config
from bumpahead.analysis.common import median, new_figure, ratio, write_csv
from bumpahead.db import Hazard, RideSession, TrackPoint
from bumpahead.geo import haversine_m, heading_diff
from bumpahead.hazards import hazard_dict
from bumpahead.warn import replay

COLUMNS = [
    "session_id",
    "mode",
    "data_source",
    "hazard_id",
    "closest_m",
    "warned",
    "warn_distance_m",
    "speed_kmh",
    "lead_s",
    "d_warn_m",
    "speed_band",
]
MODES = ("ride", "ride_control")
BANDS = (("30", 0.0, 35.0), ("40", 35.0, 45.0), ("50", 45.0, 999.0))  # km/h bands for the report


def band(kmh: float | None) -> str | None:
    """Speed band label ("30", "40", "50") for a speed in km/h."""
    if kmh is None:
        return None
    return next(name for name, lo, hi in BANDS if lo <= kmh < hi)


def track_km(track: list[TrackPoint]) -> float:
    return (
        sum(haversine_m(a.lat, a.lon, b.lat, b.lon) for a, b in zip(track, track[1:], strict=False))
        / 1000
    )


def passes(track: list[TrackPoint], hazard: Hazard) -> bool:
    """True if the track comes within PASS_M of the hazard in its direction of travel."""
    for p in track:
        if haversine_m(p.lat, p.lon, hazard.lat, hazard.lon) > config.PASS_M:
            continue
        if (
            hazard.heading_deg is None
            or p.heading_deg is None
            or heading_diff(p.heading_deg, hazard.heading_deg) <= config.SAME_DIRECTION_DEG
        ):
            return True
    return False


def run(db: Session, out_dir: Path, source: str) -> dict[str, Any]:
    """Write e4_warn.csv and e4_lead_time.png. Returns the summary."""
    hazards = db.exec(select(Hazard).where(Hazard.status == "confirmed")).all()
    hdicts = [hazard_dict(h) for h in hazards]
    rows = []
    km = 0.0
    false_warnings = 0
    for s in db.exec(select(RideSession).where(RideSession.mode.in_(MODES))).all():  # type: ignore[attr-defined]
        track = db.exec(
            select(TrackPoint).where(TrackPoint.session_id == s.id).order_by(TrackPoint.t)
        ).all()
        fixes = [
            {
                "t": p.t,
                "lat": p.lat,
                "lon": p.lon,
                "speed_mps": p.speed_mps,
                "heading_deg": p.heading_deg,
                "accuracy_m": p.accuracy_m,
            }
            for p in track
        ]
        km += track_km(track)
        warned = {}
        for w in replay(fixes, hdicts, "en"):
            warned.setdefault(w["hazard_id"], w)
        passed = {h.id for h in hazards if passes(track, h)}
        # A warning for a hazard the rider then did not pass (turned off, other lane) is false.
        false_warnings += sum(1 for hid in warned if hid not in passed)
        for h in hazards:
            if h.id not in passed:
                continue
            w = warned.get(h.id)
            closest = min(haversine_m(p.lat, p.lon, h.lat, h.lon) for p in track)
            rows.append(
                {
                    "session_id": s.id,
                    "mode": s.mode,
                    "data_source": source,
                    "hazard_id": h.id,
                    "closest_m": closest,
                    "warned": w is not None,
                    "warn_distance_m": w["distance_m"] if w else None,
                    "speed_kmh": w["speed_mps"] * 3.6 if w else None,
                    "lead_s": w["distance_m"] / w["speed_mps"] if w else None,
                    "d_warn_m": w["d_warn"] if w else None,
                    "speed_band": band(w["speed_mps"] * 3.6) if w else None,
                }
            )
    write_csv(out_dir / "e4_warn.csv", COLUMNS, rows)
    leads = [r["lead_s"] for r in rows if r["lead_s"] is not None]
    if leads:
        fig, ax = new_figure(source, f"E4: warning lead time (N = {len(leads)} warned passes)")
        ax.hist(leads, bins=12, color="#F2A900", edgecolor="#14161A")
        ax.set_xlabel("seconds between warning and hazard")
        ax.set_ylabel("passes")
        fig.tight_layout()
        fig.savefig(out_dir / "e4_lead_time.png")
    return {
        "data_source": source,
        "passes": len(rows),
        "warned": len(leads),
        "warned_share": ratio(len(leads), len(rows)),
        "median_lead_s": median(leads),
        "min_lead_s": min(leads) if leads else None,
        **{
            f"median_lead_s_{name}kmh": median(
                [r["lead_s"] for r in rows if r["speed_band"] == name]
            )
            for name, _, _ in BANDS
        },
        "km": km,
        "false_warnings": false_warnings,
        "false_warnings_per_km": false_warnings / km if km else None,
    }
