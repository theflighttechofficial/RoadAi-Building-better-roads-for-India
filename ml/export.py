"""Export the camera model to ONNX and measure CPU speed (E2 latency).

    python ml/export.py                                  # ml/weights/bumpahead_camera.pt
    python ml/export.py --weights ml/weights/bumpahead_yolo26n.pt --runs 100

Writes <weights>.onnx next to the .pt file (opset 17, 640 px, static shape) and appends one row
per run to eval/results/e2_latency.csv: milliseconds per frame on this machine's CPU, for
(a) the bare ONNX forward pass in onnxruntime and (b) the full Ultralytics predict call on the
ONNX file (letterbox, forward, box decoding). Run it on the machine that will run
`bumpahead verify` (the Dell) for the number the README quotes.
"""

from __future__ import annotations

import argparse
import csv
import platform
import statistics
import time
from pathlib import Path

ML = Path(__file__).resolve().parent
ROOT = ML.parent
LATENCY = ROOT / "eval" / "results" / "e2_latency.csv"
OPSET = 17
WARMUP = 10


def cpu_name() -> str:
    """Readable CPU name (Windows registry, /proc/cpuinfo, or platform.processor())."""
    try:
        import winreg

        key = winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0"
        )
        return str(winreg.QueryValueEx(key, "ProcessorNameString")[0]).strip()
    except (ImportError, OSError):
        pass
    try:
        for ln in Path("/proc/cpuinfo").read_text().splitlines():
            if ln.startswith("model name"):
                return ln.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or "unknown"


def summarise(ms: list[float]) -> dict:
    """Median and 90th percentile in ms."""
    s = sorted(ms)
    return {
        "median_ms": round(statistics.median(s), 1),
        "p90_ms": round(s[min(len(s) - 1, int(0.9 * len(s)))], 1),
    }


def time_onnx(onnx: Path, imgsz: int, runs: int) -> dict:
    import numpy as np
    import onnxruntime as ort

    sess = ort.InferenceSession(str(onnx), providers=["CPUExecutionProvider"])
    inp = sess.get_inputs()[0].name
    x = np.random.default_rng(0).random((1, 3, imgsz, imgsz), dtype=np.float32)
    for _ in range(WARMUP):
        sess.run(None, {inp: x})
    ms = []
    for _ in range(runs):
        t = time.perf_counter()
        sess.run(None, {inp: x})
        ms.append((time.perf_counter() - t) * 1000)
    return summarise(ms)


def time_predict(onnx: Path, imgsz: int, runs: int, image: Path | None) -> dict:
    import numpy as np
    from ultralytics import YOLO

    model = YOLO(str(onnx), task="detect")
    if image is not None and image.exists():
        import cv2

        frame = cv2.imread(str(image))
    else:
        frame = (np.random.default_rng(0).random((720, 1280, 3)) * 255).astype("uint8")
    for _ in range(WARMUP):
        model.predict(frame, imgsz=imgsz, device="cpu", verbose=False)
    ms = []
    for _ in range(runs):
        t = time.perf_counter()
        model.predict(frame, imgsz=imgsz, device="cpu", verbose=False)
        ms.append((time.perf_counter() - t) * 1000)
    return summarise(ms)


def main() -> None:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--weights", type=Path, default=ML / "weights" / "bumpahead_camera.pt")
    ap.add_argument("--imgsz", type=int, default=640)
    ap.add_argument("--runs", type=int, default=50)
    ap.add_argument("--image", type=Path, default=None, help="a real frame for the predict timing")
    ap.add_argument("--no-latency", action="store_true")
    args = ap.parse_args()
    if not args.weights.exists():
        raise SystemExit(f"{args.weights} not found: train (ml/train.py) and select first")
    from ultralytics import YOLO

    out = Path(
        YOLO(str(args.weights)).export(
            format="onnx", imgsz=args.imgsz, opset=OPSET, simplify=True, dynamic=False
        )
    )
    print("ONNX ->", out)
    if args.no_latency:
        return
    row = {
        "model": args.weights.stem,
        "machine": platform.node(),
        "cpu": cpu_name(),
        "imgsz": args.imgsz,
        "runs": args.runs,
        # predict first: the bare timing then runs on a CPU that is already warm and clocked up,
        # and after any virus scan of the new .onnx file has finished.
        **{
            f"predict_{k}": v
            for k, v in time_predict(out, args.imgsz, args.runs, args.image).items()
        },
        **{f"onnx_{k}": v for k, v in time_onnx(out, args.imgsz, args.runs).items()},
        "measured_at": time.strftime("%Y-%m-%d %H:%M"),
        "data_source": "real",
    }
    new = not LATENCY.exists()
    LATENCY.parent.mkdir(parents=True, exist_ok=True)
    with LATENCY.open("a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(row))
        if new:
            w.writeheader()
        w.writerow(row)
    print(row)


if __name__ == "__main__":
    main()
