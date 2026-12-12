"""Generate shared test fixtures for the Python and JS mirrors.

Writes tests/fixtures/bumps_cases.json: synthetic accelerometer + GPS streams with
- expect_count: how many bump events the case is designed to produce (intent)
- expected:     the events bumpahead/bumps.py produces (golden output for the JS mirror)

Run after changing the detector or its constants:  python scripts/make_fixtures.py
The signals are synthetic (seeded noise + damped-sine jolts), not real rides.
"""

from __future__ import annotations

import json
import math
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from bumpahead.bumps import GpsFix, default_params, detect
from bumpahead.geo import offset_latlon

HZ = 60
T0 = 1765440000.0  # fixed unix time so fixtures never change
LAT0, LON0 = 13.0827, 80.2707  # Chennai


def _motion(duration_s, jolts, tilt_deg=0.0, noise=0.5, seed=1):
    """Vertical jolts (time, amplitude) on top of gravity, phone tilted about its x axis."""
    rng = random.Random(seed)
    th = math.radians(tilt_deg)
    up = (0.0, math.sin(th), math.cos(th))  # true vertical in device axes
    rows = []
    for i in range(int(duration_s * HZ)):
        t = i / HZ
        vert = 9.81
        for tj, amp in jolts:
            dt = t - tj
            if 0 <= dt < 0.5:
                vert += amp * math.exp(-dt / 0.08) * math.sin(2 * math.pi * 15 * dt)
        ax = rng.gauss(0, noise)
        ay = vert * up[1] + rng.gauss(0, noise)
        az = vert * up[2] + rng.gauss(0, noise)
        rows.append([round(T0 + t, 4), round(ax, 4), round(ay, 4), round(az, 4)])
    return rows


def _gps(duration_s, speed_kmh, heading=0.0):
    v = speed_kmh / 3.6
    fixes = []
    for s in range(int(duration_s) + 1):
        d = v * s
        lat, lon = offset_latlon(LAT0, LON0, d * math.sin(math.radians(heading)),
                                 d * math.cos(math.radians(heading)))
        fixes.append({"t": T0 + s, "lat": round(lat, 7), "lon": round(lon, 7),
                      "speed_mps": round(v, 4), "heading_deg": heading, "accuracy_m": 5.0})
    return fixes


CASES = [
    ("clean_ride", "Road vibration only, 30 km/h", _motion(10, []), _gps(10, 30), 0),
    ("single_jolt", "One pothole at t=5 s, 30 km/h", _motion(10, [(5.0, 14.0)]), _gps(10, 30), 1),
    ("double_jolt_refractory", "Two jolts 0.6 s apart: inside the 1 s refractory window",
     _motion(10, [(5.0, 14.0), (5.6, 14.0)]), _gps(10, 30), 1),
    ("two_separate_jolts", "Two jolts 3 s apart", _motion(10, [(3.0, 14.0), (6.0, 12.0)]),
     _gps(10, 30), 2),
    ("tilted_45", "Phone tilted 45 degrees, one jolt", _motion(10, [(5.0, 14.0)], tilt_deg=45),
     _gps(10, 30), 1),
    ("stationary_shake", "Big shakes while stopped: speed gate blocks them",
     _motion(10, [(3.0, 18.0), (6.0, 18.0)]), _gps(10, 0), 0),
]


def main_bumps() -> None:
    out = {"params": default_params(), "cases": []}
    for name, desc, motion, gps, expect in CASES:
        fixes = [GpsFix(**f) for f in gps]
        events = detect([tuple(r) for r in motion], fixes)
        out["cases"].append({"name": name, "description": desc, "expect_count": expect,
                             "motion": motion, "gps": gps, "expected": events})
        print(f"{name}: expect {expect}, got {len(events)}")
    _write("bumps_cases.json", out)


# --- Warning fixtures --------------------------------------------------------------------

def _ride(speed_kmh, heading, seconds, t_start=0.0, accuracy=4.0, start_along=0.0):
    """1 Hz fixes on a straight line from the origin, `heading` degrees from north."""
    v = speed_kmh / 3.6
    th = math.radians(heading)
    fixes = []
    for s in range(seconds):
        d = start_along + v * s
        lat, lon = offset_latlon(LAT0, LON0, d * math.sin(th), d * math.cos(th))
        fixes.append({"t": T0 + t_start + s, "lat": round(lat, 7), "lon": round(lon, 7),
                      "speed_mps": round(v, 4), "heading_deg": heading, "accuracy_m": accuracy})
    return fixes


def _hazard(along, cross=0.0, heading=0.0, road_heading=0.0, hid=1, status="confirmed",
            label=None, type_=None):
    """Hazard `along` metres down the road and `cross` metres to the right of it."""
    th = math.radians(road_heading)
    east = along * math.sin(th) + cross * math.cos(th)
    north = along * math.cos(th) - cross * math.sin(th)
    lat, lon = offset_latlon(LAT0, LON0, east, north)
    h = {"id": hid, "lat": round(lat, 7), "lon": round(lon, 7), "heading_deg": heading,
         "status": status, "label": label}
    if type_:
        h["type"] = type_
    return h


WARN_CASES = [
    ("straight_approach_40", "40 km/h north, pothole 150 m ahead on the path", "en",
     [_hazard(150)], _ride(40, 0, 20), 1),
    ("tamil_clip", "Same, Tamil voice", "ta", [_hazard(150)], _ride(40, 0, 20), 1),
    ("hazard_behind", "Pothole 30 m behind, riding away", "en", [_hazard(-30)],
     _ride(40, 0, 20), 0),
    ("opposite_carriageway", "Pothole hit going south; rider goes north", "en",
     [_hazard(150, cross=-4, heading=180)], _ride(40, 0, 20), 0),
    ("too_slow", "5 km/h is below the speed gate", "en", [_hazard(20)], _ride(5, 0, 20), 0),
    ("right_side", "Pothole 3 m right of the path", "en", [_hazard(150, cross=3)],
     _ride(40, 0, 20), 1),
    ("left_side", "Pothole 3 m left of the path", "en", [_hazard(150, cross=-3)],
     _ride(40, 0, 20), 1),
    ("poor_gps_no_side", "GPS accuracy 12 m: no side hint", "en", [_hazard(150, cross=3)],
     _ride(40, 0, 20, accuracy=12.0), 1),
    ("cooldown", "Three laps: 2nd lap within 60 s is silent, 3rd after 60 s warns", "en",
     [_hazard(150)], _ride(40, 0, 20) + _ride(40, 0, 20, t_start=25) + _ride(40, 0, 20, t_start=90),
     2),
    ("candidate_ignored", "Unconfirmed hazards never warn", "en",
     [_hazard(150, status="candidate")], _ride(40, 0, 20), 0),
    ("speed_breaker_clip", "Camera-labelled speed breaker", "en",
     [_hazard(150, label="speed_breaker")], _ride(40, 0, 20), 1),
    ("east_heading_right_side", "Riding east, pothole 3 m to the right (south)", "en",
     [_hazard(150, cross=3, heading=90, road_heading=90)], _ride(40, 90, 20), 1),
    ("marker_type_speed_breaker", "Pillion-marked speed breaker (type beats camera label)", "en",
     [_hazard(150, label="pothole", type_="speed_breaker")], _ride(40, 0, 20), 1),
    ("marker_type_other", "Pillion-marked other hazard uses the rough-road clip", "ta",
     [_hazard(150, type_="other")], _ride(40, 0, 20), 1),
]


def main_warn() -> None:
    from bumpahead.warn import default_params as warn_params
    from bumpahead.warn import replay, warn_distance

    out = {
        "params": warn_params(),
        "distance_table": [{"kmh": k, "d_warn": warn_distance(k / 3.6)}
                           for k in (20, 30, 40, 50, 60)],
        "cases": [],
    }
    for name, desc, lang, hazards, fixes, expect in WARN_CASES:
        got = replay(fixes, hazards, lang)
        out["cases"].append({"name": name, "description": desc, "lang": lang, "hazards": hazards,
                             "fixes": fixes, "expect_count": expect, "expected": got})
        print(f"{name}: expect {expect}, got {len(got)} {[w['clips'][0] for w in got]}")
    _write("warn_cases.json", out)


# --- Clean-pass fixtures (phone CleanPasser vs server passes_cleanly) ---------------------------

def _bump_at(along, cross=0.0, t=5.0):
    h = _hazard(along, cross)
    return {"t": T0 + t, "lat": h["lat"], "lon": h["lon"]}


CLEANPASS_CASES = [
    ("clean_through", "40 km/h north straight over a pothole, no jolt", [_hazard(100)],
     _ride(40, 0, 20), [], [1]),
    ("bump_at_hazard", "Jolt at the pothole: a hit, not a clean pass", [_hazard(100)],
     _ride(40, 0, 20), [_bump_at(100, t=9)], []),
    ("bump_far_away", "Jolt 60 m before the pothole does not count", [_hazard(100)],
     _ride(40, 0, 20), [_bump_at(40, t=4)], [1]),
    ("opposite_direction", "Pothole hit going south; rider goes north", [_hazard(100, heading=180)],
     _ride(40, 0, 20), [], []),
    ("too_slow", "5 km/h is below the speed gate", [_hazard(10)], _ride(5, 0, 20), [], []),
    ("offset_5m", "Pothole 5 m right of the path is within 8 m", [_hazard(100, cross=5)],
     _ride(40, 0, 20), [], [1]),
    ("offset_12m", "Pothole 12 m right of the path is not passed", [_hazard(100, cross=12)],
     _ride(40, 0, 20), [], []),
    ("candidate_counts", "Candidate hazards collect clean passes too",
     [_hazard(100, status="candidate")], _ride(40, 0, 20), [], [1]),
    ("retired_ignored", "Retired hazards are not tracked on the phone",
     [_hazard(100, status="retired")], _ride(40, 0, 20), [], None),
    ("no_heading", "Hazard with no heading: any direction counts", [_hazard(100, heading=None)],
     _ride(40, 180, 20, start_along=-200), [], [1]),
    ("ride_ends_near", "Ride stops 5 m past the pothole: reported at finish", [_hazard(100)],
     _ride(40, 0, 10, start_along=5), [], [1]),
    ("two_hazards_one_hit", "Second pothole jolted, first passed cleanly",
     [_hazard(60, hid=1), _hazard(140, hid=2)], _ride(40, 0, 20), [_bump_at(140, t=13)], [1]),
]


def main_cleanpass() -> None:
    from types import SimpleNamespace

    from bumpahead.hazards import _Draft, passes_cleanly
    from bumpahead.warn import clean_pass_params, clean_passes

    out = {"params": clean_pass_params(), "cases": []}
    for name, desc, hazards, fixes, bumps, server_ids in CLEANPASS_CASES:
        got = clean_passes(fixes, bumps, hazards)
        phone_ids = sorted(c["hazard_id"] for c in got)
        track = [SimpleNamespace(**f) for f in fixes]
        bump_objs = [SimpleNamespace(**b) for b in bumps]
        server = sorted(h["id"] for h in hazards if passes_cleanly(
            _Draft(events=[], lat=h["lat"], lon=h["lon"], heading=h["heading_deg"]),
            track, bump_objs))
        if server_ids is None:  # retired: the server never sees retired hazards as drafts
            server_ids, server = [], []
        assert phone_ids == server == server_ids, (name, phone_ids, server, server_ids)
        out["cases"].append({"name": name, "description": desc, "hazards": hazards,
                             "fixes": fixes, "bumps": bumps, "expected_ids": server_ids,
                             "expected": got})
        print(f"{name}: {phone_ids}")
    _write("cleanpass_cases.json", out)


def _write(name: str, data: dict) -> None:
    path = ROOT / "tests" / "fixtures" / name
    path.write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")
    print(f"wrote {path.relative_to(ROOT)} ({path.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main_bumps()
    main_warn()
    main_cleanpass()
