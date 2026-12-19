# BumpAhead — Build Plan for Road Safety Hackathon 2027 (CoERS, IIT Madras)

> This file is the single source of truth for building the project. Claude Code: read all of it
> before writing code, then work milestone by milestone (Section 9). Tick the checkboxes as you go.

- **Owner:** S. Varun Vaibhav (The Flight Tech Labs / `theflighttechofficial`)
- **Hackathon:** Road Safety Hackathon 2027, CoERS + RBG Labs, IIT Madras (submitted via Unstop)
- **Hard deadline:** 20 Dec 2026, 11:59 PM IST. **Internal deadline: 19 Dec 2026, 8:00 PM IST.**
- **Shortlist:** 28 Dec 2026. **Final pitch (online):** first week of Jan 2027. **Felicitation:** 9 Jan 2027, Bhubaneswar.
- **Name:** BumpAhead (renamed from the working name "BumpAhead" on 11 Dec 2026).
- **Lineage:** BumpAhead is a ground-up rebuild that builds on the owner's earlier Road-AI project (2026). Say this
  openly in the README and deck. No old Road-AI code is copied in; the old `best.pt` may be used only as a
  comparison baseline.

---

## 1. Theme and one-line pitch

**Theme 02 — Protecting Two-Wheeler Riders and Pedestrians.** Road users protected: two-wheeler riders
and pillion passengers.

**One line:** BumpAhead turns the phones riders already carry into a pothole early-warning network: phones feel
potholes, the map confirms them across riders, and every rider behind gets a voice warning in Tamil or
English early enough to slow down, while the city gets a fix-first list ranked by danger to riders.

**Why this theme:** a pothole is an inconvenience in a car and a fall on a two-wheeler. Two-wheeler
occupants were 46.2% of road deaths in 2024 (hackathon brief, citing MoRTH). MoRTH's *Road Accidents in
India 2023* reports pothole crashes and deaths separately (reported in secondary sources as 5,840 crashes
and 2,161 deaths in 2023 — **verify against the MoRTH PDF table before quoting**).

---

## 2. How we are scored, and what each part of this plan earns

| Criterion | Weight | What earns it in this plan |
|---|---|---|
| Road safety impact | 25 | Direct path: warning → slower approach → fewer falls. **Measured** with a warnings-on vs warnings-off field test (Section 7, E5). |
| Proof of concept | 20 | Runs from the ZIP with one command; tested on real Chennai roads, day and night; replay mode lets judges hear warnings without riding. |
| Novelty | 10 | Closes the loop to riders (most prior work only reports to cities); self-healing map; direction-aware warnings; measured behaviour change. |
| Technical soundness | 10 | Simple, explainable algorithms with unit tests and documented thresholds. |
| Problem + evidence | 10 | MoRTH figures + our own field log of potholes on a named Chennai route with photos and measurements. |
| Feasibility + pilot | 10 | Phone-only, near-zero cost per rider; named deployers (GCC, delivery fleets); 4-week pilot design. |
| Demo video | 10 | Real road footage + live warning + on/off result, in the 20/70/30 structure. |
| Scalability + cost | 5 | No hardware, no survey vehicle; data volume is kilobytes per km; any city, any road with phones on it. |

Rules that can sink us if broken (from the brief):
1. Credit every dataset, model, library and source.
2. Report accuracy and where it fails (night, rain, rural roads). Never invent or inflate numbers.
3. Everything shown in the video must run from the repository.
4. Show who deploys it and what it takes to run after the pilot.
5. State the theme and the road users protected.
6. Navigation or traffic-flow tools with no safety outcome are out of scope — always frame BumpAhead as a
   **crash-prevention** tool, not a navigation tool.

---

## 3. The idea in detail

### 3.1 Problem (2–3 sentences, for the idea doc)
Potholes and unmarked speed breakers throw two-wheeler riders off balance, especially at night and when
potholes are filled with rainwater and their depth cannot be judged. Riders get no warning, and cities
learn about potholes slowly through complaints, so the same hazard keeps injuring riders for weeks.
Existing reporting apps depend on people stopping to file complaints and give nothing back to the next rider.

### 3.2 Solution
Three roles, one system:

1. **Rider phone (sensing + warning).** A phone in a handlebar mount runs the BumpAhead web app.
   - The motion sensor detects sharp vertical jolts (bump events) and tags them with GPS position,
     speed and heading.
   - When the rider approaches a confirmed hazard, the app plays a short voice warning
     ("Pothole ahead, left side" in Tamil or English) at a distance based on current speed.
   - The screen shows almost nothing. The rider never needs to touch it while moving.
2. **Hazard map (server).** Merges bump events from many riders into hazards, confirms a hazard once
   at least two separate rides hit it, and retires it when riders pass the spot without a jolt (repaired).
   Each hazard gets a danger score for two-wheelers.
3. **City output.** A fix-first list (CSV + printable page) sorted by danger score, with location,
   evidence count, first-seen date and a photo when camera verification ran.

Optional camera verification: a phone camera recording on some rides (e.g. by a pillion, or on fleet
bikes) is run through a YOLO model offline to label hazards (pothole / crack / speed breaker) and attach
a photo. Sensors find hazards; the camera explains them.

### 3.3 Novelty (be honest about prior work)
Phone-accelerometer pothole detection is known (e.g. MIT's Pothole Patrol, 2008; Boston's Street Bump
app). Cite them in the README and deck. BumpAhead's contribution is a clearly better way to use that signal
for **rider safety**:
1. **Closes the loop to the rider:** detections become speed-timed voice warnings for the riders behind,
   not just a complaint to the city.
2. **Self-healing map:** riders passing a hazard spot without a jolt count as evidence it was repaired,
   so stale warnings disappear without anyone reporting the fix.
3. **Direction-aware:** hazards are stored with the heading they were hit at, so a pothole on one
   carriageway of a divided road does not warn riders on the other side.
4. **Danger-to-riders ranking** instead of repair-cost ranking.
5. **Measured behaviour change:** we report the change in approach speed with warnings on vs off,
   from real rides.
6. **Works at night and in rain**, where camera-only systems degrade, because the primary sensor is the
   motion sensor.

### 3.4 Road safety impact and how we measure it
- **Target outcome (long-term):** fewer pothole-related falls and injuries among two-wheeler riders on
  pilot corridors; faster repair of the most dangerous potholes.
- **Leading indicators we can measure now:**
  - Mean and minimum approach speed in the 50 m before a hazard, warnings on vs off.
  - Peak jolt at the hazard, warnings on vs off (a gentler hit means the rider slowed or steered round it).
  - Warning lead time (seconds) at 30, 40 and 50 km/h.
  - False warnings per km.
- **Pilot outcomes (proposed):** hazards found per km, share confirmed by a second rider, days from
  first detection to repair, change in approach speed across the rider pool, self-reported near misses.

### 3.5 Feasibility and cost
- **Rider:** own phone + handlebar mount (a few hundred rupees). No app store install (web app).
- **Server:** one small VPS or free hosting tier for a pilot; SQLite is enough for one city corridor.
- **Data:** a bump event is under 100 bytes; a 1 Hz GPS track is a few KB per km.
- **Deployers:** Greater Chennai Corporation (fix-first list into their existing complaint and
  maintenance workflow — do not claim an integration that does not exist); delivery fleets and
  two-wheeler taxi operators (riders cover the city daily and benefit from warnings); college
  NSS/road-safety clubs for the first pilot.
- **After the pilot:** one server, one maintainer, the city's existing repair teams. No hardware.

---

## 4. Tech stack (fixed — do not swap without a reason written in `docs/decisions.md`)

| Part | Choice | Why |
|---|---|---|
| Language | Python 3.11 | Owner's main language |
| Server | FastAPI + Uvicorn | Simple, typed, auto docs at `/docs` |
| Database | SQLite via SQLModel | Zero setup, reproducible, one file |
| Clustering + geo | numpy, scikit-learn (DBSCAN, haversine) | Standard, tested |
| Night flag | `astral` (offline sunrise/sunset) | No API key |
| Vision | Ultralytics YOLO11n | Small, fast; **AGPL-3.0**, so the repo is AGPL-3.0 |
| Web app | Plain HTML + ES modules + CSS, no build step, served by FastAPI | Judges run it without Node |
| Map | Leaflet (vendored into `web/vendor/`) + OpenStreetMap tiles | Free; attribution required |
| Voice | Pre-generated MP3 clips (Tamil + English) committed to repo; `scripts/make_voice.py` uses gTTS to regenerate; owner may replace with own recordings | Works even if the phone has no Tamil voice |
| Tests | pytest | |
| Packaging | `pyproject.toml`, `docker-compose.yml`, `Makefile` | One-command run |
| HTTPS for phone testing | `cloudflared tunnel --url http://localhost:8000` (quick tunnel, no account) | Phone sensors and GPS need HTTPS |

Browser constraints Claude Code must handle:
- `DeviceMotionEvent` and `navigator.geolocation` need a secure context (HTTPS or localhost).
- iOS needs `DeviceMotionEvent.requestPermission()` from a user tap. Add a "Start" button that requests it.
- Keep the screen on with the Screen Wake Lock API (`navigator.wakeLock.request('screen')`), re-acquire on
  `visibilitychange`.
- Audio must be unlocked by a user gesture: play a silent clip on the Start tap.
- Store unsent data in IndexedDB and retry uploads; riding drops network often.

GPU note for training on the owner's HP Omen (RTX 5050, Blackwell): install a PyTorch build with CUDA 12.8
support (`pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128`). Older CUDA
builds do not support RTX 50-series GPUs.

---

## 5. Repository layout

```
bumpahead/
├── README.md                 # 8 required sections (Section 10.2)
├── CLAUDE.md                 # rules for Claude Code
├── PLAN.md                   # this file
├── CREDITS.md                # every dataset, model, library, source + licence
├── LICENSE                   # AGPL-3.0
├── pyproject.toml
├── Makefile                  # make setup | demo | test | rebuild | eval | zip
├── docker-compose.yml
├── Dockerfile
├── bumpahead/                    # Python package
│   ├── __init__.py
│   ├── config.py             # all thresholds and constants, documented
│   ├── db.py                 # SQLModel models + engine
│   ├── geo.py                # haversine, bearing, heading diff, projection helpers
│   ├── bumps.py              # offline bump detector (same algorithm as web app, for tests/imports)
│   ├── hazards.py            # rebuild hazards: clustering, heading split, confidence, status
│   ├── danger.py             # danger score
│   ├── warn.py               # warning distance + trigger logic (reference implementation)
│   ├── verify.py             # YOLO on video frames near bump events
│   ├── report.py             # fix-first CSV + HTML
│   ├── importers/
│   │   ├── bumpahead_session.py  # import JSON exported by the web app
│   │   └── sensor_logger.py  # import CSV zip from the "Sensor Logger" app (fallback collector)
│   ├── analysis/
│   │   ├── eval_bumps.py     # E1
│   │   ├── eval_map.py       # E3
│   │   ├── eval_warn.py      # E4
│   │   └── eval_ab.py        # E5
│   ├── cli.py                # `bumpahead` command (Typer)
│   └── server/
│       ├── app.py            # FastAPI app, static files, routers
│       └── routes/           # sessions.py, hazards.py, report.py, media.py
├── web/                      # served at /
│   ├── index.html            # role picker: Ride | Map | Replay
│   ├── ride.html             # rider screen (sense + warn)
│   ├── map.html              # hazard map + fix-first list
│   ├── replay.html           # judges: replay a recorded ride with live warnings
│   ├── js/
│   │   ├── sensors.js        # DeviceMotion + geolocation capture
│   │   ├── bumpdetector.js   # streaming bump detector (mirror of bumpahead/bumps.py)
│   │   ├── warner.js         # warning logic (mirror of bumpahead/warn.py)
│   │   ├── store.js          # IndexedDB queue + upload
│   │   ├── audio.js          # clip playback + unlock
│   │   └── api.js
│   ├── audio/                # en_pothole_left.mp3, ta_pothole_left.mp3, ... 
│   ├── manifest.webmanifest
│   ├── sw.js                 # cache app shell for offline start
│   └── vendor/leaflet/
├── ml/
│   ├── README.md             # data download, labelling, training, export steps
│   ├── prepare_rdd2022.py    # India subset → YOLO format, fixed-seed split
│   ├── train.py              # wraps ultralytics train with configs
│   ├── configs/bumpahead.yaml
│   └── weights/              # bumpahead_yolo11n.pt (committed if < 50 MB, else Drive link)
├── data/
│   ├── sample/               # small real ride: session JSON + 30 s clip + markers (judges' demo)
│   └── raw/                  # .gitignored full field data
├── eval/
│   ├── results/              # CSV + PNG produced by `make eval` — never hand-edited
│   └── field_log.csv         # hand-recorded: pothole id, lat, lon, depth cm, width cm, photo file
├── docs/
│   ├── architecture.md       # diagram + data flow
│   ├── algorithms.md         # bump detection, clustering, confidence, danger, warning maths
│   ├── evaluation.md         # protocols E1–E5 and results
│   ├── pilot-plan.md         # deployers, cost, 4-week pilot, after-pilot operations
│   ├── privacy-safety.md     # data minimisation, rider safety design
│   ├── decisions.md          # why each choice was made
│   └── related-work.md
├── scripts/
│   ├── make_voice.py
│   ├── make_sample.py        # cut a sample ride from raw data
│   └── package_zip.sh        # builds the submission ZIP (excludes data/raw, venv, caches)
├── submission/               # idea doc, deck, video script, checklist (Section 10)
└── tests/
```

---

## 6. Component specifications

All numeric constants live in `bumpahead/config.py` with a comment saying where the value came from
(chosen, calibrated on Ride 1, or literature). The JS mirrors read the same values from `GET /api/config`.

### 6.1 Sensing (`web/js/sensors.js`, `bumpdetector.js`; mirror in `bumpahead/bumps.py`)
Input: `devicemotion` events (~60 Hz) with `accelerationIncludingGravity`; geolocation `watchPosition`
with `enableHighAccuracy: true`.

Bump detection algorithm (streaming):
1. Estimate gravity with a low-pass filter: `g = α·g + (1−α)·a`, `α = 0.9`.
2. Vertical acceleration: `a_v = dot(a − g, g / |g|)` (orientation-independent, so any mount works).
3. Keep a rolling baseline of `|a_v|` over the last 5 s: median and MAD.
4. A bump event fires when `|a_v| > max(A_MIN, median + K·MAD)` with `A_MIN = 4.0 m/s²`, `K = 6`,
   and GPS speed ≥ 8 km/h (ignore walking, stops, phone handling).
5. Refractory period 1.0 s after an event.
6. Event features: `t`, `peak` (max |a_v| in ±0.4 s), `p2p` (peak-to-peak in ±0.4 s), `duration_ms`
   above threshold, plus GPS `lat, lon, speed, heading, accuracy` interpolated to `t`.
7. Calibrate `A_MIN` and `K` on Ride 1 using the pillion's markers (E1). Record final values and the
   calibration result in `docs/algorithms.md`.

Ground-truth marker: the ride screen has a large **MARK** button for the pillion. Each tap logs a
`marker` event (pillion taps when the bike passes over a pothole). Used only for evaluation.

Session modes: `collect` (log only), `ride` (log + warnings on), `ride_control` (log + warnings computed
and logged but **not played** — for the A/B test). The mode is chosen on the Start screen.

Other inputs on the Start screen: language (Tamil/English), "raining now" toggle, optional camera
recording (MediaRecorder, rear camera, 720p) for collect mode.

Uploads: every 30 s and at session end, batched from IndexedDB.

Privacy: anonymous random `device_id` stored locally; no names, no phone numbers. Trim track points within
200 m of the session's start and end before upload (home/work privacy zone).

### 6.2 Data model (`bumpahead/db.py`)
- `Session(id, device_id, mode, lang, raining, started_at, ended_at, app_version)`
- `TrackPoint(session_id, t, lat, lon, speed_mps, heading_deg, accuracy_m)` — downsampled to 1 Hz
- `BumpEvent(id, session_id, t, lat, lon, speed_mps, heading_deg, peak, p2p, duration_ms)`
- `Marker(session_id, t, lat, lon)`
- `Hazard(id, lat, lon, heading_deg, hits, sessions_hit, passes_clean, confidence, status, severity,
   danger, night_hits, wet_hits, first_seen, last_seen, label, label_conf, photo_path)`
- `HazardObservation(hazard_id, session_id, kind: hit|clean_pass, t)`
- `Warning(session_id, t, hazard_id, distance_m, speed_mps, played: bool)`
- `Detection(session_id, t, cls, conf, bbox, frame_path)`

### 6.3 Hazard rebuild (`bumpahead/hazards.py`) — deterministic, recomputed from raw data
Run by `bumpahead rebuild` and automatically when a session finishes.
1. DBSCAN on bump events with haversine metric, `eps = 12 m`, `min_samples = 1`.
2. Split each cluster by heading: events whose headings differ by more than 60° go to separate hazards.
3. Hazard position = median lat/lon of its events; heading = circular mean.
4. Clean passes: for each session track that passes within 8 m of a hazard, heading within 45°,
   speed ≥ 8 km/h, with no bump event of that session within 15 m → one `clean_pass` observation.
5. Confidence (Laplace-smoothed): `conf = (sessions_hit + 1) / (sessions_hit + passes_clean + 2)`.
6. Status:
   - `candidate`: sessions_hit = 1
   - `confirmed`: sessions_hit ≥ 2 and conf ≥ 0.5, **or** camera-verified (label_conf ≥ 0.5)
   - `retired`: passes_clean ≥ 3 and conf < 0.3 (likely repaired)
7. Warnings use `confirmed` hazards only. Candidates show on the map, greyed out.

### 6.4 Danger score (`bumpahead/danger.py`) — heuristic, documented as such
```
severity  = clip(median_peak / S_REF, 0, 1)          # S_REF = 15 m/s², calibrate on Ride 1
exposure  = 0.5 + 0.5 * min(1, sessions_hit / 5)
condition = 1 + 0.3 * (night_hits > 0) + 0.3 * (wet_hits > 0)
danger    = round(100 * min(1, severity * exposure * condition))
```
State plainly in docs that the weights are a transparent starting point, not a validated crash model,
and that a pilot would calibrate them against recorded falls/complaints. Show the per-factor breakdown
in the map popup ("why this score").

### 6.5 Warning logic (`web/js/warner.js`; reference `bumpahead/warn.py`)
```
v        = current GPS speed (m/s), smoothed over 3 s
d_warn   = max(D_MIN, v * T_REACT + v^2 / (2 * A_DECEL) + GPS_BUFFER)
T_REACT = 1.5 s, A_DECEL = 3.0 m/s², GPS_BUFFER = 10 m, D_MIN = 40 m
```
At 40 km/h this gives about 47 m (≈4.2 s ahead).

Trigger when all hold for a confirmed hazard:
- distance to hazard ≤ d_warn
- hazard is ahead: bearing from rider to hazard within 30° of rider heading
- hazard heading within 60° of rider heading (same carriageway direction)
- this hazard not warned in this session in the last 60 s
- speed ≥ 8 km/h

Voice clip: `{lang}_{type}_{side}.mp3`, where `type` ∈ {pothole, speedbreaker, rough} (pothole if
unlabelled) and `side` ∈ {left, centre, right} from the cross-track offset of the hazard relative to the
rider's heading (±1.5 m bands; fall back to no side if GPS accuracy > 8 m). Also give one short vibration
where supported.

Log every trigger as a `Warning` row, with `played = false` in `ride_control` mode.

### 6.6 Hazard sync to the phone
`GET /api/hazards?bbox=...&status=confirmed` on start and every 2 minutes; cache in IndexedDB so
warnings keep working without network.

### 6.7 Camera verification (`bumpahead/verify.py`) — optional layer, offline
1. Video timestamps come from the MediaRecorder start time logged in the session. For video from another
   phone, accept `--offset-seconds` (sync by a hand tap on the mount visible in video and seen as a jolt).
2. For each bump event in the session, extract frames at `t − 0.8 s … t + 0.2 s` (5 frames).
3. Run YOLO11n (BumpAhead weights). Keep the best detection per event; attach `label`, `label_conf` and the
   frame image to the hazard.
4. Classes: `pothole`, `crack` (RDD D00/D10/D20 merged), `speed_breaker` (only if enough labelled data;
   otherwise drop the class and say so).

### 6.8 Model training (`ml/`)
- Data: RDD2022 **India** subset → YOLO format with `prepare_rdd2022.py`; fixed seed (42) 85/15
  train/val split, because public test labels are not available. Plus ~300 Chennai frames labelled by the
  owner (Label Studio or CVAT), split by condition: day / night / rain.
- Train YOLO11n, `imgsz=640`, `epochs=60`, `batch=16` (reduce if VRAM errors), on the Omen.
- Report mAP50 and mAP50-95 per class on the RDD2022 India val split and on each Chennai condition split.
- Compare with the old Road-AI `best.pt` on the same splits if it loads; label it "previous baseline".
- Export: `.pt` (used), `.onnx` (for future on-phone inference; mention as roadmap).

### 6.9 City output (`bumpahead/report.py`, `web/map.html`)
- Map: Leaflet + OSM; hazards coloured by danger; popup with type, photo, hits, clean passes, confidence,
  first/last seen, danger breakdown.
- Fix-first list: table under the map sorted by danger; download as CSV; printable HTML page.
- Columns: rank, hazard id, lat, lon, OSM link, type, danger, severity, riders hit, first seen,
  last seen, status, photo.
- OSM attribution on every map view.

### 6.10 Replay mode (`web/replay.html`) — critical for judges
Load a recorded session (sample included) and play its GPS track at 1×/4× speed on the map, running the
real `warner.js` and playing the real voice clips. Shows a speed/distance HUD. This makes the PoC
demonstrable on a laptop with zero setup beyond `make demo`.

### 6.11 API (`bumpahead/server/routes/`)
| Method | Path | Purpose |
|---|---|---|
| GET | `/api/config` | thresholds for JS |
| POST | `/api/sessions` | create session |
| POST | `/api/sessions/{id}/track` | batch track points |
| POST | `/api/sessions/{id}/events` | batch bump events |
| POST | `/api/sessions/{id}/markers` | batch markers |
| POST | `/api/sessions/{id}/warnings` | batch warning logs |
| POST | `/api/sessions/{id}/finish` | close session, trigger rebuild |
| POST | `/api/sessions/{id}/video` | optional video upload (chunked) |
| GET | `/api/hazards` | filter by bbox, status |
| GET | `/api/hazards/{id}` | detail + observations |
| GET | `/api/report.csv` | fix-first list |
| GET | `/api/sessions/{id}/export` | full session JSON (for replay / sharing) |

### 6.12 CLI (`bumpahead ...`)
`init-db`, `import-session PATH`, `import-sensorlogger PATH`, `rebuild`, `verify --session ID --video PATH
[--offset-seconds S]`, `eval [e1|e2|e3|e4|e5|all]`, `report --out PATH`, `seed-demo`, `serve`.

### 6.13 Makefile targets
- `make setup` — venv + install
- `make demo` — init DB, import `data/sample`, rebuild, serve at http://localhost:8000 (open `/replay.html`)
- `make test` — pytest
- `make eval` — regenerate everything in `eval/results/`
- `make zip` — build `dist/bumpahead-submission.zip` via `scripts/package_zip.sh`
- `docker compose up` must do the same as `make demo`.

---

## 7. Evaluation protocol (all numbers come from scripts; nothing typed by hand)

Test route: one fixed Chennai route of 5–10 km with mixed roads (arterial + residential + one stretch of
divided road), chosen by the owner and drawn in `docs/evaluation.md`. Before Ride 1, the owner walks or
rides it once and records each pothole in `eval/field_log.csv` (position, rough depth and width in cm
with a ruler, photo). This log is also **field evidence** for the idea doc.

| ID | What | Method | Report |
|---|---|---|---|
| E1 | Bump detection | Pillion MARK taps are ground truth; match events within ±1.5 s | Precision, recall, F1; day vs night; per phone model |
| E2 | Vision labels | YOLO11n on RDD2022 India val + Chennai day/night/rain splits | mAP50, mAP50-95 per class and per condition; baseline comparison |
| E3 | Map accuracy | Hazard positions vs `field_log.csv` positions; repeatability across sessions | Median and 90th-percentile position error (m); % of logged potholes found |
| E4 | Warning timing | From `Warning` rows: distance and time to hazard at trigger, by speed band | Lead time at 30/40/50 km/h; false warnings per km (warning with no logged pothole within 15 m) |
| E5 | **Behaviour (A/B)** | Same route, alternating `ride_control` and `ride` runs (≥3 each, same rider, similar time of day); for each confirmed hazard compute mean and min speed over the 50 m before it and the peak jolt at it | Per-run table, per-hazard paired differences, mean difference with bootstrap 95% CI, N stated plainly |

Failure reporting (`docs/evaluation.md` → README Results): list every known failure with numbers where
possible — GPS error under flyovers and tall buildings, phone mount vibration, very slow traffic (below
8 km/h nothing is detected), speed breakers vs potholes confusion, night camera labels, rain (if no rain
during testing, say "not tested in rain"), rural roads (not tested unless done), only N riders and
M phones tested.

Rider safety during tests (put in `docs/privacy-safety.md` and follow it): helmet, legal speeds, normal
riding only, never steer into a pothole on purpose, the pillion handles the phone, no screen interaction
by the rider while moving.

---

## 8. What the owner does by hand (Claude Code cannot)

- [ ] Register on Unstop (team of 1–4; consider 1–2 teammates for labelling and riding). List the team in the README.
- [ ] Choose and log the test route; fill `eval/field_log.csv` with photos and ruler measurements.
- [ ] Ride 1 (day) and Ride 1 (night) in `collect` mode with camera on and pillion marking.
- [ ] Label ~300 Chennai frames (day/night/rain).
- [x] Train YOLO on the Omen (`ml/README.md` steps). Done 16 Dec 2026: YOLO11n and YOLO26n on public data (D16); results in `eval/results/e2_*`.
- [ ] Ride 2: A/B runs (alternate modes).
- [ ] Record the demo video; upload to Google Drive with "Anyone with the link — Viewer".
- [ ] Upload ZIP, deck and idea doc to Google Drive; check every link in an incognito window.
- [ ] Submit on Unstop.

---

## 9. Milestones for Claude Code (work in order; run tests before ticking; the owner commits)

Today is Fri 11 Dec 2026. Dates are targets.

### M0 — Scaffold (Fri 11 Dec)
- [x] Create the layout in Section 5, `pyproject.toml`, `Makefile`, `Dockerfile`, `docker-compose.yml`,
      `LICENSE` (AGPL-3.0), `CREDITS.md` skeleton, `CLAUDE.md`.
- [x] `bumpahead/config.py` with every constant from Section 6.
- [x] `bumpahead/db.py` models; `bumpahead init-db` works.
- [x] FastAPI app serves `web/` and `/api/config`; `make demo` starts a server (even with no data yet).
- **Done when:** `make setup && make test && make demo` run clean on a fresh clone.

### M1 — Sensing web app + ingest (Fri 11 – Sat 12 Dec)
- [x] `ride.html` Start screen: mode, language, raining toggle, camera toggle, Start button (permissions,
      wake lock, audio unlock).
- [x] `sensors.js`, `bumpdetector.js`, `store.js`, `api.js`; MARK button; live counters (events, markers,
      GPS accuracy) in small text.
- [x] Session endpoints (6.11) and `bumpahead import-session`.
- [x] `bumpahead/bumps.py` mirror + unit tests on synthetic signals (clean ride, single jolt, double jolt
      inside refractory window, phone tilted 45°, stationary shake below speed gate).
- [x] `importers/sensor_logger.py` fallback.
- [x] Document the phone test steps with `cloudflared` in `docs/` and README.
- **Done when:** owner can ride 2 minutes with the phone over HTTPS and see events in the DB.

### M2 — Hazards, danger, warnings (Sat 12 – Sun 13 Dec)
- [x] `geo.py`, `hazards.py`, `danger.py`, `warn.py` with tests (clustering, heading split, clean pass
      counting, status transitions, warning distance table at 20/30/40/50/60 km/h, ahead/behind check,
      opposite-carriageway suppression, cooldown).
- [x] `warner.js` mirrors `warn.py`; a JSON fixture of test cases is shared by both and checked in pytest
      (Python) and a tiny Node-free browser test page `web/tests.html`.
- [x] Hazard sync + IndexedDB cache; voice clips generated by `scripts/make_voice.py` (Tamil + English).
- [x] `ride_control` mode logs warnings without playing them.
- **Done when:** a recorded session replayed through `warn.py` produces warnings at the expected places.

### M3 — Map, report, replay (Mon 14 Dec)
- [x] `map.html` with danger colours, popups with score breakdown, fix-first table, CSV download,
      printable page.
- [x] `replay.html` using real `warner.js` + audio + HUD.
- [ ] `scripts/make_sample.py` cuts a 2–3 minute real segment into `data/sample/` (after Ride 1).
      Script written; run it after Ride 1. Until then `make demo` loads SYNTHETIC data (`bumpahead seed-demo`).
      19 Dec: not cut yet. Ride 2 has a track but no hazard is confirmed, so the sample would play
      no warnings; cut it after a second ride on the Ride 2 route (D20). No more rides are possible,
      so the demo stays SYNTHETIC and watermarked (D21).
- **Done when:** `make demo` on a fresh clone shows the sample map and plays warnings in replay.

### M4 — Vision layer (Mon 14 – Tue 15 Dec; training can run in parallel from 11 Dec)
- [x] `ml/prepare_rdd2022.py`, `ml/train.py`, `ml/README.md`.
      Scripts written and tested; training runs on the HP Omen (`ml/HP_TRAINING.md`).
- [x] `bumpahead/verify.py` + CLI; photo + label in map popup.
- **Done when:** `bumpahead verify` labels hazards from Ride 1 video and E2 numbers are in `eval/results/`.

### M5 — Evaluation (Wed 16 Dec, after Ride 2 on Tue 15 Dec)
- [x] `analysis/eval_bumps.py`, `eval_map.py`, `eval_warn.py`, `eval_ab.py`; `make eval` writes CSV +
      PNG charts to `eval/results/`.
- [x] `docs/evaluation.md` filled from those files, including the failure list.
      Structure and failure list written; numbers stay TODO(result) until real rides.
      19 Dec: E1, E2, data cost and trial filled from real rides (17 and 19 Dec). E3, E4 and E5 stay
      TODO(result): empty field log, 0 confirmed hazards, no A/B runs (D20). No more rides: they are
      reported as "not tested" with the reason (D21).
- **Done when:** every number in docs traces to a file in `eval/results/`.

### M6 — Docs, packaging, submission assets (Thu 17 – Fri 18 Dec)
- [x] README with the 8 required sections (10.2). Links to video and deck (placeholders until uploaded).
- [x] `docs/architecture.md` with a Mermaid diagram; `algorithms.md`; `pilot-plan.md`;
      `privacy-safety.md`; `related-work.md`; `decisions.md`.
- [x] `submission/idea.md` → export to PDF; `submission/deck_outline.md`; `submission/video_script.md`;
      `submission/checklist.md`.
- [x] `make zip`; unzip into a temp folder; run `make setup && make test && make demo` from it.
      Passed 12 Dec 2026 on Windows (tasks.py setup, test: 174 passed, demo: pages and API 200).
      Passed again 19 Dec 2026 after Ride 2 (test: 245 passed, demo: pages and API 200).
- **Done when:** the ZIP passes the fresh-unzip test.

### M7 — Submit (Sat 19 Dec)
- Owner uploads and submits. Dec 20 is spare only.

**Cut order if behind schedule:** speed_breaker class → printable report page → Sensor Logger importer
→ camera verification (keep sensor-only system and say vision is roadmap). **Never cut:** sensing,
hazard map, warnings, replay mode, E1/E5 evaluation, honest README.

---

## 10. Submission content

### 10.1 Idea submission (Card 01) — `submission/idea.md`, exported to PDF, 2 pages max
1. **Theme:** Theme 02 — Protecting Two-Wheeler Riders and Pedestrians (riders and pillions).
2. **Problem definition:** Section 3.1.
3. **Road users and place:** two-wheeler riders and pillions on Chennai's urban and peri-urban roads,
   worst at night and during the north-east monsoon (Oct–Dec) when potholes fill with water.
4. **Proposed solution:** Section 3.2, 4–5 lines.
5. **Novelty:** Section 3.3, the six points in one line each, with the prior-work sentence.
6. **Road safety impact:** Section 3.4 + the measured A/B result (fill from E5).
7. **Evidence:** MoRTH figures (verified against the source PDF, with table numbers) + our field log
   (N potholes on an X km route, depths, photos) + E1/E3 results.
8. **Feasibility:** Section 3.5 with cost per rider and per pilot.

### 10.2 README (Card 02) — the 8 required sections, in this order
1. Theme and problem
2. Solution overview (what it does, who uses it)
3. How it works (architecture diagram, algorithms summary, link to `docs/algorithms.md`)
4. Setup and run (`make setup`, `make demo`, Docker, phone testing with cloudflared, CLI)
5. Data or components (datasets with licences; phone + mount cost table)
6. Results (E1–E5 tables, conditions, N, **where it fails**)
7. Demo and pitch links (Google Drive)
8. Team (who built what — be accurate; credit Claude Code as a development tool in CREDITS.md)

Plus: lineage note (builds on Road-AI 2026), related work, licence, credits link.

### 10.3 Demo video (Card 03) — 2:00 max, `submission/video_script.md`
- **0:00–0:20 Problem:** real Chennai pothole footage from Ride 1, a two-wheeler hitting it, the MoRTH
  stat on screen.
- **0:20–1:30 Solution working:** phone on handlebar, Start; bump events appearing; map confirming the
  hazard after the second ride; a real ride with the voice warning playing before the pothole (helmet
  cam or pillion view); replay mode on laptop; fix-first list.
- **1:30–2:00 Impact and next:** the A/B result as one chart, cost per rider, pilot ask (GCC + one fleet).
- Everything shown must run from the repo. Subtitles in English; voice warnings audible.

### 10.4 Pitch deck (Card 04) — 10 slides, `submission/deck_outline.md`
1. Title + one line + theme
2. **Novelty** — what is new and why it matters (the six points, short)
3. Problem + evidence (MoRTH + field log photos)
4. The solution — how it works, who uses it (3-role diagram)
5. Current stage — working PoC, what was tested, screenshots
6. Road safety impact — target outcome, A/B result, how it is measured in a pilot
7. Results and limits — E1–E4 table + failure list
8. Feasibility and adoption — deployers, cost, 4-week pilot
9. Scalability — any city, any road with riders; kilobytes per km; roadmap to on-phone vision
10. Team + roadmap + support needed (pilot corridor with GCC, fleet partner, CoERS mentoring)

### 10.5 Final checklist (copy into `submission/checklist.md`)
- [ ] Idea PDF covers all 8 points
- [ ] ZIP contains code, config, sample data, weights (or a Drive link to weights), README with 8 sections
- [ ] Fresh unzip → `make setup && make test && make demo` works
- [ ] Video ≤ 2:00, shows the working product
- [ ] Deck ≤ 10 slides, PDF, ≤ 50 MB, novelty first, covers all 8 topics
- [ ] README links to video and deck
- [ ] Every Drive link opens in an incognito window without sign-in
- [ ] Every number in idea/deck/video matches `eval/results/`
- [ ] CREDITS.md lists every dataset, model, library and source with licences
- [ ] Submitted on Unstop before 19 Dec, 8 PM

---

## 11. Risks and fallbacks

| Risk | Fallback |
|---|---|
| iOS blocks motion access | Permission button; test on Android too; Sensor Logger importer as backup collector |
| Mount vibration triggers false bumps | Calibrate `K`/`A_MIN` on a smooth stretch; recommend a rigid mount in README |
| GPS drift 5–10 m in dense areas | GPS buffer in warning distance; drop side hint when accuracy is poor; report error in E3 |
| Too few riders to confirm hazards | Treat separate day/night rides and the owner's repeat runs as separate sessions; state N honestly |
| No rain during testing | Say "not tested in rain" in Results |
| Training is slow or poor | Ship the sensor-only system; vision becomes roadmap |
| Phone in pocket / dropped | Speed gate and orientation-independent maths; flag sessions with extreme readings |
| Judges cannot run on a phone | Replay mode + sample data + Docker |

## 12. Strategy C — rider-sourced hazard layer

After the owner's research report, BumpAhead is pitched and packaged as a rider-sourced hazard
layer that is **designed to feed** systems India already runs (GCC complaints, Namma Salai,
navigation alerts, the IIT Madras road safety dashboard). It is not one more standalone app.
No integration exists yet, and no doc may say one does.

New tagline: "BumpAhead — riders' phones feel potholes, warn the riders behind, and feed the
city's existing systems."

The nine changes are in [`docs/ADDENDUM_C.md`](docs/ADDENDUM_C.md):

- [x] 1. Warnings-on vs warnings-off result first; HEARD button logs whether a warning was heard
- [x] 2. Pillion marks the hazard type (pothole, speed breaker, other)
- [x] 3. Open exports: hazard feed as GeoJSON and CSV, grouped by ward or grid cell
- [x] 4. "Send to the city" from the map drawer (no hard-coded number or handle)
- [x] 5. Crash-spot cross-check from an imported crash CSV (no synthetic crash data shipped)
- [x] 6. Privacy by design: consent levels, phone-side clean passes, delete-my-data, purge
- [x] 7. Data cost measured per consent level, not claimed
- [x] 8. `docs/evidence.md` and pitch content rewritten around strategy C
- [ ] 9. Field trial with more than one rider: app support done (`bumpahead trial-summary`);
  the trial itself is an owner task. Not possible: no more riders (D21)

Choices made while doing this are in `docs/decisions.md` D15.
