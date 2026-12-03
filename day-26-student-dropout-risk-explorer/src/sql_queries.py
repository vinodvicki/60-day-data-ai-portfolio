"""Day 26 — Student Dropout Risk Explorer: canonical SQL queries.

Exactly four queries (plan §3.1). The notebook runs them live against
``data/processed/students.sqlite``; the pipeline verifies the SQL
results match the CSV summaries exactly. No other SQL is written
anywhere — import these constants instead of inventing queries.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

SQL_TARGET_DIST = """
SELECT Target AS target,
       COUNT(*) AS n
FROM students
GROUP BY Target
"""

SQL_DROPOUT_BY_GENDER = """
SELECT Gender AS gender,
       COUNT(*) AS n,
       AVG(dropout) AS dropout_rate
FROM students
GROUP BY Gender
"""

SQL_DROPOUT_BY_SCHOLARSHIP = """
SELECT "Scholarship holder" AS scholarship,
       COUNT(*) AS n,
       AVG(dropout) AS dropout_rate
FROM students
GROUP BY "Scholarship holder"
"""

SQL_DROPOUT_BY_AGE_BAND = """
SELECT age_band,
       COUNT(*) AS n,
       AVG(dropout) AS dropout_rate
FROM students
GROUP BY age_band
ORDER BY age_band
"""

QUERIES: dict[str, str] = {
    "target_dist": SQL_TARGET_DIST,
    "dropout_by_gender": SQL_DROPOUT_BY_GENDER,
    "dropout_by_scholarship": SQL_DROPOUT_BY_SCHOLARSHIP,
    "dropout_by_age_band": SQL_DROPOUT_BY_AGE_BAND,
}


def run_queries(db_path: Path) -> dict[str, pd.DataFrame]:
    """Run the four canonical queries against the students SQLite DB."""
    results: dict[str, pd.DataFrame] = {}
    with sqlite3.connect(db_path) as conn:
        for name, sql in QUERIES.items():
            results[name] = pd.read_sql_query(sql, conn)
    return results
