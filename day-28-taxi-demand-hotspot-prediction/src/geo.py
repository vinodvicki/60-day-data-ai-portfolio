"""Day 28 — Taxi Demand Hotspot Prediction: zone geometry (GIS).

Reads the official NYC TLC taxi-zone shapefile with ``pyshp`` (no
geopandas), converts projected coordinates to WGS84 lon/lat with
``pyproj`` (the CRS is read from the shapefile's ``.prj`` first, never
assumed), and simplifies polygons with a hand-rolled Douglas-Peucker
implementation (pure NumPy, no new geometry dependency).

All functions are pure except ``read_zones_shapefile``, which takes an
explicit zip path. No I/O happens anywhere else in this module.
"""

from __future__ import annotations

import json
import tempfile
import zipfile
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from pyproj import CRS, Transformer

# A zone whose geometry collapses below this many vertices keeps a
# centroid point instead of disappearing (plan §3.2).
MIN_RING_VERTICES = 3

# NYC lon/lat bounding box used by the tests to catch a wrong
# projection (a choropleth drawn in State Plane feet would be
# silently wrong — plan §9).
NYC_LON_MIN = -74.3
NYC_LON_MAX = -73.6
NYC_LAT_MIN = 40.4
NYC_LAT_MAX = 41.0

Polygon = dict[str, Any]
Polygons = list[Polygon]


def read_zones_shapefile(zip_path: Path) -> tuple[Polygons, str]:
    """Read the taxi-zone shapefile from a ZIP; return polygons + CRS string.

    Each polygon dict carries ``location_id``, ``borough``, ``zone`` and
    ``parts`` (a list of rings; each ring is a list of ``(x, y)`` tuples
    in the shapefile's native CRS). The CRS string is the raw contents
    of the shapefile's ``.prj`` file. Only the shapefile's own fields
    are used — zone names in the delivered GeoJSON come from the lookup
    CSV (see :func:`build_geojson`).
    """
    import shapefile

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        with zipfile.ZipFile(zip_path) as zf:
            zf.extractall(tmp_path)
        prj_files = list(tmp_path.rglob("*.prj"))
        if not prj_files:
            raise FileNotFoundError(f"no .prj file in {zip_path}")
        crs = prj_files[0].read_text(encoding="utf-8", errors="replace")
        shp_files = list(tmp_path.rglob("*.shp"))
        if not shp_files:
            raise FileNotFoundError(f"no .shp file in {zip_path}")
        reader = shapefile.Reader(str(shp_files[0]))
        # Record order (from the shapefile fields): OBJECTID,
        # Shape_Leng, Shape_Area, zone, LocationID, borough.
        polygons: Polygons = []
        for shape, record in zip(reader.shapes(), reader.records()):
            points: list[tuple[float, float]] = [
                (float(x), float(y)) for x, y in shape.points
            ]
            bounds = list(shape.parts) + [len(points)]
            parts: list[list[tuple[float, float]]] = [
                points[bounds[k] : bounds[k + 1]] for k in range(len(shape.parts))
            ]
            polygons.append(
                {
                    "location_id": int(record[4]),
                    "borough": str(record[5]),
                    "zone": str(record[3]),
                    "parts": parts,
                }
            )
    polygons.sort(key=lambda p: int(p["location_id"]))
    return polygons, crs


def to_wgs84(coords: list, crs: str) -> list:
    """Convert a list of ``(x, y)`` coords to WGS84 lon/lat.

    If the CRS string describes a projected coordinate system
    (``PROJCS``), the conversion runs through ``pyproj`` with the CRS
    parsed from the string itself. If it is already geographic
    (``GEOGCS`` only), the coordinates are returned unchanged.
    """
    if "PROJCS" not in crs:
        return [[float(x), float(y)] for x, y in coords]
    source = CRS.from_wkt(crs)
    transformer = Transformer.from_crs(source, "EPSG:4326", always_xy=True)
    out: list = []
    for x, y in coords:
        lon, lat = transformer.transform(float(x), float(y))
        out.append([float(lon), float(lat)])
    return out


def douglas_peucker(points: list, tolerance: float) -> list:
    """Simplify a polyline with Douglas-Peucker (pure NumPy).

    ``points`` is a list of ``[x, y]`` pairs; ``tolerance`` is in the
    same units as the coordinates. A straight line collapses to its
    endpoints; a spike survives at small tolerance. Returns a list of
    ``[x, y]`` pairs (endpoints always kept).
    """
    pts = np.asarray(points, dtype=float)
    if len(pts) <= 2:
        return [[float(x), float(y)] for x, y in pts]
    keep = np.zeros(len(pts), dtype=bool)
    keep[0] = True
    keep[-1] = True
    stack: list[tuple[int, int]] = [(0, len(pts) - 1)]
    while stack:
        start, end = stack.pop()
        if end - start < 2:
            continue
        segment = pts[start + 1 : end]
        a = pts[start]
        b = pts[end]
        ab = b - a
        len_sq = float(ab @ ab)
        if len_sq == 0.0:
            dist = np.hypot(*(segment - a).T)
        else:
            t = np.clip(((segment - a) @ ab) / len_sq, 0.0, 1.0)
            closest = a + t[:, None] * ab
            dist = np.hypot(*(segment - closest).T)
        idx = int(np.argmax(dist))
        if float(dist[idx]) > tolerance:
            keep[start + 1 + idx] = True
            stack.append((start, start + 1 + idx))
            stack.append((start + 1 + idx, end))
    simplified = pts[keep]
    return [[float(x), float(y)] for x, y in simplified]


def simplify_geometry(polygons: Polygons, tolerance: float) -> Polygons:
    """Simplify every ring of every polygon at ``tolerance``.

    Rings that collapse below 3 vertices are dropped from the
    polygon; a polygon with no ring left keeps its centroid (computed
    from the original rings) under the ``centroid`` key so the zone
    never disappears. Input polygons are not mutated.
    """
    out: Polygons = []
    for poly in polygons:
        new_parts: list[list[list[float]]] = []
        for part in poly["parts"]:
            simplified = douglas_peucker(part, tolerance)
            if len(simplified) >= MIN_RING_VERTICES:
                new_parts.append(simplified)
        centroid = zone_centroids([poly])[int(poly["location_id"])]
        out.append(
            {
                "location_id": int(poly["location_id"]),
                "borough": str(poly["borough"]),
                "zone": str(poly["zone"]),
                "parts": new_parts,
                "centroid": centroid,
            }
        )
    return out


def zone_centroids(polygons: Polygons) -> dict[int, tuple[float, float]]:
    """Mean-vertex centroid ``(lon, lat)`` per zone (fallback geometry)."""
    centroids: dict[int, tuple[float, float]] = {}
    for poly in polygons:
        xs: list[float] = []
        ys: list[float] = []
        for part in poly["parts"]:
            for x, y in part:
                xs.append(float(x))
                ys.append(float(y))
        if xs:
            centroids[int(poly["location_id"])] = (
                sum(xs) / len(xs),
                sum(ys) / len(ys),
            )
        else:
            centroids[int(poly["location_id"])] = (0.0, 0.0)
    return centroids


def build_geojson(polygons: Polygons, zones: pd.DataFrame) -> dict:
    """Build a GeoJSON FeatureCollection, one feature per zone 1-263.

    Zone names/boroughs come from the lookup CSV (``zones`` frame), not
    from the shapefile — the lookup file is the identifier source of
    truth. Polygons are expected in WGS84 lon/lat (see
    :func:`to_wgs84`). A zone with no surviving ring becomes a Point
    feature at its centroid instead of disappearing.
    """
    lookup = zones.set_index("location_id")
    features: list[dict] = []
    for poly in polygons:
        location_id = int(poly["location_id"])
        if location_id not in lookup.index:
            continue
        row = lookup.loc[location_id]
        properties = {
            "LocationID": location_id,
            "borough": str(row["borough"]),
            "zone": str(row["zone"]),
        }
        parts: list[list[list[float]]] = poly["parts"]
        if parts:
            rings = [
                [[round(float(x), 6), round(float(y), 6)] for x, y in ring]
                for ring in parts
            ]
            if len(rings) == 1:
                geometry: dict[str, Any] = {
                    "type": "Polygon",
                    "coordinates": rings,
                }
            else:
                geometry = {
                    "type": "MultiPolygon",
                    "coordinates": [[ring] for ring in rings],
                }
        else:
            centroid = poly.get("centroid")
            if centroid is None:
                centroid = zone_centroids([poly])[location_id]
            lon, lat = centroid
            geometry = {
                "type": "Point",
                "coordinates": [round(float(lon), 6), round(float(lat), 6)],
            }
        features.append(
            {"type": "Feature", "properties": properties, "geometry": geometry}
        )
    features.sort(key=lambda f: int(f["properties"]["LocationID"]))
    return {"type": "FeatureCollection", "features": features}


def geojson_size_ok(geojson: dict, limit_bytes: int = 1_000_000) -> bool:
    """True if the serialised GeoJSON fits under ``limit_bytes``."""
    return len(json.dumps(geojson, separators=(",", ":")).encode("utf-8")) < limit_bytes


def total_vertices(polygons: Polygons) -> int:
    """Total ring-vertex count across all polygons (simplification check)."""
    return sum(len(part) for poly in polygons for part in poly["parts"])


def centroid_in_nyc(lon: float, lat: float) -> bool:
    """True if a lon/lat point lies inside the NYC bounding box."""
    return NYC_LON_MIN <= lon <= NYC_LON_MAX and NYC_LAT_MIN <= lat <= NYC_LAT_MAX
