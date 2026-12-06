"""Day 29 — the five canonical SQL queries (plan §3.1).

These are the only SQL statements written anywhere in this day: the
notebook and the tests import these constants. Each query reads one
aggregate table in ``data/processed/crashes.sqlite``.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

SQL_BOROUGH_COUNTS = (
    "SELECT borough, crashes, persons_injured, persons_killed "
    "FROM borough_counts ORDER BY crashes DESC"
)

SQL_TOP_STREETS = (
    "SELECT on_street_name, borough, crashes, persons_injured, persons_killed "
    "FROM top_streets ORDER BY crashes DESC LIMIT 10"
)

SQL_HOURLY_PROFILE = (
    "SELECT hour_of_day, is_weekend, crashes FROM hourly_counts "
    "ORDER BY hour_of_day, is_weekend"
)

SQL_HOTSPOT_CELLS = (
    "SELECT cell_lat, cell_lon, crashes, persons_injured, persons_killed, "
    "zscore, top_street FROM hotspot_cells WHERE is_hotspot = 1 "
    "ORDER BY crashes DESC LIMIT 10"
)

SQL_FACTORS = (
    "SELECT factor, crashes, share_pct FROM factors " "ORDER BY crashes DESC LIMIT 10"
)

QUERIES: dict[str, str] = {
    "borough_counts": SQL_BOROUGH_COUNTS,
    "top_streets": SQL_TOP_STREETS,
    "hourly_profile": SQL_HOURLY_PROFILE,
    "hotspot_cells": SQL_HOTSPOT_CELLS,
    "factors": SQL_FACTORS,
}


def run_queries(db_path: Path) -> dict[str, pd.DataFrame]:
    """Run the five canonical queries against the SQLite DB."""
    import sqlite3

    results: dict[str, pd.DataFrame] = {}
    with sqlite3.connect(db_path) as conn:
        for name, sql in QUERIES.items():
            results[name] = pd.read_sql_query(sql, conn)
    return results
