"""SQL Q1-Q8 parity with pandas: counts exact, ADR/index tol 1e-4."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src import rate_metrics as rm
from src import sql_queries

TOL: float = 1e-4


@pytest.fixture(scope="module")
def queries(bookings: pd.DataFrame) -> dict[str, pd.DataFrame]:
    base_codes = {hotel: rm.modal_base_code(bookings, hotel)[0] for hotel in rm.HOTELS}
    return sql_queries.run_all_queries(bookings, base_codes)


def _assert_close(left: pd.Series, right: pd.Series) -> None:
    assert np.allclose(
        left.to_numpy(dtype=float),
        right.to_numpy(dtype=float),
        atol=TOL,
        equal_nan=True,
    )


def test_q1_q2_monthly_and_yoy(
    queries: dict[str, pd.DataFrame], processed: dict[str, pd.DataFrame]
) -> None:
    monthly = processed["monthly_adr_index"]
    hotels = monthly[monthly["hotel"] != "Combined"].sort_values(
        ["arrival_month", "hotel"]
    )
    q1 = queries["q1"].sort_values(["arrival_month", "hotel"]).reset_index(drop=True)
    hotels = hotels.reset_index(drop=True)
    assert (
        q1["eligible_realised_bookings"] == hotels["eligible_realised_bookings"]
    ).all()
    assert (q1["realised_room_nights"] == hotels["realised_room_nights"]).all()
    _assert_close(q1["realised_adr"], hotels["realised_adr"])
    _assert_close(q1["rate_index_vs_combined"], hotels["rate_index_vs_combined"])

    q2 = queries["q2"]
    assert len(q2) == 28  # 14 matched months x 2 hotels
    matched = (
        hotels[hotels["yoy_pct"].notna()]
        .sort_values(["arrival_month", "hotel"])
        .reset_index(drop=True)
    )
    q2 = q2.sort_values(["arrival_month", "hotel"]).reset_index(drop=True)
    _assert_close(q2["yoy_pct"], matched["yoy_pct"])


def test_q3_room_type_premiums(
    queries: dict[str, pd.DataFrame], processed: dict[str, pd.DataFrame]
) -> None:
    premiums = processed["room_type_premiums"]
    eligible = (
        premiums[premiums["eligible_realised_bookings"] > 0]
        .sort_values(["hotel", "reserved_room_type"])
        .reset_index(drop=True)
    )
    q3 = (
        queries["q3"]
        .sort_values(["hotel", "reserved_room_type"])
        .reset_index(drop=True)
    )
    assert len(q3) == len(eligible)
    assert (
        q3["eligible_realised_bookings"] == eligible["eligible_realised_bookings"]
    ).all()
    _assert_close(q3["realised_adr"], eligible["realised_adr"])
    _assert_close(q3["premium_pct_vs_base"], eligible["premium_pct_vs_base"])


def test_q4_channel_parity(
    queries: dict[str, pd.DataFrame], processed: dict[str, pd.DataFrame]
) -> None:
    parity = processed["channel_parity"]
    eligible = (
        parity[parity["eligible_realised_bookings"] > 0]
        .sort_values(["hotel", "distribution_channel"])
        .reset_index(drop=True)
    )
    q4 = (
        queries["q4"]
        .sort_values(["hotel", "distribution_channel"])
        .reset_index(drop=True)
    )
    assert len(q4) == len(eligible)
    _assert_close(q4["crude_parity_vs_direct"], eligible["crude_parity_vs_direct"])


def test_q5_segment(
    queries: dict[str, pd.DataFrame], processed: dict[str, pd.DataFrame]
) -> None:
    segment = (
        processed["segment_adr"]
        .sort_values(["hotel", "market_segment"])
        .reset_index(drop=True)
    )
    q5 = queries["q5"].sort_values(["hotel", "market_segment"]).reset_index(drop=True)
    assert (q5["bookings"] == segment["bookings"]).all()
    _assert_close(q5["realised_adr"], segment["realised_adr"])
    _assert_close(q5["did_not_stay_rate"], segment["did_not_stay_rate"])
    _assert_close(
        q5["eligible_share_of_realised"], segment["eligible_share_of_realised"]
    )


def test_q6_lead_time(
    queries: dict[str, pd.DataFrame], processed: dict[str, pd.DataFrame]
) -> None:
    lead = processed["lead_time_curve"]
    q6 = queries["q6"]
    merged = lead.merge(q6, on=["hotel", "lead_time_band"], suffixes=("_pd", "_sql"))
    assert len(merged) == 12
    assert (merged["bookings_pd"] == merged["bookings_sql"]).all()
    _assert_close(merged["realised_adr_pd"], merged["realised_adr_sql"])
    _assert_close(merged["booked_adr_pd"], merged["booked_adr_sql"])


def test_q7_booking_conditions(
    queries: dict[str, pd.DataFrame], processed: dict[str, pd.DataFrame]
) -> None:
    conditions = processed["booking_conditions"]
    subset = conditions[
        conditions["dimension"].isin(["deposit_type", "meal", "customer_type"])
    ]
    merged = subset.merge(
        queries["q7"],
        on=["hotel", "dimension", "category"],
        suffixes=("_pd", "_sql"),
    )
    assert len(merged) == len(subset)
    assert (merged["bookings_pd"] == merged["bookings_sql"]).all()
    _assert_close(merged["realised_adr_pd"], merged["realised_adr_sql"])
    _assert_close(merged["booked_adr_pd"], merged["booked_adr_sql"])


def test_q8_weekend_los(
    bookings: pd.DataFrame, queries: dict[str, pd.DataFrame]
) -> None:
    pandas_twin = rm.group_stats(
        bookings,
        ["hotel", "weekend_exposure", "los_band"],
        order={
            "weekend_exposure": list(rm.WEEKEND_CATEGORIES),
            "los_band": ["0", *rm.LOS_BANDS],
        },
    )
    merged = pandas_twin.merge(
        queries["q8"],
        on=["hotel", "weekend_exposure", "los_band"],
        suffixes=("_pd", "_sql"),
    )
    assert len(merged) == len(pandas_twin)
    assert (merged["bookings_pd"] == merged["bookings_sql"]).all()
    _assert_close(merged["realised_adr_pd"], merged["realised_adr_sql"])
