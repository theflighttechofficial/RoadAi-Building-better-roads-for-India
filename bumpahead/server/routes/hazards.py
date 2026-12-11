"""API routes: hazards (PLAN 6.11)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from sqlmodel import Session, select

from bumpahead.db import Hazard, HazardObservation
from bumpahead.hazards import hazard_dict
from bumpahead.server.app import get_db

router = APIRouter(prefix="/api/hazards", tags=["hazards"])

STATUSES = {"candidate", "confirmed", "retired"}


def _parse_bbox(bbox: str | None) -> tuple[float, float, float, float] | None:
    if not bbox:
        return None
    try:
        s, w, n, e = (float(x) for x in bbox.split(","))
    except ValueError:
        raise HTTPException(422, "bbox must be south,west,north,east") from None
    return s, w, n, e


@router.get("")
def list_hazards(bbox: str | None = Query(None, description="south,west,north,east"),
                 status: str = Query("confirmed", description="comma list, or 'all'"),
                 db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    """Hazards, highest danger first."""
    q = select(Hazard)
    if status != "all":
        wanted = {x.strip() for x in status.split(",")}
        if not wanted <= STATUSES:
            raise HTTPException(422, f"status must be from {sorted(STATUSES)} or 'all'")
        q = q.where(Hazard.status.in_(wanted))  # type: ignore[attr-defined]
    box = _parse_bbox(bbox)
    if box:
        s, w, n, e = box
        q = q.where(Hazard.lat >= s, Hazard.lat <= n, Hazard.lon >= w, Hazard.lon <= e)
    rows = db.exec(q.order_by(Hazard.danger.desc(), Hazard.id)).all()  # type: ignore[attr-defined]
    return [hazard_dict(h) for h in rows]


@router.get("/{hid}")
def get_hazard(hid: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    """One hazard with its observations (hits and clean passes)."""
    h = db.get(Hazard, hid)
    if h is None:
        raise HTTPException(404, "unknown hazard")
    out = hazard_dict(h)
    obs = db.exec(select(HazardObservation).where(HazardObservation.hazard_id == hid)
                  .order_by(HazardObservation.t)).all()
    out["observations"] = [o.model_dump(exclude={"id", "hazard_id"}) for o in obs]
    return out


@router.get("/{hid}/photo")
def hazard_photo(hid: int, db: Session = Depends(get_db)) -> FileResponse:
    """Camera frame that labelled this hazard, if any."""
    h = db.get(Hazard, hid)
    if h is None or not h.photo_path or not Path(h.photo_path).is_file():
        raise HTTPException(404, "no photo")
    return FileResponse(h.photo_path)
