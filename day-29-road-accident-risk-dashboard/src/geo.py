"""Day 29 — grid-cell geometry and borough-boundary simplification.

Pure functions only: no I/O except through explicit arguments. Grid
cells are plain arithmetic on WGS84 lat/lon (no geopandas, no CRS
conversion). Borough-boundary simplification is a hand-rolled
Douglas-Peucker implementation on plain NumPy.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd

CELL_SIZE = 0.01
# NYC extent. Note the western edge is -74.26, not the plan's nominal
# -74.05: Staten Island's west shore reaches lon -74.26 (verified
# against the live fetch, 2026-12-06), and the southern tip reaches
# lat 40.499. The nominal plan bbox understates the island.
NYC_LAT_MIN = 40.49
NYC_LAT_MAX = 40.92
NYC_LON_MIN = -74.26
NYC_LON_MAX = -73.70


def bin_cell(
    latitude: float, longitude: float, cell_size: float = CELL_SIZE
) -> tuple[float, float]:
    """Return the (lat, lon) origin of the grid cell holding a point."""
    cell_lat = math.floor(latitude / cell_size) * cell_size
    cell_lon = math.floor(longitude / cell_size) * cell_size
    return round(cell_lat, 4), round(cell_lon, 4)


def cell_centre(
    cell_lat: float, cell_lon: float, cell_size: float = CELL_SIZE
) -> tuple[float, float]:
    """Return the centre of a grid cell given its origin."""
    return round(cell_lat + cell_size / 2, 4), round(cell_lon + cell_size / 2, 4)


def grid_counts(df: pd.DataFrame) -> pd.DataFrame:
    """Count crashes per grid cell from geocoded rows only.

    Rows with a null latitude or longitude are excluded (rule C2).
    Returns one row per populated cell with ``cell_lat`` / ``cell_lon``
    (cell centres, rounded to 3 decimals) and ``crashes``.
    """
    geo = df.dropna(subset=["latitude", "longitude"]).copy()
    if geo.empty:
        raise ValueError("grid_counts: no geocoded rows in frame")
    geo["cell_lat"] = (geo["latitude"] // CELL_SIZE * CELL_SIZE).round(4)
    geo["cell_lon"] = (geo["longitude"] // CELL_SIZE * CELL_SIZE).round(4)
    counts = (
        geo.groupby(["cell_lat", "cell_lon"], as_index=False)
        .size()
        .rename(columns={"size": "crashes"})
    )
    counts["cell_lat"] = (counts["cell_lat"] + CELL_SIZE / 2).round(3)
    counts["cell_lon"] = (counts["cell_lon"] + CELL_SIZE / 2).round(3)
    counts["crashes"] = counts["crashes"].astype(int)
    return counts.sort_values(
        ["crashes", "cell_lat", "cell_lon"],
        ascending=[False, True, True],
        kind="stable",
    ).reset_index(drop=True)


def _perpendicular_distances(
    points: np.ndarray, start: np.ndarray, end: np.ndarray
) -> np.ndarray:
    """Perpendicular distance from each point to the start-end segment."""
    segment = end - start
    length_sq = float(np.dot(segment, segment))
    if length_sq == 0.0:
        return np.asarray(np.linalg.norm(points - start, axis=1), dtype=float)
    t = np.clip(((points - start) @ segment) / length_sq, 0.0, 1.0)
    projections = start + np.outer(t, segment)
    return np.asarray(np.linalg.norm(points - projections, axis=1), dtype=float)


def douglas_peucker(points: list[list[float]], tolerance: float) -> list[list[float]]:
    """Simplify a polyline with the Douglas-Peucker algorithm.

    ``points`` is a list of ``[x, y]`` pairs; ``tolerance`` is in the
    same units as the coordinates. A straight line collapses to its
    endpoints; a spike survives at small tolerance.
    """
    if len(points) <= 2:
        return [list(p) for p in points]
    arr = np.asarray(points, dtype=float)
    keep = np.zeros(len(arr), dtype=bool)
    keep[0] = True
    keep[-1] = True
    stack: list[tuple[int, int]] = [(0, len(arr) - 1)]
    while stack:
        first, last = stack.pop()
        if last - first < 2:
            continue
        distances = _perpendicular_distances(
            arr[first + 1 : last], arr[first], arr[last]
        )
        if len(distances) == 0:
            continue
        farthest = int(np.argmax(distances))
        if distances[farthest] > tolerance:
            keep[first + 1 + farthest] = True
            stack.append((first, first + 1 + farthest))
            stack.append((first + 1 + farthest, last))
    return [list(p) for p, kept in zip(points, keep) if kept]


def simplify_borough_geometry(
    boundaries: list[dict[str, Any]], tolerance: float
) -> list[dict[str, Any]]:
    """Simplify every ring of every borough MultiPolygon in place (copy).

    Each boundary row carries ``the_geom`` as a GeoJSON-style
    ``{"type": "MultiPolygon", "coordinates": [...]}`` dict. Rings with
    two or fewer points are left untouched.
    """
    simplified: list[dict[str, Any]] = []
    for row in boundaries:
        geom = row.get("the_geom")
        if not isinstance(geom, dict) or geom.get("type") != "MultiPolygon":
            raise ValueError(
                "simplify_borough_geometry: expected MultiPolygon the_geom"
            )
        polygons: list[list[list[list[float]]]] = []
        for polygon in geom["coordinates"]:
            simplified_polygon: list[list[list[float]]] = []
            for ring in polygon:
                simplified_polygon.append(douglas_peucker(ring, tolerance))
            polygons.append(simplified_polygon)
        simplified.append(
            {
                "borocode": row["borocode"],
                "boroname": row["boroname"],
                "the_geom": {"type": "MultiPolygon", "coordinates": polygons},
            }
        )
    return simplified


def build_borough_geojson(boundaries: list[dict[str, Any]]) -> dict[str, Any]:
    """Build a GeoJSON FeatureCollection, one feature per borough."""
    features: list[dict[str, Any]] = []
    for row in boundaries:
        features.append(
            {
                "type": "Feature",
                "properties": {
                    "borocode": row["borocode"],
                    "boroname": row["boroname"],
                },
                "geometry": row["the_geom"],
            }
        )
    return {"type": "FeatureCollection", "features": features}
