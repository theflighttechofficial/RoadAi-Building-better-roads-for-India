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

## D11 — Old Road-AI files archived outside the repo (2026-12-12)

All Road-AI paths were moved to `../roadai_archive/` (outside the repository). Only the old `venv/`
was deleted. Inventory at the time of the move:

| Path | Size | Tracked by git | Now |
|---|---|---|---|
| 50 old root files (`*.py`, `*.db`, `*.html`, `images/`, `yolov8`, `Docker_compose.yml`, `Requirements.txt`) | about 4 MB | yes (commit `97e657f`) | `../roadai_archive/tracked/` |
| `road_damage_ai/` (older nested copy with its own venv and datasets) | 1.3 GB | no | `../roadai_archive/road_damage_ai/` |
| `output/` (generated PDFs, Excel, maps) | 126 MB | no | `../roadai_archive/output/` |
| `runs/` (old Ultralytics runs) | 15 MB | no | `../roadai_archive/runs/` |
| `datasets/` (Ultralytics coco128 sample only) | 7.2 MB | no | `../roadai_archive/datasets/` |
| `active_learning_queue/`, `__pycache__/`, `analysis.log`, `pipeline.log`, `yolov8n.pt` | < 7 MB | no | `../roadai_archive/` |
| `venv/` (old Road-AI virtual environment) | 1.5 GB | no | deleted |

**No RDD2022 data was found.** `datasets/` held only Ultralytics' coco128 sample. Part 4 must download
RDD2022 India.

**Baseline weights: what each file really is** (read from the metadata stored inside each checkpoint):

| File | Classes | Trained from | Decision |
|---|---|---|---|
| `roadai_may2026_best.pt` | longitudinal crack, transverse crack, alligator crack, other corruption, Pothole | `yolov8n.pt`, 25 epochs, imgsz 640, batch 16, data `/content/india_dataset/india.yaml` (Colab), Ultralytics 8.4.54, 26 May 2026 | **Kept** as the "previous baseline" for E2 |
| `roadai_feb2026_best.pt` | the 80 COCO classes | Stock Ultralytics YOLOv8s COCO weights (dated 2022-12-30) | Not a road model. Archived |
| `roadai_feb2026_run_best.pt` | the 80 COCO classes | `yolov8n.pt` on coco128 for 1 epoch (a test run) | Not a road model. Archived |
| `yolov8s_rdd.pt` | Longitudinal Crack, Transverse Crack, Alligator Crack, Potholes | Third-party YOLOv8s trained on "RDD Japan+India filtered", 100 epochs, dated 2023-10-31 | Source cannot be traced, so it cannot be credited. Archived (`../roadai_archive/weights/`) |

The old `runs/detect/runs/road_damage/args.yaml` shows Road-AI also trained `yolov8n.pt` for 50 epochs
on a Roboflow Universe dataset, but those weights were not in the folder.

## D12 — Hardening choices (2026-12-12)

- Upload batches are wrapped as `{batch_id, items}`. The phone makes the UUID when it queues the
  batch, so a retry after a lost response is ignored by the server (`upload_batch` table).
- Error bodies are always `{"error": {"code", "message"}}` for `/api/` paths.
- CORS is off unless `BUMPAHEAD_CORS` lists origins. The app and API share one origin.
- Video chunks are capped at `BUMPAHEAD_VIDEO_CHUNK_MAX_MB` (default 50 MB).
- The service worker serves the app shell cache-first and `/api/` network-first. A new version is
  offered with an "Update available" toast, which is held back while a ride is running.
- `bumpahead calibrate` only writes a CSV. Changing `A_MIN` or `K_MAD` stays a human decision.

## D13 — Design system (2026-12-12)

- Road-signage look: asphalt `#14161A`, warning-sign amber `#F2A900`. Red appears only at danger
  level 5; green only for retired hazards.
- Five danger levels with equal 20-point bands (`DANGER_BANDS` in `config.py`). Colours come from the
  Okabe-Ito colour-blind-safe set. Every colour is shown with its number and label.
- Fonts: Atkinson Hyperlegible (designed for low-vision readers) and Noto Sans Tamil, both OFL, vendored.
- The ride and home pages are always dark. The map and replay pages follow the system theme.
- No chart library: the Compare chart is ~60 lines of canvas code.

## D14 — Synthetic A/B rides in the demo data (2026-12-12)

The demo seed now has one `ride_control` ride and one `ride` ride over the same potholes. The warned
ride is **programmed** to slow from 60 m before each pothole to 60 % of its speed (`SLOW_*` in
`bumpahead/demo.py`). This exists only so the Compare chart and E5 have data to run on. It says
nothing about real riders, it is watermarked SYNTHETIC everywhere, and no doc may quote it.

## D15 — Strategy C: rider-sourced hazard layer (2026-12-12)

From `docs/ADDENDUM_C.md`. The product does not change shape: it is still a phone-sensor warning
system. What changed is how it is packaged and a few small additions.

- **Wording.** Every doc says "designed to feed" GCC complaints, Namma Salai, navigation alerts and
  the IIT Madras dashboard. No integration exists and no doc says one does.
- **Consent levels.** `rider` is the API default and uploads only events, markers, warnings and
  clean passes. `trial` is opt-in and also uploads the GPS track, motion and video. The server
  answers 403 when a rider-level session sends trial-only data. Collect mode needs `trial`.
  Store-level callers (CLI import, tests) that give no level get `trial`, because imported files
  are the owner's own recordings. Old databases are migrated with `trial` for existing sessions,
  since every one of them was recorded with the full upload.
- **Clean passes on the phone.** Without a track, the server cannot see clean passes, so the phone
  reports them. `CleanPasser` in `bumpahead/warn.py` and `web/js/warner.js` is a third mirror pair
  and shares `tests/fixtures/cleanpass_cases.json`. Both use the same `segment_crosses` rule as
  `hazards.passes_cleanly`, so a pass counts the same whichever side sees it.
- **Purge.** `bumpahead purge --older-than 30` turns track-derived clean passes into `CleanPass`
  rows before deleting tracks, motion and video, so retiring hazards keeps working after purge.
- **Hazard type.** Majority of pillion markers within 15 m; else the camera label; else pothole.
- **"Send to the city".** WhatsApp and X links open with no number or handle unless the owner fills
  `CITY_WHATSAPP` and `CITY_X_HANDLE` in `config.py` after checking them. Nothing is sent by the app.
- **Crash cross-check.** Only from a CSV the owner imports with `bumpahead import-crashes`. The
  repo ships no crash points; tests make their own.
- **Ward grouping.** Uses a ward boundary GeoJSON if the owner adds one (needs the optional
  `shapely` extra); otherwise a 1 km grid. The report says which one it used.
- **Eval data check.** `has_real_rides` now counts a non-synthetic session only if it holds bumps,
  track points, markers or clean passes. The empty 12-second phone test session in
  `data/bumpahead.db` no longer switches the eval to "real" with nothing in it.

## D16 — No own rides; camera model trained on public data only (2026-12-16)

The owner cannot ride or record video before the deadline. So:

- **Camera model.** Trained only on public data: RDD2022 India (CC BY-SA 4.0), 2 classes
  (pothole = D40; crack = D00 + D10 + D20). Two runs with the same settings: YOLO11n (R1) and
  YOLO26n (R2), both Ultralytics, AGPL-3.0. `ml/train.py --model` picks the base model; weights go
  to `ml/weights/bumpahead_<model>.pt` and each run adds a row to `ml/runs_index.csv`. The model
  that scores best on validation becomes the `verify` default.
- **Split.** Train/val is now 85/15 in contiguous blocks of 50 sorted file names, not per image,
  because neighbouring RDD frames come from one drive and look alike.
- **Augmentation.** `hsv_v` 0.5 (night and glare), `degrees` 5 (handlebar tilt), no vertical flips,
  mosaic off for the last 10 epochs. 100 epochs, patience 25.
- **No Chennai fine-tune (R3).** There is no Chennai footage, so there is no `chennai_*` test set
  either. E2 reports RDD2022 India validation only, and says the images are car-windshield views,
  not handlebar views.
- **Motion results.** E1, E3, E4 and E5 need real rides. They stay `TODO(result)` or "not tested";
  synthetic demo data stays watermarked and is never quoted (D10, D14).

## D17 — Public test sets for the motorbike view, night and rain (2026-12-16)

D16 left the camera model with car-windshield data only. Two public sets close the biggest gaps.

- **RDD2022 China_MotorBike** (same release and licence as RDD2022 India, CC BY-SA 4.0): camera on
  a motorbike, the closest public match to a handlebar view. 70 % joins training, 30 % is held out
  as a test set (`rdd_cmb_val`). Its "Repair" (patched tar) boxes are dropped, so those images
  teach the model that a patch is not a pothole.
- **MWPD v2** (Mendeley Data, CC BY 4.0): night and rain **test only**. Web photos, some with
  stock-photo watermarks, so no MWPD image is ever committed, shown in the deck or video, or put
  in the failure gallery. MWPD has no condition tags; Claude tagged night (22 images) and rain
  (37) from thumbnails and rechecked them at full size, marked in the `tag_source` column, for
  the owner to check.
- **Validation for training** is RDD2022 India val only. Thresholds are chosen on it. The
  motorbike test set and MWPD are never seen before the final scoring.
- **Thresholds:** per class, the lowest confidence with precision of at least 0.8 on validation
  (`ml/operating_point.py`). `bumpahead verify` applies them from `eval/results/e2_thresholds.json`.
- **Model choice:** the trained model with the higher pothole mAP50 on the motorbike test set
  becomes `ml/weights/bumpahead_camera.pt` (`ml/select_model.py`), the new `verify` default.
  Superseded by D18: the choice is now made on India val, never on a test set.
- **One command:** `ml/pipeline.py` runs checks, data preparation, both trainings, evaluation,
  thresholds, model choice, ONNX export with CPU timing, and a generated summary.

## D18 — Near-duplicate leakage in the camera test sets; model picked on India val (2026-12-18)

**Check.** `ml/leakage_check.py` computes a 64-bit perceptual hash (pHash, the imagehash method)
for every train and held-out image and counts held-out images with a train image at Hamming
distance 6 or less. Results in `eval/results/e2_leakage.csv` and every pair in
`e2_leakage_pairs.csv`:

- RDD2022 China_MotorBike: 188 of 600 held-out images (31.3 %) have a near-duplicate in train.
  Pairs checked by eye are the same scene, often the next frame. RDD2022 file numbers are not in
  driving order, so the 50-name blocks of D17 did not keep sequences apart.
- RDD2022 India val: 94 of 1,200 (7.8 %). Pairs at distance 4 are the same scene; some at
  distance 6 are different scenes, so 7.8 % is an upper bound.

Both are over the 2 % limit set for this check.

**Decision.** No re-split and no retraining before the 19 Dec deadline: a sequence-aware
re-split (hash chaining) needs both models retrained, about 3.5 hours of GPU time, and the
owner's time goes to the car ride and the video. Instead:

1. The China_MotorBike held-out result (pothole mAP50 0.905, N = 88 boxes) is labelled
   everywhere as an *optimistic upper bound, sequence leakage possible*. The 60 of 88 found at the
   operating point carries the same label.
2. The headline camera number is RDD2022 India val, pothole mAP50 0.434 (N = 498 boxes).
3. A "clean" subset of each held-out split keeps only images with no train image within Hamming
   distance 10, a margin over 6: China_MotorBike 284 images (46 pothole boxes), India 674 images
   (214 pothole boxes). `ml/evaluate.py` scores them as `rdd_cmb_clean` and `rdd_india_clean`.
   Removing near-duplicates may also remove hard cases, so the clean number is not a lower
   bound either; it is a second view.
4. **Model choice moves to a validation split.** `ml/select_model.py` now picks on pothole mAP50
   on RDD2022 India val only, not on a test set. YOLO26n is kept: 0.434 vs 0.409 for YOLO11n. On
   the motorbike set the two tie (0.9052 vs 0.9048). On the clean India subset YOLO11n is slightly
   ahead (0.361 vs 0.353), so the pick is close; both models are kept in `ml/weights/`.

**If time allows after submission:** re-split China_MotorBike and India by hash chains
(union-find over pairs within distance 10), retrain both models, and replace the upper bound.

## D19 — Ride 1 has no track; thresholds frozen until Ride 2; Ride 2 protocol (2026-12-18)

**Ride 1 had no track.** Ride 1 (17 Dec) was recorded at the Rider privacy level by mistake. It
holds jolts, marker taps and warnings, but no GPS track and no raw motion. E1, data cost and the
trial summary are reported from it. E3, E4, E5 and replay are not possible for it, and
`docs/evaluation.md` says so.

**Thresholds frozen.** The bump thresholds in `bumpahead/config.py` stay as they are until Ride 2.
Ride 1 has no raw motion, so a new threshold could not be re-scored on it; changing them now
would be a guess, and Ride 2 would no longer test the setting that Ride 1 measured.

**Field-trial preselected.** The consent screen now preselects Field-trial
(`CONSENT_DEFAULT = "trial"`, consent text version 2, so every phone is asked again). The rider
still reads both levels and taps Continue. A public release sets it back to "rider".
`docs/privacy.md` says so.

**Vehicle has no default.** The ride cannot start until the vehicle is picked (the phone
remembers the last one). A car ride stored as a two-wheeler would mix into the two-wheeler
results.

**Ride 2 protocol** (`docs/ride-day.md`):

1. Confirmation run: the full route in Collect mode, then `bumpahead rebuild`, which prints the
   number of confirmed hazards.
2. A/B run: a 1-2 km segment with at least 4 confirmed hazards, stored with
   `bumpahead segment --name ... --from-lat ... --from-lon ... --to-lat ... --to-lon ...`.
   Alternate Ride and Control runs, 3 of each. The passenger taps HEARD.
3. E5 scores only the confirmed hazards inside the newest stored segment (within
   `AB_SEGMENT_HALF_WIDTH_M` = 50 m of the line between its ends). With no segment, it scores all
   confirmed hazards, as before.

## D20 — Ride 2 confirmation run on a new route; thresholds kept; no sample cut yet (2026-12-19)

**What was ridden.** Ride 2 (19 Dec) was one `collect` run at the Field-trial level: 4.532 km, after
dark, dry, pillion marking. It has the GPS track and the raw motion. It took a different route
from Ride 1: only 1 of its 79 jolts is within 15 m of a Ride 1 jolt. So no hazard was hit by two
rides, and there are 0 confirmed hazards.

**What that means for the evaluation.** E1, the Field-trial data cost and the trial summary now
include Ride 2. E3 (empty field log), E4 (nothing confirmed to warn about) and E5 (no A/B runs,
no segment) stay open; D21 marks them "not tested". No numbers were simulated to fill them.

**E1 split per ride.** `e1_by_type.csv` now has one block of rows per ride plus an `ALL` block
(column `session_id`). Before, it held only the totals, so Ride 1's own per-type recall would have
disappeared from the results once Ride 2 was added.

**Thresholds kept.** `bumpahead calibrate` on Ride 2 finds a better F1 at `A_MIN` 3.0, `K_MAD`
10.0 than at the current 4.0 and 6.0 (calibration CSV in `eval/results/`). The thresholds stay as
they are:
- the gain rests on one ride of 78 taps;
- once tuned on Ride 2, E1 must be reported on other rides (PLAN 6.1), and there are none yet;
- the owner decides on a threshold change (the calibrate command never edits `config.py`).

**No real sample yet.** `scripts/make_sample.py` replaces the synthetic demo with real rides. With
one tracked ride and no confirmed hazards, the demo would show only candidate hazards and replay
would play no warnings. The sample is cut after a second ride over the Ride 2 route.

**Next ride.** Ride the Ride 2 route again in `collect` mode, then `bumpahead rebuild`, then follow
the Ride 2 protocol from step (b) (D19).

## D21 — No more rides: close the evaluation as it stands (2026-12-19)

**Situation.** The owner cannot ride again and has no other riders. The owner asked Claude to
finish everything else and to choose where a choice was needed.

**Results.** E3, E4 and E5 are reported as **not tested**, with the reason, everywhere
(README, `docs/evaluation.md`, idea, deck, video script). The `TODO(result)` markers are gone;
nothing was simulated or estimated to replace them. E5 is no longer called the headline result:
the headline is E1 by type (14 of 20 potholes, 48 of 59 speed breakers), and E5 becomes the first
measurement of a pilot. The E5 code stays, tested on synthetic data.

**Thresholds.** `A_MIN` 4.0 and `K_MAD` 6.0 stay (D20). No ride is left to test a new setting on.

**Sample.** `data/sample/` stays empty and the demo stays SYNTHETIC and watermarked (D20). A sample
from one ride with no confirmed hazards would play no warnings in replay.

**Evidence.** Claude opened every source again on 19 Dec 2026. 13 of 17 rows were found in the
source and are now `verified: yes`; the column says how each was checked. Changes: E5 is a plan
("planned an AI survey of 408 km"), not a finished survey; E8 gives the month only; E10 drops "press
reported 14 Nov"; E11 now quotes the regulation, whose proviso mentions fixing the device on the
dashboard (this was cut on 17 Dec and is now confirmed), and drops the unconfirmed notification
number; E12 keeps Apple's "might degrade" for stabilised cameras. E3, E4, E13 and E15 stay `no`
(blocked or not found) and are not used in the pitch.

**Feed licence.** CC BY 4.0, the value the docs suggested: anyone, including the city and navigation
apps, may reuse the feed with credit. The feed holds hazard points from riders' jolts, not
OpenStreetMap data, so ODbL does not apply.

**City contact and wards.** The GCC WhatsApp number and X handle stay empty: they could not be
checked on an official GCC page, and "Send to the city" works through the share sheet without
them. No ward boundary file is added; the fix-first list stays on the 1 km grid.

**Costs.** The mount price paid in testing was not recorded, so no price is given. Pilot costs say
"quote needed" instead of a guess (CLAUDE.md rule 5: no cost estimation).

**Video.** The script no longer needs riding footage. It uses screen recordings (phone standing
still, real-data map, demo replay with the SYNTHETIC banner) and text cards.

**Still open (owner only).** Team names; Drive links for the video, deck and idea; recording the
video; a native Tamil review (`TODO(ta-review)` in `web/js/i18n.js`).
