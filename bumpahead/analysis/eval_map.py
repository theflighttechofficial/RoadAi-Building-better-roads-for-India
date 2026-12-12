"""E3: does the hazard map match the potholes measured on foot (eval/field_log.csv)?

A field pothole is "found" if a confirmed hazard lies within EVAL_MAP_MATCH_M. Recall = found
field potholes / field potholes. Precision = confirmed hazards near a field pothole / confirmed
hazards. Only hazards inside the surveyed area (within 100 m of any field pothole) count for
precision, because the field log covers one route, not the whole city.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

from sqlmodel import Session, select

from bumpahead import config
from bumpahead.analysis.common import median, ratio, write_csv
from bumpahead.db import Hazard
from bumpahead.geo import haversine_m

FIELD_COLUMNS = [
    "pothole_id",
    "lat",
    "lon",
    "depth_cm",
    "width_cm",
    "length_cm",
    "side",
    "surface_wet",
    "photo",
    "notes",
]
COLUMNS = [
    "pothole_id",
    "data_source",
    "lat",
    "lon",
    "depth_cm",
    "found",
    "hazard_id",
    "distance_m",
    "hazard_status",
    "danger",
    "sessions_hit",
]
SURVEY_M = 100.0  # hazards farther than this from every field pothole are outside the survey


def read_field_log(path: Path) -> list[dict[str, Any]]:
    """Field log rows with a position; blank template rows are skipped."""
    if not path.exists():
        return []
    with path.open(newline="", encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if (r.get("lat") or "").strip()]
    for r in rows:
        r["lat"], r["lon"] = float(r["lat"]), float(r["lon"])
    return rows


def run(db: Session, out_dir: Path, source: str, field_log: Path) -> dict[str, Any]:
    """Write e3_map.csv. Returns the summary."""
    field = read_field_log(field_log)
    hazards = db.exec(select(Hazard)).all()
    confirmed = [h for h in hazards if h.status == "confirmed"]
    rows = []
    for p in field:
        best = min(
            hazards, key=lambda h: haversine_m(p["lat"], p["lon"], h.lat, h.lon), default=None
        )
        d = haversine_m(p["lat"], p["lon"], best.lat, best.lon) if best else None
        found = best is not None and best.status == "confirmed" and d <= config.EVAL_MAP_MATCH_M
        rows.append(
            {
                "pothole_id": p["pothole_id"],
                "data_source": source,
                "lat": p["lat"],
                "lon": p["lon"],
                "depth_cm": p.get("depth_cm", ""),
                "found": found,
                "hazard_id": best.id if best else None,
                "distance_m": d,
                "hazard_status": best.status if best else None,
                "danger": best.danger if best else None,
                "sessions_hit": best.sessions_hit if best else None,
            }
        )
    in_survey = [
        h
        for h in confirmed
        if any(haversine_m(p["lat"], p["lon"], h.lat, h.lon) <= SURVEY_M for p in field)
    ]
    true_hz = [
        h
        for h in in_survey
        if any(
            haversine_m(p["lat"], p["lon"], h.lat, h.lon) <= config.EVAL_MAP_MATCH_M for p in field
        )
    ]
    write_csv(out_dir / "e3_map.csv", COLUMNS, rows)
    found = [r for r in rows if r["found"]]
    return {
        "data_source": source,
        "field_potholes": len(field),
        "found": len(found),
        "recall": ratio(len(found), len(field)),
        "confirmed_in_survey": len(in_survey),
        "precision": ratio(len(true_hz), len(in_survey)),
        "median_error_m": median([r["distance_m"] for r in found]),
        "match_m": config.EVAL_MAP_MATCH_M,
    }
