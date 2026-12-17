# Further steps

Hand-over note for continuing BumpAhead on another PC. Written 16 Dec 2026, after the camera model
was trained on the HP Omen (RTX 5050 Laptop GPU).

## Where things stand

- **Camera model: done.** YOLO11n and YOLO26n were trained on RDD2022 India and China_MotorBike
  (public data only, decision D16). YOLO26n is used: `ml/weights/bumpahead_camera.pt`.
- **Camera results: done.** `eval/results/e2_*` files, with the summary in
  `eval/results/e2_summary.md`. They are written into the README (E2 row and "Where it fails"),
  `docs/evaluation.md` and `ml/README.md`.
- **Training curves:** `docs/training/<model>/` (loss and mAP per epoch, PR curve, confusion
  matrix, training settings).
- **Failure examples:** `docs/failures/camera/<model>/<test set>/` (`fp_*` false alarms,
  `miss_*` missed hazards).
- **MWPD night and rain tags:** rechecked at full size; 5 tags corrected.
- **Still open:** everything that needs real rides (E1, E3, E4, E5, data cost, trial), the deck,
  the video and the submission. See "What is left" below.

No more GPU work is needed. Come back to the RTX 5050 machine only to retrain the model (see
"Optional: retrain").

## Set up on a new PC

Needs Python 3.11 or newer and git.

```powershell
git clone <repo-url>
cd RoadAi-Building-better-roads-for-India
py scripts\tasks.py setup
py scripts\tasks.py test
```

`make` is not needed: every `make <target>` is `py scripts\tasks.py <target>`.

The camera model needs the ML extras. The CPU build of PyTorch is enough to run it:

```powershell
.venv\Scripts\python -m pip install -e ".[ml]"
```

### Not in git (only on the training PC)

| What | Where | Needed for |
|---|---|---|
| Prepared training images (about 10,000) | `ml/data/rdd_india/`, `ml/data/rdd_cmb/` | Retraining and re-scoring only |
| MWPD test images | `ml/data/mwpd/` | Re-scoring only |
| RDD2022 source zips | `D:\RDD2022_India.zip` (0.49 GB), `D:\RDD2022_China_MotorBike.zip` (0.18 GB) | Rebuilding `ml/data` |
| MWPD source zip | `data/external/mwpd/mwpd_v2.zip` (231 MB) | Rebuilding `ml/data/mwpd` |
| Full training run folders | `ml/runs/` | Nothing (the useful plots are in `docs/training/`) |
| ONNX model | `ml/weights/bumpahead_camera.onnx` | Rebuild with `.venv\Scripts\python ml\export.py --weights ml\weights\bumpahead_camera.pt` |

To retrain or re-score on another PC, copy the three zips (about 0.9 GB) to a USB drive, or
download them again (sources and DOIs are in `CREDITS.md`). Then rebuild the prepared data:

```powershell
.venv\Scripts\python ml\prepare_rdd2022.py --src <path>\RDD2022_India.zip --country India
.venv\Scripts\python ml\prepare_rdd2022.py --src <path>\RDD2022_China_MotorBike.zip --country China_MotorBike
.venv\Scripts\python ml\prepare_mwpd.py --src data\external\mwpd\mwpd_v2.zip
```

`prepare_mwpd.py` keeps the hand-checked tags already in `ml/data/mwpd_conditions.csv`.

## 1. Run the server, map and replay

```powershell
py scripts\tasks.py demo
```

This loads the demo rides, rebuilds the hazards and starts the server at http://localhost:8000.
Until real rides exist, the demo rides are SYNTHETIC and labelled as such. Leave the window open;
Ctrl+C stops it.

| URL | What it shows |
|---|---|
| http://localhost:8000/ | Homepage with live figures |
| http://localhost:8000/map.html | Hazard map and fix-first list (CSV and print) |
| http://localhost:8000/replay.html | Ride replay with spoken warnings (turn sound on) |
| http://localhost:8000/tests.html | JavaScript tests against the shared fixtures |
| http://localhost:8000/docs | API explorer |

## 2. Run the rider screen on a phone

Phone browsers give motion sensors and GPS only to HTTPS pages, so use a Cloudflare quick tunnel.

1. Install it once: `winget install --id Cloudflare.cloudflared`
2. Keep the server from step 1 running. In a second window, run:
   ```powershell
   cloudflared tunnel --url http://localhost:8000
   ```
3. On the phone, open `https://<printed-link>.trycloudflare.com/ride.html`.
4. Tap **Start**. Allow motion and location. Wait until GPS accuracy is 10 m or better.
5. No ride is needed for a quick test: walk with the phone, or shake it, and check that a jolt
   registers.
6. Anyone with the link can reach the server while the tunnel runs. Stop it with Ctrl+C when
   done.

Full guide, including the Sensor Logger app as a fallback: `docs/phone-testing.md`.

## 3. Try the camera model

The app's camera step (`bumpahead verify --session ID`) needs ride video, and none exists yet. To
try the model on any photo:

```powershell
.venv\Scripts\python -c "from bumpahead import verify; print(verify.yolo_detector()(r'C:\path\photo.jpg'))"
```

The output is a list of labels with confidences. `[]` means nothing passed the per-class threshold
(pothole 0.580, crack 0.587, from `eval/results/e2_thresholds.json`).

What to expect, from `eval/results/e2_operating.csv`:

- Motorbike view (China_MotorBike held-out): finds 60 of 88 potholes, 4 false alarms.
- Indian roads (RDD2022 India val, car view): finds 72 of 498 potholes at precision 0.8.
- MWPD web photos at night and in rain: finds 0 of 33 and 4 of 163.

So the camera is an extra label. The phone's motion sensor is the main detector, and the pitch
should say so.

## 4. Other commands

```powershell
py scripts\tasks.py test        # ruff and all tests; run before every commit
py scripts\tasks.py eval        # regenerate eval/results (E1, E3-E5 stay SYNTHETIC until real rides)
py scripts\tasks.py zip         # submission ZIP in dist\
.venv\Scripts\bumpahead --help  # all command-line tools
```

Rules that still apply (`CLAUDE.md`): every number in the README, docs, deck or video comes from a
file in `eval/results/`, else `TODO(result)`. `tests/test_docs_guard.py` fails if a doc quotes a
SYNTHETIC number.

## 5. Camera training pipeline (done; only to repeat it)

Needs the GPU PC, `ml/data` prepared (or the source zips) and about 3.5 hours.

```powershell
.venv\Scripts\python ml\pipeline.py                  # checks, data, both trainings, scoring, export, summary
.venv\Scripts\python ml\pipeline.py --from evaluate  # scoring only, no training
.venv\Scripts\python ml\pipeline.py --only evaluate,operating,report  # after changing MWPD tags
```

Details: `ml/HP_TRAINING.md`.

### Optional: retrain

Only worth it to raise the India pothole recall (72 of 498 found). Ideas, untested:

- a larger image size (`imgsz: 960` in `ml/configs/bumpahead.yaml`, then `--batch 8`);
- more epochs or a larger model (YOLO11s). This is slower on a phone, so measure the CPU time
  again with `ml/export.py`.

### Optional: score the previous Road-AI model

Copy its weights to `ml/weights/baselines/roadai_may2026_best.pt`, then run
`ml\pipeline.py --from evaluate`. This needs `ml/data`, so do it on the training PC. A GPU is not
needed.

## Ride 1 (17 Dec 2026)

One real ride, 17.5 min and 5.9 km, recorded through the Cloudflare tunnel. Results were written by
`bumpahead eval` with `data_source=real`: `eval/results/e1_bumps.csv`, `e1_by_type.csv`,
`data_cost.csv`, `trial_summary.csv` and `summary.md`. They are not yet in the README: wait for more
rides, then fill E1 and data cost from those files.

Things to know about this ride:

- It ran in `ride` mode at the **Rider** privacy level, so no GPS route was sent. E3, E4 and E5 stay
  empty, and the E4 and E5 charts are still the old SYNTHETIC ones.
- Two aborted starts (19:40 and 19:41, one tap, no Stop) came from a different browser. They count in
  E1 as one missed bump, and they make `trial_summary.csv` report 2 riders.
- The raw ride is only in `data/bumpahead.db` on the laptop, with a copy in
  `data/bumpahead_backup_2026-12-17.db`. Neither is in git (`*.db` is ignored), because the bump
  positions show where the ride went. To carry it to another PC, copy the backup file by USB and
  rename it to `data/bumpahead.db`.

Next ride: choose the **Field-trial** level and `collect` mode with a pillion tapping MARK (the rider
never touches the phone while moving). Then ride the same route in `ride` and `ride_control` modes,
alternating, and run `.venv\Scripts\bumpahead eval` again.

## What is left (PLAN.md sections 8 and 9)

1. **Real rides.** This is the biggest gap: E1, E3, E4, E5, data cost and the trial are all
   `TODO(result)`. The options are in `docs/risks.md` (A1): someone else rides with the phone,
   the owner rides as pillion, or a measured walk of a route. Without rides, say "not tested".
2. **Field log:** walk one route and log the potholes (`docs/field-log-howto.md`).
3. **Deck and video script:** `submission/deck_outline.md`, `submission/video_script.md`. Use only
   numbers from `eval/results/`.
4. **Idea document:** `submission/idea.md`, then `python scripts/export_idea.py` for the PDF.
5. **Package:** `py scripts\tasks.py zip`, then check what the ZIP in `dist\` contains.
6. **Submit:** work through `submission/checklist.md` (no `TODO(...)` left, links checked in an
   incognito window).
