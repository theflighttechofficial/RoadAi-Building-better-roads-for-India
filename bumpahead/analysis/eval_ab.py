"""E5: do warned riders slow down more than unwarned riders at the same hazards?

Headline (ADDENDUM_C change 1): mean and minimum approach speed over the last
APPROACH_WINDOW_M (50 m) before a confirmed hazard, warnings on ("ride") vs off ("ride_control").
Per hazard, each is averaged over the sessions of each mode; the effect is the mean of the
paired per-hazard differences (control minus ride: positive means warned riders were slower),
with a fixed-seed bootstrap 95 % CI.

Also reported:
- speed drop = mean speed 100-150 m before the hazard minus mean speed over the last 30 m,
  ride minus control (the earlier E5 measure);
- hard jolts per run: bump events with peak >= HARD_JOLT_PEAK within HARD_JOLT_RADIUS_M of a
  confirmed hazard, per session and per hazard approached (e5_runs.csv);
- heard rate: warnings the pillion marked HEARD / warnings played, with N. Not tapped counts
  as unknown, so the rate is a lower bound.

Only confirmed hazards inside the newest A/B segment are scored (`bumpahead segment`, D19). With
no segment stored, every confirmed hazard is scored.
"""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from statistics import mean
from typing import Any

from sqlmodel import Session, select

from bumpahead import config
from bumpahead.analysis.approach import collect, profile
from bumpahead.analysis.common import bootstrap_ci, new_figure, ratio, write_csv
from bumpahead.db import AbSegment, BumpEvent, RideSession, WarningLog
from bumpahead.geo import haversine_m
from bumpahead.segment import confirmed_hazards, current_segment, inside

COLUMNS = [
    "hazard_id",
    "data_source",
    "ride_sessions",
    "control_sessions",
    "ride_drop_kmh",
    "control_drop_kmh",
    "difference_kmh",
    "ride_mean50_kmh",
    "control_mean50_kmh",
    "ride_min50_kmh",
    "control_min50_kmh",
]
RUN_COLUMNS = ["session_id", "mode", "data_source", "hazards_approached", "hard_jolts",
               "hard_jolts_per_hazard", "warnings_played", "heard"]


def drops(points: list[tuple[str, int, float, float]]) -> dict[int, list[float]]:
    """Per hazard, one speed drop (km/h) per session that has both near and far points."""
    near: dict[tuple[str, int], list[float]] = defaultdict(list)
    far: dict[tuple[str, int], list[float]] = defaultdict(list)
    lo, hi = config.AB_FAR_M
    for sid, hid, d, v in points:
        if d <= config.AB_NEAR_M:
            near[(sid, hid)].append(v * 3.6)
        elif lo <= d <= hi:
            far[(sid, hid)].append(v * 3.6)
    out: dict[int, list[float]] = defaultdict(list)
    for key in near.keys() & far.keys():
        out[key[1]].append(mean(far[key]) - mean(near[key]))
    return out


def window_speeds(points: list[tuple[str, int, float, float]]
                  ) -> dict[int, list[tuple[float, float]]]:
    """Per hazard, (mean, min) speed in km/h over the last APPROACH_WINDOW_M, one per session."""
    within: dict[tuple[str, int], list[float]] = defaultdict(list)
    for sid, hid, d, v in points:
        if d <= config.APPROACH_WINDOW_M:
            within[(sid, hid)].append(v * 3.6)
    out: dict[int, list[tuple[float, float]]] = defaultdict(list)
    for (_sid, hid), vs in within.items():
        out[hid].append((mean(vs), min(vs)))
    return out


def _paired(ride: dict[int, list[float]], ctrl: dict[int, list[float]]) -> list[float]:
    """Control minus ride, per hazard that has both (positive: warned riders slower)."""
    return [mean(ctrl[h]) - mean(ride[h]) for h in sorted(ride.keys() & ctrl.keys())
            if ride[h] and ctrl[h]]


def hard_jolt_runs(db: Session, data: dict[str, Any], source: str,
                   segment: AbSegment | None = None) -> list[dict[str, Any]]:
    """Per ride / ride_control session: hard jolts near confirmed hazards, warnings, HEARD taps."""
    hazards = confirmed_hazards(db, segment)
    rows = []
    for mode in ("ride", "ride_control"):
        approached: dict[str, set[int]] = defaultdict(set)
        for sid, hid, _d, _v in data["points"][mode]:
            approached[sid].add(hid)
        sessions = db.exec(select(RideSession).where(RideSession.mode == mode)
                           .order_by(RideSession.started_at)).all()
        for s in sessions:
            jolts = sum(
                1 for e in db.exec(select(BumpEvent).where(BumpEvent.session_id == s.id,
                                                           BumpEvent.peak >= config.HARD_JOLT_PEAK))
                if any(haversine_m(e.lat, e.lon, h.lat, h.lon) <= config.HARD_JOLT_RADIUS_M
                       for h in hazards))
            warns = db.exec(select(WarningLog).where(WarningLog.session_id == s.id,
                                                     WarningLog.played == True)).all()  # noqa: E712
            if segment is not None:  # by position: hazard ids change when hazards are rebuilt
                warns = [w for w in warns if w.lat is not None and w.lon is not None
                         and inside(segment, w.lat, w.lon)]
            n_app = len(approached.get(s.id, ()))
            if not n_app and not jolts and not warns:
                continue
            rows.append({"session_id": s.id, "mode": mode, "data_source": source,
                         "hazards_approached": n_app, "hard_jolts": jolts,
                         "hard_jolts_per_hazard": ratio(jolts, n_app),
                         "warnings_played": len(warns),
                         "heard": sum(1 for w in warns if w.heard)})
    return rows


def run(db: Session, out_dir: Path, source: str) -> dict[str, Any]:
    """Write e5_ab.csv, e5_runs.csv and e5_approach.png. Returns the summary (effects, CI, N)."""
    seg = current_segment(db)
    data = collect(db, seg)
    ride, ctrl = drops(data["points"]["ride"]), drops(data["points"]["ride_control"])
    w_ride = window_speeds(data["points"]["ride"])
    w_ctrl = window_speeds(data["points"]["ride_control"])
    rows, diffs = [], []
    for hid in sorted(ride.keys() | ctrl.keys() | w_ride.keys() | w_ctrl.keys()):
        r, c = ride.get(hid, []), ctrl.get(hid, [])
        wr, wc = w_ride.get(hid, []), w_ctrl.get(hid, [])
        diff = mean(r) - mean(c) if r and c else None
        if diff is not None:
            diffs.append(diff)
        rows.append(
            {
                "hazard_id": hid,
                "data_source": source,
                "ride_sessions": max(len(r), len(wr)),
                "control_sessions": max(len(c), len(wc)),
                "ride_drop_kmh": mean(r) if r else None,
                "control_drop_kmh": mean(c) if c else None,
                "difference_kmh": diff,
                "ride_mean50_kmh": mean(x for x, _ in wr) if wr else None,
                "control_mean50_kmh": mean(x for x, _ in wc) if wc else None,
                "ride_min50_kmh": mean(m for _, m in wr) if wr else None,
                "control_min50_kmh": mean(m for _, m in wc) if wc else None,
            }
        )
    write_csv(out_dir / "e5_ab.csv", COLUMNS, rows)
    mean_diffs = _paired({h: [x for x, _ in v] for h, v in w_ride.items()},
                         {h: [x for x, _ in v] for h, v in w_ctrl.items()})
    min_diffs = _paired({h: [m for _, m in v] for h, v in w_ride.items()},
                        {h: [m for _, m in v] for h, v in w_ctrl.items()})
    runs = hard_jolt_runs(db, data, source, seg)
    write_csv(out_dir / "e5_runs.csv", RUN_COLUMNS, runs)
    ci = bootstrap_ci(diffs)
    ci_mean, ci_min = bootstrap_ci(mean_diffs), bootstrap_ci(min_diffs)
    prof = profile(db, segment=seg)
    if prof["n_ride"] and prof["n_ride_control"]:
        fig, ax = new_figure(
            source,
            f"E5: approach speed (ride N = {prof['n_ride']}, "
            f"control N = {prof['n_ride_control']} sessions)",
        )
        xs = [b + prof["bin_m"] / 2 for b in prof["bins"]]
        ax.plot(xs, prof["ride"], color="#F2A900", lw=2.5, label="warned (ride)")
        ax.plot(
            xs, prof["ride_control"], color="#56B4E9", lw=2.5, ls="--", label="not warned (control)"
        )
        ax.invert_xaxis()
        ax.set_xlabel("metres before the hazard")
        ax.set_ylabel("mean speed, km/h")
        ax.legend()
        fig.tight_layout()
        fig.savefig(out_dir / "e5_approach.png")
    sessions = {sid for m in ("ride", "ride_control") for sid, *_ in data["points"][m]}

    def per_hazard(mode: str) -> float | None:
        rs = [r for r in runs if r["mode"] == mode]
        return ratio(sum(r["hard_jolts"] for r in rs), sum(r["hazards_approached"] for r in rs))

    played = sum(r["warnings_played"] for r in runs if r["mode"] == "ride")
    heard = sum(r["heard"] for r in runs if r["mode"] == "ride")
    return {
        "data_source": source,
        "segment": seg.name if seg else "",
        "segment_hazards": data["hazards"],
        "window_m": config.APPROACH_WINDOW_M,
        "paired_hazards_50m": len(mean_diffs),
        "mean_speed_50m_difference_kmh": mean(mean_diffs) if mean_diffs else None,
        "mean_speed_50m_ci95_low": ci_mean[0] if ci_mean else None,
        "mean_speed_50m_ci95_high": ci_mean[1] if ci_mean else None,
        "min_speed_50m_difference_kmh": mean(min_diffs) if min_diffs else None,
        "min_speed_50m_ci95_low": ci_min[0] if ci_min else None,
        "min_speed_50m_ci95_high": ci_min[1] if ci_min else None,
        "hard_jolts_per_hazard_ride": per_hazard("ride"),
        "hard_jolts_per_hazard_control": per_hazard("ride_control"),
        "hard_jolt_peak": config.HARD_JOLT_PEAK,
        "warnings_played": played,
        "heard": heard,
        "heard_rate": ratio(heard, played),
        "paired_hazards": len(diffs),
        "sessions": len(sessions),
        "mean_difference_kmh": mean(diffs) if diffs else None,
        "ci95_low": ci[0] if ci else None,
        "ci95_high": ci[1] if ci else None,
        "bootstrap_n": config.BOOTSTRAP_N,
        "seed": config.BOOTSTRAP_SEED,
    }
