"""`bumpahead eval`: run E1, E3, E4 and E5 and write eval/results/ (E2 runs on the GPU machine).

Data: the main database when it holds real rides (only real rides are used). With no real rides
the evaluation runs on a throw-away SYNTHETIC database (the demo seed plus made-up MARK taps and
a made-up field log). That run only checks the code end to end: every CSV row says
data_source=synthetic, every chart carries a SYNTHETIC watermark, and docs must not quote it.
"""

from __future__ import annotations

import csv
import json
import tempfile
import time
from pathlib import Path
from typing import Any

from sqlmodel import Session, select

from bumpahead import config, store
from bumpahead.analysis import (
    eval_ab,
    eval_bumps,
    eval_data_cost,
    eval_map,
    eval_warn,
    trial_summary,
)
from bumpahead.db import BumpEvent, RideSession, init_db, session_scope
from bumpahead.hazards import rebuild

FIELD_LOG = config.ROOT_DIR / "eval" / "field_log.csv"
STEPS = ("e1", "e3", "e4", "e5", "cost", "trial")


def copy_db(src: Path, dst: Path) -> None:
    """Consistent copy of a SQLite database, including data still in its WAL file."""
    import sqlite3

    with sqlite3.connect(src) as a, sqlite3.connect(dst) as b:
        a.backup(b)


def has_real_rides(db: Session) -> bool:
    """True if a non-synthetic session holds data (events, track, markers, clean passes).

    An empty session, such as a few seconds of a phone test, is not a ride.
    """
    from bumpahead.db import CleanPass, Marker, TrackPoint

    for s in db.exec(select(RideSession)).all():
        if s.app_version == config.SYNTHETIC_APP_VERSION:
            continue
        for model in (BumpEvent, TrackPoint, Marker, CleanPass):
            if db.exec(select(model.id).where(model.session_id == s.id).limit(1)).first():
                return True
    return False


def drop_synthetic(db: Session) -> None:
    """Keep only real rides in this (copied) database, then rebuild hazards from them."""
    for s in db.exec(select(RideSession)).all():
        if s.app_version == config.SYNTHETIC_APP_VERSION:
            store.delete_session(db, s.id)
    rebuild(db)


def build_synthetic(db: Session, field_log: Path) -> None:
    """Demo seed + programmed MARK taps + a field log at the made-up pothole positions.

    Taps: 0.3 s after each jolt of the collect rides, except every 5th jolt (a missed tap),
    plus one tap per ride with no jolt (a false tap). Made up to exercise E1, nothing more.
    """
    from bumpahead import demo

    demo.seed_demo(db)
    rebuild(db)
    for s in db.exec(select(RideSession).where(RideSession.mode == "collect")).all():
        events = db.exec(
            select(BumpEvent).where(BumpEvent.session_id == s.id).order_by(BumpEvent.t)
        ).all()
        # Made-up types too: every 7th tap is "other", so E1's per-type split has two rows.
        taps = [
            {"t": e.t + 0.3, "lat": e.lat, "lon": e.lon,
             "type": "other" if i % 7 == 3 else "pothole"}
            for i, e in enumerate(events)
            if i % 5 != 4
        ]
        if s.ended_at:
            taps.append({"t": (s.started_at + s.ended_at) / 2 + 7.0})
        store.add_rows(db, s.id, "markers", taps)
    east, west = demo._Path(demo.EASTBOUND), demo._Path(demo.WESTBOUND)
    rows = [
        (f"S{i + 1}", *east.at(along, cross)[:2])
        for i, (along, cross, _) in enumerate(demo.POTHOLES)
    ]
    rows.append(("S7", *west.at(demo.WEST_POTHOLE[0], demo.WEST_POTHOLE[1])[:2]))
    with field_log.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(eval_map.FIELD_COLUMNS)
        for pid, lat, lon in rows:
            w.writerow([pid, f"{lat:.6f}", f"{lon:.6f}", "", "", "", "", "", "", "synthetic"])


def evaluate(
    db: Session, out_dir: Path, source: str, field_log: Path, steps: tuple[str, ...] = STEPS
) -> dict[str, Any]:
    """Run the chosen steps on one database and return their summaries."""
    out: dict[str, Any] = {}
    if "e1" in steps:
        out["e1"] = eval_bumps.run(db, out_dir, source)
    if "e3" in steps:
        out["e3"] = eval_map.run(db, out_dir, source, field_log)
    if "e4" in steps:
        out["e4"] = eval_warn.run(db, out_dir, source)
    if "e5" in steps:
        out["e5"] = eval_ab.run(db, out_dir, source)
    if "cost" in steps:
        out["cost"] = eval_data_cost.run(db, out_dir, source)
    if "trial" in steps:
        out["trial"] = trial_summary.run(db, out_dir, source)
    return out


def run(
    db_path: Path | None,
    out_dir: Path | None = None,
    steps: tuple[str, ...] = STEPS,
    synthetic: bool = False,
    field_log: Path = FIELD_LOG,
) -> dict[str, Any]:
    """Pick real or synthetic data, run the steps, write summary.md. Returns all summaries."""
    out_dir = out_dir or config.RESULTS_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    real = False
    if not synthetic and db_path is not None and Path(db_path).exists():
        init_db(db_path)  # adds columns that newer code expects; never removes data
        with session_scope(db_path) as s:
            real = has_real_rides(s)
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        work = Path(tmp) / "eval.db"
        if real:
            copy_db(Path(db_path), work)  # never change the live database
            init_db(work)
            with session_scope(work) as s:
                drop_synthetic(s)
                summary = evaluate(s, out_dir, "real", field_log, steps)
        else:
            init_db(work)
            log = Path(tmp) / "field_log.csv"
            with session_scope(work) as s:
                build_synthetic(s, log)
                summary = evaluate(s, out_dir, "synthetic", log, steps)
    write_summary(out_dir, summary, "real" if real else "synthetic")
    return summary


def write_summary(out_dir: Path, summary: dict[str, Any], source: str) -> Path:
    """eval/results/summary.md: one block per evaluation, numbers straight from the runs."""
    lines = [
        "# Evaluation summary",
        "",
        f"Generated by `bumpahead eval` on {time.strftime('%Y-%m-%d %H:%M')}.",
        f"Data source: **{source}**.",
        "",
    ]
    if source != "real":
        lines += [
            "> **SYNTHETIC.** No real rides were in the database, so this run used made-up demo",
            "> data to check the code end to end. These numbers are not results and must not be",
            "> quoted anywhere.",
            "",
        ]
    names = {
        "e1": "E1 bump detection vs MARK taps (e1_bumps.csv)",
        "e3": "E3 hazard map vs field log (e3_map.csv)",
        "e4": "E4 warning timing (e4_warn.csv, e4_lead_time.png)",
        "e5": "E5 A/B approach speed, ride vs ride_control (e5_ab.csv, e5_runs.csv, "
              "e5_approach.png)",
        "cost": "Data cost per km, Rider vs Field-trial level (data_cost.csv)",
        "trial": "Field-trial summary (trial_summary.csv)",
    }
    for key, block in summary.items():
        lines += [
            f"## {names[key]}",
            "",
            "```json",
            json.dumps(_rounded(block), indent=2, default=str),
            "```",
            "",
        ]
    e2 = out_dir / "e2_vision.csv"
    lines += [
        "## E2 camera model (e2_vision.csv)",
        "",
        "Present: written by `ml/evaluate.py`."
        if e2.exists()
        else "Not run yet: `ml/evaluate.py` runs on the GPU machine (ml/HP_TRAINING.md).",
        "",
    ]
    path = out_dir / "summary.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def _rounded(block: dict[str, Any]) -> dict[str, Any]:
    return {k: _rounded(v) if isinstance(v, dict) else round(v, 4) if isinstance(v, float) else v
            for k, v in block.items()}
