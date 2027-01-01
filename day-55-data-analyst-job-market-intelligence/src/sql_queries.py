"""Three documented SQL queries over the committed CSVs (plan 4.6).

Stdlib ``sqlite3`` only. The queries are a reproducibility cross-check
of the pandas tables, not a second source of truth; they are documented
verbatim in ``docs/sql_queries.md`` and executed in the notebook.
"""

from __future__ import annotations

import csv
import sqlite3
from pathlib import Path

import pandas as pd

QUERIES: dict[str, str] = {
    "top_universe_skills": """
SELECT skill, CAST(mentions AS INTEGER) AS mentions,
       CAST(denominator AS INTEGER) AS denominator,
       CAST(share AS REAL) AS share,
       CAST(ci_low AS REAL) AS ci_low,
       CAST(ci_high AS REAL) AS ci_high
FROM skill_summary
WHERE scope = 'universe'
ORDER BY CAST(share AS REAL) DESC, CAST(mentions AS INTEGER) DESC, skill ASC
LIMIT 15
""".strip(),
    "analyst_family_gap_ranking": """
SELECT CAST(g.gap_rank AS INTEGER) AS gap_rank, g.skill,
       p.profile_level,
       CAST(g.analyst_family_mentions AS INTEGER) AS mentions,
       CAST(g.analyst_family_denominator AS INTEGER) AS denominator,
       CAST(g.analyst_family_share AS REAL) AS share,
       CAST(g.analyst_family_ci_low AS REAL) AS ci_low,
       CAST(g.analyst_family_ci_high AS REAL) AS ci_high
FROM gap_briefing AS g
JOIN reference_profile AS p ON p.skill = g.skill
WHERE g.gap_rank <> ''
ORDER BY CAST(g.gap_rank AS INTEGER) ASC
""".strip(),
    "geo_eligibility_shares": """
SELECT geo_token, CAST(n_postings AS INTEGER) AS n_postings,
       CAST(denominator AS INTEGER) AS denominator,
       CAST(share AS REAL) AS share,
       CAST(ci_low AS REAL) AS ci_low,
       CAST(ci_high AS REAL) AS ci_high
FROM geo_summary
ORDER BY CAST(n_postings AS INTEGER) DESC, geo_token ASC
""".strip(),
}

_PROCESSED_TABLES = [
    "postings",
    "posting_skills",
    "role_summary",
    "skill_summary",
    "skill_cooccurrence",
    "geo_summary",
    "salary_summary",
    "gap_briefing",
    "data_quality",
]


def _load_csv(conn: sqlite3.Connection, table: str, path: Path) -> None:
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.reader(handle)
        header = next(reader)
        rows = list(reader)
    columns = ", ".join(f'"{name}" TEXT' for name in header)
    conn.execute(f'CREATE TABLE "{table}" ({columns})')
    placeholders = ", ".join("?" for _ in header)
    conn.executemany(f'INSERT INTO "{table}" VALUES ({placeholders})', rows)


def load_tables_to_sqlite(processed_dir: Path) -> sqlite3.Connection:
    """Load processed CSVs (plus input CSVs beside them) into sqlite."""
    conn = sqlite3.connect(":memory:")
    for table in _PROCESSED_TABLES:
        path = processed_dir / f"{table}.csv"
        if path.exists():
            _load_csv(conn, table, path)
    for table in ("lexicon", "reference_profile"):
        path = processed_dir.parent / f"{table}.csv"
        if path.exists():
            _load_csv(conn, table, path)
    conn.commit()
    return conn


def run_named_query(conn: sqlite3.Connection, name: str) -> pd.DataFrame:
    """Run one of the three named queries and return a DataFrame."""
    if name not in QUERIES:
        raise KeyError(f"unknown query {name!r}; choose from {sorted(QUERIES)}")
    return pd.read_sql_query(QUERIES[name], conn)
