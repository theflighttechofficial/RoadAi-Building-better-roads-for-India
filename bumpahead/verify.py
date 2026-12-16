"""Camera check of bump events (PLAN 6.7): label each jolt from video frames around it.

For every bump event in a session, read 5 frames from t-0.8 s to t+0.2 s, run the detector, keep
the most confident detection and store it as a Detection row with the frame saved as a JPEG.
`hazards.rebuild` then copies the best label and photo onto each hazard.

The detector, the frame reader and the frame writer are passed in, so tests run with fakes and no
model, video or OpenCV. `yolo_detector()` and `cv2_frames()` are the real ones (need `.[ml]`).
"""

from __future__ import annotations

import json
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from sqlmodel import Session, delete, select

from bumpahead import config, store
from bumpahead.db import BumpEvent, Detection, RideSession


@dataclass
class Det:
    """One detection on one frame."""

    cls: str
    conf: float
    bbox: tuple[float, float, float, float]  # x1, y1, x2, y2 in pixels


Detector = Callable[[Any], list[Det]]
FrameReader = Callable[[str, Sequence[float]], list[Any]]
FrameWriter = Callable[[Any, Path], None]


def frame_times(event_t: float, video_start: float, offset_s: float = 0.0) -> list[float]:
    """Seconds into the video of the frames to check for an event at unix time event_t."""
    base = event_t - video_start + offset_s
    return [base + d for d in config.VERIFY_FRAME_OFFSETS_S]


def best_detection(frames: list[Any], times: list[float], detector: Detector,
                   min_conf: float = config.VERIFY_MIN_CONF) -> tuple[Det, int] | None:
    """Most confident detection over the frames, with the index of its frame."""
    best: tuple[Det, int] | None = None
    for i, frame in enumerate(frames):
        if frame is None:
            continue
        for d in detector(frame):
            if d.conf >= min_conf and d.cls in config.CAMERA_CLASSES + ["speed_breaker"]:
                if best is None or d.conf > best[0].conf:
                    best = (d, i)
    return best


def verify_session(
    db: Session, session_id: str, detector: Detector, read_frames: FrameReader | None = None,
    save_frame: FrameWriter | None = None, video: str | None = None, offset_s: float = 0.0,
) -> dict[str, int]:
    """Label the bump events of one session. Replaces earlier detections of that session.

    Returns counts: events, checked (inside the video), labelled.
    """
    sess = db.get(RideSession, session_id)
    if sess is None:
        raise ValueError(f"no session {session_id}")
    video = video or sess.video_path
    if not video or not Path(video).exists():
        raise ValueError(f"session {session_id} has no video; pass --video")
    if sess.video_started_at is None and offset_s == 0.0:
        raise ValueError("video start time unknown; pass --offset-seconds (see PLAN 6.7)")
    start = sess.video_started_at or sess.started_at
    read_frames = read_frames or cv2_frames
    save_frame = save_frame or cv2_save

    db.exec(delete(Detection).where(Detection.session_id == session_id))
    events = db.exec(select(BumpEvent).where(BumpEvent.session_id == session_id)
                     .order_by(BumpEvent.t)).all()
    out_dir = store.motion_dir(session_id) / "frames"
    counts = {"events": len(events), "checked": 0, "labelled": 0}
    for ev in events:
        times = frame_times(ev.t, start, offset_s)
        if times[0] < 0:
            continue
        frames = read_frames(video, times)
        if not any(f is not None for f in frames):
            continue
        counts["checked"] += 1
        found = best_detection(frames, times, detector)
        if found is None:
            continue
        det, i = found
        out_dir.mkdir(parents=True, exist_ok=True)
        path = out_dir / f"event-{ev.id}.jpg"
        save_frame(frames[i], path)
        # model_validate, because "cls" clashes with SQLModel's constructor argument name.
        db.add(Detection.model_validate({
            "session_id": session_id, "t": start + times[i] - offset_s, "cls": det.cls,
            "conf": round(det.conf, 4), "bbox": json.dumps([round(v, 1) for v in det.bbox]),
            "frame_path": str(path), "bump_event_id": ev.id}))
        counts["labelled"] += 1
    db.commit()
    return counts


def class_thresholds(path: Path = config.CAMERA_THRESHOLDS,
                     model: str | None = None) -> dict[str, float]:
    """Per-class minimum confidence from ml/operating_point.py's e2_thresholds.json.

    Uses the entry for `model` (a weights file stem, for example "bumpahead_yolo26n"); if absent,
    the model named in ml/weights/bumpahead_camera.json; else nothing (VERIFY_MIN_CONF applies).
    """
    if not Path(path).exists():
        return {}
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if model not in data:
        meta = Path(config.VERIFY_WEIGHTS).with_suffix(".json")
        if meta.exists():
            model = json.loads(meta.read_text(encoding="utf-8")).get("model")
    entry = data.get(model or "", {})
    return {c: float(v["conf"]) for c, v in entry.items() if isinstance(v, dict) and "conf" in v}


def keep_confident(dets: list[Det], thresholds: dict[str, float],
                   default: float = config.VERIFY_MIN_CONF) -> list[Det]:
    """Drop detections below their class threshold (or the default for other classes)."""
    return [d for d in dets if d.conf >= thresholds.get(d.cls, default)]


# --- Real implementations (need `pip install -e ".[ml]"`) ----------------------------------

def yolo_detector(weights: Path = config.VERIFY_WEIGHTS) -> Detector:
    """Ultralytics YOLO model (.pt or .onnx) as a Detector, with per-class thresholds.

    Class names come from the weights file. Thresholds come from class_thresholds().
    """
    from ultralytics import YOLO

    if not Path(weights).exists():
        raise FileNotFoundError(f"weights not found: {weights} (see ml/HP_TRAINING.md)")
    model = YOLO(str(weights), task="detect")
    thresholds = class_thresholds(model=Path(weights).stem)

    def detect(frame: Any) -> list[Det]:
        # VERIFY_MIN_CONF is a floor: best_detection() drops anything below it anyway.
        res = model.predict(frame, conf=config.VERIFY_MIN_CONF, verbose=False)[0]
        names = res.names
        dets = [Det(names[int(c)], float(p), tuple(float(v) for v in xyxy))  # type: ignore[arg-type]
                for c, p, xyxy in zip(res.boxes.cls, res.boxes.conf, res.boxes.xyxy, strict=True)]
        return keep_confident(dets, thresholds)

    return detect


def cv2_frames(video: str, seconds: Sequence[float]) -> list[Any]:
    """Read frames at the given times (None where the video has no frame)."""
    import cv2

    cap = cv2.VideoCapture(video)
    out = []
    try:
        for s in seconds:
            cap.set(cv2.CAP_PROP_POS_MSEC, max(0.0, s) * 1000.0)
            ok, frame = cap.read()
            out.append(frame if ok else None)
    finally:
        cap.release()
    return out


def cv2_save(frame: Any, path: Path) -> None:
    """Save a frame as JPEG, quality 85."""
    import cv2

    cv2.imwrite(str(path), frame, [cv2.IMWRITE_JPEG_QUALITY, 85])
