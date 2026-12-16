# Training the camera model on the HP Omen

How to train BumpAhead's camera model on the HP Omen (RTX 5050 laptop GPU, 8 GB, CUDA 12.8). Do
not train on the Dell: it has no NVIDIA GPU.

Every command runs from the repository root in **PowerShell**. Everything except the training
itself was set up and checked on 16 Dec 2026 (decisions D16 and D17), so the steps below are mostly
"check and run".

## What is already done on this machine

| Item | State |
|---|---|
| `.venv` with PyTorch 2.11.0+cu128 and Ultralytics 8.4.240 | Installed; `torch.cuda.is_available()` is True on the RTX 5050 |
| RDD2022 release zip | `D:\RDD2022.zip`, MD5 checked against figshare |
| RDD2022 India and China_MotorBike | Prepared in `ml/data/rdd_india/` and `ml/data/rdd_cmb/` |
| MWPD v2 (night and rain test only) | `data/external/mwpd/mwpd_v2.zip`, prepared in `ml/data/mwpd/` |
| Training mix | `ml/data/train_mix.yaml`: India train + China_MotorBike train; validation = India val |
| Smoke test | 1 epoch of YOLO11n and YOLO26n on 5 % of the data ran on the GPU |

See `ml/DATASET_CARD.md` for what each dataset is and what it cannot show.

## 1. Before you start (5 minutes)

- Plug in the charger. Windows power mode: **Best performance**. Lid open.
- Close games, Steam and browsers with many tabs (`nvidia-smi` lists GPU users).
- Optional but faster: add `D:\RoadAi-Building-better-roads-for-India\ml\data` to the Windows
  Security exclusions (Virus & threat protection > Exclusions). Ultralytics warned about slow image
  reads during the smoke test; real-time scanning of thousands of JPEGs is a likely cause.
- Free disk: at least 20 GB on D: (`cache: disk` writes decoded images, about 10 GB).

## 2. Check (1 minute)

```powershell
.venv\Scripts\python ml\pipeline.py --only preflight
```

It writes `ml/preflight.json` and stops with a clear message if the GPU, a package, a dataset,
disk space or a base model is missing. Fix what it says, then run it again.

## 3. Train and evaluate: one command

```powershell
.venv\Scripts\python ml\pipeline.py
```

or `powershell -ExecutionPolicy Bypass -File ml\overnight.ps1`, which runs the same thing.

It runs, in order: checks, data preparation (skipped when already done), **R1 YOLO11n**, **R2
YOLO26n**, evaluation, thresholds, model choice, ONNX export with CPU timing, and a summary. Each
training run is up to 100 epochs and stops early after 25 epochs without improvement. In the
16 Dec trial an epoch took about 2 minutes once the data was warm, so plan **about 7 to 8 hours**
for both runs (an estimate, not a measurement of the full run). Start it in the evening.

Everything logs to `ml/logs/pipeline_<time>.log`. Each run's per-epoch numbers are in
`ml/runs/<name>/results.csv`.

### What you get

| File | What it is |
|---|---|
| `ml/weights/bumpahead_yolo11n.pt`, `bumpahead_yolo26n.pt` (+ `.json`) | Best weights of each run with metadata (git commit, versions, GPU, settings, minutes, dataset counts) |
| `ml/runs_index.csv` | One row per finished run, with the weights' SHA256 |
| `eval/results/e2_vision.csv` | mAP50, mAP50-95, precision, recall per class and test set, for both models and the Road-AI baseline (if its file is present) |
| `eval/results/e2_thresholds.json` | Per-class confidence thresholds (precision of at least 0.8 on validation) |
| `eval/results/e2_operating.csv` | TP, FP, FN, precision and recall at those thresholds, per test set |
| `docs/failures/camera/<model>/<split>/` | The 12 most confident false positives and 12 misses per RDD2022 test set |
| `ml/weights/bumpahead_camera.pt` (+ `.json`) | The chosen model and why; the default for `bumpahead verify` |
| `ml/weights/bumpahead_camera.onnx`, `eval/results/e2_latency.csv` | ONNX model and its CPU speed on this machine |
| `eval/results/e2_summary.md` | All of the above in tables, generated, nothing typed by hand |

## 4. If something goes wrong

| Problem | What to do |
|---|---|
| "CUDA out of memory" | `.venv\Scripts\python ml\pipeline.py --batch 8`. If that fails too, add `--imgsz 512` to `ml/configs/bumpahead.yaml` and note it in `docs/decisions.md` (a smaller image size changes the results) |
| Data loader hangs (Windows) | Set `workers: 2` (or `0`) in `ml/configs/bumpahead.yaml` |
| Only one run finished | The pipeline goes on with the next run and evaluates whatever finished. Report the run that exists and say which failed |
| Training stopped midway (power, crash) | `.venv\Scripts\python -m ultralytics train resume model=ml\runs\<name>\weights\last.pt`, then copy `best.pt` to `ml\weights\bumpahead_<model>.pt` and run `.venv\Scripts\python ml\pipeline.py --from evaluate` |
| Only evaluation needs redoing | `.venv\Scripts\python ml\pipeline.py --from evaluate` |
| Night and rain tags changed | Edit `ml/data/mwpd_conditions.csv`, run `.venv\Scripts\python ml\prepare_mwpd.py --conditions-only`, then `--from evaluate` |

## 5. Check the night and rain tags (10 minutes, before you quote them)

Open `ml/data/mwpd_review.html` in a browser. It shows every MWPD test image, darkest first, with
its file name. In `ml/data/mwpd_conditions.csv`, check the `light` column (day, twilight, night)
and the `rain` column (y or n). Claude filled them from thumbnails (see `tag_source`). Then:

```powershell
.venv\Scripts\python ml\prepare_mwpd.py --conditions-only
.venv\Scripts\python ml\pipeline.py --from evaluate
```

## 6. The Road-AI baseline (optional)

`ml/weights/baselines/roadai_may2026_best.pt` is not on this machine. Copy it from the Dell to that
path before step 3 if you want the "previous baseline" rows in E2. Without it, the pipeline skips
those rows.

## 7. Bring the results back to the Dell

Copy these into the repository on the Dell (USB stick or your own Git push):

- `ml/weights/bumpahead_*.pt` and their `.json` files, `ml/weights/bumpahead_camera.onnx`
- `ml/runs_index.csv`, `ml/data/*_summary.json`, `ml/data/mwpd_conditions.csv`
- `eval/results/e2_*` and `docs/failures/camera/`

Then, on the Dell:

```powershell
.venv\Scripts\python ml\export.py --weights ml\weights\bumpahead_camera.pt   # Dell CPU timing
py scripts\tasks.py test
```

The README's E2 row quotes the Dell timing, because `bumpahead verify` runs there.
