"""Streaming bump detector (PLAN 6.1). Reference implementation.

`web/js/bumpdetector.js` is a line-by-line mirror. Both are checked against the shared
fixture `tests/fixtures/bumps_cases.json`. Change both or neither.

The code uses plain Python floats (no numpy) and the same operation order as the JS
version, so both produce the same numbers on the same input.

Algorithm, per motion sample a = accelerationIncludingGravity (m/s^2):
1. Gravity estimate by low-pass filter: g = alpha*g + (1-alpha)*a.
2. Vertical acceleration a_v = dot(a - g, g/|g|). This does not depend on how the
   phone is mounted.
3. Baseline: median and MAD of |a_v| over the last BASELINE_WINDOW_S seconds
   (samples before the current one).
4. Trigger when |a_v| > max(A_MIN, median + K_MAD*MAD), GPS speed >= SPEED_GATE_KMH,
   and at least REFRACTORY_S since the last trigger.
5. FEATURE_WINDOW_S after the trigger, measure peak |a_v|, peak-to-peak a_v and the
   time above threshold in +/- FEATURE_WINDOW_S, and attach GPS interpolated to the
   trigger time. Then emit the event.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

from bumpahead import config
from bumpahead.geo import interp_heading


def default_params() -> dict[str, float]:
    """Detector parameters from config.py."""
    return {
        "GRAVITY_ALPHA": config.GRAVITY_ALPHA,
        "BASELINE_WINDOW_S": config.BASELINE_WINDOW_S,
        "A_MIN": config.A_MIN,
        "K_MAD": config.K_MAD,
        "SPEED_GATE_KMH": config.SPEED_GATE_KMH,
        "REFRACTORY_S": config.REFRACTORY_S,
        "FEATURE_WINDOW_S": config.FEATURE_WINDOW_S,
        "BASELINE_MIN_SAMPLES": config.BASELINE_MIN_SAMPLES,
        "GPS_MAX_AGE_S": config.GPS_MAX_AGE_S,
    }


@dataclass
class GpsFix:
    """One GPS reading. t in unix seconds."""

    t: float
    lat: float
    lon: float
    speed_mps: float | None = None
    heading_deg: float | None = None
    accuracy_m: float | None = None


def _median(sorted_vals: list[float]) -> float:
    n = len(sorted_vals)
    mid = n // 2
    if n % 2 == 1:
        return sorted_vals[mid]
    return (sorted_vals[mid - 1] + sorted_vals[mid]) / 2.0


def _lerp(a: float | None, b: float | None, f: float) -> float | None:
    if a is None:
        return b
    if b is None:
        return a
    return a + (b - a) * f


class BumpDetector:
    """Feed motion samples and GPS fixes in time order; collect bump events."""

    def __init__(self, params: dict[str, float] | None = None) -> None:
        self.p = {**default_params(), **(params or {})}
        self.g: list[float] | None = None
        self.hist: list[tuple[float, float]] = []  # (t, a_v), last BASELINE_WINDOW_S seconds
        self.fixes: list[GpsFix] = []
        self.last_trigger_t = -math.inf
        self.pending: dict[str, float] | None = None

    def add_gps(self, fix: GpsFix) -> None:
        """Add a GPS fix. Keeps the last 20."""
        self.fixes.append(fix)
        if len(self.fixes) > 20:
            self.fixes.pop(0)

    def _speed_ok(self, t: float) -> bool:
        if not self.fixes:
            return False
        last = self.fixes[-1]
        if t - last.t > self.p["GPS_MAX_AGE_S"] or last.speed_mps is None:
            return False
        return last.speed_mps * 3.6 >= self.p["SPEED_GATE_KMH"]

    def _gps_at(self, t: float) -> GpsFix | None:
        before = None
        after = None
        for f in self.fixes:
            if f.t <= t:
                before = f
            elif after is None:
                after = f
        if before is None:
            return after
        if after is None:
            return before
        span = after.t - before.t
        fr = 0.0 if span <= 0 else (t - before.t) / span
        return GpsFix(
            t=t,
            lat=before.lat + (after.lat - before.lat) * fr,
            lon=before.lon + (after.lon - before.lon) * fr,
            speed_mps=_lerp(before.speed_mps, after.speed_mps, fr),
            heading_deg=interp_heading(before.heading_deg, after.heading_deg, fr),
            accuracy_m=_lerp(before.accuracy_m, after.accuracy_m, fr),
        )

    def _finalize(self) -> dict[str, float | None] | None:
        pend = self.pending
        self.pending = None
        assert pend is not None
        t0 = pend["t"]
        thr = pend["thr"]
        w = self.p["FEATURE_WINDOW_S"]
        peak = 0.0
        vmax = -math.inf
        vmin = math.inf
        dur = 0.0
        prev_t = None
        for t, av in self.hist:
            if t < t0 - w or t > t0 + w:
                prev_t = t
                continue
            a = abs(av)
            peak = max(peak, a)
            vmax = max(vmax, av)
            vmin = min(vmin, av)
            if a > thr and prev_t is not None:
                dur += t - prev_t
            prev_t = t
        fix = self._gps_at(t0)
        if fix is None:
            return None
        return {
            "t": t0,
            "lat": fix.lat,
            "lon": fix.lon,
            "speed_mps": fix.speed_mps,
            "heading_deg": fix.heading_deg,
            "accuracy_m": fix.accuracy_m,
            "peak": peak,
            "p2p": vmax - vmin,
            "duration_ms": dur * 1000.0,
        }

    def add_motion(self, t: float, ax: float, ay: float, az: float) -> list[dict]:
        """Add one accelerometer sample (with gravity). Returns events finished by this sample."""
        out: list[dict] = []
        alpha = self.p["GRAVITY_ALPHA"]
        if self.g is None:
            self.g = [ax, ay, az]
            return out
        g = self.g
        g[0] = alpha * g[0] + (1.0 - alpha) * ax
        g[1] = alpha * g[1] + (1.0 - alpha) * ay
        g[2] = alpha * g[2] + (1.0 - alpha) * az
        gn = math.sqrt(g[0] * g[0] + g[1] * g[1] + g[2] * g[2])
        if gn < 1e-6:
            return out
        av = ((ax - g[0]) * g[0] + (ay - g[1]) * g[1] + (az - g[2]) * g[2]) / gn

        # Baseline from earlier samples only.
        thr = None
        if len(self.hist) >= self.p["BASELINE_MIN_SAMPLES"]:
            vals = sorted(abs(v) for _, v in self.hist)
            med = _median(vals)
            mad = _median(sorted(abs(v - med) for v in vals))
            thr = max(self.p["A_MIN"], med + self.p["K_MAD"] * mad)

        self.hist.append((t, av))
        cutoff = t - self.p["BASELINE_WINDOW_S"]
        while self.hist and self.hist[0][0] < cutoff:
            self.hist.pop(0)

        if self.pending is not None and t >= self.pending["t"] + self.p["FEATURE_WINDOW_S"]:
            ev = self._finalize()
            if ev is not None:
                out.append(ev)

        if (
            thr is not None
            and self.pending is None
            and t - self.last_trigger_t >= self.p["REFRACTORY_S"]
            and abs(av) > thr
            and self._speed_ok(t)
        ):
            self.pending = {"t": t, "thr": thr}
            self.last_trigger_t = t
        return out

    def flush(self) -> list[dict]:
        """Finish a pending event at the end of the stream."""
        if self.pending is None:
            return []
        ev = self._finalize()
        return [ev] if ev is not None else []


def detect(
    motion: list[tuple[float, float, float, float]],
    fixes: list[GpsFix],
    params: dict[str, float] | None = None,
) -> list[dict]:
    """Run the detector offline. `motion` rows are (t, ax, ay, az); both lists sorted by t.

    A GPS fix is applied before any motion sample with the same or a later time.
    """
    det = BumpDetector(params)
    events: list[dict] = []
    gi = 0
    for t, ax, ay, az in motion:
        while gi < len(fixes) and fixes[gi].t <= t:
            det.add_gps(fixes[gi])
            gi += 1
        events.extend(det.add_motion(t, ax, ay, az))
    events.extend(det.flush())
    return events
