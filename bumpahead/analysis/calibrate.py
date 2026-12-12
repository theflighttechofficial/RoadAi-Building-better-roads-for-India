"""Grid sweep of the bump threshold (A_MIN, K_MAD) against pillion MARK taps on one ride.

Reports precision, recall and F1 for every pair, plus recall per marker type and the share of
detections that were potholes, speed breakers, other hazards or unmarked. Writes
eval/results/calibration_<session>.csv.
It never edits config.py: the owner reads the table and changes the constants by hand.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

from sqlmodel import Session, select

from bumpahead import config, store
from bumpahead.analysis.matching import by_type, match_events
from bumpahead.bumps import GpsFix, default_params, detect
from bumpahead.db import Marker, RideSession, TrackPoint

COLUMNS = ["session_id", "data_source", "a_min", "k_mad", "events", "markers", "tp", "fp", "fn",
           "precision", "recall", "f1", "recall_pothole", "recall_speed_breaker", "recall_other",
           "share_pothole", "share_speed_breaker", "share_other", "share_unmarked", "is_default"]


@dataclass
class RideData:
    """Everything calibration needs from one ride."""

    session_id: str
    data_source: str
    motion: list[tuple[float, float, float, float]]
    fixes: list[GpsFix]
    marker_times: list[float]
    marker_types: list[str]


def data_source(app_version: str | None) -> str:
    """'synthetic' for generated rides, 'real' for rides recorded on a phone."""
    return "synthetic" if app_version == config.SYNTHETIC_APP_VERSION else "real"


def load_ride(db: Session, session_id: str) -> RideData:
    """Read track, markers and raw motion of a session. Raises ValueError if anything is missing."""
    ride = db.get(RideSession, session_id)
    if ride is None:
        raise ValueError(f"no session {session_id}")
    track = db.exec(select(TrackPoint).where(TrackPoint.session_id == session_id)
                    .order_by(TrackPoint.t)).all()
    marks = db.exec(select(Marker).where(Marker.session_id == session_id)).all()
    motion = store.load_motion(session_id) if store.motion_dir(session_id).exists() else []
    if not motion:
        raise ValueError(f"session {session_id} has no raw motion "
                         "(record with 'Upload raw motion' on)")
    if not marks:
        raise ValueError(f"session {session_id} has no MARK taps "
                         "(calibration needs a pillion ride)")
    fixes = [GpsFix(p.t, p.lat, p.lon, p.speed_mps, p.heading_deg, p.accuracy_m) for p in track]
    return RideData(session_id, data_source(ride.app_version), motion, fixes,
                    [m.t for m in marks], [m.type for m in marks])


def sweep(ride: RideData, a_mins: list[float] | None = None,
          k_mads: list[float] | None = None) -> list[dict]:
    """Run the detector for every (A_MIN, K_MAD) pair and score it against the markers."""
    a_mins = a_mins or config.CALIBRATE_A_MIN
    k_mads = k_mads or config.CALIBRATE_K_MAD
    rows = []
    for a in a_mins:
        for k in k_mads:
            params = default_params() | {"A_MIN": a, "K_MAD": k}
            events = detect(ride.motion, ride.fixes, params)
            m = match_events([e["t"] for e in events], ride.marker_times)
            split = by_type(m, list(zip(ride.marker_times, ride.marker_types, strict=True)),
                            len(events))
            rows.append({
                "session_id": ride.session_id, "data_source": ride.data_source,
                "a_min": a, "k_mad": k, "events": len(events), "markers": len(ride.marker_times),
                "tp": m.tp, "fp": m.fp, "fn": m.fn,
                "precision": _r(m.precision), "recall": _r(m.recall), "f1": _r(m.f1),
                **{f"recall_{t}": _r(split[t]["recall"]) for t in config.MARKER_TYPES},
                **{f"share_{t}": _r(split[t]["share_of_events"])
                   for t in [*config.MARKER_TYPES, "unmarked"]},
                "is_default": a == config.A_MIN and k == config.K_MAD,
            })
    return rows


def best(rows: list[dict]) -> dict:
    """Highest F1; ties go to the higher threshold (fewer false alarms)."""
    return max(rows, key=lambda r: (r["f1"] or 0.0, r["a_min"], r["k_mad"]))


def write_csv(rows: list[dict], out_dir: Path | None = None) -> Path:
    """Write the sweep to <out_dir>/calibration_<session>.csv and return the path."""
    out_dir = out_dir or config.RESULTS_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"calibration_{rows[0]['session_id']}.csv"
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(rows)
    return path


def _r(x: float | None) -> float | str:
    return "" if x is None else round(x, 4)
