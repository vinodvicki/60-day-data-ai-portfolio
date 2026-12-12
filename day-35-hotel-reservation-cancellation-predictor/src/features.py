"""Day 35 — shared feature engineering (single train/serve path).

Leakage discipline (plan section 2.2): features are an explicit ALLOW-LIST.
``reservation_status`` / ``reservation_status_date`` (the outcome),
``assigned_room_type`` (settled at/after check-in) and ``country`` /
``agent`` / ``company`` (fairness / identity) can never enter a feature
matrix; ``assert_no_leakage`` is test-enforced. The primary prediction
point is the day prior to arrival (the dataset's extraction point); the
booking-time sensitivity drops the five features not known at booking
creation (``BOOKING_TIME_EXCLUDED``).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

TARGET: str = "is_canceled"

# Columns that must never be features (plan section 2.1).
FORBIDDEN_FEATURES: frozenset[str] = frozenset(
    {
        "reservation_status",
        "reservation_status_date",
        "assigned_room_type",
        "country",
        "agent",
        "company",
        "is_canceled",
        "booking_id",
        "arrival_date",
    }
)

NUMERIC_FEATURES: list[str] = [
    "lead_time",
    "lead_time_log1p",
    "nights",
    "weekend_nights",
    "adults",
    "children",
    "babies",
    "total_guests",
    "has_children",
    "is_repeated_guest",
    "previous_cancellations",
    "previous_bookings_not_canceled",
    "booking_changes",
    "days_in_waiting_list",
    "adr_clipped",
    "adr_nonpositive",
    "required_car_parking_spaces",
    "total_of_special_requests",
    "arrival_month_sin",
    "arrival_month_cos",
    "arrival_dow",
]

CATEGORICAL_FEATURES: list[str] = [
    "hotel",
    "meal",
    "market_segment",
    "distribution_channel",
    "reserved_room_type",
    "deposit_type",
    "customer_type",
]

# Known by the day-prior snapshot, not fully known at booking creation.
BOOKING_TIME_EXCLUDED: frozenset[str] = frozenset(
    {
        "booking_changes",
        "days_in_waiting_list",
        "deposit_type",
        "total_of_special_requests",
        "required_car_parking_spaces",
    }
)

ADR_CLIP_MAX: float = 1000.0
PARTY_CAPS: dict[str, int] = {"adults": 10, "children": 5, "babies": 3}
LEAD_TIME_BANDS: list[tuple[str, float, float]] = [
    ("0-7", 0, 7),
    ("8-30", 8, 30),
    ("31-90", 31, 90),
    ("91-180", 91, 180),
    ("181-365", 181, 365),
    ("366+", 366, float("inf")),
]


def lead_time_band(lead_time: float) -> str:
    """Map a lead time in days to its reporting band label."""
    for label, low, high in LEAD_TIME_BANDS:
        if low <= lead_time <= high:
            return label
    return "366+"


def assert_no_leakage(feature_names: list[str]) -> None:
    """Raise if any forbidden column appears in a feature list."""
    bad = sorted(set(feature_names) & FORBIDDEN_FEATURES)
    if bad:
        raise ValueError(f"leakage: forbidden features present: {bad}")


def feature_lists(booking_time: bool = False) -> tuple[list[str], list[str]]:
    """Return (numeric, categorical) allow-lists for the chosen score point."""
    numeric = list(NUMERIC_FEATURES)
    categorical = list(CATEGORICAL_FEATURES)
    if booking_time:
        numeric = [c for c in numeric if c not in BOOKING_TIME_EXCLUDED]
        categorical = [c for c in categorical if c not in BOOKING_TIME_EXCLUDED]
    assert_no_leakage(numeric + categorical)
    return numeric, categorical


def add_features(frame: pd.DataFrame) -> pd.DataFrame:
    """Add derived modelling columns; raw slim columns are left untouched.

    Cleaning is feature engineering, audited separately: ``adr`` clipped to
    [0, 1000] with a non-positive flag; party counts capped at
    ``PARTY_CAPS``; missing ``children`` filled with 0.
    """
    out = frame.copy()
    out["arrival_date"] = pd.to_datetime(out["arrival_date"])
    out["children"] = out["children"].fillna(0)
    for column, cap in PARTY_CAPS.items():
        out[column] = out[column].clip(lower=0, upper=cap)
    out["nights"] = out["stays_in_weekend_nights"] + out["stays_in_week_nights"]
    out["weekend_nights"] = out["stays_in_weekend_nights"]
    out["total_guests"] = out["adults"] + out["children"] + out["babies"]
    out["has_children"] = ((out["children"] + out["babies"]) > 0).astype(int)
    out["lead_time_log1p"] = np.log1p(out["lead_time"].clip(lower=0))
    out["adr_clipped"] = out["adr"].clip(lower=0.0, upper=ADR_CLIP_MAX)
    out["adr_nonpositive"] = (out["adr"] <= 0).astype(int)
    month = out["arrival_date"].dt.month.astype(float)
    out["arrival_month_sin"] = np.sin(2.0 * np.pi * month / 12.0)
    out["arrival_month_cos"] = np.cos(2.0 * np.pi * month / 12.0)
    out["arrival_dow"] = out["arrival_date"].dt.day_of_week.astype(int)
    out["lead_time_band"] = out["lead_time"].map(lead_time_band)
    return out


def cleaning_audit(frame: pd.DataFrame) -> pd.DataFrame:
    """Count every cleaning decision on the raw slim frame (plan 2.4)."""
    nights = frame["stays_in_weekend_nights"] + frame["stays_in_week_nights"]
    rows: list[dict[str, object]] = [
        {"item": "rows", "count": len(frame)},
        {
            "item": "children_missing_filled_zero",
            "count": int(frame["children"].isna().sum()),
        },
        {"item": "adr_nonpositive", "count": int((frame["adr"] <= 0).sum())},
        {
            "item": "adr_above_clip_1000",
            "count": int((frame["adr"] > ADR_CLIP_MAX).sum()),
        },
        {"item": "zero_night_bookings", "count": int((nights == 0).sum())},
        {
            "item": "exact_duplicate_rows_kept",
            "count": int(
                frame.drop(columns=["booking_id"], errors="ignore").duplicated().sum()
            ),
        },
    ]
    for column, cap in PARTY_CAPS.items():
        rows.append(
            {
                "item": f"{column}_above_cap_{cap}",
                "count": int((frame[column] > cap).sum()),
            }
        )
    return pd.DataFrame(rows)
