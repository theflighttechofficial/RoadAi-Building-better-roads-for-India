"""FastAPI app: JSON API under /api, the web app (web/) at /."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from sqlmodel import Session

from bumpahead import config
from bumpahead.db import get_engine, init_db


def get_db(request: Request) -> Iterator[Session]:
    """FastAPI dependency: a DB session bound to this app's database."""
    with Session(get_engine(request.app.state.db_path)) as s:
        yield s


def create_app(db_path: Path | str | None = None) -> FastAPI:
    """Build the app. `db_path` defaults to config.DB_PATH (tests pass a temp file)."""
    app = FastAPI(title="BumpAhead", version=config.APP_VERSION)
    app.state.db_path = Path(db_path) if db_path else config.DB_PATH
    init_db(app.state.db_path)

    from bumpahead.hazards import rebuild

    app.state.rebuild = rebuild  # run after every finished session

    @app.get("/api/config")
    def api_config() -> dict[str, object]:
        """Thresholds the web app uses, so JS and Python share one source."""
        return config.public_config()

    # Routers are imported here so the module has no import cycle with get_db.
    from bumpahead.server.routes import hazards, media, report, sessions, stats

    app.include_router(sessions.router)
    app.include_router(hazards.router)
    app.include_router(report.router)
    app.include_router(media.router)
    app.include_router(stats.router)

    # Shared test fixtures, so web/tests.html can check the JS mirrors in a browser.
    fixtures = config.ROOT_DIR / "tests" / "fixtures"
    if fixtures.is_dir():
        app.mount("/fixtures", StaticFiles(directory=fixtures), name="fixtures")

    # The web app is mounted last so /api routes win.
    app.mount("/", StaticFiles(directory=config.WEB_DIR, html=True), name="web")
    return app
