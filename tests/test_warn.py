"""Warning logic: shared cases with web/js/warner.js, plus the distance table."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from bumpahead.warn import clip_names, default_params, replay, warn_distance

DATA = json.loads((Path(__file__).parent / "fixtures" / "warn_cases.json").read_text("utf-8"))
CASES = {c["name"]: c for c in DATA["cases"]}


def test_fixture_params_match_config():
    """Regenerate fixtures (scripts/make_fixtures.py) whenever warning constants change."""
    assert DATA["params"] == default_params()


@pytest.mark.parametrize(("kmh", "expected_m"), [(20, 40.0), (30, 40.0), (40, 47.25),
                                                 (50, 63.0), (60, 81.3)])
def test_warning_distance_table(kmh, expected_m):
    # 20-30 km/h hit the 40 m floor; above that reaction + braking + 10 m GPS buffer.
    assert warn_distance(kmh / 3.6) == pytest.approx(expected_m, abs=0.1)


def test_lead_time_at_40_kmh_about_4_seconds():
    v = 40 / 3.6
    assert warn_distance(v) / v == pytest.approx(4.25, abs=0.05)


@pytest.mark.parametrize("name", list(CASES))
def test_case_count_matches_design(name):
    c = CASES[name]
    assert len(replay(c["fixes"], c["hazards"], c["lang"])) == c["expect_count"], c["description"]


@pytest.mark.parametrize("name", list(CASES))
def test_case_matches_golden(name):
    c = CASES[name]
    got = replay(c["fixes"], c["hazards"], c["lang"])
    for g, e in zip(got, c["expected"], strict=True):
        for k, v in e.items():
            if isinstance(v, float):
                assert g[k] == pytest.approx(v, abs=1e-9), k
            else:
                assert g[k] == v, k


def test_warning_fires_within_warning_distance():
    (w,) = replay(CASES["straight_approach_40"]["fixes"], CASES["straight_approach_40"]["hazards"])
    assert w["distance_m"] <= w["d_warn"]
    assert w["distance_m"] > w["d_warn"] - 40 / 3.6  # first fix inside the zone (1 Hz GPS)


def test_sides():
    assert CASES["right_side"]["expected"][0]["side"] == "right"
    assert CASES["left_side"]["expected"][0]["side"] == "left"
    assert CASES["east_heading_right_side"]["expected"][0]["side"] == "right"
    assert CASES["poor_gps_no_side"]["expected"][0]["side"] is None


def test_clip_fallbacks():
    assert clip_names("ta", None, "left") == ["ta_pothole_left", "ta_pothole"]
    assert clip_names("en", "crack", None) == ["en_rough"]


def test_every_clip_the_warner_can_ask_for_exists():
    audio = Path(__file__).parent.parent / "web" / "audio"
    for lang in ("en", "ta"):
        for label in (None, "pothole", "speed_breaker", "crack"):
            for side in (None, "left", "centre", "right"):
                for name in clip_names(lang, label, side):
                    assert (audio / f"{name}.mp3").is_file(), name
