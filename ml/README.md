# ml/ — the optional camera layer

BumpAhead works without a camera. The camera model only adds a label ("pothole" or "crack") and a
photo to hazards found by the motion sensor, and a confident label can confirm a hazard after one
ride (`CAMERA_CONFIRM_CONF` in `bumpahead/config.py`).

| File | What it does |
|---|---|
| `prepare_rdd2022.py` | RDD2022 India (from the 13.3 GB zip) to YOLO format; D00/D10/D20 to `crack`, D40 to `pothole`; seed 42, 85/15 split |
| `prepare_chennai.py` | Owner-labelled Chennai frames to day / night / rain test sets |
| `extract_frames.py` | Frames from ride videos for labelling (every N s, or around bump events) |
| `train.py` | YOLO11n training with `configs/bumpahead.yaml`; writes weights and run metadata |
| `evaluate.py` | E2: writes `eval/results/e2_vision.csv` |
| `export.py` | ONNX export (roadmap: on-phone inference) |
| `HP_TRAINING.md` | Step-by-step guide for the GPU machine |

Install the extras on the GPU machine only: `pip install -e ".[ml]"` (after the CUDA build of
PyTorch, see `HP_TRAINING.md`).

## Data

RDD2022 India: 9,665 images, of which 7,706 in `India/train` have labels and 1,959 in `India/test`
have none (counted from `File_List_CRDDC_RDD2022.txt` published with the dataset). Validation is a
fixed 15 % of `India/train`. Per-class box counts are written to `ml/data/rdd_india_summary.json`
when the script runs.

## Results

TODO(result): filled from `eval/results/e2_vision.csv` after training on the HP Omen.
