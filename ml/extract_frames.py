"""Extract frames from ride videos for labelling (Chennai test sets, PLAN 6.8).

Two modes:
  --every S        one frame every S seconds of video (good coverage, many empty frames)
  --session FILE   frames around each bump event of an exported session JSON (bumpahead-session
                   format), using its video_started_at; the frames most likely to show a pothole

Usage:
  python ml/extract_frames.py --video ride.webm --every 2 --out ml/data/frames/day
  python ml/extract_frames.py --video ride.webm --session ride.json --out ml/data/frames/night
Needs OpenCV (pip install -e ".[ml]").
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

OFFSETS_S = [-0.8, -0.3, 0.2]  # subset of bumpahead.config.VERIFY_FRAME_OFFSETS_S


def times_every(duration_s: float, every_s: float) -> list[float]:
    """0, S, 2S, ... below duration."""
    n = int(duration_s // every_s) + 1
    return [round(i * every_s, 3) for i in range(n) if i * every_s < duration_s]


def times_around_events(session: dict, offsets: list[float] = OFFSETS_S) -> list[float]:
    """Video times (s) around each bump event of an exported session."""
    start = session["session"].get("video_started_at")
    if start is None:
        raise SystemExit("session has no video_started_at; use --every instead")
    out = sorted({round(e["t"] - start + d, 3) for e in session.get("events", []) for d in offsets})
    return [t for t in out if t >= 0]


def main() -> None:
    import cv2

    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--video", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--every", type=float)
    g.add_argument("--session", type=Path)
    args = ap.parse_args()

    cap = cv2.VideoCapture(str(args.video))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    duration = (cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0) / fps
    if args.every:
        times = times_every(duration, args.every)
    else:
        times = times_around_events(json.loads(args.session.read_text(encoding="utf-8")))
    args.out.mkdir(parents=True, exist_ok=True)
    n = 0
    for t in times:
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000.0)
        ok, frame = cap.read()
        if ok:
            cv2.imwrite(
                str(args.out / f"{args.video.stem}_{int(t * 1000):08d}.jpg"),
                frame,
                [cv2.IMWRITE_JPEG_QUALITY, 92],
            )
            n += 1
    cap.release()
    print(f"{n} frames -> {args.out}")


if __name__ == "__main__":
    main()
