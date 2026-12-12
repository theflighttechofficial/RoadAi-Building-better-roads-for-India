"""Phone-side clean passes (warn.CleanPasser) agree with the server rule (hazards.passes_cleanly).

Both run on tests/fixtures/cleanpass_cases.json; web/tests.html runs the JS mirror on the same
file. Also checks that the rebuild counts clean passes reported by Rider-level phones.
"""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest
from sqlmodel import Session

from bumpahead import store
from bumpahead.db import BumpEvent, CleanPass, Hazard, init_db
from bumpahead.hazards import _Draft, passes_cleanly, rebuild
from bumpahead.warn import clean_passes

FIX = json.loads((Path(__file__).parent / "fixtures" / "cleanpass_cases.json").read_text())
CASES = {c["name"]: c for c in FIX["cases"]}


@pytest.mark.parametrize("name", list(CASES))
def test_phone_rule_matches_fixture(name):
    c = CASES[name]
    got = clean_passes(c["fixes"], c["bumps"], c["hazards"], FIX["params"])
    assert got == c["expected"]
    assert sorted(g["hazard_id"] for g in got) == c["expected_ids"]


@pytest.mark.parametrize("name", [n for n, c in CASES.items()
                                  if all(h["status"] != "retired" for h in c["hazards"])])
def test_server_rule_matches_fixture(name):
    c = CASES[name]
    track = [SimpleNamespace(**f) for f in c["fixes"]]
    bumps = [SimpleNamespace(**b) for b in c["bumps"]]
    ids = sorted(h["id"] for h in c["hazards"] if passes_cleanly(
        _Draft(events=[], lat=h["lat"], lon=h["lon"], heading=h["heading_deg"]), track, bumps))
    assert ids == c["expected_ids"]


def _sess(db, sid, consent="rider", device="dev-1"):
    store.upsert_session(db, {"id": sid, "device_id": device, "mode": "ride",
                              "started_at": 1767300000.0, "consent": consent})


def test_rebuild_counts_phone_clean_passes(tmp_path):
    engine = init_db(tmp_path / "t.db")
    with Session(engine) as db:
        for i in (1, 2):  # two rides hit the same pothole: confirmed
            _sess(db, f"hit-session-{i}", consent="trial")
            db.add(BumpEvent(session_id=f"hit-session-{i}", t=1767300000.0 + i, lat=13.0827,
                             lon=80.2707, heading_deg=0.0, speed_mps=11.0, peak=14.0, p2p=20.0,
                             duration_ms=80.0))
        db.commit()
        assert rebuild(db)["confirmed"] == 1
        # Seven Rider-level phones pass it without a jolt: no tracks, only CleanPass rows.
        # confidence = (2 + 1) / (2 + 7 + 2) = 0.27 < RETIRE_MAX_CONF.
        for i in range(7):
            sid = f"rider-session-{i}"
            _sess(db, sid)
            store.add_rows(db, sid, "clean_passes", [{
                "t": 1767400000.0 + i, "hazard_id": 999, "lat": 13.08271, "lon": 80.27071,
                "heading_deg": 2.0, "speed_mps": 11.0}])
        counts = rebuild(db)
        h = db.get(Hazard, 1)
        assert h.passes_clean == 7 and counts["retired"] == 1


def test_rider_session_cannot_upload_track(tmp_path):
    engine = init_db(tmp_path / "t.db")
    with Session(engine) as db:
        _sess(db, "rider-only-1")
        with pytest.raises(store.ConsentError):
            store.add_rows(db, "rider-only-1", "track", [{"t": 1767300001.0, "lat": 13.0,
                                                          "lon": 80.0}])
        store.add_rows(db, "rider-only-1", "clean_passes", [{
            "t": 1767300002.0, "hazard_id": 1, "lat": 13.0, "lon": 80.0}])
        assert len(db.exec(CleanPass.__table__.select()).all()) == 1
