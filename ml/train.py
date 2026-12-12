"""Train the BumpAhead camera model (YOLO11n on RDD2022 India). Run on the GPU machine only.

    python ml/train.py                      # settings from ml/configs/bumpahead.yaml
    python ml/train.py --batch 8            # after a CUDA out-of-memory error
    python ml/train.py --batch 8 --imgsz 512

Writes the Ultralytics run to ml/runs/<name>/, copies best.pt to ml/weights/bumpahead_yolo11n.pt
and writes ml/weights/bumpahead_yolo11n.json with the run metadata (git commit, versions, GPU,
settings, dataset summary, timings), so every reported number traces back to one run.
See ml/HP_TRAINING.md for the step-by-step guide.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import platform
import shutil
import subprocess
import time
from pathlib import Path

ML = Path(__file__).resolve().parent
ROOT = ML.parent
WEIGHTS = ML / "weights" / "bumpahead_yolo11n.pt"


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
        ("data", str),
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
    cfg["data"] = str(data)
    cfg["project"] = str(ROOT / cfg["project"])
    print("training", model_name, json.dumps(cfg, indent=2), json.dumps(env, indent=2), sep="\n")
    t0 = time.time()
    result = YOLO(model_name).train(**cfg)
    elapsed = time.time() - t0

    run_dir = (
        Path(result.save_dir)
        if result is not None and hasattr(result, "save_dir")
        else Path(cfg["project"]) / cfg["name"]
    )
    best = run_dir / "weights" / "best.pt"
    if not best.exists():
        raise SystemExit(f"training finished but {best} is missing")
    WEIGHTS.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(best, WEIGHTS)
    summary = ML / "data" / "rdd_india_summary.json"
    meta = {
        "weights": WEIGHTS.name,
        "sha256": sha256(WEIGHTS),
        "run_dir": str(run_dir),
        "base_model": model_name,
        "settings": cfg,
        "environment": env,
        "git_commit": git_commit(),
        "started": time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(t0)),
        "minutes": round(elapsed / 60, 1),
        "dataset": json.loads(summary.read_text(encoding="utf-8")) if summary.exists() else None,
    }
    WEIGHTS.with_suffix(".json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(
        f"best weights -> {WEIGHTS} ({WEIGHTS.stat().st_size / 1e6:.1f} MB); metadata in "
        f"{WEIGHTS.with_suffix('.json').name}"
    )


if __name__ == "__main__":
    main()
