"""Day 36 — SQL Q1-Q8 (plan §5.1) with pandas parity.

Stdlib sqlite3, in-memory over the slim extract. Every query filters the
§2.2-eligible realised population unless stated and returns booking n and
room-nights with every ADR. Median ADR is pandas-only (medians do not
aggregate); standardised channel parity is pandas-only (documented in
docs/rate_definitions.md). Q3's base code is a bound parameter computed
once in pandas — SQL never re-derives it differently.
"""

from __future__ import annotations

import sqlite3
from typing import Any

import pandas as pd

ELIGIBLE_REALISED: str = (
    "reservation_status = 'Check-Out' AND nights > 0 AND adr > 0 AND adr <= 1000"
)
ELIGIBLE_BOOKED: str = "nights > 0 AND adr > 0 AND adr <= 1000"
ADR_EXPR: str = "SUM(adr * nights) * 1.0 / SUM(nights)"


def load_bookings(df: pd.DataFrame) -> sqlite3.Connection:
    """Load the derived slim frame into an in-memory bookings table."""
    conn = sqlite3.connect(":memory:")
    cols = [
        "hotel",
        "is_canceled",
        "reservation_status",
        "lead_time",
        "arrival_month",
        "stays_in_weekend_nights",
        "stays_in_week_nights",
        "nights",
        "meal",
        "market_segment",
        "distribution_channel",
        "reserved_room_type",
        "deposit_type",
        "customer_type",
        "adr",
        "lead_time_band",
        "los_band",
        "weekend_exposure",
    ]
    frame = df[cols].copy()
    frame.to_sql("bookings", conn, index=False)
    return conn


def _query(
    conn: sqlite3.Connection, sql: str, params: tuple[Any, ...] = ()
) -> pd.DataFrame:
    return pd.read_sql_query(sql, conn, params=list(params))


def q1_monthly_adr_index(conn: sqlite3.Connection) -> pd.DataFrame:
    """Q1: monthly realised ADR + rate index vs combined (=100) per hotel."""
    sql = f"""
        WITH monthly AS (
            SELECT arrival_month, hotel, COUNT(*) AS eligible_realised_bookings,
                   SUM(nights) AS realised_room_nights,
                   {ADR_EXPR} AS realised_adr,
                   SUM(adr * nights) AS sum_adr_nights
            FROM bookings WHERE {ELIGIBLE_REALISED}
            GROUP BY arrival_month, hotel
        )
        SELECT arrival_month, hotel, eligible_realised_bookings,
               realised_room_nights, realised_adr,
               100.0 * realised_adr / (
                   SUM(sum_adr_nights) OVER (PARTITION BY arrival_month)
                   / SUM(realised_room_nights) OVER (PARTITION BY arrival_month)
               ) AS rate_index_vs_combined
        FROM monthly ORDER BY arrival_month, hotel
    """
    return _query(conn, sql)


def q2_yoy_matched_months(conn: sqlite3.Connection) -> pd.DataFrame:
    """Q2: YoY ADR change on the 14 matched months only (LAG 12)."""
    sql = f"""
        WITH monthly AS (
            SELECT arrival_month, hotel, COUNT(*) AS eligible_realised_bookings,
                   SUM(nights) AS realised_room_nights,
                   {ADR_EXPR} AS realised_adr
            FROM bookings WHERE {ELIGIBLE_REALISED}
            GROUP BY arrival_month, hotel
        ), lagged AS (
            SELECT *, LAG(realised_adr, 12) OVER (
                       PARTITION BY hotel ORDER BY arrival_month
                   ) AS prior_year_adr
            FROM monthly
        )
        SELECT arrival_month, hotel, eligible_realised_bookings,
               realised_room_nights, realised_adr, prior_year_adr,
               100.0 * (realised_adr / prior_year_adr - 1.0) AS yoy_pct
        FROM lagged WHERE prior_year_adr IS NOT NULL
        ORDER BY arrival_month, hotel
    """
    return _query(conn, sql)


def q3_room_type_premiums(
    conn: sqlite3.Connection, base_codes: dict[str, str]
) -> pd.DataFrame:
    """Q3: reserved-room-type ADR + premium vs the hotel base code.

    Base codes arrive as bound parameters (computed once in pandas).
    """
    frames: list[pd.DataFrame] = []
    sql = f"""
        WITH by_code AS (
            SELECT hotel, reserved_room_type,
                   COUNT(*) AS eligible_realised_bookings,
                   SUM(nights) AS room_nights, {ADR_EXPR} AS realised_adr
            FROM bookings WHERE {ELIGIBLE_REALISED} AND hotel = ?
            GROUP BY hotel, reserved_room_type
        )
        SELECT *, 100.0 * (realised_adr / (
                   SELECT realised_adr FROM by_code
                   WHERE reserved_room_type = ?
               ) - 1.0) AS premium_pct_vs_base
        FROM by_code ORDER BY reserved_room_type
    """
    for hotel in sorted(base_codes):
        frames.append(_query(conn, sql, (hotel, base_codes[hotel])))
    return pd.concat(frames, ignore_index=True)


def q4_channel_parity(conn: sqlite3.Connection) -> pd.DataFrame:
    """Q4: crude channel parity vs Direct = 100 per hotel (gross rates)."""
    sql = f"""
        WITH by_channel AS (
            SELECT hotel, distribution_channel,
                   COUNT(*) AS eligible_realised_bookings,
                   SUM(nights) AS room_nights, {ADR_EXPR} AS realised_adr
            FROM bookings WHERE {ELIGIBLE_REALISED}
            GROUP BY hotel, distribution_channel
        )
        SELECT *,
               100.0 * realised_adr / SUM(
                   CASE WHEN distribution_channel = 'Direct'
                        THEN realised_adr END
               ) OVER (PARTITION BY hotel) AS crude_parity_vs_direct
        FROM by_channel ORDER BY hotel, distribution_channel
    """
    return _query(conn, sql)


def q5_segment_adr(conn: sqlite3.Connection) -> pd.DataFrame:
    """Q5: market-segment ADR + eligible share + did-not-stay rate."""
    sql = f"""
        SELECT hotel, market_segment, COUNT(*) AS bookings,
               SUM(CASE WHEN reservation_status = 'Check-Out'
                        THEN 1 ELSE 0 END) AS realised_bookings,
               SUM(CASE WHEN {ELIGIBLE_REALISED} THEN 1 ELSE 0 END)
                   AS eligible_realised_bookings,
               SUM(CASE WHEN {ELIGIBLE_REALISED} THEN nights ELSE 0 END)
                   AS room_nights,
               SUM(CASE WHEN {ELIGIBLE_REALISED} THEN adr * nights ELSE 0 END)
                   * 1.0 / NULLIF(SUM(CASE WHEN {ELIGIBLE_REALISED}
                                           THEN nights ELSE 0 END), 0)
                   AS realised_adr,
               1.0 - SUM(CASE WHEN reservation_status = 'Check-Out'
                              THEN 1 ELSE 0 END) * 1.0 / COUNT(*)
                   AS did_not_stay_rate,
               SUM(CASE WHEN {ELIGIBLE_REALISED} THEN 1 ELSE 0 END) * 1.0
                   / NULLIF(SUM(CASE WHEN reservation_status = 'Check-Out'
                                     THEN 1 ELSE 0 END), 0)
                   AS eligible_share_of_realised
        FROM bookings GROUP BY hotel, market_segment
        ORDER BY hotel, market_segment
    """
    return _query(conn, sql)


def q6_lead_time_curve(conn: sqlite3.Connection) -> pd.DataFrame:
    """Q6: lead-time band curve — booked ADR, realised ADR, did-not-stay."""
    sql = f"""
        SELECT hotel,
               CASE WHEN lead_time <= 7 THEN '0-7'
                    WHEN lead_time <= 30 THEN '8-30'
                    WHEN lead_time <= 90 THEN '31-90'
                    WHEN lead_time <= 180 THEN '91-180'
                    WHEN lead_time <= 365 THEN '181-365'
                    ELSE '366+' END AS lead_time_band,
               COUNT(*) AS bookings,
               SUM(CASE WHEN reservation_status = 'Check-Out'
                        THEN 1 ELSE 0 END) AS realised_bookings,
               SUM(CASE WHEN {ELIGIBLE_REALISED} THEN nights ELSE 0 END)
                   AS realised_room_nights,
               SUM(CASE WHEN {ELIGIBLE_REALISED} THEN adr * nights ELSE 0 END)
                   * 1.0 / NULLIF(SUM(CASE WHEN {ELIGIBLE_REALISED}
                                           THEN nights ELSE 0 END), 0)
                   AS realised_adr,
               SUM(CASE WHEN {ELIGIBLE_BOOKED} THEN adr * nights ELSE 0 END)
                   * 1.0 / NULLIF(SUM(CASE WHEN {ELIGIBLE_BOOKED}
                                           THEN nights ELSE 0 END), 0)
                   AS booked_adr,
               1.0 - SUM(CASE WHEN reservation_status = 'Check-Out'
                              THEN 1 ELSE 0 END) * 1.0 / COUNT(*)
                   AS did_not_stay_rate
        FROM bookings GROUP BY hotel, lead_time_band
        ORDER BY hotel,
                 CASE lead_time_band WHEN '0-7' THEN 0 WHEN '8-30' THEN 1
                      WHEN '31-90' THEN 2 WHEN '91-180' THEN 3
                      WHEN '181-365' THEN 4 ELSE 5 END
    """
    return _query(conn, sql)


def q7_booking_conditions(conn: sqlite3.Connection) -> pd.DataFrame:
    """Q7: deposit / meal / customer-type ADR + n + did-not-stay (long)."""
    frames: list[pd.DataFrame] = []
    for dimension in ("deposit_type", "meal", "customer_type"):
        sql = f"""
            SELECT hotel, '{dimension}' AS dimension,
                   {dimension} AS category, COUNT(*) AS bookings,
                   SUM(CASE WHEN {ELIGIBLE_REALISED} THEN 1 ELSE 0 END)
                       AS eligible_realised_bookings,
                   SUM(CASE WHEN {ELIGIBLE_REALISED} THEN nights ELSE 0 END)
                       AS room_nights,
                   SUM(CASE WHEN {ELIGIBLE_REALISED}
                            THEN adr * nights ELSE 0 END) * 1.0
                       / NULLIF(SUM(CASE WHEN {ELIGIBLE_REALISED}
                                         THEN nights ELSE 0 END), 0)
                       AS realised_adr,
                   SUM(CASE WHEN {ELIGIBLE_BOOKED}
                            THEN adr * nights ELSE 0 END) * 1.0
                       / NULLIF(SUM(CASE WHEN {ELIGIBLE_BOOKED}
                                         THEN nights ELSE 0 END), 0)
                       AS booked_adr,
                   1.0 - SUM(CASE WHEN reservation_status = 'Check-Out'
                                  THEN 1 ELSE 0 END) * 1.0 / COUNT(*)
                       AS did_not_stay_rate
            FROM bookings GROUP BY hotel, {dimension}
            ORDER BY hotel, category
        """
        frames.append(_query(conn, sql))
    return pd.concat(frames, ignore_index=True)


def q8_weekend_los(conn: sqlite3.Connection) -> pd.DataFrame:
    """Q8: weekend-exposure x length-of-stay-band realised ADR."""
    sql = f"""
        SELECT hotel,
               CASE WHEN nights = 0 THEN 'zero-night'
                    WHEN stays_in_week_nights = 0 THEN 'all-weekend'
                    WHEN stays_in_weekend_nights = 0 THEN 'all-weekday'
                    ELSE 'mixed' END AS weekend_exposure,
               CASE WHEN nights = 0 THEN '0'
                    WHEN nights <= 3 THEN CAST(nights AS TEXT)
                    WHEN nights <= 5 THEN '4-5'
                    WHEN nights <= 7 THEN '6-7'
                    WHEN nights <= 14 THEN '8-14'
                    ELSE '15+' END AS los_band,
               COUNT(*) AS bookings,
               SUM(CASE WHEN {ELIGIBLE_REALISED} THEN 1 ELSE 0 END)
                   AS eligible_realised_bookings,
               SUM(CASE WHEN {ELIGIBLE_REALISED} THEN nights ELSE 0 END)
                   AS room_nights,
               SUM(CASE WHEN {ELIGIBLE_REALISED} THEN adr * nights ELSE 0 END)
                   * 1.0 / NULLIF(SUM(CASE WHEN {ELIGIBLE_REALISED}
                                           THEN nights ELSE 0 END), 0)
                   AS realised_adr,
               1.0 - SUM(CASE WHEN reservation_status = 'Check-Out'
                              THEN 1 ELSE 0 END) * 1.0 / COUNT(*)
                   AS did_not_stay_rate
        FROM bookings GROUP BY hotel, weekend_exposure, los_band
        ORDER BY hotel, weekend_exposure, los_band
    """
    return _query(conn, sql)


def run_all_queries(
    df: pd.DataFrame, base_codes: dict[str, str]
) -> dict[str, pd.DataFrame]:
    """Run Q1-Q8 over the derived slim frame (pipeline cross-check)."""
    conn = load_bookings(df)
    try:
        return {
            "q1": q1_monthly_adr_index(conn),
            "q2": q2_yoy_matched_months(conn),
            "q3": q3_room_type_premiums(conn, base_codes),
            "q4": q4_channel_parity(conn),
            "q5": q5_segment_adr(conn),
            "q6": q6_lead_time_curve(conn),
            "q7": q7_booking_conditions(conn),
            "q8": q8_weekend_los(conn),
        }
    finally:
        conn.close()
