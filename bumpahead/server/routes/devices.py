"""API route: delete everything one anonymous device uploaded (ADDENDUM_C change 6.5).

The phone's "Delete my data" button calls `DELETE /api/devices/{device_id}`. The device id is
a random UUID kept on the phone; no account or name is involved. Hazards are rebuilt straight
away, so a hazard only that device found disappears.
"""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, Path, Request
from sqlmodel import Session

from bumpahead import store
from bumpahead.server.app import get_db

router = APIRouter(prefix="/api/devices", tags=["privacy"])

DeviceId = Annotated[str, Path(pattern=r"^[A-Za-z0-9_-]{4,64}$", description="device id")]


@router.delete("/{device_id}")
def delete_device(device_id: DeviceId, request: Request,
                  db: Session = Depends(get_db)) -> dict[str, Any]:
    """Delete all sessions, raw rows and media files of this device, then rebuild hazards."""
    result: dict[str, Any] = store.delete_device(db, device_id)
    rebuild = getattr(request.app.state, "rebuild", None)
    if rebuild is not None:
        result["hazards"] = rebuild(db)
    return result
