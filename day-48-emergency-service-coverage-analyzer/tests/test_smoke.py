"""Smoke tests against committed data: schemas, partitions, sizes."""

from __future__ import annotations

import importlib
import json
from pathlib import Path

import pandas as pd

from src import data_pipeline as pipeline


def _read(processed_dir: Path, name: str) -> pd.DataFrame:
    return pd.read_csv(processed_dir / name, dtype={"modzcta": str})


def test_processed_schemas_and_row_counts(processed_dir: Path) -> None:
    coverage = _read(processed_dir, "area_coverage.csv")
    assert len(coverage) == 178
    for column in (
        "modzcta",
        "label",
        "pop_est",
        "centroid_lat",
        "centroid_lon",
        "centroid_outside_polygon",
        "fire_nearest_km",
        "fire_nearest_station_uid",
        "fire_band",
        "ems_nearest_km",
        "ems_nearest_station_uid",
        "ems_band",
    ):
        assert column in coverage.columns
    assert coverage["modzcta"].is_unique
    assert list(coverage["modzcta"]) == sorted(coverage["modzcta"])
    assigned = _read(processed_dir, "station_assigned_population.csv")
    assert len(assigned) == 254
    assert len(_read(processed_dir, "band_summary.csv")) == 10
    assert len(_read(processed_dir, "borough_summary.csv")) == 10
    assert len(_read(processed_dir, "layer_summary.csv")) == 2
    assert len(_read(processed_dir, "redundancy_summary.csv")) == 16
    assert len(_read(processed_dir, "sensitivity_summary.csv")) == 2


def test_partition_sums_on_committed_data(processed_dir: Path) -> None:
    coverage = _read(processed_dir, "area_coverage.csv")
    total = int(coverage["pop_est"].sum())
    bands = _read(processed_dir, "band_summary.csv")
    for layer in ("fire", "ems"):
        rows = bands[bands["layer"] == layer]
        assert int(rows["areas"].sum()) == 178
        assert int(rows["population"].sum()) == total
    redundancy = _read(processed_dir, "redundancy_summary.csv")
    for layer in ("fire", "ems"):
        for radius in (1.0, 2.0):
            rows = redundancy[
                (redundancy["layer"] == layer) & (redundancy["radius_km"] == radius)
            ]
            assert int(rows["areas"].sum()) == 178
            assert int(rows["population"].sum()) == total
    assigned = _read(processed_dir, "station_assigned_population.csv")
    for layer in ("fire", "ems"):
        rows = assigned[assigned["layer"] == layer]
        assert int(rows["assigned_population"].sum()) == total


def test_no_excluded_field_in_committed_headers(root: Path) -> None:
    for path in sorted((root / "data").rglob("*.csv")):
        header = path.read_text().splitlines()[0].split(",")
        for field in pipeline.EXCLUDED_FIELDS:
            assert field not in header, f"{field} in {path}"


def test_data_sizes_and_gitignore(root: Path) -> None:
    total = 0
    for path in (root / "data").rglob("*"):
        if path.is_file():
            size = path.stat().st_size
            assert size < 1_000_000, f"{path} is {size} bytes"
            total += size
    assert total < 5_000_000
    gitignore = (root / ".gitignore").read_text()
    assert "data/" not in gitignore


def test_geojson_features_sorted(processed_dir: Path) -> None:
    geojson = json.loads((processed_dir / "modzcta_simplified.geojson").read_text())
    modzctas = [f["properties"]["modzcta"] for f in geojson["features"]]
    assert len(modzctas) == 178
    assert modzctas == sorted(modzctas)


def test_app_imports_without_side_effects() -> None:
    module = importlib.import_module("src.app")
    assert hasattr(module, "main")
    assert "not a response time" in module.HEADLINE_CAVEAT
