# Decisions

Why each choice was made. Add an entry when you change the stack in PLAN.md Section 4 or add
anything outside the plan.

## D1 — Session ids are made on the phone (2026-12-11)

Riders often lose network. The phone makes a UUID for each session when the ride starts, so it can
record and queue data before the server has seen the session. `POST /api/sessions` is idempotent: sending
the same id twice does not create a second session.

## D0 — BumpAhead lives in the Road-AI repository (2026-12-11)

BumpAhead replaces Road-AI in the same repository and folder. The Road-AI source files are removed from
the working tree; they remain in git history (commit `97e657f`). Road-AI weights are kept locally in
`ml/weights/baselines/` for the E2 baseline comparison, and old videos in `data/raw/roadai_videos/`.

## D2 — `bumpahead demo` does the demo work, `make demo` calls it (2026-12-11)

The owner develops on Windows, where `make` is not installed by default. All demo steps (init DB, import
sample, rebuild, serve) live in the `bumpahead demo` command. The Makefile and Docker only call it. This keeps
one code path for Linux, macOS, Windows and Docker.

## D3 — Python 3.12 on the dev machine, 3.11 in Docker (2026-12-11)

PLAN.md fixes Python 3.11. The owner's machine has 3.12. The package requires `>=3.11` and the Docker
image uses 3.11, so both versions are covered.

## D4 — Model classes are named `RideSession` and `WarningLog` (2026-12-11)

`Session` clashes with the SQLModel database session, and `Warning` with the Python built-in. The
database tables keep the plan's names (`session`, `warning`).

## D5 — Collect mode also uploads raw accelerometer data (2026-12-11)

PLAN 6.1 step 7 calibrates `A_MIN` and `K_MAD` on Ride 1. Calibration needs to re-run the detector
with other thresholds, so it needs the raw signal, not only the events. In `collect` mode the phone
uploads raw samples `[t, ax, ay, az]` (rounded to 4 decimals, about 6 MB per hour) to
`POST /api/sessions/{id}/motion`. They are stored as CSV files under `data/media/`, not in the
database. `ride` and `ride_control` modes do not send raw motion.

## D6 — The 200 m privacy trim runs on the server at session finish (2026-12-11)

PLAN 6.1 says to trim track points within 200 m of the start and end before upload. The phone
uploads every 30 s and does not know where the ride ends until it ends, so it cannot trim the end
before uploading. The server trims both ends when the session finishes (`store.trim_privacy`).
Points near the start and end are therefore held on the server for the length of one ride. Bump
events are not trimmed: they are hazard positions, not a path. A session that never finishes is
trimmed by the next `bumpahead rebuild` (6 hours after its last track point).

## D7 — Hazard ids are reused across rebuilds (2026-12-11)

Rebuild recomputes hazards from scratch (PLAN 6.3). Fresh ids each time would break map links,
phone caches and warning logs that point at a hazard. A new hazard takes the id of the nearest old
hazard within `CLUSTER_EPS_M` that was hit going the same way. Otherwise it gets a new id.

## D8 — Hazards with conflicting evidence stay "candidate" (2026-12-11)

PLAN 6.3 defines candidate as sessions_hit = 1. A hazard with 2+ rides but confidence below 0.5
(for example 2 hits and 3 clean passes) is neither confirmed nor retired. BumpAhead shows it as
`candidate` (greyed on the map, no warnings) until more rides settle it.

## D9 — Voice clips from gTTS, Tamil to be checked (2026-12-11)

Clips are generated once by `scripts/make_voice.py` and committed, so the phone never needs a Tamil
system voice or network to speak. The Tamil phrases were written without a native-speaker check.
The owner should listen to every `ta_*.mp3` and re-record any that sound wrong.
`web/audio/PHRASES.txt` lists the text of each clip.

## D10 — Synthetic demo data until a real sample exists (2026-12-11)

`make demo` must work on a fresh clone before Ride 1 happens. `bumpahead seed-demo` creates eight
made-up rides on the real shape of Sardar Patel Road (from OpenStreetMap). They are marked
`app_version = "synthetic-demo"`, and the map and replay pages show a SYNTHETIC notice when they are
present. No number from synthetic data may appear in results, the idea document, the deck or the
video. Once `data/sample/` holds real rides, `bumpahead demo` loads those instead.
