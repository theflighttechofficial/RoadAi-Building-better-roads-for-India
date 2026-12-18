"""E2: camera model accuracy per class and split. Writes eval/results/e2_vision.csv.

Splits (each one that has been prepared):
- rdd_india_val: RDD2022 India validation blocks (car windshield view).
- rdd_cmb_val: RDD2022 China_MotorBike held-out blocks (camera on a motorbike: the closest public
  match to a handlebar view).
- rdd_*_clean: the same held-out images minus those with a near-duplicate in train
  (ml/leakage_check.py, decision D18). These are the leakage-free numbers.
- mwpd_*: MWPD v2, never trained on: all images, the automatic dark guess, and the human-tagged
  night / twilight / day / rain subsets once ml/data/mwpd_conditions.csv is filled. MWPD has
  pothole boxes only, so only the pothole row is reported for it.
- chennai_{day,night,rain}: own handlebar frames, if they ever exist.

Models: every trained BumpAhead model
(ml/weights/bumpahead_*.pt, for example YOLO11n and YOLO26n), and the old Road-AI model
(ml/weights/baselines/roadai_may2026_best.pt) labelled "previous baseline". The baseline was
trained on an India road-damage set of unknown make-up, so it may have seen RDD2022 India images:
treat its rdd_india_val row as optimistic.

The baseline has different classes (3 crack types, "other corruption", "Pothole"), so it is only
scored on pothole: its "Pothole" class against our pothole boxes, through a temporary copy of
each split whose labels keep pothole boxes only.

    python ml/evaluate.py                         # all ml/weights/bumpahead_*.pt
    python ml/evaluate.py --weights ml/weights/bumpahead_yolo26n.pt [--device 0]
"""

from __future__ import annotations

import argparse
import csv
import shutil
import tempfile
from pathlib import Path

ML = Path(__file__).resolve().parent
ROOT = ML.parent
OUT = ROOT / "eval" / "results" / "e2_vision.csv"
BASELINE = ML / "weights" / "baselines" / "roadai_may2026_best.pt"
COLUMNS = [
    "model",
    "split",
    "class",
    "images",
    "instances",
    "precision",
    "recall",
    "map50",
    "map50_95",
    "data_source",
    "note",
]


SPLIT_FILES = {
    "rdd_india_val": "rdd_india.yaml",
    "rdd_cmb_val": "rdd_cmb.yaml",
    "rdd_india_clean": "rdd_india_clean.yaml",
    "rdd_cmb_clean": "rdd_cmb_clean.yaml",
    "mwpd_all": "mwpd_all.yaml",
    "mwpd_dark_auto": "mwpd_dark_auto.yaml",
    "mwpd_day": "mwpd_day.yaml",
    "mwpd_twilight": "mwpd_twilight.yaml",
    "mwpd_night": "mwpd_night.yaml",
    "mwpd_rain": "mwpd_rain.yaml",
    "chennai_day": "chennai_day.yaml",
    "chennai_night": "chennai_night.yaml",
    "chennai_rain": "chennai_rain.yaml",
}


def splits(data_dir: Path | None = None) -> dict[str, Path]:
    """Split name -> dataset YAML, for every split that has been prepared."""
    d = data_dir or ML / "data"
    return {k: d / f for k, f in SPLIT_FILES.items() if (d / f).exists()}


def val_images(cfg: dict) -> list[Path]:
    """Validation images of a dataset YAML: a folder, or a .txt list of image paths."""
    base = Path(cfg["path"])
    val = base / cfg["val"]
    if val.suffix == ".txt":
        return [
            Path(ln.strip()) for ln in val.read_text(encoding="utf-8").splitlines() if ln.strip()
        ]
    return sorted(p for p in val.glob("*") if p.suffix.lower() in (".jpg", ".jpeg", ".png"))


def label_for(img: Path) -> Path:
    """YOLO label path for an image (Ultralytics rule: last /images/ -> /labels/, .txt)."""
    parts = list(img.parts)
    i = len(parts) - 1 - parts[::-1].index("images")
    parts[i] = "labels"
    return Path(*parts).with_suffix(".txt")


def read_yaml(path: Path) -> dict:
    """Tiny reader for the dataset YAMLs written by the prepare scripts."""
    cfg: dict = {"names": {}}
    in_names = False
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("#") or not line.strip():
            continue
        if line.startswith("names:"):
            in_names = True
            continue
        if in_names and line.startswith("  "):
            k, v = line.strip().split(":", 1)
            cfg["names"][int(k)] = v.strip()
            continue
        in_names = False
        k, v = line.split(":", 1)
        cfg[k.strip()] = v.strip()
    return cfg


def rows_from(
    metrics, model: str, split: str, only: set[str] | None, note: str = "", n_images: int | str = ""
) -> list[dict]:
    names = metrics.names
    rows = []
    nt = getattr(metrics, "nt_per_class", None)
    for i, c in enumerate(metrics.ap_class_index):
        name = names[int(c)]
        if only and name not in only:
            continue
        p, r, m50, m = metrics.box.class_result(i)
        rows.append(
            {
                "model": model,
                "split": split,
                "class": name,
                "images": n_images,
                "instances": int(nt[int(c)]) if nt is not None else "",
                "precision": round(float(p), 4),
                "recall": round(float(r), 4),
                "map50": round(float(m50), 4),
                "map50_95": round(float(m), 4),
                "data_source": "real",
                "note": note,
            }
        )
    if not only:
        rows.append(
            {
                "model": model,
                "split": split,
                "class": "all",
                "images": "",
                "instances": "",
                "precision": round(float(metrics.box.mp), 4),
                "recall": round(float(metrics.box.mr), 4),
                "map50": round(float(metrics.box.map50), 4),
                "map50_95": round(float(metrics.box.map), 4),
                "data_source": "real",
                "note": note,
            }
        )
    return rows


def pothole_only_copy(data_yaml: Path, baseline_names: dict[int, str], tmp: Path) -> Path:
    """Copy a split with pothole boxes relabelled to the baseline's "Pothole" class id."""
    cfg = read_yaml(data_yaml)
    ours = {v: k for k, v in cfg["names"].items()}["pothole"]
    theirs = {v.lower(): k for k, v in baseline_names.items()}["pothole"]
    out = tmp / data_yaml.stem
    (out / "images").mkdir(parents=True)
    (out / "labels").mkdir(parents=True)
    for img in val_images(cfg):
        shutil.copy2(img, out / "images" / img.name)
        lab = label_for(img)
        lines = lab.read_text(encoding="utf-8").splitlines() if lab.exists() else []
        keep = [
            " ".join([str(theirs), *ln.split()[1:]])
            for ln in lines
            if ln.split() and int(ln.split()[0]) == ours
        ]
        (out / "labels" / (img.stem + ".txt")).write_text("\n".join(keep), encoding="utf-8")
    y = out / "data.yaml"
    y.write_text(
        f"path: {out.as_posix()}\ntrain: images\nval: images\nnames:\n"
        + "".join(f"  {k}: {v}\n" for k, v in sorted(baseline_names.items())),
        encoding="utf-8",
    )
    return y


def trained_weights() -> list[Path]:
    """Every trained model in ml/weights/ (bumpahead_camera.pt is a copy of one, so skipped)."""
    return sorted(
        p for p in (ML / "weights").glob("bumpahead_*.pt") if p.stem != "bumpahead_camera"
    )


def main() -> None:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--weights", type=Path, nargs="*", default=None)
    ap.add_argument("--device", default=None)
    ap.add_argument("--imgsz", type=int, default=640)
    args = ap.parse_args()
    from ultralytics import YOLO

    todo = splits()
    if not todo:
        raise SystemExit("No dataset YAMLs in ml/data/: run ml/prepare_rdd2022.py first")
    rows: list[dict] = []
    weights = args.weights or trained_weights()
    for wt in weights:
        if not wt.exists():
            print(f"skip BumpAhead model: {wt} not found")
            continue
        model = YOLO(str(wt))
        for split, y in todo.items():
            m = model.val(
                data=str(y),
                split="val",
                imgsz=args.imgsz,
                device=args.device,
                plots=False,
                verbose=False,
            )
            only = {"pothole"} if read_yaml(y).get("pothole_only") == "true" else None
            rows += rows_from(
                m,
                wt.stem,
                split,
                only,
                note="pothole labels only" if only else "",
                n_images=len(val_images(read_yaml(y))),
            )
    if BASELINE.exists():
        base = YOLO(str(BASELINE))
        with tempfile.TemporaryDirectory() as tmp:
            for split, y in todo.items():
                yb = pothole_only_copy(y, base.names, Path(tmp))
                m = base.val(
                    data=str(yb),
                    split="val",
                    imgsz=args.imgsz,
                    device=args.device,
                    plots=False,
                    verbose=False,
                )
                rows += rows_from(
                    m,
                    "previous_baseline_roadai_may2026",
                    split,
                    {base.names[k] for k in base.names if base.names[k].lower() == "pothole"},
                    note="pothole class only",
                    n_images=len(val_images(read_yaml(y))),
                )
    if not rows:
        raise SystemExit(
            "no model scored: train first, or copy the Road-AI baseline to "
            f"{BASELINE}. {OUT} left unchanged."
        )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} rows -> {OUT}")


if __name__ == "__main__":
    main()
