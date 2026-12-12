"""Group hazards by area for the city's fix-first list (ADDENDUM_C change 3.3).

If the owner places a ward boundary file at data/boundaries/gcc_wards.geojson, hazards are
grouped by ward (point-in-polygon with shapely, an optional dependency: `pip install -e .[wards]`).
Without the file, or without shapely, hazards are grouped by a GRID_CELL_M grid and the page
says so. Boundaries are never downloaded automatically.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from bumpahead import config

WARD_NAME_KEYS = ("ward_name", "WARD_NAME", "name", "Name", "ward", "WARD", "ward_no", "WARD_NO")


@dataclass(frozen=True)
class Grouper:
    """How hazards are grouped: by 'ward' or by 'grid', with a note for the page."""

    kind: str
    note: str
    wards: tuple[tuple[str, Any], ...] = ()

    def area_of(self, lat: float, lon: float) -> str:
        """Ward name, or the grid cell label, for one point."""
        if self.kind == "ward":
            from shapely.geometry import Point

            pt = Point(lon, lat)
            for name, shape in self.wards:
                if shape.contains(pt):
                    return name
            return "Outside the ward boundaries"
        return grid_cell(lat, lon)


def grid_cell(lat: float, lon: float, cell_m: float = config.GRID_CELL_M) -> str:
    """Label of the grid cell holding a point (its south-west corner), e.g.
    '1 km cell 13.075N 80.265E'."""
    dlat = cell_m / 111_320.0
    s = math.floor(lat / dlat) * dlat
    # Width from the cell's south edge, so every point in one row of cells uses the same width.
    dlon = cell_m / (111_320.0 * max(math.cos(math.radians(s)), 1e-6))
    w = math.floor(lon / dlon) * dlon
    size = f"{cell_m / 1000:g} km" if cell_m >= 1000 else f"{cell_m:g} m"
    return f"{size} cell {s:.3f}N {w:.3f}E"


def _ward_name(props: dict[str, Any], i: int) -> str:
    for key in WARD_NAME_KEYS:
        if props.get(key) not in (None, ""):
            return f"Ward {props[key]}" if key.lower().startswith("ward") and \
                str(props[key]).isdigit() else str(props[key])
    return f"Ward feature {i + 1}"


@lru_cache(maxsize=4)
def _load(path: str, mtime: float) -> Grouper:
    try:
        from shapely.geometry import shape
    except ImportError:
        return Grouper("grid", f"Grouped by {config.GRID_CELL_M / 1000:g} km grid cells: a ward "
                       "file exists but shapely is not installed (pip install -e .[wards]).")
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    wards = tuple((_ward_name(f.get("properties") or {}, i), shape(f["geometry"]))
                  for i, f in enumerate(data.get("features", [])) if f.get("geometry"))
    return Grouper("ward", f"Grouped by ward ({len(wards)} wards from {Path(path).name}).", wards)


def grouper(path: Path | None = None) -> Grouper:
    """The grouping to use now: wards if the boundary file exists, else the grid."""
    path = path or config.WARD_BOUNDARIES
    if path.is_file():
        return _load(str(path), path.stat().st_mtime)
    return Grouper("grid", f"Grouped by {config.GRID_CELL_M / 1000:g} km grid cells: no ward "
                   "boundary file (data/boundaries/gcc_wards.geojson) is installed.")
