"""Day 37 — SQL Q1-Q6 over the processed CSVs (plan §5.1).

Stdlib ``sqlite3`` in-memory; each query has a pandas twin built on
``affordability_metrics`` and parity is cross-checked in
``tests/test_sql.py`` (counts exact, ratios tolerance 1e-6). Ratios are
screening ratios, not mortgage affordability; state and metro
geographies are queried separately, never jointly ranked.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

import pandas as pd

try:
    from src import affordability_metrics as am
except ImportError:  # pragma: no cover - direct script execution
    import sys

    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from src import affordability_metrics as am

TABLES: dict[str, str] = {
    "state_affordability_annual": "state_affordability_annual.csv",
    "metro_price_to_rent_monthly": "metro_price_to_rent_monthly.csv",
    "fhfa_growth_crosscheck": "fhfa_growth_crosscheck.csv",
}

QUERIES: dict[str, str] = {
    "Q1": """
        SELECT state, state_abbr, year, price_to_income,
               rent_to_income_pct, price_to_rent_state,
               RANK() OVER (ORDER BY price_to_income DESC) AS rank
        FROM state_affordability_annual
        WHERE year = 2025
        ORDER BY price_to_income DESC, state_abbr ASC
    """,
    "Q2": """
        SELECT a.state, a.state_abbr,
               a.price_to_income AS price_to_income_2021,
               b.price_to_income AS price_to_income_2025,
               b.price_to_income - a.price_to_income AS change_years,
               100.0 * (b.price_to_income / a.price_to_income - 1.0)
                   AS change_pct,
               b.rent_to_income_pct - a.rent_to_income_pct
                   AS rent_to_income_change_pp
        FROM state_affordability_annual a
        JOIN state_affordability_annual b
          ON b.state_abbr = a.state_abbr AND b.year = 2025
        WHERE a.year = 2021
        ORDER BY change_pct DESC, a.state_abbr ASC
    """,
    "Q3": """
        WITH medians AS (
            SELECT
                (SELECT price_to_income FROM state_affordability_annual
                 WHERE year = 2025 ORDER BY price_to_income, state_abbr
                 LIMIT 1 OFFSET 25) AS median_pti,
                (SELECT rent_to_income_pct FROM state_affordability_annual
                 WHERE year = 2025 ORDER BY rent_to_income_pct, state_abbr
                 LIMIT 1 OFFSET 25) AS median_rti
        )
        SELECT s.state, s.state_abbr, s.price_to_income,
               s.rent_to_income_pct
        FROM state_affordability_annual s, medians m
        WHERE s.year = 2025
          AND s.price_to_income > m.median_pti
          AND s.rent_to_income_pct > m.median_rti
        ORDER BY s.price_to_income DESC, s.state_abbr ASC
    """,
    "Q4": """
        WITH first_month AS (
            SELECT region_id, price_to_rent AS ptr_2015_01
            FROM metro_price_to_rent_monthly WHERE month = '2015-01'
        ),
        latest AS (
            SELECT * FROM metro_price_to_rent_monthly
            WHERE month = (SELECT MAX(month) FROM metro_price_to_rent_monthly)
              AND metro != 'United States'
        )
        SELECT l.metro, l.month AS latest_month, l.price_to_rent,
               f.ptr_2015_01 AS price_to_rent_2015_01,
               100.0 * (l.price_to_rent / f.ptr_2015_01 - 1.0)
                   AS change_since_2015_pct,
               RANK() OVER (ORDER BY l.price_to_rent DESC) AS rank
        FROM latest l JOIN first_month f ON f.region_id = l.region_id
        ORDER BY l.price_to_rent DESC, l.metro ASC
    """,
    "Q5": """
        SELECT year,
            (SELECT price_to_income FROM state_affordability_annual i
             WHERE i.year = o.year ORDER BY price_to_income, state_abbr
             LIMIT 1 OFFSET 25) AS median_price_to_income,
            (SELECT rent_to_income_pct FROM state_affordability_annual i
             WHERE i.year = o.year ORDER BY rent_to_income_pct, state_abbr
             LIMIT 1 OFFSET 25) AS median_rent_to_income_pct
        FROM (SELECT DISTINCT year FROM state_affordability_annual) o
        ORDER BY year ASC
    """,
    "Q6": """
        SELECT state, state_abbr, fhfa_growth_2021_2025_pct,
               zhvi_growth_2021_2025_pct, gap_2021_2025_pp
        FROM fhfa_growth_crosscheck
        WHERE flavour = 'purchase-only'
        ORDER BY gap_2021_2025_pp DESC, state_abbr ASC
    """,
}


def project_root() -> Path:
    """Day folder root, resolved from this file."""
    return Path(__file__).resolve().parents[1]


def load_database(root: Path | None = None) -> sqlite3.Connection:
    """In-memory SQLite loaded from the processed CSVs."""
    base = (root or project_root()) / "data" / "processed"
    connection = sqlite3.connect(":memory:")
    for table, filename in TABLES.items():
        frame = pd.read_csv(base / filename)
        frame.to_sql(table, connection, index=False)
    return connection


def run_query(query_id: str, root: Path | None = None) -> pd.DataFrame:
    """Run one of Q1-Q6 and return a DataFrame."""
    if query_id not in QUERIES:
        raise KeyError(f"unknown query {query_id!r}; expected {sorted(QUERIES)}")
    connection = load_database(root)
    try:
        return pd.read_sql_query(QUERIES[query_id], connection)
    finally:
        connection.close()


def run_all(root: Path | None = None) -> dict[str, pd.DataFrame]:
    """Run Q1-Q6 against one database connection."""
    connection = load_database(root)
    try:
        return {
            query_id: pd.read_sql_query(sql, connection)
            for query_id, sql in QUERIES.items()
        }
    finally:
        connection.close()


# ----------------------------------------------------------------------
# Pandas twins (parity-checked in tests)
# ----------------------------------------------------------------------


def _processed(root: Path | None, name: str) -> pd.DataFrame:
    base = (root or project_root()) / "data" / "processed"
    return pd.read_csv(base / name)


def pandas_q1(root: Path | None = None) -> pd.DataFrame:
    """Twin of Q1: 2025 state ranking by price-to-income."""
    panel = _processed(root, "state_affordability_annual.csv")
    ranked = am.ranked_latest_year(panel, 2025)
    return ranked[
        [
            "state",
            "state_abbr",
            "year",
            "price_to_income",
            "rent_to_income_pct",
            "price_to_rent_state",
            "rank",
        ]
    ].reset_index(drop=True)


def pandas_q2(root: Path | None = None) -> pd.DataFrame:
    """Twin of Q2: 2021 vs 2025 ratio change per state."""
    panel = _processed(root, "state_affordability_annual.csv")
    early = panel[panel["year"] == 2021].set_index("state_abbr")
    late = panel[panel["year"] == 2025].set_index("state_abbr")
    out = pd.DataFrame(
        {
            "state": late["state"],
            "price_to_income_2021": early["price_to_income"],
            "price_to_income_2025": late["price_to_income"],
            "rent_to_income_change_pp": (
                late["rent_to_income_pct"] - early["rent_to_income_pct"]
            ),
        }
    ).reset_index()
    out["change_years"] = out["price_to_income_2025"] - out["price_to_income_2021"]
    out["change_pct"] = [
        am.growth_pct(a, b)
        for a, b in zip(
            out["price_to_income_2021"], out["price_to_income_2025"], strict=True
        )
    ]
    out = out.sort_values(
        ["change_pct", "state_abbr"], ascending=[False, True], kind="mergesort"
    ).reset_index(drop=True)
    return out[
        [
            "state",
            "state_abbr",
            "price_to_income_2021",
            "price_to_income_2025",
            "change_years",
            "change_pct",
            "rent_to_income_change_pp",
        ]
    ]


def pandas_q3(root: Path | None = None) -> pd.DataFrame:
    """Twin of Q3: above the 2025 median on both ratios."""
    panel = _processed(root, "state_affordability_annual.csv")
    sub = panel[panel["year"] == 2025]
    median_pti = am.median_of_states(sub["price_to_income"])
    median_rti = am.median_of_states(sub["rent_to_income_pct"])
    out = sub[
        (sub["price_to_income"] > median_pti) & (sub["rent_to_income_pct"] > median_rti)
    ].sort_values(
        ["price_to_income", "state_abbr"],
        ascending=[False, True],
        kind="mergesort",
    )
    return out[
        ["state", "state_abbr", "price_to_income", "rent_to_income_pct"]
    ].reset_index(drop=True)


def pandas_q4(root: Path | None = None) -> pd.DataFrame:
    """Twin of Q4: metro price-to-rent latest ranking + change since 2015."""
    monthly = _processed(root, "metro_price_to_rent_monthly.csv")
    latest_month = str(monthly["month"].max())
    first = monthly[monthly["month"] == "2015-01"].set_index("region_id")[
        "price_to_rent"
    ]
    latest = monthly[
        (monthly["month"] == latest_month) & (monthly["metro"] != "United States")
    ].copy()
    latest["price_to_rent_2015_01"] = latest["region_id"].map(first)
    latest["change_since_2015_pct"] = [
        am.growth_pct(a, b)
        for a, b in zip(
            latest["price_to_rent_2015_01"], latest["price_to_rent"], strict=True
        )
    ]
    latest = latest.sort_values(
        ["price_to_rent", "metro"], ascending=[False, True], kind="mergesort"
    ).reset_index(drop=True)
    latest["rank"] = range(1, len(latest) + 1)
    latest["latest_month"] = latest_month
    return latest[
        [
            "metro",
            "latest_month",
            "price_to_rent",
            "price_to_rent_2015_01",
            "change_since_2015_pct",
            "rank",
        ]
    ]


def pandas_q5(root: Path | None = None) -> pd.DataFrame:
    """Twin of Q5: median-state ratios by year."""
    panel = _processed(root, "state_affordability_annual.csv")
    rows: list[dict[str, Any]] = []
    for year in sorted(panel["year"].unique()):
        sub = panel[panel["year"] == year]
        rows.append(
            {
                "year": int(year),
                "median_price_to_income": am.median_of_states(sub["price_to_income"]),
                "median_rent_to_income_pct": am.median_of_states(
                    sub["rent_to_income_pct"]
                ),
            }
        )
    return pd.DataFrame(rows)


def pandas_q6(root: Path | None = None) -> pd.DataFrame:
    """Twin of Q6: FHFA vs ZHVI growth gaps, purchase-only flavour."""
    crosscheck = _processed(root, "fhfa_growth_crosscheck.csv")
    out = crosscheck[crosscheck["flavour"] == "purchase-only"].sort_values(
        ["gap_2021_2025_pp", "state_abbr"],
        ascending=[False, True],
        kind="mergesort",
    )
    return out[
        [
            "state",
            "state_abbr",
            "fhfa_growth_2021_2025_pct",
            "zhvi_growth_2021_2025_pct",
            "gap_2021_2025_pp",
        ]
    ].reset_index(drop=True)


PANDAS_TWINS: dict[str, Any] = {
    "Q1": pandas_q1,
    "Q2": pandas_q2,
    "Q3": pandas_q3,
    "Q4": pandas_q4,
    "Q5": pandas_q5,
    "Q6": pandas_q6,
}
