"""Day 28 SQL tests: schema, row counts, canonical queries vs CSVs."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

from src import sql_queries

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
DB = PROCESSED / "taxi_hotspots.sqlite"

EXPECTED_COLUMNS = {
    "zones": ["location_id", "borough", "zone", "service_zone", "ranked"],
    "zone_hour": [
        "location_id",
        "hour",
        "pickups",
        "dow",
        "hour_of_day",
        "is_weekend",
        "is_holiday",
        "zscore",
    ],
    "forecasts": [
        "location_id",
        "hour",
        "actual",
        "predicted_seasonal_naive",
        "predicted_profile",
        "method",
    ],
    "metrics": ["location_id", "method", "mae", "rmse", "bias", "n_test_hours"],
}

EXPECTED_ROWS = {
    "zones": 265,
    "zone_hour": 100653,
    "forecasts": 44352,
    "metrics": 63,
}


def _columns(table: str) -> list[str]:
    with sqlite3.connect(DB) as conn:
        return [row[1] for row in conn.execute(f"PRAGMA table_info({table})")]


def test_database_exists_with_frozen_schema_and_row_counts() -> None:
    """Four tables, frozen columns, expected row counts."""
    assert DB.exists()
    assert DB.stat().st_size > 0
    with sqlite3.connect(DB) as conn:
        tables = {
            row[0]
            for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
        }
    assert tables == {"zones", "zone_hour", "forecasts", "metrics"}
    for table, columns in EXPECTED_COLUMNS.items():
        assert _columns(table) == columns, table
    with sqlite3.connect(DB) as conn:
        for table, rows in EXPECTED_ROWS.items():
            count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            assert count == rows, f"{table}: {count} != {rows}"


def test_canonical_queries_return_expected_shapes() -> None:
    """Each of the 5 canonical queries returns the expected shape."""
    results = sql_queries.run_queries(DB)
    assert set(results) == {
        "zones_by_borough",
        "top_zones",
        "hourly_profile",
        "forecast_metrics",
        "hotspot_hours",
    }
    assert len(results["zones_by_borough"]) == 8  # 7 named boroughs + 1 NULL (zone 265)
    assert len(results["top_zones"]) == 10
    assert len(results["hourly_profile"]) == 24
    assert len(results["forecast_metrics"]) == 63
    assert len(results["hotspot_hours"]) == 10


def test_sql_top_zones_match_hotspot_summary_exactly() -> None:
    """SQL top-10 zones == hotspot_summary.csv top-10, exactly."""
    results = sql_queries.run_queries(DB)
    summary = pd.read_csv(PROCESSED / "hotspot_summary.csv")
    top_sql = results["top_zones"]
    assert top_sql["location_id"].tolist() == summary.head(10)["location_id"].tolist()
    assert (
        top_sql["total_pickups"].tolist() == summary.head(10)["total_pickups"].tolist()
    )


def test_sql_hotspot_hours_match_hotspot_summary_exactly() -> None:
    """SQL hotspot hours per zone == hotspot_summary.csv, exactly."""
    results = sql_queries.run_queries(DB)
    summary = pd.read_csv(PROCESSED / "hotspot_summary.csv")
    sql_hours = results["hotspot_hours"].set_index("location_id")["hotspot_hours"]
    summary_hours = summary.set_index("location_id")["hotspot_hours"]
    for location_id, hours in sql_hours.items():
        assert int(hours) == int(summary_hours.loc[location_id])


def test_sql_forecast_metrics_match_csv_within_tolerance() -> None:
    """SQL forecast metrics == metrics.csv within 0.01."""
    results = sql_queries.run_queries(DB)
    metrics = pd.read_csv(PROCESSED / "metrics.csv")
    sql_metrics = results["forecast_metrics"]
    merged = metrics.merge(
        sql_metrics,
        on=["location_id", "method"],
        suffixes=("_csv", "_sql"),
    )
    assert len(merged) == 63
    for col in ["mae", "rmse", "bias"]:
        diff = (merged[f"{col}_csv"] - merged[f"{col}_sql"]).abs()
        assert (diff <= 0.01).all(), col


def test_sql_zones_by_borough_matches_lookup() -> None:
    """Zones per borough from SQL matches the lookup CSV counts."""
    results = sql_queries.run_queries(DB)
    zones = pd.read_csv(PROCESSED / "zones.csv")
    got = results["zones_by_borough"]
    # The NULL borough group is zone 265 (Outside of NYC, no borough).
    null_rows = got[got["borough"].isna()]
    assert len(null_rows) == 1
    assert int(null_rows.iloc[0]["n_zones"]) == 1
    expected = zones.dropna(subset=["borough"]).groupby("borough").size()
    got_named = got.dropna(subset=["borough"]).set_index("borough")["n_zones"]
    assert got_named.to_dict() == expected.to_dict()
