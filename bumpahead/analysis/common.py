"""Helpers shared by the evaluation scripts: CSV output, data source tags, charts, bootstrap."""

from __future__ import annotations

import csv
import random
import statistics
from collections.abc import Iterable, Sequence
from pathlib import Path
from typing import Any

from sqlmodel import Session, select

from bumpahead import config
from bumpahead.db import RideSession


def write_csv(path: Path, columns: Sequence[str], rows: Iterable[dict[str, Any]]) -> Path:
    """Write rows with exactly these columns (every eval CSV has a data_source column)."""
    assert "data_source" in columns
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(columns), extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: _fmt(r.get(k)) for k in columns})
    return path


def _fmt(v: Any) -> Any:
    if v is None:
        return ""
    if isinstance(v, float):
        return round(v, 4)
    return v


def source_of(db: Session, session_ids: Iterable[str]) -> str:
    """'real', 'synthetic', 'mixed' or 'none' for a set of sessions."""
    ids = set(session_ids)
    if not ids:
        return "none"
    kinds = {
        "synthetic" if s.app_version == config.SYNTHETIC_APP_VERSION else "real"
        for s in db.exec(select(RideSession)).all()
        if s.id in ids
    }
    return kinds.pop() if len(kinds) == 1 else "mixed"


def ratio(num: int, den: int) -> float | None:
    return num / den if den else None


def median(xs: Sequence[float]) -> float | None:
    return statistics.median(xs) if xs else None


def bootstrap_ci(
    values: Sequence[float],
    n: int = config.BOOTSTRAP_N,
    seed: int = config.BOOTSTRAP_SEED,
    level: float = 0.95,
) -> tuple[float, float] | None:
    """Percentile bootstrap interval of the mean. None with fewer than 2 values."""
    if len(values) < 2:
        return None
    rng = random.Random(seed)
    k = len(values)
    means = sorted(sum(rng.choice(values) for _ in range(k)) / k for _ in range(n))
    lo = means[int((1 - level) / 2 * n)]
    hi = means[min(n - 1, int((1 + level) / 2 * n))]
    return lo, hi


def new_figure(source: str, title: str):
    """A matplotlib figure; synthetic data gets a large SYNTHETIC watermark."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=120)
    ax.set_title(title)
    if source != "real":
        fig.text(
            0.5,
            0.5,
            source.upper(),
            fontsize=64,
            color="#F2A900",
            alpha=0.25,
            ha="center",
            va="center",
            rotation=20,
            weight="bold",
        )
    return fig, ax
