"""Day 36 — Hotel Competitor Rate Intelligence: data pipeline.

Downloads the Hotel Booking Demand data (Antonio, de Almeida & Nunes 2019,
CC BY 4.0) via the TidyTuesday mirror, asserts the documented anchors,
writes a committed slim gzip extract split by arrival year, then computes
every processed output FROM THE SLIM EXTRACT RE-READ FROM DISK, so live and
offline builds are byte-identical by construction.

Honesty core (plan §2): ``adr`` is the achieved/booked per-night rate
recorded in the PMS — not a published rack/BAR rate, not scraped or live
competitor pricing. No scraping is done. ``country``/``agent``/``company``
(fairness/identity) and ``assigned_room_type`` (settled at/after check-in)
are dropped from the slim extract.

CLI:
    python src/data_pipeline.py              # live download -> slim -> CSVs
    python src/data_pipeline.py --offline    # rebuild from committed slim
    python src/data_pipeline.py --use-cache  # alias of --offline
    python src/data_pipeline.py --synthetic  # labelled fallback, seed 42
        (refuses to clobber live outputs unless --output-dir is given)
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import requests

try:
    from src import forecast as fc
    from src import rate_metrics as rm
    from src import sql_queries
except ImportError:  # pragma: no cover - direct script execution
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from src import forecast as fc
    from src import rate_metrics as rm
    from src import sql_queries

SOURCE_URL: str = (
    "https://raw.githubusercontent.com/rfordatascience/tidytuesday/main/"
    "data/2020/2020-02-11/hotels.csv"
)
EXPECTED_ROWS: int = 119_390
EXPECTED_COLS: int = 32
EXPECTED_BYTES: int = 16_855_599
EXPECTED_BY_HOTEL: dict[str, int] = {"Resort Hotel": 40_060, "City Hotel": 79_330}
EXPECTED_STATUS: dict[str, int] = {
    "Check-Out": 75_166,
    "Canceled": 43_017,
    "No-Show": 1_207,
}
MONTH_NUMBERS: dict[str, int] = {
    name: i + 1
    for i, name in enumerate(
        [
            "January",
            "February",
            "March",
            "April",
            "May",
            "June",
            "July",
            "August",
            "September",
            "October",
            "November",
            "December",
        ]
    )
}
SLIM_COLUMNS: list[str] = [
    "hotel",
    "is_canceled",
    "reservation_status",
    "lead_time",
    "arrival_date",
    "stays_in_weekend_nights",
    "stays_in_week_nights",
    "meal",
    "market_segment",
    "distribution_channel",
    "reserved_room_type",
    "deposit_type",
    "customer_type",
    "adr",
]
PROCESSED_FILES: tuple[str, ...] = (
    "monthly_adr_index.csv",
    "seasonality_profile.csv",
    "room_type_premiums.csv",
    "channel_parity.csv",
    "segment_adr.csv",
    "lead_time_curve.csv",
    "booking_conditions.csv",
    "forecast_monthly.csv",
    "forecast_backtest.csv",
    "forecast_scores.csv",
    "cleaning_audit.csv",
    "powerbi_fact_rate_monthly.csv",
    "powerbi_fact_forecast_monthly.csv",
)


def project_root() -> Path:
    """Day folder root, resolved from this file (never from cwd alone)."""
    return Path(__file__).resolve().parents[1]


def fetch_raw(root: Path, attempts: int = 3) -> bytes:
    """One download with retry/backoff; stop after 3 failed attempts."""
    last_error: Exception | None = None
    for attempt in range(attempts):
        try:
            response = requests.get(SOURCE_URL, timeout=120)
            response.raise_for_status()
            raw_path = root / "data" / "raw" / "hotels.csv"
            raw_path.parent.mkdir(parents=True, exist_ok=True)
            raw_path.write_bytes(response.content)
            return bytes(response.content)
        except requests.RequestException as exc:  # pragma: no cover - network
            last_error = exc
            if attempt < attempts - 1:
                time.sleep(2**attempt)
    raise RuntimeError(f"download failed after {attempts} attempts: {last_error}")


def assert_anchors(df: pd.DataFrame) -> dict[str, Any]:
    """Assert every plan §3 anchor; fail loudly, never adjust silently."""
    nights = df["stays_in_weekend_nights"] + df["stays_in_week_nights"]
    checks: dict[str, Any] = {
        "rows": len(df),
        # df carries the derived arrival_date column on top of the 32 raw ones
        "cols": int(len(df.columns) - 1),
        "by_hotel": {k: int(v) for k, v in df["hotel"].value_counts().items()},
        "by_status": {
            k: int(v) for k, v in df["reservation_status"].value_counts().items()
        },
        "is_canceled_total": int(df["is_canceled"].sum()),
        "arrival_min": str(df["arrival_date"].min().date()),
        "arrival_max": str(df["arrival_date"].max().date()),
        "arrival_months": int(df["arrival_date"].dt.strftime("%Y-%m").nunique()),
        "adr_min": float(df["adr"].min()),
        "adr_max": float(df["adr"].max()),
        "adr_nonpositive": int((df["adr"] <= 0).sum()),
        "adr_nonpositive_checkout": int(
            ((df["adr"] <= 0) & (df["reservation_status"] == "Check-Out")).sum()
        ),
        "adr_over_1000": int((df["adr"] > 1000).sum()),
        "adr_over_1000_checkout": int(
            ((df["adr"] > 1000) & (df["reservation_status"] == "Check-Out")).sum()
        ),
        "zero_night": int((nights == 0).sum()),
        "zero_night_checkout": int(
            ((nights == 0) & (df["reservation_status"] == "Check-Out")).sum()
        ),
        "channel_ta_to": int((df["distribution_channel"] == "TA/TO").sum()),
        "channel_direct": int((df["distribution_channel"] == "Direct").sum()),
        "channel_gds": int((df["distribution_channel"] == "GDS").sum()),
        "channel_gds_resort": int(
            (
                (df["distribution_channel"] == "GDS") & (df["hotel"] == "Resort Hotel")
            ).sum()
        ),
        "channel_undefined": int((df["distribution_channel"] == "Undefined").sum()),
        "segment_undefined": int((df["market_segment"] == "Undefined").sum()),
        "deposit_non_refund": int((df["deposit_type"] == "Non Refund").sum()),
        "deposit_refundable": int((df["deposit_type"] == "Refundable").sum()),
        "meal_undefined": int((df["meal"] == "Undefined").sum()),
        "exact_duplicate_rows": int(df.duplicated().sum()),
    }
    expected: dict[str, Any] = {
        "rows": EXPECTED_ROWS,
        "cols": EXPECTED_COLS,
        "by_hotel": EXPECTED_BY_HOTEL,
        "by_status": EXPECTED_STATUS,
        "is_canceled_total": 44_224,
        "arrival_min": "2015-07-01",
        "arrival_max": "2017-08-31",
        "arrival_months": 26,
        "adr_nonpositive": 1_960,
        # CORRECTION (coder, 2026-12-13): brief/plan said 1,067 Check-Out
        # bookings with adr <= 0, but the live file measures 1,747
        # (City 1,079 + Resort 668; 2,781 room-nights, which does match
        # the brief). The brief's count was wrong, its room-nights right;
        # the measured value is asserted here and flagged in the
        # checkpoint/README rather than silently forced to 1,067.
        "adr_nonpositive_checkout": 1_747,
        "adr_over_1000": 1,
        "adr_over_1000_checkout": 0,
        "zero_night": 715,
        "zero_night_checkout": 680,
        "channel_ta_to": 97_870,
        "channel_direct": 14_645,
        "channel_gds": 193,
        "channel_gds_resort": 0,
        "channel_undefined": 5,
        "segment_undefined": 2,
        "deposit_non_refund": 14_587,
        "deposit_refundable": 162,
    }
    for key, want in expected.items():
        if checks[key] != want:
            raise AssertionError(f"anchor drift {key}: got {checks[key]}, want {want}")
    if abs(checks["adr_min"] - (-6.38)) > 1e-9 or checks["adr_max"] != 5400.0:
        raise AssertionError(
            f"adr range drift: {checks['adr_min']}..{checks['adr_max']}"
        )
    checkout = df["reservation_status"] == "Check-Out"
    if not bool(((df["is_canceled"] == 0) == checkout).all()):
        raise AssertionError("is_canceled = 0 is not equivalent to Check-Out")
    for hotel, want_dns in (("Resort Hotel", 11_122), ("City Hotel", 33_102)):
        got = int(((df["hotel"] == hotel) & ~checkout).sum())
        if got != want_dns:
            raise AssertionError(f"did-not-stay drift {hotel}: {got} != {want_dns}")
    return checks


def build_slim(raw: pd.DataFrame) -> pd.DataFrame:
    """14-column slim extract (plan §3), original row order preserved."""
    df = raw.copy()
    df["arrival_date"] = pd.to_datetime(
        {
            "year": df["arrival_date_year"],
            "month": df["arrival_date_month"].map(MONTH_NUMBERS),
            "day": df["arrival_date_day_of_month"],
        }
    )
    slim = df[SLIM_COLUMNS].copy()
    slim["arrival_date"] = slim["arrival_date"].dt.strftime("%Y-%m-%d")
    return slim


def write_slim(slim: pd.DataFrame, root: Path) -> dict[str, int]:
    """Year-split gzip parts, mtime=0 for deterministic bytes."""
    sizes: dict[str, int] = {}
    years = pd.to_datetime(slim["arrival_date"]).dt.year
    for year in (2015, 2016, 2017):
        part = slim[years == year]
        buffer = io.StringIO()
        part.to_csv(buffer, index=False, lineterminator="\n")
        path = root / "data" / "raw" / f"bookings_slim_{year}.csv.gz"
        path.parent.mkdir(parents=True, exist_ok=True)
        with (
            open(path, "wb") as handle,
            gzip.GzipFile(filename="", mode="wb", fileobj=handle, mtime=0) as gz,
        ):
            gz.write(buffer.getvalue().encode("utf-8"))
        sizes[path.name] = int(path.stat().st_size)
    return sizes


def read_slim(root: Path) -> pd.DataFrame:
    """Re-read the committed slim extract from disk (offline source)."""
    frames = [
        pd.read_csv(root / "data" / "raw" / f"bookings_slim_{year}.csv.gz")
        for year in (2015, 2016, 2017)
    ]
    return pd.concat(frames, ignore_index=True)


def _write_csv(df: pd.DataFrame, root: Path, name: str) -> None:
    path = root / "data" / "processed" / name
    path.parent.mkdir(parents=True, exist_ok=True)
    rm.round_floats(df).to_csv(path, index=False, lineterminator="\n")


def monthly_table(df: pd.DataFrame) -> pd.DataFrame:
    """Monthly ADR + index per hotel and Combined (26 arrival months)."""
    rows: list[dict[str, Any]] = []
    months = sorted(df["arrival_month"].unique())
    combined_adr: dict[str, float] = {}
    for month in months:
        sub = df[df["arrival_month"] == month]
        combined_adr[month] = rm.slice_stats(sub)["realised_adr"]
    for hotel in (*rm.HOTELS, rm.COMBINED):
        hotel_df = df if hotel == rm.COMBINED else df[df["hotel"] == hotel]
        adr_by_month: dict[str, float] = {}
        month_rows: list[dict[str, Any]] = []
        for month in months:
            stats = rm.slice_stats(hotel_df[hotel_df["arrival_month"] == month])
            adr_by_month[month] = float(stats["realised_adr"])
            month_rows.append(
                {
                    "arrival_month": month,
                    "hotel": hotel,
                    "bookings": stats["bookings"],
                    "eligible_realised_bookings": stats["eligible_realised_bookings"],
                    "eligible_booked_bookings": stats["eligible_booked_bookings"],
                    "realised_room_nights": stats["realised_room_nights"],
                    "booked_room_nights": stats["booked_room_nights"],
                    "realised_adr": stats["realised_adr"],
                    "booked_adr": stats["booked_adr"],
                    "booking_weighted_mean_adr": stats["booking_weighted_mean_adr"],
                    "median_booking_adr": stats["median_booking_adr"],
                    "did_not_stay_rate": stats["did_not_stay_rate"],
                    "rate_index_vs_combined": (
                        100.0
                        if hotel == rm.COMBINED
                        else rm.rate_index(
                            float(stats["realised_adr"]), combined_adr[month]
                        )
                    ),
                }
            )
        for i, row in enumerate(month_rows):
            row["yoy_pct"] = (
                rm.pct_change(adr_by_month[months[i]], adr_by_month[months[i - 12]])
                if i >= 12
                else float("nan")
            )
            rows.append(row)
    out = pd.DataFrame(rows)
    hotel_rank = {h: i for i, h in enumerate((*rm.HOTELS, rm.COMBINED))}
    out["__rank"] = out["hotel"].map(hotel_rank)
    return (
        out.sort_values(["arrival_month", "__rank"])
        .drop(columns="__rank")
        .reset_index(drop=True)
    )


def seasonality_table(monthly: pd.DataFrame) -> pd.DataFrame:
    """Calendar-month profile with observation counts (Jul/Aug 3, else 2)."""
    frame = monthly.copy()
    frame["calendar_month"] = frame["arrival_month"].str.slice(5, 7).astype(int)
    grouped = frame.groupby(["calendar_month", "hotel"], sort=True)
    out = grouped.agg(
        mean_monthly_realised_adr=("realised_adr", "mean"),
        observation_count=("realised_adr", "size"),
        mean_rate_index=("rate_index_vs_combined", "mean"),
    ).reset_index()
    hotel_rank = {h: i for i, h in enumerate((*rm.HOTELS, rm.COMBINED))}
    out["__rank"] = out["hotel"].map(hotel_rank)
    return (
        out.sort_values(["calendar_month", "__rank"])
        .drop(columns="__rank")
        .reset_index(drop=True)
    )


def room_type_table(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, str]]:
    """Within-hotel reserved-code premiums vs the modal base code."""
    frames: list[pd.DataFrame] = []
    base_codes: dict[str, str] = {}
    for hotel in rm.HOTELS:
        base, _, _ = rm.modal_base_code(df, hotel)
        base_codes[hotel] = base
        table = rm.group_stats(
            df[df["hotel"] == hotel], ["hotel", "reserved_room_type"]
        )
        total_eligible = int(table["eligible_realised_bookings"].sum())
        base_adr = float(
            table.loc[table["reserved_room_type"] == base, "realised_adr"].iloc[0]
        )
        table["room_nights"] = table["realised_room_nights"]
        table["share_of_eligible_realised_bookings"] = (
            table["eligible_realised_bookings"] / total_eligible
        )
        table["premium_pct_vs_base"] = [
            rm.pct_change(float(v), base_adr) for v in table["realised_adr"]
        ]
        table["is_base"] = table["reserved_room_type"] == base
        table["base_room_type"] = base
        frames.append(table)
    out = pd.concat(frames, ignore_index=True)
    cols = [
        "hotel",
        "reserved_room_type",
        "bookings",
        "eligible_realised_bookings",
        "room_nights",
        "share_of_eligible_realised_bookings",
        "realised_adr",
        "median_booking_adr",
        "premium_pct_vs_base",
        "is_base",
        "base_room_type",
        "small_n",
    ]
    return out[cols], base_codes


def channel_table(df: pd.DataFrame) -> pd.DataFrame:
    """Crude + month-standardised channel parity vs Direct = 100."""
    channels = ["TA/TO", "Direct", "Corporate", "GDS", "Undefined"]
    rows: list[dict[str, Any]] = []
    for hotel in rm.HOTELS:
        standardised = rm.standardised_channel_adr(df, hotel)
        direct_adr = rm.slice_stats(
            df[(df["hotel"] == hotel) & (df["distribution_channel"] == "Direct")]
        )["realised_adr"]
        direct_std = standardised.get("Direct", {}).get(
            "standardised_adr", float("nan")
        )
        for channel in channels:
            sub = df[(df["hotel"] == hotel) & (df["distribution_channel"] == channel)]
            stats = rm.slice_stats(sub)
            std = standardised.get(channel)
            if channel == "Undefined":
                # Plan §2.3: Undefined has no standardised value (flagged
                # small-n, unranked). Resort has exactly 1 eligible realised
                # Undefined booking; its weight covered is still printed
                # below via the raw standardisation diagnostics.
                std = None
                raw_std = standardised.get(channel)
            else:
                raw_std = std
            rows.append(
                {
                    "hotel": hotel,
                    "distribution_channel": channel,
                    "bookings": stats["bookings"],
                    "eligible_realised_bookings": stats["eligible_realised_bookings"],
                    "room_nights": stats["realised_room_nights"],
                    "realised_adr": stats["realised_adr"],
                    "median_booking_adr": stats["median_booking_adr"],
                    "did_not_stay_rate": stats["did_not_stay_rate"],
                    "crude_parity_vs_direct": rm.rate_index(
                        float(stats["realised_adr"]), float(direct_adr)
                    ),
                    "standardised_adr": (
                        std["standardised_adr"] if std else float("nan")
                    ),
                    "standardised_parity_vs_direct": (
                        rm.rate_index(std["standardised_adr"], float(direct_std))
                        if std
                        else float("nan")
                    ),
                    "standardisation_months_dropped": (
                        int(raw_std["months_dropped"]) if raw_std else float("nan")
                    ),
                    "standardisation_weight_covered": (
                        raw_std["weight_covered"] if raw_std else float("nan")
                    ),
                    "absent": bool(len(sub) == 0),
                    "small_n": stats["small_n"],
                }
            )
    return pd.DataFrame(rows)


def segment_table(df: pd.DataFrame) -> pd.DataFrame:
    """Market-segment ADR with eligible share (taxonomy kept separate)."""
    table = rm.group_stats(df, ["hotel", "market_segment"])
    table["room_nights"] = table["realised_room_nights"]
    cols = [
        "hotel",
        "market_segment",
        "bookings",
        "eligible_realised_bookings",
        "room_nights",
        "realised_adr",
        "median_booking_adr",
        "did_not_stay_rate",
        "eligible_share_of_realised",
        "small_n",
    ]
    return table[cols]


def lead_time_table(df: pd.DataFrame) -> pd.DataFrame:
    """Realised vs booked ADR + did-not-stay by lead-time band."""
    table = rm.group_stats(
        df,
        ["hotel", "lead_time_band"],
        order={"lead_time_band": list(rm.LEAD_TIME_BANDS)},
    )
    cols = [
        "hotel",
        "lead_time_band",
        "bookings",
        "realised_bookings",
        "eligible_realised_bookings",
        "eligible_booked_bookings",
        "realised_room_nights",
        "booked_room_nights",
        "realised_adr",
        "booked_adr",
        "did_not_stay_rate",
        "median_booking_adr",
    ]
    return table[cols]


def booking_conditions_table(df: pd.DataFrame) -> pd.DataFrame:
    """Long table: deposit / meal / customer / weekend / LOS dimensions."""
    dimensions: list[tuple[str, list[str] | None]] = [
        ("deposit_type", None),
        ("meal", None),
        ("customer_type", None),
        ("weekend_exposure", list(rm.WEEKEND_CATEGORIES)),
        ("los_band", ["0", *rm.LOS_BANDS]),
    ]
    frames: list[pd.DataFrame] = []
    for dimension, order in dimensions:
        table = rm.group_stats(
            df,
            ["hotel", dimension],
            order={dimension: order} if order else None,
        )
        table = table.rename(columns={dimension: "category"})
        table.insert(1, "dimension", dimension)
        frames.append(table)
    out = pd.concat(frames, ignore_index=True)
    out["room_nights"] = out["realised_room_nights"]
    cols = [
        "hotel",
        "dimension",
        "category",
        "bookings",
        "realised_bookings",
        "eligible_realised_bookings",
        "eligible_booked_bookings",
        "room_nights",
        "realised_adr",
        "booked_adr",
        "did_not_stay_rate",
        "eligible_share_of_realised",
        "median_booking_adr",
        "small_n",
    ]
    return out[cols]


def cleaning_audit_table(
    df: pd.DataFrame, anchors: dict[str, Any] | None, base_codes: dict[str, str]
) -> pd.DataFrame:
    """Eligibility audit per hotel x population (plan §2.2) + extras."""
    rows: list[dict[str, Any]] = []

    def add(
        hotel: str, population: str, metric: str, value: float, detail: str = ""
    ) -> None:
        rows.append(
            {
                "hotel": hotel,
                "population": population,
                "metric": metric,
                "value": value,
                "detail": detail,
            }
        )

    for hotel in (*rm.HOTELS, rm.COMBINED):
        hotel_df = df if hotel == rm.COMBINED else df[df["hotel"] == hotel]
        for population in ("realised", "booked"):
            sub = (
                hotel_df[hotel_df["is_realised"]]
                if population == "realised"
                else hotel_df
            )
            nights = sub["nights"]
            cond_zero_night = nights == 0
            cond_nonpositive = sub["adr"] <= 0
            cond_over = sub["adr"] > rm.ADR_UPPER_BOUND
            excluded = cond_zero_night | cond_nonpositive | cond_over
            add(hotel, population, "total_bookings", float(len(sub)))
            add(
                hotel,
                population,
                "eligible_bookings",
                float(int((~excluded).sum())),
            )
            add(
                hotel,
                population,
                "eligible_room_nights",
                float(sub.loc[~excluded, "nights"].sum()),
            )
            add(
                hotel,
                population,
                "excluded_combined_bookings",
                float(int(excluded.sum())),
            )
            add(
                hotel,
                population,
                "excluded_combined_share",
                float(excluded.mean()) if len(sub) else float("nan"),
            )
            for name, cond in (
                ("zero_night", cond_zero_night),
                ("adr_nonpositive", cond_nonpositive),
                ("adr_over_1000", cond_over),
            ):
                add(
                    hotel,
                    population,
                    f"excluded_{name}_bookings",
                    float(int(cond.sum())),
                )
                add(
                    hotel,
                    population,
                    f"excluded_{name}_room_nights",
                    float(sub.loc[cond, "nights"].sum()),
                )
            for bits in range(8):
                mask = (
                    (cond_zero_night == bool(bits & 1))
                    & (cond_nonpositive == bool(bits & 2))
                    & (cond_over == bool(bits & 4))
                )
                label = (
                    f"crosstab_zero_night_{int(bool(bits & 1))}"
                    f"_adr_nonpositive_{int(bool(bits & 2))}"
                    f"_adr_over_1000_{int(bool(bits & 4))}_bookings"
                )
                add(hotel, population, label, float(int(mask.sum())))
            include_nonpositive = sub[(nights > 0) & (sub["adr"] <= rm.ADR_UPPER_BOUND)]
            add(
                hotel,
                population,
                "adr_including_nonpositive_sensitivity",
                rm.weighted_adr(include_nonpositive),
                "nights > 0 AND adr <= 1000; labelled sensitivity only",
            )
            add(
                hotel,
                population,
                "headline_realised_adr" if population == "realised" else "booked_adr",
                rm.weighted_adr(sub[~excluded]),
            )
    if anchors is not None:
        add(
            "All",
            "all",
            "exact_duplicate_rows_kept",
            float(anchors["exact_duplicate_rows"]),
            "measured on full raw frame before slimming; never deduplicated",
        )
    add(
        "All",
        "all",
        "meal_undefined_bookings",
        float(int((df["meal"] == "Undefined").sum())),
    )
    for hotel in rm.HOTELS:
        code, count, tie = rm.modal_base_code(df, hotel)
        add(
            hotel,
            "realised",
            "modal_base_room_type_count",
            float(count),
            f"base code {code}; tie={tie}",
        )
        assert base_codes[hotel] == code
    return pd.DataFrame(rows)


def forecast_tables(
    monthly: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict[str, str]]:
    """Forecast monthly / backtest / scores tables (plan §2.4)."""
    months = sorted(monthly["arrival_month"].unique())
    future_months = ["2017-09", "2017-10", "2017-11", "2017-12"]
    monthly_rows: list[dict[str, Any]] = []
    backtest_rows: list[dict[str, Any]] = []
    score_rows_out: list[dict[str, Any]] = []
    winners: dict[str, str] = {}
    for hotel in rm.HOTELS:
        series_frame = monthly[monthly["hotel"] == hotel].sort_values("arrival_month")
        series = series_frame["realised_adr"].to_numpy(dtype=float)
        assert len(series) == 26
        bt = fc.backtest(series)
        scores = fc.score_rows(bt)
        winner = fc.choose_winner(scores)
        winners[hotel] = winner
        origin = len(series) - 1
        final = fc.method_forecasts(series, origin)
        final_fit = fc.fit_holt_winters(series)
        drift = fc.mean_yoy_drift(series, origin)
        for row in bt:
            backtest_rows.append(
                {
                    "origin_month": months[int(row["origin_index"])],
                    "horizon": int(row["horizon"]),
                    "forecast_month": months[
                        int(row["origin_index"]) + int(row["horizon"])
                    ],
                    "hotel": hotel,
                    "method": row["method"],
                    "actual_adr": row["actual_adr"],
                    "forecast_adr": row["forecast_adr"],
                    "error": row["error"],
                    "abs_pct_error": row["abs_pct_error"],
                }
            )
        for row in scores:
            is_hw = row["method"] == fc.METHOD_HW
            score_rows_out.append(
                {
                    "hotel": hotel,
                    "method": row["method"],
                    "horizon": row["horizon"],
                    "n_cells": row["n_cells"],
                    "mae": row["mae"],
                    "rmse": row["rmse"],
                    "mape_pct": row["mape_pct"],
                    "smape_pct": row["smape_pct"],
                    "is_winner": bool(
                        row["horizon"] == "pooled" and row["method"] == winner
                    ),
                    "final_drift": (
                        drift
                        if row["method"] == fc.METHOD_DRIFT
                        else 0.0 if row["method"] == fc.METHOD_PLAIN else float("nan")
                    ),
                    "hw_alpha": final_fit.alpha if is_hw else float("nan"),
                    "hw_beta": final_fit.beta if is_hw else float("nan"),
                    "hw_gamma": final_fit.gamma if is_hw else float("nan"),
                    "hw_phi": final_fit.phi if is_hw else float("nan"),
                }
            )
        for method in (fc.METHOD_DRIFT, fc.METHOD_HW, fc.METHOD_PLAIN):
            for i, month in enumerate(months):
                monthly_rows.append(
                    {
                        "month": month,
                        "hotel": hotel,
                        "method": method,
                        "actual_adr": float(series[i]),
                        "forecast_adr": float("nan"),
                        "interval_low": float("nan"),
                        "interval_high": float("nan"),
                        "is_forecast": False,
                        "is_headline": bool(method == winner),
                    }
                )
            if method == fc.METHOD_PLAIN:
                continue  # plain seasonal-naive: in-sample reference only
            for horizon, month in enumerate(future_months, start=1):
                forecast_value = final[method][horizon]
                low, high = fc.residual_interval(bt, method, horizon, forecast_value)
                monthly_rows.append(
                    {
                        "month": month,
                        "hotel": hotel,
                        "method": method,
                        "actual_adr": float("nan"),
                        "forecast_adr": forecast_value,
                        "interval_low": low,
                        "interval_high": high,
                        "is_forecast": True,
                        "is_headline": bool(method == winner),
                    }
                )
    monthly_out = (
        pd.DataFrame(monthly_rows)
        .sort_values(["hotel", "method", "month"])
        .reset_index(drop=True)
    )
    backtest_out = (
        pd.DataFrame(backtest_rows)
        .sort_values(["hotel", "method", "origin_month", "horizon"])
        .reset_index(drop=True)
    )
    scores_out = pd.DataFrame(score_rows_out)
    horizon_rank = {"1": 0, "2": 1, "3": 2, "4": 3, "pooled": 4}
    scores_out["__rank"] = scores_out["horizon"].map(horizon_rank)
    scores_out = (
        scores_out.sort_values(["hotel", "method", "__rank"])
        .drop(columns="__rank")
        .reset_index(drop=True)
    )
    return monthly_out, backtest_out, scores_out, winners


def powerbi_rate_fact(df: pd.DataFrame) -> pd.DataFrame:
    """Additive rate fact with population column (plan §5.1)."""
    frames: list[pd.DataFrame] = []
    grain = [
        "arrival_month",
        "hotel",
        "distribution_channel",
        "market_segment",
        "reserved_room_type",
    ]
    for population in ("realised", "booked"):
        base = df[df["is_realised"]] if population == "realised" else df
        grouped = base.groupby(grain, sort=True)
        fact = grouped.agg(
            bookings=("adr", "size"),
            did_not_stay_bookings=("is_realised", lambda s: int((~s).sum())),
        ).reset_index()
        eligible = base[base["is_eligible"]].copy()
        eligible["adr_nights"] = eligible["adr"] * eligible["nights"]
        elig_grouped = (
            eligible.groupby(grain, sort=True)
            .agg(
                eligible_bookings=("adr", "size"),
                room_nights=("nights", "sum"),
                sum_adr_nights=("adr_nights", "sum"),
                sum_adr=("adr", "sum"),
            )
            .reset_index()
        )
        fact = fact.merge(elig_grouped, on=grain, how="left")
        for col in ("eligible_bookings", "room_nights"):
            fact[col] = fact[col].fillna(0).astype(int)
        for col in ("sum_adr_nights", "sum_adr"):
            fact[col] = fact[col].fillna(0.0)
        fact.insert(len(grain), "population", population)
        frames.append(fact)
    out = pd.concat(frames, ignore_index=True)
    cols = [
        *grain,
        "population",
        "bookings",
        "eligible_bookings",
        "room_nights",
        "sum_adr_nights",
        "sum_adr",
        "did_not_stay_bookings",
    ]
    return out[cols].sort_values([*grain, "population"]).reset_index(drop=True)


def powerbi_forecast_fact(
    forecast_monthly: pd.DataFrame, forecast_scores: pd.DataFrame
) -> pd.DataFrame:
    """Forecast fact: actual and forecast never in one unlabelled column."""
    pooled = forecast_scores[forecast_scores["horizon"] == "pooled"][
        ["hotel", "method", "mape_pct"]
    ].rename(columns={"mape_pct": "backtest_pooled_mape_pct"})
    out = forecast_monthly.merge(pooled, on=["hotel", "method"], how="left")
    return out.sort_values(["hotel", "method", "month"]).reset_index(drop=True)


def build_processed(
    root: Path, anchors: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Compute all 13 processed CSVs from the slim extract on disk."""
    slim = read_slim(root)
    df = rm.add_derived(slim)
    monthly = monthly_table(df)
    room_types, base_codes = room_type_table(df)
    forecast_monthly, forecast_backtest, forecast_scores, winners = forecast_tables(
        monthly
    )
    tables: dict[str, pd.DataFrame] = {
        "monthly_adr_index.csv": monthly,
        "seasonality_profile.csv": seasonality_table(monthly),
        "room_type_premiums.csv": room_types,
        "channel_parity.csv": channel_table(df),
        "segment_adr.csv": segment_table(df),
        "lead_time_curve.csv": lead_time_table(df),
        "booking_conditions.csv": booking_conditions_table(df),
        "forecast_monthly.csv": forecast_monthly,
        "forecast_backtest.csv": forecast_backtest,
        "forecast_scores.csv": forecast_scores,
        "cleaning_audit.csv": cleaning_audit_table(df, anchors, base_codes),
        "powerbi_fact_rate_monthly.csv": powerbi_rate_fact(df),
        "powerbi_fact_forecast_monthly.csv": powerbi_forecast_fact(
            forecast_monthly, forecast_scores
        ),
    }
    assert tuple(tables) == PROCESSED_FILES
    for name, table in tables.items():
        _write_csv(table, root, name)
    # SQL cross-check runs here so a parity break fails the pipeline loudly;
    # the detailed tolerance assertions live in tests/test_sql.py.
    queries = sql_queries.run_all_queries(df, base_codes)
    if len(queries["q1"]) != 52 or len(queries["q2"]) != 28:
        raise AssertionError("SQL Q1/Q2 row-count cross-check failed")
    return {
        "rows": len(df),
        "base_codes": base_codes,
        "forecast_winners": winners,
        "processed_files": list(tables),
    }


def write_synthetic(root: Path, output_dir: Path | None) -> Path:
    """Labelled synthetic fallback (seed 42); refuses to clobber live data."""
    live_outputs = [
        root / "data" / "processed" / name
        for name in PROCESSED_FILES
        if (root / "data" / "processed" / name).exists()
    ]
    if live_outputs and output_dir is None:
        raise RuntimeError(
            "synthetic fallback refuses to clobber live outputs; "
            "pass --output-dir to write elsewhere"
        )
    target_root = output_dir if output_dir is not None else root
    rng = np.random.default_rng(42)
    n = 2000
    synthetic = pd.DataFrame(
        {
            "hotel": rng.choice(["Resort Hotel", "City Hotel"], size=n),
            "adr": np.round(rng.normal(100.0, 30.0, size=n).clip(5.0), 2),
            "lead_time": rng.integers(0, 365, size=n),
        }
    )
    out_path = target_root / "data" / "raw" / "bookings_synthetic.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "synthetic": True,
        "seed": 42,
        "note": "Labelled fallback only; never presented as findings.",
        "records": synthetic.to_dict(orient="records"),
    }
    out_path.write_text(json.dumps(payload), encoding="utf-8")
    source_path = target_root / "data" / "data_source.json"
    source_path.parent.mkdir(parents=True, exist_ok=True)
    source_path.write_text(
        json.dumps({"synthetic": True, "seed": 42}, indent=2) + "\n",
        encoding="utf-8",
    )
    return out_path


def run_live(root: Path) -> dict[str, Any]:
    """Fetch, assert anchors, write slim + provenance, build, delete raw."""
    content = fetch_raw(root)
    sha256 = hashlib.sha256(content).hexdigest()
    raw = pd.read_csv(io.BytesIO(content))
    raw["arrival_date"] = pd.to_datetime(
        {
            "year": raw["arrival_date_year"],
            "month": raw["arrival_date_month"].map(MONTH_NUMBERS),
            "day": raw["arrival_date_day_of_month"],
        }
    )
    anchors = assert_anchors(raw)
    slim = build_slim(raw.drop(columns=["arrival_date"]))
    sizes = write_slim(slim, root)
    source = {
        "source_url": SOURCE_URL,
        "citation": (
            "Antonio, N., de Almeida, A. & Nunes, L. (2019). Hotel booking "
            "demand datasets. Data in Brief, 22, 41-49. "
            "DOI 10.1016/j.dib.2018.11.126 (CC BY 4.0), via TidyTuesday mirror."
        ),
        "synthetic": False,
        "sha256": sha256,
        "bytes": len(content),
        "rows": len(raw),
        "columns": int(len(raw.columns) - 1),  # minus derived arrival_date
        "slim_columns": SLIM_COLUMNS,
        "slim_part_bytes": sizes,
        "anchors": anchors,
    }
    source_path = root / "data" / "data_source.json"
    source_path.write_text(json.dumps(source, indent=2) + "\n", encoding="utf-8")
    summary = build_processed(root, anchors=anchors)
    raw_path = root / "data" / "raw" / "hotels.csv"
    if raw_path.exists():
        raw_path.unlink()  # deleted before validate (plan §3)
    summary["sha256"] = sha256
    summary["bytes"] = len(content)
    return summary


def run_offline(root: Path) -> dict[str, Any]:
    """Rebuild processed CSVs from the committed slim extract, no network.

    The duplicate-row anchor lives in data_source.json (measured on the
    full raw frame at live-fetch time) so the audit table rebuilds
    byte-identically offline.
    """
    anchors: dict[str, Any] | None = None
    source_path = root / "data" / "data_source.json"
    if source_path.exists():
        anchors = json.loads(source_path.read_text(encoding="utf-8")).get("anchors")
    return build_processed(root, anchors=anchors)


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--use-cache", action="store_true")
    parser.add_argument("--synthetic", action="store_true")
    parser.add_argument("--output-dir", type=Path, default=None)
    args = parser.parse_args(argv)
    root = project_root()
    if args.synthetic:
        path = write_synthetic(root, args.output_dir)
        print(f"synthetic fallback written to {path} (seed 42, labelled)")
        return 0
    if args.offline or args.use_cache:
        summary = run_offline(root)
    else:
        summary = run_live(root)
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
