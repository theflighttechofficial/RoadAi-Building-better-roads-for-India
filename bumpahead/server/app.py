"""FastAPI app: JSON API under /api, the web app (web/) at /.

Errors from the API always have the shape `{"error": {"code": ..., "message": ...}}`.
Each request is logged as one line (method, path, status, time). Paths hold only random
session ids and hazard numbers, never personal data; query strings are not logged.
"""

from __future__ import annotations

import logging
import re
import time
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlmodel import Session, func, select
from starlette.exceptions import HTTPException as StarletteHTTPException

from bumpahead import config
from bumpahead.db import Hazard, UploadStat, get_engine, init_db

log = logging.getLogger("bumpahead.http")

ERROR_CODES = {400: "bad_request", 403: "forbidden", 404: "not_found", 405: "method_not_allowed",
               413: "too_large", 422: "invalid_input", 500: "server_error"}


def get_db(request: Request) -> Iterator[Session]:
    """FastAPI dependency: a DB session bound to this app's database."""
    with Session(get_engine(request.app.state.db_path)) as s:
        yield s


def error_body(status: int, message: str) -> dict[str, Any]:
    """The one JSON error shape used by every API route."""
    return {"error": {"code": ERROR_CODES.get(status, f"http_{status}"), "message": message}}


def _install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(StarletteHTTPException)
    async def http_error(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        if not request.url.path.startswith("/api/"):
            # Static files keep the plain 404 page behaviour.
            return JSONResponse({"detail": exc.detail}, status_code=exc.status_code)
        return JSONResponse(error_body(exc.status_code, str(exc.detail)),
                            status_code=exc.status_code)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        first = exc.errors()[0] if exc.errors() else {}
        where = ".".join(str(p) for p in first.get("loc", []))
        msg = f"{where}: {first.get('msg', 'invalid input')}" if where else "invalid input"
        return JSONResponse(error_body(422, msg), status_code=422)

    @app.exception_handler(PermissionError)
    async def consent_error(request: Request, exc: PermissionError) -> JSONResponse:
        return JSONResponse(error_body(403, str(exc)), status_code=403)

    @app.exception_handler(ValueError)
    async def value_error(request: Request, exc: ValueError) -> JSONResponse:
        return JSONResponse(error_body(422, str(exc)), status_code=422)


UPLOAD_PATH = re.compile(r"^/api/sessions/([A-Za-z0-9_-]{8,64})/([a-z_]+)$")


def _record_upload(app: FastAPI, request: Request) -> None:
    """Store the body size of a successful session upload (for eval_data_cost)."""
    m = UPLOAD_PATH.match(request.url.path)
    size = request.headers.get("content-length", "")
    if request.method != "POST" or not m or not size.isdigit():
        return
    with Session(get_engine(app.state.db_path)) as s:
        s.add(UploadStat(session_id=m.group(1), kind=m.group(2), bytes=int(size), t=time.time()))
        s.commit()


def _install_logging(app: FastAPI) -> None:
    @app.middleware("http")
    async def log_requests(request: Request, call_next: Any) -> Any:
        start = time.perf_counter()
        response = await call_next(request)
        ms = (time.perf_counter() - start) * 1000
        log.info("%s %s %d %.1fms", request.method, request.url.path, response.status_code, ms)
        if response.status_code < 400:
            _record_upload(app, request)
        return response


def create_app(db_path: Path | str | None = None) -> FastAPI:
    """Build the app. `db_path` defaults to config.DB_PATH (tests pass a temp file)."""
    app = FastAPI(title="BumpAhead", version=config.APP_VERSION)
    app.state.db_path = Path(db_path) if db_path else config.DB_PATH
    init_db(app.state.db_path)

    from bumpahead.hazards import rebuild

    app.state.rebuild = rebuild  # run after every finished session
    _install_error_handlers(app)
    _install_logging(app)
    if config.CORS_ORIGINS:  # off by default; set BUMPAHEAD_CORS for a tunnel host
        app.add_middleware(CORSMiddleware, allow_origins=config.CORS_ORIGINS,
                           allow_methods=["GET", "POST", "DELETE"], allow_headers=["Content-Type"])

    @app.get("/api/config")
    def api_config() -> dict[str, object]:
        """Thresholds the web app uses, so JS and Python share one source."""
        return config.public_config()

    @app.get("/api/health")
    def health(request: Request) -> dict[str, Any]:
        """Liveness check: version, database status and hazard count."""
        try:
            with Session(get_engine(request.app.state.db_path)) as s:
                s.exec(text("SELECT 1"))  # type: ignore[call-overload]
                hazards = s.exec(select(func.count()).select_from(Hazard)).one()
            return {"status": "ok", "version": config.APP_VERSION, "db": "ok", "hazards": hazards}
        except Exception as exc:  # noqa: BLE001 - report any DB failure as status
            return {"status": "degraded", "version": config.APP_VERSION,
                    "db": f"error: {type(exc).__name__}", "hazards": None}

    # Routers are imported here so the module has no import cycle with get_db.
    from bumpahead.server.routes import devices, feed, hazards, media, report, sessions, stats

    app.include_router(sessions.router)
    app.include_router(devices.router)
    app.include_router(feed.router)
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
