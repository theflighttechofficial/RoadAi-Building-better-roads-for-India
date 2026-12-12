"""Owner-labelled Chennai frames to YOLO datasets, one per condition (day / night / rain).

Label the frames from ml/extract_frames.py in Label Studio or CVAT and export "YOLO" format.
Put each export in ml/data/chennai_raw/<condition>/ with its classes.txt, images/ and labels/.
This script remaps the export's class names to BumpAhead's classes (pothole, crack; speed_breaker
only when --with-speed-breaker), drops other classes and writes one test set per condition:

    ml/data/chennai/<condition>/{images,labels}/  and  ml/data/chennai_<condition>.yaml

These sets are for evaluation (E2), never for training, so the RDD-trained model is tested on
roads it has not seen.
Usage: python ml/prepare_chennai.py [--src ml/data/chennai_raw] [--with-speed-breaker]
"""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path

ML = Path(__file__).resolve().parent
CONDITIONS = ["day", "night", "rain"]
ALIASES = {
    "pothole": "pothole",
    "potholes": "pothole",
    "d40": "pothole",
    "crack": "crack",
    "cracks": "crack",
    "d00": "crack",
    "d10": "crack",
    "d20": "crack",
    "speed_breaker": "speed_breaker",
    "speed breaker": "speed_breaker",
    "speedbreaker": "speed_breaker",
    "speed_bump": "speed_breaker",
}


def remap(lines: list[str], src_names: list[str], classes: list[str]) -> list[str]:
    """Rewrite YOLO label lines from the export's class ids to ours; unknown classes are dropped."""
    out = []
    for ln in lines:
        parts = ln.split()
        if len(parts) != 5:
            continue
        name = ALIASES.get(src_names[int(parts[0])].strip().lower())
        if name in classes:
            out.append(" ".join([str(classes.index(name)), *parts[1:]]))
    return out


def main() -> None:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--src", type=Path, default=ML / "data" / "chennai_raw")
    ap.add_argument("--out", type=Path, default=ML / "data" / "chennai")
    ap.add_argument("--with-speed-breaker", action="store_true")
    args = ap.parse_args()
    classes = ["pothole", "crack"] + (["speed_breaker"] if args.with_speed_breaker else [])

    for cond in CONDITIONS:
        src = args.src / cond
        if not src.exists():
            print(f"skip {cond}: {src} not found")
            continue
        src_names = (src / "classes.txt").read_text(encoding="utf-8").splitlines()
        n = 0
        for img in sorted((src / "images").glob("*")):
            lab = src / "labels" / (img.stem + ".txt")
            lines = lab.read_text(encoding="utf-8").splitlines() if lab.exists() else []
            for sub in ("images", "labels"):
                (args.out / cond / sub).mkdir(parents=True, exist_ok=True)
            shutil.copy2(img, args.out / cond / "images" / img.name)
            (args.out / cond / "labels" / (img.stem + ".txt")).write_text(
                "\n".join(remap(lines, src_names, classes)), encoding="utf-8"
            )
            n += 1
        (ML / "data").mkdir(parents=True, exist_ok=True)
        (ML / "data" / f"chennai_{cond}.yaml").write_text(
            f"# Written by ml/prepare_chennai.py: owner-labelled {cond} frames, test only.\n"
            f"path: {(args.out / cond).resolve().as_posix()}\ntrain: images\nval: images\n"
            "names:\n" + "".join(f"  {i}: {c}\n" for i, c in enumerate(classes)),
            encoding="utf-8",
        )
        print(f"{cond}: {n} images")


if __name__ == "__main__":
    main()
