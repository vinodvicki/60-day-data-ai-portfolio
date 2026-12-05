"""Day 28 — Taxi Demand Hotspot Prediction: canonical SQL queries.

The 5 canonical queries from plan §3.1, as string constants. No other
SQL is written anywhere — the notebook and the tests import these
constants. The pipeline verifies the SQL results match the CSV
summaries within tolerance (exact for counts, 0.01 for rates/means).
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

SQL_ZONES_BY_BOROUGH = """
SELECT borough, COUNT(*) AS n_zones
FROM zones
GROUP BY borough
"""

SQL_TOP_ZONES = """
SELECT location_id, SUM(pickups) AS total_pickups
FROM zone_hour
GROUP BY location_id
ORDER BY SUM(pickups) DESC
LIMIT 10
"""

SQL_HOURLY_PROFILE = """
SELECT hour_of_day, AVG(pickups) AS mean_pickups_per_zone_hour
FROM zone_hour
GROUP BY hour_of_day
"""

# Citywide-total variant of the hourly profile (the query above
# averages zone-hours, so the notebook also runs this one and states
# which one it shows).
SQL_HOURLY_PROFILE_CITYWIDE = """
SELECT hour_of_day, SUM(pickups) / 30.0 AS mean_citywide_pickups
FROM zone_hour
GROUP BY hour_of_day
"""

SQL_FORECAST_METRICS = """
SELECT location_id, method, mae, rmse, bias
FROM metrics
ORDER BY mae
"""

SQL_HOTSPOT_HOURS = """
SELECT location_id, COUNT(*) AS hotspot_hours
FROM zone_hour
WHERE zscore >= 2.0 AND pickups >= 50
GROUP BY location_id
ORDER BY COUNT(*) DESC
LIMIT 10
"""

QUERIES: dict[str, str] = {
    "zones_by_borough": SQL_ZONES_BY_BOROUGH,
    "top_zones": SQL_TOP_ZONES,
    "hourly_profile": SQL_HOURLY_PROFILE,
    "forecast_metrics": SQL_FORECAST_METRICS,
    "hotspot_hours": SQL_HOTSPOT_HOURS,
}


def run_queries(db_path: Path) -> dict[str, pd.DataFrame]:
    """Run the 5 canonical queries against the SQLite DB."""
    import sqlite3

    results: dict[str, pd.DataFrame] = {}
    with sqlite3.connect(db_path) as conn:
        for name, sql in QUERIES.items():
            results[name] = pd.read_sql_query(sql, conn)
    return results
