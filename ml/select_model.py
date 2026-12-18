"""Pick the camera model the app uses, from E2 results, and copy it to bumpahead_camera.pt.

Rule: highest pothole mAP50 on the India validation split (rdd_india_val). Selection uses a
validation split only, never a test set: the China_MotorBike held-out split and MWPD stay test
sets, so the numbers reported on them are not used to pick (decision D18). Ties go to the shorter
model name. The choice and the reason go to ml/weights/bumpahead_camera.json, so the README can
cite it.

    python ml/select_model.py
"""

from __future__ import annotations

import csv
import json
import shutil
from pathlib import Path

ML = Path(__file__).resolve().parent
ROOT = ML.parent
E2 = ROOT / "eval" / "results" / "e2_vision.csv"
CAMERA = ML / "weights" / "bumpahead_camera.pt"
PREFERENCE = ("rdd_india_val",)


def choose(rows: list[dict], available: set[str]) -> tuple[str, str, float] | None:
    """(model, split, pothole mAP50) of the best trained model, or None."""
    for split in PREFERENCE:
        cands = [
            (float(r["map50"]), r["model"])
            for r in rows
            if r["split"] == split
            and r["class"] == "pothole"
            and r["model"] in available
            and r["map50"] not in ("", None)
        ]
        if cands:
            score, model = max(cands, key=lambda c: (c[0], -len(c[1])))
            return model, split, score
    return None


def main() -> None:
    if not E2.exists():
        raise SystemExit(f"{E2} not found: run ml/evaluate.py first")
    rows = list(csv.DictReader(E2.open(encoding="utf-8")))
    available = {
        p.stem for p in (ML / "weights").glob("bumpahead_*.pt") if p.stem != "bumpahead_camera"
    }
    pick = choose(rows, available)
    if pick is None:
        raise SystemExit("no trained BumpAhead model in e2_vision.csv: train and evaluate first")
    model, split, score = pick
    shutil.copy2(ML / "weights" / f"{model}.pt", CAMERA)
    meta = {
        "model": model,
        "chosen_by": f"highest pothole mAP50 on {split}",
        "pothole_map50": score,
        "source": "eval/results/e2_vision.csv",
    }
    CAMERA.with_suffix(".json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(json.dumps(meta, indent=2), f"\ncopied to {CAMERA}")


if __name__ == "__main__":
    main()
