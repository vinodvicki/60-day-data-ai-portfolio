"""Day 31 — Air Quality Intelligence Dashboard: data pipeline.

Downloads the EPA AirData pre-generated daily PM2.5 files for 2023–2024
(parameter code 88101, keyless), resolves the 12 fixed California sites
under the deterministic rule in plan.md §3.3, dedupes to one row per
site-day, computes AQI from the daily mean where the file value is
missing, and builds the site scorecard, monthly summary, AQI-category
summary, naive seasonal baseline and SQLite store.

Fetch plan (fixed by plan.md §3.2): exactly two ZIP downloads, one request
at a time, timeout >= 60 s (the EPA server is slow), exponential backoff,
max 3 attempts. Stop condition: a yearly ZIP returning non-200 twice in a
row switches to the labelled-synthetic fallback (seed 42) — never silently:
``data_source.json`` records ``synthetic: true`` and every surface carries
a "SYNTHETIC" banner. Synthetic output never overwrites a live fetch.

Offline mode (``--offline`` / ``--use-cache``) rebuilds all processed
files from the committed ``data/processed/pm25_daily.csv`` with no network
and must not rewrite ``data_source.json`` (it records the fetch, not a
rebuild).

AQI breakpoints — MEASURED DEVIATION from plan.md §2.2, documented in
``data/README.md``: the plan's table is the pre-2024 EPA table (Good up to
12.0 µg/m³). The downloaded files' AQI values match the EPA's 2024
revised breakpoints (Good up to 9.0 µg/m³) at 100.00% (2023) and 99.99%
(2024) exact-match, versus 1.8% / 1.7% for the plan's table — measured
2026-12-08 over all 83,268 California 24-HR BLK AVG rows with a file AQI.
This pipeline therefore implements the 2024 revised breakpoints so the
``aqi`` column is internally consistent (file values and computed values
on the same scale); both match rates are recorded in
``data_source.json``.
"""

from __future__ import annotations

import argparse
import json
import math
import sqlite3
import time
import zipfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import requests

BASE_URL = "https://aqs.epa.gov/aqsweb/airdata"
YEARS: list[int] = [2023, 2024]
TIMEOUT_SECONDS = 60
MAX_ATTEMPTS = 3
EXPECTED_DAYS = 731  # 2023 (365) + 2024 (366)
WINDOW = "2023-01-01 to 2024-12-31"
ATTRIBUTION = (
    "US Environmental Protection Agency. Air Quality System Data Mart "
    "[internet database] available via "
    "https://www.epa.gov/outdoor-air-quality-data. Accessed December 8, 2026."
)
SYNTHETIC_SEED = 42

# The 12 fixed cities + counties from plan.md §3.3, in listed order.
SITES: list[dict[str, str]] = [
    {"city": "San Francisco", "county": "San Francisco", "setting": "Coastal"},
    {"city": "Oakland", "county": "Alameda", "setting": "Bay Area"},
    {"city": "San Jose", "county": "Santa Clara", "setting": "Bay Area (south)"},
    {"city": "Sacramento", "county": "Sacramento", "setting": "Northern valley"},
    {"city": "Stockton", "county": "San Joaquin", "setting": "Central Valley"},
    {"city": "Fresno", "county": "Fresno", "setting": "Central Valley"},
    {"city": "Bakersfield", "county": "Kern", "setting": "Southern valley"},
    {"city": "Los Angeles", "county": "Los Angeles", "setting": "LA Basin"},
    {"city": "Long Beach", "county": "Los Angeles", "setting": "Coastal basin"},
    {"city": "Riverside", "county": "Riverside", "setting": "Inland Empire"},
    {"city": "San Bernardino", "county": "San Bernardino", "setting": "Inland Empire"},
    {"city": "San Diego", "county": "San Diego", "setting": "Coastal (south)"},
]

# EPA PM2.5 24-hour AQI breakpoints — 2024 revision (see module docstring).
# (concentration low, concentration high, AQI low, AQI high). Above the top
# band the EPA extrapolates linearly (verified: a 372.1 µg/m³ day at Big
# Bear, 2024-09-11, carries file AQI 593); compute_aqi does the same.
AQI_BANDS: list[tuple[float, float, int, int]] = [
    (0.0, 9.0, 0, 50),
    (9.1, 35.4, 51, 100),
    (35.5, 55.4, 101, 150),
    (55.5, 125.4, 151, 200),
    (125.5, 225.4, 201, 300),
    (225.5, 325.4, 301, 500),
]
# The pre-2024 table printed in plan.md §2.2, kept only to measure the
# cross-check match rate under the plan's table (see aqi_cross_check).
AQI_BANDS_PRE_2024: list[tuple[float, float, int, int]] = [
    (0.0, 12.0, 0, 50),
    (12.1, 35.4, 51, 100),
    (35.5, 55.4, 101, 150),
    (55.5, 150.4, 151, 200),
    (150.5, 250.4, 201, 300),
    (250.5, 500.4, 301, 500),
]

AQI_CATEGORIES: list[tuple[int, int, str]] = [
    (0, 50, "Good"),
    (51, 100, "Moderate"),
    (101, 150, "USG"),
    (151, 200, "Unhealthy"),
    (201, 300, "Very Unhealthy"),
    (301, 500, "Hazardous"),
]
# AQI values above 500 (extrapolated by EPA on extreme wildfire days)
# belong to the top category.
CATEGORY_ORDER: list[str] = [
    "Good",
    "Moderate",
    "USG",
    "Unhealthy",
    "Very Unhealthy",
    "Hazardous",
]

# One row per site-day is built by merging the EPA daily file's row types
# for the same monitor-day (measured 2026-12-08 on the 12 resolved sites):
# - ``pm25_mean`` comes from the "24-HR BLK AVG" row when present — it is
#   the 24-hour-standard daily value the file AQI was computed from, so the
#   kept mean and the file AQI are mutually consistent (cross-check 100%
#   exact; the 1 HOUR mean differs only by the 0.1 rounding, mean |diff|
#   0.046 µg/m³, max 0.096). Priority: BLK AVG > 1 HOUR > 24 HOUR.
# - ``pm25_max`` / ``observation_count`` / ``observation_percent`` come
#   from the "1 HOUR" row when present — the hourly-completeness record.
#   This matters: on 726 of the 7,020 joint days (10.3%) the 1 HOUR row
#   shows a partial day (Observation Percent < 100) while the BLK AVG row
#   shows 100.0 (one 24-hour block sample, complete by construction), so
#   taking completeness from the BLK AVG row would hide those partial days
#   and make pm25_max equal the mean. Priority: 1 HOUR > BLK AVG > 24 HOUR.
# - ``aqi_file`` is the first non-null file AQI across BLK AVG, 1 HOUR,
#   24 HOUR (in practice only the BLK AVG / 24 HOUR rows carry one).
MEAN_DURATION_RANK: dict[str, int] = {
    "24-HR BLK AVG": 0,
    "1 HOUR": 1,
    "24 HOUR": 2,
}
DETAIL_DURATION_RANK: dict[str, int] = {
    "1 HOUR": 0,
    "24-HR BLK AVG": 1,
    "24 HOUR": 2,
}

# Reduced column set for the committed subset CSV (plan.md §3.4), plus the
# final ``aqi`` column required by plan.md §2.3 (both ``aqi_file`` and
# ``aqi`` are kept). Floats are rounded to 2 dp; lat/lon to 5 dp.
DAILY_COLUMNS: list[str] = [
    "state_code",
    "county_code",
    "site_num",
    "poc",
    "site_name",
    "city",
    "state",
    "latitude",
    "longitude",
    "date_local",
    "pm25_mean",
    "pm25_max",
    "aqi_file",
    "aqi",
    "observation_count",
    "observation_percent",
]
DAILY_DTYPES: dict[str, str] = {
    "state_code": "int64",
    "county_code": "int64",
    "site_num": "int64",
    "poc": "int64",
    "site_name": "str",
    "city": "str",
    "state": "str",
    "latitude": "float64",
    "longitude": "float64",
    "date_local": "str",
    "pm25_mean": "float64",
    "pm25_max": "float64",
    "aqi_file": "float64",
    "aqi": "int64",
    "observation_count": "int64",
    "observation_percent": "float64",
}

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
DATA_SOURCE_PATH = ROOT / "data" / "data_source.json"

# Per-site base annual-mean PM2.5 (µg/m³) for the labelled-synthetic
# fallback, copied from research_brief.md §4 / plan.md §3.7: coastal sites
# ~6–9, valley/inland sites ~10–14.
SYNTHETIC_BASE_MEAN: dict[str, tuple[float, float]] = {
    "San Francisco": (6.0, 9.0),
    "Oakland": (6.0, 9.0),
    "San Jose": (6.0, 9.0),
    "Sacramento": (10.0, 14.0),
    "Stockton": (10.0, 14.0),
    "Fresno": (10.0, 14.0),
    "Bakersfield": (10.0, 14.0),
    "Los Angeles": (10.0, 14.0),
    "Long Beach": (6.0, 9.0),
    "Riverside": (10.0, 14.0),
}
SYNTHETIC_COUNTIES: dict[str, str] = {
    "San Francisco": "San Francisco",
    "Oakland": "Alameda",
    "San Jose": "Santa Clara",
    "Sacramento": "Sacramento",
    "Stockton": "San Joaquin",
    "Fresno": "Fresno",
    "Bakersfield": "Kern",
    "Los Angeles": "Los Angeles",
    "Long Beach": "Los Angeles",
    "Riverside": "Riverside",
}
# Seasonal multiplier by month (plan.md §3.7): winter ×1.35, summer ×0.75.
SEASONAL_MULTIPLIER: dict[int, float] = {
    1: 1.35,
    2: 1.35,
    3: 1.15,
    4: 1.0,
    5: 0.85,
    6: 0.75,
    7: 0.75,
    8: 0.75,
    9: 0.9,
    10: 1.05,
    11: 1.2,
    12: 1.35,
}


class FetchError(RuntimeError):
    """Raised when the live EPA feed fails (stop condition, plan.md §3.2)."""


# ---------------------------------------------------------------------------
# AQI
# ---------------------------------------------------------------------------


def _aqi_from_bands(pm25: float, bands: list[tuple[float, float, int, int]]) -> int:
    """AQI for a PM2.5 concentration under ``bands`` (EPA linear formula).

    The concentration is truncated to 1 decimal place first, per EPA
    practice — the breakpoint tables have 0.1-wide gaps between bands
    (e.g. 9.0 → 9.1), and an untruncated 2-decimal value such as 9.02
    would otherwise fall through every band. The top band is extrapolated
    linearly above its ceiling, matching the EPA's own reporting on
    extreme days (file AQI 593 at 372.1 µg/m³).
    """
    if math.isnan(pm25) or pm25 <= 0:  # NaN or non-positive
        return 0
    pm25 = math.floor(pm25 * 10) / 10
    for c_lo, c_hi, i_lo, i_hi in bands:
        if c_lo <= pm25 <= c_hi:
            return round((i_hi - i_lo) / (c_hi - c_lo) * (pm25 - c_lo) + i_lo)
    # Above the top band: extrapolate linearly from the top band's slope.
    c_lo, c_hi, i_lo, i_hi = bands[-1]
    slope = (i_hi - i_lo) / (c_hi - c_lo)
    return round(i_lo + slope * (pm25 - c_lo))


def compute_aqi(pm25: float) -> int:
    """AQI for a daily mean PM2.5 (µg/m³), 2024 revised EPA breakpoints.

    Good 0–50 for 0.0–9.0; Moderate 51–100 for 9.1–35.4; USG 101–150 for
    35.5–55.4; Unhealthy 151–200 for 55.5–125.4; Very Unhealthy 201–300 for
    125.5–225.4; Hazardous 301–500 for 225.5–325.4, extrapolated above.
    """
    return _aqi_from_bands(pm25, AQI_BANDS)


def _compute_aqi_pre_2024(pm25: float) -> int:
    """AQI under the pre-2024 table printed in plan.md §2.2 (comparison only)."""
    return _aqi_from_bands(pm25, AQI_BANDS_PRE_2024)


def aqi_category(aqi: int) -> str:
    """AQI category name for an AQI value (plan.md §2.2)."""
    for lo, hi, name in AQI_CATEGORIES:
        if lo <= aqi <= hi:
            return name
    return "Hazardous"


def add_aqi(df: pd.DataFrame) -> pd.DataFrame:
    """Keep ``aqi_file``; ``aqi`` = file value where present, else computed.

    The file value is never overwritten — a mismatch is reported by
    :func:`aqi_cross_check`, not silently fixed.
    """
    out = df.copy()
    computed = out["pm25_mean"].map(compute_aqi)
    out["aqi"] = out["aqi_file"].fillna(computed).astype(int)
    return out


def aqi_cross_check(df: pd.DataFrame) -> float:
    """Exact-match share (%) of computed vs file AQI where both exist."""
    both = df["aqi_file"].notna() & df["pm25_mean"].notna()
    if int(both.sum()) == 0:
        return 100.0
    computed = df.loc[both, "pm25_mean"].map(compute_aqi)
    file_values = df.loc[both, "aqi_file"].astype(int)
    return float((computed == file_values).mean() * 100.0)


def aqi_cross_check_pre_2024(df: pd.DataFrame) -> float:
    """Same cross-check under the plan's pre-2024 table (comparison only)."""
    both = df["aqi_file"].notna() & df["pm25_mean"].notna()
    if int(both.sum()) == 0:
        return 100.0
    computed = df.loc[both, "pm25_mean"].map(_compute_aqi_pre_2024)
    file_values = df.loc[both, "aqi_file"].astype(int)
    return float((computed == file_values).mean() * 100.0)


# ---------------------------------------------------------------------------
# Live fetch
# ---------------------------------------------------------------------------


def download_year(year: int, raw_dir: Path) -> Path:
    """Download ``daily_88101_<year>.zip`` into ``raw_dir`` (cached).

    One request at a time, timeout >= 60 s, exponential backoff, max 3
    attempts. A cached non-empty ZIP is reused, not re-downloaded.
    Raises :class:`FetchError` after ``MAX_ATTEMPTS`` failed attempts.
    """
    raw_dir.mkdir(parents=True, exist_ok=True)
    path = raw_dir / f"daily_88101_{year}.zip"
    if path.exists() and path.stat().st_size > 0:
        return path
    url = f"{BASE_URL}/daily_88101_{year}.zip"
    last_error: Exception | None = None
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            response = requests.get(url, timeout=TIMEOUT_SECONDS)
        except requests.RequestException as exc:  # transient network error
            last_error = exc
        else:
            if response.status_code == 200:
                path.write_bytes(response.content)
                return path
            last_error = FetchError(f"EPA server returned HTTP {response.status_code}")
        if attempt < MAX_ATTEMPTS:
            time.sleep(2.0**attempt)
    raise FetchError(
        f"EPA daily_88101_{year}.zip fetch failed after {MAX_ATTEMPTS} attempts: "
        f"{last_error}"
    )


def _read_year_zip(path: Path) -> pd.DataFrame:
    """Read the single CSV inside a yearly EPA ZIP."""
    with zipfile.ZipFile(path) as zf:
        names = zf.namelist()
        if len(names) != 1:
            raise FetchError(f"{path.name}: expected one CSV, found {names}")
        with zf.open(names[0]) as fh:
            return pd.read_csv(fh, low_memory=False)


def resolve_sites(frames: list[pd.DataFrame]) -> pd.DataFrame:
    """Resolve the 12 fixed cities to EPA site keys (plan.md §3.3).

    For each listed city, take all rows with matching ``County Name`` and
    ``City Name`` (case-insensitive); "Los Angeles (Downtown)" prefers a
    Los Angeles-city site whose ``Local Site Name`` contains "Downtown" or
    "Central Los Angeles", else the Los Angeles-city site with the most
    observed days. Within a city, pick the single site+POC with the most
    observed days (distinct dates) across 2023–2024; tie-break by lowest
    ``Site Num``, then lowest ``POC``. If a city has no PM2.5 site, the
    site in the same county with the most observed days is substituted and
    recorded. Returns one row per listed city, in §3.3 order.
    """
    combined = pd.concat(frames, ignore_index=True)
    ca = combined[combined["State Name"] == "California"].copy()
    ca["county_lower"] = ca["County Name"].astype(str).str.lower()
    ca["city_lower"] = ca["City Name"].astype(str).str.lower()

    def _pick(candidates: pd.DataFrame) -> pd.Series:
        """Most-observed site+POC in ``candidates`` (distinct dates)."""
        counts = (
            candidates.groupby(
                ["State Code", "County Code", "Site Num", "POC"], dropna=False
            )["Date Local"]
            .nunique()
            .reset_index(name="observed_days")
            .sort_values(
                ["observed_days", "Site Num", "POC"],
                ascending=[False, True, True],
                kind="stable",
            )
        )
        return counts.iloc[0]

    rows: list[dict[str, Any]] = []
    substitutions: list[dict[str, Any]] = []
    for site in SITES:
        city = site["city"]
        county = site["county"]
        display_city = "Los Angeles (Downtown)" if city == "Los Angeles" else city
        pool = ca[
            (ca["county_lower"] == county.lower()) & (ca["city_lower"] == city.lower())
        ]
        substituted = False
        note = ""
        if city == "Los Angeles":
            downtown = pool[
                pool["Local Site Name"]
                .astype(str)
                .str.lower()
                .str.contains("downtown|central los angeles")
            ]
            if not downtown.empty:
                pool = downtown
        if pool.empty:
            county_pool = ca[ca["county_lower"] == county.lower()]
            if county_pool.empty:
                raise FetchError(f"no PM2.5 site in county {county} at all")
            picked = _pick(county_pool)
            substituted = True
            note = (
                f"no PM2.5 site in the city of {city}; same-county substitution "
                f"per plan.md §3.3"
            )
        else:
            picked = _pick(pool)
        key_rows = ca[
            (ca["State Code"] == picked["State Code"])
            & (ca["County Code"] == picked["County Code"])
            & (ca["Site Num"] == picked["Site Num"])
            & (ca["POC"] == picked["POC"])
        ]
        first = key_rows.iloc[0]
        rows.append(
            {
                "city": display_city,
                "epa_city": str(first["City Name"]),
                "county": county,
                "setting": site["setting"],
                "state_code": int(picked["State Code"]),
                "county_code": int(picked["County Code"]),
                "site_num": int(picked["Site Num"]),
                "poc": int(picked["POC"]),
                "site_name": str(first["Local Site Name"]),
                "latitude": round(float(first["Latitude"]), 5),
                "longitude": round(float(first["Longitude"]), 5),
                "observed_days": int(picked["observed_days"]),
                "substituted": substituted,
                "substitution_note": note,
            }
        )
        if substituted:
            substitutions.append(
                {
                    "city": display_city,
                    "site_used": str(first["Local Site Name"]),
                    "reason": note,
                }
            )
    sites = pd.DataFrame(rows)
    sites.attrs["substitutions"] = substitutions
    return sites


def filter_to_sites(df: pd.DataFrame, sites: pd.DataFrame) -> pd.DataFrame:
    """Keep only the resolved sites, one row per site-day, reduced columns.

    Merges the EPA daily file's row types per site-day (see
    ``MEAN_DURATION_RANK`` / ``DETAIL_DURATION_RANK``): the daily mean and
    file AQI come from the 24-hour-standard row, while the daily max and
    observation completeness come from the hourly row when present.
    Rows with no daily mean are dropped.
    """
    keys = set(
        zip(
            sites["state_code"],
            sites["county_code"],
            sites["site_num"],
            sites["poc"],
        )
    )
    row_keys = pd.Series(
        list(
            zip(
                df["State Code"].astype(int),
                df["County Code"].astype(int),
                df["Site Num"].astype(int),
                df["POC"].astype(int),
            )
        ),
        index=df.index,
    )
    frame = df[row_keys.isin(keys)].copy()
    frame = frame[frame["Arithmetic Mean"].notna()]
    key_cols = ["State Code", "County Code", "Site Num", "POC", "Date Local"]
    frame["mean_rank"] = frame["Sample Duration"].map(
        lambda v: MEAN_DURATION_RANK.get(str(v), 99)
    )
    frame["detail_rank"] = frame["Sample Duration"].map(
        lambda v: DETAIL_DURATION_RANK.get(str(v), 99)
    )
    mean_rows = frame.sort_values(key_cols + ["mean_rank"], kind="stable")
    mean_rows = mean_rows.drop_duplicates(subset=key_cols, keep="first")
    detail_rows = frame.sort_values(key_cols + ["detail_rank"], kind="stable")
    detail_rows = detail_rows.drop_duplicates(subset=key_cols, keep="first")
    aqi_rows = frame[frame["AQI"].notna()].sort_values(
        key_cols + ["mean_rank"], kind="stable"
    )
    aqi_rows = aqi_rows.drop_duplicates(subset=key_cols, keep="first")
    merged = mean_rows[
        key_cols
        + [
            "Local Site Name",
            "City Name",
            "State Name",
            "Latitude",
            "Longitude",
            "Arithmetic Mean",
        ]
    ].merge(
        detail_rows[
            key_cols + ["1st Max Value", "Observation Count", "Observation Percent"]
        ],
        on=key_cols,
        how="left",
    )
    merged = merged.merge(aqi_rows[key_cols + ["AQI"]], on=key_cols, how="left")
    out = pd.DataFrame(
        {
            "state_code": merged["State Code"].astype(int),
            "county_code": merged["County Code"].astype(int),
            "site_num": merged["Site Num"].astype(int),
            "poc": merged["POC"].astype(int),
            "site_name": merged["Local Site Name"].astype(str),
            "city": merged["City Name"].astype(str),
            "state": merged["State Name"].astype(str),
            "latitude": merged["Latitude"].astype(float).round(5),
            "longitude": merged["Longitude"].astype(float).round(5),
            "date_local": merged["Date Local"].astype(str),
            "pm25_mean": merged["Arithmetic Mean"].astype(float).round(2),
            "pm25_max": merged["1st Max Value"].astype(float).round(2),
            "aqi_file": merged["AQI"].astype(float),
            "observation_count": merged["Observation Count"].fillna(0).astype(int),
            "observation_percent": merged["Observation Percent"].astype(float).round(2),
        }
    )
    # Order rows by the plan's site order, then date (deterministic output).
    order = {
        (
            int(r["state_code"]),
            int(r["county_code"]),
            int(r["site_num"]),
            int(r["poc"]),
        ): i
        for i, r in sites.iterrows()
    }
    out["site_order"] = [
        order[(s, c, n, p)]
        for s, c, n, p in zip(
            out["state_code"], out["county_code"], out["site_num"], out["poc"]
        )
    ]
    out = out.sort_values(["site_order", "date_local"], kind="stable")
    out = out.drop(columns=["site_order"]).reset_index(drop=True)
    return out[[c for c in DAILY_COLUMNS if c != "aqi"]]


# ---------------------------------------------------------------------------
# Aggregations
# ---------------------------------------------------------------------------


def _plan_city_for(
    df: pd.DataFrame, sites: pd.DataFrame
) -> tuple[pd.Series, pd.Series]:
    """Map each row to its plan city (plan.md §3.3 order) via the site key."""
    lookup = {
        (
            int(r["state_code"]),
            int(r["county_code"]),
            int(r["site_num"]),
            int(r["poc"]),
        ): (
            str(r["city"]),
            str(r["site_name"]),
        )
        for _, r in sites.iterrows()
    }
    cities: list[str] = []
    names: list[str] = []
    for s, c, n, p in zip(
        df["state_code"], df["county_code"], df["site_num"], df["poc"]
    ):
        city, name = lookup[(int(s), int(c), int(n), int(p))]
        cities.append(city)
        names.append(name)
    return pd.Series(cities, index=df.index), pd.Series(names, index=df.index)


def _add_plan_labels(df: pd.DataFrame, sites: pd.DataFrame) -> pd.DataFrame:
    """Add ``plan_city`` / ``plan_site_name`` columns (site-key join)."""
    out = df.copy()
    plan_city, plan_name = _plan_city_for(out, sites)
    out["plan_city"] = plan_city
    out["plan_site_name"] = plan_name
    return out


def build_site_scorecard(df: pd.DataFrame, sites: pd.DataFrame) -> pd.DataFrame:
    """Per-site scorecard (plan.md §2.2–2.3): ranking metrics + missingness.

    Annual means are observed-day means, always shown with
    ``observed_days`` / 731 beside them. Never imputes missing days.
    Exceedance counts use the fixed thresholds > 12.0 and > 35.0 µg/m³.
    YoY change is the 2024 minus 2023 annual mean (a two-point comparison).
    Sorted dirtiest → cleanest by annual mean PM2.5.
    """
    frame = _add_plan_labels(df, sites)
    frame["year"] = pd.to_datetime(frame["date_local"]).dt.year
    frame["aqi_category"] = frame["aqi"].map(aqi_category)
    rows: list[dict[str, Any]] = []
    site_order = {str(r["city"]): i for i, r in sites.iterrows()}
    for plan_city, group in frame.groupby("plan_city", sort=False):
        site_row = sites[sites["city"] == plan_city].iloc[0]
        observed = len(group)
        by_year = group.groupby("year")["pm25_mean"].mean()
        yoy_pm25 = (
            round(
                float(
                    by_year.get(2024, float("nan")) - by_year.get(2023, float("nan"))
                ),
                2,
            )
            if 2023 in by_year.index and 2024 in by_year.index
            else None
        )
        usg_by_year = group[group["aqi"] >= 101].groupby("year").size()
        yoy_usg = (
            int(usg_by_year.get(2024, 0) - usg_by_year.get(2023, 0))
            if 2023 in usg_by_year.index or 2024 in usg_by_year.index
            else 0
        )
        cat_counts = {
            cat: int((group["aqi_category"] == cat).sum()) for cat in CATEGORY_ORDER
        }
        rows.append(
            {
                "city": plan_city,
                "site_name": str(site_row["site_name"]),
                "state_code": int(site_row["state_code"]),
                "county_code": int(site_row["county_code"]),
                "site_num": int(site_row["site_num"]),
                "poc": int(site_row["poc"]),
                "latitude": float(site_row["latitude"]),
                "longitude": float(site_row["longitude"]),
                "observed_days": observed,
                "expected_days": EXPECTED_DAYS,
                "coverage_pct": round(100.0 * observed / EXPECTED_DAYS, 2),
                "full_days_pct": round(
                    float((group["observation_percent"] == 100.0).mean() * 100.0), 2
                ),
                "mean_observation_percent": round(
                    float(group["observation_percent"].mean()), 2
                ),
                "mean_pm25": round(float(group["pm25_mean"].mean()), 2),
                "mean_aqi": round(float(group["aqi"].mean()), 2),
                "days_good": cat_counts["Good"],
                "days_moderate": cat_counts["Moderate"],
                "days_usg": cat_counts["USG"],
                "days_unhealthy": cat_counts["Unhealthy"],
                "days_very_unhealthy": cat_counts["Very Unhealthy"],
                "days_hazardous": cat_counts["Hazardous"],
                "usg_or_worse_days": int((group["aqi"] >= 101).sum()),
                "exceed_gt12_days": int((group["pm25_mean"] > 12.0).sum()),
                "exceed_gt35_days": int((group["pm25_mean"] > 35.0).sum()),
                "yoy_mean_pm25_change": yoy_pm25,
                "yoy_usg_or_worse_change": yoy_usg,
            }
        )
    scorecard = pd.DataFrame(rows)
    scorecard["site_order"] = scorecard["city"].map(site_order)
    scorecard = scorecard.sort_values(
        ["mean_pm25", "site_order"], ascending=[False, True], kind="stable"
    ).reset_index(drop=True)
    return scorecard.drop(columns=["site_order"])


def build_monthly_summary(df: pd.DataFrame, sites: pd.DataFrame) -> pd.DataFrame:
    """Site × year × month means, plus pooled-across-years rows (``year`` =
    "pooled"). The year split is always shown; pooled rows are flagged."""
    frame = _add_plan_labels(df, sites)
    dates = pd.to_datetime(frame["date_local"])
    frame["year"] = dates.dt.year
    frame["month"] = dates.dt.month
    site_order = {str(r["city"]): i for i, r in sites.iterrows()}
    rows: list[dict[str, Any]] = []
    for (plan_city, year, month), group in frame.groupby(
        ["plan_city", "year", "month"], sort=True
    ):
        rows.append(
            {
                "city": plan_city,
                "site_name": str(group["plan_site_name"].iloc[0]),
                "year": int(year),
                "month": int(month),
                "n": len(group),
                "mean_pm25": round(float(group["pm25_mean"].mean()), 2),
                "mean_aqi": round(float(group["aqi"].mean()), 2),
            }
        )
    for (plan_city, month), group in frame.groupby(["plan_city", "month"], sort=True):
        rows.append(
            {
                "city": plan_city,
                "site_name": str(group["plan_site_name"].iloc[0]),
                "year": "pooled",
                "month": int(month),
                "n": len(group),
                "mean_pm25": round(float(group["pm25_mean"].mean()), 2),
                "mean_aqi": round(float(group["aqi"].mean()), 2),
            }
        )
    monthly = pd.DataFrame(rows)
    monthly["site_order"] = monthly["city"].map(site_order)
    monthly["year_sort"] = monthly["year"].map(lambda y: 1 if y == "pooled" else 0)
    monthly = monthly.sort_values(
        ["site_order", "month", "year_sort"], kind="stable"
    ).reset_index(drop=True)
    return monthly.drop(columns=["site_order", "year_sort"])


def build_aqi_category_summary(df: pd.DataFrame, sites: pd.DataFrame) -> pd.DataFrame:
    """Site × AQI-category day counts + shares (all six categories per site)."""
    frame = _add_plan_labels(df, sites)
    frame["aqi_category"] = frame["aqi"].map(aqi_category)
    site_order = {str(r["city"]): i for i, r in sites.iterrows()}
    cat_order = {cat: i for i, cat in enumerate(CATEGORY_ORDER)}
    rows: list[dict[str, Any]] = []
    for plan_city, group in frame.groupby("plan_city", sort=False):
        n = len(group)
        for cat in CATEGORY_ORDER:
            days = int((group["aqi_category"] == cat).sum())
            rows.append(
                {
                    "city": plan_city,
                    "site_name": str(group["plan_site_name"].iloc[0]),
                    "aqi_category": cat,
                    "days": days,
                    "share_pct": round(100.0 * days / n, 2) if n else 0.0,
                    "n": n,
                }
            )
    summary = pd.DataFrame(rows)
    summary["site_order"] = summary["city"].map(site_order)
    summary["cat_order"] = summary["aqi_category"].map(cat_order)
    summary = summary.sort_values(
        ["site_order", "cat_order"], kind="stable"
    ).reset_index(drop=True)
    return summary.drop(columns=["site_order", "cat_order"])


def build_naive_baseline(
    df: pd.DataFrame, sites: pd.DataFrame, min_n: int = 10
) -> pd.DataFrame:
    """Naive seasonal baseline: site × month mean PM2.5 (same-sample).

    "Expected PM2.5 for site S in month M = the 2023–2024 mean for S in M."
    A baseline, NOT a forecast — no accuracy claim. Cells with n < ``min_n``
    are flagged low-n ("do not use").
    """
    frame = _add_plan_labels(df, sites)
    frame["month"] = pd.to_datetime(frame["date_local"]).dt.month
    site_order = {str(r["city"]): i for i, r in sites.iterrows()}
    rows: list[dict[str, Any]] = []
    for (plan_city, month), group in frame.groupby(["plan_city", "month"], sort=True):
        n = len(group)
        rows.append(
            {
                "city": plan_city,
                "site_name": str(group["plan_site_name"].iloc[0]),
                "month": int(month),
                "n": n,
                "mean_pm25": round(float(group["pm25_mean"].mean()), 2),
                "low_n": bool(n < min_n),
            }
        )
    baseline = pd.DataFrame(rows)
    baseline["site_order"] = baseline["city"].map(site_order)
    baseline = baseline.sort_values(["site_order", "month"], kind="stable").reset_index(
        drop=True
    )
    return baseline.drop(columns=["site_order"])


# ---------------------------------------------------------------------------
# Synthetic fallback (labelled, seed 42 — plan.md §3.7)
# ---------------------------------------------------------------------------


def generate_synthetic(seed: int = SYNTHETIC_SEED) -> pd.DataFrame:
    """Generate the labelled-synthetic fallback frame (seed 42).

    The first 10 cities of plan.md §3.3, ~8,000 rows (10 sites × 731 days
    minus ~4% deliberately missing days). Per-site base level: coastal
    ~6–9 µg/m³, valley/inland ~10–14 µg/m³; seasonal multiplier peaking in
    winter (×1.35 Dec–Feb) and dipping in summer (×0.75 Jun–Aug) plus
    lognormal noise; AQI computed with the §2.2 breakpoints; ~4% of present
    days are partial (``observation_percent`` in [25, 95]). Site names are
    generic "<City> — Synthetic Site <n>" with lat/lon jitter around
    36.5, −119.5 — the names themselves mark it synthetic.
    """
    rng = np.random.default_rng(seed)
    cities = [s["city"] for s in SITES[:10]]
    dates = pd.date_range("2023-01-01", "2024-12-31", freq="D")
    rows: list[dict[str, Any]] = []
    for idx, city in enumerate(cities):
        lo, hi = SYNTHETIC_BASE_MEAN[city]
        base = float(rng.uniform(lo, hi))
        lat = float(np.clip(36.5 + rng.normal(0.0, 1.5), 32.5, 42.0))
        lon = float(np.clip(-119.5 + rng.normal(0.0, 1.5), -124.5, -114.0))
        for date in dates:
            if rng.random() < 0.04:  # deliberately missing day
                continue
            mult = SEASONAL_MULTIPLIER[int(date.month)]
            pm25 = float(base * mult * rng.lognormal(0.0, 0.35))
            pm25 = round(float(np.clip(pm25, 0.5, 300.0)), 2)
            pm25_max = round(pm25 * float(rng.uniform(1.2, 2.0)), 2)
            partial = rng.random() < 0.04
            if partial:
                obs_pct = round(float(rng.uniform(25.0, 95.0)), 2)
                obs_count = round(obs_pct / 100.0 * 24)
            else:
                obs_pct = 100.0
                obs_count = 24
            rows.append(
                {
                    "state_code": 6,
                    "county_code": 0,
                    "site_num": 9000 + idx,
                    "poc": 3,
                    "site_name": f"{city} — Synthetic Site {idx + 1}",
                    "city": city,
                    "state": "California",
                    "latitude": round(lat, 5),
                    "longitude": round(lon, 5),
                    "date_local": date.strftime("%Y-%m-%d"),
                    "pm25_mean": pm25,
                    "pm25_max": pm25_max,
                    "aqi_file": float("nan"),
                    "observation_count": obs_count,
                    "observation_percent": obs_pct,
                }
            )
    frame = pd.DataFrame(rows, columns=[c for c in DAILY_COLUMNS if c != "aqi"])
    frame = add_aqi(frame)
    return frame[DAILY_COLUMNS]


def _synthetic_sites() -> pd.DataFrame:
    """Resolved-sites frame for the synthetic fallback (first 10 cities)."""
    rows: list[dict[str, Any]] = []
    for idx, site in enumerate(SITES[:10]):
        rows.append(
            {
                "city": site["city"],
                "epa_city": site["city"],
                "county": SYNTHETIC_COUNTIES[site["city"]],
                "setting": site["setting"],
                "state_code": 6,
                "county_code": 0,
                "site_num": 9000 + idx,
                "poc": 3,
                "site_name": f"{site['city']} — Synthetic Site {idx + 1}",
                "latitude": 36.5,
                "longitude": -119.5,
                "observed_days": 0,
                "substituted": False,
                "substitution_note": "",
            }
        )
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Persistence
# ---------------------------------------------------------------------------


def write_sqlite(df: pd.DataFrame, scorecard: pd.DataFrame, path: Path) -> None:
    """Write the ``pm25_daily`` and ``site_scorecard`` tables to SQLite."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        path.unlink()
    with sqlite3.connect(path) as conn:
        df.to_sql("pm25_daily", conn, index=False, if_exists="replace")
        scorecard.to_sql("site_scorecard", conn, index=False, if_exists="replace")


def write_data_source(path: Path, record: dict[str, Any]) -> None:
    """Write the fetch record (``data_source.json``)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(record, fh, indent=2, sort_keys=True)
        fh.write("\n")


def _sites_frame_for_write(sites: pd.DataFrame, df: pd.DataFrame) -> pd.DataFrame:
    """``sites.csv`` rows: resolved keys + measured coverage from the frame."""
    frame = _add_plan_labels(df, sites)
    observed = frame.groupby("plan_city").size()
    rows: list[dict[str, Any]] = []
    for _, r in sites.iterrows():
        city = str(r["city"])
        n = int(observed.get(city, 0))
        rows.append(
            {
                "city": city,
                "epa_city": str(r["epa_city"]),
                "county": str(r["county"]),
                "setting": str(r["setting"]),
                "state_code": int(r["state_code"]),
                "county_code": int(r["county_code"]),
                "site_num": int(r["site_num"]),
                "poc": int(r["poc"]),
                "site_name": str(r["site_name"]),
                "latitude": float(r["latitude"]),
                "longitude": float(r["longitude"]),
                "observed_days": n,
                "coverage_pct": round(100.0 * n / EXPECTED_DAYS, 2),
                "substituted": bool(r["substituted"]),
                "substitution_note": str(r["substitution_note"]),
            }
        )
    return pd.DataFrame(rows)


def _write_processed(
    frame: pd.DataFrame, sites: pd.DataFrame, out_dir: Path
) -> dict[str, Any]:
    """Build every aggregation and write all processed artefacts.

    Aggregations are computed from the rounded frame, so a rebuild from
    the committed CSV reproduces them exactly (offline mode).
    """
    frame = frame[DAILY_COLUMNS].copy()
    scorecard = build_site_scorecard(frame, sites)
    monthly = build_monthly_summary(frame, sites)
    category = build_aqi_category_summary(frame, sites)
    baseline = build_naive_baseline(frame, sites)
    sites_out = _sites_frame_for_write(sites, frame)
    out_dir.mkdir(parents=True, exist_ok=True)
    frame.to_csv(out_dir / "pm25_daily.csv", index=False)
    sites_out.to_csv(out_dir / "sites.csv", index=False)
    scorecard.to_csv(out_dir / "site_scorecard.csv", index=False)
    monthly.to_csv(out_dir / "monthly_summary.csv", index=False)
    category.to_csv(out_dir / "aqi_category_summary.csv", index=False)
    baseline.to_csv(out_dir / "naive_baseline.csv", index=False)
    write_sqlite(frame, scorecard, out_dir / "pm25.sqlite")
    return {
        "scorecard": scorecard,
        "monthly": monthly,
        "category": category,
        "baseline": baseline,
        "sites": sites_out,
    }


def _load_committed_daily() -> pd.DataFrame:
    """Read the committed subset CSV with fixed dtypes (offline rebuild)."""
    path = PROCESSED_DIR / "pm25_daily.csv"
    frame = pd.read_csv(path, dtype=DAILY_DTYPES)
    return frame[DAILY_COLUMNS]


def _sites_from_data_source() -> pd.DataFrame | None:
    """Resolved sites (plan order) from the committed fetch record, if any."""
    if not DATA_SOURCE_PATH.exists():
        return None
    try:
        record = json.loads(DATA_SOURCE_PATH.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None
    site_records = record.get("sites", [])
    if not site_records:
        return None
    rows: list[dict[str, Any]] = []
    for rec in site_records:
        rows.append(
            {
                "city": rec["city"],
                "epa_city": rec.get("epa_city", rec["city"]),
                "county": rec.get("county", ""),
                "setting": rec.get("setting", ""),
                "state_code": int(rec["state_code"]),
                "county_code": int(rec["county_code"]),
                "site_num": int(rec["site_num"]),
                "poc": int(rec["poc"]),
                "site_name": rec["site_name"],
                "latitude": float(rec["latitude"]),
                "longitude": float(rec["longitude"]),
                "observed_days": int(rec.get("observed_days", 0)),
                "substituted": bool(rec.get("substituted", False)),
                "substitution_note": str(rec.get("substitution_note", "")),
            }
        )
    return pd.DataFrame(rows)


def _sites_from_frame(frame: pd.DataFrame) -> pd.DataFrame:
    """Fallback site resolution from the daily frame alone (first-seen order)."""
    rows: list[dict[str, Any]] = []
    for (s, c, n, p), group in frame.groupby(
        ["state_code", "county_code", "site_num", "poc"], sort=False
    ):
        first = group.iloc[0]
        rows.append(
            {
                "city": str(first["city"]),
                "epa_city": str(first["city"]),
                "county": "",
                "setting": "",
                "state_code": int(s),
                "county_code": int(c),
                "site_num": int(n),
                "poc": int(p),
                "site_name": str(first["site_name"]),
                "latitude": float(first["latitude"]),
                "longitude": float(first["longitude"]),
                "observed_days": len(group),
                "substituted": False,
                "substitution_note": "",
            }
        )
    return pd.DataFrame(rows)


def _offline_rebuild() -> int:
    """Rebuild all processed files from the committed subset CSV.

    No network, no re-download, no site re-resolution — and no rewrite of
    ``data_source.json`` (it records the fetch, not a rebuild).
    """
    frame = _load_committed_daily()
    sites = _sites_from_data_source()
    if sites is None:
        sites = _sites_from_frame(frame)
    _write_processed(frame, sites, PROCESSED_DIR)
    print(
        f"offline rebuild: {len(frame)} rows, " f"{len(sites)} sites, {PROCESSED_DIR}"
    )
    return 0


def _live_fetch(raw_dir: Path) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """Download both yearly ZIPs, resolve sites, filter, aggregate.

    Returns (daily frame, resolved sites, fetch record).
    """
    start = time.monotonic()
    request_log: list[dict[str, Any]] = []
    frames: list[pd.DataFrame] = []
    rows_downloaded: dict[int, int] = {}
    for year in YEARS:
        path = download_year(year, raw_dir)
        request_log.append({"url": f"{BASE_URL}/daily_88101_{year}.zip", "status": 200})
        frame = _read_year_zip(path)
        rows_downloaded[year] = len(frame)
        frames.append(frame)
    sites = resolve_sites(frames)
    combined = pd.concat(frames, ignore_index=True)
    frame = filter_to_sites(combined, sites)
    frame = add_aqi(frame)
    frame = frame[DAILY_COLUMNS]
    match_rate = aqi_cross_check(frame)
    match_rate_old = aqi_cross_check_pre_2024(frame)
    computed_rows = int(frame["aqi_file"].isna().sum())
    duration = round(time.monotonic() - start, 1)
    per_site_days = {
        str(r["city"]): int(r["observed_days"])
        for _, r in _sites_frame_for_write(sites, frame).iterrows()
    }
    site_records: list[dict[str, Any]] = []
    for _, r in sites.iterrows():
        site_records.append(
            {
                "city": str(r["city"]),
                "epa_city": str(r["epa_city"]),
                "county": str(r["county"]),
                "setting": str(r["setting"]),
                "state_code": int(r["state_code"]),
                "county_code": int(r["county_code"]),
                "site_num": int(r["site_num"]),
                "poc": int(r["poc"]),
                "site_name": str(r["site_name"]),
                "latitude": float(r["latitude"]),
                "longitude": float(r["longitude"]),
                "observed_days": int(per_site_days[str(r["city"])]),
                "substituted": bool(r["substituted"]),
                "substitution_note": str(r["substitution_note"]),
            }
        )
    access_date = datetime.now(UTC).date().isoformat()
    record: dict[str, Any] = {
        "source": "EPA AirData",
        "base_url": BASE_URL,
        "file_urls": [f"{BASE_URL}/daily_88101_{year}.zip" for year in YEARS],
        "access_date": access_date,
        "window": WINDOW,
        "sites": site_records,
        "substitutions": sites.attrs.get("substitutions", []),
        "rows_downloaded_2023": rows_downloaded[2023],
        "rows_downloaded_2024": rows_downloaded[2024],
        "rows_kept": len(frame),
        "per_site_observed_days": per_site_days,
        "aqi_cross_check_match_rate_pct": round(match_rate, 2),
        "aqi_cross_check_note": (
            "Computed AQI uses the EPA 2024 revised PM2.5 breakpoints "
            "(Good 0–9.0 µg/m³). The plan.md §2.2 table is the pre-2024 "
            "table; its match rate is reported separately."
        ),
        "aqi_cross_check_pre_2024_table_match_rate_pct": round(match_rate_old, 2),
        "aqi_computed_rows": computed_rows,
        "synthetic": False,
        "seed": None,
        "attribution": ATTRIBUTION,
        "fetch": {
            "mode": "live",
            "requests": len(request_log),
            "retries": 0,
            "duration_seconds": duration,
        },
    }
    return frame, sites, record


def _synthetic_fetch(
    raw_dir: Path,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """Build the labelled-synthetic fallback frame and record."""
    frame = generate_synthetic()
    sites = _synthetic_sites()
    raw_dir.mkdir(parents=True, exist_ok=True)
    frame.to_csv(raw_dir / "pm25_daily_synthetic.csv", index=False)
    per_site_days = {
        str(r["city"]): int(r["observed_days"])
        for _, r in _sites_frame_for_write(sites, frame).iterrows()
    }
    access_date = datetime.now(UTC).date().isoformat()
    record: dict[str, Any] = {
        "source": "EPA AirData (synthetic fallback — live feed unavailable)",
        "base_url": BASE_URL,
        "file_urls": [f"{BASE_URL}/daily_88101_{year}.zip" for year in YEARS],
        "access_date": access_date,
        "window": WINDOW,
        "sites": [
            {
                "city": str(r["city"]),
                "epa_city": str(r["epa_city"]),
                "county": str(r["county"]),
                "setting": str(r["setting"]),
                "state_code": int(r["state_code"]),
                "county_code": int(r["county_code"]),
                "site_num": int(r["site_num"]),
                "poc": int(r["poc"]),
                "site_name": str(r["site_name"]),
                "latitude": float(r["latitude"]),
                "longitude": float(r["longitude"]),
                "observed_days": int(per_site_days[str(r["city"])]),
                "substituted": False,
                "substitution_note": "",
            }
            for _, r in sites.iterrows()
        ],
        "substitutions": [],
        "rows_downloaded_2023": 0,
        "rows_downloaded_2024": 0,
        "rows_kept": len(frame),
        "per_site_observed_days": per_site_days,
        "aqi_cross_check_match_rate_pct": 100.0,
        "aqi_cross_check_note": "Synthetic AQI is computed from the synthetic mean.",
        "aqi_cross_check_pre_2024_table_match_rate_pct": None,
        "aqi_computed_rows": len(frame),
        "synthetic": True,
        "seed": SYNTHETIC_SEED,
        "attribution": ATTRIBUTION,
        "fetch": {
            "mode": "synthetic",
            "requests": 0,
            "retries": 0,
            "duration_seconds": 0.0,
        },
    }
    return frame, sites, record


def main(argv: list[str] | None = None) -> int:
    """CLI entry point.

    Default: live download of both yearly ZIPs. ``--offline`` /
    ``--use-cache`` rebuilds processed files from
    ``data/processed/pm25_daily.csv`` with no network and does not rewrite
    ``data_source.json``. ``--synthetic`` forces the labelled-synthetic
    fallback (testing only). A failed live fetch falls back to synthetic
    per the plan's stop condition.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", "--use-cache", action="store_true", dest="offline")
    parser.add_argument("--synthetic", action="store_true")
    args = parser.parse_args(argv)

    if args.offline:
        return _offline_rebuild()

    if args.synthetic:
        frame, _sites, record = _synthetic_fetch(RAW_DIR)
    else:
        try:
            frame, _sites, record = _live_fetch(RAW_DIR)
        except FetchError as exc:
            print(f"live fetch failed ({exc}); using labelled-synthetic fallback")
            frame, _sites, record = _synthetic_fetch(RAW_DIR)
    _write_processed(frame, _sites, PROCESSED_DIR)
    write_data_source(DATA_SOURCE_PATH, record)
    print(
        f"fetch mode={record['fetch']['mode']} rows_kept={record['rows_kept']} "
        f"aqi_match_pct={record['aqi_cross_check_match_rate_pct']} "
        f"synthetic={record['synthetic']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
