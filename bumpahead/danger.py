"""Danger score for two-wheelers (PLAN 6.4).

This is a transparent heuristic, not a validated crash model. The weights are a starting
point. A pilot would calibrate them against recorded falls and complaints.

    severity  = clip(median_peak / S_REF, 0, 1)
    exposure  = 0.5 + 0.5 * min(1, sessions_hit / EXPOSURE_SESSIONS)
    condition = 1 + NIGHT_FACTOR * (night_hits > 0) + WET_FACTOR * (wet_hits > 0)
    danger    = round(100 * min(1, severity * exposure * condition))
"""

from __future__ import annotations

from bumpahead import config


def danger_breakdown(median_peak: float, sessions_hit: int, night_hits: int,
                     wet_hits: int) -> dict[str, float | int]:
    """Return each factor and the final 0-100 danger score, for the map's "why this score"."""
    severity = round(min(1.0, max(0.0, median_peak / config.S_REF)), 3)  # stored rounded
    return score(severity, sessions_hit, night_hits, wet_hits)


def score(severity: float, sessions_hit: int, night_hits: int,
          wet_hits: int) -> dict[str, float | int]:
    """Danger score from an already computed severity (0-1)."""
    exposure = 0.5 + 0.5 * min(1.0, sessions_hit / config.EXPOSURE_SESSIONS)
    condition = 1.0 + config.NIGHT_FACTOR * (night_hits > 0) + config.WET_FACTOR * (wet_hits > 0)
    danger = round(100 * min(1.0, severity * exposure * condition))
    return {"severity": round(severity, 3), "exposure": round(exposure, 3),
            "condition": round(condition, 3), "danger": int(danger)}
