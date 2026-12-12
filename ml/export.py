"""Export the trained model to ONNX (roadmap: on-phone inference). Not used by the app today.

    python ml/export.py [--weights ml/weights/bumpahead_yolo11n.pt] [--imgsz 640]
Writes ml/weights/bumpahead_yolo11n.onnx next to the .pt file.
"""

from __future__ import annotations

import argparse
from pathlib import Path

ML = Path(__file__).resolve().parent


def main() -> None:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--weights", type=Path, default=ML / "weights" / "bumpahead_yolo11n.pt")
    ap.add_argument("--imgsz", type=int, default=640)
    args = ap.parse_args()
    if not args.weights.exists():
        raise SystemExit(f"{args.weights} not found: train first (ml/train.py)")
    from ultralytics import YOLO

    out = YOLO(str(args.weights)).export(
        format="onnx", imgsz=args.imgsz, simplify=True, dynamic=False
    )
    print("ONNX ->", out)


if __name__ == "__main__":
    main()
