"""Fix-first list for the city (PLAN 6.9): CSV and a printable HTML page.

Hazards that are not retired, sorted by danger to two-wheeler riders (highest first).
The printable page groups them by ward when a ward boundary file is installed, else by a 1 km
grid (see areas.py), and says which.
"""

from __future__ import annotations

import csv
import html
import io
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlmodel import Session, select

from bumpahead.areas import Grouper, grouper
from bumpahead.db import Hazard

IST = timezone(timedelta(hours=5, minutes=30), "IST")  # India has no daylight saving
COLUMNS = ["rank", "hazard_id", "area", "lat", "lon", "osm_link", "type", "danger", "severity",
           "riders_hit", "clean_passes", "first_seen", "last_seen", "status", "photo"]
TYPE_NAMES = {"pothole": "pothole", "speed_breaker": "speed breaker", "other": "other / rough"}


def _date(t: float) -> str:
    return datetime.fromtimestamp(t, tz=IST).strftime("%Y-%m-%d %H:%M")


def fix_first_rows(db: Session, base_url: str = "",
                   group: Grouper | None = None) -> list[dict[str, Any]]:
    """Rows of the fix-first list, highest danger first. Retired hazards are left out."""
    group = group or grouper()
    hazards = db.exec(select(Hazard).where(Hazard.status != "retired")
                      .order_by(Hazard.danger.desc(), Hazard.id)).all()  # type: ignore[attr-defined]
    rows = []
    for rank, h in enumerate(hazards, start=1):
        rows.append({
            "rank": rank,
            "hazard_id": h.id,
            "area": group.area_of(h.lat, h.lon),
            "lat": round(h.lat, 6),
            "lon": round(h.lon, 6),
            "osm_link": f"https://www.openstreetmap.org/?mlat={h.lat:.6f}&mlon={h.lon:.6f}#map=19/"
                        f"{h.lat:.6f}/{h.lon:.6f}",
            "type": TYPE_NAMES.get(h.type, h.type),
            "danger": h.danger,
            "severity": h.severity,
            "riders_hit": h.sessions_hit,
            "clean_passes": h.passes_clean,
            "first_seen": _date(h.first_seen),
            "last_seen": _date(h.last_seen),
            "status": h.status,
            "photo": f"{base_url}/api/hazards/{h.id}/photo" if h.photo_path else "",
        })
    return rows


def to_csv(rows: list[dict[str, Any]]) -> str:
    """CSV text with the COLUMNS header."""
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=COLUMNS)
    w.writeheader()
    w.writerows(rows)
    return buf.getvalue()


def to_html(rows: list[dict[str, Any]], generated_at: float, note: str = "") -> str:
    """Printable page (A4 landscape), one table per area, worst area first."""
    e = html.escape

    def photo(r: dict[str, Any]) -> str:
        return f'<img src="{e(r["photo"])}" alt="">' if r["photo"] else ""

    areas: dict[str, list[dict[str, Any]]] = {}
    for r in rows:  # rows are sorted by danger, so the first row of each area is its worst
        areas.setdefault(r["area"], []).append(r)
    head = ("<thead><tr><th>#</th><th>ID</th><th>Location (OpenStreetMap)</th><th>Type</th>"
            "<th>Danger</th><th>Riders hit</th><th>Clean passes</th><th>First seen</th>"
            "<th>Last seen</th><th>Status</th><th>Photo</th></tr></thead>")
    tables = "\n".join(
        f"<h2>{e(area)} <small>({len(items)} hazards, worst danger {items[0]['danger']})</small>"
        f"</h2>\n<table>{head}<tbody>\n{_rows(items, photo)}\n</tbody></table>"
        for area, items in areas.items())
    return _page(tables, len(rows), generated_at, note)


def _rows(rows: list[dict[str, Any]], photo: Any) -> str:
    e = html.escape
    return "\n".join(
        "<tr>" + "".join([
            f"<td>{r['rank']}</td>",
            f"<td>{r['hazard_id']}</td>",
            f"<td><a href=\"{e(r['osm_link'])}\">{r['lat']}, {r['lon']}</a></td>",
            f"<td>{e(r['type'])}</td>",
            f"<td><b>{r['danger']}</b></td>",
            f"<td>{r['riders_hit']}</td>",
            f"<td>{r['clean_passes']}</td>",
            f"<td>{e(r['first_seen'])}</td>",
            f"<td>{e(r['last_seen'])}</td>",
            f"<td>{e(r['status'])}</td>",
            f"<td>{photo(r)}</td>",
        ]) + "</tr>"
        for r in rows
    )


def _page(tables: str, n: int, generated_at: float, note: str) -> str:
    e = html.escape
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<title>BumpAhead fix-first list</title>
<style>
  @page {{ size: A4 landscape; margin: 12mm; }}
  body {{ font-family: system-ui, sans-serif; color: #111; font-size: 11px; }}
  h1 {{ font-size: 18px; margin: 0 0 4px; }}
  h2 {{ font-size: 13px; margin: 14px 0 4px; break-after: avoid; }}
  h2 small {{ font-weight: 400; color: #444; }}
  p {{ margin: 2px 0 10px; color: #444; }}
  table {{ border-collapse: collapse; width: 100%; }}
  th, td {{ border: 1px solid #bbb; padding: 4px 6px; text-align: left; vertical-align: top; }}
  th {{ background: #eee; }}
  img {{ max-width: 120px; max-height: 70px; }}
  a {{ color: #0645ad; }}
</style></head><body>
<h1>BumpAhead — fix-first list</h1>
<p>Potholes found by riders' phones, most dangerous to two-wheelers first. Generated
{e(_date(generated_at))} IST. {n} hazards (retired hazards left out). {e(note)}
Danger (0-100) is a heuristic score: severity of the jolt x how many riders hit it x night/rain.
"Riders hit" counts separate rides; "clean passes" counts rides that passed without a jolt.</p>
{tables}
<p>Map data © OpenStreetMap contributors. Generated by BumpAhead (AGPL-3.0).</p>
</body></html>
"""
