# Training the camera model on the HP Omen

A step-by-step guide for training BumpAhead's YOLO11n model on the HP Omen (RTX 5050 laptop GPU,
CUDA 12.8). Do not train on the Dell: it has no NVIDIA GPU.

Every command runs from the repository root in **PowerShell**. Lines that start with `#` are notes.

## 0. What you need

| Item | Amount |
|---|---|
| Free disk space | at least **35 GB**: 13.3 GB for the RDD2022 zip, about 2 GB for the India subset in YOLO format, about 5 GB for PyTorch and CUDA libraries, the rest for runs and safety. Delete the zip after step 3 to win back 13 GB |
| Time | Download: 1–3 h depending on the connection. Preparation: about 10 min. Training: TODO(result) — note the real time in `ml/weights/bumpahead_yolo11n.json` |
| Power | Laptop on the charger, power mode "Performance", lid open (thermal throttling is real on laptops) |
| NVIDIA driver | A recent driver that supports CUDA 12.8 (RTX 50-series cards need it). `nvidia-smi` must work |

## 1. Check the GPU and driver

```powershell
nvidia-smi
```

You should see the RTX 5050 and a "CUDA Version" of 12.8 or higher in the top right corner. If the
command is not found, install the latest Game Ready or Studio driver from nvidia.com and reboot.

## 2. Set up Python and PyTorch with CUDA 12.8

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip

# PyTorch built for CUDA 12.8. Install it BEFORE Ultralytics, or pip pulls a CPU-only build.
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128

# BumpAhead with the ML extras (Ultralytics, OpenCV, ONNX)
pip install -e ".[dev,ml]"

# Check: must print True and the GPU name
python -c "import torch; print(torch.cuda.is_available(), torch.cuda.get_device_name(0))"
```

If the last line prints `False`: `pip uninstall -y torch torchvision`, then run the cu128 install
line again. RTX 50-series (Blackwell) GPUs need a CUDA 12.8 build; older builds will not run on them.

## 3. Download and prepare RDD2022 India

RDD2022 is one zip of 13.3 GB on figshare. There is no India-only download, but the script reads
the India files straight out of the zip, so you never extract the other countries.

```powershell
# Download (or use a browser): https://doi.org/10.6084/m9.figshare.21431547
curl.exe -L -o D:\RDD2022.zip https://ndownloader.figshare.com/files/38030910

# Optional integrity check against the md5 published by figshare: b62bd51d2ffcfaa76c60f234f0cc2bb3
certutil -hashfile D:\RDD2022.zip MD5

python ml/prepare_rdd2022.py --src D:\RDD2022.zip
```

This writes `ml/data/rdd_india/` (images and YOLO labels, 85 % train, 15 % val, seed 42),
`ml/data/rdd_india.yaml` and `ml/data/rdd_india_summary.json` (counts per split and class). Keep
the summary: the README and the evaluation doc quote it.

Before you publish anything trained on RDD2022, read the licence on the figshare page and write
it into `CREDITS.md` (the figshare API record does not state one: see the blocker in the final report).

## 4. Train

```powershell
python ml/train.py
```

Settings come from `ml/configs/bumpahead.yaml`: YOLO11n, 640 px, 60 epochs, batch 16, seed 42,
early stop after 15 epochs without improvement. Ultralytics downloads `yolo11n.pt` (about 6 MB) on
first use.

When it finishes you get:

- `ml/weights/bumpahead_yolo11n.pt`: the best weights (about 5–6 MB, small enough to commit)
- `ml/weights/bumpahead_yolo11n.json`: run metadata (git commit, versions, GPU, settings, minutes)
- `ml/runs/bumpahead_yolo11n/`: the full Ultralytics run (curves, confusion matrix); not committed

### If you get "CUDA out of memory"

The RTX 5050 laptop GPU has 8 GB. Try these in order, one at a time:

1. `python ml/train.py --batch 8`
2. `python ml/train.py --batch 8 --imgsz 512`
3. `python ml/train.py --batch 4 --imgsz 512`

Close games, browsers with many tabs and other GPU users first (`nvidia-smi` lists them). Write the
setting that worked into `docs/decisions.md`: a smaller image size changes the results.

### If the data loader hangs or crashes on Windows

`python ml/train.py --workers 2`, and if that still hangs, `--workers 0`.

### If training stops midway

Ultralytics can resume: `yolo train resume model=ml/runs/bumpahead_yolo11n/weights/last.pt`.
Then copy `best.pt` to `ml/weights/bumpahead_yolo11n.pt` by hand and note it in `docs/decisions.md`.

## 5. Evaluate (E2)

```powershell
python ml/evaluate.py
```

This writes `eval/results/e2_vision.csv`: precision, recall, mAP50 and mAP50-95 per class on the
RDD2022 India val split, on each Chennai condition set that exists (see step 6), and for the old
Road-AI model on the pothole class (labelled "previous baseline").

## 6. Chennai test sets (after the field rides)

```powershell
# Frames around each bump event of a ride (needs the session JSON and its video)
python ml/extract_frames.py --video ride1.webm --session bumpahead-<id>.json --out ml/data/frames/day
```

Label the frames in Label Studio or CVAT (classes `pothole`, `crack`; `speed_breaker` only if there
are enough), export in YOLO format to `ml/data/chennai_raw/day/` (also `night/`, `rain/`), then:

```powershell
python ml/prepare_chennai.py
python ml/evaluate.py
```

## 7. Label the field rides and export

```powershell
bumpahead verify --session <session-id>               # uses the uploaded video
bumpahead verify --session <id> --video ride.mp4 --offset-seconds 1.4   # video from another phone
python ml/export.py                                   # optional ONNX for the roadmap
```

## 8. Bring the results back to the Dell

Copy these into the repository on the Dell (USB stick or the owner's own Git push):

- `ml/weights/bumpahead_yolo11n.pt` and `ml/weights/bumpahead_yolo11n.json`
- `ml/data/rdd_india_summary.json` and `ml/data/rdd_india.yaml`
- `eval/results/e2_vision.csv`

Then run `make test` on the Dell.
