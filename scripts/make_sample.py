"""Cut a small real sample from field data into data/sample/ for the judges' demo.

Picks a 2-3 minute stretch of one session, takes the area it covers (plus a margin), and
writes every session's data inside that area as bumpahead-session JSON files. Several rides over
the same stretch are needed so the demo shows confirmed hazards and warnings.

    python scripts/make_sample.py --session <id> --start 120 --duration 180
    python scripts/make_sample.py --list            # show sessions to choose from

Device ids are replaced with "sample-N". Raw motion and video are not copied (add a short
clip by hand if wanted). Run `bumpahead demo` afterwards to check the sample.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from sqlmodel import select

from bumpahead import config, store
from bumpahead.db import RideSession, init_db, session_scope
from bumpahead.geo import offset_latlon


def main() -> None:
    ap = argparse.ArgumentParser(description="Cut a real sample into data/sample/")
    ap.add_argument("--db", default=str(config.DB_PATH))
    ap.add_argument("--list", action="store_true", help="list sessions and exit")
    ap.add_argument("--session", help="session whose stretch defines the sample area")
    ap.add_argument("--start", type=float, default=0.0, help="seconds from that session's start")
    ap.add_argument("--duration", type=float, default=180.0, help="seconds (default 180)")
    ap.add_argument("--margin-m", type=float, default=60.0, help="margin around the stretch")
    ap.add_argument("--out", default=str(config.SAMPLE_DIR))
    args = ap.parse_args()

    init_db(args.db)
    with session_scope(args.db) as db:
        sessions = db.exec(select(RideSession).order_by(RideSession.started_at)).all()
        if args.list or not args.session:
            for s in sessions:
                print(f"{s.id}  {s.mode:12s} started {s.started_at:.0f}  synthetic="
                      f"{s.app_version.startswith('synthetic')}")
            return
        base = store.export_session(db, args.session)
        t0 = base["track"][0]["t"] + args.start
        stretch = [p for p in base["track"] if t0 <= p["t"] <= t0 + args.duration]
        if not stretch:
            sys.exit("no track points in that time window")
        lats = [p["lat"] for p in stretch]
        lons = [p["lon"] for p in stretch]
        s_lat, w_lon = offset_latlon(min(lats), min(lons), -args.margin_m, -args.margin_m)
        n_lat, e_lon = offset_latlon(max(lats), max(lons), args.margin_m, args.margin_m)

        def inside(r: dict) -> bool:
            return r.get("lat") is not None and s_lat <= r["lat"] <= n_lat and \
                w_lon <= r["lon"] <= e_lon

        out = Path(args.out)
        out.mkdir(parents=True, exist_ok=True)
        n = 0
        for s in sessions:
            if s.app_version.startswith("synthetic"):
                continue
            data = store.export_session(db, s.id)
            cut = {k: [r for r in data[k] if inside(r)] for k in ("track", "events", "markers",
                                                                   "warnings")}
            if not cut["track"]:
                continue
            n += 1
            data.update(cut)
            data["session"]["device_id"] = f"sample-{n}"
            data["session"]["trimmed"] = True
            path = out / f"{s.id}.json"
            path.write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")
            print(f"{path.relative_to(ROOT)}: {len(cut['track'])} points, "
                  f"{len(cut['events'])} bumps, {len(cut['markers'])} marks")
        print(f"{n} sessions written. Check with: bumpahead demo --db data/sample-check.db")


if __name__ == "__main__":
    main()
