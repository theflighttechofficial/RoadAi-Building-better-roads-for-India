"""Bump detector: synthetic-signal cases shared with web/js/bumpdetector.js."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from bumpahead.bumps import GpsFix, default_params, detect

FIXTURE = Path(__file__).parent / "fixtures" / "bumps_cases.json"
DATA = json.loads(FIXTURE.read_text(encoding="utf-8"))
CASES = {c["name"]: c for c in DATA["cases"]}


def _run(case):
    return detect([tuple(r) for r in case["motion"]], [GpsFix(**g) for g in case["gps"]])


def test_fixture_params_match_config():
    """Regenerate fixtures (scripts/make_fixtures.py) whenever detector constants change."""
    assert DATA["params"] == default_params()


@pytest.mark.parametrize("name", list(CASES))
def test_event_count_matches_design(name):
    case = CASES[name]
    assert len(_run(case)) == case["expect_count"], case["description"]


@pytest.mark.parametrize("name", list(CASES))
def test_matches_golden_output(name):
    case = CASES[name]
    got = _run(case)
    assert len(got) == len(case["expected"])
    for g, e in zip(got, case["expected"], strict=True):
        for k, v in e.items():
            if v is None:
                assert g[k] is None
            else:
                assert g[k] == pytest.approx(v, abs=1e-9), k


def test_single_jolt_event_is_near_jolt_time_and_tagged_with_gps():
    case = CASES["single_jolt"]
    (ev,) = _run(case)
    t0 = case["motion"][0][0]
    assert 5.0 <= ev["t"] - t0 <= 5.1
    assert ev["peak"] > 4.0
    assert ev["lat"] > case["gps"][0]["lat"]  # moved north
    assert ev["speed_mps"] == pytest.approx(30 / 3.6, abs=0.01)


def test_no_gps_means_no_events():
    case = CASES["single_jolt"]
    assert detect([tuple(r) for r in case["motion"]], []) == []
