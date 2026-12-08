"""Tests for the Day 31 SQL scorecard (SQLite, plan.md §5.9)."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd
import pytest

from src.data_pipeline import build_site_scorecard
from src.sql_queries import build_database, monthly_summary, site_scorecard

ROOT = Path(__file__).resolve().parents[1]
TOLERANCE = 0.05
KEY_COLUMNS = ["state_code", "county_code", "site_num", "poc"]


def _memory_conn(frame: pd.DataFrame) -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    frame.to_sql("pm25_daily", conn, index=False, if_exists="replace")
    return conn


def test_sql_scorecard_agrees_with_pandas(
    daily_frame: pd.DataFrame, sites_frame: pd.DataFrame
) -> None:
    """SQL scorecard equals the pandas scorecard within tolerance."""
    pandas_card = build_site_scorecard(daily_frame, sites_frame)
    conn = _memory_conn(daily_frame)
    sql_card = site_scorecard(conn)
    conn.close()
    merged = pandas_card.merge(sql_card, on=KEY_COLUMNS, suffixes=("_pd", "_sql"))
    assert len(merged) == 3
    for col in (
        "mean_pm25",
        "mean_aqi",
        "coverage_pct",
        "full_days_pct",
        "mean_observation_percent",
    ):
        pd.testing.assert_series_equal(
            merged[f"{col}_sql"],
            merged[f"{col}_pd"],
            check_names=False,
            check_exact=False,
            rtol=TOLERANCE,
            atol=TOLERANCE,
        )
    for col in (
        "exceed_gt12_days",
        "exceed_gt35_days",
        "days_good",
        "days_moderate",
        "days_usg",
        "usg_or_worse_days",
    ):
        pd.testing.assert_series_equal(
            merged[f"{col}_sql"], merged[f"{col}_pd"], check_names=False
        )
    pd.testing.assert_series_equal(
        merged["n"],
        merged["observed_days"],
        check_names=False,
    )


def test_build_database_writes_pm25_daily_table(
    tmp_path: Path, daily_frame: pd.DataFrame
) -> None:
    """build_database writes a readable SQLite file with pm25_daily."""
    db_path = tmp_path / "test.db"
    conn = build_database(daily_frame, db_path)
    assert db_path.exists()
    count = conn.execute("SELECT COUNT(*) FROM pm25_daily").fetchone()[0]
    assert count == len(daily_frame)
    conn.close()


def test_monthly_summary_sql_matches_pandas(
    daily_frame: pd.DataFrame, sites_frame: pd.DataFrame
) -> None:
    """Monthly-summary SQL returns year-month means matching pandas."""
    from src.data_pipeline import build_monthly_summary

    pandas_monthly = build_monthly_summary(daily_frame, sites_frame)
    pandas_monthly = pandas_monthly[pandas_monthly["year"] != "pooled"]
    conn = _memory_conn(daily_frame)
    sql_monthly = monthly_summary(conn)
    conn.close()
    # SQL monthly carries site keys, not city names — attach the plan city.
    sql_monthly = sql_monthly.merge(
        sites_frame[KEY_COLUMNS + ["city"]], on=KEY_COLUMNS, how="left"
    )
    merged = pandas_monthly.merge(
        sql_monthly, on=["city", "year", "month"], suffixes=("_pd", "_sql")
    )
    assert len(merged) == len(pandas_monthly)
    pd.testing.assert_series_equal(
        merged["mean_pm25_sql"],
        merged["mean_pm25_pd"],
        check_names=False,
        check_exact=False,
        rtol=TOLERANCE,
        atol=TOLERANCE,
    )
    pd.testing.assert_series_equal(merged["n_sql"], merged["n_pd"], check_names=False)


def test_sql_runs_against_committed_sqlite() -> None:
    """SQL scorecard runs against the committed pm25.sqlite schema."""
    db_path = ROOT / "data" / "processed" / "pm25.sqlite"
    if not db_path.exists():
        pytest.skip("pm25.sqlite not built yet")
    with sqlite3.connect(db_path) as conn:
        card = site_scorecard(conn)
        monthly = monthly_summary(conn)
    assert len(card) == 12
    assert (card["n"] > 0).all()
    assert set(card["city"]) <= {
        "San Francisco",
        "Oakland",
        "San Jose",
        "Sacramento",
        "Stockton",
        "Fresno",
        "Bakersfield",
        "Los Angeles",
        "Long Beach",
        "Rubidoux",
        "San Bernardino",
        "San Diego",
    }
    assert not monthly.empty
    daily = pd.read_csv(ROOT / "data" / "processed" / "pm25_daily.csv")
    assert int(monthly["n"].sum()) == len(daily)


def test_dashboard_sql_query_runs_against_committed_sqlite() -> None:
    """Regression: the dashboard's SQL-backed scorecard query must run.

    The app selects ``observed_days AS n`` from the ``site_scorecard``
    table; an earlier version selected a bare ``n`` column that does not
    exist, crashing the dashboard below the scorecard (caught by the
    smoke screenshot, invisible to pytest).
    """
    db_path = ROOT / "data" / "processed" / "pm25.sqlite"
    if not db_path.exists():
        pytest.skip("pm25.sqlite not built yet")
    with sqlite3.connect(db_path) as conn:
        card = pd.read_sql_query(
            "SELECT city, observed_days AS n, mean_pm25, mean_aqi, "
            "exceed_gt12_days, exceed_gt35_days, coverage_pct "
            "FROM site_scorecard ORDER BY mean_pm25 DESC",
            conn,
        )
    assert len(card) == 12
    assert card.iloc[0]["city"] == "Bakersfield"
    assert card.iloc[-1]["city"] == "Oakland"
    assert (card["n"] > 0).all()
