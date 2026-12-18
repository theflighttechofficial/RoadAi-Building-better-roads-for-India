"""The `bumpahead` command line (PLAN 6.12). Run `bumpahead --help`."""

from __future__ import annotations

from pathlib import Path

import typer

from bumpahead import config

app = typer.Typer(help="BumpAhead: pothole early-warning network for two-wheeler riders.",
                  no_args_is_help=True)

DbOpt = typer.Option(None, "--db", help="SQLite file (default: data/bumpahead.db or $BUMPAHEAD_DB)")


@app.command("init-db")
def init_db_cmd(db: Path = DbOpt) -> None:
    """Create the database tables."""
    from bumpahead.db import init_db

    init_db(db)
    typer.echo(f"Database ready: {db or config.DB_PATH}")


@app.command("import-session")
def import_session_cmd(paths: list[Path], db: Path = DbOpt) -> None:
    """Import session JSON files exported by the web app."""
    from bumpahead.db import init_db, session_scope
    from bumpahead.importers.bumpahead_session import import_file

    init_db(db)
    with session_scope(db) as s:
        for p in paths:
            sess = import_file(s, p)
            typer.echo(f"Imported session {sess.id} from {p}")


@app.command("import-sensorlogger")
def import_sensorlogger_cmd(paths: list[Path], raining: bool = False, db: Path = DbOpt) -> None:
    """Import Sensor Logger app ZIP exports (runs the bump detector on them)."""
    from sqlmodel import func, select

    from bumpahead.db import BumpEvent, init_db, session_scope
    from bumpahead.importers.sensor_logger import import_zip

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
    from bumpahead.db import init_db, session_scope
    from bumpahead.hazards import rebuild as do_rebuild

    init_db(db)
    with session_scope(db) as s:
        counts = do_rebuild(s)
    typer.echo("Hazards: " + ", ".join(f"{k} {v}" for k, v in counts.items()))
    with session_scope(db) as s:
        from bumpahead.segment import confirmed_hazards, current_segment

        typer.echo(f"Confirmed hazards: {len(confirmed_hazards(s, None))}")
        seg = current_segment(s)
        if seg is not None:
            typer.echo(f"Confirmed hazards inside A/B segment '{seg.name}': "
                       f"{len(confirmed_hazards(s, seg))}")


@app.command()
def segment(
    name: str = typer.Option(..., "--name", help="Name of the A/B segment, e.g. 'ride2-ab'."),
    from_lat: float = typer.Option(..., "--from-lat", min=-90, max=90),
    from_lon: float = typer.Option(..., "--from-lon", min=-180, max=180),
    to_lat: float = typer.Option(..., "--to-lat", min=-90, max=90),
    to_lon: float = typer.Option(..., "--to-lon", min=-180, max=180),
    db: Path = DbOpt,
) -> None:
    """Store the A/B test segment. E5 then scores only confirmed hazards inside it (D19)."""
    from bumpahead.db import init_db, session_scope
    from bumpahead.segment import confirmed_hazards, length_m, save_segment

    init_db(db)
    with session_scope(db) as s:
        seg = save_segment(s, name, from_lat, from_lon, to_lat, to_lon)
        n, km = len(confirmed_hazards(s, seg)), length_m(seg) / 1000
    typer.echo(f"Stored A/B segment '{name}': {km:.2f} km straight line, "
               f"{n} confirmed hazards within {config.AB_SEGMENT_HALF_WIDTH_M:.0f} m of it.")
    if not config.AB_SEGMENT_MIN_M <= km * 1000 <= config.AB_SEGMENT_MAX_M:
        typer.echo("Warning: the Ride 2 protocol asks for a 1-2 km segment.")
    if n < config.AB_MIN_HAZARDS:
        typer.echo(f"Warning: the Ride 2 protocol asks for at least {config.AB_MIN_HAZARDS} "
                   "confirmed hazards. Run `bumpahead rebuild` after the Collect run first.")


@app.command("seed-demo")
def seed_demo_cmd(db: Path = DbOpt) -> None:
    """Load SYNTHETIC demo rides (clearly labelled) and rebuild hazards."""
    from bumpahead.db import init_db, session_scope
    from bumpahead.demo import seed_demo
    from bumpahead.hazards import rebuild as do_rebuild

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

    from bumpahead import report as rep
    from bumpahead.db import init_db, session_scope

    init_db(db)
    with session_scope(db) as s:
        rows = rep.fix_first_rows(s)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.with_suffix(".csv").write_text(rep.to_csv(rows), encoding="utf-8")
    out.with_suffix(".html").write_text(rep.to_html(rows, time.time()), encoding="utf-8")
    typer.echo(f"{len(rows)} hazards -> {out.with_suffix('.csv')} and {out.with_suffix('.html')}")


@app.command()
def calibrate(
    session: str = typer.Option(..., "--session", help="Session id of a pillion-marked ride."),
    out: Path = typer.Option(None, help="Output folder (default eval/results)."),
    db: Path = DbOpt,
) -> None:
    """Sweep A_MIN and K_MAD against MARK taps. Writes a CSV; never edits config.py."""
    from bumpahead.analysis import calibrate as cal
    from bumpahead.db import init_db, session_scope

    init_db(db)
    with session_scope(db) as s:
        try:
            ride = cal.load_ride(s, session)
        except ValueError as e:
            typer.echo(f"Cannot calibrate: {e}", err=True)
            raise typer.Exit(1) from e
    rows = cal.sweep(ride)
    path = cal.write_csv(rows, out)
    top = cal.best(rows)
    now = next(r for r in rows if r["is_default"]) if any(r["is_default"] for r in rows) else None
    typer.echo(f"{len(rows)} settings, {len(ride.marker_times)} MARK taps "
               f"({ride.data_source}) -> {path}")
    if now:
        typer.echo(f"current  A_MIN={now['a_min']} K_MAD={now['k_mad']}: "
                   f"P={now['precision']} R={now['recall']} F1={now['f1']}")
    typer.echo(f"best F1  A_MIN={top['a_min']} K_MAD={top['k_mad']}: "
               f"P={top['precision']} R={top['recall']} F1={top['f1']}")
    typer.echo("config.py was not changed. Edit A_MIN / K_MAD there by hand if you agree.")


@app.command()
def verify(
    session: str = typer.Option(..., "--session", help="Session id with video."),
    video: Path = typer.Option(None, help="Video file (default: the session's uploaded video)."),
    offset_seconds: float = typer.Option(0.0, help="Video clock minus phone clock, seconds."),
    weights: Path = typer.Option(None, help="YOLO weights (default: config.VERIFY_WEIGHTS)."),
    db: Path = DbOpt,
) -> None:
    """Label a session's bump events from its video, then rebuild hazards. Needs .[ml]."""
    from bumpahead import verify as v
    from bumpahead.db import init_db, session_scope
    from bumpahead.hazards import rebuild as do_rebuild

    init_db(db)
    try:
        detector = v.yolo_detector(weights or config.VERIFY_WEIGHTS)
    except (ImportError, FileNotFoundError) as e:
        typer.echo(f"Cannot load the camera model: {e}", err=True)
        raise typer.Exit(1) from e
    with session_scope(db) as s:
        try:
            counts = v.verify_session(s, session, detector, video=str(video) if video else None,
                                      offset_s=offset_seconds)
        except ValueError as e:
            typer.echo(f"Cannot verify: {e}", err=True)
            raise typer.Exit(1) from e
        hz = do_rebuild(s)
    typer.echo(f"{counts['labelled']} of {counts['events']} bump events labelled "
               f"({counts['checked']} inside the video). Hazards: {hz}")


@app.command("eval")
def eval_cmd(
    what: str = typer.Argument("all", help="all, e1, e3, e4, e5, cost or trial "
                                           "(E2: ml/evaluate.py)."),
    synthetic: bool = typer.Option(False, help="Use SYNTHETIC demo data even if real rides exist."),
    out: Path = typer.Option(None, help="Output folder (default eval/results)."),
    db: Path = DbOpt,
) -> None:
    """Run the evaluations and write CSVs, charts and summary.md to eval/results/."""
    from bumpahead.analysis import run_eval

    steps = run_eval.STEPS if what == "all" else (what,)
    if any(s not in run_eval.STEPS for s in steps):
        typer.echo(f"Unknown evaluation {what!r}. Use all, {', '.join(run_eval.STEPS)}.",
                   err=True)
        raise typer.Exit(1)
    by_vehicle = run_eval.run(db or config.DB_PATH, out, steps, synthetic)
    for vehicle, summary in by_vehicle.items():
        _echo_eval(vehicle, summary, out)


def _echo_eval(vehicle: str, summary: dict, out: Path | None) -> None:
    """Print one vehicle type's evaluation summary."""
    source = next(iter(summary.values()))["data_source"] if summary else "none"
    typer.echo(f"[{config.VEHICLE_LABELS[vehicle]}] Evaluations {', '.join(summary)} on "
               f"{source.upper()} data -> {out or config.RESULTS_DIR}")
    if "e5" in summary:
        e5 = summary["e5"]
        def f(x: float | None) -> str:
            return "n/a" if x is None else f"{x:.2f}"

        typer.echo(f"E5: N = {e5['paired_hazards']} paired hazards from {e5['sessions']} sessions; "
                   f"mean difference {f(e5['mean_difference_kmh'])} km/h, "
                   f"95 % CI [{f(e5['ci95_low'])}, {f(e5['ci95_high'])}]")
    if source != "real":
        typer.echo("SYNTHETIC run: checks the code only. Do not quote these numbers.")


@app.command("trial-summary")
def trial_summary_cmd(out: Path = typer.Option(None, help="Output folder (default eval/results)."),
                      db: Path = DbOpt) -> None:
    """Riders, sessions, km and hazards of the field trial -> eval/results/trial_summary.csv.

    All sessions and vehicle types together. `bumpahead eval trial` splits by vehicle type.
    """
    from bumpahead.analysis import trial_summary
    from bumpahead.analysis.common import source_of
    from bumpahead.db import RideSession, init_db, session_scope

    init_db(db)
    out = out or config.RESULTS_DIR
    with session_scope(db) as s:
        from sqlmodel import select

        source = source_of(s, s.exec(select(RideSession.id)).all())
        row = trial_summary.run(s, out, source)
    for k, v in row.items():
        typer.echo(f"{k}: {v}")
    typer.echo(f"-> {out / 'trial_summary.csv'}")


@app.command("import-crashes")
def import_crashes_cmd(path: Path,
                       source: str = typer.Option(..., help="Where the data came from, e.g. "
                                                  "'eDAR export, GCC, 2026-12'. Stored per row."),
                       replace: bool = typer.Option(False, help="Delete crash points from the "
                                                    "same source first."),
                       db: Path = DbOpt) -> None:
    """Load recorded crash points (CSV with lat, lon; optional date, severity) and rebuild."""
    from bumpahead.crashes import import_csv
    from bumpahead.db import init_db, session_scope
    from bumpahead.hazards import rebuild as do_rebuild

    init_db(db)
    with session_scope(db) as s:
        n = import_csv(s, path, source, replace=replace)
        counts = do_rebuild(s)
    typer.echo(f"Imported {n} crash points from {path} (source: {source}). Hazards: {counts}")


@app.command()
def purge(older_than: float = typer.Option(config.RETENTION_DAYS, "--older-than",
                                           help="Days. Sessions that ended earlier lose raw "
                                           "tracks, raw motion and video."),
          db: Path = DbOpt) -> None:
    """Retention: delete raw tracks, raw motion and video older than N days. Hazards stay."""
    from bumpahead import store
    from bumpahead.db import init_db, session_scope

    init_db(db)
    with session_scope(db) as s:
        counts = store.purge(s, older_than)
    typer.echo(f"Purged data older than {older_than:g} days: {counts}")


@app.command()
def serve(host: str = "127.0.0.1", port: int = 8000, db: Path = DbOpt) -> None:
    """Run the web app and API."""
    import logging

    import uvicorn

    from bumpahead.server.app import create_app

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")

    shown = "localhost" if host in ("127.0.0.1", "0.0.0.0") else host
    typer.echo(f"BumpAhead running at http://{shown}:{port}")
    # access_log off: uvicorn would log client IPs; our middleware logs method, path, status, ms.
    uvicorn.run(create_app(db), host=host, port=port, access_log=False)


@app.command()
def demo(host: str = "127.0.0.1", port: int = 8000, db: Path = DbOpt) -> None:
    """Load data/sample into the database, rebuild hazards, then serve."""
    from bumpahead.db import init_db, session_scope
    from bumpahead.hazards import rebuild as do_rebuild
    from bumpahead.importers.bumpahead_session import import_file

    init_db(db)
    samples = sorted(config.SAMPLE_DIR.glob("*.json"))
    with session_scope(db) as s:
        if samples:
            for p in samples:
                import_file(s, p)
            source = f"{len(samples)} real sample sessions from data/sample"
        else:
            from bumpahead.demo import seed_demo

            source = f"{seed_demo(s)} SYNTHETIC sessions (no real sample in data/sample yet)"
        counts = do_rebuild(s)
    typer.echo(f"Demo data: {source}; hazards: {counts}")
    typer.echo("Open /replay.html to hear warnings on a recorded ride.")
    serve(host=host, port=port, db=db)


if __name__ == "__main__":
    app()
