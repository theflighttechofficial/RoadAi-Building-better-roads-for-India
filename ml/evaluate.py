"""E2: camera model accuracy per class and split. Writes eval/results/e2_vision.csv.

Splits: RDD2022 India val (ml/data/rdd_india.yaml) and each Chennai condition set that exists
(ml/data/chennai_{day,night,rain}.yaml). Models: BumpAhead YOLO11n, and the old Road-AI model
(ml/weights/baselines/roadai_may2026_best.pt) labelled "previous baseline".

The baseline has different classes (3 crack types, "other corruption", "Pothole"), so it is only
scored on pothole: its "Pothole" class against our pothole boxes, through a temporary copy of
each split whose labels keep pothole boxes only.

    python ml/evaluate.py [--weights ml/weights/bumpahead_yolo11n.pt] [--device 0]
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


def splits() -> dict[str, Path]:
    out = {"rdd2022_india_val": ML / "data" / "rdd_india.yaml"}
    for cond in ("day", "night", "rain"):
        p = ML / "data" / f"chennai_{cond}.yaml"
        if p.exists():
            out[f"chennai_{cond}"] = p
    return {k: v for k, v in out.items() if v.exists()}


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


def rows_from(metrics, model: str, split: str, only: set[str] | None, note: str = "") -> list[dict]:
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
                "images": metrics.seen if hasattr(metrics, "seen") else "",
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
    base = Path(cfg["path"])
    out = tmp / data_yaml.stem
    (out / "images").mkdir(parents=True)
    (out / "labels").mkdir(parents=True)
    img_dir = base / cfg["val"]
    lab_dir = base / cfg["val"].replace("images", "labels")
    for img in img_dir.glob("*"):
        shutil.copy2(img, out / "images" / img.name)
        lab = lab_dir / (img.stem + ".txt")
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


def main() -> None:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--weights", type=Path, default=ML / "weights" / "bumpahead_yolo11n.pt")
    ap.add_argument("--device", default=None)
    ap.add_argument("--imgsz", type=int, default=640)
    args = ap.parse_args()
    from ultralytics import YOLO

    todo = splits()
    if not todo:
        raise SystemExit("No dataset YAMLs in ml/data/: run ml/prepare_rdd2022.py first")
    rows: list[dict] = []
    if args.weights.exists():
        model = YOLO(str(args.weights))
        for split, y in todo.items():
            m = model.val(
                data=str(y),
                split="val",
                imgsz=args.imgsz,
                device=args.device,
                plots=False,
                verbose=False,
            )
            rows += rows_from(m, "bumpahead_yolo11n", split, None)
    else:
        print(f"skip BumpAhead model: {args.weights} not found")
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
                )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} rows -> {OUT}")


if __name__ == "__main__":
    main()
