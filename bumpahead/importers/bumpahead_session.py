"""Import a session JSON exported by the web app or by GET /api/sessions/{id}/export."""

from __future__ import annotations

import json
from pathlib import Path

from sqlmodel import Session

from bumpahead import store
from bumpahead.db import RideSession


def import_file(db: Session, path: Path | str, replace: bool = True) -> RideSession:
    """Load one bumpahead-session JSON file into the database."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    return store.import_session(db, data, replace=replace)
