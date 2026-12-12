"""Day 35 — SQL associational cancellation-rate tables (stdlib sqlite3).

Q1-Q6 compute the observed did-not-stay rate by one dimension each, with
slice n always printed. Association only — no causal reading (plan Q1).
A pandas parity test cross-checks every query.
"""

from __future__ import annotations

import sqlite3

import pandas as pd

# dimension label -> SQL expression over the bookings table
QUERIES: dict[str, str] = {
    "Q1_deposit_type": "deposit_type",
    "Q2_lead_time_band": (
        "CASE WHEN lead_time <= 7 THEN '0-7' "
        "WHEN lead_time <= 30 THEN '8-30' "
        "WHEN lead_time <= 90 THEN '31-90' "
        "WHEN lead_time <= 180 THEN '91-180' "
        "WHEN lead_time <= 365 THEN '181-365' ELSE '366+' END"
    ),
    "Q3_distribution_channel": "distribution_channel",
    "Q4_market_segment": "market_segment",
    "Q5_customer_type": "customer_type",
    "Q6_repeat_guest": (
        "CASE WHEN is_repeated_guest = 1 THEN 'repeat guest' "
        "ELSE 'not repeat / no profile' END"
    ),
}

_SQL_COLUMNS: list[str] = [
    "is_canceled",
    "lead_time",
    "deposit_type",
    "distribution_channel",
    "market_segment",
    "customer_type",
    "is_repeated_guest",
]


def cancellation_rates_sql(frame: pd.DataFrame) -> pd.DataFrame:
    """Run Q1-Q6 in in-memory sqlite; return one long table."""
    connection = sqlite3.connect(":memory:")
    try:
        frame[_SQL_COLUMNS].to_sql("bookings", connection, index=False)
        parts: list[pd.DataFrame] = []
        for query_id, expression in QUERIES.items():
            sql = (
                f"SELECT {expression} AS category, COUNT(*) AS n, "
                "SUM(is_canceled) AS did_not_stay, "
                "AVG(is_canceled) AS rate "
                "FROM bookings GROUP BY category ORDER BY category"
            )
            part = pd.read_sql_query(sql, connection)
            part.insert(0, "dimension", query_id)
            parts.append(part)
    finally:
        connection.close()
    return pd.concat(parts, ignore_index=True)


def cancellation_rates_pandas(frame: pd.DataFrame) -> pd.DataFrame:
    """Pandas twin of Q1-Q6 for the parity test (same long-table shape)."""
    work = frame.copy()
    work["Q1_deposit_type"] = work["deposit_type"]
    work["Q2_lead_time_band"] = work["lead_time_band"]
    work["Q3_distribution_channel"] = work["distribution_channel"]
    work["Q4_market_segment"] = work["market_segment"]
    work["Q5_customer_type"] = work["customer_type"]
    work["Q6_repeat_guest"] = work["is_repeated_guest"].map(
        {1: "repeat guest", 0: "not repeat / no profile"}
    )
    parts: list[pd.DataFrame] = []
    for query_id in QUERIES:
        part = (
            work.groupby(query_id, sort=True)
            .agg(
                n=("is_canceled", "size"),
                did_not_stay=("is_canceled", "sum"),
                rate=("is_canceled", "mean"),
            )
            .reset_index()
            .rename(columns={query_id: "category"})
        )
        part.insert(0, "dimension", query_id)
        parts.append(part)
    return pd.concat(parts, ignore_index=True)
