"""Day 34 tests — sys.path bootstrap + hand-built slim-schema fixtures.

All fixtures are test-only and never written to data/. The hand fixture
has hand-computed occupied room-nights / ADR / cancellation values:
Resort rows give 13 occupied room-nights, 10 ADR-eligible, revenue
proxy 6030, headline ADR 603, incl-invalid ADR 6017.24/13, and
excl-extreme ADR 70 (the adr=5400 stay stays in the headline).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

_DEFAULTS: dict[str, Any] = {
    "is_canceled": 0,
    "lead_time": 10,
    "stays_in_weekend_nights": 0,
    "stays_in_week_nights": 1,
    "adults": 2,
    "children": 0,
    "babies": 0,
    "meal": "BB",
    "country": "PRT",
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
    "reservation_status_date": "2016-08-05",
}


def make_booking(
    booking_id: int, hotel: str, arrival: str, **overrides: Any
) -> dict[str, Any]:
    """One slim-schema booking row with sensible defaults."""
    row: dict[str, Any] = dict(_DEFAULTS)
    row.update({"booking_id": booking_id, "hotel": hotel, "arrival_date": arrival})
    row.update(overrides)
    return row


@pytest.fixture
def hand_slim() -> pd.DataFrame:
    """Hand-computed fixture: both hotels, all statuses, edge cases."""
    rows = [
        # Resort: 2 nights @100, Direct
        make_booking(0, "Resort Hotel", "2016-08-01", stays_in_week_nights=2),
        # Resort: 3 nights @50, TA/TO, long lead
        make_booking(
            1,
            "Resort Hotel",
            "2016-08-01",
            stays_in_weekend_nights=1,
            stays_in_week_nights=2,
            adr=50.0,
            lead_time=200,
            distribution_channel="TA/TO",
            market_segment="Online TA",
            country="GBR",
        ),
        # Resort: month-boundary stay 2016-07-31 + 2 nights @80
        make_booking(2, "Resort Hotel", "2016-07-31", stays_in_week_nights=2, adr=80.0),
        # Resort: adr=0, occupied but ADR-excluded
        make_booking(3, "Resort Hotel", "2016-08-02", adr=0.0),
        # Resort: zero-night Check-Out
        make_booking(4, "Resort Hotel", "2016-08-02", stays_in_week_nights=0, adr=0.0),
        # Resort: extreme adr=5400 Check-Out (stays in headline)
        make_booking(5, "Resort Hotel", "2016-08-03", adr=5400.0),
        # Resort: Canceled, 2 nights @120
        make_booking(
            6,
            "Resort Hotel",
            "2016-08-01",
            stays_in_week_nights=2,
            adr=120.0,
            is_canceled=1,
            reservation_status="Canceled",
        ),
        # Resort: No-Show, 1 night @90
        make_booking(
            7,
            "Resort Hotel",
            "2016-08-01",
            adr=90.0,
            is_canceled=1,
            reservation_status="No-Show",
        ),
        # Resort: edge date 2015-07-01, 2 nights @60
        make_booking(8, "Resort Hotel", "2015-07-01", stays_in_week_nights=2, adr=60.0),
        # Resort: negative adr, 2 nights, occupied but ADR-excluded
        make_booking(
            9, "Resort Hotel", "2016-08-04", stays_in_week_nights=2, adr=-6.38
        ),
        # City: 2 nights @200
        make_booking(10, "City Hotel", "2016-08-01", stays_in_week_nights=2, adr=200.0),
        # City: 1 night @100, NULL country category
        make_booking(11, "City Hotel", "2016-08-01", country="NULL"),
        # City: Canceled Groups booking
        make_booking(
            12,
            "City Hotel",
            "2016-08-01",
            stays_in_week_nights=3,
            adr=70.0,
            is_canceled=1,
            reservation_status="Canceled",
            market_segment="Groups",
            distribution_channel="TA/TO",
            lead_time=300,
        ),
    ]
    frame = pd.DataFrame(rows)
    from src.data_pipeline import SLIM_COLUMNS

    frame = frame[list(SLIM_COLUMNS)]
    return frame.sort_values(
        ["hotel", "arrival_date", "booking_id"], kind="mergesort"
    ).reset_index(drop=True)


@pytest.fixture
def weekly_fixture() -> pd.DataFrame:
    """Weekly frame with known t-52 benchmark errors (110 complete weeks).

    Occupied room-nights = 100 + (week index mod 7) for Resort, so the
    seasonal-naive error is |x_t - x_{t-52}| with a hand-checkable mean;
    City is constant 200 (zero error for both benchmarks).
    """
    starts = pd.date_range("2015-08-03", periods=110, freq="7D")
    rows: list[dict[str, Any]] = []
    for hotel in ("Resort Hotel", "City Hotel"):
        for index, start in enumerate(starts):
            occupied = 100 + (index % 7) if hotel == "Resort Hotel" else 200
            rows.append(
                {
                    "hotel": hotel,
                    "iso_year": int(start.isocalendar().year),
                    "iso_week": int(start.isocalendar().week),
                    "week_start": start.strftime("%Y-%m-%d"),
                    "is_partial_week": False,
                    "occupied_room_nights": occupied,
                }
            )
    return pd.DataFrame(rows)


@pytest.fixture
def data_source_copy(tmp_path: Path) -> Path:
    """Tmp copy of a data_source record with a known version field."""
    path = tmp_path / "data_source.json"
    path.write_text(
        json.dumps({"synthetic": False, "version": "original"}) + "\n",
        encoding="utf-8",
    )
    return path
