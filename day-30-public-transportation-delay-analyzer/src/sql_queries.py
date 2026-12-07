"""Day 30 — SQL scorecard over the SQLite ``predictions`` table.

The route scorecard is produced by SQL as well as in pandas
(``src/data_pipeline.py: build_route_scorecard``); the two must agree
within tolerance (see ``tests/test_sql.py``).

p90 has no built-in percentile in SQLite, so the SQL query returns the
per-route delay arrays (as a comma-joined string) and the percentile is
computed in Python with the same linear-interpolation definition pandas
uses (``numpy.percentile``, default method). No DuckDB dependency.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import numpy as np
import pandas as pd

ROUTE_SCORECARD_SQL = """
SELECT
    route,
    COUNT(*) AS n,
    AVG(delay_minutes) AS mean_delay_min,
    SUM(CASE WHEN delay_minutes >= -1.0 AND delay_minutes <= 5.0 THEN 1 ELSE 0 END)
        * 100.0 / COUNT(*) AS on_time_pct,
    SUM(CASE WHEN delay_minutes >= -3.0 AND delay_minutes <= 3.0 THEN 1 ELSE 0 END)
        * 100.0 / COUNT(*) AS on_time_pct_strict_3min,
    AVG(ABS(delay_minutes)) AS mean_abs_delay_min,
    SUM(CASE WHEN delay_minutes > 5.0 THEN 1 ELSE 0 END)
        * 100.0 / COUNT(*) AS pct_late,
    SUM(CASE WHEN delay_minutes > 10.0 THEN 1 ELSE 0 END)
        * 100.0 / COUNT(*) AS pct_severely_late,
    GROUP_CONCAT(delay_minutes) AS delays
FROM predictions
WHERE delay_minutes IS NOT NULL
GROUP BY route
ORDER BY route
"""

STOP_SUMMARY_SQL = """
SELECT
    stop_id,
    stop_name,
    route,
    COUNT(*) AS n,
    AVG(delay_minutes) AS mean_delay_min,
    SUM(CASE WHEN delay_minutes >= -1.0 AND delay_minutes <= 5.0 THEN 1 ELSE 0 END)
        * 100.0 / COUNT(*) AS on_time_pct
FROM predictions
WHERE delay_minutes IS NOT NULL
GROUP BY stop_id, stop_name, route
ORDER BY mean_delay_min DESC
"""


def _percentile(values: list[float], q: float) -> float:
    """Linear-interpolation percentile, matching ``pandas.Series.quantile``."""
    return float(np.percentile(np.asarray(values, dtype=float), q * 100.0))


def route_scorecard(conn: sqlite3.Connection) -> pd.DataFrame:
    """Route reliability scorecard computed by SQL (+ Python p90/p95).

    Columns match ``build_route_scorecard`` so the two can be compared
    directly, including the reliability score (same formula, plan §2.2).
    """
    frame = pd.read_sql_query(ROUTE_SCORECARD_SQL, conn)
    rows: list[dict[str, object]] = []
    for _, row in frame.iterrows():
        delays = [float(v) for v in str(row["delays"]).split(",")]
        delays_sorted = sorted(delays)
        median = float(np.median(np.asarray(delays_sorted, dtype=float)))
        p90 = _percentile(delays_sorted, 0.90)
        p95 = _percentile(delays_sorted, 0.95)
        on_time_pct = float(row["on_time_pct"])
        mean_abs = float(row["mean_abs_delay_min"])
        score = (
            0.5 * on_time_pct
            + 0.3 * max(0.0, 100.0 - 10.0 * mean_abs)
            + 0.2 * max(0.0, 100.0 - 5.0 * p90)
        )
        rows.append(
            {
                "route": row["route"],
                "n": int(row["n"]),
                "on_time_pct": round(on_time_pct, 2),
                "on_time_pct_strict_3min": round(
                    float(row["on_time_pct_strict_3min"]), 2
                ),
                "mean_delay_min": round(float(row["mean_delay_min"]), 3),
                "median_delay_min": round(median, 3),
                "p90_delay_min": round(p90, 3),
                "p95_delay_min": round(p95, 3),
                "mean_abs_delay_min": round(mean_abs, 3),
                "pct_late": round(float(row["pct_late"]), 2),
                "pct_severely_late": round(float(row["pct_severely_late"]), 2),
                "reliability_score": round(score, 2),
            }
        )
    scorecard = pd.DataFrame(rows)
    if not scorecard.empty:
        scorecard = scorecard.sort_values(
            "reliability_score", ascending=False, kind="stable"
        ).reset_index(drop=True)
    return scorecard


def stop_summary(conn: sqlite3.Connection, min_n: int = 5) -> pd.DataFrame:
    """Per-stop delay summary from SQL; stops with n < ``min_n`` flagged."""
    frame = pd.read_sql_query(STOP_SUMMARY_SQL, conn)
    if frame.empty:
        return frame
    frame["mean_delay_min"] = frame["mean_delay_min"].round(3)
    frame["on_time_pct"] = frame["on_time_pct"].round(2)
    frame["low_n"] = frame["n"] < min_n
    return frame


def build_database(predictions: pd.DataFrame, db_path: Path) -> sqlite3.Connection:
    """Write ``predictions`` to SQLite and return an open connection."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()
    frame = predictions.copy()
    frame["scheduled_time"] = frame["scheduled_time"].astype(str)
    frame["predicted_time"] = frame["predicted_time"].astype(str)
    conn = sqlite3.connect(db_path)
    frame.to_sql("predictions", conn, index=False, if_exists="replace")
    return conn
