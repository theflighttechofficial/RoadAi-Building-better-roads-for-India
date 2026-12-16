"""RDD2022 country subsets to YOLO format, with a fixed-seed block split (PLAN 6.8, D16, D17).

RDD2022 (Arya et al., 2022; figshare doi:10.6084/m9.figshare.21431547) ships as one 13.3 GB zip
that holds one zip per country. This script pulls the country zip out once (next to the release
zip) and reads <country>/train from it. Only train has labels, so validation is split off train.

Countries used by BumpAhead:
- India (default): 7,706 labelled images, phone on a car windshield, 720x720. 85/15 split.
- China_MotorBike: 1,977 labelled images from a camera on a motorbike, 512x512. The closest
  public data to a handlebar view. 70/30 split, so the held-out 30 % is a usable test set.

Classes: D00, D10, D20 (longitudinal, transverse, alligator cracks) -> "crack"; D40 -> "pothole".
Other labels (for example China's "Repair", patched tar) are dropped, so those images stay in as
background: the model learns that a patch is not a pothole.

Usage:
    python ml/prepare_rdd2022.py --src D:/RDD2022.zip
    python ml/prepare_rdd2022.py --src D:/RDD2022.zip --country China_MotorBike
Writes ml/data/rdd_<slug>/{images,labels}/{train,val}/, ml/data/rdd_<slug>.yaml and
ml/data/rdd_<slug>_summary.json (slug: india, cmb).
"""

from __future__ import annotations

import argparse
import json
import random
import shutil
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter
from pathlib import Path

ML = Path(__file__).resolve().parent
CLASSES = ["pothole", "crack"]  # same order as bumpahead/config.py CAMERA_CLASSES
RDD_TO_CLASS = {"D40": 0, "D00": 1, "D10": 1, "D20": 1}
SEED = 42
VAL_FRACTION = 0.15
# country -> (slug, validation share). China_MotorBike holds out more: it is also a test set.
COUNTRIES = {"India": ("india", 0.15), "China_MotorBike": ("cmb", 0.30)}
BLOCK = 50  # images per contiguous split block (consecutive frames of one drive stay together)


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


def split(
    names: list[str], seed: int = SEED, val_fraction: float = VAL_FRACTION, block: int = BLOCK
) -> dict[str, str]:
    """Image stem -> "train" | "val", by contiguous blocks of sorted file names.

    Neighbouring RDD frames come from the same drive and look alike, so a random per-image split
    leaks near-duplicates into validation. Whole blocks go to one side instead. Sorted first, so
    the split never depends on file order. Small inputs (tests) use smaller blocks so validation
    is never empty or the whole set.
    """
    order = sorted(names)
    size = min(block, max(1, len(order) // 20))
    blocks = [order[i : i + size] for i in range(0, len(order), size)]
    random.Random(seed).shuffle(blocks)
    n_val = round(len(order) * val_fraction)
    out: dict[str, str] = {}
    taken = 0
    for b in blocks:
        part = "val" if taken < n_val else "train"
        taken += len(b) if part == "val" else 0
        out.update({n: part for n in b})
    return out


class Source:
    """<country>/train files from the RDD2022 zip, a country zip or an extracted folder."""

    def __init__(self, src: Path, country: str = "India") -> None:
        self.zip = zipfile.ZipFile(src) if src.is_file() else None
        self.root = src
        if self.zip:
            inner = [n for n in self.zip.namelist() if n.endswith(f"/{country}.zip")]
            if inner:  # the figshare release nests one zip per country
                out = src.with_name(f"RDD2022_{country}.zip")
                if not out.exists():
                    print(f"extracting {inner[0]} -> {out}", flush=True)
                    with self.zip.open(inner[0]) as f, out.open("wb") as g:
                        shutil.copyfileobj(f, g, 1 << 20)
                self.zip = zipfile.ZipFile(out)
            self.names = {
                Path(n).name: n for n in self.zip.namelist() if f"/{country}/train/" in "/" + n
            }
        else:
            base = next(src.rglob(f"{country}/train"), None)
            if base is None:
                raise SystemExit(f"No {country}/train folder under {src}")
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
    ap.add_argument("--country", choices=sorted(COUNTRIES), default="India")
    ap.add_argument("--out", type=Path, default=None, help="default ml/data/rdd_<slug>")
    args = ap.parse_args()
    slug, val_fraction = COUNTRIES[args.country]
    out_dir = args.out or ML / "data" / f"rdd_{slug}"

    src = Source(args.src, args.country)
    stems = src.xml_stems()
    if not stems:
        raise SystemExit(
            f"No {args.country}/train XML files found. Is this the RDD2022 release zip?"
        )
    which = split(stems, val_fraction=val_fraction)
    raw: Counter = Counter()
    kept: Counter = Counter()
    images = Counter()
    per_split: dict[str, Counter] = {"train": Counter(), "val": Counter()}
    for i, stem in enumerate(stems):
        img = src.read(stem + ".jpg")
        if img is None:
            continue
        lines, seen = voc_to_yolo(src.read(stem + ".xml") or b"<annotation/>")
        raw.update(seen)
        kept.update(CLASSES[int(ln.split()[0])] for ln in lines)
        part = which[stem]
        images[part] += 1
        per_split[part].update(CLASSES[int(ln.split()[0])] for ln in lines)
        if not lines:
            per_split[part]["background_images"] += 1
        for sub, data in (("images", img), ("labels", "\n".join(lines).encode())):
            d = out_dir / sub / part
            d.mkdir(parents=True, exist_ok=True)
            (d / (stem + (".jpg" if sub == "images" else ".txt"))).write_bytes(data)
        if i % 500 == 0:
            print(f"{i}/{len(stems)}", flush=True)

    yaml = ML / "data" / f"rdd_{slug}.yaml"
    yaml.parent.mkdir(parents=True, exist_ok=True)
    pct = round(val_fraction * 100)
    yaml.write_text(
        f"# Written by ml/prepare_rdd2022.py. RDD2022 {args.country}, seed {SEED}, "
        f"{100 - pct}/{pct} split of {args.country}/train in contiguous blocks of {BLOCK} "
        "images.\n"
        f"path: {out_dir.resolve().as_posix()}\ntrain: images/train\nval: images/val\n"
        "names:\n" + "".join(f"  {i}: {n}\n" for i, n in enumerate(CLASSES)),
        encoding="utf-8",
    )
    summary = {
        "source": str(args.src),
        "country": args.country,
        "seed": SEED,
        "val_fraction": val_fraction,
        "split": f"contiguous blocks of {BLOCK} sorted file names",
        "images": dict(images),
        "raw_labels": dict(raw),
        "kept_boxes": dict(kept),
        "per_split": {k: dict(v) for k, v in per_split.items()},
    }
    (ML / "data" / f"rdd_{slug}_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    print(json.dumps(summary, indent=2))
    print("wrote", yaml)


if __name__ == "__main__":
    main()
