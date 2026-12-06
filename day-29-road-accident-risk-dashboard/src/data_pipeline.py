"""Day 29 — data pipeline: live Socrata fetch, cleaning, aggregates.

Modes (``--live`` | ``--offline`` | ``--use-cache``):

* ``--live`` fetches the most recent 12 months of NYPD crash records
  ending at the build-time verified ``max(crash_date)`` (plan rule C6),
  writes the full raw JSON (git-ignored) + a 500-row sampled raw file
  (committed), builds the nine aggregate CSVs + the SQLite DB +
  ``borough_geo.json`` + ``data_source.json``, and regenerates the
  charts and the insights summary.
* ``--use-cache`` rebuilds everything from the local
  ``data/raw/crashes.json`` with no network.
* ``--offline`` rebuilds the SQLite DB, charts, and insights from the
  committed processed files with no network; it never rewrites
  ``data_source.json`` and never requires ``data/raw/``.

If the live fetch fails after 3 attempts per call, the labelled
synthetic fallback (seed 42) is used instead — written only to the
git-ignored ``data/raw/crashes_synthetic.json``, never overwriting
real data.
"""

from __future__ import annotations

import argparse
import json
import random
import sqlite3
import time
from datetime import date, timedelta
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import requests

from src import geo as geo_mod
from src import hotspot as hotspot_mod
from src import make_charts, sql_queries

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
RAW = DATA / "raw"
PROCESSED = DATA / "processed"

CRASHES_URL = "https://data.cityofnewyork.us/resource/h9gi-nx95.json"
BOUNDARIES_URL = "https://data.cityofnewyork.us/resource/gthc-hcne.json"
DATASET_PAGE = "https://data.cityofnewyork.us/d/h9gi-nx95"
ACCESS_DATE = "2026-12-06"
ATTRIBUTION = (
    "Source: NYC Open Data, NYPD Motor Vehicle Collisions – Crashes "
    "(data.cityofnewyork.us), accessed 2026-12-06. Data as of 2026-12-02."
)

FETCH_COLUMNS = [
    "crash_date",
    "crash_time",
    "borough",
    "zip_code",
    "latitude",
    "longitude",
    "on_street_name",
    "cross_street_name",
    "contributing_factor_vehicle_1",
    "contributing_factor_vehicle_2",
    "vehicle_type_code1",
    "vehicle_type_code2",
    "number_of_persons_injured",
    "number_of_persons_killed",
    "number_of_pedestrians_injured",
    "number_of_pedestrians_killed",
    "number_of_cyclist_injured",
    "number_of_cyclist_killed",
    "number_of_motorist_injured",
    "number_of_motorist_killed",
    "collision_id",
]

COUNT_COLUMNS = [
    "number_of_persons_injured",
    "number_of_persons_killed",
    "number_of_pedestrians_injured",
    "number_of_pedestrians_killed",
    "number_of_cyclist_injured",
    "number_of_cyclist_killed",
    "number_of_motorist_injured",
    "number_of_motorist_killed",
]

BOROUGHS = ["Manhattan", "Brooklyn", "Queens", "Bronx", "Staten Island"]
DOW_NAMES = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
]

MAX_FILE_BYTES = 1_000_000
MAX_DATA_BYTES = 5_000_000
SAMPLE_ROWS = 500
PAGE_SIZE = 1000
MAX_ATTEMPTS = 3

SIMPLIFY_TOLERANCES = [0.0001, 0.0005, 0.001, 0.002, 0.005, 0.01, 0.02]

SYNTHETIC_STREETS = [
    "Broadway",
    "5th Ave",
    "Queens Blvd",
    "Atlantic Ave",
    "Fordham Rd",
    "Flatbush Ave",
    "Northern Blvd",
    "Grand Concourse",
    "Jamaica Ave",
    "Bushwick Ave",
    "Lexington Ave",
    "3rd Ave",
    "Madison Ave",
    "Amsterdam Ave",
    "Ocean Pkwy",
    "Kings Hwy",
    "Rockaway Blvd",
    "Hylan Blvd",
    "White Plains Rd",
    "Westchester Ave",
]

SYNTHETIC_FACTOR_WEIGHTS: list[tuple[str, float]] = [
    ("Driver Inattention/Distraction", 0.28),
    ("Failure to Yield Right-of-Way", 0.12),
    ("Following Too Closely", 0.08),
    ("Backing Unsafely", 0.06),
    ("Passing or Lane Usage Improper", 0.05),
    ("Traffic Control Disregarded", 0.05),
    ("Unspecified", 0.25),
    ("Other", 0.11),
]

SYNTHETIC_VEHICLE_WEIGHTS: list[tuple[str, float]] = [
    ("4 dr sedan", 0.45),
    ("Sport utility / station wagon", 0.20),
    ("Pick-up Truck", 0.08),
    ("Taxi", 0.05),
    ("Bus", 0.03),
    ("Other", 0.19),
]


def _window_where(start: str, end: str) -> str:
    return f"crash_date between '{start}T00:00:00.000' " f"and '{end}T23:59:59.999'"


def fetch_page(
    url: str, params: dict[str, Any], attempts: int = MAX_ATTEMPTS
) -> tuple[list[dict[str, Any]], int]:
    """GET one Socrata page, retrying with backoff on 5xx / network errors.

    Returns (decoded JSON list, retries used). Raises ``requests.HTTPError``
    (or a ``requests`` exception) after ``attempts`` failed tries.
    """
    last_error: Exception | None = None
    retries = 0
    for attempt in range(1, attempts + 1):
        try:
            response = requests.get(url, params=params, timeout=60)
            if response.status_code == 200:
                payload = response.json()
                if isinstance(payload, list):
                    return payload, retries
                raise ValueError(f"fetch_page: unexpected payload type {type(payload)}")
            if response.status_code < 500:
                response.raise_for_status()
            last_error = requests.HTTPError(
                f"fetch_page: HTTP {response.status_code} from {url}"
            )
        except requests.RequestException as exc:
            last_error = exc
        if attempt < attempts:
            retries += 1
            time.sleep(5.0 * attempt)
    assert last_error is not None
    raise last_error


def fetch_max_crash_date() -> str:
    """Return the build-time verified ``max(crash_date)`` as ``YYYY-MM-DD``."""
    rows, _ = fetch_page(CRASHES_URL, {"$select": "max(crash_date)"})
    raw = str(rows[0]["max_crash_date"])
    return raw[:10]


def fetch_window_count(start: str, end: str) -> int | None:
    """Best-effort window row count; ``None`` if the query fails."""
    try:
        rows, _ = fetch_page(
            CRASHES_URL,
            {"$select": "count(*)", "$where": _window_where(start, end)},
        )
        return int(rows[0]["count"])
    except Exception:  # noqa: BLE001 — best-effort probe; any failure means None
        return None


def _fetch_chunk(start: str, end: str) -> tuple[list[dict[str, Any]], int]:
    """Fetch one 2-day chunk (single page, no $order, no $offset)."""
    page, retries = fetch_page(
        CRASHES_URL,
        {
            "$select": ",".join(FETCH_COLUMNS),
            "$limit": PAGE_SIZE,
            "$where": _window_where(start, end),
        },
    )
    if len(page) >= PAGE_SIZE:
        raise RuntimeError(
            f"chunk {start}..{end} hit the page limit; chunking is too coarse"
        )
    return page, retries


def _count_chunk(start: str, end: str) -> int | None:
    """Best-effort row count for one chunk; ``None`` if the query fails."""
    try:
        rows, _ = fetch_page(
            CRASHES_URL,
            {"$select": "count(*)", "$where": _window_where(start, end)},
        )
        return int(rows[0]["count"])
    except Exception:  # noqa: BLE001 — best-effort probe; any failure means None
        return None


def _chunk_bounds(window_start: str, window_end: str) -> list[tuple[str, str]]:
    """Split the window into 2-day chunks (max ~650 rows each, one page)."""
    start = date.fromisoformat(window_start)
    end = date.fromisoformat(window_end)
    bounds = []
    cursor = start
    while cursor <= end:
        chunk_end = min(cursor + timedelta(days=1), end)
        bounds.append((cursor.isoformat(), chunk_end.isoformat()))
        cursor = chunk_end + timedelta(days=1)
    return bounds


def fetch_crashes(
    window_start: str, window_end: str, window_count: int | None
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Fetch the 12-month window in 2-day chunks; returns (frame, record).

    Fetch design (evidence, probed 2026-12-06):

    * ``$order=collision_id`` times out: an ordered mid-window page ran
      > 90 s (curl exit 000) and ordered fetches return HTTP 503, while
      the identical unordered page returns 200 in ~8 s.
    * ``$offset`` paging over the unordered set is NOT stable: a full
      85-page unordered fetch returned 84,509 rows but only 84,418
      unique ``collision_id`` values — 91 rows lost to order shifts
      between pages.
    * 2-day chunks need no ``$order`` and no ``$offset``: the busiest
      day in the window holds 325 crashes (grouped count query), so a
      2-day chunk holds at most ~650 rows and always fits one page.
      Completeness is verified by the unique-``collision_id`` count
      against the window count query; a mismatch triggers targeted
      re-fetches of the short chunks (found by per-chunk count queries).
    """
    bounds = _chunk_bounds(window_start, window_end)
    started = time.monotonic()
    rows: list[dict[str, Any]] = []
    retries = 0
    queries = 0
    for chunk_start, chunk_end in bounds:
        page, page_retries = _fetch_chunk(chunk_start, chunk_end)
        retries += page_retries
        queries += 1
        rows.extend(page)
        time.sleep(0.5)
    frame = pd.DataFrame(rows, columns=FETCH_COLUMNS)
    unique = int(frame["collision_id"].nunique()) if len(frame) else 0
    repair_rounds = 0
    while window_count is not None and unique != window_count and repair_rounds < 3:
        repair_rounds += 1
        for chunk_start, chunk_end in bounds:
            expected = _count_chunk(chunk_start, chunk_end)
            queries += 1
            if expected is None:
                continue
            chunk_mask = (frame["crash_date"].str[:10] >= chunk_start) & (
                frame["crash_date"].str[:10] <= chunk_end
            )
            got = int(frame.loc[chunk_mask, "collision_id"].nunique())
            if got < expected:
                page, page_retries = _fetch_chunk(chunk_start, chunk_end)
                retries += page_retries
                queries += 1
                rows.extend(page)
                frame = pd.DataFrame(rows, columns=FETCH_COLUMNS)
                time.sleep(0.5)
        unique = int(frame["collision_id"].nunique()) if len(frame) else 0
    if window_count is not None and unique != window_count:
        raise RuntimeError(
            f"fetch_crashes: unique collision_ids ({unique}) != "
            f"window count query ({window_count}) after {repair_rounds} repair rounds"
        )
    duration = round(time.monotonic() - started, 1)
    record: dict[str, Any] = {
        "mode": "live",
        "chunks": len(bounds),
        "queries": queries,
        "repair_rounds": repair_rounds,
        "retries": retries,
        "duration_seconds": duration,
        "rows_fetched": len(rows),
        "unique_collision_ids": unique,
        "window_count_query": window_count,
        "count_match": window_count is None or unique == window_count,
        "order": "none — $order=collision_id times out on this endpoint; 2-day chunks need no $order and no $offset (see data/README.md)",
    }
    return frame, record


def fetch_borough_boundaries() -> list[dict[str, Any]]:
    """Fetch the 5 borough-boundary rows (one call, no paging)."""
    rows, _ = fetch_page(BOUNDARIES_URL, {"$limit": 5})
    return rows


def clean_crashes(
    df: pd.DataFrame, window_start: str, window_end: str
) -> tuple[pd.DataFrame, dict[str, int]]:
    """Apply the §3.1 cleaning rules; return (cleaned frame, counts)."""
    counts: dict[str, int] = {}
    frame = df.copy()
    counts["rows_fetched"] = len(frame)

    frame["crash_date"] = pd.to_datetime(frame["crash_date"], errors="coerce")
    counts["dropped_unparseable_crash_date"] = int(frame["crash_date"].isna().sum())
    frame = frame.dropna(subset=["crash_date"])
    start = pd.Timestamp(window_start)
    end = pd.Timestamp(window_end) + pd.Timedelta(days=1)
    in_window = (frame["crash_date"] >= start) & (frame["crash_date"] < end)
    counts["dropped_outside_window"] = int((~in_window).sum())
    frame = frame[in_window]

    frame["crash_time_parsed"] = pd.to_datetime(
        frame["crash_time"], format="%H:%M", errors="coerce"
    )
    counts["dropped_unparseable_crash_time"] = int(
        frame["crash_time_parsed"].isna().sum()
    )
    frame = frame.dropna(subset=["crash_time_parsed"])
    frame["hour_of_day"] = frame["crash_time_parsed"].dt.hour.astype(int)
    frame = frame.drop(columns=["crash_time_parsed"])

    counts["dropped_null_collision_id"] = int(frame["collision_id"].isna().sum())
    frame = frame.dropna(subset=["collision_id"])
    frame["collision_id"] = frame["collision_id"].astype(str)
    before = len(frame)
    frame = frame.drop_duplicates(subset=["collision_id"], keep="first")
    counts["dropped_duplicate_collision_id"] = int(before - len(frame))

    for col in COUNT_COLUMNS:
        frame[col] = pd.to_numeric(frame[col], errors="coerce").fillna(0).astype(int)

    frame["latitude"] = pd.to_numeric(frame["latitude"], errors="coerce")
    frame["longitude"] = pd.to_numeric(frame["longitude"], errors="coerce")
    # Socrata stores a "0" placeholder for crashes with no recorded
    # location (1,975 rows in this window). (0, 0) is not a coordinate:
    # treat it exactly like a NULL coordinate (rule C2). Other
    # non-null coordinates are kept even if they fall just outside the
    # plan's nominal bbox — Staten Island's west shore reaches
    # lon -74.26, so the nominal -74.05 edge understates the city.
    zero_coords = (frame["latitude"] == 0) & (frame["longitude"] == 0)
    counts["rows_zero_coordinates"] = int(zero_coords.sum())
    frame.loc[zero_coords, ["latitude", "longitude"]] = np.nan
    counts["rows_missing_coordinates"] = int(frame["latitude"].isna().sum())

    borough = frame["borough"].fillna("").astype(str).str.strip()
    counts["rows_blank_borough"] = int((borough == "").sum())
    frame["borough"] = borough.where(borough != "", "Unknown").str.title()

    factor = frame["contributing_factor_vehicle_1"].fillna("").astype(str).str.strip()
    unknown = factor.isin(["", "Unspecified", "Does Not Apply"])
    counts["unspecified_factor_rows"] = int(unknown.sum())
    frame["contributing_factor_vehicle_1"] = factor.where(~unknown, "unknown")

    vehicle = frame["vehicle_type_code1"].fillna("").astype(str).str.strip()
    frame["vehicle_type_code1"] = vehicle.where(vehicle != "", "Unknown")

    frame["on_street_name"] = frame["on_street_name"].fillna("").astype(str).str.strip()
    counts["rows_blank_on_street_name"] = int((frame["on_street_name"] == "").sum())
    frame["cross_street_name"] = (
        frame["cross_street_name"].fillna("").astype(str).str.strip()
    )

    frame["dow"] = frame["crash_date"].dt.day_of_week.astype(int)
    frame["month"] = frame["crash_date"].dt.strftime("%Y-%m")
    counts["rows_kept"] = len(frame)
    return frame.reset_index(drop=True), counts


def build_aggregates(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Build the nine frozen aggregate tables from the cleaned frame."""
    total = len(df)
    aggregates: dict[str, pd.DataFrame] = {}

    monthly = (
        df.groupby("month", as_index=False)
        .agg(
            crashes=("collision_id", "size"),
            persons_injured=("number_of_persons_injured", "sum"),
            persons_killed=("number_of_persons_killed", "sum"),
        )
        .sort_values("month", kind="stable")
    )
    aggregates["monthly_counts"] = monthly.astype(
        {"crashes": int, "persons_injured": int, "persons_killed": int}
    )

    hourly = (
        df.assign(is_weekend=(df["dow"] >= 5).astype(int))
        .groupby(["hour_of_day", "is_weekend"], as_index=False)
        .agg(
            crashes=("collision_id", "size"),
            persons_injured=("number_of_persons_injured", "sum"),
            persons_killed=("number_of_persons_killed", "sum"),
        )
    )
    full_grid = pd.DataFrame(
        [(h, w) for h in range(24) for w in (0, 1)],
        columns=["hour_of_day", "is_weekend"],
    )
    hourly = full_grid.merge(
        hourly, on=["hour_of_day", "is_weekend"], how="left"
    ).fillna({"crashes": 0, "persons_injured": 0, "persons_killed": 0})
    aggregates["hourly_counts"] = hourly.sort_values(
        ["hour_of_day", "is_weekend"], kind="stable"
    ).astype(
        {
            "hour_of_day": int,
            "is_weekend": int,
            "crashes": int,
            "persons_injured": int,
            "persons_killed": int,
        }
    )

    dow = (
        df.groupby("dow", as_index=False)
        .agg(
            crashes=("collision_id", "size"),
            persons_injured=("number_of_persons_injured", "sum"),
            persons_killed=("number_of_persons_killed", "sum"),
        )
        .set_index("dow")
        .reindex(range(7), fill_value=0)
        .reset_index()
    )
    dow["day_name"] = dow["dow"].map(lambda d: DOW_NAMES[int(d)])
    aggregates["dow_counts"] = dow[
        ["dow", "day_name", "crashes", "persons_injured", "persons_killed"]
    ].astype(
        {"dow": int, "crashes": int, "persons_injured": int, "persons_killed": int}
    )

    borough = (
        df.groupby("borough", as_index=False)
        .agg(
            crashes=("collision_id", "size"),
            persons_injured=("number_of_persons_injured", "sum"),
            persons_killed=("number_of_persons_killed", "sum"),
            pedestrians_injured=("number_of_pedestrians_injured", "sum"),
            pedestrians_killed=("number_of_pedestrians_killed", "sum"),
            cyclist_injured=("number_of_cyclist_injured", "sum"),
            cyclist_killed=("number_of_cyclist_killed", "sum"),
            motorist_injured=("number_of_motorist_injured", "sum"),
            motorist_killed=("number_of_motorist_killed", "sum"),
        )
        .set_index("borough")
        .reindex(BOROUGHS + ["Unknown"], fill_value=0)
        .reset_index()
    )
    borough["share_pct"] = (borough["crashes"] / total * 100).round(2)
    aggregates["borough_counts"] = borough.sort_values(
        ["crashes", "borough"], ascending=[False, True], kind="stable"
    )[
        [
            "borough",
            "crashes",
            "share_pct",
            "persons_injured",
            "persons_killed",
            "pedestrians_injured",
            "pedestrians_killed",
            "cyclist_injured",
            "cyclist_killed",
            "motorist_injured",
            "motorist_killed",
        ]
    ].astype(
        {
            "crashes": int,
            "persons_injured": int,
            "persons_killed": int,
            "pedestrians_injured": int,
            "pedestrians_killed": int,
            "cyclist_injured": int,
            "cyclist_killed": int,
            "motorist_injured": int,
            "motorist_killed": int,
        }
    )

    cells = geo_mod.grid_counts(df)
    cells = hotspot_mod.cell_zscores(cells)
    cells = hotspot_mod.flag_hotspots(cells)
    geocoded = df.dropna(subset=["latitude", "longitude"]).copy()
    geocoded["cell_lat"] = (geocoded["latitude"] // 0.01 * 0.01).round(4)
    geocoded["cell_lon"] = (geocoded["longitude"] // 0.01 * 0.01).round(4)
    top_street = (
        geocoded.groupby(["cell_lat", "cell_lon"])
        .apply(hotspot_mod.top_street_in_cell, include_groups=False)
        .rename("top_street")
        .reset_index()
    )
    top_street["cell_lat"] = (top_street["cell_lat"] + 0.005).round(3)
    top_street["cell_lon"] = (top_street["cell_lon"] + 0.005).round(3)
    # Per-cell severity (plan §4 / §5.1, stage 2b): INTEGER sums of
    # number_of_persons_injured / number_of_persons_killed over the
    # geocoded crashes in the cell (rule C2 — the 2,570 crashes without
    # coordinates contribute to no cell). Same floor keys as top_street.
    severity = geocoded.groupby(["cell_lat", "cell_lon"], as_index=False).agg(
        persons_injured=("number_of_persons_injured", "sum"),
        persons_killed=("number_of_persons_killed", "sum"),
    )
    severity["cell_lat"] = (severity["cell_lat"] + 0.005).round(3)
    severity["cell_lon"] = (severity["cell_lon"] + 0.005).round(3)
    cells = cells.merge(severity, on=["cell_lat", "cell_lon"], how="left")
    cells[["persons_injured", "persons_killed"]] = (
        cells[["persons_injured", "persons_killed"]].fillna(0).astype(int)
    )
    cells = cells.merge(top_street, on=["cell_lat", "cell_lon"], how="left")
    cells["top_street"] = cells["top_street"].fillna("")
    aggregates["hotspot_cells"] = (
        cells[
            [
                "cell_lat",
                "cell_lon",
                "crashes",
                "persons_injured",
                "persons_killed",
                "zscore",
                "is_hotspot",
                "top_street",
            ]
        ]
        .sort_values(
            ["crashes", "cell_lat", "cell_lon"],
            ascending=[False, True, True],
            kind="stable",
        )
        .reset_index(drop=True)
    )

    named = df[df["on_street_name"] != ""]
    street_borough = (
        named.groupby("on_street_name")["borough"]
        .agg(lambda s: str(s.value_counts().index[0]))
        .rename("borough")
        .reset_index()
    )
    streets = (
        named.groupby("on_street_name", as_index=False)
        .agg(
            crashes=("collision_id", "size"),
            persons_injured=("number_of_persons_injured", "sum"),
            persons_killed=("number_of_persons_killed", "sum"),
        )
        .merge(street_borough, on="on_street_name", how="left")
    )
    aggregates["top_streets"] = (
        streets.sort_values(
            ["crashes", "on_street_name"], ascending=[False, True], kind="stable"
        )
        .head(10)[
            [
                "on_street_name",
                "borough",
                "crashes",
                "persons_injured",
                "persons_killed",
            ]
        ]
        .reset_index(drop=True)
        .astype({"crashes": int, "persons_injured": int, "persons_killed": int})
    )

    factors = (
        df[df["contributing_factor_vehicle_1"] != "unknown"]
        .groupby("contributing_factor_vehicle_1", as_index=False)
        .agg(crashes=("collision_id", "size"))
        .rename(columns={"contributing_factor_vehicle_1": "factor"})
    )
    factors["share_pct"] = (factors["crashes"] / total * 100).round(2)
    aggregates["factors"] = (
        factors.sort_values(
            ["crashes", "factor"], ascending=[False, True], kind="stable"
        )
        .head(10)[["factor", "crashes", "share_pct"]]
        .reset_index(drop=True)
        .astype({"crashes": int})
    )

    vehicles = (
        df.groupby("vehicle_type_code1", as_index=False)
        .agg(crashes=("collision_id", "size"))
        .rename(columns={"vehicle_type_code1": "vehicle_type"})
    )
    vehicles["share_pct"] = (vehicles["crashes"] / total * 100).round(2)
    aggregates["vehicles"] = (
        vehicles.sort_values(
            ["crashes", "vehicle_type"], ascending=[False, True], kind="stable"
        )
        .head(10)[["vehicle_type", "crashes", "share_pct"]]
        .reset_index(drop=True)
        .astype({"crashes": int})
    )

    def _rates(injured: int, killed: int) -> tuple[float, float]:
        return round(injured / total * 100, 2), round(killed / total * 100, 2)

    total_injured = int(df["number_of_persons_injured"].sum())
    total_killed = int(df["number_of_persons_killed"].sum())
    ped_inj, ped_kill = (
        int(df["number_of_pedestrians_injured"].sum()),
        int(df["number_of_pedestrians_killed"].sum()),
    )
    cyc_inj, cyc_kill = (
        int(df["number_of_cyclist_injured"].sum()),
        int(df["number_of_cyclist_killed"].sum()),
    )
    mot_inj, mot_kill = (
        int(df["number_of_motorist_injured"].sum()),
        int(df["number_of_motorist_killed"].sum()),
    )
    rows = []
    for group, injured, killed in [
        ("total", total_injured, total_killed),
        ("pedestrian", ped_inj, ped_kill),
        ("cyclist", cyc_inj, cyc_kill),
        ("motorist", mot_inj, mot_kill),
    ]:
        injury_rate, fatality_rate = _rates(injured, killed)
        rows.append(
            {
                "group": group,
                "persons_injured": injured,
                "persons_killed": killed,
                "injury_rate_pct": injury_rate,
                "fatality_rate_pct": fatality_rate,
            }
        )
    aggregates["severity_summary"] = pd.DataFrame(rows)

    return aggregates


def _sqlite_type(dtype: Any) -> str:
    if pd.api.types.is_integer_dtype(dtype):
        return "INTEGER"
    if pd.api.types.is_float_dtype(dtype):
        return "REAL"
    return "TEXT"


def build_sqlite(aggregates: dict[str, pd.DataFrame], db_path: Path) -> None:
    """Write the nine aggregate tables to SQLite (counts INTEGER, rates REAL)."""
    if db_path.exists():
        db_path.unlink()
    with sqlite3.connect(db_path) as conn:
        for name, frame in aggregates.items():
            columns = ", ".join(
                f'"{col}" {_sqlite_type(frame[col].dtype)}' for col in frame.columns
            )
            conn.execute(f'CREATE TABLE "{name}" ({columns})')
            placeholders = ", ".join("?" for _ in frame.columns)
            conn.executemany(
                f'INSERT INTO "{name}" VALUES ({placeholders})',
                [tuple(row) for row in frame.itertuples(index=False, name=None)],
            )
        conn.commit()


def verify_sql_against_csvs(db_path: Path, aggregates: dict[str, pd.DataFrame]) -> None:
    """Verify the 5 canonical queries match the CSV summaries in tolerance."""
    results = sql_queries.run_queries(db_path)
    borough_csv = aggregates["borough_counts"]
    assert int(results["borough_counts"]["crashes"].sum()) == int(
        borough_csv["crashes"].sum()
    )
    streets_csv = aggregates["top_streets"]
    sql_streets = results["top_streets"]
    assert (
        sql_streets["on_street_name"].tolist() == streets_csv["on_street_name"].tolist()
    )
    assert sql_streets["crashes"].tolist() == streets_csv["crashes"].tolist()
    hourly = results["hourly_profile"]
    assert len(hourly) == 48
    hot_csv = aggregates["hotspot_cells"]
    sql_hot = results["hotspot_cells"]
    merged = (
        hot_csv[hot_csv["is_hotspot"] == 1]
        .head(10)
        .merge(sql_hot, on=["cell_lat", "cell_lon"], suffixes=("_csv", "_sql"))
    )
    assert len(merged) == len(sql_hot)
    assert (merged["zscore_csv"] - merged["zscore_sql"]).abs().max() <= 0.001
    assert (merged["persons_injured_csv"] == merged["persons_injured_sql"]).all()
    assert (merged["persons_killed_csv"] == merged["persons_killed_sql"]).all()
    factors_csv = aggregates["factors"]
    sql_factors = results["factors"]
    assert sql_factors["factor"].tolist() == factors_csv["factor"].tolist()
    assert (sql_factors["share_pct"] - factors_csv["share_pct"]).abs().max() <= 0.01


def write_aggregates(aggregates: dict[str, pd.DataFrame]) -> None:
    """Write the nine aggregate CSVs to ``data/processed/``."""
    PROCESSED.mkdir(parents=True, exist_ok=True)
    for name, frame in aggregates.items():
        frame.to_csv(PROCESSED / f"{name}.csv", index=False)


def assert_data_sizes() -> dict[str, int]:
    """Assert every processed file < 1 MB and committed ``data/`` < 5 MB.

    The git-ignored raw files (full fetch, raw boundaries, synthetic)
    are excluded from the total: the 5 MB rule covers committed files.
    """
    ignored_raw = {
        "raw/crashes.json",
        "raw/borough_boundaries.json",
        "raw/crashes_synthetic.json",
    }
    sizes: dict[str, int] = {}
    for path in sorted(DATA.rglob("*")):
        if path.is_file() and ".venv" not in path.parts:
            rel = str(path.relative_to(DATA))
            if rel in ignored_raw:
                continue
            sizes[rel] = path.stat().st_size
    processed = {k: v for k, v in sizes.items() if k.startswith("processed/")}
    for name, size in processed.items():
        assert size < MAX_FILE_BYTES, f"{name} is {size} bytes, over the 1 MB limit"
    total = sum(sizes.values())
    assert total < MAX_DATA_BYTES, f"data/ total is {total} bytes, over the 5 MB limit"
    return sizes


def generate_synthetic(window_start: str, window_end: str) -> pd.DataFrame:
    """Labelled synthetic fallback (brief §5): 5,000 rows, seed 42."""
    rng = np.random.default_rng(42)
    py_rng = random.Random(42)
    n = 5000
    start = date.fromisoformat(window_start)
    end = date.fromisoformat(window_end)
    days = (end - start).days
    borough_names = ["MANHATTAN", "BROOKLYN", "QUEENS", "BRONX", "STATEN ISLAND"]
    borough_weights = [0.28, 0.27, 0.24, 0.14, 0.07]
    factor_names = [name for name, _ in SYNTHETIC_FACTOR_WEIGHTS]
    factor_weights = [w for _, w in SYNTHETIC_FACTOR_WEIGHTS]
    vehicle_names = [name for name, _ in SYNTHETIC_VEHICLE_WEIGHTS]
    vehicle_weights = [w for _, w in SYNTHETIC_VEHICLE_WEIGHTS]
    rows: list[dict[str, Any]] = []
    for i in range(n):
        crash_day = start + timedelta(days=int(rng.integers(0, days + 1)))
        hour = int(rng.integers(0, 24))
        if 16 <= hour < 19 and rng.random() < 0.5:
            hour = int(rng.integers(16, 19))
        minute = int(rng.integers(0, 60))
        missing_coords = rng.random() < 0.007
        injured = 0
        if rng.random() < 0.18:
            injured = int(rng.choice([1, 1, 1, 2, 3], p=[0.7, 0.15, 0.05, 0.07, 0.03]))
        killed = 1 if rng.random() < 0.003 else 0
        ped_inj = cyc_inj = mot_inj = 0
        for _ in range(injured):
            pick = py_rng.choices(["ped", "cyc", "mot"], weights=[0.25, 0.15, 0.60])[0]
            if pick == "ped":
                ped_inj += 1
            elif pick == "cyc":
                cyc_inj += 1
            else:
                mot_inj += 1
        ped_kill = cyc_kill = mot_kill = 0
        for _ in range(killed):
            pick = py_rng.choices(["ped", "cyc", "mot"], weights=[0.25, 0.15, 0.60])[0]
            if pick == "ped":
                ped_kill += 1
            elif pick == "cyc":
                cyc_kill += 1
            else:
                mot_kill += 1
        rows.append(
            {
                "crash_date": crash_day.isoformat() + "T00:00:00.000",
                "crash_time": f"{hour:02d}:{minute:02d}",
                "borough": py_rng.choices(borough_names, weights=borough_weights)[0],
                "zip_code": str(int(rng.integers(10001, 11697))),
                "latitude": (
                    None if missing_coords else f"{rng.uniform(40.55, 40.92):.6f}"
                ),
                "longitude": (
                    None if missing_coords else f"{rng.uniform(-74.05, -73.70):.6f}"
                ),
                "on_street_name": py_rng.choice(SYNTHETIC_STREETS),
                "cross_street_name": py_rng.choice(SYNTHETIC_STREETS),
                "contributing_factor_vehicle_1": py_rng.choices(
                    factor_names, weights=factor_weights
                )[0],
                "contributing_factor_vehicle_2": "Unspecified",
                "vehicle_type_code1": py_rng.choices(
                    vehicle_names, weights=vehicle_weights
                )[0],
                "vehicle_type_code2": "4 dr sedan",
                "number_of_persons_injured": injured,
                "number_of_persons_killed": killed,
                "number_of_pedestrians_injured": ped_inj,
                "number_of_pedestrians_killed": ped_kill,
                "number_of_cyclist_injured": cyc_inj,
                "number_of_cyclist_killed": cyc_kill,
                "number_of_motorist_injured": mot_inj,
                "number_of_motorist_killed": mot_kill,
                "collision_id": f"synthetic-{i}",
            }
        )
    return pd.DataFrame(rows, columns=FETCH_COLUMNS)


def build_borough_geo(
    boundaries: list[dict[str, Any]],
) -> tuple[dict[str, Any] | None, float | None, int]:
    """Simplify borough geometry until the GeoJSON is under 1 MB.

    Returns (geojson or None, tolerance used or None, size in bytes).
    ``None`` geojson means the §3.2 fallback: cell scatter, no outlines.
    """
    for tolerance in SIMPLIFY_TOLERANCES:
        simplified = geo_mod.simplify_borough_geometry(boundaries, tolerance)
        geojson = geo_mod.build_borough_geojson(simplified)
        size = len(json.dumps(geojson).encode("utf-8"))
        if size < MAX_FILE_BYTES:
            return geojson, tolerance, size
    return None, None, 0


def write_insights(
    aggregates: dict[str, pd.DataFrame],
    record: dict[str, Any],
    out_path: Path,
) -> None:
    """Write ``outputs/insights_summary.md`` from the aggregates + record."""
    monthly = aggregates["monthly_counts"]
    hourly = aggregates["hourly_counts"]
    dow = aggregates["dow_counts"]
    borough = aggregates["borough_counts"]
    hotspots = aggregates["hotspot_cells"]
    streets = aggregates["top_streets"]
    factors = aggregates["factors"]
    vehicles = aggregates["vehicles"]
    severity = aggregates["severity_summary"]
    total = int(monthly["crashes"].sum())
    injured = int(monthly["persons_injured"].sum())
    killed = int(monthly["persons_killed"].sum())
    peak_hour_row = hourly.groupby("hour_of_day")["crashes"].sum().idxmax()
    peak_hour_crashes = int(hourly.groupby("hour_of_day")["crashes"].sum().max())
    peak_dow_row = dow.loc[dow["crashes"].idxmax()]
    worst_month_row = monthly.loc[monthly["crashes"].idxmax()]
    # The last month row is a 2-day stub (the window ends Dec 2), so the
    # quietest-month comparison uses full months only.
    full_months = monthly.iloc[:-1]
    best_month_row = full_months.loc[full_months["crashes"].idxmin()]
    stub_month_row = monthly.iloc[-1]
    top_hot = hotspots.iloc[0]
    n_hotspots = int(hotspots["is_hotspot"].sum())
    n_cells = len(hotspots)
    top_factor = factors.iloc[0]
    top_vehicle = vehicles.iloc[0]
    top_street = streets.iloc[0]
    worst_borough = borough.iloc[0]
    ped = severity[severity["group"] == "pedestrian"].iloc[0]
    cyc = severity[severity["group"] == "cyclist"].iloc[0]
    mot = severity[severity["group"] == "motorist"].iloc[0]
    synthetic_note = (
        "\n> **SYNTHETIC DATA — live API unreachable at build time.** "
        "All figures below come from the labelled synthetic fallback (seed 42), "
        "not from live NYPD records.\n"
        if record.get("synthetic")
        else ""
    )
    top10_lines = "\n".join(
        f"{i + 1}. Cell ({row.cell_lat:.3f}, {row.cell_lon:.3f}) — "
        f"{int(row.crashes)} crashes, {int(row.persons_injured)} injured, "
        f"{int(row.persons_killed)} killed, z = {row.zscore:.2f}, "
        f"most common street: {row.top_street or '—'}"
        for i, row in enumerate(
            hotspots[hotspots["is_hotspot"] == 1].head(10).itertuples()
        )
    )
    text = f"""# Day 29 — Road Accident Risk Dashboard: Insights

{synthetic_note}
**Window:** {record["window_start"]} → {record["window_end"]} (12 months, data as of {record["data_as_of"]}, accessed {record["access_date"]}).
**Total crashes:** {total:,} · **persons injured:** {injured:,} · **persons killed:** {killed:,} ·
**populated grid cells:** {n_cells:,} · **hotspot cells (z ≥ 2.0 and ≥ 5 crashes):** {n_hotspots}.

## Top-10 hotspot cells (incident summaries)

{top10_lines}

## Temporal shape

- **Peak hour:** {int(peak_hour_row)}:00 with {peak_hour_crashes:,} crashes across the window (weekday and weekend combined).
- **Peak day:** {peak_dow_row["day_name"]} with {int(peak_dow_row["crashes"]):,} crashes.
- **Monthly trend:** worst month {worst_month_row["month"]} ({int(worst_month_row["crashes"]):,} crashes); quietest full month {best_month_row["month"]} ({int(best_month_row["crashes"]):,} crashes); the final month {stub_month_row["month"]} is a stub ending {record["window_end"]} ({int(stub_month_row["crashes"]):,} crashes).

## Context

- **Top contributing factor:** {top_factor["factor"]} — {int(top_factor["crashes"]):,} crashes ({top_factor["share_pct"]:.2f}% of all crashes). "Unknown factor" share (Unspecified / Does Not Apply): {record["unspecified_factor_share_pct"]:.2f}%.
- **Top vehicle type:** {top_vehicle["vehicle_type"]} — {int(top_vehicle["crashes"]):,} crashes ({top_vehicle["share_pct"]:.2f}%).
- **Top street:** {top_street["on_street_name"]} ({top_street["borough"]}) — {int(top_street["crashes"]):,} crashes, {int(top_street["persons_injured"]):,} injured, {int(top_street["persons_killed"]):,} killed.
- **Borough with the most crashes:** {worst_borough["borough"]} — {int(worst_borough["crashes"]):,} crashes ({worst_borough["share_pct"]:.2f}%). Borough shares are labels only, not per-capita rates.
- **Severity split:** pedestrians {int(ped["persons_injured"]):,} injured / {int(ped["persons_killed"]):,} killed; cyclists {int(cyc["persons_injured"]):,} injured / {int(cyc["persons_killed"]):,} killed; motorists {int(mot["persons_injured"]):,} injured / {int(mot["persons_killed"]):,} killed.
- **Crashes without coordinates:** {record["cleaning_counts"]["rows_missing_coordinates"]:,} ({record["cleaning_counts"]["rows_missing_coordinates"] / total * 100:.2f}%) are excluded from the map and hotspot counts but stay in every other metric.

## Finding 1 — Persistent hotspots cluster on a few corridors

The top hotspot cell ({top_hot["cell_lat"]:.3f}, {top_hot["cell_lon"]:.3f}) holds {int(top_hot["crashes"])} crashes at z = {top_hot["zscore"]:.2f}, and the top street overall is {top_street["on_street_name"]} ({int(top_street["crashes"]):,} crashes). Recurring crashes concentrate in a small number of cells and streets rather than spreading evenly across the city — {n_hotspots} of {n_cells:,} populated cells clear the hotspot rule.

## Finding 2 — Crashes spike in the evening peak and on {peak_dow_row["day_name"]}s

The {int(peak_hour_row)}:00 hour is the busiest ({peak_hour_crashes:,} crashes) and {peak_dow_row["day_name"]} is the worst day ({int(peak_dow_row["crashes"]):,} crashes). The monthly total moves between {int(best_month_row["crashes"]):,} and {int(worst_month_row["crashes"]):,} crashes across full months, so timing — not just place — is a lever for enforcement and signal timing.

## Finding 3 — {top_factor["factor"]} dominates, but a large share is unknown

{top_factor["factor"]} accounts for {top_factor["share_pct"]:.2f}% of crashes, yet {record["unspecified_factor_share_pct"]:.2f}% of crashes carry an "Unspecified" / "Does Not Apply" factor, so no causal claim can rest on the factor ranking alone. Pedestrians bear a disproportionate share of the severe outcomes: {int(ped["persons_killed"])} of {killed} people killed were pedestrians.

## Recommendation

A road-safety analyst should investigate the top-10 hotspot cells first — starting with ({top_hot["cell_lat"]:.3f}, {top_hot["cell_lon"]:.3f}, {top_hot["top_street"] or "street not recorded"}) and {top_street["on_street_name"]} — with site visits and signal / enforcement reviews timed around the {int(peak_hour_row)}:00 peak. The evidence supports prioritising places and times, not blaming a single cause: the unknown-factor share is too large for a factor-led intervention.

## Limitations

- One 12-month window only, NYC only; data as of {record["data_as_of"]} (NYPD reporting lag ~4 days).
- No trained prediction: the hotspot z-score is a descriptive flag on one year of data.
- Grid cells are ≈1.1 km, not exact addresses; incident summaries name the most common street in a cell, not a pinpointed address.
- "Unspecified" factor is unknown, not a cause; borough shares are not per-capita rates; NYPD data is as reported.
"""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(text)


def _load_processed_aggregates() -> dict[str, pd.DataFrame]:
    names = [
        "monthly_counts",
        "hourly_counts",
        "dow_counts",
        "borough_counts",
        "hotspot_cells",
        "top_streets",
        "factors",
        "vehicles",
        "severity_summary",
    ]
    return {name: pd.read_csv(PROCESSED / f"{name}.csv") for name in names}


def _record_from_live(
    window_start: str,
    window_end: str,
    max_date: str,
    fetch_record: dict[str, Any],
    counts: dict[str, int],
    aggregates: dict[str, pd.DataFrame],
    geo_info: dict[str, Any],
    synthetic: bool,
    window_count: int | None,
    rebuild: dict[str, Any] | None = None,
) -> dict[str, Any]:
    total = int(counts["rows_kept"])
    hotspots = aggregates["hotspot_cells"]
    top_hot = hotspots.iloc[0]
    record: dict[str, Any] = {
        "source": "NYC Open Data, NYPD Motor Vehicle Collisions – Crashes",
        "dataset_id": "h9gi-nx95",
        "dataset_page": DATASET_PAGE,
        "api_endpoint": CRASHES_URL,
        "access_date": ACCESS_DATE,
        "data_as_of": max_date,
        "window_start": window_start,
        "window_end": window_end,
        "max_crash_date": max_date,
        "window_count_query": window_count,
        "synthetic": synthetic,
        "seed": 42 if synthetic else None,
        "fetch": fetch_record,
        "cleaning_counts": counts,
        "total_crashes": total,
        "rows_missing_coordinates": counts["rows_missing_coordinates"],
        "rows_blank_borough": counts["rows_blank_borough"],
        "populated_cells": len(hotspots),
        "hotspot_cells": int(hotspots["is_hotspot"].sum()),
        "top_hotspot": {
            "cell_lat": float(top_hot["cell_lat"]),
            "cell_lon": float(top_hot["cell_lon"]),
            "crashes": int(top_hot["crashes"]),
            "zscore": float(top_hot["zscore"]),
            "top_street": str(top_hot["top_street"]),
        },
        "unspecified_factor_share_pct": round(
            counts["unspecified_factor_rows"] / total * 100, 2
        ),
        "borough_geo": geo_info,
        "attribution": ATTRIBUTION,
    }
    if rebuild is not None:
        record["rebuild"] = rebuild
    return record


def _run_live() -> None:
    max_date = fetch_max_crash_date()
    max_dt = date.fromisoformat(max_date)
    window_end = max_date
    window_start = (max_dt - timedelta(days=364)).isoformat()
    window_count = fetch_window_count(window_start, window_end)
    synthetic = False
    fetch_record: dict[str, Any] = {}
    try:
        raw_df, fetch_record = fetch_crashes(window_start, window_end, window_count)
    except (requests.RequestException, ValueError, KeyError, RuntimeError) as exc:
        print(f"Live fetch failed after retries ({exc}); using synthetic fallback.")
        synthetic = True
        raw_df = generate_synthetic(window_start, window_end)
        fetch_record = {
            "mode": "synthetic",
            "pages": 0,
            "retries": MAX_ATTEMPTS,
            "duration_seconds": 0.0,
            "rows_fetched": len(raw_df),
            "error": str(exc),
        }
    RAW.mkdir(parents=True, exist_ok=True)
    if synthetic:
        raw_path = RAW / "crashes_synthetic.json"
        raw_df.to_json(raw_path, orient="records")
    else:
        raw_path = RAW / "crashes.json"
        raw_df.to_json(raw_path, orient="records")
        sample = raw_df.head(SAMPLE_ROWS)
        sample.to_json(RAW / "crashes_sample.json", orient="records")
        assert (RAW / "crashes_sample.json").stat().st_size < MAX_FILE_BYTES
    _finish_build(
        raw_df,
        window_start,
        window_end,
        max_date,
        fetch_record,
        synthetic,
        window_count,
    )


def _finish_build(
    raw_df: pd.DataFrame,
    window_start: str,
    window_end: str,
    max_date: str,
    fetch_record: dict[str, Any],
    synthetic: bool,
    window_count: int | None,
    rebuild: dict[str, Any] | None = None,
) -> None:
    cleaned, counts = clean_crashes(raw_df, window_start, window_end)
    aggregates = build_aggregates(cleaned)
    write_aggregates(aggregates)
    geo_info: dict[str, Any] = {"present": False, "tolerance": None, "size_bytes": 0}
    if not synthetic:
        boundaries: list[dict[str, Any]] | None = None
        boundaries_error = ""
        if (RAW / "borough_boundaries.json").exists():
            # Reuse the saved boundaries (makes --use-cache fully offline).
            boundaries = json.loads((RAW / "borough_boundaries.json").read_text())
        else:
            try:
                boundaries = fetch_borough_boundaries()
                (RAW / "borough_boundaries.json").write_text(json.dumps(boundaries))
            except (requests.RequestException, ValueError, KeyError, TypeError) as exc:
                boundaries_error = str(exc)
        if boundaries is not None:
            geojson, tolerance, size = build_borough_geo(boundaries)
            if geojson is not None:
                (PROCESSED / "borough_geo.json").write_text(json.dumps(geojson))
                geo_info = {"present": True, "tolerance": tolerance, "size_bytes": size}
            else:
                geo_info = {
                    "present": False,
                    "tolerance": None,
                    "size_bytes": 0,
                    "fallback": "simplification could not get borough_geo.json under 1 MB; cell-scatter map without borough outlines",
                }
        elif (PROCESSED / "borough_geo.json").exists():
            # Boundaries fetch failed but a simplified file already exists.
            geo_info = {
                "present": True,
                "tolerance": None,
                "size_bytes": (PROCESSED / "borough_geo.json").stat().st_size,
                "fallback": f"borough boundaries fetch failed ({boundaries_error}); reused existing borough_geo.json",
            }
        else:
            geo_info = {
                "present": False,
                "tolerance": None,
                "size_bytes": 0,
                "fallback": f"borough boundaries fetch failed ({boundaries_error}); cell-scatter map without borough outlines",
            }
    else:
        geo_info = {
            "present": False,
            "tolerance": None,
            "size_bytes": 0,
            "fallback": "synthetic fallback: no live borough-boundaries fetch",
        }
    build_sqlite(aggregates, PROCESSED / "crashes.sqlite")
    verify_sql_against_csvs(PROCESSED / "crashes.sqlite", aggregates)
    record = _record_from_live(
        window_start,
        window_end,
        max_date,
        fetch_record,
        counts,
        aggregates,
        geo_info,
        synthetic,
        window_count,
        rebuild,
    )
    (DATA / "data_source.json").write_text(json.dumps(record, indent=2))
    assert_data_sizes()
    make_charts.main()
    write_insights(aggregates, record, ROOT / "outputs" / "insights_summary.md")
    print(
        f"Build complete: {counts['rows_kept']:,} crashes kept, "
        f"{len(aggregates['hotspot_cells']):,} populated cells, "
        f"{int(aggregates['hotspot_cells']['is_hotspot'].sum())} hotspots, "
        f"synthetic={synthetic}."
    )


def _run_use_cache() -> None:
    raw_path = RAW / "crashes.json"
    if not raw_path.exists():
        raise FileNotFoundError(f"--use-cache needs {raw_path} (run --live first)")
    raw_df = pd.DataFrame(json.loads(raw_path.read_text()), columns=FETCH_COLUMNS)
    existing = DATA / "data_source.json"
    old: dict[str, Any] = {}
    if existing.exists():
        old = json.loads(existing.read_text())
        window_start, window_end, max_date = (
            old["window_start"],
            old["window_end"],
            old["max_crash_date"],
        )
        window_count = old.get("window_count_query")
    else:
        max_date = str(pd.to_datetime(raw_df["crash_date"]).max().date())
        max_dt = date.fromisoformat(max_date)
        window_end = max_date
        window_start = (max_dt - timedelta(days=364)).isoformat()
        window_count = None
    # Preserve the original live fetch record: data_source.json describes
    # how the raw data was obtained, not the last rebuild command.
    if old.get("fetch", {}).get("mode") == "live":
        fetch_record = old["fetch"]
        rebuild = {
            "mode": "use-cache",
            "note": "aggregates rebuilt from data/raw/crashes.json; raw data unchanged",
        }
    else:
        fetch_record = {
            "mode": "use-cache",
            "pages": 0,
            "retries": 0,
            "duration_seconds": 0.0,
            "rows_fetched": len(raw_df),
        }
        rebuild = None
    _finish_build(
        raw_df,
        window_start,
        window_end,
        max_date,
        fetch_record,
        False,
        window_count,
        rebuild,
    )


def _run_offline() -> None:
    aggregates = _load_processed_aggregates()
    build_sqlite(aggregates, PROCESSED / "crashes.sqlite")
    verify_sql_against_csvs(PROCESSED / "crashes.sqlite", aggregates)
    record = json.loads((DATA / "data_source.json").read_text())
    assert_data_sizes()
    make_charts.main()
    write_insights(aggregates, record, ROOT / "outputs" / "insights_summary.md")
    print("Offline rebuild complete: DB, charts, and insights regenerated.")


def main() -> None:
    """CLI entry point: ``--live`` | ``--offline`` | ``--use-cache``."""
    parser = argparse.ArgumentParser(description="Day 29 crash-data pipeline")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--live", action="store_true")
    group.add_argument("--offline", action="store_true")
    group.add_argument("--use-cache", action="store_true")
    args = parser.parse_args()
    if args.live:
        _run_live()
    elif args.use_cache:
        _run_use_cache()
    else:
        _run_offline()


if __name__ == "__main__":
    main()
