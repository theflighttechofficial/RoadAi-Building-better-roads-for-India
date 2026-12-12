"""Open hazard feed (ADDENDUM_C change 3): GeoJSON and CSV, confirmed hazards only.

Designed to feed existing systems (city complaint workflows, navigation apps, road safety
dashboards). No integration exists: the feed is a format, documented in docs/data-feed.md.
"""

from __future__ import annotations

import csv
import io
from datetime import UTC, datetime
from typing import Any

from sqlmodel import Session, select

from bumpahead import config
from bumpahead.db import Hazard

FIELDS = ["id", "lat", "lon", "type", "danger", "severity", "sessions_hit", "first_seen",
          "last_seen", "status", "heading_deg", "photo_url"]


def _iso(t: float) -> str:
    return datetime.fromtimestamp(t, tz=UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def feed_rows(db: Session, base_url: str = "") -> list[dict[str, Any]]:
    """Confirmed hazards, highest danger first, with the feed fields.

    `crash_cluster_m` is added only when crash points were imported (otherwise the column would
    suggest a check that was never made).
    """
    from bumpahead.db import CrashPoint

    with_crash = db.exec(select(CrashPoint.id).limit(1)).first() is not None
    hazards = db.exec(select(Hazard).where(Hazard.status == "confirmed")
                      .order_by(Hazard.danger.desc(), Hazard.id)).all()  # type: ignore[attr-defined]
    rows = []
    for h in hazards:
        row: dict[str, Any] = {
            "id": h.id, "lat": round(h.lat, 6), "lon": round(h.lon, 6), "type": h.type,
            "danger": h.danger, "severity": round(h.severity, 3), "sessions_hit": h.sessions_hit,
            "first_seen": _iso(h.first_seen), "last_seen": _iso(h.last_seen),
            "status": h.status,
            "heading_deg": None if h.heading_deg is None else round(h.heading_deg, 1),
            "photo_url": f"{base_url}/api/hazards/{h.id}/photo" if h.photo_path else None,
        }
        if with_crash:
            row["crash_cluster_m"] = h.crash_cluster_m
        rows.append(row)
    return rows


def meta(now: float) -> dict[str, Any]:
    """Feed-level properties: schema version, time and licence."""
    return {"schema_version": config.FEED_SCHEMA_VERSION, "generated_at": _iso(now),
            "licence": config.FEED_LICENCE or None, "source": "BumpAhead",
            "docs": "docs/data-feed.md"}


def to_geojson(rows: list[dict[str, Any]], now: float) -> dict[str, Any]:
    """RFC 7946 FeatureCollection. Feed metadata sits in a top-level `properties` member."""
    feats = [{"type": "Feature", "id": r["id"],
              "geometry": {"type": "Point", "coordinates": [r["lon"], r["lat"]]},
              "properties": {k: v for k, v in r.items() if k not in ("lat", "lon")}}
             for r in rows]
    return {"type": "FeatureCollection", "properties": meta(now), "features": feats}


def to_csv(rows: list[dict[str, Any]]) -> str:
    """CSV with the FIELDS header (plus crash_cluster_m when present)."""
    fields = FIELDS + (["crash_cluster_m"] if rows and "crash_cluster_m" in rows[0] else [])
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=fields)
    w.writeheader()
    w.writerows({k: ("" if r.get(k) is None else r[k]) for k in fields} for r in rows)
    return buf.getvalue()
