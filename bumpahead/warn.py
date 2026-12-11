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
"""

from __future__ import annotations

import math
from typing import Any

from bumpahead import config
from bumpahead.geo import bearing_deg, haversine_m, heading_diff, to_local_xy

TYPE_BY_LABEL = {"pothole": "pothole", "speed_breaker": "speedbreaker", "crack": "rough"}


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
    """Voice clips to try, most specific first, e.g. ['ta_pothole_left', 'ta_pothole']."""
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
                "clips": clip_names(self.lang, h.get("label"), side),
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
