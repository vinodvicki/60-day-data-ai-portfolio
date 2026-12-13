"""Eligibility, index/parity/premium identities, bands, standardisation."""

from __future__ import annotations

import math

import pandas as pd
import pytest

from src import rate_metrics as rm


def test_bands() -> None:
    assert [
        rm.lead_time_band(v) for v in (0, 7, 8, 30, 31, 90, 91, 180, 181, 365, 366)
    ] == [
        "0-7",
        "0-7",
        "8-30",
        "8-30",
        "31-90",
        "31-90",
        "91-180",
        "91-180",
        "181-365",
        "181-365",
        "366+",
    ]
    assert [rm.los_band(v) for v in (0, 1, 3, 4, 5, 6, 7, 8, 14, 15)] == [
        "0",
        "1",
        "3",
        "4-5",
        "4-5",
        "6-7",
        "6-7",
        "8-14",
        "8-14",
        "15+",
    ]
    assert rm.weekend_exposure(2, 0) == "all-weekend"
    assert rm.weekend_exposure(0, 3) == "all-weekday"
    assert rm.weekend_exposure(1, 2) == "mixed"
    assert rm.weekend_exposure(0, 0) == "zero-night"


def test_eligibility_filter_exact(bookings: pd.DataFrame) -> None:
    eligible = bookings[bookings["is_eligible"]]
    assert (eligible["nights"] > 0).all()
    assert ((eligible["adr"] > 0) & (eligible["adr"] <= 1000)).all()
    # Measured anchors on the committed slim extract.
    assert int((bookings["adr"] <= 0).sum()) == 1960
    assert int(((bookings["adr"] <= 0) & bookings["is_realised"]).sum()) == 1747
    assert int((bookings["adr"] > 1000).sum()) == 1
    assert int(((bookings["adr"] > 1000) & bookings["is_realised"]).sum()) == 0
    assert int((bookings["nights"] == 0).sum()) == 715


def test_weighted_adr_hand_example() -> None:
    frame = pd.DataFrame({"adr": [100.0, 50.0], "nights": [1, 3]})
    # (100*1 + 50*3) / 4 = 62.5, not the booking-weighted mean 75.
    assert rm.weighted_adr(frame) == pytest.approx(62.5)
    assert math.isnan(rm.weighted_adr(frame.iloc[0:0]))


def test_monthly_index_identity(processed: dict[str, pd.DataFrame]) -> None:
    monthly = processed["monthly_adr_index"]
    assert len(monthly) == 78  # 26 months x (Resort, City, Combined)
    for _, group in monthly.groupby("arrival_month"):
        hotels = group[group["hotel"] != "Combined"]
        weighted = float(
            (hotels["rate_index_vs_combined"] * hotels["realised_room_nights"]).sum()
            / hotels["realised_room_nights"].sum()
        )
        assert weighted == pytest.approx(100.0, abs=1e-4)
        combined = group[group["hotel"] == "Combined"].iloc[0]
        assert combined["rate_index_vs_combined"] == 100.0
    yoy = monthly[monthly["yoy_pct"].notna()]
    assert yoy["arrival_month"].nunique() == 14


def test_parity_and_premium_identities(processed: dict[str, pd.DataFrame]) -> None:
    parity = processed["channel_parity"]
    direct = parity[parity["distribution_channel"] == "Direct"]
    assert (direct["crude_parity_vs_direct"] == 100.0).all()
    assert (direct["standardised_parity_vs_direct"] == 100.0).all()
    gds_resort = parity[
        (parity["hotel"] == "Resort Hotel") & (parity["distribution_channel"] == "GDS")
    ].iloc[0]
    assert bool(gds_resort["absent"]) and math.isnan(gds_resort["realised_adr"])
    undefined = parity[parity["distribution_channel"] == "Undefined"]
    assert undefined["standardised_adr"].isna().all()
    assert undefined["small_n"].all()

    premiums = processed["room_type_premiums"]
    base = premiums[premiums["is_base"]]
    assert set(base["hotel"]) == {"Resort Hotel", "City Hotel"}
    assert (base["premium_pct_vs_base"] == 0.0).all()
    assert set(base["reserved_room_type"]) == {"A"}  # measured, not assumed


def test_small_n_flagging(processed: dict[str, pd.DataFrame]) -> None:
    conditions = processed["booking_conditions"]
    non_refund = conditions[
        (conditions["dimension"] == "deposit_type")
        & (conditions["category"] == "Non Refund")
    ]
    assert non_refund["small_n"].all()  # realised rests on ~1% of bookings
    assert (non_refund["did_not_stay_rate"] > 0.95).all()
    for name in ("room_type_premiums", "channel_parity", "segment_adr"):
        table = processed[name]
        small = table[table["small_n"]]
        assert (small["eligible_realised_bookings"] < 100).all()


def test_standardisation_weights(bookings: pd.DataFrame) -> None:
    for hotel in rm.HOTELS:
        result = rm.standardised_channel_adr(bookings, hotel)
        assert result["Direct"]["weight_covered"] == pytest.approx(1.0)
        assert result["Direct"]["months_dropped"] == 0
        for values in result.values():
            assert 0.0 < values["weight_covered"] <= 1.0 + 1e-9


def test_modal_base_code(bookings: pd.DataFrame) -> None:
    assert rm.modal_base_code(bookings, "Resort Hotel") == ("A", 16567, False)
    assert rm.modal_base_code(bookings, "City Hotel") == ("A", 34529, False)
