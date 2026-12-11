# BumpAhead: a pothole early-warning network for two-wheeler riders

BumpAhead turns the phones riders already carry into a pothole early-warning network. Phones feel
potholes. The map confirms them across riders. Every rider behind gets a voice warning in Tamil or
English early enough to slow down. The city gets a fix-first list ranked by danger to riders.

> **Status:** work in progress for the Road Safety Hackathon 2027 (CoERS + RBG Labs, IIT Madras).
> Sections marked `TODO` are filled as milestones in [PLAN.md](PLAN.md) finish. Every result
> number will come from files in `eval/results/`. No result is reported before it is measured.

**Lineage:** BumpAhead is a ground-up rebuild in the same repository as the owner's earlier Road-AI
project (2026), a camera-based road damage detector. No Road-AI code is carried over. The Road-AI
code stays in the git history (last Road-AI commit: `97e657f`). Its trained weights are kept locally in
`ml/weights/baselines/` (not committed) and are used only as a comparison baseline.

## 1. Theme and problem

**Theme 02 — Protecting Two-Wheeler Riders and Pedestrians.** Road users protected: two-wheeler riders
and pillion passengers.

Potholes and unmarked speed breakers throw two-wheeler riders off balance. The risk is worst at night,
and when rainwater fills a pothole so the rider cannot judge its depth. Riders get no warning. Cities
learn about potholes slowly through complaints, so the same hazard keeps injuring riders for weeks.

Two-wheeler occupants were 46.2% of road deaths in India in 2024 (hackathon brief, citing MoRTH).
TODO: pothole crash and death figures, verified against the MoRTH *Road Accidents in India 2023* table.

## 2. Solution overview

Three roles, one system:

1. **Rider phone (sensing and warning).** A phone in a handlebar mount runs the BumpAhead web app. It
   detects sharp vertical jolts and tags them with GPS position, speed and heading. When the rider
   approaches a confirmed hazard, it plays a short voice warning, timed to the rider's speed.
2. **Hazard map (server).** Merges jolts from many riders into hazards. A hazard is confirmed once at
   least two separate rides hit it. It is retired when riders pass the spot without a jolt.
3. **City output.** A fix-first list sorted by danger to riders.

## 3. How it works

TODO (M6): architecture diagram. Algorithms: [docs/algorithms.md](docs/algorithms.md).

## 4. Setup and run

Requirements: Python 3.11 or newer. Docker is optional.

```bash
make setup     # create .venv and install
make test      # run the tests
make demo      # demo database + server at http://localhost:8000
```

Docker: `docker compose up`, then open http://localhost:8000.

`make demo` loads the real sample rides in `data/sample/`. Until those exist it loads clearly
labelled SYNTHETIC rides (`bumpahead seed-demo`) so the map, fix-first list and replay can be tried.
Pages to open:

- http://localhost:8000/replay.html — replay a ride and hear the warnings (sound on)
- http://localhost:8000/map.html — hazard map and fix-first list
- http://localhost:8000/ride.html — the rider screen (needs a phone over HTTPS)
- http://localhost:8000/tests.html — checks the JavaScript mirrors against the shared fixtures

Command line (`bumpahead --help`): `init-db`, `import-session`, `import-sensorlogger`, `rebuild`,
`report`, `seed-demo`, `serve`, `demo`.

Windows without `make`:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python -m pip install -e ".[dev,eval]"
.venv\Scripts\python -m pytest -q
.venv\Scripts\bumpahead demo
```

Phone testing over HTTPS: see [docs/phone-testing.md](docs/phone-testing.md).

## 5. Data or components

TODO (M4, M6): datasets with licences, phone and mount cost table. See [CREDITS.md](CREDITS.md).

## 6. Results

TODO(result): E1–E5 tables, conditions, N, and where BumpAhead fails. Protocols are in
[PLAN.md](PLAN.md), Section 7.

## 7. Demo and pitch links

TODO: Google Drive links to the demo video and pitch deck.

## 8. Team

TODO: team members and who built what. Development tools are credited in [CREDITS.md](CREDITS.md).

## Licence

AGPL-3.0. See [LICENSE](LICENSE). Ultralytics YOLO is AGPL-3.0, so BumpAhead is too.
