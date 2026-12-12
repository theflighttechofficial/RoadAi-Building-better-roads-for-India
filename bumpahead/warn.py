"""Warning distance and trigger logic (PLAN 6.5). Reference implementation.

`web/js/warner.js` mirrors this module. Both are checked against the shared fixture
`tests/fixtures/warn_cases.json`. Change both or neither.

    d_warn = max(D_MIN, v*T_REACT + v^2/(2*A_DECEL) + GPS_BUFFER)

A confirmed hazard triggers a warning when all hold:
- distance to hazard <= d_warn
- the hazard is ahead: bearing rider->hazard within AHEAD_BEARING_DEG of rider heading
- the hazard was hit going the same way: heading within SAME_DIRECTION_DEG (same carriageway)
- not warned for this hazard in the last WARN_COOLDOWN_S
- smoothed speed >= SPEED_GATE_KMH

The voice clip follows the hazard type (pothole, speed_breaker, other), else the camera label.

`CleanPasser` is the phone-side clean-pass rule (PLAN 6.3 step 4) for Rider-level rides, which
upload no track. It must agree with `bumpahead.hazards.passes_cleanly` on the shared fixture
`tests/fixtures/cleanpass_cases.json`.
"""

from __future__ import annotations

import math
from typing import Any

from bumpahead import config
from bumpahead.geo import bearing_deg, haversine_m, heading_diff, point_segment_xy, to_local_xy

# Hazard type or camera label -> voice clip kind.
TYPE_BY_LABEL = {"pothole": "pothole", "speed_breaker": "speedbreaker", "crack": "rough",
                 "other": "rough"}


def default_params() -> dict[str, float]:
    """Warning parameters from config.py."""
    keys = ["T_REACT", "A_DECEL", "GPS_BUFFER_M", "D_MIN_M", "SPEED_SMOOTH_S", "AHEAD_BEARING_DEG",
            "SAME_DIRECTION_DEG", "WARN_COOLDOWN_S", "SIDE_BAND_M", "SIDE_MAX_ACCURACY_M",
            "SPEED_GATE_KMH"]
    return {k: getattr(config, k) for k in keys}


def warn_distance(v_mps: float, p: dict[str, float] | None = None) -> float:
    """Distance (m) at which to warn a rider moving at v_mps: reaction + braking + GPS buffer."""
    p = p or default_params()
    return max(p["D_MIN_M"],
               v_mps * p["T_REACT"] + v_mps * v_mps / (2 * p["A_DECEL"]) + p["GPS_BUFFER_M"])


def side_of(lat: float, lon: float, heading: float, h_lat: float, h_lon: float,
            accuracy_m: float | None, p: dict[str, float] | None = None) -> str | None:
    """Side of the rider's path the hazard is on: left, centre, right; None if GPS is poor."""
    p = p or default_params()
    if accuracy_m is None or accuracy_m > p["SIDE_MAX_ACCURACY_M"]:
        return None
    x, y = to_local_xy(lat, lon, h_lat, h_lon)
    th = math.radians(heading)
    cross = x * math.cos(th) - y * math.sin(th)  # metres to the right of the heading line
    if cross > p["SIDE_BAND_M"]:
        return "right"
    if cross < -p["SIDE_BAND_M"]:
        return "left"
    return "centre"


def clip_names(lang: str, label: str | None, side: str | None) -> list[str]:
    """Voice clips to try, most specific first, e.g. ['ta_pothole_left', 'ta_pothole'].

    `label` is the hazard type (pothole, speed_breaker, other) or, for old data, a camera label.
    """
    kind = TYPE_BY_LABEL.get(label or "pothole", "pothole")
    names = [f"{lang}_{kind}_{side}"] if side else []
    return names + [f"{lang}_{kind}"]


class Warner:
    """Feed GPS fixes in time order; get the warnings to give."""

    def __init__(self, hazards: list[dict[str, Any]], lang: str = "en",
                 params: dict[str, float] | None = None) -> None:
        self.p = {**default_params(), **(params or {})}
        self.lang = lang
        self.hazards = [h for h in hazards if h.get("status") == "confirmed"]
        self.speeds: list[tuple[float, float]] = []
        self.last_warned: dict[int, float] = {}

    def set_hazards(self, hazards: list[dict[str, Any]]) -> None:
        """Replace the hazard list (after a sync). Cooldowns are kept."""
        self.hazards = [h for h in hazards if h.get("status") == "confirmed"]

    def smoothed_speed(self, t: float) -> float | None:
        """Mean GPS speed over the last SPEED_SMOOTH_S seconds."""
        recent = [v for ts, v in self.speeds if ts > t - self.p["SPEED_SMOOTH_S"]]
        return sum(recent) / len(recent) if recent else None

    def update(self, fix: dict[str, Any]) -> list[dict[str, Any]]:
        """Process one GPS fix; return warnings triggered by it."""
        t = fix["t"]
        if fix.get("speed_mps") is not None:
            self.speeds.append((t, fix["speed_mps"]))
        self.speeds = [(ts, v) for ts, v in self.speeds if ts > t - self.p["SPEED_SMOOTH_S"]]
        v = self.smoothed_speed(t)
        heading = fix.get("heading_deg")
        if v is None or heading is None or v * 3.6 < self.p["SPEED_GATE_KMH"]:
            return []
        d_warn = warn_distance(v, self.p)
        out = []
        for h in self.hazards:
            d = haversine_m(fix["lat"], fix["lon"], h["lat"], h["lon"])
            if d > d_warn:
                continue
            if heading_diff(bearing_deg(fix["lat"], fix["lon"], h["lat"], h["lon"]),
                            heading) > self.p["AHEAD_BEARING_DEG"]:
                continue
            if h.get("heading_deg") is not None and \
                    heading_diff(h["heading_deg"], heading) > self.p["SAME_DIRECTION_DEG"]:
                continue
            last = self.last_warned.get(h["id"])
            if last is not None and t - last < self.p["WARN_COOLDOWN_S"]:
                continue
            self.last_warned[h["id"]] = t
            side = side_of(fix["lat"], fix["lon"], heading, h["lat"], h["lon"],
                           fix.get("accuracy_m"), self.p)
            out.append({
                "t": t, "hazard_id": h["id"], "distance_m": d, "speed_mps": v,
                "d_warn": d_warn, "side": side, "lat": fix["lat"], "lon": fix["lon"],
                "clips": clip_names(self.lang, h.get("type") or h.get("label"), side),
            })
        return out


def replay(fixes: list[dict[str, Any]], hazards: list[dict[str, Any]], lang: str = "en",
           params: dict[str, float] | None = None) -> list[dict[str, Any]]:
    """Run the warner over a recorded track. Used by tests, replay checks and E4."""
    w = Warner(hazards, lang, params)
    out: list[dict[str, Any]] = []
    for f in fixes:
        out.extend(w.update(f))
    return out


def clean_pass_params() -> dict[str, float]:
    """Clean-pass parameters from config.py."""
    keys = ["CLEAN_PASS_RADIUS_M", "CLEAN_PASS_HEADING_DEG", "CLEAN_PASS_NO_BUMP_M",
            "SPEED_GATE_KMH"]
    return {k: getattr(config, k) for k in keys}


def segment_crosses(a: dict[str, Any], b: dict[str, Any], h: dict[str, Any],
                    p: dict[str, float]) -> bool:
    """PLAN 6.3 step 4 for one track segment a->b: fast enough, close to the hazard, and going
    the hazard's way. Shared by the phone rule (CleanPasser) and the server rebuild."""
    gate = p["SPEED_GATE_KMH"] / 3.6
    if (a.get("speed_mps") or 0) < gate or (b.get("speed_mps") or 0) < gate:
        return False
    ax, ay = to_local_xy(h["lat"], h["lon"], a["lat"], a["lon"])
    bx, by = to_local_xy(h["lat"], h["lon"], b["lat"], b["lon"])
    if point_segment_xy(0.0, 0.0, ax, ay, bx, by) > p["CLEAN_PASS_RADIUS_M"]:
        return False
    if h.get("heading_deg") is None:
        return True
    if math.hypot(bx - ax, by - ay) >= 1.0:
        heading = bearing_deg(a["lat"], a["lon"], b["lat"], b["lon"])
    else:
        heading = a.get("heading_deg")
    return heading is not None and \
        heading_diff(heading, h["heading_deg"]) <= p["CLEAN_PASS_HEADING_DEG"]


class CleanPasser:
    """Phone-side clean passes. Feed GPS fixes and the ride's own bump events in time order.

    A pass is found on the first track segment that (a) has both fixes at or above the speed
    gate, (b) comes within CLEAN_PASS_RADIUS_M of the hazard, and (c) heads within
    CLEAN_PASS_HEADING_DEG of the hazard's heading. It is reported once the rider is more than
    CLEAN_PASS_NO_BUMP_M from the hazard again (or at `finish`), and only if no bump of this
    ride came within CLEAN_PASS_NO_BUMP_M of the hazard. One report per hazard per ride.
    Candidate and confirmed hazards both count; retired ones do not.
    """

    def __init__(self, hazards: list[dict[str, Any]], params: dict[str, float] | None = None
                 ) -> None:
        self.p = {**clean_pass_params(), **(params or {})}
        self.set_hazards(hazards)
        self.prev: dict[str, Any] | None = None
        self.bumps: list[tuple[float, float]] = []
        self.pending: dict[int, dict[str, Any]] = {}
        self.done: set[int] = set()

    def set_hazards(self, hazards: list[dict[str, Any]]) -> None:
        """Replace the hazard list (after a sync). Pending and reported passes are kept."""
        self.hazards = {h["id"]: h for h in hazards
                        if h.get("status") in ("candidate", "confirmed")}

    def add_bump(self, lat: float, lon: float) -> None:
        """A bump event of this ride."""
        self.bumps.append((lat, lon))

    def _bumped(self, h: dict[str, Any]) -> bool:
        return any(haversine_m(lat, lon, h["lat"], h["lon"]) <= self.p["CLEAN_PASS_NO_BUMP_M"]
                   for lat, lon in self.bumps)

    def _report(self, hid: int) -> list[dict[str, Any]]:
        seen = self.pending.pop(hid)
        self.done.add(hid)
        h = seen["hazard"]
        if self._bumped(h):
            return []
        return [{"t": seen["t"], "hazard_id": hid, "lat": h["lat"], "lon": h["lon"],
                 "heading_deg": h.get("heading_deg"), "speed_mps": seen["speed_mps"]}]

    def update(self, fix: dict[str, Any]) -> list[dict[str, Any]]:
        """Process one GPS fix; return clean passes that became final with it."""
        out: list[dict[str, Any]] = []
        a, self.prev = self.prev, fix
        if a is not None:
            for hid, h in self.hazards.items():
                if hid not in self.done and hid not in self.pending and \
                        segment_crosses(a, fix, h, self.p):
                    self.pending[hid] = {"t": fix["t"], "speed_mps": fix.get("speed_mps"),
                                         "hazard": h}
        for hid in sorted(self.pending):
            h = self.pending[hid]["hazard"]
            if haversine_m(fix["lat"], fix["lon"], h["lat"], h["lon"]) > \
                    self.p["CLEAN_PASS_NO_BUMP_M"]:
                out.extend(self._report(hid))
        return out

    def finish(self) -> list[dict[str, Any]]:
        """End of ride: report passes still waiting."""
        out: list[dict[str, Any]] = []
        for hid in sorted(self.pending):
            out.extend(self._report(hid))
        return out


def clean_passes(fixes: list[dict[str, Any]], bumps: list[dict[str, Any]],
                 hazards: list[dict[str, Any]], params: dict[str, float] | None = None
                 ) -> list[dict[str, Any]]:
    """Run CleanPasser over a recorded ride (fixes and bumps merged in time order)."""
    cp = CleanPasser(hazards, params)
    stream = sorted([(f["t"], 0, f) for f in fixes] + [(b["t"], 1, b) for b in bumps],
                    key=lambda x: (x[0], x[1]))
    out: list[dict[str, Any]] = []
    for _, kind, row in stream:
        if kind == 1:
            cp.add_bump(row["lat"], row["lon"])
        else:
            out.extend(cp.update(row))
    return out + cp.finish()
