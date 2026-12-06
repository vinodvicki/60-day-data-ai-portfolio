"""Day 29 SQL tests: schema, row counts, canonical queries vs CSVs."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pandas as pd

from src import sql_queries

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
DB = PROCESSED / "crashes.sqlite"

EXPECTED_COLUMNS = {
    "monthly_counts": ["month", "crashes", "persons_injured", "persons_killed"],
    "hourly_counts": [
        "hour_of_day",
        "is_weekend",
        "crashes",
        "persons_injured",
        "persons_killed",
    ],
    "dow_counts": ["dow", "day_name", "crashes", "persons_injured", "persons_killed"],
    "borough_counts": [
        "borough",
        "crashes",
        "share_pct",
        "persons_injured",
        "persons_killed",
        "pedestrians_injured",
        "pedestrians_killed",
        "cyclist_injured",
        "cyclist_killed",
        "motorist_injured",
        "motorist_killed",
    ],
    "hotspot_cells": [
        "cell_lat",
        "cell_lon",
        "crashes",
        "persons_injured",
        "persons_killed",
        "zscore",
        "is_hotspot",
        "top_street",
    ],
    "top_streets": [
        "on_street_name",
        "borough",
        "crashes",
        "persons_injured",
        "persons_killed",
    ],
    "factors": ["factor", "crashes", "share_pct"],
    "vehicles": ["vehicle_type", "crashes", "share_pct"],
    "severity_summary": [
        "group",
        "persons_injured",
        "persons_killed",
        "injury_rate_pct",
        "fatality_rate_pct",
    ],
}


def _columns(table: str) -> list[str]:
    with sqlite3.connect(DB) as conn:
        return [row[1] for row in conn.execute(f"PRAGMA table_info({table})")]


def test_database_exists_with_frozen_schema_and_row_counts() -> None:
    """Nine tables, frozen columns, row counts matching the CSVs."""
    assert DB.exists()
    assert DB.stat().st_size > 0
    assert DB.stat().st_size < 1_000_000
    with sqlite3.connect(DB) as conn:
        tables = {
            row[0]
            for row in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")
        }
    assert tables == set(EXPECTED_COLUMNS)
    for table, columns in EXPECTED_COLUMNS.items():
        assert _columns(table) == columns, table
    with sqlite3.connect(DB) as conn:
        for table in EXPECTED_COLUMNS:
            count = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            csv_rows = len(pd.read_csv(PROCESSED / f"{table}.csv"))
            assert count == csv_rows, f"{table}: {count} != {csv_rows}"


def test_canonical_queries_return_expected_shapes() -> None:
    """Each of the 5 canonical queries returns the expected shape."""
    results = sql_queries.run_queries(DB)
    assert set(results) == {
        "borough_counts",
        "top_streets",
        "hourly_profile",
        "hotspot_cells",
        "factors",
    }
    assert len(results["borough_counts"]) == 6
    assert len(results["top_streets"]) == 10
    assert len(results["hourly_profile"]) == 48
    assert len(results["hotspot_cells"]) == 10
    assert len(results["factors"]) == 10


def test_sql_top_streets_match_csv_exactly() -> None:
    """SQL top-10 streets == top_streets.csv, exactly."""
    results = sql_queries.run_queries(DB)
    streets = pd.read_csv(PROCESSED / "top_streets.csv")
    sql_streets = results["top_streets"]
    assert sql_streets["on_street_name"].tolist() == streets["on_street_name"].tolist()
    assert sql_streets["crashes"].tolist() == streets["crashes"].tolist()
    assert (
        sql_streets["persons_injured"].tolist() == streets["persons_injured"].tolist()
    )


def test_sql_hotspot_cells_match_csv_within_tolerance() -> None:
    """SQL hotspot cells == hotspot_cells.csv: exact on counts, 0.001 on z-score."""
    results = sql_queries.run_queries(DB)
    cells = pd.read_csv(PROCESSED / "hotspot_cells.csv")
    sql_hot = results["hotspot_cells"]
    csv_hot = cells[cells["is_hotspot"] == 1].head(10)
    merged = csv_hot.merge(
        sql_hot, on=["cell_lat", "cell_lon"], suffixes=("_csv", "_sql")
    )
    assert len(merged) == len(sql_hot)
    assert (merged["crashes_csv"] == merged["crashes_sql"]).all()
    assert (merged["zscore_csv"] - merged["zscore_sql"]).abs().max() <= 0.001
    assert (merged["persons_injured_csv"] == merged["persons_injured_sql"]).all()
    assert (merged["persons_killed_csv"] == merged["persons_killed_sql"]).all()


def test_sql_borough_totals_sum_to_record_total() -> None:
    """SQL borough totals sum to the data_source.json total exactly."""
    results = sql_queries.run_queries(DB)
    record = json.loads((ROOT / "data" / "data_source.json").read_text())
    assert int(results["borough_counts"]["crashes"].sum()) == record["total_crashes"]


def test_sql_factors_match_csv_within_tolerance() -> None:
    """SQL factors == factors.csv within 0.01 on share."""
    results = sql_queries.run_queries(DB)
    factors = pd.read_csv(PROCESSED / "factors.csv")
    sql_factors = results["factors"]
    assert sql_factors["factor"].tolist() == factors["factor"].tolist()
    assert (sql_factors["share_pct"] - factors["share_pct"]).abs().max() <= 0.01
