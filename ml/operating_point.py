"""E2 operating point: per-class confidence thresholds, precision/recall at them, failure gallery.

mAP (ml/evaluate.py) summarises a model over every threshold. The app has to pick one threshold
per class. A wrong "pothole" on the map costs more trust than a missed one, so the threshold is
the lowest confidence where precision on VALIDATION is at least TARGET_PRECISION (0.8). If no
threshold reaches it, the one with the best precision is used and the row says so.

Thresholds are chosen on rdd_india_val only. Every other split (rdd_cmb_val, mwpd_*) is then
scored at those fixed thresholds, so their numbers are honest held-out results.

Writes:
- eval/results/e2_thresholds.json  model -> class -> {conf, precision, recall, n_gt, met_target}
- eval/results/e2_operating.csv    model x split x class: threshold, TP, FP, FN, P, R
- docs/failures/camera/<model>/<split>/  the 12 most confident false positives and 12 misses
  (with --gallery; RDD2022 splits only, because MWPD holds third-party web photos)

    python ml/operating_point.py --device 0 [--weights ml/weights/bumpahead_camera.pt] [--gallery]
"""

from __future__ import annotations

import argparse
import csv
import json
from collections.abc import Iterable
from pathlib import Path

ML = Path(__file__).resolve().parent
ROOT = ML.parent
RESULTS = ROOT / "eval" / "results"
GALLERY = ROOT / "docs" / "failures" / "camera"
BASELINE = ML / "weights" / "baselines" / "roadai_may2026_best.pt"
TARGET_PRECISION = 0.8  # chosen (plan doc): a wrong pothole costs more trust than a miss
IOU = 0.5  # standard PASCAL VOC match: a prediction is right when IoU with a label >= 0.5
CHOOSE_ON = "rdd_india_val"
PRED_CONF = 0.01  # keep nearly every prediction so the threshold search sees the whole curve
GALLERY_N = 12
CLASSES = ("pothole", "crack")

Box = tuple[float, float, float, float]  # x1, y1, x2, y2 (pixels or normalised, consistent)


def map_name(name: str) -> str | None:
    """Model class name -> BumpAhead class. Works for our models and the Road-AI baseline,
    whose classes are "Pothole" and three "... crack" types ("other corruption" is dropped)."""
    n = name.lower()
    if "pothole" in n:
        return "pothole"
    if "crack" in n:
        return "crack"
    return None


def iou(a: Box, b: Box) -> float:
    ix = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    iy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    inter = ix * iy
    union = (a[2] - a[0]) * (a[3] - a[1]) + (b[2] - b[0]) * (b[3] - b[1]) - inter
    return inter / union if union > 0 else 0.0


def match_image(
    preds: list[tuple[str, float, Box]], gts: list[tuple[str, Box]], thr: float = IOU
) -> tuple[list[tuple[str, float, bool]], list[int]]:
    """Greedy match, most confident first, within each class.

    Returns (scored predictions as (cls, conf, is_true_positive), indices of unmatched labels).
    """
    used: set[int] = set()
    scored = []
    for cls, conf, box in sorted(preds, key=lambda p: -p[1]):
        best, best_i = 0.0, -1
        for i, (gcls, gbox) in enumerate(gts):
            if gcls != cls or i in used:
                continue
            o = iou(box, gbox)
            if o > best:
                best, best_i = o, i
        hit = best >= thr
        if hit:
            used.add(best_i)
        scored.append((cls, conf, hit))
    return scored, [i for i in range(len(gts)) if i not in used]


def pr_at(scored: Iterable[tuple[float, bool]], n_gt: int, conf: float) -> tuple[int, int, int]:
    """TP, FP, FN when keeping predictions with confidence >= conf.

    Matching is done once at the lowest confidence, so a label matched by a prediction that the
    threshold later removes counts as missed: FN = n_gt - TP.
    """
    tp = fp = 0
    for c, hit in scored:
        if c >= conf:
            tp += hit
            fp += not hit
    return tp, fp, n_gt - tp


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float] | None:
    """95 % Wilson score interval for a proportion k/n (stays inside 0..1 for small n)."""
    if n <= 0:
        return None
    p = k / n
    d = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / d
    half = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / d
    return round(max(0.0, centre - half), 4), round(min(1.0, centre + half), 4)


def choose_threshold(
    scored: list[tuple[float, bool]], n_gt: int, target: float = TARGET_PRECISION
) -> dict:
    """Lowest confidence whose precision is >= target (that keeps recall highest).

    If no confidence reaches the target, the one with the highest precision (ties: higher
    recall) is returned with met_target False.
    """
    pts = sorted(scored, key=lambda s: -s[0])
    tp = fp = 0
    best_ok = None
    best_any = None
    for i, (c, hit) in enumerate(pts):
        tp += hit
        fp += not hit
        if i + 1 < len(pts) and pts[i + 1][0] == c:
            continue  # same confidence: decide after the whole tie
        p = tp / (tp + fp)
        r = tp / n_gt if n_gt else 0.0
        point = {"conf": round(c, 4), "precision": round(p, 4), "recall": round(r, 4)}
        if p >= target:
            best_ok = point  # lower confidences come later, so the last one wins
        if best_any is None or (p, r) > (best_any["precision"], best_any["recall"]):
            best_any = point
    chosen = best_ok or best_any or {"conf": 1.0, "precision": 0.0, "recall": 0.0}
    return {**chosen, "n_gt": n_gt, "met_target": best_ok is not None, "target": target}


def xywhn_to_xyxy(cx: float, cy: float, w: float, h: float, iw: int, ih: int) -> Box:
    return ((cx - w / 2) * iw, (cy - h / 2) * ih, (cx + w / 2) * iw, (cy + h / 2) * ih)


def read_labels(path: Path, iw: int, ih: int, pothole_only: bool) -> list[tuple[str, Box]]:
    out = []
    if path.exists():
        for ln in path.read_text(encoding="utf-8").splitlines():
            p = ln.split()
            if len(p) < 5:
                continue
            cls = CLASSES[int(p[0])]
            if pothole_only and cls != "pothole":
                continue
            out.append((cls, xywhn_to_xyxy(*map(float, p[1:5]), iw, ih)))
    return out


def predict_split(model, images: list[Path], pothole_only: bool, device, imgsz: int) -> list[dict]:
    """Predictions and labels for every image of a split."""
    from evaluate import label_for

    out = []
    for i in range(0, len(images), 32):
        batch = images[i : i + 32]
        results = model.predict(
            [str(p) for p in batch], conf=PRED_CONF, imgsz=imgsz, device=device, verbose=False
        )
        for img, res in zip(batch, results, strict=True):
            ih, iw = res.orig_shape
            preds = []
            for c, p, xyxy in zip(res.boxes.cls, res.boxes.conf, res.boxes.xyxy, strict=True):
                cls = map_name(res.names[int(c)])
                if cls is None or (pothole_only and cls != "pothole"):
                    continue
                preds.append((cls, float(p), tuple(float(v) for v in xyxy)))
            gts = read_labels(label_for(img), iw, ih, pothole_only)
            out.append({"image": img, "preds": preds, "gts": gts})
    return out


def score_split(items: list[dict]) -> dict[str, dict]:
    """Per class: scored predictions (conf, hit) and label count, plus per-image matches."""
    per = {c: {"scored": [], "n_gt": 0} for c in CLASSES}
    for it in items:
        scored, missed = match_image(it["preds"], it["gts"])
        it["scored"], it["missed"] = scored, missed
        for cls, conf, hit in scored:
            per[cls]["scored"].append((conf, hit))
        for cls, _ in it["gts"]:
            per[cls]["n_gt"] += 1
    return per


def save_gallery(items: list[dict], thresholds: dict, out: Path) -> int:
    """The most confident false positives and the misses at the chosen thresholds, as JPEGs
    with the label boxes in green and the predictions in red."""
    import cv2

    fps, misses = [], []
    for it in items:
        for (cls, conf, hit), (_, _, box) in zip(
            it["scored"], sorted(it["preds"], key=lambda p: -p[1]), strict=True
        ):
            if not hit and conf >= thresholds[cls]["conf"]:
                fps.append((conf, it, cls, box))
        kept = [p for p in it["preds"] if p[1] >= thresholds[p[0]]["conf"]]
        _, missed = match_image(kept, it["gts"])
        for i in missed:
            cls, box = it["gts"][i]
            misses.append(((box[2] - box[0]) * (box[3] - box[1]), it, cls, box))
    out.mkdir(parents=True, exist_ok=True)
    n = 0
    for kind, rows in (
        ("fp", sorted(fps, key=lambda r: -r[0])),
        ("miss", sorted(misses, key=lambda r: -r[0])),
    ):
        for k, (_, it, cls, box) in enumerate(rows[:GALLERY_N]):
            img = cv2.imread(str(it["image"]))
            if img is None:
                continue
            for _, gbox in it["gts"]:
                cv2.rectangle(
                    img, tuple(map(int, gbox[:2])), tuple(map(int, gbox[2:])), (0, 200, 0), 2
                )
            colour = (0, 0, 255) if kind == "fp" else (0, 200, 255)
            cv2.rectangle(img, tuple(map(int, box[:2])), tuple(map(int, box[2:])), colour, 3)
            cv2.imwrite(str(out / f"{kind}_{k:02d}_{cls}_{it['image'].stem[:40]}.jpg"), img)
            n += 1
    return n


def trained_weights() -> list[Path]:
    """Every trained model in ml/weights/ (bumpahead_camera.pt is a copy of one, so skipped)."""
    return sorted(
        p for p in (ML / "weights").glob("bumpahead_*.pt") if p.stem != "bumpahead_camera"
    )


def main() -> None:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--weights", type=Path, nargs="*", default=None)
    ap.add_argument("--no-baseline", action="store_true")
    ap.add_argument("--device", default=None)
    ap.add_argument("--imgsz", type=int, default=640)
    ap.add_argument("--gallery", action="store_true", help="save failure images per split")
    args = ap.parse_args()

    import sys

    sys.path.insert(0, str(ML))
    from evaluate import read_yaml, splits, val_images
    from ultralytics import YOLO

    todo = splits()
    if CHOOSE_ON not in todo:
        raise SystemExit(f"{CHOOSE_ON} not prepared: run ml/prepare_rdd2022.py first")
    weights = args.weights or trained_weights()
    if not args.no_baseline and BASELINE.exists():
        weights = [*weights, BASELINE]
    if not weights:
        raise SystemExit(
            f"no model to score: train first, or copy the Road-AI baseline to {BASELINE}"
        )
    thresholds: dict = {}
    rows: list[dict] = []
    for wt in weights:
        name = "previous_baseline_roadai_may2026" if wt == BASELINE else wt.stem
        model = YOLO(str(wt))
        per_split = {}
        for split, y in todo.items():
            cfg = read_yaml(y)
            items = predict_split(
                model, val_images(cfg), cfg.get("pothole_only") == "true", args.device, args.imgsz
            )
            per_split[split] = (items, score_split(items), cfg.get("pothole_only") == "true")
        _, per, _ = per_split[CHOOSE_ON]
        thresholds[name] = {c: choose_threshold(per[c]["scored"], per[c]["n_gt"]) for c in CLASSES}
        thresholds[name]["chosen_on"] = CHOOSE_ON
        for split, (items, per, pothole_only) in per_split.items():
            for c in CLASSES:
                if pothole_only and c != "pothole":
                    continue
                t = thresholds[name][c]["conf"]
                tp, fp, fn = pr_at(per[c]["scored"], per[c]["n_gt"], t)
                p_ci = wilson(tp, tp + fp) or ("", "")
                r_ci = wilson(tp, per[c]["n_gt"]) or ("", "")
                rows.append(
                    {
                        "model": name,
                        "split": split,
                        "class": c,
                        "threshold": t,
                        "images": len(items),
                        "labels": per[c]["n_gt"],
                        "tp": tp,
                        "fp": fp,
                        "fn": fn,
                        "precision": round(tp / (tp + fp), 4) if tp + fp else "",
                        "recall": round(tp / per[c]["n_gt"], 4) if per[c]["n_gt"] else "",
                        "precision_ci95": f"{p_ci[0]}-{p_ci[1]}" if p_ci[0] != "" else "",
                        "recall_ci95": f"{r_ci[0]}-{r_ci[1]}" if r_ci[0] != "" else "",
                        "data_source": "real",
                        "note": "threshold chosen on "
                        + CHOOSE_ON
                        + ("" if split != CHOOSE_ON else " (same set: optimistic)"),
                    }
                )
            # MWPD images are web photos, some from stock libraries: never copy them into the repo.
            if args.gallery and wt != BASELINE and not split.startswith("mwpd"):
                n = save_gallery(items, thresholds[name], GALLERY / name / split)
                print(f"{name} {split}: {n} gallery images")
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / "e2_thresholds.json").write_text(json.dumps(thresholds, indent=2), encoding="utf-8")
    with (RESULTS / "e2_operating.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} rows -> {RESULTS / 'e2_operating.csv'}")


if __name__ == "__main__":
    main()
