"""Unit tests for geometry and coverage metrics (synthetic fixtures)."""

from __future__ import annotations

import math
from typing import Any

import pytest
from conftest import make_area, make_station

from src import metrics

SQUARE = {
    "type": "MultiPolygon",
    "coordinates": [
        [[[-74.0, 40.7], [-73.9, 40.7], [-73.9, 40.8], [-74.0, 40.8], [-74.0, 40.7]]]
    ],
}


def test_haversine_known_pairs() -> None:
    assert metrics.haversine_km(40.75, -73.98, 40.75, -73.98) == 0.0
    one_degree_lat = metrics.haversine_km(40.0, -74.0, 41.0, -74.0)
    assert one_degree_lat == pytest.approx(111.195, abs=0.01)
    # Hand-computed NYC pair: 0.01 degree latitude = R * radians(0.01).
    pair = metrics.haversine_km(40.75, -73.98, 40.76, -73.98)
    assert pair == pytest.approx(6371.0 * math.radians(0.01), abs=1e-9)


def test_centroid_square_and_orientation() -> None:
    lat, lon, degenerate = metrics.multipolygon_centroid(SQUARE)
    assert (lat, lon) == pytest.approx((40.75, -73.95), abs=1e-9)
    assert degenerate is False
    reversed_ring = {
        "type": "MultiPolygon",
        "coordinates": [[list(reversed(SQUARE["coordinates"][0][0]))]],
    }
    lat2, lon2, _ = metrics.multipolygon_centroid(reversed_ring)
    assert (lat2, lon2) == pytest.approx((lat, lon), abs=1e-9)


def test_centroid_with_hole_and_two_parts() -> None:
    with_hole = {
        "type": "MultiPolygon",
        "coordinates": [
            [
                SQUARE["coordinates"][0][0],
                [
                    [-73.98, 40.72],
                    [-73.96, 40.72],
                    [-73.96, 40.74],
                    [-73.98, 40.74],
                    [-73.98, 40.72],
                ],
            ]
        ],
    }
    lat, lon, _ = metrics.multipolygon_centroid(with_hole)
    # Hole is south-west of centre, so centroid shifts north-east.
    assert lat > 40.75 and lon > -73.95
    two_parts = {
        "type": "MultiPolygon",
        "coordinates": [
            SQUARE["coordinates"][0],
            [
                [
                    [-73.8, 40.7],
                    [-73.7, 40.7],
                    [-73.7, 40.8],
                    [-73.8, 40.8],
                    [-73.8, 40.7],
                ]
            ],
        ],
    }
    lat, lon, _ = metrics.multipolygon_centroid(two_parts)
    assert (lat, lon) == pytest.approx((40.75, -73.85), abs=1e-9)


def test_centroid_degenerate_fallback() -> None:
    line = {
        "type": "MultiPolygon",
        "coordinates": [[[[-74.0, 40.7], [-73.9, 40.7], [-74.0, 40.7]]]],
    }
    lat, _lon, degenerate = metrics.multipolygon_centroid(line)
    assert degenerate is True
    assert lat == pytest.approx(40.7)


def test_point_in_polygon_cases() -> None:
    assert metrics.centroid_outside_polygon(SQUARE, 40.75, -73.95) is False
    assert metrics.centroid_outside_polygon(SQUARE, 40.9, -73.95) is True
    with_hole = {
        "type": "MultiPolygon",
        "coordinates": [
            [
                SQUARE["coordinates"][0][0],
                [
                    [-73.96, 40.72],
                    [-73.94, 40.72],
                    [-73.94, 40.74],
                    [-73.96, 40.74],
                    [-73.96, 40.72],
                ],
            ]
        ],
    }
    assert metrics.centroid_outside_polygon(with_hole, 40.73, -73.95) is True
    concave = {
        "type": "Polygon",
        "coordinates": [
            [
                [-74.0, 40.7],
                [-73.9, 40.7],
                [-73.95, 40.75],
                [-73.9, 40.8],
                [-74.0, 40.8],
                [-74.0, 40.7],
            ]
        ],
    }
    assert metrics.centroid_outside_polygon(concave, 40.75, -73.92) is True
    assert metrics.centroid_outside_polygon(concave, 40.75, -73.98) is False
    with pytest.raises(ValueError):
        metrics.parse_geometry({"type": "Point", "coordinates": [0, 0]})


def test_band_boundaries_inclusive_downward() -> None:
    assert metrics.band_for(0.5) == "≤0.5 km"
    assert metrics.band_for(0.500001) == ">0.5–1.0 km"
    assert metrics.band_for(1.0) == ">0.5–1.0 km"
    assert metrics.band_for(1.5) == ">1.0–1.5 km"
    assert metrics.band_for(2.0) == ">1.5–2.0 km"
    assert metrics.band_for(2.000001) == ">2.0 km"


def test_nearest_ordering_and_tie_break() -> None:
    stations = [
        make_station("bbb", lat=40.75, lon=-73.98),
        make_station("aaa", lat=40.75, lon=-73.98),
        make_station("ccc", lat=40.76, lon=-73.98),
    ]
    result = metrics.area_layer_metrics(40.75, -73.98, stations)
    assert result["nearest_station_uid"] == "aaa"  # lowest uid wins tie
    assert result["nearest_km"] == 0.0
    assert result["second_nearest_km"] == 0.0  # duplicate coordinates
    assert result["exact_tie"] is True
    assert result["stations_within_1km"] == 2
    assert result["stations_within_2km"] == 3


def test_within_radius_inclusivity() -> None:
    # Station exactly 1.0 km north by construction along a meridian.
    # Equator construction: haversine returns 1.0/2.0 km to float
    # precision from below, exercising the inclusive <= cut points.
    lat_1km = math.degrees(1.0 / 6371.0)
    lat_2km = math.degrees(2.0 / 6371.0)
    stations = [
        make_station("a", lat=lat_1km, lon=0.0),
        make_station("b", lat=lat_2km, lon=0.0),
    ]
    result = metrics.area_layer_metrics(0.0, 0.0, stations)
    assert result["nearest_km"] == pytest.approx(1.0, abs=1e-9)
    assert result["stations_within_1km"] == 1
    assert result["stations_within_2km"] == 2


def test_weighted_mean_and_median() -> None:
    assert metrics.weighted_mean([1.0, 3.0], [100, 300]) == pytest.approx(2.5)
    assert metrics.weighted_mean([1.0, 3.0], [0, 100]) == pytest.approx(3.0)
    # Exact half-cumulative boundary: lower weighted median, no interp.
    assert metrics.weighted_median([1.0, 2.0], [50, 50], ["a", "b"]) == 1.0
    assert metrics.weighted_median([2.0, 1.0], [60, 40], ["a", "b"]) == 2.0
    assert math.isnan(metrics.weighted_median([1.0], [0], ["a"]))


def test_quartiles_linear() -> None:
    q1, median, q3 = metrics.quartiles([1.0, 2.0, 3.0, 4.0])
    assert (q1, median, q3) == pytest.approx((1.75, 2.5, 3.25))


def _fixture_coverage() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    stations = [
        make_station("f1", "fire", 40.75, -73.98, "MANHATTAN"),
        make_station("f2", "fire", 40.90, -73.80, "BRONX"),  # zero-assigned
        make_station("e1", "ems", 40.75, -73.98, "MANHATTAN"),
    ]
    areas = [make_area("10001", 1000), make_area("10002", 3000, 40.751, -73.98)]
    return metrics.compute_area_coverage(areas, stations), stations


def test_assigned_population_zero_kept_and_sums() -> None:
    coverage, stations = _fixture_coverage()
    assigned = metrics.assigned_population_rows(coverage, stations, 4000)
    fire = [r for r in assigned if r["layer"] == "fire"]
    assert sum(r["assigned_population"] for r in fire) == 4000
    zero = next(r for r in fire if r["uid"] == "f2")
    assert zero["assigned_areas"] == 0 and zero["assigned_population"] == 0


def test_band_and_redundancy_partitions() -> None:
    coverage, _ = _fixture_coverage()
    bands = metrics.band_summary_rows(coverage, 4000)
    for layer in metrics.LAYERS:
        rows = [r for r in bands if r["layer"] == layer]
        assert sum(r["areas"] for r in rows) == 2
        assert sum(r["population"] for r in rows) == 4000
    redundancy = metrics.redundancy_summary_rows(coverage, 4000)
    for layer in metrics.LAYERS:
        for radius in (1.0, 2.0):
            rows = [
                r
                for r in redundancy
                if r["layer"] == layer and r["radius_km"] == radius
            ]
            assert sum(r["areas"] for r in rows) == 2
            assert sum(r["population"] for r in rows) == 4000


def test_borough_summary_fixed_order_zero_row() -> None:
    coverage, stations = _fixture_coverage()
    rows = metrics.borough_summary_rows(coverage, stations, 4000)
    fire_rows = [r for r in rows if r["layer"] == "fire"]
    assert [r["borough"] for r in fire_rows] == metrics.BOROUGH_ORDER
    queens = next(r for r in fire_rows if r["borough"] == "QUEENS")
    assert queens["stations"] == 0 and queens["assigned_population"] == 0
    assert math.isnan(queens["pop_weighted_mean_nearest_km"])


def test_sensitivity_dedup_keeps_lowest_uid() -> None:
    stations = [
        make_station("e2", "ems", 40.75, -73.98),
        make_station("x1", "excluded", 40.75, -73.98),  # duplicate coords
        make_station("x2", "excluded", 40.80, -73.90),
    ]
    deduped = metrics.deduplicate_stations(stations)
    assert sorted(s["uid"] for s in deduped) == ["e2", "x2"]
    areas = [make_area("10001", 1000)]
    rows = metrics.sensitivity_rows(areas, stations, 1000)
    assert rows[0]["stations"] == 1
    assert rows[1]["stations"] == 2


def test_douglas_peucker_and_ring_fallback() -> None:
    collinear = [(0.0, 0.0), (1.0, 0.0), (2.0, 0.0), (3.0, 0.0)]
    assert metrics.douglas_peucker(collinear, 0.1) == [0, 3]
    ring = [(-74.0, 40.7), (-73.9, 40.7), (-73.9, 40.8), (-74.0, 40.8), (-74.0, 40.7)]
    simplified = metrics.simplify_ring(ring, 10.0, is_outer=True)
    assert simplified == ring  # <4-point outer ring falls back to original
    assert metrics.simplify_ring(ring, 10.0, is_outer=False) is None
    kept = metrics.simplify_ring(ring, 0.0001, is_outer=True)
    assert kept is not None and kept[0] == kept[-1]  # closure preserved


def test_simplification_ladder_picks_first_fitting() -> None:
    geometries = [("10001", SQUARE)]
    payload, tolerance, before, after = metrics.build_simplified_geojson(
        geometries, max_bytes=10**9
    )
    assert tolerance == metrics.TOLERANCE_LADDER[0]
    assert before == 5 and after == 5
    assert b'"modzcta":"10001"' in payload
    _, tolerance, _, _ = metrics.build_simplified_geojson(geometries, max_bytes=1)
    assert tolerance == metrics.TOLERANCE_LADDER[-1]


def test_duplicate_coordinate_groups() -> None:
    stations = [
        make_station("a", lat=40.75, lon=-73.98),
        make_station("b", lat=40.75, lon=-73.98),
        make_station("c", lat=40.80, lon=-73.90),
    ]
    groups = metrics.duplicate_coordinate_groups(stations)
    assert groups == [((40.75, -73.98), ["a", "b"])]
