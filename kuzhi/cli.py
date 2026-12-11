"""The `kuzhi` command line (PLAN 6.12). Run `kuzhi --help`."""

from __future__ import annotations

from pathlib import Path

import typer

from kuzhi import config

app = typer.Typer(help="Kuzhi: pothole early-warning network for two-wheeler riders.",
                  no_args_is_help=True)

DbOpt = typer.Option(None, "--db", help="SQLite file (default: data/kuzhi.db or $KUZHI_DB)")


@app.command("init-db")
def init_db_cmd(db: Path = DbOpt) -> None:
    """Create the database tables."""
    from kuzhi.db import init_db

    init_db(db)
    typer.echo(f"Database ready: {db or config.DB_PATH}")


@app.command("import-session")
def import_session_cmd(paths: list[Path], db: Path = DbOpt) -> None:
    """Import session JSON files exported by the web app."""
    from kuzhi.db import init_db, session_scope
    from kuzhi.importers.kuzhi_session import import_file

    init_db(db)
    with session_scope(db) as s:
        for p in paths:
            sess = import_file(s, p)
            typer.echo(f"Imported session {sess.id} from {p}")


@app.command("import-sensorlogger")
def import_sensorlogger_cmd(paths: list[Path], raining: bool = False, db: Path = DbOpt) -> None:
    """Import Sensor Logger app ZIP exports (runs the bump detector on them)."""
    from sqlmodel import func, select

    from kuzhi.db import BumpEvent, init_db, session_scope
    from kuzhi.importers.sensor_logger import import_zip

    init_db(db)
    with session_scope(db) as s:
        for p in paths:
            sess = import_zip(s, p, raining=raining)
            n = s.exec(select(func.count()).select_from(BumpEvent)
                       .where(BumpEvent.session_id == sess.id)).one()
            typer.echo(f"Imported {p} as session {sess.id}: {n} bump events")


@app.command()
def rebuild(db: Path = DbOpt) -> None:
    """Recompute hazards from all raw data."""
    from kuzhi.db import init_db, session_scope
    from kuzhi.hazards import rebuild as do_rebuild

    init_db(db)
    with session_scope(db) as s:
        counts = do_rebuild(s)
    typer.echo("Hazards: " + ", ".join(f"{k} {v}" for k, v in counts.items()))


@app.command("seed-demo")
def seed_demo_cmd(db: Path = DbOpt) -> None:
    """Load SYNTHETIC demo rides (clearly labelled) and rebuild hazards."""
    from kuzhi.db import init_db, session_scope
    from kuzhi.demo import seed_demo
    from kuzhi.hazards import rebuild as do_rebuild

    init_db(db)
    with session_scope(db) as s:
        n = seed_demo(s)
        counts = do_rebuild(s)
    typer.echo(f"Loaded {n} SYNTHETIC demo sessions (not field data). Hazards: {counts}")


@app.command()
def report(out: Path = typer.Option(Path("eval/results/fix_first"), help="output path, no suffix"),
           db: Path = DbOpt) -> None:
    """Write the fix-first list as CSV and printable HTML."""
    import time

    from kuzhi import report as rep
    from kuzhi.db import init_db, session_scope

    init_db(db)
    with session_scope(db) as s:
        rows = rep.fix_first_rows(s)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.with_suffix(".csv").write_text(rep.to_csv(rows), encoding="utf-8")
    out.with_suffix(".html").write_text(rep.to_html(rows, time.time()), encoding="utf-8")
    typer.echo(f"{len(rows)} hazards -> {out.with_suffix('.csv')} and {out.with_suffix('.html')}")


@app.command()
def serve(host: str = "127.0.0.1", port: int = 8000, db: Path = DbOpt) -> None:
    """Run the web app and API."""
    import uvicorn

    from kuzhi.server.app import create_app

    shown = "localhost" if host in ("127.0.0.1", "0.0.0.0") else host
    typer.echo(f"Kuzhi running at http://{shown}:{port}")
    uvicorn.run(create_app(db), host=host, port=port)


@app.command()
def demo(host: str = "127.0.0.1", port: int = 8000, db: Path = DbOpt) -> None:
    """Load data/sample into the database, rebuild hazards, then serve."""
    from kuzhi.db import init_db, session_scope
    from kuzhi.hazards import rebuild as do_rebuild
    from kuzhi.importers.kuzhi_session import import_file

    init_db(db)
    samples = sorted(config.SAMPLE_DIR.glob("*.json"))
    with session_scope(db) as s:
        if samples:
            for p in samples:
                import_file(s, p)
            source = f"{len(samples)} real sample sessions from data/sample"
        else:
            from kuzhi.demo import seed_demo

            source = f"{seed_demo(s)} SYNTHETIC sessions (no real sample in data/sample yet)"
        counts = do_rebuild(s)
    typer.echo(f"Demo data: {source}; hazards: {counts}")
    typer.echo("Open /replay.html to hear warnings on a recorded ride.")
    serve(host=host, port=port, db=db)


if __name__ == "__main__":
    app()
