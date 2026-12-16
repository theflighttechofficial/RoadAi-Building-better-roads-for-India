"""Train a BumpAhead camera model on RDD2022 India. Run on the GPU machine only.

    python ml/train.py                      # YOLO11n, settings from ml/configs/bumpahead.yaml
    python ml/train.py --model yolo26n.pt   # YOLO26n with the same settings
    python ml/train.py --batch 8            # after a CUDA out-of-memory error
    python ml/train.py --batch 8 --imgsz 512

Writes the Ultralytics run to ml/runs/<name>/, copies best.pt to ml/weights/bumpahead_<model>.pt
(for example bumpahead_yolo11n.pt) and writes a .json next to it with the run metadata (git
commit, versions, GPU, settings, dataset summary, timings), so every reported number traces back
to one run. Each finished run also appends one row to ml/runs_index.csv.
See ml/HP_TRAINING.md for the step-by-step guide.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import platform
import shutil
import subprocess
import time
from pathlib import Path

ML = Path(__file__).resolve().parent
ROOT = ML.parent
RUNS_INDEX = ML / "runs_index.csv"


def weights_path(model: str) -> Path:
    """ml/weights/bumpahead_<stem>.pt for a base model such as yolo26n.pt."""
    return ML / "weights" / f"bumpahead_{Path(model).stem}.pt"


def load_config(path: Path) -> dict:
    """Read the flat key: value YAML config (no PyYAML needed for this simple file)."""
    cfg: dict = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if not line or ":" not in line:
            continue
        k, v = (s.strip() for s in line.split(":", 1))
        if v.lower() in ("true", "false"):
            cfg[k] = v.lower() == "true"
        else:
            try:
                cfg[k] = int(v)
            except ValueError:
                try:
                    cfg[k] = float(v)
                except ValueError:
                    cfg[k] = v
    return cfg


def git_commit() -> str | None:
    try:
        return subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def environment() -> dict:
    import torch
    import ultralytics

    gpu = torch.cuda.get_device_name(0) if torch.cuda.is_available() else None
    return {
        "python": platform.python_version(),
        "os": platform.platform(),
        "torch": torch.__version__,
        "cuda": torch.version.cuda,
        "gpu": gpu,
        "ultralytics": ultralytics.__version__,
    }


def main() -> None:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--config", type=Path, default=ML / "configs" / "bumpahead.yaml")
    for k, typ in (
        ("model", str),
        ("data", str),
        ("patience", int),
        ("epochs", int),
        ("batch", int),
        ("imgsz", int),
        ("workers", int),
        ("name", str),
        ("device", str),
    ):
        ap.add_argument(f"--{k}", type=typ)
    ap.add_argument("--allow-cpu", action="store_true", help="train without a GPU (very slow)")
    args = ap.parse_args()

    cfg = load_config(args.config)
    cfg.update(
        {k: v for k, v in vars(args).items() if k not in ("config", "allow_cpu") and v is not None}
    )
    env = environment()
    if env["gpu"] is None and not args.allow_cpu:
        raise SystemExit(
            "No CUDA GPU found. Train on the GPU machine (ml/HP_TRAINING.md) or pass --allow-cpu."
        )
    data = ROOT / cfg["data"]
    if not data.exists():
        raise SystemExit(f"{data} not found: run ml/prepare_rdd2022.py first")

    from ultralytics import YOLO

    model_name = cfg.pop("model")
    weights = weights_path(model_name)
    cfg.setdefault("name", weights.stem)
    cfg["data"] = str(data)
    cfg["project"] = str(ROOT / cfg["project"])
    print("training", model_name, json.dumps(cfg, indent=2), json.dumps(env, indent=2), sep="\n")
    t0 = time.time()
    model = YOLO(model_name)
    model.train(**cfg)
    elapsed = time.time() - t0

    run_dir = run_dir_of(model, Path(cfg["project"]) / cfg["name"])
    best = run_dir / "weights" / "best.pt"
    if not best.exists():
        raise SystemExit(f"training finished but {best} is missing")
    weights.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(best, weights)
    meta = {
        "weights": weights.name,
        "sha256": sha256(weights),
        "run_dir": str(run_dir),
        "base_model": model_name,
        "settings": cfg,
        "environment": env,
        "git_commit": git_commit(),
        "started": time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(t0)),
        "minutes": round(elapsed / 60, 1),
        "dataset": {
            p.stem: json.loads(p.read_text(encoding="utf-8"))
            for p in sorted((ML / "data").glob("*_summary.json"))
        },
    }
    weights.with_suffix(".json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    append_index(meta, run_dir)
    print(
        f"best weights -> {weights} ({weights.stat().st_size / 1e6:.1f} MB); metadata in "
        f"{weights.with_suffix('.json').name}"
    )


def run_dir_of(model, fallback: Path) -> Path:
    """Folder Ultralytics really saved to. It adds 2, 3, ... to the name when the folder
    exists, so the trainer's own save_dir is the source of truth; fallback only if missing."""
    trainer = getattr(model, "trainer", None)
    save_dir = getattr(trainer, "save_dir", None)
    return Path(save_dir) if save_dir else fallback


def append_index(meta: dict, run_dir: Path) -> None:
    """One row per finished run in ml/runs_index.csv (the README's E2 rows cite it)."""
    s = meta["settings"]
    row = {
        "started": meta["started"],
        "name": s.get("name"),
        "base_model": meta["base_model"],
        "imgsz": s.get("imgsz"),
        "batch": s.get("batch"),
        "epochs": s.get("epochs"),
        "minutes": meta["minutes"],
        "weights": meta["weights"],
        "sha256": meta["sha256"],
        "run_dir": (
            run_dir.relative_to(ROOT).as_posix() if run_dir.is_relative_to(ROOT) else str(run_dir)
        ),
        "git_commit": meta["git_commit"],
    }
    new = not RUNS_INDEX.exists()
    with RUNS_INDEX.open("a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(row))
        if new:
            w.writeheader()
        w.writerow(row)


if __name__ == "__main__":
    main()
