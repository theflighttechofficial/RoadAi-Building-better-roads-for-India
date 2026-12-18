"""End-to-end rehearsal on SYNTHETIC data, before a field ride (D19). Takes well under 2 minutes.

Runs the real API (in-process, on a throw-away database) through the Ride 2 flow:

1. Two Collect rides from two phones hit the same made-up potholes on the demo route, so the
   server confirms them when each ride finishes.
2. A Ride-mode run at the Field-trial level downloads the confirmed hazards, the Python warner
   (the mirror of web/js/warner.js) decides when to warn, and the run uploads its track,
   its warnings and one HEARD tap.
3. The A/B segment is stored and E5 is run on it.

Each check prints PASS or FAIL; the exit code is 1 if any check fails. Nothing touches
data/bumpahead.db.

    python scripts/rehearsal.py
"""

from __future__ import annotations

import sys
import tempfile
import time
import uuid
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from bumpahead import config
from bumpahead.demo import EASTBOUND, POTHOLES, _Path
from bumpahead.warn import Warner

SPEED_MPS = 8.0  # about 29 km/h, above the warning speed gate
FAILS: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    """Print one result line and remember failures."""
    print(f"{'PASS' if ok else 'FAIL'}  {name}{'  (' + detail + ')' if detail else ''}")
    if not ok:
        FAILS.append(name)


def drive(path: _Path, t0: float) -> list[dict[str, Any]]:
    """1 Hz fixes along the whole path at SPEED_MPS."""
    fixes, d, t = [], 0.0, t0
    while d <= path.length:
        lat, lon, heading = path.at(d)
        fixes.append({"t": t, "lat": lat, "lon": lon, "speed_mps": SPEED_MPS,
                      "heading_deg": heading, "accuracy_m": 5.0})
        d, t = d + SPEED_MPS, t + 1.0
    return fixes


def post(c: TestClient, sid: str, kind: str, items: list[dict[str, Any]]) -> None:
    """Upload one batch the way the phone does."""
    if items:
        r = c.post(f"/api/sessions/{sid}/{kind}", json={"batch_id": str(uuid.uuid4()),
                                                        "items": items})
        r.raise_for_status()


def start(c: TestClient, mode: str, device: str, t0: float) -> str:
    """Create a Field-trial session on the demo route and return its id."""
    sid = str(uuid.uuid4())
    c.post("/api/sessions", json={
        "id": sid, "device_id": device, "mode": mode, "lang": "en", "started_at": t0,
        "app_version": config.SYNTHETIC_APP_VERSION, "consent": "trial",
        "consent_version": config.CONSENT_VERSION, "vehicle_type": "two_wheeler",
    }).raise_for_status()
    return sid


def collect_ride(c: TestClient, path: _Path, device: str, t0: float) -> None:
    """A Collect ride: track plus one jolt at every made-up pothole."""
    sid = start(c, "collect", device, t0)
    post(c, sid, "track", drive(path, t0))
    events = []
    for along, cross, peak in POTHOLES:
        lat, lon, heading = path.at(along, cross)
        events.append({"t": t0 + along / SPEED_MPS, "lat": lat, "lon": lon,
                       "speed_mps": SPEED_MPS, "heading_deg": heading, "accuracy_m": 5.0,
                       "peak": peak, "p2p": peak * 1.8, "duration_ms": 120})
    post(c, sid, "events", events)
    c.post(f"/api/sessions/{sid}/finish", json={"ended_at": t0 + path.length / SPEED_MPS}
           ).raise_for_status()


def main() -> None:
    path = _Path(EASTBOUND)
    now = time.time()
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        db = Path(tmp) / "rehearsal.db"
        from bumpahead.server.app import create_app

        with TestClient(create_app(db)) as c:
            # 1. Confirmation: two rides, two phones.
            collect_ride(c, path, "rehearsal-phone-a", now - 3 * 3600)
            collect_ride(c, path, "rehearsal-phone-b", now - 2 * 3600)
            hazards = c.get("/api/hazards").json()
            check("hazards confirmed after two Collect rides", len(hazards) >= 4,
                  f"{len(hazards)} confirmed of {len(POTHOLES)} made-up potholes")

            # 2. Ride mode: warn, HEARD, track.
            t0 = now - 3600
            sid = start(c, "ride", "rehearsal-phone-a", t0)
            fixes = drive(path, t0)
            warner = Warner(hazards, "en")
            warnings = [w for f in fixes for w in warner.update(f)]
            check("warnings given before confirmed hazards", len(warnings) >= 4,
                  f"{len(warnings)} warnings")
            post(c, sid, "track", fixes)
            post(c, sid, "warnings", [
                {"t": w["t"], "hazard_id": w["hazard_id"], "distance_m": w["distance_m"],
                 "speed_mps": w["speed_mps"], "played": True, "lat": w["lat"], "lon": w["lon"],
                 "heard": i == 0}
                for i, w in enumerate(warnings)])
            c.post(f"/api/sessions/{sid}/finish", json={"ended_at": fixes[-1]["t"]}
                   ).raise_for_status()
            exp = c.get(f"/api/sessions/{sid}/export").json()
            check("warnings logged", len(exp["warnings"]) == len(warnings),
                  f"{len(exp['warnings'])} stored")
            heard = sum(1 for w in exp["warnings"] if w.get("heard"))
            check("HEARD tap logged", heard == 1, f"{heard} heard")
            check("track uploaded (after the 200 m privacy trim)", len(exp["track"]) > 0,
                  f"{len(exp['track'])} of {len(fixes)} points kept")
            check("vehicle_type stored", exp["session"].get("vehicle_type") == "two_wheeler")
            check("Field-trial level stored", exp["session"].get("consent") == "trial")

        # 3. A/B segment and E5 on it.
        from bumpahead.analysis import eval_ab
        from bumpahead.db import session_scope
        from bumpahead.segment import confirmed_hazards, save_segment

        a, b = path.at(POTHOLES[0][0] - 100), path.at(POTHOLES[3][0] + 100)
        with session_scope(db) as s:
            seg = save_segment(s, "rehearsal-ab", a[0], a[1], b[0], b[1])
            inside = len(confirmed_hazards(s, seg))
            out = Path(tmp) / "out"
            out.mkdir()
            e5 = eval_ab.run(s, out, "synthetic")
        check("A/B segment holds confirmed hazards", inside >= config.AB_MIN_HAZARDS,
              f"{inside} inside")
        check("E5 scores only the segment", e5["segment"] == "rehearsal-ab"
              and e5["segment_hazards"] == inside, f"{e5['segment_hazards']} hazards")
        check("E5 counts the HEARD tap", e5["heard"] == 1,
              f"heard {e5['heard']} of {e5['warnings_played']} played")
        check("E5 counts only warnings inside the segment", e5["warnings_played"] == inside,
              f"{e5['warnings_played']} of {len(warnings)} warnings")
    print(f"\n{'ALL PASS' if not FAILS else str(len(FAILS)) + ' FAILED'} (SYNTHETIC rehearsal)")
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
