"""API routes: open hazard feed, GeoJSON and CSV (docs/data-feed.md)."""

from __future__ import annotations

import time
from typing import Any

from fastapi import APIRouter, Depends, Request
from fastapi.responses import Response
from sqlmodel import Session

from bumpahead import feed
from bumpahead.server.app import get_db

router = APIRouter(prefix="/api/feed", tags=["feed"])


def _base(request: Request) -> str:
    return str(request.base_url).rstrip("/")


@router.get("/hazards.geojson")
def hazards_geojson(request: Request, db: Session = Depends(get_db)) -> Response:
    """Confirmed hazards as a GeoJSON FeatureCollection."""
    import json

    body: dict[str, Any] = feed.to_geojson(feed.feed_rows(db, _base(request)), time.time())
    return Response(json.dumps(body), media_type="application/geo+json")


@router.get("/hazards.csv")
def hazards_csv(request: Request, db: Session = Depends(get_db)) -> Response:
    """Confirmed hazards as CSV."""
    disposition = 'attachment; filename="bumpahead-hazards.csv"'
    return Response(feed.to_csv(feed.feed_rows(db, _base(request))), media_type="text/csv",
                    headers={"Content-Disposition": disposition})
