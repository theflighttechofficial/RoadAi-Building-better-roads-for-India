# ml/ — the optional camera layer

BumpAhead works without a camera. The camera model only adds a label ("pothole" or "crack") and a
photo to hazards found by the motion sensor, and a confident label can confirm a hazard after one
ride (`CAMERA_CONFIRM_CONF` in `bumpahead/config.py`).

| File | What it does |
|---|---|
| `pipeline.py` | One command for everything: checks, data, R1 YOLO11n, R2 YOLO26n, E2, thresholds, model choice, ONNX, summary |
| `prepare_rdd2022.py` | RDD2022 India or China_MotorBike to YOLO format; D00/D10/D20 to `crack`, D40 to `pothole`; split in blocks of 50 file names |
| `prepare_mwpd.py` | MWPD v2 as a night and rain test set (never trained on), with condition tags |
| `prepare_chennai.py` | Owner-labelled Chennai frames to day / night / rain test sets (if frames ever exist) |
| `extract_frames.py` | Frames from ride videos for labelling (every N s, or around bump events) |
| `train.py` | Training with `configs/bumpahead.yaml`; `--model yolo11n.pt` or `yolo26n.pt`; writes weights, metadata and `runs_index.csv` |
| `evaluate.py` | E2 mAP per class and test set: `eval/results/e2_vision.csv` |
| `operating_point.py` | Per-class thresholds (precision of at least 0.8 on validation), P/R per test set, failure gallery |
| `select_model.py` | Copies the best model to `weights/bumpahead_camera.pt` (the `verify` default) |
| `export.py` | ONNX export and CPU timing: `eval/results/e2_latency.csv` |
| `DATASET_CARD.md` | What each dataset is, how it is split, and what it cannot show |
| `HP_TRAINING.md` | Step-by-step guide for the GPU machine |

Install the extras on the GPU machine only: `pip install -e ".[ml]"` (after the CUDA build of
PyTorch, see `HP_TRAINING.md`).

## Data

Public data only (decisions D16, D17). Details and counts: `DATASET_CARD.md`.

- **RDD2022 India**: training and validation (car windshield view).
- **RDD2022 China_MotorBike**: 70 % training, 30 % held-out test (motorbike view).
- **MWPD v2**: night and rain test only; never trained on, never committed.

## Results

Trained on 16 Dec 2026 on the HP Omen (RTX 5050 Laptop GPU): YOLO11n in 88 min, YOLO26n in
102 min (`ml/runs_index.csv`). YOLO26n is used (`weights/bumpahead_camera.pt`), picked on India val pothole mAP50 (0.434 vs
0.409); the two tie on the motorbike set (0.9052 vs 0.9048).

`python ml/leakage_check.py` checks for near-duplicate images between train and held-out
(pHash, Hamming distance 6 or less). It found 188 of 600 China_MotorBike held-out images (31.3 %)
and 94 of 1,200 India val images (7.8 %) with a near-duplicate in train (`eval/results/e2_leakage.csv`),
and writes the clean subsets scored below (D18).

| Test set | Pothole mAP50 (N boxes) | Crack mAP50 (N boxes) |
|---|---|---|
| RDD2022 India val, 1,200 images (headline) | 0.434 (498) | 0.514 (517) |
| RDD2022 India val, clean subset, 674 images | 0.353 (214) | 0.478 (259) |
| China_MotorBike held-out, 600 images (optimistic upper bound, sequence leakage possible) | 0.905 (88) | 0.886 (1,375) |
| China_MotorBike held-out, clean subset, 284 images | 0.872 (46) | 0.875 (631) |
| MWPD all / night / rain (web photos, test only) | 0.061 (865) / 0.054 (33) / 0.076 (163) | no crack labels |

Full tables, thresholds and intervals: `eval/results/e2_summary.md` and
[docs/evaluation.md](../docs/evaluation.md). Failure examples: `docs/failures/camera/`.
