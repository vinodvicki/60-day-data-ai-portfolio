"""Day 36 — shared rate-metric definitions (plan §2.2, implemented exactly).

One implementation used by the pipeline, SQL parity checks, charts, app and
tests, so definitions cannot drift between surfaces.

Headline ADR is room-night-weighted realised ADR:
``sum(adr * nights) / sum(nights)`` over eligible bookings
(``nights > 0 AND 0 < adr <= 1000``) with
``reservation_status == "Check-Out"``. Booking-weighted mean and median
booking ADR are secondary, always labelled. ``adr`` is the achieved/booked
per-night rate recorded in the PMS — not a published rack/BAR rate — in
currency units as recorded.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd

HOTELS: tuple[str, str] = ("Resort Hotel", "City Hotel")
COMBINED: str = "Combined"
SMALL_N_THRESHOLD: int = 100
ADR_UPPER_BOUND: float = 1000.0

LEAD_TIME_BANDS: tuple[str, ...] = (
    "0-7",
    "8-30",
    "31-90",
    "91-180",
    "181-365",
    "366+",
)
LOS_BANDS: tuple[str, ...] = ("1", "2", "3", "4-5", "6-7", "8-14", "15+")
WEEKEND_CATEGORIES: tuple[str, ...] = (
    "all-weekend",
    "mixed",
    "all-weekday",
    "zero-night",
)


def lead_time_band(lead_time: int) -> str:
    """Map a lead time in days to the plan §2.2 band label."""
    if lead_time <= 7:
        return "0-7"
    if lead_time <= 30:
        return "8-30"
    if lead_time <= 90:
        return "31-90"
    if lead_time <= 180:
        return "91-180"
    if lead_time <= 365:
        return "181-365"
    return "366+"


def los_band(nights: int) -> str:
    """Map a stay length to the plan §1 length-of-stay band label."""
    if nights <= 0:
        return "0"
    if nights <= 3:
        return str(nights)
    if nights <= 5:
        return "4-5"
    if nights <= 7:
        return "6-7"
    if nights <= 14:
        return "8-14"
    return "15+"


def weekend_exposure(weekend_nights: int, week_nights: int) -> str:
    """Booking-level weekend exposure; a booking's adr is never split."""
    if weekend_nights + week_nights == 0:
        return "zero-night"
    if week_nights == 0:
        return "all-weekend"
    if weekend_nights == 0:
        return "all-weekday"
    return "mixed"


def add_derived(df: pd.DataFrame) -> pd.DataFrame:
    """Return a copy with derived columns used by every downstream table."""
    out = df.copy()
    out["arrival_date"] = pd.to_datetime(out["arrival_date"])
    out["arrival_month"] = out["arrival_date"].dt.strftime("%Y-%m")
    out["nights"] = out["stays_in_weekend_nights"].astype(int) + out[
        "stays_in_week_nights"
    ].astype(int)
    out["is_realised"] = out["reservation_status"] == "Check-Out"
    out["is_eligible"] = (
        (out["nights"] > 0) & (out["adr"] > 0) & (out["adr"] <= ADR_UPPER_BOUND)
    )
    out["lead_time_band"] = [lead_time_band(int(v)) for v in out["lead_time"]]
    out["los_band"] = [los_band(int(v)) for v in out["nights"]]
    out["weekend_exposure"] = [
        weekend_exposure(int(w), int(d))
        for w, d in zip(
            out["stays_in_weekend_nights"], out["stays_in_week_nights"], strict=True
        )
    ]
    return out


def weighted_adr(df: pd.DataFrame) -> float:
    """Room-night-weighted ADR over the rows given (already filtered)."""
    nights = float(df["nights"].sum())
    if nights == 0:
        return float("nan")
    return float((df["adr"] * df["nights"]).sum() / nights)


def slice_stats(df: pd.DataFrame) -> dict[str, Any]:
    """Standard slice summary: n, room-nights, ADR variants, selection.

    ``df`` is the full (unfiltered) slice; eligibility and the realised
    population are applied inside so every table reports them identically.
    """
    realised = df[df["is_realised"]]
    elig_real = realised[realised["is_eligible"]]
    elig_booked = df[df["is_eligible"]]
    bookings = len(df)
    realised_n = len(realised)
    return {
        "bookings": bookings,
        "realised_bookings": realised_n,
        "eligible_realised_bookings": len(elig_real),
        "eligible_booked_bookings": len(elig_booked),
        "realised_room_nights": int(elig_real["nights"].sum()),
        "booked_room_nights": int(elig_booked["nights"].sum()),
        "realised_adr": weighted_adr(elig_real),
        "booked_adr": weighted_adr(elig_booked),
        "booking_weighted_mean_adr": (
            float(elig_real["adr"].mean()) if len(elig_real) else float("nan")
        ),
        "median_booking_adr": (
            float(elig_real["adr"].median()) if len(elig_real) else float("nan")
        ),
        "did_not_stay_rate": (
            float(1.0 - realised_n / bookings) if bookings else float("nan")
        ),
        "eligible_share_of_realised": (
            float(len(elig_real) / realised_n) if realised_n else float("nan")
        ),
        "small_n": bool(len(elig_real) < SMALL_N_THRESHOLD),
    }


def group_stats(
    df: pd.DataFrame, group_cols: list[str], order: dict[str, list[str]] | None = None
) -> pd.DataFrame:
    """slice_stats for every group, sorted deterministically.

    ``order`` optionally fixes the sort order of a categorical column
    (e.g. lead-time bands in band order, not lexicographic order).
    """
    rows: list[dict[str, Any]] = []
    grouped = df.groupby(group_cols, sort=True, dropna=False)
    for key, sub in grouped:
        keys = key if isinstance(key, tuple) else (key,)
        row: dict[str, Any] = dict(zip(group_cols, keys, strict=True))
        row.update(slice_stats(sub))
        rows.append(row)
    out = pd.DataFrame(rows)
    if out.empty:
        return out
    sort_cols: list[str] = []
    for col in group_cols:
        if order and col in order:
            rank = {value: i for i, value in enumerate(order[col])}
            out[f"__rank_{col}"] = out[col].map(rank).fillna(len(rank))
            sort_cols.append(f"__rank_{col}")
        else:
            sort_cols.append(col)
    out = out.sort_values(sort_cols).drop(
        columns=[c for c in out.columns if c.startswith("__rank_")]
    )
    return out.reset_index(drop=True)


def modal_base_code(df: pd.DataFrame, hotel: str) -> tuple[str, int, bool]:
    """Most frequent reserved code among eligible realised bookings.

    Returns (code, count, tie). Tie -> alphabetically smallest code,
    with the tie reported (plan §2.2); the code is never assumed.
    """
    sub = df[(df["hotel"] == hotel) & df["is_realised"] & df["is_eligible"]]
    counts = sub["reserved_room_type"].value_counts()
    top = int(counts.max())
    winners = sorted(str(c) for c in counts[counts == top].index)
    return winners[0], top, len(winners) > 1


def standardised_channel_adr(
    df: pd.DataFrame, hotel: str
) -> dict[str, dict[str, float]]:
    """Arrival-month-standardised channel ADR per plan §2.3.

    Direct standardisation to the hotel's pooled monthly eligible-realised
    room-night distribution; months where a channel has zero eligible
    room-nights are dropped with weights renormalised, and the months
    dropped / weight covered are reported. Removes arrival-month mix only.
    """
    hotel_df = df[(df["hotel"] == hotel) & df["is_realised"] & df["is_eligible"]]
    monthly_nights = hotel_df.groupby("arrival_month")["nights"].sum()
    total = float(monthly_nights.sum())
    weights = {str(m): float(n) / total for m, n in monthly_nights.items()}
    result: dict[str, dict[str, float]] = {}
    for channel, sub in hotel_df.groupby("distribution_channel"):
        channel_monthly = sub.groupby("arrival_month").apply(
            weighted_adr, include_groups=False
        )
        covered = {str(m): float(v) for m, v in channel_monthly.items()}
        weight_covered = float(sum(weights[m] for m in covered))
        if weight_covered == 0:
            continue
        std_adr = float(
            sum(weights[m] * adr for m, adr in covered.items()) / weight_covered
        )
        result[str(channel)] = {
            "standardised_adr": std_adr,
            "months_dropped": float(len(weights) - len(covered)),
            "weight_covered": weight_covered,
        }
    return result


def rate_index(hotel_adr: float, combined_adr: float) -> float:
    """Rate index vs combined two-property market (=100)."""
    if math.isnan(hotel_adr) or math.isnan(combined_adr) or combined_adr == 0:
        return float("nan")
    return 100.0 * hotel_adr / combined_adr


def pct_change(new: float, old: float) -> float:
    """Percentage change, NaN-safe."""
    if math.isnan(new) or math.isnan(old) or old == 0:
        return float("nan")
    return 100.0 * (new / old - 1.0)


def round_floats(df: pd.DataFrame, digits: int = 6) -> pd.DataFrame:
    """Round float columns for byte-identical CSV output (plan §3)."""
    out = df.copy()
    for col in out.columns:
        if pd.api.types.is_float_dtype(out[col]):
            out[col] = out[col].round(digits)
    return out


def numpy_floats(values: list[float]) -> np.ndarray:
    """Typed helper so forecast code passes mypy without Any leaks."""
    return np.asarray(values, dtype=float)
