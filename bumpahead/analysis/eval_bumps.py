"""E1: does the phone find the jolts a pillion marks? Precision, recall and F1 per ride.

Ground truth is the pillion's MARK taps. A bump event and a tap match if they are within
MARKER_MATCH_S of each other (one-to-one, see matching.py). Only rides with taps count.

e1_by_type.csv splits each ride, and the totals (session_id "ALL"), by the pillion's marker
type: recall per type, and the share of all detections that matched a pothole, a speed breaker,
another hazard, or no tap at all.
"""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from typing import Any

from sqlmodel import Session, select

from bumpahead import config
from bumpahead.analysis.common import ratio, write_csv
from bumpahead.analysis.matching import by_type, match_events
from bumpahead.db import BumpEvent, Marker, RideSession

COLUMNS = [
    "session_id",
    "data_source",
    "events",
    "markers",
    "tp",
    "fp",
    "fn",
    "precision",
    "recall",
    "f1",
    "match_window_s",
]
TYPE_COLUMNS = ["session_id", "type", "data_source", "markers", "tp", "fn", "recall",
                "share_of_events"]


def run(db: Session, out_dir: Path, source: str) -> dict[str, Any]:
    """Write e1_bumps.csv. Returns the totals row."""
    marks: dict[str, list[float]] = defaultdict(list)
    typed: dict[str, list[tuple[float, str]]] = defaultdict(list)
    for m in db.exec(select(Marker)).all():
        marks[m.session_id].append(m.t)
        typed[m.session_id].append((m.t, m.type))
    events: dict[str, list[float]] = defaultdict(list)
    for e in db.exec(select(BumpEvent)).all():
        events[e.session_id].append(e.t)
    rows = []
    type_rows: list[dict[str, Any]] = []
    tot = {"events": 0, "markers": 0, "tp": 0, "fp": 0, "fn": 0}
    per_type = {t: {"markers": 0, "tp": 0, "fn": 0} for t in [*config.MARKER_TYPES, "unmarked"]}
    for s in db.exec(select(RideSession).order_by(RideSession.started_at)).all():
        if not marks.get(s.id):
            continue
        r = match_events(events.get(s.id, []), marks[s.id])
        row = {
            "session_id": s.id,
            "data_source": source,
            "events": len(events.get(s.id, [])),
            "markers": len(marks[s.id]),
            "tp": r.tp,
            "fp": r.fp,
            "fn": r.fn,
            "precision": r.precision,
            "recall": r.recall,
            "f1": r.f1,
            "match_window_s": config.MARKER_MATCH_S,
        }
        rows.append(row)
        for k in tot:
            tot[k] += row[k]
        split = by_type(r, typed[s.id], row["events"])
        type_rows += _type_rows(s.id, _counts(split), row, source)
        for t, counts in per_type.items():
            for k in counts:
                counts[k] += int(split[t][k] or 0)
    p, rc = ratio(tot["tp"], tot["tp"] + tot["fp"]), ratio(tot["tp"], tot["tp"] + tot["fn"])
    f1 = 2 * p * rc / (p + rc) if p and rc else None
    total = {
        "session_id": "ALL",
        "data_source": source,
        **tot,
        "precision": p,
        "recall": rc,
        "f1": f1,
        "match_window_s": config.MARKER_MATCH_S,
        "rides": len(rows),
    }
    write_csv(out_dir / "e1_bumps.csv", COLUMNS, [*rows, total])
    all_rows = _type_rows("ALL", per_type, tot, source)
    write_csv(out_dir / "e1_by_type.csv", TYPE_COLUMNS, [*type_rows, *all_rows])
    total["by_type"] = {r["type"]: {"markers": r["markers"], "recall": r["recall"],
                                    "share_of_events": r["share_of_events"]} for r in all_rows}
    return total


def _counts(split: dict[str, dict[str, Any]]) -> dict[str, dict[str, int]]:
    """Keep only the integer counts of a by_type() split."""
    return {t: {k: int(v[k] or 0) for k in ("markers", "tp", "fn")} for t, v in split.items()}


def _type_rows(session_id: str, per_type: dict[str, dict[str, int]], tot: dict[str, Any],
               source: str) -> list[dict[str, Any]]:
    rows = []
    for t, c in per_type.items():
        tp = c["tp"] if t != "unmarked" else tot["fp"]
        rows.append({"session_id": session_id, "type": t, "data_source": source,
                     "markers": c["markers"], "tp": c["tp"], "fn": c["fn"],
                     "recall": ratio(c["tp"], c["markers"]),
                     "share_of_events": ratio(tp, tot["events"])})
    return rows
