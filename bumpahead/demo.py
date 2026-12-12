"""SYNTHETIC demo data (`bumpahead seed-demo`). Not field data.

Lets the map, fix-first list and replay mode run before any real ride exists. Every session
made here has app_version "synthetic-demo", and the web pages show a "synthetic data" notice
when such sessions are present. Real sample rides go in data/sample/ (scripts/make_sample.py)
and replace this data in `bumpahead demo`.

Eight made-up rides on Sardar Patel Road, Chennai (both carriageways). The road shape comes
from OpenStreetMap (bumpahead/demo_route.json, ODbL); the rides, potholes and jolts are invented:
- six potholes on the eastbound side, one on the westbound carriageway;
- the pothole at 1250 m is hit once and then passed cleanly four times (it was "repaired");
- one ride is at night, one in rain, two westbound;
- the last ride is a `ride`-mode session for replay.
"""

from __future__ import annotations

import json
import math
import random
from datetime import UTC, datetime
from pathlib import Path

from sqlmodel import Session, select

from bumpahead import config, store
from bumpahead.db import RideSession
from bumpahead.geo import bearing_deg, haversine_m, offset_latlon

APP_VERSION = config.SYNTHETIC_APP_VERSION
_ROUTE = json.loads((Path(__file__).parent / "demo_route.json").read_text(encoding="utf-8"))
EASTBOUND = [tuple(p) for p in _ROUTE["eastbound"]]  # each carriageway is one-way
WESTBOUND = [tuple(p) for p in _ROUTE["westbound"]]
POTHOLES = [  # (metres along the eastbound route, metres right of the path, peak m/s^2)
    (300, -1.0, 9.0), (650, 0.5, 6.0), (900, 2.0, 7.5), (1250, -2.5, 5.0),
    (1600, 0.0, 11.0), (1950, 1.0, 6.5),
]
WEST_POTHOLE = (800, 0.0, 8.0)  # metres along the westbound route
# (session id, start time UTC, raining, westbound, eastbound potholes hit, mode)
RIDES = [
    ("synthetic-ride-1", datetime(2026, 12, 7, 4, 0), False, False, {0, 1, 2, 3, 4, 5}, "collect"),
    ("synthetic-ride-2", datetime(2026, 12, 7, 15, 0), False, False, {0, 1, 2, 4, 5}, "collect"),
    ("synthetic-ride-3", datetime(2026, 12, 8, 5, 0), True, False, {0, 2, 4, 5}, "collect"),
    ("synthetic-ride-4", datetime(2026, 12, 8, 11, 0), False, False, {0, 1, 2, 4}, "collect"),
    ("synthetic-ride-5", datetime(2026, 12, 9, 4, 30), False, True, {0}, "collect"),
    ("synthetic-ride-6", datetime(2026, 12, 9, 10, 0), False, False, {0, 2, 4, 5}, "collect"),
    ("synthetic-ride-7", datetime(2026, 12, 9, 12, 0), False, True, {0}, "collect"),
    ("synthetic-ride-8", datetime(2026, 12, 10, 4, 0), False, False, set(), "ride"),
    ("synthetic-ride-9", datetime(2026, 12, 10, 11, 0), False, False, {0, 1, 2, 4, 5},
     "ride_control"),
    ("synthetic-ride-10", datetime(2026, 12, 11, 4, 0), False, False, {0, 1, 2, 4, 5}, "ride"),
]
# Rides in "ride" mode after ride 8 slow down before each pothole (SLOW_* below). This is
# programmed into the made-up data so the Compare chart and E5 have something to draw; it says
# nothing about real riders. Real A/B numbers come only from field rides.
SLOW_FROM_M = 60.0  # start slowing this far before a pothole
SLOW_FACTOR = 0.6  # speed at the pothole as a fraction of cruising speed
# For westbound rides, hits {0} means "hit the westbound pothole".


class _Path:
    """A polyline that can be walked by distance."""

    def __init__(self, pts: list[tuple[float, float]]) -> None:
        self.pts = pts
        self.cum = [0.0]
        for a, b in zip(pts, pts[1:], strict=False):
            self.cum.append(self.cum[-1] + haversine_m(*a, *b))
        self.length = self.cum[-1]

    def at(self, d: float, cross: float = 0.0) -> tuple[float, float, float]:
        """(lat, lon, heading) at distance d, `cross` metres to the right of the path."""
        d = max(0.0, min(self.length, d))
        i = max(0, min(len(self.pts) - 2, next(k for k in range(1, len(self.cum))
                                                  if self.cum[k] >= d) - 1))
        a, b = self.pts[i], self.pts[i + 1]
        f = (d - self.cum[i]) / (self.cum[i + 1] - self.cum[i])
        lat, lon = a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f
        h = bearing_deg(*a, *b)
        th = math.radians(h)
        lat, lon = offset_latlon(lat, lon, cross * math.cos(th), -cross * math.sin(th))
        return lat, lon, h


def _ride(db: Session, sid: str, start: datetime, raining: bool, west: bool, hits: set[int],
          mode: str, seed: int, slow: bool = False) -> None:
    rng = random.Random(seed)
    path = _Path(WESTBOUND if west else EASTBOUND)
    lane = 0.0
    if west:
        potholes = [WEST_POTHOLE] if hits else []
    else:
        potholes = [POTHOLES[i] for i in sorted(hits)]
    t0 = start.replace(tzinfo=UTC).timestamp()
    # Three made-up phones, so the trial summary can count riders and second-rider checks.
    device = f"synthetic-device-{seed % 3 + 1}"
    store.upsert_session(db, {"id": sid, "device_id": device, "mode": mode, "lang": "en",
                              "raining": raining, "started_at": t0, "app_version": APP_VERSION})
    track, events = [], []
    d, t, k = 0.0, t0, 0
    pending = sorted(potholes)
    while d < path.length:
        v = 9.5 + 1.5 * math.sin(k / 20.0) + rng.uniform(-0.5, 0.5)
        if slow:
            ahead = [along - d for along, _, _ in POTHOLES if 0 <= along - d <= SLOW_FROM_M]
            if ahead:
                v *= SLOW_FACTOR + (1 - SLOW_FACTOR) * min(ahead) / SLOW_FROM_M
        lat, lon, h = path.at(d, lane)
        nlat, nlon = offset_latlon(lat, lon, rng.gauss(0, 2.0), rng.gauss(0, 2.0))
        track.append({"t": t, "lat": nlat, "lon": nlon, "speed_mps": round(v, 2),
                      "heading_deg": round(h + rng.gauss(0, 3), 1),
                      "accuracy_m": round(rng.uniform(3.5, 6.5), 1)})
        while pending and pending[0][0] <= d + v:
            along, cross, peak = pending.pop(0)
            te = t + (along - d) / v
            plat, plon, ph = path.at(along, cross)
            plat, plon = offset_latlon(plat, plon, rng.gauss(0, 2.5), rng.gauss(0, 2.5))
            pk = peak * rng.uniform(0.85, 1.15)
            events.append({"t": te, "lat": plat, "lon": plon, "speed_mps": round(v, 2),
                           "heading_deg": round(ph, 1), "accuracy_m": 5.0, "peak": round(pk, 2),
                           "p2p": round(pk * 1.7, 2), "duration_ms": 60.0})
        d += v
        t += 1.0
        k += 1
    store.add_rows(db, sid, "track", track)
    store.add_rows(db, sid, "events", events)
    sess = db.get(RideSession, sid)
    assert sess is not None
    sess.ended_at = t
    sess.trimmed = True  # synthetic: no home or work to hide; keep the full route for replay
    db.add(sess)
    db.commit()


def _warnings(db: Session) -> None:
    """Replay the warner over the ride / ride_control tracks against the confirmed hazards and
    store the warnings, as the phone would have. In ride mode every other played warning gets a
    made-up HEARD tap, so the heard rate has something to count. SYNTHETIC, like the rest."""
    from bumpahead.db import TrackPoint
    from bumpahead.hazards import hazard_dict, rebuild
    from bumpahead.warn import replay

    rebuild(db)
    from bumpahead.db import Hazard

    hazards = [hazard_dict(h) for h in db.exec(select(Hazard)).all()]
    for sid, *_rest, mode in RIDES:
        if mode not in ("ride", "ride_control"):
            continue
        track = db.exec(select(TrackPoint).where(TrackPoint.session_id == sid)
                        .order_by(TrackPoint.t)).all()
        fixes = [p.model_dump() for p in track]
        rows = [{"t": w["t"], "hazard_id": w["hazard_id"], "distance_m": w["distance_m"],
                 "speed_mps": w["speed_mps"], "played": mode == "ride", "lat": w["lat"],
                 "lon": w["lon"], "heard": True if mode == "ride" and i % 2 == 0 else None}
                for i, w in enumerate(replay(fixes, hazards))]
        store.add_rows(db, sid, "warnings", rows)


def seed_demo(db: Session) -> int:
    """Replace all synthetic sessions with a fresh set. Returns the number of sessions."""
    for s in db.exec(select(RideSession).where(RideSession.app_version == APP_VERSION)).all():
        store.delete_session(db, s.id)
    for i, (sid, start, raining, west, hits, mode) in enumerate(RIDES):
        _ride(db, sid, start, raining, west, hits, mode, seed=1000 + i,
              slow=mode == "ride" and bool(hits))
    _warnings(db)
    return len(RIDES)
