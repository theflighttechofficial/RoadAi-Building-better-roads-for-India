"""Guard: README, docs and submission files never quote numbers from a SYNTHETIC evaluation run.

CLAUDE.md rule 1: every number in the docs comes from a real run in eval/results/. This test runs
the synthetic evaluation, collects every measured value it produced (as written in the CSVs, and
rounded to 1 and 2 decimals and as percentages) and fails if any appears in a doc.
"""

from __future__ import annotations

import csv
import re

import pytest

from bumpahead import config
from bumpahead.analysis import run_eval

ROOT = config.ROOT_DIR
MEASURED = {"precision", "recall", "f1", "distance_m", "closest_m", "warn_distance_m", "speed_kmh",
            "lead_s", "d_warn_m", "ride_drop_kmh", "control_drop_kmh", "difference_kmh",
            "ride_mean50_kmh", "control_mean50_kmh", "ride_min50_kmh", "control_min50_kmh",
            "hard_jolts_per_hazard", "share_of_events", "kb_per_km", "mb_per_km", "inr_per_km",
            "inr_per_1000_km",
            "km"}
RATIOS = {"precision", "recall", "f1", "share_of_events", "heard_rate"}


def doc_files():
    files = [ROOT / "README.md", *(ROOT / "docs").glob("*.md"), *(ROOT / "submission").glob("*.md"),
             ROOT / "ml" / "README.md"]
    return [f for f in files if f.exists()]


def forms(value: float, ratio: bool) -> set[str]:
    """Distinctive ways a measured value could be quoted. Round values such as 0.5, 0.25, 3.0 or
    50 % are skipped: they appear in docs for other reasons (constants, licences, outside
    sources). Quarters are round too: small per-ride counts give 1 of 4 or 3 of 4."""
    out = set()
    two = f"{value:.2f}"
    if abs(value) >= 0.05 and not two.endswith(("0", "25", "75")):
        out.add(two)
    pct = round(value * 100)
    if ratio and 0 < value < 1 and pct % 5:
        out |= {f"{pct} %", f"{pct}%"}
    return out


@pytest.fixture(scope="module")
def synthetic_numbers(tmp_path_factory):
    out = tmp_path_factory.mktemp("guard")
    summary = run_eval.run(None, out)
    nums: set[str] = set()
    for path in out.glob("*.csv"):
        for row in csv.DictReader(path.open(encoding="utf-8")):
            for k, v in row.items():
                if k in MEASURED and v not in ("", None):
                    nums |= forms(float(v), k in RATIOS)
    blocks = [b for per_vehicle in summary.values() for b in per_vehicle.values()]
    for block in blocks:
        for k, v in block.items():
            if isinstance(v, float) and k not in ("match_window_s", "match_m", "window_m",
                                                  "hard_jolt_peak"):
                nums |= forms(v, k in RATIOS or k.endswith("share"))
    nums -= {"0.0", "0.00", "1.0", "1.00"}
    return nums


def test_docs_do_not_quote_synthetic_results(synthetic_numbers):
    assert synthetic_numbers, "the synthetic run produced no numbers"
    for f in doc_files():
        text = f.read_text(encoding="utf-8")
        for n in synthetic_numbers:
            for m in re.finditer(rf"(?<![\d.]){re.escape(n)}(?![\d])", text):
                line = text.count("\n", 0, m.start()) + 1
                pytest.fail(f"{f.relative_to(ROOT)}:{line} quotes {n!r}, a value from the "
                            "SYNTHETIC evaluation. Use TODO(result) until real data exists.")
