"""Database models (PLAN 6.2) and engine helpers. SQLite through SQLModel.

Raw data (sessions, track points, bump events, markers, warnings, detections) is the
source of truth. Hazards and hazard observations are derived and fully recomputed by
`bumpahead rebuild` (see hazards.py).
"""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from sqlalchemy import event
from sqlalchemy.engine import Engine
from sqlmodel import Field, Session, SQLModel, create_engine

from bumpahead import config


class RideSession(SQLModel, table=True):
    """One ride recorded by one phone. The id is a UUID made on the phone so it works offline."""

    __tablename__ = "session"

    id: str = Field(primary_key=True)
    device_id: str = Field(index=True)
    mode: str  # collect | ride | ride_control
    lang: str = "en"  # en | ta
    raining: bool = False
    started_at: float  # unix seconds
    ended_at: float | None = None
    app_version: str = ""
    video_started_at: float | None = None  # unix seconds when MediaRecorder started, if any
    video_path: str | None = None
    trimmed: bool = False  # privacy trim already applied (never trim twice)


class TrackPoint(SQLModel, table=True):
    """GPS position, downsampled to 1 Hz."""

    id: int | None = Field(default=None, primary_key=True)
    session_id: str = Field(index=True, foreign_key="session.id")
    t: float = Field(index=True)
    lat: float
    lon: float
    speed_mps: float | None = None
    heading_deg: float | None = None
    accuracy_m: float | None = None


class BumpEvent(SQLModel, table=True):
    """A sharp vertical jolt detected by the phone."""

    id: int | None = Field(default=None, primary_key=True)
    session_id: str = Field(index=True, foreign_key="session.id")
    t: float = Field(index=True)
    lat: float
    lon: float
    speed_mps: float | None = None
    heading_deg: float | None = None
    accuracy_m: float | None = None
    peak: float  # max |a_v| in the feature window, m/s^2
    p2p: float  # peak-to-peak a_v in the feature window, m/s^2
    duration_ms: float  # time |a_v| stayed above threshold


class Marker(SQLModel, table=True):
    """Ground-truth tap by the pillion when passing over a pothole. Evaluation only."""

    id: int | None = Field(default=None, primary_key=True)
    session_id: str = Field(index=True, foreign_key="session.id")
    t: float = Field(index=True)
    lat: float | None = None
    lon: float | None = None


class Hazard(SQLModel, table=True):
    """A pothole or similar hazard merged from bump events of one or more rides. Derived."""

    id: int | None = Field(default=None, primary_key=True)
    lat: float
    lon: float
    heading_deg: float | None = None
    hits: int = 0
    sessions_hit: int = 0
    passes_clean: int = 0
    confidence: float = 0.0
    status: str = Field(default="candidate", index=True)  # candidate | confirmed | retired
    severity: float = 0.0
    danger: int = 0
    night_hits: int = 0
    wet_hits: int = 0
    first_seen: float = 0.0
    last_seen: float = 0.0
    label: str | None = None  # pothole | crack | speed_breaker
    label_conf: float | None = None
    photo_path: str | None = None


class HazardObservation(SQLModel, table=True):
    """One session's evidence about one hazard: it was hit, or passed cleanly. Derived."""

    id: int | None = Field(default=None, primary_key=True)
    hazard_id: int = Field(index=True, foreign_key="hazard.id")
    session_id: str = Field(index=True, foreign_key="session.id")
    kind: str  # hit | clean_pass
    t: float


class WarningLog(SQLModel, table=True):
    """A warning the phone triggered. played=False in ride_control mode."""

    __tablename__ = "warning"

    id: int | None = Field(default=None, primary_key=True)
    session_id: str = Field(index=True, foreign_key="session.id")
    t: float = Field(index=True)
    hazard_id: int
    distance_m: float
    speed_mps: float
    played: bool
    lat: float | None = None
    lon: float | None = None


class UploadBatch(SQLModel, table=True):
    """Receipt for one client upload batch, so a retried batch is not stored twice."""

    batch_id: str = Field(primary_key=True)
    session_id: str = Field(index=True)
    kind: str
    rows: int
    received_at: float


class Detection(SQLModel, table=True):
    """A YOLO detection on a video frame near a bump event."""

    id: int | None = Field(default=None, primary_key=True)
    session_id: str = Field(index=True, foreign_key="session.id")
    t: float
    cls: str
    conf: float
    bbox: str  # JSON [x1, y1, x2, y2] in pixels
    frame_path: str | None = None
    bump_event_id: int | None = None


@event.listens_for(Engine, "connect")
def _sqlite_pragmas(dbapi_conn, _record) -> None:  # pragma: no cover - trivial
    cur = dbapi_conn.cursor()
    cur.execute("PRAGMA foreign_keys=ON")
    cur.execute("PRAGMA journal_mode=WAL")
    cur.close()


_engines: dict[str, Engine] = {}


def get_engine(db_path: Path | str | None = None) -> Engine:
    """Return a cached engine for the given SQLite file (default: config.DB_PATH)."""
    path = Path(db_path) if db_path else config.DB_PATH
    key = str(path.resolve())
    if key not in _engines:
        path.parent.mkdir(parents=True, exist_ok=True)
        _engines[key] = create_engine(
            f"sqlite:///{path}", connect_args={"check_same_thread": False}
        )
    return _engines[key]


def init_db(db_path: Path | str | None = None) -> Engine:
    """Create all tables if missing and return the engine."""
    engine = get_engine(db_path)
    SQLModel.metadata.create_all(engine)
    return engine


@contextmanager
def session_scope(db_path: Path | str | None = None) -> Iterator[Session]:
    """Yield a DB session that commits on success and rolls back on error."""
    with Session(get_engine(db_path)) as s:
        try:
            yield s
            s.commit()
        except Exception:
            s.rollback()
            raise
