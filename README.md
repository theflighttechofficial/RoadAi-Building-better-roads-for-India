# BumpAhead: a rider-sourced hazard layer for two-wheeler riders

> **BumpAhead — riders' phones feel potholes, warn the riders behind, and feed the city's existing
> systems.**

Phones on handlebar mounts feel potholes and speed breakers. The map confirms them across riders.
Riders behind get a voice warning in Tamil or English early enough to slow down. The city gets a
fix-first list ranked by danger to riders, and an open feed designed to plug into the systems it
already runs. BumpAhead is not one more standalone app; no integration exists yet.

![Homepage](docs/screenshots/index-1440.png)

> **Status:** Road Safety Hackathon 2027 entry (CoERS + RBG Labs, IIT Madras). The software is
> complete and tested. Two real rides (10.41 km, Chennai, 17 and 19 Dec 2026) give the first
> detection and data-cost results; the camera model is trained and scored on public data. Map
> accuracy (E3), warning timing (E4) and the warnings on/off test (E5) need repeat rides over the
> same road and are **not tested**: the code for them runs, but no numbers are claimed.
> Screenshots show **SYNTHETIC** demo data.

**Lineage.** BumpAhead is a ground-up rebuild in the same repository as the owner's earlier Road-AI
project (2026), a camera-only road damage detector. No Road-AI code is carried over; it stays in the
git history (last Road-AI commit `97e657f`). Road-AI's trained model is kept outside the repo and
used only as the "previous baseline" in the camera evaluation (E2). What changed: the phone's motion
sensor is now the main detector (it works at night and in rain), and detections go back to riders as
warnings, not only to the city.

## 1. Theme and problem

**Theme 02 — Protecting Two-Wheeler Riders and Pedestrians.** Road users protected: two-wheeler
riders and pillion passengers.

Potholes and unmarked speed breakers throw two-wheeler riders off balance. The risk is worst at
night, and when rainwater fills a pothole so the rider cannot judge its depth. Riders get no
warning. Cities learn about potholes slowly, through complaints, so the same hazard keeps hurting
riders for weeks. Reporting apps need someone to stop and file a complaint, and give nothing back
to the next rider.

**An honest impact case.** Potholes are a small recorded cause of road deaths: 2,385 of 1,77,175
in 2024 (1.3 %), and 2.6 % in million-plus cities. Two-wheeler riders are the largest group of road
deaths (46.2 %). Sources: MoRTH, *Road Accidents in India 2024*, Tables 3.5, 4.4 and 6.9
([docs/evidence.md](docs/evidence.md) E1, E1b, E2). Recording looks uneven between states. So
BumpAhead does not rest its case on crash totals. It rests on two things:

1. **Rider behaviour, measured rather than assumed:** approach speed in the last 50 m before a
   hazard with warnings on and off, hard jolts, and how often the rider heard the warning. The
   test (E5, below) is built and runs end to end, but it needs repeat rides over confirmed
   hazards. It has not been run on real rides yet; it is the first job of a pilot.
2. **The interior-road gap:** after the 2026 rains GCC found 14,587 potholes, 11,993 of them (82 %)
   on interior roads (DT Next, 30 Nov 2026 figures; evidence.md E3b). Camera surveys cover a few
   hundred kilometres of road (evidence.md E5). A survey vehicle visits a road now and then. Riders cross it
   every day, at near-zero marginal cost.

Speed breakers hit the same riders, so they are hazards too. On our two test rides the pillion
marked 20 potholes and 59 speed breakers over 10.41 km (`eval/results/e1_by_type.csv`). No
potholes were measured on foot (`eval/field_log.csv` is empty).

## 2. Solution overview

Three roles, one system:

| Role | Who | What they get |
|---|---|---|
| Rider phone | Any two-wheeler rider with a handlebar mount | A web app (no install) that feels jolts and speaks a short warning before known hazards. The rider never touches it while moving. The pillion can mark POTHOLE, SPEED BREAKER or OTHER, and HEARD after a warning |
| Hazard map | One small server | Jolts from many riders merged into hazards; confirmed by a second rider; retired when riders pass without a jolt |
| City output | Ward engineers, fleet managers | A fix-first list ranked by danger to two-wheelers (by ward or 1 km cell), a "Send to the city" message, and an open GeoJSON/CSV feed |

An optional camera layer labels hazards (pothole or crack) and adds a photo, offline, from video
recorded on some rides. Sensors find hazards; the camera explains them.

| Ride screen | Hazard map | Replay with live warnings |
|---|---|---|
| ![Ride](docs/screenshots/ride-375.png) | ![Map](docs/screenshots/map-1440.png) | ![Replay](docs/screenshots/replay-1440.png) |

## 3. How it works

```mermaid
flowchart LR
  subgraph Phone["Rider phone (web app)"]
    S[Motion sensor + GPS] --> D[Bump detector]
    D --> Q[(Outbox, IndexedDB)]
    H[(Hazard cache)] --> W[Warner]
    S --> W --> V[Voice warning]
  end
  Q -- batches with batch_id --> API
  subgraph Server["Server (FastAPI + SQLite)"]
    API[API] --> DB[(Rides, jolts, taps)]
    DB --> R[Rebuild: cluster, confirm, retire, score]
    R --> HZ[(Hazards)]
  end
  HZ -- confirmed hazards --> H
  HZ --> M[Map + fix-first list]
  CAM[Ride video] -.-> VER[Camera check, YOLO] -.-> DB
```

1. **Feel.** The phone separates vertical motion from gravity, so any mount angle works. A jolt
   counts when it is far above the last 5 s of road noise and the bike is moving (8 km/h or more).
2. **Confirm.** Jolts within 12 m and in the same direction of travel merge into one hazard. Two
   separate rides confirm it. Clean passes later retire it as repaired.
3. **Warn.** The warning comes at reaction distance plus braking distance plus a GPS margin, and
   only for hazards ahead on the rider's own side of the road. At 40 km/h that is 47 m, about 4.3 s
   ahead (worked example in [docs/algorithms.md](docs/algorithms.md)).
4. **Rank.** Danger = severity × riders hit × night or rain. It is a transparent starting point, not a
   validated crash model, and the map shows the breakdown for every hazard.

Details: [docs/architecture.md](docs/architecture.md), [docs/algorithms.md](docs/algorithms.md).
Every threshold is in [`bumpahead/config.py`](bumpahead/config.py) with the reason for its value.

### Designed to feed existing systems

BumpAhead publishes confirmed hazards as open GeoJSON and CSV (`/api/feed/hazards.geojson`,
`/api/feed/hazards.csv`; fields and licence in [docs/data-feed.md](docs/data-feed.md)).

| System | Status |
|---|---|
| Greater Chennai Corporation complaints (Namma Chennai app, 1913) and repair workflow | Not integrated; format compatible via GeoJSON/CSV |
| Namma Salai (Tamil Nadu Highways Department app for state roads) | Not integrated; format compatible via GeoJSON/CSV |
| Navigation apps such as MapmyIndia's | Not integrated; format compatible via GeoJSON/CSV |
| Road safety dashboards, such as those of CoERS at IIT Madras (hazard layer) | Not integrated; format compatible via GeoJSON/CSV |

On the map, "Send to the city" builds a pre-filled WhatsApp, X or share-sheet message for one
hazard. The person sends it; nothing is posted automatically. The city's WhatsApp number and X
handle are left empty on purpose: they must be checked on GCC's official site before a pilot.
Until then the message goes through the phone's share sheet, and the person picks the recipient.

### Privacy by design

Two consent levels, chosen on the phone's first-run screen. **Rider** (the default for public use; the Dec 2026 field trial preselects Field-trial, D19) sends only
jolts, clean passes, marker taps and warnings: no route, no raw motion, no video. The phone works
out clean passes itself. **Field-trial participant** (opt-in, for test rides) also sends the 1 Hz
track (200 m trimmed at each end), raw motion and optional video. Raw data is purged after 30 days
(`bumpahead purge`), and "Delete my data" removes everything one anonymous phone sent. No accounts,
names or phone numbers anywhere. Details and the DPDP Act mapping: [docs/privacy.md](docs/privacy.md).

## 4. Setup and run

Requirements: Python 3.11 or newer. Docker is optional. No Node, no build step.

```bash
make setup     # create .venv and install
make test      # ruff + tests
make demo      # demo data + server at http://localhost:8000
make eval      # regenerate eval/results/
make zip       # submission ZIP in dist/
python scripts/export_idea.py   # submission/idea.md to dist/idea.pdf (headless Edge or Chrome)
```

Every `make` target calls [`scripts/tasks.py`](scripts/tasks.py), which needs only Python, so the
same commands work on Windows without `make`:

```powershell
py scripts\tasks.py setup
py scripts\tasks.py test
py scripts\tasks.py demo
```

Docker: `docker compose up`, then open http://localhost:8000.

Pages:

- http://localhost:8000/ — homepage with live figures
- http://localhost:8000/replay.html — replay a ride and hear the warnings (turn sound on)
- http://localhost:8000/map.html — hazard map and fix-first list (CSV and print)
- http://localhost:8000/ride.html — the rider screen (needs a phone over HTTPS)
- http://localhost:8000/tests.html — runs the JavaScript mirrors against the shared test fixtures

`make demo` loads the real sample rides in `data/sample/`. Until those exist it loads clearly
labelled SYNTHETIC rides (`bumpahead seed-demo`), so the map, list and replay can be tried.

**On a phone:** run `make demo`, then `cloudflared tunnel --url http://localhost:8000` and open
`https://<tunnel>/ride.html`. Step by step: [docs/phone-testing.md](docs/phone-testing.md).

**Command line** (`bumpahead --help`): `init-db`, `import-session`, `import-sensorlogger`,
`rebuild`, `calibrate --session ID`, `verify --session ID`,
`eval [all|e1|e3|e4|e5|cost|trial]`, `trial-summary`, `import-crashes PATH --source TEXT`,
`purge --older-than DAYS`, `report`, `seed-demo`, `serve`, `demo`. The camera model is trained on a GPU machine: [ml/HP_TRAINING.md](ml/HP_TRAINING.md).

## 5. Data and components

| Item | Use | Licence |
|---|---|---|
| Our rides on a Chennai route | Hazards, E1, E3–E5 | Own data; anonymous device id, 200 m trimmed at each end |
| `eval/field_log.csv` | Potholes measured on foot (E3 ground truth) | Own data ([how to fill it](docs/field-log-howto.md)) |
| RDD2022, India subset: 9,665 images, 7,706 labelled (Arya et al., 2022) | Camera model training and validation | CC BY-SA 4.0 |
| RDD2022, China_MotorBike subset: 1,977 labelled images (same release) | Camera training (70 %) and motorbike-view test (30 %) | CC BY-SA 4.0 |
| MWPD v2 (Parvin, Munsy, Nur, 2025) | Night and rain test only, never trained on | CC BY 4.0 |
| Ultralytics YOLO11n and YOLO26n | Camera model (the better one on India val is used) | AGPL-3.0 |
| OpenStreetMap | Map tiles and the demo road shape | ODbL |

Hardware per rider:

| Item | Cost |
|---|---|
| The rider's own Android phone or iPhone | ₹0 extra |
| Rigid handlebar mount | Bought separately; the price paid was not recorded |
| Earphone (optional, for noisy roads) | The rider's own; nothing to buy |

Server: one small virtual machine or a free hosting tier for a pilot corridor. Data per km is
measured, not claimed (`eval/results/data_cost.csv`, from real uploads): Rider level 5.25 kB per
km (30,858 bytes over 5.875 km, one ride); Field-trial level, which adds the GPS track and raw
motion, 393.80 kB per km (1,784,713 bytes over 4.532 km, one ride). At TRAI's ₹8.97 per GB
(evidence.md E6), that is ₹0.047 per 1,000 km at the Rider level and ₹3.53 at the Field-trial level. Full credits: [CREDITS.md](CREDITS.md).

## 6. Results

All numbers come from `eval/results/` (`make eval`). Protocols: [docs/evaluation.md](docs/evaluation.md).
Every result is split by the vehicle chosen on the ride start screen (`vehicle_type` column).
The numbers below are two-wheeler rides. A ride with the phone on a car dashboard is reported
separately and always labelled **car proxy**: the thresholds are set for a handlebar mount and a
car damps jolts, so a car result is not a two-wheeler result.

| ID | Question | Result |
|---|---|---|
| E5 | Do warned riders slow down more? | **Not tested.** It needs alternating warnings-on and warnings-off runs over confirmed hazards, and no hazard is confirmed yet. The scoring code runs end to end on synthetic data (`make eval`); no real number is claimed. First task of a pilot |
| E1 | Does the phone find the jolts the pillion marks? | **2 rides** in Chennai, both after dark and dry: Ride 1 (5.9 km, 17 Dec 2026) and Ride 2 (4.5 km, 19 Dec 2026), plus 2 aborted starts (one tap, no jolts). Together: 171 jolts detected, 161 MARK taps, 103 matched within 1.5 s. Precision 0.602, recall 0.640, F1 0.621. Per ride: F1 0.609 (Ride 1), 0.637 (Ride 2). Recall by marked type: pothole 14 of 20 (0.700; Ride 1 13 of 14, Ride 2 1 of 5), **speed breaker 48 of 59 (0.814)**, other 41 of 82 (0.500). Day rides: not tested. Source: `e1_bumps.csv`, `e1_by_type.csv` |
| E2 | Does the camera model label potholes and cracks? | Chosen model: YOLO26n (`bumpahead_camera.pt`), picked on RDD2022 India val pothole mAP50 (0.434 vs 0.409 for YOLO11n); the two tie on the motorbike set (0.9052 vs 0.9048). **RDD2022 India val** (1,200 images, car windshield view): pothole mAP50 0.434 (N = 498 boxes), crack 0.514 (N = 517); at precision 0.8, it finds 72 of 498 potholes. Leakage-free subset (674 images): pothole 0.353 (N = 214). **Held-out motorbike test set** (RDD2022 China_MotorBike, 600 images), *optimistic upper bound, sequence leakage possible*: 188 of 600 held-out images (31.3 %) have a near-duplicate in train (`e2_leakage.csv`, D18). Pothole mAP50 0.905 (N = 88), crack 0.886 (N = 1,375); at the chosen threshold, pothole precision 0.938, recall 0.682 (95 % CI 0.579–0.770). Leakage-free subset (284 images): pothole 0.872 (N = 46). **MWPD web photos** (test only, never trained on): pothole mAP50 0.061 (357 images, 865 boxes); night 0.054 (22 images, 33 boxes); rain 0.076 (37 images, 163 boxes). CPU time: 11.4 ms per 640 px image (ONNX Runtime, Intel i7-14650HX). Previous baseline: not scored (the Road-AI weights were not on the training machine). Own Chennai handlebar frames: not tested (no footage, D16). Sources: `e2_vision.csv`, `e2_operating.csv`, `e2_latency.csv`, `e2_leakage.csv` |
| E3 | Does the map match potholes measured on foot? | **Not tested.** No potholes were measured on foot (`eval/field_log.csv` is empty) and no hazard is confirmed |
| E4 | Do warnings come early enough? | **Not tested** on real rides: a warning needs a confirmed hazard, and the two rides took different routes. The warning distances are worked out in [docs/algorithms.md](docs/algorithms.md) |
| Trial | Who rode? | So far: 2 rides, 10.41 km (4 sessions from 3 browser installs; one install made only the 2 aborted starts). 135 candidate hazards, 0 confirmed: the two rides took different routes, and confirmation needs a second ride over the same spots (`trial_summary.csv`) |

### Where it fails

Known limits, with numbers where the rides so far give them:

- **Slow traffic:** below 8 km/h nothing is detected or warned (by design: it ignores walking and
  stop-go traffic). Potholes in jams are missed.
- **GPS error** under flyovers, in narrow streets and near tall buildings: hazards shift by several
  metres and the left/right hint is dropped when accuracy is worse than 8 m. Not measured (E3 not tested).
- **Loose mounts** shake and cause false jolts. A rigid mount is required. Jolts with no MARK
  tap within 1.5 s: 39 of 92 in Ride 1 and 29 of 79 in Ride 2. Some are bumps nobody marked,
  some are false jolts; the taps alone cannot tell them apart.
- **Speed breakers and potholes** both give jolts. The pillion's marker type or the camera tells
  them apart; with neither, a hazard is called a pothole. Over both rides the phone caught 14 of
  20 marked potholes and 48 of 59 speed breakers, but only 41 of 82 "other" bumps, which are
  smaller (`e1_by_type.csv`).
- **First rider gets no warning:** a hazard needs two rides (or a confident camera label) to confirm.
- **Rain:** not tested yet. Both rides were dry (the rider set "raining: no").
- **Camera on Indian roads:** at the threshold that keeps precision at 0.8, the camera model finds
  72 of 498 potholes in RDD2022 India val (car windshield view). It finds 60 of 88 on the
  motorbike test set, but that set shares near-duplicate scenes with training (31 % of images), so
  60 of 88 is an optimistic upper bound. The camera only adds a label; the motion sensor finds the hazard.
- **Night and rain camera labels:** the camera model fails on MWPD web photos. At the chosen
  threshold it finds 0 of 33 night potholes (22 images), 4 of 163 rain potholes (37 images) and
  18 of 819 daylight potholes. These are news and stock photos from other countries, not handlebar
  frames, so the gap is partly the photo style, not only the light or weather. The camera view of
  a handlebar phone in Chennai is not tested.
- **Rural roads:** not tested.
- **Scale of testing:** small. Two rides (10.41 km) on two nearby routes in Chennai, both after
  dark, one rider and one pillion. Day rides, more riders and more phone models are not tested.
- **Danger score** weights are a starting point, not fitted to crash data.
- **Crash cross-check:** planned with eDAR crash data in a pilot (`bumpahead import-crashes`). Not
  tested: no crash data has been imported, and BumpAhead never makes any up.

## 7. Demo and pitch links

- Code: https://github.com/theflighttechofficial/RoadAi-Building-better-roads-for-India
- Demo video (2 min): TODO(link): Google Drive, "Anyone with the link — Viewer"
- Pitch deck (PDF): TODO(link); source in [submission/deck.html](submission/deck.html)
- Idea document (PDF): TODO(link), source in [submission/idea.md](submission/idea.md)

## 8. Team

TODO(owner): names and who built what (team limit: 4). Trial volunteers who rode on test days:
TODO(owner), with their agreement. Development tools, including Claude Code, are credited in
[CREDITS.md](CREDITS.md).

## Related work

Phone-based pothole detection is known: Pothole Patrol (MIT, MobiSys 2008), Nericell (Microsoft
Research India, SenSys 2008) and Street Bump (City of Boston, 2011–2012). MapmyIndia's app gives
voice alerts for potholes and speed breakers, under a December 2021 MoU with MoRTH and IIT Madras,
and the BIMSTEC 2026 hackathon's "RoadWatch" problem asked for citizen reporting of road problems
([docs/evidence.md](docs/evidence.md) E7–E9). BumpAhead adds: two-rider
sensor confirmation; automatic expiry when riders pass without a jolt; direction-aware warnings
timed to speed; ranking by danger to riders; a measured behaviour change; an open feed for
existing systems; and privacy by design.
More, with sources: [docs/related-work.md](docs/related-work.md).

## More

[Pilot plan](docs/pilot-plan.md) · [Privacy](docs/privacy.md) ·
[Privacy and rider safety](docs/privacy-safety.md) · [Data feed](docs/data-feed.md) ·
[Evidence](docs/evidence.md) ·
[Ride-day checklist](docs/ride-day.md) · [Design decisions](docs/decisions.md) · [Credits](CREDITS.md)

## Licence

AGPL-3.0. See [LICENSE](LICENSE). Ultralytics YOLO is AGPL-3.0, so BumpAhead is too.
