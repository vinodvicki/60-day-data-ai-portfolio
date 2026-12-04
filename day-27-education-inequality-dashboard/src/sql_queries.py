"""Day 27 — Education Inequality Dashboard: canonical SQL queries.

Exactly five queries (plan §3.1). The notebook runs them live against
``data/processed/district_panel.sqlite``; the pipeline verifies the
SQL results match the CSV summaries within tolerance. No other SQL is
written anywhere — import these constants instead of inventing queries.
Money is stored as INTEGER dollars and every rate/share as INTEGER
hundredths of a percent (``*_bp``), so the queries divide by 100.0.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

SQL_PANEL_BY_STATE = """
SELECT state,
       COUNT(*) AS n
FROM district_panel
GROUP BY state
ORDER BY state
"""

SQL_FUNDING_BY_STATE = """
SELECT state,
       AVG(funding_per_pupil) AS mean_funding_per_pupil
FROM district_panel
GROUP BY state
ORDER BY state
"""

SQL_GRAD_BY_POVERTY_BAND = """
SELECT poverty_band,
       SUM(grad_rate_bp * cohort_num) / SUM(cohort_num) / 100.0
           AS grad_rate_w_pct
FROM district_panel
GROUP BY poverty_band
ORDER BY poverty_band
"""

SQL_GRAD_BY_QUINTILE = """
SELECT funding_quintile,
       SUM(grad_rate_bp * cohort_num) / SUM(cohort_num) / 100.0
           AS grad_rate_w_pct
FROM district_panel
GROUP BY funding_quintile
ORDER BY funding_quintile
"""

SQL_ECON_GAP_BY_STATE = """
SELECT state,
       AVG(econ_gap_bp) / 100.0 AS mean_econ_gap_pct
FROM district_panel
WHERE econ_gap_bp IS NOT NULL
GROUP BY state
ORDER BY state
"""

QUERIES: dict[str, str] = {
    "panel_by_state": SQL_PANEL_BY_STATE,
    "funding_by_state": SQL_FUNDING_BY_STATE,
    "grad_by_poverty_band": SQL_GRAD_BY_POVERTY_BAND,
    "grad_by_quintile": SQL_GRAD_BY_QUINTILE,
    "econ_gap_by_state": SQL_ECON_GAP_BY_STATE,
}


def run_queries(db_path: Path) -> dict[str, pd.DataFrame]:
    """Run the five canonical queries against the district-panel SQLite DB."""
    results: dict[str, pd.DataFrame] = {}
    with sqlite3.connect(db_path) as conn:
        for name, sql in QUERIES.items():
            results[name] = pd.read_sql_query(sql, conn)
    return results
