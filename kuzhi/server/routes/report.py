"""API routes: fix-first report (PLAN 6.11)."""

from __future__ import annotations

import time

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, Response
from sqlmodel import Session

from kuzhi import report
from kuzhi.server.app import get_db

router = APIRouter(prefix="/api", tags=["report"])


def _base(request: Request) -> str:
    return str(request.base_url).rstrip("/")


@router.get("/report.csv")
def report_csv(request: Request, db: Session = Depends(get_db)) -> Response:
    """Fix-first list as CSV, highest danger first."""
    text = report.to_csv(report.fix_first_rows(db, _base(request)))
    return Response(text, media_type="text/csv",
                    headers={"Content-Disposition": 'attachment; filename="kuzhi-fix-first.csv"'})


@router.get("/report.html", response_class=HTMLResponse)
def report_html(request: Request, db: Session = Depends(get_db)) -> str:
    """Printable fix-first page."""
    return report.to_html(report.fix_first_rows(db, _base(request)), time.time())
