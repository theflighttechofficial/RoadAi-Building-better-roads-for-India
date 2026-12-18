"""One command for the whole camera pipeline (D17). Run from the repository root:

    .venv\\Scripts\\python ml\\pipeline.py                    # everything, training included
    .venv\\Scripts\\python ml\\pipeline.py --skip-train       # everything except training
    .venv\\Scripts\\python ml\\pipeline.py --only preflight   # just the checks
    .venv\\Scripts\\python ml\\pipeline.py --from evaluate    # resume after training

Stages, in order:
  preflight  GPU, CUDA, versions, data, disk, RAM, charger -> ml/preflight.json. Stops on a
             blocking problem, so a night of training is never lost to a missing file.
  prepare    RDD2022 India + China_MotorBike + MWPD, only where not prepared yet, and the
             training mix ml/data/train_mix.yaml (India train + China_MotorBike train;
             validation = India val only, so China_MotorBike val and MWPD stay unseen).
  train      R1 YOLO11n, then R2 YOLO26n (ml/train.py). A failed run does not stop the next one.
  evaluate   mAP per class and split for every model + the Road-AI baseline -> e2_vision.csv
  operating  per-class thresholds (precision >= 0.8 on validation), P/R per split, failure
             gallery -> e2_thresholds.json, e2_operating.csv, docs/failures/camera/
  select     best model on the motorbike split -> ml/weights/bumpahead_camera.pt
  export     ONNX + CPU latency -> e2_latency.csv
  report     eval/results/e2_summary.md, a table written only from the files above

Every step logs to ml/logs/pipeline_<time>.log.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path

ML = Path(__file__).resolve().parent
ROOT = ML.parent
DATA = ML / "data"
RESULTS = ROOT / "eval" / "results"
STAGES = ["preflight", "prepare", "train", "evaluate", "operating", "select", "export", "report"]
MODELS = ["yolo11n.pt", "yolo26n.pt"]
MIN_FREE_GB = 20  # chosen: dataset cache (~10 GB with cache: disk) + runs + headroom
MIN_VRAM_GB = 6  # chosen: batch 16 at 640 px used under 3 GB in the smoke test; margin for spikes
DEFAULT_RDD = Path("D:/RDD2022.zip")
DEFAULT_MWPD = ROOT / "data" / "external" / "mwpd" / "mwpd_v2.zip"


def stages_to_run(only: str | None, start: str | None, skip_train: bool) -> list[str]:
    """Stage names in order, after --only / --from / --skip-train."""
    if only:
        names = [s.strip() for s in only.split(",") if s.strip()]
        bad = [s for s in names if s not in STAGES]
        if bad:
            raise SystemExit(f"unknown stage(s): {bad}; choose from {STAGES}")
        return [s for s in STAGES if s in names]
    todo = STAGES[STAGES.index(start) :] if start else list(STAGES)
    if skip_train:
        todo = [s for s in todo if s != "train"]
    return todo


def mix_yaml(parts: list[Path], val: Path) -> str:
    """Training YAML over several prepared datasets (Ultralytics accepts lists of folders)."""
    train = "".join(f"  - {(p / 'images' / 'train').resolve().as_posix()}\n" for p in parts)
    return (
        "# Written by ml/pipeline.py (prepare). Train: every listed train folder. Validation:\n"
        "# RDD2022 India val only, so China_MotorBike val and MWPD stay unseen test sets.\n"
        f"train:\n{train}"
        f"val: {(val / 'images' / 'val').resolve().as_posix()}\n"
        "names:\n  0: pothole\n  1: crack\n"
    )


def count_images(folder: Path) -> int:
    return sum(1 for p in folder.glob("*") if p.suffix.lower() in (".jpg", ".jpeg", ".png"))


def on_charger() -> bool | None:
    """True on AC power, False on battery, None if unknown (desktop or not Windows)."""
    if platform.system() != "Windows":
        return None
    try:
        out = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                "(Get-CimInstance Win32_Battery | Select-Object -First 1).BatteryStatus",
            ],
            capture_output=True,
            text=True,
            timeout=20,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None
    return None if not out else out != "1"  # 1 = discharging; 2 = on AC


def preflight(args) -> dict:
    """Checks before a long run. Returns the report; raises SystemExit on a blocker."""
    rep: dict = {"time": time.strftime("%Y-%m-%d %H:%M"), "blockers": [], "warnings": []}
    try:
        import torch
        import ultralytics

        rep["torch"] = torch.__version__
        rep["cuda"] = torch.version.cuda
        rep["ultralytics"] = ultralytics.__version__
        rep["gpu"] = torch.cuda.get_device_name(0) if torch.cuda.is_available() else None
        if rep["gpu"]:
            vram = torch.cuda.get_device_properties(0).total_memory / 1e9
            rep["vram_gb"] = round(vram, 1)
            if vram < MIN_VRAM_GB:
                rep["warnings"].append(f"only {vram:.1f} GB VRAM: use --batch 8")
        elif "train" in args.todo and not args.allow_cpu:
            rep["blockers"].append("no CUDA GPU: install the cu128 PyTorch build (HP_TRAINING.md)")
    except ImportError as e:
        rep["blockers"].append(f"missing package: {e.name}. Run pip install -e .[dev,ml]")
    free = shutil.disk_usage(ROOT).free / 1e9
    rep["free_disk_gb"] = round(free, 1)
    if free < MIN_FREE_GB:
        rep["blockers"].append(f"only {free:.0f} GB free on the repo drive; need {MIN_FREE_GB}")
    rep["on_charger"] = on_charger()
    if rep["on_charger"] is False and "train" in args.todo:
        rep["warnings"].append("on battery: plug in the charger (the GPU throttles on battery)")
    have = {
        "rdd_india": (DATA / "rdd_india.yaml").exists(),
        "rdd_cmb": (DATA / "rdd_cmb.yaml").exists(),
        "mwpd": (DATA / "mwpd_all.yaml").exists(),
    }
    rep["prepared"] = have
    if not all(have.values()) and "prepare" in args.todo:
        if not have["rdd_india"] or not have["rdd_cmb"]:
            if not args.rdd.exists():
                rep["blockers"].append(f"{args.rdd} missing: download RDD2022 (HP_TRAINING.md)")
        if not have["mwpd"] and not args.mwpd.exists():
            rep["warnings"].append(f"{args.mwpd} missing: MWPD test rows will be skipped")
    counts = {}
    for name in ("rdd_india", "rdd_cmb"):
        for part in ("train", "val"):
            d = DATA / name / "images" / part
            if d.exists():
                counts[f"{name}_{part}"] = count_images(d)
    rep["images"] = counts
    if "train" in args.todo:
        for m in args.models:
            try:
                from ultralytics import YOLO

                YOLO(m)  # downloads the COCO-pretrained base weights once (a few MB)
            except Exception as e:  # noqa: BLE001 - report any load failure, then stop
                rep["blockers"].append(f"cannot load base model {m}: {e}")
    (ML / "preflight.json").write_text(json.dumps(rep, indent=2), encoding="utf-8")
    print(json.dumps(rep, indent=2))
    if rep["blockers"]:
        raise SystemExit("preflight found blockers: " + "; ".join(rep["blockers"]))
    return rep


def run(cmd: list[str], log: Path, must: bool = True) -> bool:
    """Run a step with the same Python, tee its output to the log. Returns success."""
    print(">>", " ".join(cmd), flush=True)
    with log.open("a", encoding="utf-8") as f:
        f.write(f"\n>> {' '.join(cmd)}\n")
        f.flush()
        env = {**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"}
        proc = subprocess.Popen(
            cmd,
            env=env,
            cwd=ROOT,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        assert proc.stdout is not None
        for line in proc.stdout:
            sys.stdout.write(line)
            f.write(line)
        code = proc.wait()
    if code != 0:
        print(f"!! step failed with exit code {code}", flush=True)
        if must:
            raise SystemExit(code)
    return code == 0


def prepare(args, log: Path) -> None:
    py = sys.executable
    if not (DATA / "rdd_india.yaml").exists():
        run([py, "ml/prepare_rdd2022.py", "--src", str(args.rdd)], log)
    if not (DATA / "rdd_cmb.yaml").exists():
        run(
            [py, "ml/prepare_rdd2022.py", "--src", str(args.rdd), "--country", "China_MotorBike"],
            log,
        )
    if not (DATA / "mwpd_all.yaml").exists() and args.mwpd.exists():
        run([py, "ml/prepare_mwpd.py", "--src", str(args.mwpd)], log)
    (DATA / "train_mix.yaml").write_text(
        mix_yaml([DATA / "rdd_india", DATA / "rdd_cmb"], DATA / "rdd_india"), encoding="utf-8"
    )
    print("wrote", DATA / "train_mix.yaml")


def report() -> Path:
    """eval/results/e2_summary.md: tables copied from the E2 files, nothing typed by hand."""
    lines = [
        "# E2 camera summary",
        "",
        f"Generated by `ml/pipeline.py` on {time.strftime('%Y-%m-%d %H:%M')}. "
        "Every number below is read from the file named above its table.",
        "",
    ]
    for name, cols in (
        (
            "e2_vision.csv",
            [
                "model",
                "split",
                "class",
                "instances",
                "precision",
                "recall",
                "map50",
                "map50_95",
                "note",
            ],
        ),
        (
            "e2_operating.csv",
            [
                "model",
                "split",
                "class",
                "threshold",
                "labels",
                "tp",
                "fp",
                "fn",
                "precision",
                "recall",
            ],
        ),
        (
            "e2_leakage.csv",
            [
                "dataset",
                "train_images",
                "heldout_images",
                "heldout_with_near_duplicate",
                "share",
                "max_hamming",
                "leakage",
                "clean_images",
                "clean_dist",
            ],
        ),
        (
            "e2_latency.csv",
            ["model", "cpu", "imgsz", "runs", "onnx_median_ms", "predict_median_ms", "measured_at"],
        ),
    ):
        f = RESULTS / name
        lines += [f"## {name}", ""]
        if not f.exists():
            lines += ["Not produced yet.", ""]
            continue
        rows = list(csv.DictReader(f.open(encoding="utf-8")))
        lines += ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
        lines += ["| " + " | ".join(str(r.get(c, "")) for c in cols) + " |" for r in rows]
        lines.append("")
    cam = ML / "weights" / "bumpahead_camera.json"
    if cam.exists():
        lines += ["## Selected model", "", "```json", cam.read_text(encoding="utf-8"), "```", ""]
    out = RESULTS / "e2_summary.md"
    out.write_text("\n".join(lines), encoding="utf-8")
    return out


def main() -> None:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--only", help="comma-separated stages to run")
    ap.add_argument("--from", dest="start", choices=STAGES, help="start at this stage")
    ap.add_argument("--skip-train", action="store_true")
    ap.add_argument("--models", nargs="*", default=MODELS)
    ap.add_argument("--batch", type=int, default=None, help="override batch (e.g. 8 after OOM)")
    ap.add_argument("--device", default="0", help="GPU id for evaluation, or cpu")
    ap.add_argument("--rdd", type=Path, default=DEFAULT_RDD)
    ap.add_argument("--mwpd", type=Path, default=DEFAULT_MWPD)
    ap.add_argument("--allow-cpu", action="store_true")
    args = ap.parse_args()
    # Windows consoles and pipes default to cp1252; Ultralytics prints Unicode progress bars.
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    args.todo = stages_to_run(args.only, args.start, args.skip_train)
    (ML / "logs").mkdir(exist_ok=True)
    log = ML / "logs" / f"pipeline_{time.strftime('%Y%m%d_%H%M')}.log"
    py = sys.executable
    device = "cpu" if args.allow_cpu and args.device == "0" else args.device
    print("stages:", args.todo, "log:", log)
    for stage in args.todo:
        print(f"\n===== {stage} =====", flush=True)
        if stage == "preflight":
            preflight(args)
        elif stage == "prepare":
            prepare(args, log)
        elif stage == "train":
            for m in args.models:
                cmd = [py, "ml/train.py", "--model", m, "--data", "ml/data/train_mix.yaml"]
                if args.batch:
                    cmd += ["--batch", str(args.batch)]
                if args.allow_cpu:
                    cmd += ["--allow-cpu", "--device", "cpu"]
                run(cmd, log, must=False)
        elif stage == "evaluate":
            run([py, "ml/evaluate.py", "--device", device], log)
        elif stage == "operating":
            run([py, "ml/operating_point.py", "--device", device, "--gallery"], log)
        elif stage == "select":
            run([py, "ml/select_model.py"], log, must=False)
        elif stage == "export":
            cam = ML / "weights" / "bumpahead_camera.pt"
            if cam.exists():
                run([py, "ml/export.py", "--weights", str(cam)], log, must=False)
            else:
                print("skip export: no selected model yet")
        elif stage == "report":
            print("wrote", report())
    print("\ndone. log:", log)


if __name__ == "__main__":
    main()
