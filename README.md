# BumpAhead: a pothole early-warning network for two-wheeler riders

BumpAhead turns the phones riders already carry into a pothole early-warning network. Phones feel
potholes. The map confirms them across riders. Riders behind get a voice warning in Tamil or
English early enough to slow down. The city gets a fix-first list ranked by danger to riders.

![Homepage](docs/screenshots/index-1440.png)

> **Status:** Road Safety Hackathon 2027 entry (CoERS + RBG Labs, IIT Madras). The software is
> complete and tested. Field results are pending the test rides: every result below is
> `TODO(result)` until it comes from a file in `eval/results/` produced by `make eval` on real rides.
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

Evidence: TODO(cite): share of road deaths that were two-wheeler occupants and the pothole crash and
death figures, verified against the MoRTH *Road Accidents in India* tables (table numbers to be
quoted). Field evidence from our route: TODO(result) from `eval/field_log.csv` (N potholes on an
X km route, depths, photos).

## 2. Solution overview

Three roles, one system:

| Role | Who | What they get |
|---|---|---|
| Rider phone | Any two-wheeler rider with a handlebar mount | A web app (no install) that feels jolts and speaks a short warning before known hazards. The rider never touches it while moving |
| Hazard map | One small server | Jolts from many riders merged into hazards; confirmed by a second rider; retired when riders pass without a jolt |
| City output | Ward engineers, fleet managers | A fix-first list ranked by danger to two-wheelers, with location, evidence and photo |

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
  CAM[Ride video] -.-> VER[Camera check, YOLO11n] -.-> DB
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
`rebuild`, `calibrate --session ID`, `verify --session ID`, `eval [all|e1|e3|e4|e5]`, `report`,
`seed-demo`, `serve`, `demo`. The camera model is trained on a GPU machine: [ml/HP_TRAINING.md](ml/HP_TRAINING.md).

## 5. Data and components

| Item | Use | Licence |
|---|---|---|
| Our rides on a Chennai route | Hazards, E1, E3–E5 | Own data; anonymous device id, 200 m trimmed at each end |
| `eval/field_log.csv` | Potholes measured on foot (E3 ground truth) | Own data ([how to fill it](docs/field-log-howto.md)) |
| RDD2022, India subset: 9,665 images, 7,706 labelled (Arya et al., 2022) | Camera model training and validation | TODO(licence): see [CREDITS.md](CREDITS.md) |
| Ultralytics YOLO11n | Camera model | AGPL-3.0 |
| OpenStreetMap | Map tiles and the demo road shape | ODbL |

Hardware per rider:

| Item | Cost |
|---|---|
| The rider's own Android phone or iPhone | ₹0 extra |
| Rigid handlebar mount | TODO(cost): the price actually paid for the mount used in testing |
| Earphone (optional, for noisy roads) | TODO(cost) |

Server: one small virtual machine or a free hosting tier for a pilot corridor. A jolt is under
100 bytes and a 1 Hz GPS track a few kB per km. Full credits: [CREDITS.md](CREDITS.md).

## 6. Results

All numbers come from `eval/results/` (`make eval`). Protocols: [docs/evaluation.md](docs/evaluation.md).

| ID | Question | Result |
|---|---|---|
| E1 | Does the phone find the jolts the pillion marks? | Precision TODO(result), recall TODO(result), F1 TODO(result); N rides TODO(result), day vs night |
| E2 | Does the camera model label potholes and cracks? | mAP50 TODO(result) on RDD2022 India val; Chennai day / night / rain TODO(result); previous baseline TODO(result) |
| E3 | Does the map match potholes measured on foot? | Found TODO(result) of N logged potholes; median position error TODO(result) m |
| E4 | Do warnings come early enough? | Median lead time TODO(result) s at 30 / 40 / 50 km/h; false warnings per km TODO(result) |
| E5 | Do warned riders slow down more? | Mean extra speed drop TODO(result) km/h, 95 % CI TODO(result), N TODO(result) hazards |

### Where it fails

Known limits, to be filled with numbers from the rides:

- **Slow traffic:** below 8 km/h nothing is detected or warned (by design: it ignores walking and
  stop-go traffic). Potholes in jams are missed.
- **GPS error** under flyovers, in narrow streets and near tall buildings: hazards shift by several
  metres and the left/right hint is dropped when accuracy is worse than 8 m. TODO(result) from E3.
- **Loose mounts** shake and cause false jolts. A rigid mount is required. TODO(result) from E1.
- **Speed breakers and potholes** both give jolts. Without the camera both are "pothole".
- **First rider gets no warning:** a hazard needs two rides (or a confident camera label) to confirm.
- **Rain:** TODO(result), or "not tested in rain" if no rain fell during testing.
- **Night camera labels:** TODO(result) from the Chennai night split.
- **Rural roads:** not tested.
- **Scale of testing:** TODO(result) riders, TODO(result) phone models, one route in Chennai.
- **Danger score** weights are a starting point, not fitted to crash data.

## 7. Demo and pitch links

- Demo video (2 min): TODO(link): Google Drive, "Anyone with the link — Viewer"
- Pitch deck (PDF): TODO(link)
- Idea document (PDF): TODO(link), source in [submission/idea.md](submission/idea.md)

## 8. Team

TODO(owner): names and who built what. Development tools, including Claude Code, are credited in
[CREDITS.md](CREDITS.md).

## Related work

Phone-based pothole detection is known: Pothole Patrol (MIT, 2008), Nericell (Microsoft Research
India, 2008) and Street Bump (City of Boston). BumpAhead adds speed-timed, direction-aware warnings
back to riders, a map that heals itself from clean passes, and a measured behaviour test.
More, with sources: [docs/related-work.md](docs/related-work.md).

## More

[Pilot plan](docs/pilot-plan.md) · [Privacy and rider safety](docs/privacy-safety.md) ·
[Ride-day checklist](docs/ride-day.md) · [Design decisions](docs/decisions.md) · [Credits](CREDITS.md)

## Licence

AGPL-3.0. See [LICENSE](LICENSE). Ultralytics YOLO is AGPL-3.0, so BumpAhead is too.
