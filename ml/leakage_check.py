"""Leakage check: near-duplicate images across the train / held-out split (decision D18).

RDD2022 China_MotorBike and India images come from driving sequences, so neighbouring frames can
look almost the same. The splits are made in blocks of 50 file names, but a sequence can still
cross a block edge. This script computes a perceptual hash (pHash, the same method as the
imagehash library: 32x32 greyscale, 2-D DCT, 8x8 low frequencies above their median) for every
train and held-out image and counts held-out images with a train image at Hamming distance
<= MAX_DIST.

Writes eval/results/e2_leakage.csv (one row per dataset) and e2_leakage_pairs.csv (every pair
found). Also writes a "clean" held-out subset per dataset: held-out images with no train image
within CLEAN_DIST (stricter than MAX_DIST), as ml/data/<dataset>_clean.txt and .yaml.
ml/evaluate.py scores these as rdd_cmb_clean and rdd_india_clean. Needs only Pillow, NumPy and
SciPy.

    python ml/leakage_check.py
"""

from __future__ import annotations

import csv
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.fft import dct

ML = Path(__file__).resolve().parent
ROOT = ML.parent
OUT = ROOT / "eval" / "results"
MAX_DIST = 6  # Hamming distance on a 64-bit pHash; <= 6 is a common near-duplicate cut-off
LIMIT_SHARE = 0.02  # more than 2 % of held-out images with a near-duplicate counts as leakage
CLEAN_DIST = 10  # clean subset: no train image within this distance (margin over MAX_DIST)
DATASETS = {
    "rdd_cmb": ML / "data" / "rdd_cmb" / "images",
    "rdd_india": ML / "data" / "rdd_india" / "images",
}


def phash(path: Path) -> int:
    """64-bit perceptual hash of an image (imagehash.phash method, hash_size 8)."""
    img = Image.open(path).convert("L").resize((32, 32), Image.Resampling.LANCZOS)
    pixels = np.asarray(img, dtype=np.float64)
    freq = dct(dct(pixels, axis=0, norm=None), axis=1, norm=None)[:8, :8]
    bits = (freq > np.median(freq)).flatten()
    return int("".join("1" if b else "0" for b in bits), 2)


def hashes(folder: Path) -> tuple[list[str], np.ndarray]:
    """File names and hashes of every .jpg in a folder."""
    files = sorted(folder.glob("*.jpg"))
    return [f.name for f in files], np.array([phash(f) for f in files], dtype=np.uint64)


def near_pairs(test: np.ndarray, train: np.ndarray, max_dist: int = MAX_DIST) -> list[tuple]:
    """(test index, train index, distance) for every pair at Hamming distance <= max_dist."""
    out = []
    for i, h in enumerate(test):
        dist = np.bitwise_count(np.bitwise_xor(train, h))
        for j in np.flatnonzero(dist <= max_dist):
            out.append((i, int(j), int(dist[j])))
    return out


def write_clean(name: str, images: Path, clean: list[Path]) -> None:
    """ml/data/<name>_clean.txt (image paths) and <name>_clean.yaml for ml/evaluate.py."""
    data = ML / "data"
    lst = data / f"{name}_clean.txt"
    lst.write_text("".join(f"{p.as_posix()}\n" for p in clean), encoding="utf-8")
    (data / f"{name}_clean.yaml").write_text(
        f"# Written by ml/leakage_check.py. Held-out images of {name} with no train image within\n"
        f"# pHash Hamming distance {CLEAN_DIST} (decision D18).\n"
        f"path: {data.as_posix()}\ntrain: {lst.name}\nval: {lst.name}\n"
        "names:\n  0: pothole\n  1: crack\n",
        encoding="utf-8",
    )


def check(name: str, images: Path) -> tuple[dict, list[dict]]:
    """Summary row and pair rows for one dataset."""
    train_names, train = hashes(images / "train")
    test_names, test = hashes(images / "val")
    pairs = near_pairs(test, train)
    hit = {i for i, _, _ in pairs}
    loose = {i for i, _, _ in near_pairs(test, train, CLEAN_DIST)}
    clean = [images / "val" / test_names[i] for i in range(len(test_names)) if i not in loose]
    write_clean(name, images, clean)
    share = len(hit) / len(test_names) if test_names else 0.0
    summary = {
        "dataset": name,
        "train_images": len(train_names),
        "heldout_images": len(test_names),
        "heldout_with_near_duplicate": len(hit),
        "share": round(share, 4),
        "pairs": len(pairs),
        "max_hamming": MAX_DIST,
        "limit_share": LIMIT_SHARE,
        "leakage": "yes" if share > LIMIT_SHARE else "no",
        "clean_images": len(clean),
        "clean_dist": CLEAN_DIST,
    }
    rows = [{"dataset": name, "heldout": test_names[i], "train": train_names[j], "hamming": d}
            for i, j, d in sorted(pairs, key=lambda p: (p[2], p[0]))]
    return summary, rows


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    summaries, pairs = [], []
    for name, folder in DATASETS.items():
        if not (folder / "val").exists():
            print(f"skip {name}: {folder} not prepared")
            continue
        s, p = check(name, folder)
        summaries.append(s)
        pairs += p
        print(s)
    if not summaries:
        raise SystemExit("no prepared dataset found under ml/data")
    with (OUT / "e2_leakage.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(summaries[0]))
        w.writeheader()
        w.writerows(summaries)
    with (OUT / "e2_leakage_pairs.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["dataset", "heldout", "train", "hamming"])
        w.writeheader()
        w.writerows(pairs)
    print(f"wrote {OUT / 'e2_leakage.csv'} and e2_leakage_pairs.csv ({len(pairs)} pairs)")


if __name__ == "__main__":
    main()
