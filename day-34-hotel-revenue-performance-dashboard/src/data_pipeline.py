"""Day 34 — Hotel Revenue Performance Dashboard: data pipeline.

Downloads the Hotel Booking Demand data (Antonio, de Almeida & Nunes
2019, CC BY 4.0) via the TidyTuesday mirror, asserts the documented
anchors, writes a committed slim gzip extract split by arrival year,
then computes every processed aggregate FROM THE SLIM EXTRACT RE-READ
FROM DISK (SQL production path in src/sql_queries.py plus pandas
aggregates), so live and offline builds are identical by construction.

Honesty rule (plan section 2.2): booking data records rooms sold, never
rooms available, so occupancy and RevPAR are NOT observed. The headline
is occupied room-nights; the occupancy index (95th-percentile day = 100)
and scenario occupancy/RevPAR (explicit assumed rooms) are the only
labelled proxies. ADR is night-weighted over ADR-eligible room-nights
(adr > 0); currency units as recorded (source states no currency).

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
from datetime import date
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import requests

try:
    from src import sql_queries
except ImportError:  # pragma: no cover - direct script execution
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from src import sql_queries

SOURCE_URL: str = (
    "https://raw.githubusercontent.com/rfordatascience/tidytuesday/main/"
    "data/2020/2020-02-11/hotels.csv"
)
EXPECTED_ROWS: int = 119_390
EXPECTED_COLS: int = 32
EXPECTED_BY_HOTEL: dict[str, int] = {"Resort Hotel": 40_060, "City Hotel": 79_330}
EXPECTED_CANCELED_TOTAL: int = 44_224
EXPECTED_STATUS: dict[str, int] = {
    "Check-Out": 75_166,
    "Canceled": 43_017,
    "No-Show": 1_207,
}
TIMEOUT_SECONDS: int = 60
MAX_ATTEMPTS: int = 3
# The 27 columns listed in plan section 3.3, in order (the plan text says
# "28"; its own list contains 27 names — the list wins, see handoff).
SLIM_COLUMNS: tuple[str, ...] = (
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
DROPPED_COLUMNS: tuple[str, ...] = (
    "arrival_date_year",
    "arrival_date_month",
    "arrival_date_week_number",
    "arrival_date_day_of_month",
    "previous_bookings_not_canceled",
    "agent",
    "company",
)
ADR_EXTREME_THRESHOLD: float = 1000.0
REFERENCE_START: str = "2015-08-01"
REFERENCE_END: str = "2017-08-31"
EDGE_START: str = "2015-08-01"
LEAD_TIME_BUCKETS: tuple[tuple[int, int | None, str], ...] = (
    (0, 7, "0-7"),
    (8, 30, "8-30"),
    (31, 90, "31-90"),
    (91, 180, "91-180"),
    (181, None, "181+"),
)
MONTH_NUMBERS: dict[str, int] = {
    "January": 1,
    "February": 2,
    "March": 3,
    "April": 4,
    "May": 5,
    "June": 6,
    "July": 7,
    "August": 8,
    "September": 9,
    "October": 10,
    "November": 11,
    "December": 12,
}
ATTRIBUTION: str = (
    "Data: Antonio, N., de Almeida, A. & Nunes, L. (2019). Hotel booking "
    "demand datasets. Data in Brief, 22, 41-49. "
    "DOI 10.1016/j.dib.2018.11.126 (CC BY 4.0), via the TidyTuesday "
    "mirror (2020-02-11)."
)
ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
SLIM_PART_MAX_BYTES: int = 950_000


def download_raw(url: str, dest: Path) -> Path:
    """Download hotels.csv with up to MAX_ATTEMPTS attempts and backoff."""
    last_error: Exception | None = None
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            response = requests.get(url, timeout=TIMEOUT_SECONDS)
            response.raise_for_status()
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(response.content)
            return dest
        except requests.RequestException as exc:
            last_error = exc
            if attempt < MAX_ATTEMPTS:
                time.sleep(2**attempt)
    assert last_error is not None
    raise last_error


def load_raw(path: Path) -> pd.DataFrame:
    """Load raw hotels.csv keeping NULL strings as a category.

    keep_default_na=False stops the reader turning "NULL"/"NA" into NaN;
    children (which contains 4 "NA" strings) is coerced deliberately in
    build_slim and counted there.
    """
    return pd.read_csv(path, keep_default_na=False, low_memory=False)


def construct_arrival_date(frame: pd.DataFrame) -> pd.DataFrame:
    """Construct arrival_date from year/month-name/day; count mismatches.

    Adds ``arrival_date`` (datetime64) and ``week_number_mismatch``
    (source week number vs ISO week of the constructed date). The
    constructed date always wins; mismatches are reported, not dropped.
    Invalid calendar dates raise.
    """
    out = frame.copy()
    month = out["arrival_date_month"].map(MONTH_NUMBERS)
    if month.isna().any():
        bad = sorted(out.loc[month.isna(), "arrival_date_month"].unique())
        raise ValueError(f"Unknown arrival month names: {bad}")
    out["arrival_date"] = pd.to_datetime(
        {
            "year": out["arrival_date_year"].astype(int),
            "month": month.astype(int),
            "day": out["arrival_date_day_of_month"].astype(int),
        }
    )
    iso_week = out["arrival_date"].dt.isocalendar().week.astype(int)
    out["week_number_mismatch"] = iso_week != out["arrival_date_week_number"].astype(
        int
    )
    return out


def assert_anchors(frame: pd.DataFrame) -> dict[str, int]:
    """Assert documented shape/anchors; raise on any mismatch."""
    anchors: dict[str, int] = {
        "rows": len(frame),
        "columns": int(frame.shape[1]),
        "is_canceled_total": int(frame["is_canceled"].sum()),
    }
    for hotel, expected in EXPECTED_BY_HOTEL.items():
        anchors[f"rows_{hotel}"] = int((frame["hotel"] == hotel).sum())
        if anchors[f"rows_{hotel}"] != expected:
            raise ValueError(
                f"Anchor mismatch: {hotel} rows "
                f"{anchors[f'rows_{hotel}']} != {expected}"
            )
    for status, expected in EXPECTED_STATUS.items():
        anchors[f"status_{status}"] = int((frame["reservation_status"] == status).sum())
        if anchors[f"status_{status}"] != expected:
            raise ValueError(
                f"Anchor mismatch: status {status} "
                f"{anchors[f'status_{status}']} != {expected}"
            )
    if anchors["rows"] != EXPECTED_ROWS or anchors["columns"] != EXPECTED_COLS:
        raise ValueError(
            f"Anchor mismatch: shape {anchors['rows']}x{anchors['columns']} "
            f"!= {EXPECTED_ROWS}x{EXPECTED_COLS}"
        )
    if anchors["is_canceled_total"] != EXPECTED_CANCELED_TOTAL:
        raise ValueError(
            f"Anchor mismatch: is_canceled total "
            f"{anchors['is_canceled_total']} != {EXPECTED_CANCELED_TOTAL}"
        )
    return anchors


def build_slim(frame: pd.DataFrame) -> pd.DataFrame:
    """Build the slim extract frame (plan section 3.3) from raw rows."""
    work = construct_arrival_date(frame)
    work["booking_id"] = np.arange(len(work), dtype=int)
    work["children"] = (
        pd.to_numeric(work["children"], errors="coerce").fillna(0).astype(int)
    )
    work["arrival_date"] = work["arrival_date"].dt.strftime("%Y-%m-%d")
    slim = work[list(SLIM_COLUMNS)].copy()
    slim = slim.sort_values(
        ["hotel", "arrival_date", "booking_id"], kind="mergesort"
    ).reset_index(drop=True)
    return slim


def _slim_csv_bytes(frame: pd.DataFrame) -> bytes:
    """Serialise slim rows deterministically (adr %.2f, LF endings)."""
    out = frame.copy()
    out["adr"] = out["adr"].map(lambda value: f"{float(value):.2f}")
    text: str = out.to_csv(index=False, lineterminator="\n")
    return text.encode("utf-8")


def _gzip_bytes(payload: bytes) -> bytes:
    """Gzip with mtime=0 and no stored filename (byte-deterministic)."""
    buffer = io.BytesIO()
    with gzip.GzipFile(
        filename="", mode="wb", fileobj=buffer, mtime=0, compresslevel=9
    ) as handle:
        handle.write(payload)
    return buffer.getvalue()


def write_slim_parts(slim: pd.DataFrame, raw_dir: Path) -> list[Path]:
    """Write slim gzip parts split by arrival year.

    If a year part would be >= 950,000 bytes it is split by hotel x year
    instead (plan section 3.3 contingency). Returns sorted part paths.
    """
    raw_dir.mkdir(parents=True, exist_ok=True)
    for stale in raw_dir.glob("bookings_slim_*.csv.gz"):
        stale.unlink()
    written: list[Path] = []
    years = sorted(slim["arrival_date"].str[:4].unique())
    for year in years:
        part = slim[slim["arrival_date"].str[:4] == year]
        payload = _gzip_bytes(_slim_csv_bytes(part))
        if len(payload) < SLIM_PART_MAX_BYTES:
            path = raw_dir / f"bookings_slim_{year}.csv.gz"
            path.write_bytes(payload)
            written.append(path)
        else:
            for hotel in sorted(part["hotel"].unique()):
                slug = "resort" if hotel == "Resort Hotel" else "city"
                sub = part[part["hotel"] == hotel]
                path = raw_dir / f"bookings_slim_{slug}_{year}.csv.gz"
                path.write_bytes(_gzip_bytes(_slim_csv_bytes(sub)))
                written.append(path)
    return sorted(written)


def read_slim_parts(raw_dir: Path) -> pd.DataFrame:
    """Read all committed slim parts (sorted glob) into one frame."""
    parts = sorted(raw_dir.glob("bookings_slim_*.csv.gz"))
    if not parts:
        raise FileNotFoundError(f"No bookings_slim_*.csv.gz parts in {raw_dir}")
    frames = [
        pd.read_csv(part, keep_default_na=False, low_memory=False) for part in parts
    ]
    slim = pd.concat(frames, ignore_index=True)
    slim = slim.sort_values(
        ["hotel", "arrival_date", "booking_id"], kind="mergesort"
    ).reset_index(drop=True)
    return slim[list(SLIM_COLUMNS)]


def _nights(frame: pd.DataFrame) -> pd.Series:
    """Total nights per booking."""
    return frame["stays_in_weekend_nights"] + frame["stays_in_week_nights"]


def cleaning_audit(slim: pd.DataFrame) -> pd.DataFrame:
    """Pre-registered cleaning-rule counts per hotel plus combined.

    Slim-derivable only, so the offline rebuild reproduces this file
    byte-identically. Raw-only counts (week-number mismatches, children
    NA) live in data_source.json.
    """
    rows: list[dict[str, Any]] = []
    groups: list[tuple[str, pd.DataFrame]] = [
        (hotel, slim[slim["hotel"] == hotel])
        for hotel in sorted(slim["hotel"].unique())
    ]
    groups.append(("Both hotels combined", slim))
    for hotel, group in groups:
        nights = _nights(group)
        checkout = group["reservation_status"] == "Check-Out"
        checks: dict[str, int] = {
            "total_bookings": len(group),
            "checkout_bookings": int(checkout.sum()),
            "checkout_zero_nights": int((checkout & (nights == 0)).sum()),
            "checkout_adr_le0_bookings": int(
                (checkout & (nights > 0) & (group["adr"] <= 0)).sum()
            ),
            "checkout_adr_le0_room_nights": int(
                nights[checkout & (nights > 0) & (group["adr"] <= 0)].sum()
            ),
            "checkout_adr_gt1000_bookings": int(
                (checkout & (group["adr"] > ADR_EXTREME_THRESHOLD)).sum()
            ),
            "adr_gt1000_bookings_all_statuses": int(
                (group["adr"] > ADR_EXTREME_THRESHOLD).sum()
            ),
            "slim_duplicate_rows_excl_booking_id": int(
                group.drop(columns=["booking_id"]).duplicated().sum()
            ),
            "country_null_string": int((group["country"] == "NULL").sum()),
            "cancelled_or_no_show_bookings": int((group["is_canceled"] == 1).sum()),
        }
        total = checks["total_bookings"]
        for check in sorted(checks):
            rows.append(
                {
                    "hotel": hotel,
                    "check": check,
                    "count": checks[check],
                    "share_of_bookings": checks[check] / total if total else np.nan,
                }
            )
    return pd.DataFrame(rows)


def expand_nights(slim: pd.DataFrame) -> pd.DataFrame:
    """Expand Check-Out bookings to one row per occupied room-night."""
    checkout = slim[slim["reservation_status"] == "Check-Out"].copy()
    checkout["nights"] = _nights(checkout)
    checkout = checkout[checkout["nights"] > 0]
    repeats = checkout["nights"].astype(int).to_numpy()
    expanded = checkout.loc[checkout.index.repeat(repeats)].copy()
    offsets: np.ndarray = (
        np.concatenate([np.arange(n) for n in repeats])
        if len(repeats)
        else np.array([], dtype=int)
    )
    expanded["night_date"] = (
        pd.to_datetime(expanded["arrival_date"])
        + pd.to_timedelta(np.asarray(offsets), unit="D")
    ).dt.strftime("%Y-%m-%d")
    expanded["adr_eligible"] = expanded["adr"] > 0
    expanded["revenue_proxy"] = np.where(expanded["adr_eligible"], expanded["adr"], 0.0)
    return expanded.reset_index(drop=True)


def occupancy_reference(daily: pd.DataFrame) -> dict[str, float]:
    """Per-hotel 95th-percentile daily occupied room-nights (reference
    window 2015-08-01..2017-08-31, numpy linear interpolation)."""
    window = daily[
        (daily["night_date"] >= REFERENCE_START)
        & (daily["night_date"] <= REFERENCE_END)
    ]
    reference: dict[str, float] = {}
    for hotel in sorted(window["hotel"].unique()):
        values = window.loc[window["hotel"] == hotel, "occupied_room_nights"]
        reference[hotel] = float(np.percentile(values.to_numpy(dtype=float), 95))
    return reference


def scenario_kpis(
    occupied_room_nights: float,
    revenue_proxy: float,
    assumed_rooms: int,
    days: int,
    max_daily_occupied: float,
) -> dict[str, float | bool]:
    """Scenario occupancy/RevPAR for an explicit assumed room count.

    Labelled assumption-driven wherever shown; ``impossible`` is True
    when assumed rooms < max daily occupied room-nights (scenario
    occupancy would exceed 100% on that day).
    """
    if assumed_rooms <= 0 or days <= 0:
        raise ValueError("assumed_rooms and days must be positive")
    capacity = assumed_rooms * days
    return {
        "scenario_occupancy": occupied_room_nights / capacity,
        "scenario_revpar": revenue_proxy / capacity,
        "impossible": bool(assumed_rooms < max_daily_occupied),
    }


def _daily_frame(slim: pd.DataFrame, conn: Any) -> pd.DataFrame:
    """Daily night KPIs from SQL Q1, reindexed to a full date range."""
    core = sql_queries.daily_night_kpis(conn)
    expanded = expand_nights(slim)
    # Full-data parity assert: SQL totals must equal pandas expansion.
    sql_occupied = int(core["occupied_room_nights"].sum())
    sql_revenue = float(core["revenue_proxy"].sum())
    if sql_occupied != len(expanded) or not np.isclose(
        sql_revenue, float(expanded["revenue_proxy"].sum()), atol=1e-6
    ):
        raise ValueError("SQL Q1 totals disagree with pandas night expansion")
    start = str(core["night_date"].min())
    end = str(core["night_date"].max())
    all_dates = pd.date_range(start, end, freq="D").strftime("%Y-%m-%d")
    frames: list[pd.DataFrame] = []
    for hotel in sorted(core["hotel"].unique()):
        part = core[core["hotel"] == hotel].set_index("night_date").reindex(all_dates)
        part.index.name = "night_date"
        part = part.reset_index().rename(columns={"index": "night_date"})
        part["hotel"] = hotel
        for column in (
            "occupied_room_nights",
            "adr_eligible_room_nights",
            "revenue_proxy",
        ):
            part[column] = part[column].fillna(0)
        part["occupied_room_nights"] = part["occupied_room_nights"].astype(int)
        part["adr_eligible_room_nights"] = part["adr_eligible_room_nights"].astype(int)
        frames.append(part)
    daily = pd.concat(frames, ignore_index=True)
    daily["excluded_adr_le0_room_nights"] = (
        daily["occupied_room_nights"] - daily["adr_eligible_room_nights"]
    )
    daily["adr"] = np.where(
        daily["adr_eligible_room_nights"] > 0,
        daily["revenue_proxy"] / daily["adr_eligible_room_nights"],
        np.nan,
    )
    reference = occupancy_reference(daily)
    daily["occupancy_index"] = [
        (
            100.0 * row.occupied_room_nights / reference[row.hotel]
            if reference[row.hotel] > 0
            else np.nan
        )
        for row in daily.itertuples()
    ]
    daily["weekday"] = pd.to_datetime(daily["night_date"]).dt.day_name().str[:3]
    daily["is_edge_truncated"] = (daily["night_date"] < REFERENCE_START) | (
        daily["night_date"] > REFERENCE_END
    )
    daily = daily.sort_values(["hotel", "night_date"], kind="mergesort")
    columns = [
        "hotel",
        "night_date",
        "weekday",
        "occupied_room_nights",
        "adr_eligible_room_nights",
        "excluded_adr_le0_room_nights",
        "revenue_proxy",
        "adr",
        "occupancy_index",
        "is_edge_truncated",
    ]
    return daily[columns].reset_index(drop=True)


def _weekly_frame(conn: Any, reference: dict[str, float]) -> pd.DataFrame:
    """Weekly night KPIs from SQL Q2 plus ISO fields and index."""
    weekly = sql_queries.weekly_night_kpis(conn)
    starts = pd.to_datetime(weekly["week_start"])
    iso = starts.dt.isocalendar()
    weekly["iso_year"] = iso.year.astype(int)
    weekly["iso_week"] = iso.week.astype(int)
    weekly["is_partial_week"] = weekly["is_complete_week"] == 0
    weekly["excluded_adr_le0_room_nights"] = (
        weekly["occupied_room_nights"] - weekly["adr_eligible_room_nights"]
    )
    weekly["occupancy_index"] = [
        (
            100.0 * row.occupied_room_nights / (reference[row.hotel] * 7)
            if row.is_complete_week
            else np.nan
        )
        for row in weekly.itertuples()
    ]
    weekly["adr_4w_rolling_mean"] = np.where(
        weekly["revenue_4w_rolling_mean"].notna()
        & (weekly["adr_eligible_room_nights"] > 0),
        np.nan,
        np.nan,
    )
    # ADR rolling: 4-week revenue rolling / 4-week eligible rolling is not
    # in Q2; compute deterministically from complete weeks here.
    weekly = weekly.sort_values(["hotel", "week_start"], kind="mergesort")
    for hotel in sorted(weekly["hotel"].unique()):
        mask = (weekly["hotel"] == hotel) & (weekly["is_complete_week"] == 1)
        eligible_rolling = weekly.loc[mask, "adr_eligible_room_nights"].rolling(4).sum()
        revenue_rolling = weekly.loc[mask, "revenue_proxy"].rolling(4).sum()
        weekly.loc[mask, "adr_4w_rolling_mean"] = np.where(
            eligible_rolling.notna() & (eligible_rolling > 0),
            revenue_rolling / eligible_rolling,
            np.nan,
        )
    columns = [
        "hotel",
        "iso_year",
        "iso_week",
        "week_start",
        "is_partial_week",
        "occupied_room_nights",
        "adr_eligible_room_nights",
        "excluded_adr_le0_room_nights",
        "revenue_proxy",
        "adr",
        "occupancy_index",
        "wow_base_occupied_room_nights",
        "wow_occupied_pct",
        "wow_revenue_pct",
        "occupied_4w_rolling_mean",
        "revenue_4w_rolling_mean",
        "adr_4w_rolling_mean",
    ]
    return weekly[columns].reset_index(drop=True)


def build_kpi_summary(
    slim: pd.DataFrame, daily: pd.DataFrame, conn: Any
) -> pd.DataFrame:
    """Per-hotel headline KPIs plus a both-hotels-combined row.

    Combined row: additive quantities and night-weighted ADR / overall
    cancellation rate only; no combined occupancy index (references
    differ per hotel), so that field is empty there.
    """
    reference = occupancy_reference(daily)
    sensitivity = sql_queries.run_query(conn, sql_queries.ADR_SENSITIVITY_SQL)
    sens = {row.hotel: row for row in sensitivity.itertuples()}
    rows: list[dict[str, Any]] = []
    groups: list[tuple[str, pd.DataFrame]] = [
        (hotel, slim[slim["hotel"] == hotel])
        for hotel in sorted(slim["hotel"].unique())
    ]
    groups.append(("Both hotels combined", slim))
    for hotel, group in groups:
        nights = _nights(group)
        checkout_mask = group["reservation_status"] == "Check-Out"
        checkout = group[checkout_mask]
        checkout_nights = nights[checkout_mask]
        eligible = checkout_mask & (nights > 0) & (group["adr"] > 0)
        occupied = int(checkout_nights[checkout_nights > 0].sum())
        eligible_nights = int(nights[eligible].sum())
        revenue = float((group.loc[eligible, "adr"] * nights[eligible]).sum())
        if hotel in sens:
            row = sens[hotel]
            adr_incl = float(row.revenue_incl_invalid / row.all_nights)
            adr_excl = float(
                row.revenue_excl_extreme / row.eligible_nights_excl_extreme
            )
        else:
            all_nights = int(checkout_nights[checkout_nights > 0].sum())
            adr_incl = float(
                (checkout["adr"] * checkout_nights[checkout_nights > 0]).sum()
                / all_nights
            )
            excl_mask = eligible & (group["adr"] <= ADR_EXTREME_THRESHOLD)
            adr_excl = float(
                (group.loc[excl_mask, "adr"] * nights[excl_mask]).sum()
                / nights[excl_mask].sum()
            )
        guests = group["adults"] + group["children"] + group["babies"]
        cancelled_mask = group["is_canceled"] == 1
        cancelled_value = float(
            (
                group.loc[cancelled_mask & (nights > 0) & (group["adr"] > 0), "adr"]
                * nights[cancelled_mask & (nights > 0) & (group["adr"] > 0)]
            ).sum()
        )
        rows.append(
            {
                "hotel": hotel,
                "bookings": len(group),
                "checkouts": int(checkout_mask.sum()),
                "canceled": int((group["reservation_status"] == "Canceled").sum()),
                "no_show": int((group["reservation_status"] == "No-Show").sum()),
                "cancellation_rate": float(group["is_canceled"].mean()),
                "occupied_room_nights": occupied,
                "adr_eligible_room_nights": eligible_nights,
                "excluded_adr_le0_room_nights": occupied - eligible_nights,
                "revenue_proxy": revenue,
                "adr": revenue / eligible_nights if eligible_nights else np.nan,
                "adr_incl_invalid": adr_incl,
                "adr_excl_extreme": adr_excl,
                "median_booking_adr": float(
                    checkout.loc[
                        (checkout_nights > 0) & (checkout["adr"] > 0), "adr"
                    ].median()
                ),
                "cancelled_room_nights": int(nights[cancelled_mask].sum()),
                "cancelled_value_proxy": cancelled_value,
                "occupancy_reference_daily": reference.get(hotel, np.nan),
                "guests_per_occupied_room": (
                    float((guests[checkout_mask] * checkout_nights).sum() / occupied)
                    if occupied
                    else np.nan
                ),
                "repeat_guest_share": float(group["is_repeated_guest"].mean()),
                "special_requests_per_booking": float(
                    group["total_of_special_requests"].mean()
                ),
                "parking_per_booking": float(
                    group["required_car_parking_spaces"].mean()
                ),
                "room_type_change_share": float(
                    (
                        checkout["assigned_room_type"] != checkout["reserved_room_type"]
                    ).mean()
                ),
                "median_lead_time": float(group["lead_time"].median()),
                "median_length_of_stay_checkout": float(
                    checkout_nights[checkout_nights > 0].median()
                ),
            }
        )
    return pd.DataFrame(rows)


def build_monthly_kpis(
    daily: pd.DataFrame, reference: dict[str, float]
) -> pd.DataFrame:
    """Monthly night-grain KPIs; YoY only in the Jul 2016-Aug 2017
    overlap (2015 is Jul-Dec, 2017 is Jan-Aug: no annual totals)."""
    work = daily.copy()
    work["month"] = work["night_date"].str[:7]
    grouped = (
        work.groupby(["hotel", "month"], as_index=False)
        .agg(
            days=("night_date", "count"),
            occupied_room_nights=("occupied_room_nights", "sum"),
            adr_eligible_room_nights=("adr_eligible_room_nights", "sum"),
            revenue_proxy=("revenue_proxy", "sum"),
        )
        .sort_values(["hotel", "month"], kind="mergesort")
    )
    grouped["adr"] = grouped["revenue_proxy"] / grouped["adr_eligible_room_nights"]
    grouped["occupancy_index"] = [
        (
            100.0 * row.occupied_room_nights / (reference[row.hotel] * row.days)
            if reference[row.hotel] > 0
            else np.nan
        )
        for row in grouped.itertuples()
    ]
    grouped["is_edge_truncated"] = (grouped["month"] < "2015-08") | (
        grouped["month"] > "2017-08"
    )
    grouped["yoy_occupied_pct"] = np.nan
    grouped["yoy_adr_pct"] = np.nan
    grouped["yoy_base_occupied_room_nights"] = np.nan
    lookup = {(row.hotel, row.month): row for row in grouped.itertuples()}
    for index, row in grouped.iterrows():
        month = str(row["month"])
        if "2016-07" <= month <= "2017-08":
            prior = f"{int(month[:4]) - 1}{month[4:]}"
            base = lookup.get((row["hotel"], prior))
            if base is not None and base.occupied_room_nights > 0:
                grouped.loc[index, "yoy_base_occupied_room_nights"] = (
                    base.occupied_room_nights
                )
                grouped.loc[index, "yoy_occupied_pct"] = (
                    100.0
                    * (row["occupied_room_nights"] - base.occupied_room_nights)
                    / base.occupied_room_nights
                )
                grouped.loc[index, "yoy_adr_pct"] = (
                    100.0 * (row["adr"] - base.adr) / base.adr
                )
    return grouped.reset_index(drop=True)


def build_arrival_cohort_weekly(slim: pd.DataFrame) -> pd.DataFrame:
    """Weekly arrival-cohort KPIs: bookings, cancellation split,
    cancelled room-nights/value (grain: arrival week, not night-date)."""
    work = slim.copy()
    arrival = pd.to_datetime(work["arrival_date"])
    work["week_start"] = (
        arrival - pd.to_timedelta(arrival.dt.day_of_week, unit="D")
    ).dt.strftime("%Y-%m-%d")
    work["nights"] = _nights(work)
    rows: list[dict[str, Any]] = []
    for (hotel, week_start), group in work.groupby(["hotel", "week_start"], sort=True):
        nights = group["nights"]
        cancelled = group["is_canceled"] == 1
        value_mask = cancelled & (nights > 0) & (group["adr"] > 0)
        start = pd.Timestamp(str(week_start))
        rows.append(
            {
                "hotel": hotel,
                "iso_year": int(start.isocalendar().year),
                "iso_week": int(start.isocalendar().week),
                "week_start": week_start,
                "is_partial_week": bool(
                    start < pd.Timestamp("2015-07-01")
                    or start + pd.Timedelta(days=6) > pd.Timestamp("2017-08-31")
                    or start < pd.Timestamp("2015-07-06")
                ),
                "bookings": len(group),
                "checkouts": int((group["reservation_status"] == "Check-Out").sum()),
                "canceled": int((group["reservation_status"] == "Canceled").sum()),
                "no_show": int((group["reservation_status"] == "No-Show").sum()),
                "cancellation_rate": float(group["is_canceled"].mean()),
                "canceled_rate": float(
                    (group["reservation_status"] == "Canceled").mean()
                ),
                "no_show_rate": float(
                    (group["reservation_status"] == "No-Show").mean()
                ),
                "cancelled_room_nights": int(nights[cancelled].sum()),
                "cancelled_value_proxy": float(
                    (group.loc[value_mask, "adr"] * nights[value_mask]).sum()
                ),
                "median_lead_time": float(group["lead_time"].median()),
            }
        )
    frame = pd.DataFrame(rows).sort_values(["hotel", "week_start"], kind="mergesort")
    frame["cancellation_rate_4w_rolling"] = np.nan
    for hotel in sorted(frame["hotel"].unique()):
        mask = (frame["hotel"] == hotel) & (~frame["is_partial_week"])
        frame.loc[mask, "cancellation_rate_4w_rolling"] = (
            frame.loc[mask, "cancellation_rate"].rolling(4).mean()
        )
    return frame.reset_index(drop=True)


def build_weekday_profile(
    daily: pd.DataFrame, reference: dict[str, float]
) -> pd.DataFrame:
    """Weekday profile over non-edge night-dates (Mon-Sun per hotel)."""
    work = daily[~daily["is_edge_truncated"]].copy()
    work["weekday_num"] = pd.to_datetime(work["night_date"]).dt.day_of_week
    grouped = (
        work.groupby(["hotel", "weekday_num"], as_index=False)
        .agg(
            days=("night_date", "count"),
            mean_occupied_room_nights=("occupied_room_nights", "mean"),
            total_occupied_room_nights=("occupied_room_nights", "sum"),
            adr_eligible_room_nights=("adr_eligible_room_nights", "sum"),
            revenue_proxy=("revenue_proxy", "sum"),
            mean_occupancy_index=("occupancy_index", "mean"),
        )
        .sort_values(["hotel", "weekday_num"], kind="mergesort")
    )
    names = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    grouped["weekday"] = grouped["weekday_num"].map(lambda num: names[int(num)])
    grouped["adr"] = grouped["revenue_proxy"] / grouped["adr_eligible_room_nights"]
    grouped["is_weekend"] = grouped["weekday_num"] >= 5
    grouped["occupancy_reference_daily"] = grouped["hotel"].map(reference)
    columns = [
        "hotel",
        "weekday_num",
        "weekday",
        "is_weekend",
        "days",
        "mean_occupied_room_nights",
        "total_occupied_room_nights",
        "adr_eligible_room_nights",
        "revenue_proxy",
        "adr",
        "mean_occupancy_index",
        "occupancy_reference_daily",
    ]
    return grouped[columns].reset_index(drop=True)


def build_lead_time_los(slim: pd.DataFrame) -> pd.DataFrame:
    """Lead-time and length-of-stay summaries (overall + by channel)."""
    rows: list[dict[str, Any]] = []
    groups: list[tuple[str, str, str, pd.DataFrame]] = []
    for hotel in sorted(slim["hotel"].unique()):
        part = slim[slim["hotel"] == hotel]
        groups.append((hotel, "overall", "all bookings", part))
        for channel in sorted(part["distribution_channel"].unique()):
            groups.append(
                (
                    hotel,
                    "distribution_channel",
                    str(channel),
                    part[part["distribution_channel"] == channel],
                )
            )
    for hotel, group_type, group_value, group in groups:
        nights = _nights(group)
        checkout = group["reservation_status"] == "Check-Out"
        checkout_nights = nights[checkout]
        guests = group["adults"] + group["children"] + group["babies"]
        occupied = int(checkout_nights[checkout_nights > 0].sum())
        rows.append(
            {
                "hotel": hotel,
                "group_type": group_type,
                "group_value": group_value,
                "n_bookings": len(group),
                "lead_time_median": float(group["lead_time"].median()),
                "lead_time_q1": float(group["lead_time"].quantile(0.25)),
                "lead_time_q3": float(group["lead_time"].quantile(0.75)),
                "lead_time_mean": float(group["lead_time"].mean()),
                "los_median_checkout": (
                    float(checkout_nights[checkout_nights > 0].median())
                    if occupied
                    else np.nan
                ),
                "los_mean_checkout": (
                    float(checkout_nights[checkout_nights > 0].mean())
                    if occupied
                    else np.nan
                ),
                "weekend_night_share": (
                    float(
                        group.loc[checkout, "stays_in_weekend_nights"].sum() / occupied
                    )
                    if occupied
                    else np.nan
                ),
                "guests_per_occupied_room": (
                    float((guests[checkout] * checkout_nights).sum() / occupied)
                    if occupied
                    else np.nan
                ),
                "cancellation_rate": float(group["is_canceled"].mean()),
            }
        )
    frame = pd.DataFrame(rows)
    return frame.sort_values(
        ["hotel", "group_type", "group_value"], kind="mergesort"
    ).reset_index(drop=True)


def seasonal_naive_benchmark(weekly: pd.DataFrame) -> pd.DataFrame:
    """Seasonal-naive (t-52) benchmark backtest, final 52 complete weeks.

    A labelled benchmark, not a forecasting model. Also reports the
    naive t-1 reference. MAE/MAPE per hotel in summary rows.
    """
    complete = weekly[~weekly["is_partial_week"]].copy()
    rows: list[dict[str, Any]] = []
    for hotel in sorted(complete["hotel"].unique()):
        part = complete[complete["hotel"] == hotel].sort_values(
            "week_start", kind="mergesort"
        )
        actual = part["occupied_room_nights"].to_numpy(dtype=float)
        starts = part["week_start"].tolist()
        iso_years = part["iso_year"].tolist()
        iso_weeks = part["iso_week"].tolist()
        backtest = min(52, len(part) - 52)
        if backtest <= 0:
            raise ValueError(f"Not enough complete weeks for {hotel}: {len(part)}")
        seasonal_errors: list[float] = []
        naive_errors: list[float] = []
        seasonal_apes: list[float] = []
        naive_apes: list[float] = []
        for index in range(len(part) - backtest, len(part)):
            seasonal = float(actual[index - 52])
            naive = float(actual[index - 1])
            value = float(actual[index])
            seasonal_errors.append(abs(value - seasonal))
            naive_errors.append(abs(value - naive))
            seasonal_apes.append(abs(value - seasonal) / value)
            naive_apes.append(abs(value - naive) / value)
            rows.append(
                {
                    "hotel": hotel,
                    "row_type": "week",
                    "iso_year": int(iso_years[index]),
                    "iso_week": int(iso_weeks[index]),
                    "week_start": starts[index],
                    "actual_occupied_room_nights": value,
                    "seasonal_naive_forecast": seasonal,
                    "naive_forecast": naive,
                    "seasonal_abs_error": abs(value - seasonal),
                    "naive_abs_error": abs(value - naive),
                    "seasonal_ape": abs(value - seasonal) / value,
                    "naive_ape": abs(value - naive) / value,
                    "mae_seasonal_naive": np.nan,
                    "mape_seasonal_naive": np.nan,
                    "mae_naive": np.nan,
                    "mape_naive": np.nan,
                    "backtest_weeks": backtest,
                }
            )
        rows.append(
            {
                "hotel": hotel,
                "row_type": "summary",
                "iso_year": np.nan,
                "iso_week": np.nan,
                "week_start": "",
                "actual_occupied_room_nights": np.nan,
                "seasonal_naive_forecast": np.nan,
                "naive_forecast": np.nan,
                "seasonal_abs_error": np.nan,
                "naive_abs_error": np.nan,
                "seasonal_ape": np.nan,
                "naive_ape": np.nan,
                "mae_seasonal_naive": float(np.mean(seasonal_errors)),
                "mape_seasonal_naive": float(np.mean(seasonal_apes)),
                "mae_naive": float(np.mean(naive_errors)),
                "mape_naive": float(np.mean(naive_apes)),
                "backtest_weeks": backtest,
            }
        )
    frame = pd.DataFrame(rows)
    return frame.sort_values(
        ["hotel", "row_type", "week_start"], kind="mergesort"
    ).reset_index(drop=True)


def build_powerbi_pack(
    daily: pd.DataFrame,
    slim: pd.DataFrame,
    out_dir: Path,
    reference: dict[str, float],
) -> list[Path]:
    """Write the Power BI-ready star-schema CSVs (no .pbix is claimed)."""
    hotels = sorted(daily["hotel"].unique())
    hotel_keys = {hotel: index + 1 for index, hotel in enumerate(hotels)}
    fact = daily.copy()
    fact["date_key"] = fact["night_date"].str.replace("-", "").astype(int)
    fact["hotel_key"] = fact["hotel"].map(hotel_keys)
    fact = fact[
        [
            "date_key",
            "hotel_key",
            "hotel",
            "night_date",
            "weekday",
            "occupied_room_nights",
            "adr_eligible_room_nights",
            "revenue_proxy",
            "adr",
            "occupancy_index",
            "is_edge_truncated",
        ]
    ].sort_values(["hotel_key", "date_key"], kind="mergesort")
    dim_hotel = pd.DataFrame(
        [
            {
                "hotel_key": hotel_keys[hotel],
                "hotel": hotel,
                "occupancy_reference_daily": reference[hotel],
                "reference_window_start": REFERENCE_START,
                "reference_window_end": REFERENCE_END,
            }
            for hotel in hotels
        ]
    )
    paths = [
        write_processed(fact, out_dir / "powerbi_fact_daily.csv"),
        write_processed(dim_hotel, out_dir / "dim_hotel.csv"),
    ]
    for column, filename, key in (
        ("distribution_channel", "dim_channel.csv", "channel_key"),
        ("market_segment", "dim_segment.csv", "segment_key"),
    ):
        values = sorted(slim[column].unique())
        dim = pd.DataFrame(
            [{key: index + 1, column: value} for index, value in enumerate(values)]
        )
        paths.append(write_processed(dim, out_dir / filename))
    return paths


def generate_synthetic(seed: int = 42) -> pd.DataFrame:
    """Labelled synthetic fallback in the slim schema (seed 42).

    Only used if the live fetch and the Europe PMC route both fail.
    Seasonal arrivals, log-normal lead time/ADR, cancellation shares
    near the documented 28%/42%, injected adr <= 0 and one extreme
    value so the cleaning rules are exercised.
    """
    rng = np.random.default_rng(seed)
    frames: list[pd.DataFrame] = []
    booking_id = 0
    specs = [
        ("Resort Hotel", 40_060, 0.28, 75.0),
        ("City Hotel", 79_330, 0.42, 100.0),
    ]
    channels = ["TA/TO", "Direct", "Corporate", "GDS"]
    channel_p = [0.82, 0.12, 0.055, 0.005]
    segments = ["Online TA", "Offline TA/TO", "Groups", "Direct", "Corporate"]
    segment_p = [0.47, 0.20, 0.17, 0.11, 0.05]
    for hotel, count, cancel_p, adr_median in specs:
        days = pd.date_range("2015-07-01", "2017-08-31", freq="D")
        weights = 1.0 + 0.6 * np.sin(
            2 * np.pi * (days.day_of_year.to_numpy() - 200) / 365.25
        )
        if hotel == "City Hotel":
            weights = 1.0 + 0.2 * (weights - 1.0)
        weights = weights / weights.sum()
        arrival = rng.choice(days.to_numpy(), size=count, p=weights)
        arrival = pd.to_datetime(arrival)
        order = np.argsort(arrival.to_numpy(), kind="stable")
        arrival = arrival[order]
        lead = np.clip(rng.lognormal(np.log(65), 0.9, count), 0, 737).astype(int)
        nights = np.clip(rng.poisson(3.0, count), 0, 14)
        weekday = arrival.day_of_week.to_numpy()
        weekend = np.array(
            [
                sum(1 for offset in range(int(n)) if (int(w) + offset) % 7 >= 5)
                for n, w in zip(nights, weekday, strict=True)
            ]
        )
        cancelled = rng.random(count) < cancel_p
        no_show = cancelled & (rng.random(count) < 0.03)
        status = np.where(
            no_show, "No-Show", np.where(cancelled, "Canceled", "Check-Out")
        )
        adr = rng.lognormal(np.log(adr_median), 0.45, count).round(2)
        frame = pd.DataFrame(
            {
                "booking_id": np.arange(booking_id, booking_id + count),
                "hotel": hotel,
                "is_canceled": cancelled.astype(int),
                "lead_time": lead,
                "arrival_date": arrival.strftime("%Y-%m-%d"),
                "stays_in_weekend_nights": weekend.astype(int),
                "stays_in_week_nights": (nights - weekend).astype(int),
                "adults": rng.integers(1, 4, count),
                "children": rng.integers(0, 2, count),
                "babies": 0,
                "meal": "BB",
                "country": rng.choice(["PRT", "GBR", "FRA", "ESP", "DEU"], count),
                "market_segment": rng.choice(segments, count, p=segment_p),
                "distribution_channel": rng.choice(channels, count, p=channel_p),
                "is_repeated_guest": (rng.random(count) < 0.03).astype(int),
                "previous_cancellations": 0,
                "reserved_room_type": "A",
                "assigned_room_type": "A",
                "booking_changes": 0,
                "deposit_type": rng.choice(
                    ["No Deposit", "Non Refund"], count, p=[0.88, 0.12]
                ),
                "days_in_waiting_list": 0,
                "customer_type": "Transient",
                "adr": adr,
                "required_car_parking_spaces": 0,
                "total_of_special_requests": rng.integers(0, 3, count),
                "reservation_status": status,
                "reservation_status_date": arrival.strftime("%Y-%m-%d"),
            }
        )
        booking_id += count
        frames.append(frame)
    slim = pd.concat(frames, ignore_index=True)
    slim.loc[slim.index[:5], "adr"] = 0.0
    slim.loc[slim.index[5], "adr"] = -6.38
    slim.loc[slim.index[6], "adr"] = 5400.0
    slim = slim.sort_values(
        ["hotel", "arrival_date", "booking_id"], kind="mergesort"
    ).reset_index(drop=True)
    return slim[list(SLIM_COLUMNS)]


def write_data_source(path: Path, record: dict[str, Any]) -> None:
    """Write data_source.json deterministically (sorted keys)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


def write_processed(frame: pd.DataFrame, path: Path) -> Path:
    """Write a processed CSV under the section 3.4 formatting contract.

    Rates/shares/APE proportions at 6 dp; other floats at 2 dp; counts
    as integers; LF endings; no index; no timestamps.
    """
    out = frame.copy()
    for column in out.columns:
        if pd.api.types.is_float_dtype(out[column]):
            if (
                "rate" in column
                or "share" in column
                or column.endswith("_ape")
                or column.startswith("mape")
            ):
                out[column] = out[column].round(6)
            else:
                out[column] = out[column].round(2)
    path.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(path, index=False, lineterminator="\n")
    return path


def build_processed(slim: pd.DataFrame, out_dir: Path) -> dict[str, Any]:
    """Compute and write all 15 processed CSVs from the slim frame."""
    conn = sql_queries.build_sqlite(slim)
    try:
        daily = _daily_frame(slim, conn)
        reference = occupancy_reference(daily)
        weekly = _weekly_frame(conn, reference)
        outputs: dict[str, pd.DataFrame] = {
            "kpi_summary.csv": build_kpi_summary(slim, daily, conn),
            "daily_night_kpis.csv": daily,
            "weekly_night_kpis.csv": weekly,
            "monthly_night_kpis.csv": build_monthly_kpis(daily, reference),
            "arrival_cohort_weekly.csv": build_arrival_cohort_weekly(slim),
            "cancellation_summary.csv": sql_queries.cancellation_summary(conn),
            "channel_segment_mix.csv": sql_queries.channel_segment_mix(conn),
            "weekday_profile.csv": build_weekday_profile(daily, reference),
            "lead_time_los_summary.csv": build_lead_time_los(slim),
            "cleaning_audit.csv": cleaning_audit(slim),
            "forecast_benchmark.csv": seasonal_naive_benchmark(weekly),
        }
        for filename in sorted(outputs):
            write_processed(outputs[filename], out_dir / filename)
        build_powerbi_pack(daily, slim, out_dir, reference)
    finally:
        conn.close()
    return {"reference": reference, "daily_rows": len(daily)}


def _sha256(path: Path) -> str:
    """SHA-256 hex digest of a file."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _slim_part_records(raw_dir: Path) -> list[dict[str, Any]]:
    """Name/bytes/sha256/rows for each committed slim part."""
    records: list[dict[str, Any]] = []
    for part in sorted(raw_dir.glob("bookings_slim_*.csv.gz")):
        rows = len(pd.read_csv(part, usecols=["booking_id"]))
        records.append(
            {
                "name": part.name,
                "bytes": int(part.stat().st_size),
                "sha256": _sha256(part),
                "rows": rows,
            }
        )
    return records


def main(argv: list[str] | None = None) -> int:
    """Pipeline entry point (live / offline / synthetic)."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--use-cache", action="store_true")
    parser.add_argument("--synthetic", action="store_true")
    parser.add_argument("--output-dir", type=Path, default=None)
    args = parser.parse_args(argv)
    out_dir = args.output_dir if args.output_dir is not None else PROCESSED_DIR

    if args.offline or args.use_cache:
        slim = read_slim_parts(RAW_DIR)
        build_processed(slim, out_dir)
        print(f"Offline rebuild: {len(slim)} slim rows -> {out_dir}")
        return 0

    if args.synthetic:
        record_path = ROOT / "data" / "data_source.json"
        if args.output_dir is None and record_path.exists():
            existing = json.loads(record_path.read_text(encoding="utf-8"))
            if existing.get("synthetic") is False:
                raise SystemExit(
                    "Refusing to clobber live data with synthetic output; "
                    "pass an explicit --output-dir (tests use tmp)."
                )
        slim = generate_synthetic(seed=42)
        synthetic_path = RAW_DIR / "bookings_synthetic.json"
        synthetic_path.parent.mkdir(parents=True, exist_ok=True)
        synthetic_path.write_text(
            json.dumps({"synthetic": True, "seed": 42, "rows": len(slim)}) + "\n",
            encoding="utf-8",
        )
        build_processed(slim, out_dir)
        if args.output_dir is None:
            write_data_source(
                record_path,
                {
                    "source": "SYNTHETIC — illustrative only",
                    "synthetic": True,
                    "seed": 42,
                    "fallback_route": "synthetic",
                    "attribution": ATTRIBUTION,
                },
            )
        print("Synthetic build (seed 42) complete.")
        return 0

    started = time.time()
    raw_path = RAW_DIR / "hotels.csv"
    download_raw(SOURCE_URL, raw_path)
    raw = load_raw(raw_path)
    anchors = assert_anchors(raw)
    constructed = construct_arrival_date(raw)
    slim = build_slim(raw)
    if len(slim) != EXPECTED_ROWS:
        raise ValueError(f"Slim rows {len(slim)} != {EXPECTED_ROWS}")
    write_slim_parts(slim, RAW_DIR)
    # Aggregates from the slim extract re-read from disk (plan 3.2).
    reread = read_slim_parts(RAW_DIR)
    result = build_processed(reread, out_dir)
    nights = _nights(reread)
    checkout = reread["reservation_status"] == "Check-Out"
    record: dict[str, Any] = {
        "source": "Hotel Booking Demand (Antonio, de Almeida & Nunes 2019)",
        "source_url": SOURCE_URL,
        "access_date": date.today().isoformat(),
        "raw_bytes": int(raw_path.stat().st_size),
        "raw_sha256": _sha256(raw_path),
        "rows": len(raw),
        "columns": int(raw.shape[1]),
        "rows_by_hotel": EXPECTED_BY_HOTEL,
        "arrival_window": [
            str(reread["arrival_date"].min()),
            str(reread["arrival_date"].max()),
        ],
        "anchors": anchors,
        "slim_parts": _slim_part_records(RAW_DIR),
        "slim_columns": list(SLIM_COLUMNS),
        "dropped_columns": list(DROPPED_COLUMNS),
        "cleaning_counts": {
            "checkout_zero_nights": int((checkout & (nights == 0)).sum()),
            "checkout_adr_le0_bookings": int(
                (checkout & (nights > 0) & (reread["adr"] <= 0)).sum()
            ),
            "checkout_adr_le0_room_nights": int(
                nights[checkout & (nights > 0) & (reread["adr"] <= 0)].sum()
            ),
            "checkout_adr_gt1000_bookings": int(
                (checkout & (reread["adr"] > ADR_EXTREME_THRESHOLD)).sum()
            ),
            "adr_gt1000_bookings_all_statuses": int(
                (reread["adr"] > ADR_EXTREME_THRESHOLD).sum()
            ),
            "exact_duplicate_rows_raw": int(raw.duplicated().sum()),
            "week_number_mismatches_vs_iso": int(
                constructed["week_number_mismatch"].sum()
            ),
            "children_na_filled_zero": int(
                pd.to_numeric(raw["children"], errors="coerce").isna().sum()
            ),
            "country_null_string": int((reread["country"] == "NULL").sum()),
        },
        "occupancy_reference_daily": result["reference"],
        "occupancy_reference_window": [REFERENCE_START, REFERENCE_END],
        "raw_data_decision": (
            "Raw hotels.csv is git-ignored by exact path and deleted from "
            "data/ before validate; committed slim gzip parts are the "
            "offline source of truth (plan section 3.2)."
        ),
        "synthetic": False,
        "seed": None,
        "fallback_route": "live",
        "attribution": ATTRIBUTION,
        "fetch": {
            "mode": "live",
            "attempts": 1,
            "duration_seconds": round(time.time() - started, 2),
        },
    }
    if args.output_dir is None:
        write_data_source(ROOT / "data" / "data_source.json", record)
    print(
        f"Live build: {len(reread)} rows, anchors OK, "
        f"reference={result['reference']}"
    )
    print("Delete data/raw/hotels.csv before orchestrator validate.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
