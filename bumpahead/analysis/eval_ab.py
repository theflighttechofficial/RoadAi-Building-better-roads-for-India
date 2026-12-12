"""E5: do warned riders slow down more than unwarned riders at the same hazards?

For each ride past a confirmed hazard, speed drop = mean speed 100-150 m before the hazard minus
mean speed over the last 30 m. Per hazard, average the drop over "ride" sessions (warnings
played) and over "ride_control" sessions (warnings logged, not played). The effect is the mean
of the paired per-hazard differences (ride minus control), with a fixed-seed bootstrap 95 % CI.
"""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from statistics import mean
from typing import Any

from sqlmodel import Session

from bumpahead import config
from bumpahead.analysis.approach import collect, profile
from bumpahead.analysis.common import bootstrap_ci, new_figure, write_csv

COLUMNS = [
    "hazard_id",
    "data_source",
    "ride_sessions",
    "control_sessions",
    "ride_drop_kmh",
    "control_drop_kmh",
    "difference_kmh",
]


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


def run(db: Session, out_dir: Path, source: str) -> dict[str, Any]:
    """Write e5_ab.csv and e5_approach.png. Returns the summary (effect, CI, N)."""
    data = collect(db)
    ride, ctrl = drops(data["points"]["ride"]), drops(data["points"]["ride_control"])
    rows, diffs = [], []
    for hid in sorted(ride.keys() | ctrl.keys()):
        r, c = ride.get(hid, []), ctrl.get(hid, [])
        diff = mean(r) - mean(c) if r and c else None
        if diff is not None:
            diffs.append(diff)
        rows.append(
            {
                "hazard_id": hid,
                "data_source": source,
                "ride_sessions": len(r),
                "control_sessions": len(c),
                "ride_drop_kmh": mean(r) if r else None,
                "control_drop_kmh": mean(c) if c else None,
                "difference_kmh": diff,
            }
        )
    write_csv(out_dir / "e5_ab.csv", COLUMNS, rows)
    ci = bootstrap_ci(diffs)
    prof = profile(db)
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
    return {
        "data_source": source,
        "paired_hazards": len(diffs),
        "sessions": len(sessions),
        "mean_difference_kmh": mean(diffs) if diffs else None,
        "ci95_low": ci[0] if ci else None,
        "ci95_high": ci[1] if ci else None,
        "bootstrap_n": config.BOOTSTRAP_N,
        "seed": config.BOOTSTRAP_SEED,
    }
