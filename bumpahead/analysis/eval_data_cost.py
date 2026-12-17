"""Data cost, measured (ADDENDUM_C change 7): bytes uploaded per km, Rider vs Field-trial level.

The server records the body size of every successful session upload (UploadStat). Distance is
the ride length the phone sends at finish (`distance_m`), or the length of the uploaded track
for older sessions. Rupees per km = MB per km x the price per GB in config.DATA_PRICE_INR_PER_GB
(source in docs/evidence.md). Sessions with no upload records (imported files, demo data) are
left out, so the table only holds what was really sent over the network.
"""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from typing import Any

from sqlmodel import Session, select

from bumpahead import config
from bumpahead.analysis.common import ratio, write_csv
from bumpahead.db import RideSession, TrackPoint, UploadStat
from bumpahead.geo import haversine_m

COLUMNS = ["level", "data_source", "sessions", "km", "bytes", "kb_per_km", "mb_per_km",
           "inr_per_km", "inr_per_1000_km", "inr_per_gb", "price_source"]


def session_km(db: Session, s: RideSession) -> float | None:
    """Ride length in km: from the phone's distance, else from the stored track."""
    if s.distance_m:
        return s.distance_m / 1000
    pts = db.exec(select(TrackPoint).where(TrackPoint.session_id == s.id)
                  .order_by(TrackPoint.t)).all()
    m = sum(haversine_m(a.lat, a.lon, b.lat, b.lon) for a, b in zip(pts, pts[1:], strict=False))
    return m / 1000 if m else None


def run(db: Session, out_dir: Path, source: str) -> dict[str, Any]:
    """Write data_cost.csv (one row per consent level) and return the summary."""
    sizes: dict[str, int] = defaultdict(int)
    for u in db.exec(select(UploadStat)).all():
        sizes[u.session_id] += u.bytes
    totals: dict[str, dict[str, float]] = {lvl: {"sessions": 0, "km": 0.0, "bytes": 0}
                                           for lvl in config.CONSENT_LEVELS}
    for s in db.exec(select(RideSession)).all():
        km = session_km(db, s)
        if s.id not in sizes or not km:
            continue
        t = totals[s.consent]
        t["sessions"] += 1
        t["km"] += km
        t["bytes"] += sizes[s.id]
    rows = []
    for lvl, t in totals.items():
        kb = ratio(t["bytes"] / 1000, t["km"]) if t["km"] else None
        mb = kb / 1000 if kb is not None else None
        rows.append({"level": lvl, "data_source": source, "sessions": int(t["sessions"]),
                     "km": t["km"] or None, "bytes": int(t["bytes"]), "kb_per_km": kb,
                     "mb_per_km": mb,
                     "inr_per_km": mb / 1000 * config.DATA_PRICE_INR_PER_GB if mb else None,
                     # per 1,000 km too: per km rounds to 0.0 at 4 decimals
                     "inr_per_1000_km": mb * config.DATA_PRICE_INR_PER_GB if mb else None,
                     "inr_per_gb": config.DATA_PRICE_INR_PER_GB,
                     "price_source": config.DATA_PRICE_SOURCE})
    write_csv(out_dir / "data_cost.csv", COLUMNS, rows)
    return {"data_source": source,
            **{f"{r['level']}_kb_per_km": r["kb_per_km"] for r in rows},
            **{f"{r['level']}_sessions": r["sessions"] for r in rows}}
