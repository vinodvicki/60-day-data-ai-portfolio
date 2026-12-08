"""Day 31 — SQL scorecard over the SQLite ``pm25_daily`` table.

The site scorecard is produced by SQL as well as in pandas
(``src/data_pipeline.py: build_site_scorecard``); the two must agree
within tolerance (see ``tests/test_sql.py``). Coverage % needs the
expected-days constant (731) — it is passed as a SQL parameter, never
hard-coded inside the query string. No DuckDB dependency (plan.md §11.2).
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

SITE_SCORECARD_SQL = """
SELECT
    state_code,
    county_code,
    site_num,
    poc,
    MIN(city) AS city,
    COUNT(*) AS n,
    AVG(pm25_mean) AS mean_pm25,
    AVG(aqi) AS mean_aqi,
    SUM(CASE WHEN pm25_mean > 12.0 THEN 1 ELSE 0 END) AS exceed_gt12_days,
    SUM(CASE WHEN pm25_mean > 35.0 THEN 1 ELSE 0 END) AS exceed_gt35_days,
    SUM(CASE WHEN aqi <= 50 THEN 1 ELSE 0 END) AS days_good,
    SUM(CASE WHEN aqi BETWEEN 51 AND 100 THEN 1 ELSE 0 END) AS days_moderate,
    SUM(CASE WHEN aqi BETWEEN 101 AND 150 THEN 1 ELSE 0 END) AS days_usg,
    SUM(CASE WHEN aqi BETWEEN 151 AND 200 THEN 1 ELSE 0 END) AS days_unhealthy,
    SUM(CASE WHEN aqi BETWEEN 201 AND 300 THEN 1 ELSE 0 END) AS days_very_unhealthy,
    SUM(CASE WHEN aqi >= 301 THEN 1 ELSE 0 END) AS days_hazardous,
    SUM(CASE WHEN aqi >= 101 THEN 1 ELSE 0 END) AS usg_or_worse_days,
    100.0 * COUNT(*) / ? AS coverage_pct,
    100.0 * SUM(CASE WHEN observation_percent = 100.0 THEN 1 ELSE 0 END)
        / COUNT(*) AS full_days_pct,
    AVG(observation_percent) AS mean_observation_percent
FROM pm25_daily
GROUP BY state_code, county_code, site_num, poc
ORDER BY mean_pm25 DESC
"""

MONTHLY_SUMMARY_SQL = """
SELECT
    state_code,
    county_code,
    site_num,
    poc,
    CAST(strftime('%Y', date_local) AS INTEGER) AS year,
    CAST(strftime('%m', date_local) AS INTEGER) AS month,
    COUNT(*) AS n,
    AVG(pm25_mean) AS mean_pm25,
    AVG(aqi) AS mean_aqi
FROM pm25_daily
GROUP BY state_code, county_code, site_num, poc, year, month
ORDER BY state_code, county_code, site_num, poc, year, month
"""


def site_scorecard(conn: sqlite3.Connection, expected_days: int = 731) -> pd.DataFrame:
    """Site scorecard computed by SQL; columns match ``build_site_scorecard``.

    Only the columns the SQL query produces are returned (no YoY change —
    that needs a year split the single scorecard query does not carry);
    the test compares the common numeric columns against pandas.
    """
    frame = pd.read_sql_query(SITE_SCORECARD_SQL, conn, params=[expected_days])
    if frame.empty:
        return frame
    frame["mean_pm25"] = frame["mean_pm25"].round(2)
    frame["mean_aqi"] = frame["mean_aqi"].round(2)
    frame["coverage_pct"] = frame["coverage_pct"].round(2)
    frame["full_days_pct"] = frame["full_days_pct"].round(2)
    frame["mean_observation_percent"] = frame["mean_observation_percent"].round(2)
    return frame


def monthly_summary(conn: sqlite3.Connection) -> pd.DataFrame:
    """Per-site × year-month mean PM2.5 / AQI from SQL."""
    frame = pd.read_sql_query(MONTHLY_SUMMARY_SQL, conn)
    if frame.empty:
        return frame
    frame["mean_pm25"] = frame["mean_pm25"].round(2)
    frame["mean_aqi"] = frame["mean_aqi"].round(2)
    return frame


def build_database(daily: pd.DataFrame, db_path: Path) -> sqlite3.Connection:
    """Write ``daily`` to SQLite as ``pm25_daily`` and return a connection."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()
    conn = sqlite3.connect(db_path)
    daily.to_sql("pm25_daily", conn, index=False, if_exists="replace")
    return conn
