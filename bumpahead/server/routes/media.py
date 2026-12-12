"""API routes: optional ride video upload, in chunks (PLAN 6.11).

The phone records with MediaRecorder and uploads one chunk at a time as
`POST /api/sessions/{id}/video?seq=N` with the raw bytes as the body. Chunks are stored
as numbered part files. On finish they are joined in order into video.webm (WebM chunks
from one MediaRecorder join into a valid file).
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlmodel import Session

from bumpahead import config, store
from bumpahead.db import RideSession
from bumpahead.server.app import get_db
from bumpahead.server.routes.sessions import Sid

router = APIRouter(prefix="/api/sessions", tags=["media"])


def max_chunk_bytes() -> int:
    """Largest accepted video chunk (BUMPAHEAD_VIDEO_CHUNK_MAX_MB, default 50 MB)."""
    return int(config.VIDEO_CHUNK_MAX_MB * 1024 * 1024)


@router.post("/{sid}/video")
async def add_video_chunk(sid: Sid, request: Request, seq: int = Query(ge=0, le=999_999),
                          db: Session = Depends(get_db)) -> dict[str, int]:
    """Store one video chunk. Re-sending the same seq overwrites it.

    The file name is built only from the validated session id and the integer seq, so a
    client cannot choose where the file goes.
    """
    if db.get(RideSession, sid) is None:
        raise HTTPException(404, "unknown session")
    store.check_consent(db, sid, "video")  # Rider level never uploads video (403)
    limit = max_chunk_bytes()
    declared = request.headers.get("content-length")
    if declared and declared.isdigit() and int(declared) > limit:
        raise HTTPException(413, "chunk too large")
    body = bytearray()
    async for part in request.stream():
        body.extend(part)
        if len(body) > limit:
            raise HTTPException(413, "chunk too large")
    d = store.motion_dir(sid) / "video-parts"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{seq:06d}.part").write_bytes(body)
    return {"seq": seq, "bytes": len(body)}


def assemble_video(db: Session, sid: str) -> str | None:
    """Join uploaded chunks into video.webm and record its path. Returns the path or None."""
    parts = sorted((store.motion_dir(sid) / "video-parts").glob("*.part"))
    if not parts:
        return None
    out = store.motion_dir(sid) / "video.webm"
    with out.open("wb") as f:
        for p in parts:
            f.write(p.read_bytes())
    sess = db.get(RideSession, sid)
    if sess is not None:
        sess.video_path = str(out)
        db.add(sess)
        db.commit()
    return str(out)
