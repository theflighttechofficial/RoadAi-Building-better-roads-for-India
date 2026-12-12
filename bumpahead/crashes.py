"""Recorded crash points for the crash-spot cross-check (ADDENDUM_C change 5).

Loads a CSV with at least `lat` and `lon` columns (optional `date`, `severity`) into the
crash_point table, with the source written on every row. BumpAhead never generates crash
points: without imported data the cross-check stays hidden. Clustering happens in the hazard
rebuild (hazards.crash_cluster_points).
"""

from __future__ import annotations

import csv
from pathlib import Path

from sqlmodel import Session, delete

from bumpahead.db import CrashPoint


def import_csv(db: Session, path: Path, source: str, replace: bool = False) -> int:
    """Load crash points from a CSV. Returns rows added. Raises ValueError on bad input."""
    if not source.strip():
        raise ValueError("a source is required")
    with path.open(newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        cols = {c.strip().lower(): c for c in reader.fieldnames or []}
        if "lat" not in cols or "lon" not in cols:
            raise ValueError("the CSV needs lat and lon columns")
        rows = []
        for i, r in enumerate(reader, start=2):
            try:
                lat, lon = float(r[cols["lat"]]), float(r[cols["lon"]])
            except (TypeError, ValueError):
                raise ValueError(f"line {i}: lat/lon not a number") from None
            if not (-90 <= lat <= 90 and -180 <= lon <= 180):
                raise ValueError(f"line {i}: lat/lon out of range")
            rows.append(CrashPoint(lat=lat, lon=lon, source=source,
                                   date=(r.get(cols.get("date", ""), "") or None),
                                   severity=(r.get(cols.get("severity", ""), "") or None)))
    if replace:
        db.exec(delete(CrashPoint).where(CrashPoint.source == source))  # type: ignore[arg-type]
    db.add_all(rows)
    db.commit()
    return len(rows)
