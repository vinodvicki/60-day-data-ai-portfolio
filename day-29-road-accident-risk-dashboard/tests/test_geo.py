"""Day 29 geo tests: binning, cell centres, Douglas-Peucker, boroughs."""

from __future__ import annotations

import pandas as pd

from src import geo as geo_mod


def test_bin_cell_known_point() -> None:
    """A known lat/lon lands in the expected 0.01-degree cell."""
    assert geo_mod.bin_cell(40.746082, -73.92855) == (40.74, -73.93)
    assert geo_mod.bin_cell(40.755, -73.985) == (40.75, -73.99)


def test_cell_centre_is_origin_plus_half_cell() -> None:
    """Cell centre is the origin + 0.005 degrees."""
    assert geo_mod.cell_centre(40.74, -73.93) == (40.745, -73.925)
    assert geo_mod.cell_centre(40.75, -73.99) == (40.755, -73.985)


def test_grid_counts_excludes_missing_coordinates() -> None:
    """Only geocoded rows enter the grid counts (rule C2)."""
    frame = pd.DataFrame(
        {
            "latitude": [40.751, 40.751, 40.761, None],
            "longitude": [-73.981, -73.981, -73.989, -73.981],
        }
    )
    counts = geo_mod.grid_counts(frame)
    assert int(counts["crashes"].sum()) == 3
    assert len(counts) == 2
    assert counts.iloc[0]["cell_lat"] == 40.755
    assert counts.iloc[0]["crashes"] == 2


def test_grid_counts_raises_on_empty_frame() -> None:
    """An empty geocoded frame raises instead of returning empty counts."""
    frame = pd.DataFrame({"latitude": [None], "longitude": [None]})
    try:
        geo_mod.grid_counts(frame)
    except ValueError:
        return
    raise AssertionError("grid_counts did not raise on an empty frame")


def test_douglas_peucker_straight_line_collapses() -> None:
    """A straight line collapses to its endpoints."""
    line = [[0.0, 0.0], [1.0, 0.0], [2.0, 0.0], [3.0, 0.0]]
    assert geo_mod.douglas_peucker(line, 0.001) == [[0.0, 0.0], [3.0, 0.0]]


def test_douglas_peucker_spike_survives_small_tolerance() -> None:
    """A spike survives at small tolerance and dies at large tolerance."""
    spike = [[0.0, 0.0], [1.0, 0.0], [1.5, 1.0], [2.0, 0.0], [3.0, 0.0]]
    kept_small = geo_mod.douglas_peucker(spike, 0.1)
    assert [1.5, 1.0] in kept_small
    kept_large = geo_mod.douglas_peucker(spike, 2.0)
    assert kept_large == [[0.0, 0.0], [3.0, 0.0]]


def test_borough_simplification_keeps_all_five_boroughs(
    toy_boundaries: list[dict],
) -> None:
    """Simplification reduces vertices and keeps all 5 boroughs."""
    before = sum(
        len(ring)
        for row in toy_boundaries
        for polygon in row["the_geom"]["coordinates"]
        for ring in polygon
    )
    simplified = geo_mod.simplify_borough_geometry(toy_boundaries, 0.0005)
    after = sum(
        len(ring)
        for row in simplified
        for polygon in row["the_geom"]["coordinates"]
        for ring in polygon
    )
    assert after <= before
    assert len(simplified) == 5
    geojson = geo_mod.build_borough_geojson(simplified)
    assert geojson["type"] == "FeatureCollection"
    assert len(geojson["features"]) == 5
    names = {f["properties"]["boroname"] for f in geojson["features"]}
    assert names == {"Manhattan", "Bronx", "Brooklyn", "Queens", "Staten Island"}
    for feature in geojson["features"]:
        assert "borocode" in feature["properties"]
        assert "boroname" in feature["properties"]


def test_cell_centres_inside_nyc_bbox() -> None:
    """Committed cell centres lie inside the NYC lon/lat bounding box.

    The box's western edge is -74.26 (Staten Island's west shore),
    not the plan's nominal -74.05 — verified against the live fetch.
    No (0, 0) placeholder cell may exist: zero coordinates are treated
    as missing (rule C2).
    """
    from pathlib import Path

    cells = pd.read_csv(
        Path(__file__).resolve().parents[1] / "data" / "processed" / "hotspot_cells.csv"
    )
    assert cells["cell_lat"].between(geo_mod.NYC_LAT_MIN, geo_mod.NYC_LAT_MAX).all()
    assert cells["cell_lon"].between(geo_mod.NYC_LON_MIN, geo_mod.NYC_LON_MAX).all()
    assert not ((cells["cell_lat"] == 0.005) & (cells["cell_lon"] == 0.005)).any()
