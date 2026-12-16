"""MWPD (Multi-Weather Pothole Detection v2) as a held-out test set for the camera model (D17).

MWPD v2 (Parvin, Munsy, Nur; Mendeley Data, doi:10.17632/s5hx9n2jc3.2; CC BY 4.0) has pothole
boxes in normal and rainy weather, by day, at twilight and at night. BumpAhead never trains on it:
it only tests how the model holds up in rain and at night, which the hackathon rules ask about.

Only MWPD's own valid and test folders are used. Its train folder is a Roboflow export with about
3 augmented copies of each photo, which would make test numbers look more certain than they are.

MWPD ships no weather or light tag per image. So this script:
1. writes ml/data/mwpd_conditions.csv with each image's mean brightness and an automatic
   "dark" / "lit" guess, plus empty `light` and `rain` columns for a person to fill in;
2. writes ml/data/mwpd_review.html, a contact sheet to fill those columns quickly;
3. writes one dataset YAML per subset: mwpd_all (every image), mwpd_dark_auto (the brightness
   guess; named "auto" so no one mistakes it for checked night labels), and, once the CSV has
   human tags, mwpd_night, mwpd_twilight, mwpd_day and mwpd_rain.

    python ml/prepare_mwpd.py --src data/external/mwpd/mwpd_v2.zip
    python ml/prepare_mwpd.py --conditions-only     # after filling light/rain in the CSV
"""

from __future__ import annotations

import argparse
import csv
import html
import json
import zipfile
from collections import Counter
from pathlib import Path

ML = Path(__file__).resolve().parent
ROOT = ML.parent
OUT = ML / "data" / "mwpd"
CSV = ML / "data" / "mwpd_conditions.csv"
REVIEW = ML / "data" / "mwpd_review.html"
CLASSES = ["pothole", "crack"]  # same ids as the trained model; MWPD only has pothole (id 0)
SPLITS = ("valid", "test")  # MWPD folders used; train is skipped (augmented copies)
DARK_LUMA = 70.0  # chosen: mean grey level (0-255) below which an image is guessed "dark"
LIGHT_TAGS = ("day", "twilight", "night")
MIN_SUBSET = 10  # chosen: a tagged subset smaller than this gives no usable number; it is skipped
CSV_COLUMNS = [
    "file",
    "mwpd_split",
    "boxes",
    "mean_luma",
    "auto_light",
    "light",
    "rain",
    "tag_source",
]


def auto_light(mean_luma: float, dark: float = DARK_LUMA) -> str:
    """Brightness guess: "dark" or "lit". A guess only; people fill the real `light` column."""
    return "dark" if mean_luma < dark else "lit"


def keep_pothole(lines: list[str]) -> list[str]:
    """MWPD labels with class 0 (its only class, "Potholes") as our pothole id 0."""
    return [" ".join(["0", *ln.split()[1:]]) for ln in lines if ln.split() and ln.split()[0] == "0"]


def subsets(rows: list[dict]) -> dict[str, list[str]]:
    """Subset name -> image files. Human tags win; the auto guess is its own subset."""
    out: dict[str, list[str]] = {"mwpd_all": [r["file"] for r in rows]}
    out["mwpd_dark_auto"] = [r["file"] for r in rows if r["auto_light"] == "dark"]
    for tag in LIGHT_TAGS:
        files = [r["file"] for r in rows if (r.get("light") or "").strip().lower() == tag]
        if len(files) >= MIN_SUBSET:
            out[f"mwpd_{tag}"] = files
    rain = [r["file"] for r in rows if (r.get("rain") or "").strip().lower() in ("y", "yes", "1")]
    if len(rain) >= MIN_SUBSET:
        out["mwpd_rain"] = rain
    return out


def dataset_yaml(name: str, list_file: Path, note: str) -> str:
    """Ultralytics dataset YAML whose val set is a list of image paths. pothole_only marks
    sets with no crack labels: evaluate.py then reports the pothole class only."""
    return (
        f"# Written by ml/prepare_mwpd.py. {note}\n"
        f"path: {list_file.parent.resolve().as_posix()}\n"
        f"train: {list_file.name}\nval: {list_file.name}\n"
        "pothole_only: true\n"
        "names:\n" + "".join(f"  {i}: {n}\n" for i, n in enumerate(CLASSES))
    )


def write_subsets(rows: list[dict]) -> dict[str, int]:
    """Write ml/data/<subset>.txt (absolute image paths) and ml/data/<subset>.yaml."""
    counts = {}
    for name, files in subsets(rows).items():
        lst = ML / "data" / f"{name}.txt"
        lst.write_text(
            "".join(f"{(OUT / 'images' / f).resolve().as_posix()}\n" for f in files),
            encoding="utf-8",
        )
        note = {
            "mwpd_all": "Every MWPD valid+test image.",
            "mwpd_dark_auto": f"Images with mean brightness under {DARK_LUMA:g} (automatic guess, "
            "not checked by a person).",
        }.get(name, "Images a person tagged in ml/data/mwpd_conditions.csv.")
        (ML / "data" / f"{name}.yaml").write_text(dataset_yaml(name, lst, note), encoding="utf-8")
        counts[name] = len(files)
    return counts


def mean_luma(path: Path) -> float:
    import cv2

    img = cv2.imread(str(path), cv2.IMREAD_GRAYSCALE)
    return float(img.mean()) if img is not None else -1.0


def extract(src: Path) -> list[dict]:
    """Copy MWPD valid+test images and labels into ml/data/mwpd/ and measure brightness."""
    z = zipfile.ZipFile(src)
    rows = []
    for name in sorted(z.namelist()):
        parts = name.split("/")
        if len(parts) < 3 or parts[-2] != "images" or parts[-3] not in SPLITS:
            continue
        stem = Path(parts[-1]).stem
        label_name = "/".join([*parts[:-2], "labels", stem + ".txt"])
        lines = (
            z.read(label_name).decode("utf-8").splitlines() if label_name in z.namelist() else []
        )
        keep = keep_pothole(lines)
        fname = f"{parts[-3]}_{parts[-1]}"  # valid_/test_ prefix: names are unique across both
        for sub, data in (("images", z.read(name)), ("labels", "\n".join(keep).encode())):
            d = OUT / sub
            d.mkdir(parents=True, exist_ok=True)
            ext = Path(fname).suffix if sub == "images" else ".txt"
            (d / (Path(fname).stem + ext)).write_bytes(data)
        luma = mean_luma(OUT / "images" / fname)
        rows.append(
            {
                "file": fname,
                "mwpd_split": parts[-3],
                "boxes": len(keep),
                "mean_luma": round(luma, 1),
                "auto_light": auto_light(luma),
                "light": "",
                "rain": "",
                "tag_source": "",
            }
        )
    return rows


def read_csv() -> list[dict]:
    with CSV.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(rows: list[dict]) -> None:
    """Write the conditions CSV, keeping tags a person already filled in."""
    old = {r["file"]: r for r in read_csv()} if CSV.exists() else {}
    for r in rows:
        for k in ("light", "rain", "tag_source"):
            r[k] = (old.get(r["file"]) or {}).get(k, "") or r[k]
    with CSV.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        w.writeheader()
        w.writerows(rows)


def write_review(rows: list[dict]) -> None:
    """Contact sheet: every image with its file name and brightness guess, darkest first."""
    cells = []
    for r in sorted(rows, key=lambda r: float(r["mean_luma"])):
        src = (OUT / "images" / r["file"]).resolve().as_uri()
        cells.append(
            f'<figure><img loading="lazy" src="{src}"><figcaption>{html.escape(r["file"])}<br>'
            f"luma {r['mean_luma']} · auto {r['auto_light']}</figcaption></figure>"
        )
    REVIEW.write_text(
        "<!doctype html><meta charset=utf-8><title>MWPD condition review</title><style>"
        "body{font:13px system-ui;margin:16px}div{display:grid;"
        "grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:8px}"
        "img{width:100%;height:150px;object-fit:cover}figure{margin:0}</style>"
        "<h1>MWPD condition review</h1><p>Fill <code>light</code> (day, twilight, night) and "
        "<code>rain</code> (y or n) in ml/data/mwpd_conditions.csv, then run "
        "<code>python ml/prepare_mwpd.py --conditions-only</code>. Darkest images first.</p>"
        f"<div>{''.join(cells)}</div>",
        encoding="utf-8",
    )


def main() -> None:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--src", type=Path, default=ROOT / "data" / "external" / "mwpd" / "mwpd_v2.zip")
    ap.add_argument(
        "--conditions-only", action="store_true", help="only rebuild the subset YAMLs from the CSV"
    )
    args = ap.parse_args()
    if args.conditions_only:
        if not CSV.exists():
            raise SystemExit(f"{CSV} not found: run without --conditions-only first")
        rows = read_csv()
    else:
        if not args.src.exists():
            raise SystemExit(f"{args.src} not found. Download MWPD v2 (see ml/DATASET_CARD.md)")
        rows = extract(args.src)
        write_csv(rows)
        rows = read_csv()
        write_review(rows)
    counts = write_subsets(rows)
    summary = {
        "source": "MWPD v2, doi:10.17632/s5hx9n2jc3.2, CC BY 4.0",
        "images": len(rows),
        "boxes": sum(int(r["boxes"]) for r in rows),
        "by_mwpd_split": dict(Counter(r["mwpd_split"] for r in rows)),
        "auto_light": dict(Counter(r["auto_light"] for r in rows)),
        "subsets": counts,
        "dark_luma_threshold": DARK_LUMA,
    }
    (ML / "data" / "mwpd_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
