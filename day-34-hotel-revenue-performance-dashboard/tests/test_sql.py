"""Day 34 SQL tests: Q1-Q8 parity against independent pandas computation."""

from __future__ import annotations

import pandas as pd
import pytest

from src import data_pipeline as dp
from src import sql_queries as sq


def _pandas_daily(slim: pd.DataFrame) -> pd.DataFrame:
    expanded = dp.expand_nights(slim)
    grouped = (
        expanded.groupby(["hotel", "night_date"], as_index=False)
        .agg(
            occupied_room_nights=("booking_id", "count"),
            adr_eligible_room_nights=("adr_eligible", "sum"),
            revenue_proxy=("revenue_proxy", "sum"),
        )
        .sort_values(["hotel", "night_date"], kind="mergesort")
        .reset_index(drop=True)
    )
    return grouped


def test_q1_daily_parity(hand_slim: pd.DataFrame) -> None:
    conn = sq.build_sqlite(hand_slim)
    sql_daily = sq.daily_night_kpis(conn)
    conn.close()
    pandas_daily = _pandas_daily(hand_slim)
    merged = sql_daily.merge(
        pandas_daily, on=["hotel", "night_date"], suffixes=("_sql", "_pd")
    )
    assert len(merged) == len(pandas_daily)
    assert (
        merged["occupied_room_nights_sql"] == merged["occupied_room_nights_pd"]
    ).all()
    assert (
        merged["adr_eligible_room_nights_sql"] == merged["adr_eligible_room_nights_pd"]
    ).all()
    assert merged["revenue_proxy_sql"].tolist() == pytest.approx(
        merged["revenue_proxy_pd"].tolist(), abs=1e-6
    )


def test_q2_weekly_totals_and_ordering(hand_slim: pd.DataFrame) -> None:
    conn = sq.build_sqlite(hand_slim)
    weekly = sq.weekly_night_kpis(conn)
    again = sq.weekly_night_kpis(conn)
    conn.close()
    pd.testing.assert_frame_equal(weekly, again)  # stable ordering
    assert int(weekly["occupied_room_nights"].sum()) == int(
        _pandas_daily(hand_slim)["occupied_room_nights"].sum()
    )
    assert weekly[["hotel", "week_start"]].values.tolist() == sorted(
        weekly[["hotel", "week_start"]].values.tolist()
    )


def test_q3_q4_cancellation_parity(hand_slim: pd.DataFrame) -> None:
    conn = sq.build_sqlite(hand_slim)
    summary = sq.cancellation_summary(conn)
    conn.close()
    for dimension, column in [
        ("distribution_channel", "distribution_channel"),
        ("market_segment", "market_segment"),
        ("deposit_type", "deposit_type"),
        ("customer_type", "customer_type"),
    ]:
        expected = (
            hand_slim.groupby(["hotel", column])["is_canceled"]
            .agg(["count", "mean"])
            .reset_index()
        )
        got = summary[summary["dimension"] == dimension]
        merged = got.merge(
            expected,
            left_on=["hotel", "category"],
            right_on=["hotel", column],
        )
        assert len(merged) == len(expected)
        assert merged["cancellation_rate"].tolist() == pytest.approx(
            merged["mean"].tolist(), abs=1e-6
        )
    lead = summary[summary["dimension"] == "lead_time_bucket"]
    assert set(lead["category"]) <= {"0-7", "8-30", "31-90", "91-180", "181+"}
    assert bool(summary["small_n"].all())  # every fixture slice has n < 100


def test_q5_q6_mix_shares_sum_to_one(hand_slim: pd.DataFrame) -> None:
    conn = sq.build_sqlite(hand_slim)
    mix = sq.channel_segment_mix(conn)
    conn.close()
    for (hotel, taxonomy), group in mix.groupby(["hotel", "taxonomy"]):
        assert float(group["booking_share"].sum()) == pytest.approx(1.0, abs=1e-6), (
            hotel,
            taxonomy,
        )
        if float(group["occupied_room_nights"].sum()) > 0:
            assert float(group["room_night_share"].sum()) == pytest.approx(
                1.0, abs=1e-6
            )
    countries = mix[mix["taxonomy"] == "country"]
    assert "NULL" in set(countries["category"])  # category preserved


def test_q6_top_countries_tie_break() -> None:
    rows = []
    for index in range(12):
        rows.append(
            {
                "booking_id": index,
                "hotel": "Resort Hotel",
                "is_canceled": 0,
                "lead_time": 1,
                "arrival_date": "2016-08-01",
                "stays_in_weekend_nights": 0,
                "stays_in_week_nights": 1,
                "adults": 2,
                "children": 0,
                "babies": 0,
                "meal": "BB",
                "country": f"C{index:02d}",
                "market_segment": "Direct",
                "distribution_channel": "Direct",
                "is_repeated_guest": 0,
                "previous_cancellations": 0,
                "reserved_room_type": "A",
                "assigned_room_type": "A",
                "booking_changes": 0,
                "deposit_type": "No Deposit",
                "days_in_waiting_list": 0,
                "customer_type": "Transient",
                "adr": 100.0,
                "required_car_parking_spaces": 0,
                "total_of_special_requests": 0,
                "reservation_status": "Check-Out",
                "reservation_status_date": "2016-08-02",
            }
        )
    slim = pd.DataFrame(rows)
    conn = sq.build_sqlite(slim)
    top = sq.run_query(conn, sq.TOP_COUNTRIES_SQL)
    conn.close()
    # All tied at 1 booking: country asc decides; C10/C11 roll into Other.
    # Other (2 bookings) sorts first by share; the tied singles follow
    # in country-asc order, proving C10/C11 were rolled up.
    assert top["category"].tolist() == ["Other"] + [f"C{i:02d}" for i in range(10)]
    assert int(top.loc[top["category"] == "Other", "bookings"].iloc[0]) == 2


def test_q7_weekday_and_q8_sensitivity_parity(hand_slim: pd.DataFrame) -> None:
    conn = sq.build_sqlite(hand_slim)
    weekday = sq.run_query(conn, sq.WEEKDAY_PROFILE_SQL)
    sensitivity = sq.run_query(conn, sq.ADR_SENSITIVITY_SQL)
    conn.close()
    resort = sensitivity[sensitivity["hotel"] == "Resort Hotel"].iloc[0]
    assert int(resort["eligible_nights"]) == 10
    assert float(resort["revenue_proxy"]) == pytest.approx(6030.0, abs=1e-6)
    assert int(resort["adr_gt1000_bookings"]) == 1
    # Weekday SQL covers non-edge dates only: Resort edge stay excluded.
    resort_weekday = weekday[weekday["hotel"] == "Resort Hotel"]
    assert int(resort_weekday["total_occupied_room_nights"].sum()) == 11
