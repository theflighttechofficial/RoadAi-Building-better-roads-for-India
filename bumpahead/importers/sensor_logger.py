"""Import a recording from the "Sensor Logger" phone app (fallback data collector).

Sensor Logger (by Kelvin Choi, https://www.tszheichoi.com/sensorlogger) exports a ZIP of
CSV files. This importer reads:
- `TotalAcceleration.csv` (acceleration including gravity), or if missing,
  `Accelerometer.csv` + `Gravity.csv` added together. Columns: time (ns since epoch), x, y, z.
- `Location.csv`. Columns: time (ns), latitude, longitude, speed (m/s), bearing (deg),
  horizontalAccuracy (m). Negative speed or bearing means "not available".

If acceleration looks like it is in g rather than m/s^2 (median magnitude near 1), it is
scaled by 9.80665. The raw motion is saved like a collect-mode web session, then the same
bump detector as the web app (bumpahead/bumps.py) runs over it.

The column layout was written from the app's documentation; check it against a real export
before relying on it (see docs/phone-testing.md).
"""

from __future__ import annotations

import csv
import hashlib
import io
import statistics
import zipfile
from pathlib import Path
from typing import Any

from sqlmodel import Session

from bumpahead import config, store
from bumpahead.bumps import GpsFix, detect
from bumpahead.db import RideSession

G0 = 9.80665


def _read_csv(zf: zipfile.ZipFile, name: str) -> list[dict[str, str]] | None:
    for member in zf.namelist():
        if Path(member).name.lower() == name.lower():
            with zf.open(member) as f:
                return list(csv.DictReader(io.TextIOWrapper(f, encoding="utf-8")))
    return None


def _xyz(rows: list[dict[str, str]]) -> dict[float, tuple[float, float, float]]:
    return {int(r["time"]) / 1e9: (float(r["x"]), float(r["y"]), float(r["z"])) for r in rows}


def _opt(v: str | None) -> float | None:
    if v is None or v == "":
        return None
    x = float(v)
    return None if x < 0 else x


def read_zip(path: Path | str) -> tuple[list[tuple[float, float, float, float]], list[GpsFix]]:
    """Parse a Sensor Logger ZIP into motion rows (t, ax, ay, az) and GPS fixes."""
    with zipfile.ZipFile(path) as zf:
        total = _read_csv(zf, "TotalAcceleration.csv")
        if total is not None:
            acc = _xyz(total)
        else:
            lin = _read_csv(zf, "Accelerometer.csv")
            grav = _read_csv(zf, "Gravity.csv")
            if lin is None or grav is None:
                raise ValueError("ZIP has no TotalAcceleration.csv or Accelerometer+Gravity CSVs")
            gmap = _xyz(grav)
            gts = sorted(gmap)
            acc = {}
            gi = 0
            for t, (x, y, z) in sorted(_xyz(lin).items()):
                while gi + 1 < len(gts) and gts[gi + 1] <= t:
                    gi += 1
                gx, gy, gz = gmap[gts[gi]]
                acc[t] = (x + gx, y + gy, z + gz)
        loc = _read_csv(zf, "Location.csv")
        if loc is None:
            raise ValueError("ZIP has no Location.csv")

    motion = sorted((t, x, y, z) for t, (x, y, z) in acc.items())
    if motion:
        mags = [(x * x + y * y + z * z) ** 0.5 for _, x, y, z in motion[:2000]]
        if statistics.median(mags) < 3.0:  # recorded in g, not m/s^2
            motion = [(t, x * G0, y * G0, z * G0) for t, x, y, z in motion]
    fixes = sorted(
        (GpsFix(t=int(r["time"]) / 1e9, lat=float(r["latitude"]), lon=float(r["longitude"]),
                speed_mps=_opt(r.get("speed")), heading_deg=_opt(r.get("bearing")),
                accuracy_m=_opt(r.get("horizontalAccuracy")))
         for r in loc),
        key=lambda f: f.t,
    )
    return motion, fixes


def downsample(fixes: list[GpsFix], hz: float = config.TRACK_HZ) -> list[dict[str, Any]]:
    """Keep at most `hz` fixes per second, as track point dicts."""
    out: list[dict[str, Any]] = []
    last = -1e18
    for f in fixes:
        if f.t - last >= 1.0 / hz - 1e-6:
            out.append(vars(f).copy())
            last = f.t
    return out


def import_zip(db: Session, path: Path | str, raining: bool = False) -> RideSession:
    """Import one Sensor Logger ZIP as a collect-mode session. Re-importing replaces it."""
    motion, fixes = read_zip(path)
    if not motion or not fixes:
        raise ValueError("recording has no motion or no location data")
    digest = hashlib.sha1(f"{Path(path).name}:{motion[0][0]}".encode()).hexdigest()[:16]
    sid = f"sl-{digest}"
    if db.get(RideSession, sid) is not None:
        store.delete_session(db, sid)
    store.upsert_session(db, {
        "id": sid, "device_id": "sensorlogger", "mode": "collect", "lang": "en",
        "raining": raining, "started_at": motion[0][0], "app_version": "sensorlogger-import",
    })
    store.add_rows(db, sid, "track", downsample(fixes))
    store.add_rows(db, sid, "events", detect(motion, fixes))
    store.save_motion_chunk(sid, 0, [list(r) for r in motion])
    return store.finish_session(db, sid, motion[-1][0])
