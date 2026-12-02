"""Day 25 — Student Performance Analytics: canonical SQL queries.

Exactly four queries (plan §3.1). The notebook runs them live against
``data/processed/students.sqlite``; the pipeline verifies the SQL
results match the CSV summaries exactly. No other SQL is written
anywhere — import these constants instead of inventing queries.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

SQL_PASS_BY_SUBJECT = """
SELECT subject,
       COUNT(*) AS n,
       AVG(G3) AS mean_g3,
       SUM(CASE WHEN G3 >= 10 THEN 1 ELSE 0 END) * 1.0 / COUNT(*) AS pass_rate
FROM students
GROUP BY subject
"""

SQL_MEAN_BY_STUDYTIME = """
SELECT studytime,
       COUNT(*) AS n,
       AVG(G3) AS mean_g3
FROM students
GROUP BY studytime
ORDER BY studytime
"""

SQL_MEAN_BY_FAILURES = """
SELECT failures,
       COUNT(*) AS n,
       AVG(G3) AS mean_g3
FROM students
GROUP BY failures
ORDER BY failures
"""

SQL_AT_RISK_BY_SUBJECT = """
SELECT subject,
       COUNT(*) AS n_at_risk
FROM students
WHERE G3 < 10 OR (G2 < 10 AND absences >= 10) OR failures >= 2
GROUP BY subject
"""

QUERIES: dict[str, str] = {
    "pass_by_subject": SQL_PASS_BY_SUBJECT,
    "mean_by_studytime": SQL_MEAN_BY_STUDYTIME,
    "mean_by_failures": SQL_MEAN_BY_FAILURES,
    "at_risk_by_subject": SQL_AT_RISK_BY_SUBJECT,
}


def run_queries(db_path: Path) -> dict[str, pd.DataFrame]:
    """Run the four canonical queries against the students SQLite DB."""
    import sqlite3

    results: dict[str, pd.DataFrame] = {}
    with sqlite3.connect(db_path) as conn:
        for name, sql in QUERIES.items():
            results[name] = pd.read_sql_query(sql, conn)
    return results
