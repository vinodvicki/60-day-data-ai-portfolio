"""Day 28 geo tests: Douglas-Peucker, simplification, GeoJSON, bbox."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from src import geo

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"


def test_douglas_peucker_straight_line_collapses_to_endpoints() -> None:
    """A straight line keeps only its endpoints at any tolerance."""
    line = [[float(x), 0.0] for x in range(11)]
    assert geo.douglas_peucker(line, 0.001) == [[0.0, 0.0], [10.0, 0.0]]


def test_douglas_peucker_spike_survives_at_small_tolerance() -> None:
    """A spike survives at small tolerance and is cut at large tolerance."""
    poly = [[0.0, 0.0], [1.0, 0.0], [2.0, 5.0], [3.0, 0.0], [4.0, 0.0]]
    assert len(geo.douglas_peucker(poly, 0.1)) == 5
    assert geo.douglas_peucker(poly, 10.0) == [[0.0, 0.0], [4.0, 0.0]]


def test_simplification_reduces_vertices_and_keeps_zones(
    toy_zones: pd.DataFrame,
) -> None:
    """Simplification cuts vertices but keeps every zone (263 in the real file)."""
    jagged = [[float(x), 0.01 * (x % 2)] for x in range(51)]
    polygons = [
        {
            "location_id": 1,
            "borough": "Manhattan",
            "zone": "Zone A",
            "parts": [jagged],
        }
    ]
    before = geo.total_vertices(polygons)
    simplified = geo.simplify_geometry(polygons, 0.05)
    assert geo.total_vertices(simplified) < before
    assert len(simplified) == 1
    assert simplified[0]["location_id"] == 1
    built = geo.build_geojson(simplified, toy_zones)
    assert len(built["features"]) == 1
    assert built["features"][0]["properties"]["LocationID"] == 1


def test_collapsed_zone_keeps_centroid_point(toy_zones: pd.DataFrame) -> None:
    """A zone whose geometry collapses keeps a Point at its centroid."""
    tiny = [[0.0, 0.0], [0.001, 0.0], [0.0, 0.001], [0.0, 0.0]]
    polygons = [
        {
            "location_id": 2,
            "borough": "Queens",
            "zone": "Zone B",
            "parts": [tiny],
        }
    ]
    simplified = geo.simplify_geometry(polygons, 1.0)
    assert simplified[0]["parts"] == []
    built = geo.build_geojson(simplified, toy_zones)
    geometry = built["features"][0]["geometry"]
    assert geometry["type"] == "Point"
    lon, lat = geometry["coordinates"]
    assert abs(lon - 0.00025) < 1e-9
    assert abs(lat - 0.00025) < 1e-9


def test_to_wgs84_identity_for_geographic_crs() -> None:
    """An already-geographic CRS returns coordinates unchanged."""
    coords = [[-74.0, 40.7], [-73.9, 40.8]]
    assert geo.to_wgs84(coords, 'GEOGCS["GCS_WGS_1984"]') == coords


def test_zone_geojson_has_all_263_zones_with_properties() -> None:
    """Committed zone_geo.json: 263 features, LocationID/borough/zone."""
    geojson = json.loads((PROCESSED / "zone_geo.json").read_text())
    assert len(geojson["features"]) == 263
    ids = sorted(int(f["properties"]["LocationID"]) for f in geojson["features"])
    assert ids == list(range(1, 264))
    for feature in geojson["features"]:
        props = feature["properties"]
        assert {"LocationID", "borough", "zone"} <= set(props)
        assert feature["geometry"]["type"] in {"Polygon", "MultiPolygon", "Point"}


def test_geojson_under_1mb() -> None:
    """Derived GeoJSON must stay under the 1 MB data-commit limit."""
    assert (PROCESSED / "zone_geo.json").stat().st_size < 1_000_000


def test_centroids_inside_nyc_bbox() -> None:
    """Every committed zone centroid lies inside the NYC lon/lat box."""
    geojson = json.loads((PROCESSED / "zone_geo.json").read_text())
    for feature in geojson["features"]:
        geometry = feature["geometry"]
        if geometry["type"] == "Point":
            lon, lat = geometry["coordinates"]
        else:
            rings = (
                geometry["coordinates"]
                if geometry["type"] == "Polygon"
                else [ring for poly in geometry["coordinates"] for ring in poly]
            )
            xs = [c[0] for ring in rings for c in ring]
            ys = [c[1] for ring in rings for c in ring]
            lon, lat = sum(xs) / len(xs), sum(ys) / len(ys)
        assert geo.centroid_in_nyc(lon, lat), feature["properties"]
