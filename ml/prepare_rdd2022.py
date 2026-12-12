"""RDD2022 India subset to YOLO format, with a fixed-seed 85/15 train/val split (PLAN 6.8).

RDD2022 (Arya et al., 2022; figshare doi:10.6084/m9.figshare.21431547) ships as one 13.3 GB zip.
This script reads India/train straight from the zip (or from an extracted folder), so only the
India files touch the disk. Only India/train has labels (7,706 XML files in the published file
list); India/test has none, so validation is split off train.

Classes: D00, D10, D20 (longitudinal, transverse, alligator cracks) -> "crack"; D40 -> "pothole".
Other labels are dropped. Images with no kept box stay in as background images.

Usage:
    python ml/prepare_rdd2022.py --src D:/RDD2022_released_through_CRDDC2022.zip
    python ml/prepare_rdd2022.py --src D:/RDD2022            # extracted folder
Writes ml/data/rdd_india/{images,labels}/{train,val}/ and ml/data/rdd_india.yaml.
"""

from __future__ import annotations

import argparse
import json
import random
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter
from pathlib import Path

ML = Path(__file__).resolve().parent
CLASSES = ["pothole", "crack"]  # same order as bumpahead/config.py CAMERA_CLASSES
RDD_TO_CLASS = {"D40": 0, "D00": 1, "D10": 1, "D20": 1}
SEED = 42
VAL_FRACTION = 0.15


def voc_to_yolo(xml_text: str | bytes) -> tuple[list[str], Counter]:
    """Pascal VOC XML to YOLO label lines ("cls cx cy w h", normalised). Also counts raw labels."""
    root = ET.fromstring(xml_text)
    w = float(root.findtext("size/width") or 0)
    h = float(root.findtext("size/height") or 0)
    seen: Counter = Counter()
    lines: list[str] = []
    for obj in root.iter("object"):
        name = (obj.findtext("name") or "").strip()
        seen[name] += 1
        if name not in RDD_TO_CLASS or w <= 0 or h <= 0:
            continue
        box = obj.find("bndbox")
        if box is None:
            continue
        x1, y1, x2, y2 = (float(box.findtext(k) or 0) for k in ("xmin", "ymin", "xmax", "ymax"))
        x1, x2 = max(0.0, min(x1, x2)), min(w, max(x1, x2))
        y1, y2 = max(0.0, min(y1, y2)), min(h, max(y1, y2))
        if x2 - x1 < 1 or y2 - y1 < 1:
            continue
        cx, cy, bw, bh = (x1 + x2) / 2 / w, (y1 + y2) / 2 / h, (x2 - x1) / w, (y2 - y1) / h
        lines.append(f"{RDD_TO_CLASS[name]} {cx:.6f} {cy:.6f} {bw:.6f} {bh:.6f}")
    return lines, seen


def split(names: list[str], seed: int = SEED, val_fraction: float = VAL_FRACTION) -> dict[str, str]:
    """Image stem -> "train" | "val". Sorted first, so the split never depends on file order."""
    order = sorted(names)
    random.Random(seed).shuffle(order)
    n_val = round(len(order) * val_fraction)
    return {n: ("val" if i < n_val else "train") for i, n in enumerate(order)}


class Source:
    """India/train files from the RDD2022 zip or an extracted folder."""

    def __init__(self, src: Path) -> None:
        self.zip = zipfile.ZipFile(src) if src.is_file() else None
        self.root = src
        if self.zip:
            self.names = {Path(n).name: n for n in self.zip.namelist() if "/India/train/" in n}
        else:
            base = next(src.rglob("India/train"), None)
            if base is None:
                raise SystemExit(f"No India/train folder under {src}")
            self.names = {p.name: str(p) for p in base.rglob("*") if p.is_file()}

    def xml_stems(self) -> list[str]:
        return sorted(n[:-4] for n in self.names if n.endswith(".xml"))

    def read(self, name: str) -> bytes | None:
        path = self.names.get(name)
        if path is None:
            return None
        return self.zip.read(path) if self.zip else Path(path).read_bytes()


def main() -> None:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--src", type=Path, required=True, help="RDD2022 zip or extracted folder")
    ap.add_argument("--out", type=Path, default=ML / "data" / "rdd_india")
    args = ap.parse_args()

    src = Source(args.src)
    stems = src.xml_stems()
    if not stems:
        raise SystemExit("No India/train XML files found. Is this the RDD2022 release zip?")
    which = split(stems)
    raw: Counter = Counter()
    kept: Counter = Counter()
    images = Counter()
    for i, stem in enumerate(stems):
        img = src.read(stem + ".jpg")
        if img is None:
            continue
        lines, seen = voc_to_yolo(src.read(stem + ".xml") or b"<annotation/>")
        raw.update(seen)
        kept.update(CLASSES[int(ln.split()[0])] for ln in lines)
        part = which[stem]
        images[part] += 1
        for sub, data in (("images", img), ("labels", "\n".join(lines).encode())):
            d = args.out / sub / part
            d.mkdir(parents=True, exist_ok=True)
            (d / (stem + (".jpg" if sub == "images" else ".txt"))).write_bytes(data)
        if i % 500 == 0:
            print(f"{i}/{len(stems)}", flush=True)

    yaml = ML / "data" / "rdd_india.yaml"
    yaml.parent.mkdir(parents=True, exist_ok=True)
    yaml.write_text(
        "# Written by ml/prepare_rdd2022.py. RDD2022 India, seed 42, 85/15 split of India/train.\n"
        f"path: {args.out.resolve().as_posix()}\ntrain: images/train\nval: images/val\n"
        "names:\n" + "".join(f"  {i}: {n}\n" for i, n in enumerate(CLASSES)),
        encoding="utf-8",
    )
    summary = {
        "source": str(args.src),
        "seed": SEED,
        "val_fraction": VAL_FRACTION,
        "images": dict(images),
        "raw_labels": dict(raw),
        "kept_boxes": dict(kept),
    }
    (ML / "data" / "rdd_india_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    print(json.dumps(summary, indent=2))
    print("wrote", yaml)


if __name__ == "__main__":
    main()
