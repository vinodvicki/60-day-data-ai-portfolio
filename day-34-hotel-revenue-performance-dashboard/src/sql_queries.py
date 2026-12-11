"""Day 34 — SQL KPI queries (stdlib sqlite3, in-memory).

SQL is the production path for the daily/weekly night-grain KPIs, the
cancellation summary and the channel/segment/country mix (queries Q1-Q6).
Q7/Q8 are parity surfaces cross-checked in tests. Every query has an
explicit ORDER BY so output ordering is deterministic. Dimension values
are never string-interpolated from user input: Q4 is a fixed UNION ALL
over the five slice dimensions.

Grains: Q1/Q2/Q7 are night-date grain (Check-Out bookings expanded over
the nights stayed, via the night_offsets table); Q3-Q6/Q8 are
arrival-cohort grain. ADR is night-weighted: revenue proxy divided by
ADR-eligible room-nights (adr > 0); adr <= 0 room-nights still count as
occupied. Currency units as recorded (source states no currency).
"""

from __future__ import annotations

import sqlite3
from typing import Any

import pandas as pd

# Reference / edge window (plan section 2.2b, 2.3): night-dates before
# 2015-08-01 and after 2017-08-31 are edge-truncated.
REFERENCE_START: str = "2015-08-01"
REFERENCE_END: str = "2017-08-31"

_NIGHTS: str = "(stays_in_weekend_nights + stays_in_week_nights)"

# Q1 — daily night-grain KPIs: one row per hotel x night-date that has at
# least one occupied room-night (the pipeline reindexes to a full date
# range and adds occupancy index / edge flags).
DAILY_NIGHT_KPIS_SQL: str = f"""
SELECT
    b.hotel AS hotel,
    date(b.arrival_date, '+' || o.offset || ' days') AS night_date,
    COUNT(*) AS occupied_room_nights,
    SUM(CASE WHEN b.adr > 0 THEN 1 ELSE 0 END) AS adr_eligible_room_nights,
    SUM(CASE WHEN b.adr > 0 THEN b.adr ELSE 0.0 END) AS revenue_proxy
FROM bookings AS b
JOIN night_offsets AS o ON o.offset < {_NIGHTS.replace("stays", "b.stays")}
WHERE b.reservation_status = 'Check-Out' AND {_NIGHTS.replace("stays", "b.stays")} > 0
GROUP BY b.hotel, night_date
ORDER BY b.hotel ASC, night_date ASC
"""

# Q2 — weekly night-grain KPIs by ISO week (Monday week_start), with
# week-over-week % change (LAG) and 4-week rolling mean computed over
# complete weeks only (weeks fully inside the reference window), then
# joined back so partial weeks are present but carry no WoW/rolling.
WEEKLY_NIGHT_KPIS_SQL: str = f"""
WITH nightly AS (
    SELECT
        b.hotel AS hotel,
        date(b.arrival_date, '+' || o.offset || ' days') AS night_date,
        b.adr AS adr
    FROM bookings AS b
    JOIN night_offsets AS o ON o.offset < {_NIGHTS.replace("stays", "b.stays")}
    WHERE b.reservation_status = 'Check-Out'
        AND {_NIGHTS.replace("stays", "b.stays")} > 0
),
weekly AS (
    SELECT
        hotel,
        date(
            night_date,
            '-' || ((CAST(strftime('%w', night_date) AS INTEGER) + 6) % 7)
                || ' days'
        ) AS week_start,
        COUNT(*) AS occupied_room_nights,
        SUM(CASE WHEN adr > 0 THEN 1 ELSE 0 END) AS adr_eligible_room_nights,
        SUM(CASE WHEN adr > 0 THEN adr ELSE 0.0 END) AS revenue_proxy
    FROM nightly
    GROUP BY hotel, week_start
),
flagged AS (
    SELECT
        *,
        CASE
            WHEN week_start >= '{REFERENCE_START}'
                AND date(week_start, '+6 days') <= '{REFERENCE_END}'
            THEN 1 ELSE 0
        END AS is_complete_week
    FROM weekly
),
complete AS (
    SELECT
        hotel,
        week_start,
        occupied_room_nights,
        revenue_proxy,
        LAG(occupied_room_nights) OVER (
            PARTITION BY hotel ORDER BY week_start
        ) AS prev_occupied,
        LAG(revenue_proxy) OVER (
            PARTITION BY hotel ORDER BY week_start
        ) AS prev_revenue,
        AVG(occupied_room_nights) OVER (
            PARTITION BY hotel ORDER BY week_start
            ROWS BETWEEN 3 PRECEDING AND CURRENT ROW
        ) AS occupied_4w_rolling,
        AVG(revenue_proxy) OVER (
            PARTITION BY hotel ORDER BY week_start
            ROWS BETWEEN 3 PRECEDING AND CURRENT ROW
        ) AS revenue_4w_rolling,
        COUNT(*) OVER (
            PARTITION BY hotel ORDER BY week_start
            ROWS BETWEEN 3 PRECEDING AND CURRENT ROW
        ) AS rolling_weeks
    FROM flagged
    WHERE is_complete_week = 1
)
SELECT
    f.hotel AS hotel,
    f.week_start AS week_start,
    f.is_complete_week AS is_complete_week,
    f.occupied_room_nights AS occupied_room_nights,
    f.adr_eligible_room_nights AS adr_eligible_room_nights,
    f.revenue_proxy AS revenue_proxy,
    c.prev_occupied AS wow_base_occupied_room_nights,
    CASE
        WHEN c.prev_occupied > 0
        THEN 100.0 * (f.occupied_room_nights - c.prev_occupied) / c.prev_occupied
    END AS wow_occupied_pct,
    CASE
        WHEN c.prev_revenue > 0
        THEN 100.0 * (f.revenue_proxy - c.prev_revenue) / c.prev_revenue
    END AS wow_revenue_pct,
    CASE WHEN c.rolling_weeks = 4 THEN c.occupied_4w_rolling END
        AS occupied_4w_rolling_mean,
    CASE WHEN c.rolling_weeks = 4 THEN c.revenue_4w_rolling END
        AS revenue_4w_rolling_mean
FROM flagged AS f
LEFT JOIN complete AS c
    ON c.hotel = f.hotel AND c.week_start = f.week_start
ORDER BY f.hotel ASC, f.week_start ASC
"""

_CANCELLATION_SELECT: str = f"""
    hotel,
    COUNT(*) AS n,
    SUM(is_canceled) AS canceled_or_no_show_n,
    SUM(CASE WHEN reservation_status = 'Canceled' THEN 1 ELSE 0 END)
        AS canceled_n,
    SUM(CASE WHEN reservation_status = 'No-Show' THEN 1 ELSE 0 END)
        AS no_show_n,
    SUM(CASE WHEN is_canceled = 1 THEN {_NIGHTS} ELSE 0 END)
        AS cancelled_room_nights,
    SUM(
        CASE
            WHEN is_canceled = 1 AND {_NIGHTS} > 0 AND adr > 0
            THEN adr * {_NIGHTS} ELSE 0.0
        END
    ) AS cancelled_value_proxy
"""

# Q3 — cancellation summary by hotel (arrival cohort, dimension=overall).
CANCELLATION_BY_HOTEL_SQL: str = f"""
SELECT
    'overall' AS dimension,
    'all bookings' AS category,
{_CANCELLATION_SELECT}
FROM bookings
GROUP BY hotel
ORDER BY hotel ASC
"""

# Q4 — cancellation summary by slice dimension (arrival cohort).
CANCELLATION_BY_SLICE_SQL: str = f"""
SELECT dimension, category, hotel, n, canceled_or_no_show_n, canceled_n,
    no_show_n, cancelled_room_nights, cancelled_value_proxy
FROM (
    SELECT 'distribution_channel' AS dimension,
        distribution_channel AS category, {_CANCELLATION_SELECT}
    FROM bookings GROUP BY hotel, distribution_channel
    UNION ALL
    SELECT 'market_segment', market_segment, {_CANCELLATION_SELECT}
    FROM bookings GROUP BY hotel, market_segment
    UNION ALL
    SELECT 'deposit_type', deposit_type, {_CANCELLATION_SELECT}
    FROM bookings GROUP BY hotel, deposit_type
    UNION ALL
    SELECT 'customer_type', customer_type, {_CANCELLATION_SELECT}
    FROM bookings GROUP BY hotel, customer_type
    UNION ALL
    SELECT 'lead_time_bucket',
        CASE
            WHEN lead_time <= 7 THEN '0-7'
            WHEN lead_time <= 30 THEN '8-30'
            WHEN lead_time <= 90 THEN '31-90'
            WHEN lead_time <= 180 THEN '91-180'
            ELSE '181+'
        END,
        {_CANCELLATION_SELECT}
    FROM bookings GROUP BY hotel, CASE WHEN lead_time <= 7 THEN '0-7' WHEN lead_time <= 30 THEN '8-30' WHEN lead_time <= 90 THEN '31-90' WHEN lead_time <= 180 THEN '91-180' ELSE '181+' END
)
ORDER BY hotel ASC, dimension ASC, category ASC
"""

_MIX_SELECT: str = f"""
    hotel,
    COUNT(*) AS bookings,
    SUM(
        CASE WHEN reservation_status = 'Check-Out' THEN {_NIGHTS} ELSE 0 END
    ) AS occupied_room_nights,
    SUM(
        CASE
            WHEN reservation_status = 'Check-Out' AND {_NIGHTS} > 0 AND adr > 0
            THEN adr * {_NIGHTS} ELSE 0.0
        END
    ) AS revenue_proxy
"""

# Q5 — channel and segment mix (arrival cohort): bookings, occupied
# room-nights generated by the cohort and revenue proxy, with shares
# within hotel x taxonomy. Both taxonomies, never merged.
CHANNEL_SEGMENT_MIX_SQL: str = f"""
WITH grouped AS (
    SELECT 'distribution_channel' AS taxonomy,
        distribution_channel AS category, {_MIX_SELECT}
    FROM bookings GROUP BY hotel, distribution_channel
    UNION ALL
    SELECT 'market_segment', market_segment, {_MIX_SELECT}
    FROM bookings GROUP BY hotel, market_segment
)
SELECT
    hotel, taxonomy, category, bookings, occupied_room_nights, revenue_proxy,
    1.0 * bookings / SUM(bookings) OVER (PARTITION BY hotel, taxonomy)
        AS booking_share,
    CASE
        WHEN SUM(occupied_room_nights) OVER (PARTITION BY hotel, taxonomy) > 0
        THEN 1.0 * occupied_room_nights
            / SUM(occupied_room_nights) OVER (PARTITION BY hotel, taxonomy)
    END AS room_night_share,
    CASE
        WHEN SUM(revenue_proxy) OVER (PARTITION BY hotel, taxonomy) > 0
        THEN 1.0 * revenue_proxy
            / SUM(revenue_proxy) OVER (PARTITION BY hotel, taxonomy)
    END AS revenue_share
FROM grouped
ORDER BY hotel ASC, taxonomy ASC, booking_share DESC, category ASC
"""

# Q6 — top-10 origin countries per hotel plus Other (arrival cohort),
# deterministic tie-break: bookings desc, country asc.
TOP_COUNTRIES_SQL: str = f"""
WITH grouped AS (
    SELECT 'country' AS taxonomy, country AS category, {_MIX_SELECT}
    FROM bookings GROUP BY hotel, country
),
ranked AS (
    SELECT
        *,
        ROW_NUMBER() OVER (
            PARTITION BY hotel ORDER BY bookings DESC, category ASC
        ) AS rnk
    FROM grouped
),
rolled AS (
    SELECT
        hotel,
        taxonomy,
        CASE WHEN rnk <= 10 THEN category ELSE 'Other' END AS category,
        SUM(bookings) AS bookings,
        SUM(occupied_room_nights) AS occupied_room_nights,
        SUM(revenue_proxy) AS revenue_proxy
    FROM ranked
    GROUP BY hotel, taxonomy,
        CASE WHEN rnk <= 10 THEN category ELSE 'Other' END
)
SELECT
    hotel, taxonomy, category, bookings, occupied_room_nights, revenue_proxy,
    1.0 * bookings / SUM(bookings) OVER (PARTITION BY hotel)
        AS booking_share,
    CASE
        WHEN SUM(occupied_room_nights) OVER (PARTITION BY hotel) > 0
        THEN 1.0 * occupied_room_nights
            / SUM(occupied_room_nights) OVER (PARTITION BY hotel)
    END AS room_night_share,
    CASE
        WHEN SUM(revenue_proxy) OVER (PARTITION BY hotel) > 0
        THEN 1.0 * revenue_proxy / SUM(revenue_proxy) OVER (PARTITION BY hotel)
    END AS revenue_share
FROM rolled
ORDER BY hotel ASC, booking_share DESC, category ASC
"""

# Q7 — weekday profile cross-check (night-date grain, non-edge dates).
# weekday_num: Monday=0 ... Sunday=6.
WEEKDAY_PROFILE_SQL: str = f"""
WITH nightly AS (
    SELECT
        b.hotel AS hotel,
        date(b.arrival_date, '+' || o.offset || ' days') AS night_date,
        b.adr AS adr
    FROM bookings AS b
    JOIN night_offsets AS o ON o.offset < {_NIGHTS.replace("stays", "b.stays")}
    WHERE b.reservation_status = 'Check-Out'
        AND {_NIGHTS.replace("stays", "b.stays")} > 0
),
daily AS (
    SELECT
        hotel,
        night_date,
        (CAST(strftime('%w', night_date) AS INTEGER) + 6) % 7 AS weekday_num,
        COUNT(*) AS occupied_room_nights,
        SUM(CASE WHEN adr > 0 THEN 1 ELSE 0 END) AS adr_eligible_room_nights,
        SUM(CASE WHEN adr > 0 THEN adr ELSE 0.0 END) AS revenue_proxy
    FROM nightly
    WHERE night_date BETWEEN '{REFERENCE_START}' AND '{REFERENCE_END}'
    GROUP BY hotel, night_date
)
SELECT
    hotel,
    weekday_num,
    COUNT(*) AS days,
    AVG(occupied_room_nights) AS mean_occupied_room_nights,
    SUM(occupied_room_nights) AS total_occupied_room_nights,
    SUM(adr_eligible_room_nights) AS adr_eligible_room_nights,
    SUM(revenue_proxy) AS revenue_proxy
FROM daily
GROUP BY hotel, weekday_num
ORDER BY hotel ASC, weekday_num ASC
"""

# Q8 — ADR headline and sensitivities per hotel (arrival cohort,
# Check-Out bookings): headline excludes adr <= 0 from numerator and
# denominator; incl-invalid keeps them; excl-extreme also drops
# adr > 1000. The 5400 booking in the source is Canceled, so it never
# enters any of these Check-Out figures.
ADR_SENSITIVITY_SQL: str = f"""
SELECT
    hotel,
    SUM(CASE WHEN adr > 0 THEN {_NIGHTS} ELSE 0 END) AS eligible_nights,
    SUM(CASE WHEN adr > 0 THEN adr * {_NIGHTS} ELSE 0.0 END) AS revenue_proxy,
    SUM({_NIGHTS}) AS all_nights,
    SUM(adr * {_NIGHTS}) AS revenue_incl_invalid,
    SUM(CASE WHEN adr > 0 AND adr <= 1000 THEN {_NIGHTS} ELSE 0 END)
        AS eligible_nights_excl_extreme,
    SUM(
        CASE WHEN adr > 0 AND adr <= 1000 THEN adr * {_NIGHTS} ELSE 0.0 END
    ) AS revenue_excl_extreme,
    SUM(CASE WHEN adr <= 0 THEN 1 ELSE 0 END) AS adr_le0_bookings,
    SUM(CASE WHEN adr > 1000 THEN 1 ELSE 0 END) AS adr_gt1000_bookings
FROM bookings
WHERE reservation_status = 'Check-Out' AND {_NIGHTS} > 0
GROUP BY hotel
ORDER BY hotel ASC
"""

_BOOKING_COLUMNS: tuple[str, ...] = (
    "booking_id",
    "hotel",
    "is_canceled",
    "lead_time",
    "arrival_date",
    "stays_in_weekend_nights",
    "stays_in_week_nights",
    "adults",
    "children",
    "babies",
    "meal",
    "country",
    "market_segment",
    "distribution_channel",
    "is_repeated_guest",
    "previous_cancellations",
    "reserved_room_type",
    "assigned_room_type",
    "booking_changes",
    "deposit_type",
    "days_in_waiting_list",
    "customer_type",
    "adr",
    "required_car_parking_spaces",
    "total_of_special_requests",
    "reservation_status",
    "reservation_status_date",
)


def build_sqlite(slim: pd.DataFrame) -> sqlite3.Connection:
    """Build an in-memory SQLite DB from the slim booking frame.

    Tables: ``bookings`` (slim schema) and ``night_offsets``
    (0..max_nights-1) for night expansion in SQL. Rows are inserted in
    the frame's existing (deterministically sorted) order.
    """
    conn = sqlite3.connect(":memory:")
    columns = ", ".join(_BOOKING_COLUMNS)
    conn.execute(f"CREATE TABLE bookings ({columns})")
    placeholders = ", ".join("?" for _ in _BOOKING_COLUMNS)
    rows = [
        tuple(row)
        for row in slim[list(_BOOKING_COLUMNS)].itertuples(index=False, name=None)
    ]
    # sqlite3 cannot bind numpy scalars reliably across versions; coerce.
    clean_rows = [
        tuple(
            (
                int(value)
                if isinstance(value, bool) is False
                and str(type(value)).startswith("<class 'numpy.int")
                else (
                    float(value)
                    if str(type(value)).startswith("<class 'numpy.float")
                    else value
                )
            )
            for value in row
        )
        for row in rows
    ]
    conn.executemany(
        f"INSERT INTO bookings ({columns}) VALUES ({placeholders})", clean_rows
    )
    nights = slim["stays_in_weekend_nights"] + slim["stays_in_week_nights"]
    max_nights = int(nights.max()) if len(slim) else 0
    conn.execute("CREATE TABLE night_offsets (offset INTEGER)")
    conn.executemany(
        "INSERT INTO night_offsets (offset) VALUES (?)",
        [(offset,) for offset in range(max_nights)],
    )
    conn.commit()
    return conn


def run_query(
    conn: sqlite3.Connection, sql: str, params: tuple[Any, ...] = ()
) -> pd.DataFrame:
    """Run one named query and return a DataFrame (column order as SQL)."""
    cursor = conn.execute(sql, params)
    names = [description[0] for description in cursor.description]
    return pd.DataFrame(cursor.fetchall(), columns=names)


def daily_night_kpis(conn: sqlite3.Connection) -> pd.DataFrame:
    """Q1 core daily night KPIs (pipeline adds index/edge flags)."""
    frame = run_query(conn, DAILY_NIGHT_KPIS_SQL)
    frame["adr"] = frame["revenue_proxy"] / frame["adr_eligible_room_nights"]
    return frame


def weekly_night_kpis(conn: sqlite3.Connection) -> pd.DataFrame:
    """Q2 weekly night KPIs with WoW % and 4-week rolling means."""
    frame = run_query(conn, WEEKLY_NIGHT_KPIS_SQL)
    frame["adr"] = frame["revenue_proxy"] / frame["adr_eligible_room_nights"]
    return frame


def cancellation_summary(conn: sqlite3.Connection) -> pd.DataFrame:
    """Q3 + Q4 cancellation summary with rates and small-n flags."""
    frame = pd.concat(
        [
            run_query(conn, CANCELLATION_BY_HOTEL_SQL),
            run_query(conn, CANCELLATION_BY_SLICE_SQL),
        ],
        ignore_index=True,
    )
    frame["cancellation_rate"] = frame["canceled_or_no_show_n"] / frame["n"]
    frame["canceled_rate"] = frame["canceled_n"] / frame["n"]
    frame["no_show_rate"] = frame["no_show_n"] / frame["n"]
    frame["small_n"] = frame["n"] < 100
    frame = frame.sort_values(
        ["hotel", "dimension", "category"], kind="mergesort"
    ).reset_index(drop=True)
    columns = [
        "hotel",
        "dimension",
        "category",
        "n",
        "canceled_or_no_show_n",
        "canceled_n",
        "no_show_n",
        "cancellation_rate",
        "canceled_rate",
        "no_show_rate",
        "cancelled_room_nights",
        "cancelled_value_proxy",
        "small_n",
    ]
    return frame[columns]


def channel_segment_mix(conn: sqlite3.Connection) -> pd.DataFrame:
    """Q5 + Q6 mix shares for channel, segment and country taxonomies."""
    frame = pd.concat(
        [
            run_query(conn, CHANNEL_SEGMENT_MIX_SQL),
            run_query(conn, TOP_COUNTRIES_SQL),
        ],
        ignore_index=True,
    )
    frame = frame.sort_values(
        ["hotel", "taxonomy", "booking_share", "category"],
        ascending=[True, True, False, True],
        kind="mergesort",
    ).reset_index(drop=True)
    return frame
