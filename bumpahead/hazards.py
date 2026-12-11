"""Hazard rebuild (PLAN 6.3). Deterministic: hazards are recomputed from raw data every time.

Steps:
1. DBSCAN on all bump events, haversine metric, eps = CLUSTER_EPS_M, min_samples = 1.
2. Split each cluster by heading (complete linkage): events whose headings differ by more
   than HEADING_SPLIT_DEG end up in separate hazards. Events with no heading join the
   largest group.
3. Position = median lat/lon of the events; heading = circular mean.
4. Clean passes: a session whose track passes within CLEAN_PASS_RADIUS_M of the hazard,
   heading within CLEAN_PASS_HEADING_DEG, at >= SPEED_GATE_KMH, with no bump event of that
   session within CLEAN_PASS_NO_BUMP_M, adds one clean pass.
5. confidence = (sessions_hit + 1) / (sessions_hit + passes_clean + 2)
6. status: retired if passes_clean >= RETIRE_MIN_CLEAN and conf < RETIRE_MAX_CONF;
   else confirmed if (sessions_hit >= 2 and conf >= 0.5) or a camera label with conf >= 0.5;
   else candidate.

Hazard ids are kept stable across rebuilds where possible: a new hazard reuses the id of the
nearest old hazard within CLUSTER_EPS_M going the same way.
"""

from __future__ import annotations

import math
import statistics
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any

import numpy as np
from astral import Observer
from astral.sun import elevation
from sklearn.cluster import DBSCAN, AgglomerativeClustering
from sqlmodel import Session, delete, select

from bumpahead import config, store
from bumpahead.danger import danger_breakdown, score
from bumpahead.db import BumpEvent, Detection, Hazard, HazardObservation, RideSession, TrackPoint
from bumpahead.geo import (
    EARTH_RADIUS_M,
    bearing_deg,
    circular_mean_deg,
    haversine_m,
    heading_diff,
    to_local_xy,
)

UNFINISHED_TRIM_AFTER_S = 6 * 3600  # sessions silent this long are treated as finished for trim


@dataclass
class _Draft:
    events: list[BumpEvent]
    lat: float = 0.0
    lon: float = 0.0
    heading: float | None = None
    clean_sessions: set[str] = field(default_factory=set)


def is_night(lat: float, lon: float, t: float) -> bool:
    """True if the sun is below the horizon at this place and unix time (offline, astral)."""
    when = datetime.fromtimestamp(t, tz=UTC)
    return elevation(Observer(latitude=lat, longitude=lon), when) < config.NIGHT_SUN_ELEVATION_DEG


def split_by_heading(events: list[BumpEvent]) -> list[list[BumpEvent]]:
    """Split one spatial cluster so no two events in a group differ by > HEADING_SPLIT_DEG."""
    with_h = [e for e in events if e.heading_deg is not None]
    without = [e for e in events if e.heading_deg is None]
    if len(with_h) <= 1:
        return [events]
    n = len(with_h)
    dist = np.zeros((n, n))
    for i in range(n):
        for j in range(i + 1, n):
            dist[i, j] = dist[j, i] = heading_diff(with_h[i].heading_deg, with_h[j].heading_deg)
    labels = AgglomerativeClustering(n_clusters=None, metric="precomputed", linkage="complete",
                                     distance_threshold=config.HEADING_SPLIT_DEG + 1e-9
                                     ).fit_predict(dist)
    groups: dict[int, list[BumpEvent]] = defaultdict(list)
    for e, lab in zip(with_h, labels, strict=True):
        groups[int(lab)].append(e)
    out = sorted(groups.values(), key=lambda g: (-len(g), min(e.t for e in g)))
    out[0].extend(without)
    return out


def cluster_events(events: list[BumpEvent]) -> list[_Draft]:
    """Steps 1-3: events -> hazard drafts with position and heading."""
    if not events:
        return []
    coords = np.radians([[e.lat, e.lon] for e in events])
    labels = DBSCAN(eps=config.CLUSTER_EPS_M / EARTH_RADIUS_M,
                    min_samples=config.CLUSTER_MIN_SAMPLES,
                    metric="haversine", algorithm="ball_tree").fit_predict(coords)
    clusters: dict[int, list[BumpEvent]] = defaultdict(list)
    for e, lab in zip(events, labels, strict=True):
        clusters[int(lab)].append(e)
    drafts = []
    for evs in clusters.values():
        for grp in split_by_heading(evs):
            d = _Draft(events=grp)
            d.lat = statistics.median(e.lat for e in grp)
            d.lon = statistics.median(e.lon for e in grp)
            d.heading = circular_mean_deg([e.heading_deg for e in grp if e.heading_deg is not None])
            drafts.append(d)
    drafts.sort(key=lambda d: (min(e.t for e in d.events), d.lat, d.lon))
    return drafts


def _point_segment_distance(px: float, py: float, ax: float, ay: float, bx: float,
                            by: float) -> float:
    dx, dy = bx - ax, by - ay
    seg2 = dx * dx + dy * dy
    f = 0.0 if seg2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / seg2))
    return math.hypot(px - (ax + f * dx), py - (ay + f * dy))


def passes_cleanly(draft: _Draft, track: list[TrackPoint], bumps: list[BumpEvent]) -> bool:
    """Step 4 for one session: did this track pass the hazard without a jolt?"""
    gate = config.SPEED_GATE_KMH / 3.6
    for b in bumps:
        if haversine_m(b.lat, b.lon, draft.lat, draft.lon) <= config.CLEAN_PASS_NO_BUMP_M:
            return False
    for a, b in zip(track, track[1:], strict=False):
        if (a.speed_mps or 0) < gate or (b.speed_mps or 0) < gate:
            continue
        ax, ay = to_local_xy(draft.lat, draft.lon, a.lat, a.lon)
        bx, by = to_local_xy(draft.lat, draft.lon, b.lat, b.lon)
        if _point_segment_distance(0.0, 0.0, ax, ay, bx, by) > config.CLEAN_PASS_RADIUS_M:
            continue
        if draft.heading is not None:
            seg_len = math.hypot(bx - ax, by - ay)
            h = bearing_deg(a.lat, a.lon, b.lat, b.lon) if seg_len >= 1.0 else a.heading_deg
            if h is None or heading_diff(h, draft.heading) > config.CLEAN_PASS_HEADING_DEG:
                continue
        return True
    return False


def status_for(sessions_hit: int, passes_clean: int, conf: float,
               label_conf: float | None) -> str:
    """Step 6."""
    if passes_clean >= config.RETIRE_MIN_CLEAN and conf < config.RETIRE_MAX_CONF:
        return "retired"
    if (sessions_hit >= config.CONFIRM_MIN_SESSIONS and conf >= config.CONFIRM_MIN_CONF) or \
            (label_conf is not None and label_conf >= config.CAMERA_CONFIRM_CONF):
        return "confirmed"
    return "candidate"


def _trim_stale_sessions(db: Session) -> None:
    """Apply the privacy trim to sessions that never sent 'finish' (phone died, etc.)."""
    import time

    now = time.time()
    for s in db.exec(select(RideSession).where(RideSession.trimmed == False)).all():  # noqa: E712
        last = db.exec(select(TrackPoint.t).where(TrackPoint.session_id == s.id)
                       .order_by(TrackPoint.t.desc())).first()  # type: ignore[attr-defined]
        if s.ended_at is not None or (last or s.started_at) < now - UNFINISHED_TRIM_AFTER_S:
            store.trim_privacy(db, s.id)


def rebuild(db: Session) -> dict[str, int]:
    """Recompute all hazards and observations from raw data. Returns counts by status."""
    _trim_stale_sessions(db)
    sessions = {s.id: s for s in db.exec(select(RideSession)).all()}
    events = db.exec(select(BumpEvent).order_by(BumpEvent.t)).all()
    drafts = cluster_events(list(events))

    tracks: dict[str, list[TrackPoint]] = defaultdict(list)
    for p in db.exec(select(TrackPoint).order_by(TrackPoint.t)).all():
        tracks[p.session_id].append(p)
    bumps_by_session: dict[str, list[BumpEvent]] = defaultdict(list)
    for e in events:
        bumps_by_session[e.session_id].append(e)

    # Best camera label per bump event (from bumpahead verify).
    best_det: dict[int, Detection] = {}
    for det in db.exec(select(Detection).where(Detection.bump_event_id != None)).all():  # noqa: E711
        cur = best_det.get(det.bump_event_id)  # type: ignore[arg-type]
        if cur is None or det.conf > cur.conf:
            best_det[det.bump_event_id] = det  # type: ignore[index]

    old = list(db.exec(select(Hazard)).all())
    db.exec(delete(HazardObservation))
    db.exec(delete(Hazard))
    db.flush()

    used_ids: set[int] = set()
    counts = {"hazards": 0, "candidate": 0, "confirmed": 0, "retired": 0}
    next_id = max([h.id for h in old if h.id is not None], default=0) + 1
    for d in drafts:
        hit_sessions = sorted({e.session_id for e in d.events})
        for sid, track in tracks.items():
            if sid in hit_sessions:
                continue
            if passes_cleanly(d, track, bumps_by_session.get(sid, [])):
                d.clean_sessions.add(sid)
        sh, pc = len(hit_sessions), len(d.clean_sessions)
        conf = (sh + 1) / (sh + pc + 2)

        dets = [best_det[e.id] for e in d.events if e.id in best_det]
        top = max(dets, key=lambda x: x.conf) if dets else None
        label_conf = top.conf if top else None
        night = sum(1 for e in d.events if is_night(e.lat, e.lon, e.t))
        wet = sum(1 for e in d.events if sessions.get(e.session_id) and
                  sessions[e.session_id].raining)
        brk = danger_breakdown(statistics.median(e.peak for e in d.events), sh, night, wet)

        hid = _reuse_id(d, old, used_ids)
        if hid is None:
            hid = next_id
            next_id += 1
        used_ids.add(hid)
        status = status_for(sh, pc, conf, label_conf)
        db.add(Hazard(
            id=hid, lat=d.lat, lon=d.lon, heading_deg=d.heading, hits=len(d.events),
            sessions_hit=sh, passes_clean=pc, confidence=round(conf, 4), status=status,
            severity=brk["severity"], danger=brk["danger"], night_hits=night, wet_hits=wet,
            first_seen=min(e.t for e in d.events), last_seen=max(e.t for e in d.events),
            label=top.cls if top else None, label_conf=label_conf,
            photo_path=top.frame_path if top else None,
        ))
        for sid in hit_sessions:
            t = min(e.t for e in d.events if e.session_id == sid)
            db.add(HazardObservation(hazard_id=hid, session_id=sid, kind="hit", t=t))
        for sid in sorted(d.clean_sessions):
            db.add(HazardObservation(hazard_id=hid, session_id=sid, kind="clean_pass",
                                     t=tracks[sid][0].t))
        counts["hazards"] += 1
        counts[status] += 1
    db.commit()
    return counts


def _reuse_id(d: _Draft, old: list[Hazard], used: set[int]) -> int | None:
    best, best_d = None, config.CLUSTER_EPS_M
    for h in old:
        if h.id in used:
            continue
        dist = haversine_m(d.lat, d.lon, h.lat, h.lon)
        same_way = d.heading is None or h.heading_deg is None or \
            heading_diff(d.heading, h.heading_deg) <= config.HEADING_SPLIT_DEG
        if dist <= best_d and same_way:
            best, best_d = h.id, dist
    return best


def hazard_dict(h: Hazard) -> dict[str, Any]:
    """Hazard as JSON for the API, including the danger breakdown ("why this score")."""
    out = h.model_dump()
    out["breakdown"] = score(h.severity, h.sessions_hit, h.night_hits, h.wet_hits)
    out["photo_url"] = f"/api/hazards/{h.id}/photo" if h.photo_path else None
    out.pop("photo_path", None)
    return out
