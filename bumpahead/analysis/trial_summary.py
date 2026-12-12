"""Field-trial summary (ADDENDUM_C change 9): riders, sessions, km, hazards, second-rider checks.

"Riders" are distinct anonymous device ids. A hazard is "confirmed by a second rider" when
the rides that hit it came from at least two different devices (two rides by one phone can
confirm a hazard in the rebuild, but they are not independent riders).
"""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from typing import Any

from sqlmodel import Session, select

from bumpahead.analysis.common import write_csv
from bumpahead.analysis.eval_data_cost import session_km
from bumpahead.db import Hazard, HazardObservation, RideSession

COLUMNS = ["data_source", "riders", "sessions", "trial_sessions", "rider_sessions", "km",
           "hazards_candidate", "hazards_confirmed", "hazards_retired",
           "confirmed_by_second_rider"]


def summarise(db: Session) -> dict[str, Any]:
    """The trial summary as one dict (no data_source)."""
    sessions = db.exec(select(RideSession)).all()
    device = {s.id: s.device_id for s in sessions}
    hazards = db.exec(select(Hazard)).all()
    devices_by_hazard: dict[int, set[str]] = defaultdict(set)
    for o in db.exec(select(HazardObservation).where(HazardObservation.kind == "hit")).all():
        devices_by_hazard[o.hazard_id].add(device.get(o.session_id, o.session_id))
    km = sum(session_km(db, s) or 0.0 for s in sessions)
    return {
        "riders": len(set(device.values())),
        "sessions": len(sessions),
        "trial_sessions": sum(1 for s in sessions if s.consent == "trial"),
        "rider_sessions": sum(1 for s in sessions if s.consent == "rider"),
        "km": round(km, 2),
        "hazards_candidate": sum(1 for h in hazards if h.status == "candidate"),
        "hazards_confirmed": sum(1 for h in hazards if h.status == "confirmed"),
        "hazards_retired": sum(1 for h in hazards if h.status == "retired"),
        "confirmed_by_second_rider": sum(1 for h in hazards if h.status == "confirmed"
                                         and len(devices_by_hazard[h.id]) >= 2),
    }


def run(db: Session, out_dir: Path, source: str) -> dict[str, Any]:
    """Write trial_summary.csv and return the summary."""
    row = {"data_source": source, **summarise(db)}
    write_csv(out_dir / "trial_summary.csv", COLUMNS, [row])
    return row
