"""Day 32 — Heatwave Risk Analyzer: data pipeline.

Downloads NOAA NCEI nClimDiv county monthly tmax (live, keyless) and the
CDC/ATSDR SVI 2022 county layer (ArcGIS FeatureServer, keyless), joins them
on 5-digit FIPS, and builds a transparent composite Heat Risk Index:

    Exposure Score = equal-weight (0.25 each) mean of four min-max
    normalised components (summer mean tmax 1995-2024, 1961-1990 anomaly,
    hot-months proxy, trend degF/decade), normalised across the joined
    CONUS sample.
    HRI = 0.5 * Exposure Score + 0.5 * RPL_THEMES.

Priority tiers are HRI quintiles. All normalisation min/max and quintile
cut points are recorded in ``data/data_source.json`` — never hard-coded.

Hot-months proxy: May-Sep months 1995-2024 whose monthly mean tmax is
>= 90 degF. This is a MONTHLY-MEAN PROXY, NOT a count of days >= 90 degF
(true daily counts would need GHCN-Daily station data; rejected in the
plan). The proxy wording appears on every surface.

Scope: contiguous US (CONUS) only — nClimDiv covers CONUS state codes
only, so non-CONUS SVI counties are dropped from the join and reported.

CLI:
    python src/data_pipeline.py                  # live download
    python src/data_pipeline.py --offline        # rebuild from committed
                                                 # data/processed/*.csv
    python src/data_pipeline.py --synthetic      # labelled synthetic
                                                 # fallback (seed 42)
"""

from __future__ import annotations

import argparse
import json
import re
import time
from datetime import date
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import requests

BASE_URL: str = "https://www.ncei.noaa.gov/pub/data/cirs/climdiv"
SVI_URL: str = (
    "https://onemap.cdc.gov/OneMapServices/rest/services/SVI/"
    "CDC_ATSDR_Social_Vulnerability_Index_2022_USA/FeatureServer/1/query"
)
GEOJSON_URL: str = (
    "https://raw.githubusercontent.com/plotly/datasets/master/"
    "geojson-counties-fips.json"
)
TIMEOUT_SECONDS: int = 60
MAX_ATTEMPTS: int = 3
RECENT_YEARS: tuple[int, int] = (1995, 2024)
BASELINE_YEARS: tuple[int, int] = (1961, 1990)
HOT_MONTHS: tuple[int, ...] = (5, 6, 7, 8, 9)  # May-Sep
HOT_THRESHOLD_F: float = 90.0
EXPOSURE_COMPONENTS: list[str] = [
    "summer_mean_tmax",
    "anomaly",
    "hot_months",
    "trend_per_decade",
]
EXPOSURE_WEIGHT: float = 0.5
VULNERABILITY_WEIGHT: float = 0.5
SYNTHETIC_SEED: int = 42
SYNTHETIC_N: int = 100

# nClimDiv state codes are its own sequential numbering (01 Alabama ...
# 48 Wyoming, 49 Hawaii, 50 Alaska — see county-readme.txt, STATE CODE
# TABLE), NOT FIPS state codes. The county code (chars 3-5) IS the FIPS
# county code (alphabetical within state). Map the state part to FIPS.
NCLIMDIV_TO_FIPS_STATE: dict[str, str] = {
    "01": "01",  # Alabama
    "02": "04",  # Arizona
    "03": "05",  # Arkansas
    "04": "06",  # California
    "05": "08",  # Colorado
    "06": "09",  # Connecticut
    "07": "10",  # Delaware
    "08": "12",  # Florida
    "09": "13",  # Georgia
    "10": "16",  # Idaho
    "11": "17",  # Illinois
    "12": "18",  # Indiana
    "13": "19",  # Iowa
    "14": "20",  # Kansas
    "15": "21",  # Kentucky
    "16": "22",  # Louisiana
    "17": "23",  # Maine
    "18": "24",  # Maryland
    "19": "25",  # Massachusetts
    "20": "26",  # Michigan
    "21": "27",  # Minnesota
    "22": "28",  # Mississippi
    "23": "29",  # Missouri
    "24": "30",  # Montana
    "25": "31",  # Nebraska
    "26": "32",  # Nevada
    "27": "33",  # New Hampshire
    "28": "34",  # New Jersey
    "29": "35",  # New Mexico
    "30": "36",  # New York
    "31": "37",  # North Carolina
    "32": "38",  # North Dakota
    "33": "39",  # Ohio
    "34": "40",  # Oklahoma
    "35": "41",  # Oregon
    "36": "42",  # Pennsylvania
    "37": "44",  # Rhode Island
    "38": "45",  # South Carolina
    "39": "46",  # South Dakota
    "40": "47",  # Tennessee
    "41": "48",  # Texas
    "42": "49",  # Utah
    "43": "50",  # Vermont
    "44": "51",  # Virginia
    "45": "53",  # Washington
    "46": "54",  # West Virginia
    "47": "55",  # Wisconsin
    "48": "56",  # Wyoming
    "49": "15",  # Hawaii
    "50": "02",  # Alaska
}

SVI_FIELDS: list[str] = [
    "COUNTY",
    "ST_ABBR",
    "FIPS",
    "RPL_THEMES",
    "RPL_THEME1",
    "RPL_THEME2",
    "RPL_THEME3",
    "RPL_THEME4",
    "EP_AGE65",
    "EP_POV150",
    "EP_DISABL",
    "EP_NOVEH",
    "EP_MOBILE",
    "EP_CROWD",
    "EP_MINRTY",
    "EP_AGE17",
]

TIER_ORDER: list[str] = ["Very high", "High", "Moderate", "Low", "Very low"]

ROOT: Path = Path(__file__).resolve().parents[1]
DATA_DIR: Path = ROOT / "data"
RAW_DIR: Path = DATA_DIR / "raw"
PROCESSED_DIR: Path = DATA_DIR / "processed"

# Request log: one entry per URL fetched (url, attempts, final status).
REQUEST_LOG: list[dict[str, Any]] = []


def _request_with_retries(
    url: str, params: dict[str, Any] | None = None, stream: bool = False
) -> requests.Response:
    """GET ``url`` with up to MAX_ATTEMPTS attempts and exponential backoff.

    Raises the last exception (or returns the last non-200 response) after
    the final attempt. Every attempt is appended to REQUEST_LOG.
    """
    last_exc: Exception | None = None
    last_response: requests.Response | None = None
    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            response = requests.get(
                url, params=params, timeout=TIMEOUT_SECONDS, stream=stream
            )
            REQUEST_LOG.append(
                {"url": url, "attempt": attempt, "status": response.status_code}
            )
            if response.status_code == 200:
                return response
            last_response = response
        except requests.RequestException as exc:
            last_exc = exc
            REQUEST_LOG.append({"url": url, "attempt": attempt, "status": "error"})
        if attempt < MAX_ATTEMPTS:
            time.sleep(2.0 ** (attempt - 1))
    if last_response is not None:
        raise requests.HTTPError(
            f"GET {url} failed after {MAX_ATTEMPTS} attempts "
            f"(last status {last_response.status_code})"
        )
    assert last_exc is not None
    raise last_exc


def read_procdate(base_url: str = BASE_URL) -> str:
    """Read the nClimDiv vintage pointer and return the 8-digit date.

    The vintage moves monthly; it is read live at build time and never
    hard-coded. The legacy ``pub/data/cirs/climdiv`` URL 301-redirects to
    the current ``monitoring-content`` location; requests follows it.
    """
    response = _request_with_retries(f"{base_url}/procdate.txt")
    procdate = response.text.strip()
    if not re.fullmatch(r"\d{8}", procdate):
        raise ValueError(f"Unexpected procdate.txt contents: {procdate!r}")
    return procdate


def download_file(url: str, dest: Path) -> Path:
    """Download ``url`` to ``dest`` (one request, 3 attempts, backoff)."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    response = _request_with_retries(url, stream=True)
    with dest.open("wb") as handle:
        for chunk in response.iter_content(chunk_size=1 << 20):
            if chunk:
                handle.write(chunk)
    return dest


def parse_nclimdiv(path: Path, element: str = "27") -> pd.DataFrame:
    """Parse an nClimDiv county fixed-width file into a tidy frame.

    Columns: ``fips`` (5-digit string), ``year`` (int), ``m01``..``m12``
    (monthly values in degF; -99.90 becomes NaN). Rows whose element code
    is not ``element`` are dropped, never silently mixed in.
    """
    raw = pd.read_fwf(
        path, widths=[11] + [7] * 12, header=None, dtype=str, na_filter=False
    )
    raw.columns = ["key", *[f"m{m:02d}" for m in range(1, 13)]]
    key = raw["key"].str.strip().str.zfill(11)
    state_nclimdiv = key.str[:2]
    state_fips = state_nclimdiv.map(NCLIMDIV_TO_FIPS_STATE).fillna(state_nclimdiv)
    raw["fips"] = state_fips + key.str[2:5]
    raw["element"] = key.str[5:7]
    raw["year"] = pd.to_numeric(key.str[7:11], errors="coerce")
    parsed = raw[raw["element"] == element].copy()
    for month in range(1, 13):
        col = f"m{month:02d}"
        parsed[col] = pd.to_numeric(parsed[col].str.strip(), errors="coerce")
        parsed.loc[parsed[col] == -99.90, col] = np.nan
    parsed = parsed.dropna(subset=["year"])
    parsed["year"] = parsed["year"].astype(int)
    return parsed[["fips", "year", *[f"m{m:02d}" for m in range(1, 13)]]]


def fetch_svi() -> pd.DataFrame:
    """Fetch the SVI 2022 county layer in 2 paged ArcGIS queries.

    ``maxRecordCount`` is 2000, so pages use ``resultOffset`` 0 and 2000.
    Returns one row per county with a 5-digit string ``fips``.
    """
    frames: list[pd.DataFrame] = []
    offset = 0
    while True:
        params: dict[str, Any] = {
            "where": "1=1",
            "outFields": ",".join(SVI_FIELDS),
            "returnGeometry": "false",
            "resultOffset": offset,
            "f": "json",
        }
        response = _request_with_retries(SVI_URL, params=params)
        payload: dict[str, Any] = response.json()
        features: list[dict[str, Any]] = payload.get("features", [])
        if not features:
            break
        rows = [feature["attributes"] for feature in features]
        frames.append(pd.DataFrame(rows))
        if len(features) < 2000:
            break
        offset += 2000
    if not frames:
        raise ValueError("SVI fetch returned no features")
    svi = pd.concat(frames, ignore_index=True)
    svi["FIPS"] = svi["FIPS"].astype(str).str.strip().str.zfill(5)
    return svi


def fetch_geojson(dest: Path) -> dict[str, Any]:
    """Download the Plotly county GeoJSON cache and return the parsed dict."""
    response = _request_with_retries(GEOJSON_URL, stream=True)
    dest.parent.mkdir(parents=True, exist_ok=True)
    payload = response.content
    dest.write_bytes(payload)
    parsed: dict[str, Any] = json.loads(payload.decode("utf-8"))
    return parsed


def _summer_series(frame: pd.DataFrame) -> pd.Series:
    """Jun-Aug mean tmax per row; NaN if any of the three months is missing."""
    return frame[["m06", "m07", "m08"]].mean(axis=1, skipna=False)


def build_exposure(tmax: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Compute per-county heat-exposure metrics from parsed tmax rows.

    Returns the exposure frame plus the count of county-years (within the
    1961-2024 years actually used) excluded from a summer mean because a
    Jun-Aug month was missing.

    Scope is CONUS only: nClimDiv also ships Hawaii (49) and Alaska (50),
    which are excluded here (the join reports them separately).
    """
    frame = tmax[~tmax["fips"].str[:2].isin(NON_CONUS_STATE_CODES)].copy()
    frame["summer"] = _summer_series(frame)
    used_years = frame[
        (frame["year"] >= BASELINE_YEARS[0]) & (frame["year"] <= RECENT_YEARS[1])
    ]
    excluded = int(used_years["summer"].isna().sum())
    summer = frame.dropna(subset=["summer"])

    recent_years = summer[
        (summer["year"] >= RECENT_YEARS[0]) & (summer["year"] <= RECENT_YEARS[1])
    ]
    baseline_years = summer[
        (summer["year"] >= BASELINE_YEARS[0]) & (summer["year"] <= BASELINE_YEARS[1])
    ]
    grouped = recent_years.groupby("fips")["summer"]
    summer_mean = grouped.mean().rename("summer_mean_tmax")
    baseline_mean = (
        baseline_years.groupby("fips")["summer"]
        .mean()
        .rename("baseline_summer_mean_tmax")
    )

    # Hot-months proxy: May-Sep months 1995-2024 with monthly mean tmax
    # >= 90 degF. Monthly-mean proxy — NOT a count of days >= 90 degF.
    hot_window = frame[
        (frame["year"] >= RECENT_YEARS[0]) & (frame["year"] <= RECENT_YEARS[1])
    ]
    hot_cols = [f"m{m:02d}" for m in HOT_MONTHS]
    hot_counts = (
        (hot_window[hot_cols] >= HOT_THRESHOLD_F)
        .sum(axis=1)
        .groupby(hot_window["fips"])
        .sum()
    ).rename("hot_months")

    # Trend: OLS slope of annual Jun-Aug mean vs year, 1995-2024, degF/decade.
    # NOTE: pass the filtered (CONUS-only) frame — passing the raw frame
    # would reintroduce AK/HI counties via the concat union below.
    annual = build_summer_annual(frame)
    trends: dict[str, float] = {}
    for fips, group in annual.groupby("fips"):
        years = group["year"].to_numpy(dtype=float)
        values = group["summer_mean_tmax"].to_numpy(dtype=float)
        if len(years) >= 2:
            slope = float(np.polyfit(years, values, 1)[0])
            trends[str(fips)] = slope * 10.0
        else:
            trends[str(fips)] = float("nan")
    trend = pd.Series(trends, name="trend_per_decade")

    # Annual mean max (context): mean of all 12 monthly tmax, 1995-2024.
    month_cols = [f"m{m:02d}" for m in range(1, 13)]
    annual_mean = (
        hot_window.groupby("fips")[month_cols]
        .mean()
        .mean(axis=1)
        .rename("annual_mean_max")
    )

    exposure = (
        pd.concat([summer_mean, baseline_mean, hot_counts, trend, annual_mean], axis=1)
        .rename_axis("fips")
        .reset_index()
    )
    exposure["anomaly"] = (
        exposure["summer_mean_tmax"] - exposure["baseline_summer_mean_tmax"]
    )
    exposure["hot_months"] = exposure["hot_months"].fillna(0).astype(int)
    exposure = exposure[
        [
            "fips",
            "summer_mean_tmax",
            "baseline_summer_mean_tmax",
            "anomaly",
            "hot_months",
            "trend_per_decade",
            "annual_mean_max",
        ]
    ]
    return exposure, excluded


def build_summer_annual(tmax: pd.DataFrame) -> pd.DataFrame:
    """County x year Jun-Aug mean tmax, 1995-2024.

    A county-year is kept only if all three summer months are present;
    ``n_months`` is therefore 3 for every kept row. Scope is CONUS only
    (same filter as build_exposure).
    """
    frame = tmax[~tmax["fips"].str[:2].isin(NON_CONUS_STATE_CODES)].copy()
    frame["summer_mean_tmax"] = _summer_series(frame)
    window = frame[
        (frame["year"] >= RECENT_YEARS[0]) & (frame["year"] <= RECENT_YEARS[1])
    ].dropna(subset=["summer_mean_tmax"])
    annual = (
        window[["fips", "year", "summer_mean_tmax"]]
        .copy()
        .assign(n_months=3)
        .sort_values(["fips", "year"])
        .reset_index(drop=True)
    )
    return annual[["fips", "year", "summer_mean_tmax", "n_months"]]


def build_vulnerability(svi: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Clean the SVI county frame; returns the frame plus the count of rows
    dropped for a null overall vulnerability rank (RPL_THEMES)."""
    rename = {
        "FIPS": "fips",
        "COUNTY": "county",
        "ST_ABBR": "state",
        "RPL_THEMES": "rpl_themes",
        "RPL_THEME1": "rpl_theme1",
        "RPL_THEME2": "rpl_theme2",
        "RPL_THEME3": "rpl_theme3",
        "RPL_THEME4": "rpl_theme4",
        "EP_AGE65": "ep_age65",
        "EP_POV150": "ep_pov150",
        "EP_DISABL": "ep_disabl",
        "EP_NOVEH": "ep_noveh",
        "EP_MOBILE": "ep_mobile",
        "EP_CROWD": "ep_crowd",
        "EP_MINRTY": "ep_minrty",
        "EP_AGE17": "ep_age17",
    }
    frame = svi.rename(columns=rename)
    kept = frame.dropna(subset=["rpl_themes"]).copy()
    dropped = int(len(frame) - len(kept))
    cols = [
        "fips",
        "county",
        "state",
        "rpl_themes",
        "rpl_theme1",
        "rpl_theme2",
        "rpl_theme3",
        "rpl_theme4",
        "ep_age65",
        "ep_pov150",
        "ep_disabl",
        "ep_noveh",
        "ep_mobile",
        "ep_crowd",
        "ep_minrty",
        "ep_age17",
    ]
    return kept[cols].reset_index(drop=True), dropped


def compute_exposure_score(
    joined: pd.DataFrame,
) -> tuple[pd.DataFrame, dict[str, dict[str, float]]]:
    """Min-max normalise the four exposure components (0-1) across the
    joined sample and average them with equal weights (0.25 each).

    Returns the frame with ``exposure_score`` plus the per-component
    min/max actually used, for the fetch record.
    """
    frame = joined.copy()
    norm_min_max: dict[str, dict[str, float]] = {}
    normalised: dict[str, pd.Series] = {}
    for component in EXPOSURE_COMPONENTS:
        values = frame[component].astype(float)
        lo = float(values.min())
        hi = float(values.max())
        norm_min_max[component] = {"min": lo, "max": hi}
        if hi == lo:
            normalised[component] = pd.Series(0.0, index=frame.index)
        else:
            normalised[component] = (values - lo) / (hi - lo)
    frame["exposure_score"] = (
        sum(normalised[component] for component in EXPOSURE_COMPONENTS)
        / len(EXPOSURE_COMPONENTS)
    ).round(4)
    return frame, norm_min_max


def compute_hri(
    joined: pd.DataFrame,
) -> tuple[pd.DataFrame, dict[str, float]]:
    """HRI = 0.5 * Exposure Score + 0.5 * RPL_THEMES; tiers are HRI
    quintiles across the joined sample. Returns the frame plus the
    quintile cut points (p20/p40/p60/p80)."""
    frame = joined.copy()
    frame["hri"] = (
        EXPOSURE_WEIGHT * frame["exposure_score"]
        + VULNERABILITY_WEIGHT * frame["rpl_themes"]
    ).round(4)
    cuts = np.nanquantile(frame["hri"].to_numpy(dtype=float), [0.2, 0.4, 0.6, 0.8])
    cut_points = {
        "p20": round(float(cuts[0]), 4),
        "p40": round(float(cuts[1]), 4),
        "p60": round(float(cuts[2]), 4),
        "p80": round(float(cuts[3]), 4),
    }

    def tier_for(value: float) -> str:
        if value >= cut_points["p80"]:
            return "Very high"
        if value >= cut_points["p60"]:
            return "High"
        if value >= cut_points["p40"]:
            return "Moderate"
        if value >= cut_points["p20"]:
            return "Low"
        return "Very low"

    frame["tier"] = frame["hri"].apply(tier_for)
    return frame, cut_points


def build_top20(risk: pd.DataFrame) -> pd.DataFrame:
    """The 20 highest-HRI counties, with index and both components shown."""
    top = risk.sort_values(["hri", "fips"], ascending=[False, True]).head(20)
    return top[
        [
            "fips",
            "county",
            "state",
            "hri",
            "exposure_score",
            "rpl_themes",
            "summer_mean_tmax",
            "tier",
        ]
    ].reset_index(drop=True)


def build_state_summary(risk: pd.DataFrame) -> pd.DataFrame:
    """One row per state: county count, mean HRI / exposure / vulnerability,
    the highest-HRI county, and the share of counties in each tier."""
    rows: list[dict[str, Any]] = []
    for state, group in risk.groupby("state"):
        tier_counts = group["tier"].value_counts()
        n = len(group)
        top_row = group.sort_values(["hri", "fips"], ascending=[False, True]).iloc[0]
        rows.append(
            {
                "state": state,
                "n_counties": n,
                "mean_hri": float(group["hri"].mean()),
                "mean_exposure_score": float(group["exposure_score"].mean()),
                "mean_rpl_themes": float(group["rpl_themes"].mean()),
                "max_hri": float(top_row["hri"]),
                "max_hri_county": str(top_row["county"]),
                "pct_very_high": float(tier_counts.get("Very high", 0) / n * 100.0),
                "pct_high": float(tier_counts.get("High", 0) / n * 100.0),
                "pct_moderate": float(tier_counts.get("Moderate", 0) / n * 100.0),
                "pct_low": float(tier_counts.get("Low", 0) / n * 100.0),
                "pct_very_low": float(tier_counts.get("Very low", 0) / n * 100.0),
            }
        )
    summary = pd.DataFrame(rows).sort_values(
        ["mean_hri", "state"], ascending=[False, True]
    )
    return summary.reset_index(drop=True)


def _polygon_centroid(coords: list[list[float]]) -> tuple[float, float]:
    """Centroid of a polygon exterior ring, as the plain mean of its
    vertices (good enough for a scatter fallback / map labels)."""
    lons = [point[0] for point in coords]
    lats = [point[1] for point in coords]
    return float(np.mean(lons)), float(np.mean(lats))


def build_county_centroids(geojson: dict[str, Any]) -> pd.DataFrame:
    """FIPS, lon, lat — polygon centroids computed from the county GeoJSON."""
    rows: list[dict[str, Any]] = []
    for feature in geojson.get("features", []):
        fips = str(feature.get("id", "")).strip().zfill(5)
        geometry = feature.get("geometry") or {}
        geom_type = geometry.get("type")
        coordinates = geometry.get("coordinates") or []
        points: list[list[float]] = []
        if geom_type == "Polygon":
            for ring in coordinates:
                points.extend(ring)
        elif geom_type == "MultiPolygon":
            for polygon in coordinates:
                for ring in polygon:
                    points.extend(ring)
        if not points:
            continue
        lon, lat = _polygon_centroid(points)
        rows.append({"fips": fips, "lon": lon, "lat": lat})
    centroids = pd.DataFrame(rows).sort_values("fips").reset_index(drop=True)
    return centroids


def generate_synthetic(seed: int = SYNTHETIC_SEED) -> pd.DataFrame:
    """Labelled synthetic fallback (seed 42, 100 counties).

    FIPS 99001-99100 (state code 99 — no real county uses it), state XX,
    lat/lon uniform over the CONUS bbox. Ranges follow the research brief.
    """
    rng = np.random.default_rng(seed)
    n = SYNTHETIC_N
    summer = rng.uniform(75.0, 105.0, n)
    anomaly = rng.uniform(-1.0, 4.0, n)
    frame = pd.DataFrame(
        {
            "fips": [f"99{i:03d}" for i in range(1, n + 1)],
            "county": [f"Synthetic County {i}" for i in range(1, n + 1)],
            "state": ["XX"] * n,
            "summer_mean_tmax": summer,
            "baseline_summer_mean_tmax": summer - anomaly,
            "anomaly": anomaly,
            "hot_months": rng.integers(0, 31, n),
            "trend_per_decade": rng.uniform(-0.5, 1.5, n),
            "annual_mean_max": summer - rng.uniform(5.0, 15.0, n),
            "rpl_themes": rng.uniform(0.0, 1.0, n),
            "rpl_theme1": rng.uniform(0.0, 1.0, n),
            "rpl_theme2": rng.uniform(0.0, 1.0, n),
            "rpl_theme3": rng.uniform(0.0, 1.0, n),
            "rpl_theme4": rng.uniform(0.0, 1.0, n),
            "ep_age65": rng.uniform(5.0, 30.0, n),
            "ep_pov150": rng.uniform(5.0, 40.0, n),
            "ep_disabl": rng.uniform(5.0, 20.0, n),
            "ep_noveh": rng.uniform(0.0, 15.0, n),
            "ep_mobile": rng.uniform(0.0, 20.0, n),
            "ep_crowd": rng.uniform(0.0, 10.0, n),
            "ep_minrty": rng.uniform(0.0, 90.0, n),
            "ep_age17": rng.uniform(15.0, 30.0, n),
            "lon": rng.uniform(-125.0, -67.0, n),
            "lat": rng.uniform(25.0, 49.0, n),
        }
    )
    return frame


def generate_synthetic_annual(
    synthetic: pd.DataFrame, seed: int = SYNTHETIC_SEED
) -> pd.DataFrame:
    """Synthetic county x year summer series consistent with the synthetic
    exposure frame (recent mean + trend + noise)."""
    rng = np.random.default_rng(seed + 1)
    rows: list[dict[str, Any]] = []
    for _, row in synthetic.iterrows():
        slope_per_year = float(row["trend_per_decade"]) / 10.0
        mid_year = (RECENT_YEARS[0] + RECENT_YEARS[1]) / 2.0
        for year in range(RECENT_YEARS[0], RECENT_YEARS[1] + 1):
            value = (
                float(row["summer_mean_tmax"])
                + slope_per_year * (year - mid_year)
                + float(rng.normal(0.0, 1.5))
            )
            rows.append(
                {
                    "fips": str(row["fips"]),
                    "year": year,
                    "summer_mean_tmax": value,
                    "n_months": 3,
                }
            )
    return pd.DataFrame(rows)


def write_data_source(path: Path, record: dict[str, Any]) -> None:
    """Write the fetch record as indented JSON."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")


# ---------------------------------------------------------------------------
# CSV writing (single writer — live and offline runs share it, so an offline
# rebuild reproduces the committed files byte-identically where the inputs
# are already rounded, and tolerance-identically for recomputed floats).
# ---------------------------------------------------------------------------

HEAT_EXPOSURE_DP: dict[str, int] = {
    "summer_mean_tmax": 2,
    "baseline_summer_mean_tmax": 2,
    "anomaly": 2,
    "trend_per_decade": 2,
    "annual_mean_max": 2,
}
VULNERABILITY_DP: dict[str, int] = {
    "rpl_themes": 4,
    "rpl_theme1": 4,
    "rpl_theme2": 4,
    "rpl_theme3": 4,
    "rpl_theme4": 4,
    "ep_age65": 2,
    "ep_pov150": 2,
    "ep_disabl": 2,
    "ep_noveh": 2,
    "ep_mobile": 2,
    "ep_crowd": 2,
    "ep_minrty": 2,
    "ep_age17": 2,
}
COUNTY_RISK_DP: dict[str, int] = {
    **HEAT_EXPOSURE_DP,
    **VULNERABILITY_DP,
    "exposure_score": 4,
    "hri": 4,
}
SUMMER_ANNUAL_DP: dict[str, int] = {"summer_mean_tmax": 2}
TOP20_DP: dict[str, int] = {
    "hri": 4,
    "exposure_score": 4,
    "rpl_themes": 4,
    "summer_mean_tmax": 2,
}
STATE_SUMMARY_DP: dict[str, int] = {
    "mean_hri": 4,
    "mean_exposure_score": 4,
    "mean_rpl_themes": 4,
    "max_hri": 4,
    "pct_very_high": 2,
    "pct_high": 2,
    "pct_moderate": 2,
    "pct_low": 2,
    "pct_very_low": 2,
}
CENTROIDS_DP: dict[str, int] = {"lon": 4, "lat": 4}

NON_CONUS_STATE_CODES: set[str] = {"02", "15", "60", "66", "69", "72", "78"}

ATTRIBUTION_HEAT: str = (
    "NOAA National Centers for Environmental Information (NCEI), " "nClimDiv v1.0.0"
)
ATTRIBUTION_SVI: str = (
    "Centers for Disease Control and Prevention / Agency for Toxic "
    "Substances and Disease Registry / Geospatial Research, Analysis, "
    "and Services Program. CDC/ATSDR Social Vulnerability Index 2022 "
    "Database U.S."
)


def _write_csv(df: pd.DataFrame, path: Path, dp: dict[str, int]) -> None:
    """Round float columns to their committed precision and write CSV."""
    out = df.copy()
    for col, places in dp.items():
        if col in out.columns:
            out[col] = out[col].astype(float).round(places)
    path.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(path, index=False)


def join_and_index(
    exposure: pd.DataFrame, vulnerability: pd.DataFrame
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Inner-join exposure + vulnerability on FIPS and compute the index.

    Returns the master risk frame plus join statistics (matched, dropped
    non-CONUS with states, unmatched both ways). County/state names come
    from the SVI frame (the authoritative names).
    """
    exposure_clean = exposure.drop(columns=["county", "state"], errors="ignore")
    joined = exposure_clean.merge(vulnerability, on="fips", how="inner")
    heat_fips = set(exposure["fips"])
    svi_fips = set(vulnerability["fips"])
    matched = len(joined)
    # Complete cases only: a county needs all four exposure components
    # and an SVI rank to be scored. Incomplete counties are reported,
    # never silently scored with a NaN.
    needed = EXPOSURE_COMPONENTS + ["rpl_themes"]
    incomplete = joined[joined[needed].isna().any(axis=1)]
    incomplete_fips = sorted(incomplete["fips"].tolist())
    joined = joined.drop(index=incomplete.index).reset_index(drop=True)
    unmatched_heat = sorted(heat_fips - svi_fips)
    dropped = vulnerability[~vulnerability["fips"].isin(heat_fips)]
    dropped_non_conus = dropped[dropped["fips"].str[:2].isin(NON_CONUS_STATE_CODES)]
    unmatched_svi = sorted(set(dropped["fips"]) - set(dropped_non_conus["fips"]))
    stats: dict[str, Any] = {
        "counties_joined": len(joined),
        "counties_matched_before_completeness_filter": matched,
        "incomplete_cases_dropped": incomplete_fips,
        "dropped_non_conus": {
            "count": len(dropped_non_conus),
            "states": sorted(dropped_non_conus["state"].unique().tolist()),
        },
        "unmatched_heat": unmatched_heat,
        "unmatched_svi": unmatched_svi,
    }
    # Score from the PUBLISHED precision: exposure components are rounded
    # to their committed 2 dp and RPL_THEMES to 4 dp before scoring, so the
    # published index is exactly reproducible from the published CSVs
    # (live run and offline rebuild then agree byte-for-byte).
    for component in EXPOSURE_COMPONENTS:
        if component == "hot_months":
            continue  # integer count — do not cast to float
        joined[component] = joined[component].astype(float).round(2)
    joined["rpl_themes"] = joined["rpl_themes"].astype(float).round(4)
    risk, norm_min_max = compute_exposure_score(joined)
    risk, cut_points = compute_hri(risk)
    stats["normalisation_min_max"] = norm_min_max
    stats["hri_quintile_cut_points"] = cut_points
    return risk, stats


def write_processed(
    exposure: pd.DataFrame,
    vulnerability: pd.DataFrame,
    annual: pd.DataFrame,
    risk: pd.DataFrame,
    top20: pd.DataFrame,
    state_summary: pd.DataFrame,
    centroids: pd.DataFrame,
) -> None:
    """Write all seven committed processed CSVs."""
    _write_csv(exposure, PROCESSED_DIR / "heat_exposure.csv", HEAT_EXPOSURE_DP)
    _write_csv(vulnerability, PROCESSED_DIR / "vulnerability.csv", VULNERABILITY_DP)
    risk_cols = [
        "fips",
        "county",
        "state",
        "summer_mean_tmax",
        "baseline_summer_mean_tmax",
        "anomaly",
        "hot_months",
        "trend_per_decade",
        "annual_mean_max",
        "rpl_themes",
        "rpl_theme1",
        "rpl_theme2",
        "rpl_theme3",
        "rpl_theme4",
        "ep_age65",
        "ep_pov150",
        "ep_disabl",
        "ep_noveh",
        "ep_mobile",
        "ep_crowd",
        "ep_minrty",
        "ep_age17",
        "exposure_score",
        "hri",
        "tier",
    ]
    _write_csv(risk[risk_cols], PROCESSED_DIR / "county_risk.csv", COUNTY_RISK_DP)
    _write_csv(annual, PROCESSED_DIR / "summer_tmax_annual.csv", SUMMER_ANNUAL_DP)
    _write_csv(top20, PROCESSED_DIR / "top20_priority.csv", TOP20_DP)
    _write_csv(state_summary, PROCESSED_DIR / "state_summary.csv", STATE_SUMMARY_DP)
    _write_csv(centroids, PROCESSED_DIR / "county_centroids.csv", CENTROIDS_DP)


def _fetch_record_base(mode: str, duration_s: float) -> dict[str, Any]:
    """Common data_source.json fields (fetch mode, requests, duration)."""
    total_attempts = len(REQUEST_LOG)
    failed = sum(1 for entry in REQUEST_LOG if entry.get("status") != 200)
    return {
        "fetch": {
            "mode": mode,
            "requests": total_attempts,
            "failed_attempts": failed,
            "duration_seconds": round(duration_s, 1),
        },
        "attribution": {
            "heat": ATTRIBUTION_HEAT,
            "vulnerability": ATTRIBUTION_SVI,
        },
    }


def run_live() -> dict[str, Any]:
    """Live build: NOAA + SVI + GeoJSON, join, index, persist. Returns the
    fetch record (without the attribution/fetch blocks, added by main)."""
    procdate = read_procdate()
    tmax_url = f"{BASE_URL}/climdiv-tmaxcy-v1.0.0-{procdate}"
    tmpc_url = f"{BASE_URL}/climdiv-tmpccy-v1.0.0-{procdate}"
    tmax_path = RAW_DIR / f"climdiv-tmaxcy-v1.0.0-{procdate}"
    tmpc_path = RAW_DIR / f"climdiv-tmpccy-v1.0.0-{procdate}"
    download_file(tmax_url, tmax_path)
    download_file(tmpc_url, tmpc_path)
    tmax = parse_nclimdiv(tmax_path, element="27")
    tmpc = parse_nclimdiv(tmpc_path, element="02")
    # nClimDiv also ships Hawaii (FIPS 15) and Alaska (FIPS 02); the
    # analysis scope is CONUS only, so those counties never enter the join.
    heat_non_conus = sorted(
        set(tmax.loc[tmax["fips"].str[:2].isin(NON_CONUS_STATE_CODES), "fips"])
    )

    svi = fetch_svi()
    vulnerability, svi_dropped = build_vulnerability(svi)

    geometry = "county-geojson"
    try:
        geojson = fetch_geojson(RAW_DIR / "geojson-counties-fips.json")
        centroids = build_county_centroids(geojson)
    except (requests.RequestException, ValueError, OSError) as exc:
        print(
            f"WARNING: GeoJSON fetch failed ({exc}); chart 01 will use the "
            "state tile-grid cartogram fallback."
        )
        geometry = "state-tiles"
        centroids = pd.DataFrame(columns=["fips", "lon", "lat"])

    exposure, excluded = build_exposure(tmax)
    annual = build_summer_annual(tmax)
    # County/state names for heat_exposure.csv come from SVI.
    names = vulnerability[["fips", "county", "state"]]
    exposure_named = exposure.merge(names, on="fips", how="left")
    exposure_named["county"] = exposure_named["county"].fillna("")
    exposure_named["state"] = exposure_named["state"].fillna("")
    exposure_named = exposure_named[
        [
            "fips",
            "county",
            "state",
            "summer_mean_tmax",
            "baseline_summer_mean_tmax",
            "anomaly",
            "hot_months",
            "trend_per_decade",
            "annual_mean_max",
        ]
    ]

    risk, stats = join_and_index(exposure, vulnerability)
    top20 = build_top20(risk)
    state_summary = build_state_summary(risk)
    write_processed(
        exposure_named, vulnerability, annual, risk, top20, state_summary, centroids
    )

    record: dict[str, Any] = {
        "source": "NOAA nClimDiv + CDC/ATSDR SVI 2022",
        "procdate": procdate,
        "tmax_url": tmax_url,
        "tmpc_url": tmpc_url,
        "svi_url": SVI_URL,
        "geojson_url": GEOJSON_URL,
        "access_date": date.today().isoformat(),
        "window_recent": f"{RECENT_YEARS[0]}–{RECENT_YEARS[1]}",
        "window_baseline": f"{BASELINE_YEARS[0]}–{BASELINE_YEARS[1]}",
        "rows_parsed_tmax": len(tmax),
        "rows_parsed_tmpc": len(tmpc),
        "counties_heat": int(exposure["fips"].nunique()),
        "heat_non_conus_counties": {
            "count": len(heat_non_conus),
            "states": ["AK", "HI"],
            "fips": heat_non_conus,
        },
        "rows_fetched_svi": len(svi),
        "counties_joined": stats["counties_joined"],
        "counties_matched_before_completeness_filter": stats[
            "counties_matched_before_completeness_filter"
        ],
        "incomplete_cases_dropped": stats["incomplete_cases_dropped"],
        "dropped_non_conus": stats["dropped_non_conus"],
        "unmatched_heat": stats["unmatched_heat"],
        "unmatched_svi": stats["unmatched_svi"],
        "svi_rows_dropped_null_rpl": svi_dropped,
        "excluded_summer_county_years": excluded,
        "normalisation_min_max": stats["normalisation_min_max"],
        "hri_quintile_cut_points": stats["hri_quintile_cut_points"],
        "hot_months_max_observed": int(exposure["hot_months"].max()),
        "geometry": geometry,
        "synthetic": False,
        "seed": None,
    }
    print(
        f"live build: {record['counties_heat']} heat counties, "
        f"{record['rows_fetched_svi']} SVI rows, "
        f"{record['counties_joined']} joined, "
        f"{record['dropped_non_conus']['count']} non-CONUS SVI dropped, "
        f"{len(heat_non_conus)} non-CONUS heat counties excluded, "
        f"{len(record['incomplete_cases_dropped'])} incomplete cases dropped, "
        f"{len(record['unmatched_heat'])} unmatched heat, "
        f"{len(record['unmatched_svi'])} unmatched SVI"
    )
    return record


def run_synthetic(reason: str = "") -> dict[str, Any]:
    """Labelled synthetic build (seed 42, 100 counties). Never overwrites
    a live raw file; synthetic output goes to data/raw/*_synthetic.csv."""
    print(f"synthetic fallback engaged ({reason}); seed {SYNTHETIC_SEED}")
    synthetic = generate_synthetic(SYNTHETIC_SEED)
    annual = generate_synthetic_annual(synthetic, SYNTHETIC_SEED)
    exposure_cols = [
        "fips",
        "county",
        "state",
        "summer_mean_tmax",
        "baseline_summer_mean_tmax",
        "anomaly",
        "hot_months",
        "trend_per_decade",
        "annual_mean_max",
    ]
    exposure = synthetic[exposure_cols]
    vuln_cols = [
        "fips",
        "county",
        "state",
        "rpl_themes",
        "rpl_theme1",
        "rpl_theme2",
        "rpl_theme3",
        "rpl_theme4",
        "ep_age65",
        "ep_pov150",
        "ep_disabl",
        "ep_noveh",
        "ep_mobile",
        "ep_crowd",
        "ep_minrty",
        "ep_age17",
    ]
    vulnerability = synthetic[vuln_cols]
    risk, stats = join_and_index(exposure, vulnerability)
    top20 = build_top20(risk)
    state_summary = build_state_summary(risk)
    centroids = synthetic[["fips", "lon", "lat"]].sort_values("fips")
    write_processed(
        exposure, vulnerability, annual, risk, top20, state_summary, centroids
    )
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    _write_csv(risk, RAW_DIR / "county_risk_synthetic.csv", COUNTY_RISK_DP)
    _write_csv(annual, RAW_DIR / "summer_tmax_annual_synthetic.csv", SUMMER_ANNUAL_DP)
    record: dict[str, Any] = {
        "source": "SYNTHETIC fallback (seed 42) — live NOAA/CDC feeds unavailable",
        "procdate": None,
        "tmax_url": None,
        "tmpc_url": None,
        "svi_url": SVI_URL,
        "geojson_url": GEOJSON_URL,
        "access_date": date.today().isoformat(),
        "window_recent": f"{RECENT_YEARS[0]}–{RECENT_YEARS[1]}",
        "window_baseline": f"{BASELINE_YEARS[0]}–{BASELINE_YEARS[1]}",
        "rows_parsed_tmax": 0,
        "rows_parsed_tmpc": 0,
        "counties_heat": SYNTHETIC_N,
        "heat_non_conus_counties": {"count": 0, "states": [], "fips": []},
        "rows_fetched_svi": SYNTHETIC_N,
        "counties_joined": stats["counties_joined"],
        "counties_matched_before_completeness_filter": stats[
            "counties_matched_before_completeness_filter"
        ],
        "incomplete_cases_dropped": stats["incomplete_cases_dropped"],
        "dropped_non_conus": {"count": 0, "states": []},
        "unmatched_heat": [],
        "unmatched_svi": [],
        "svi_rows_dropped_null_rpl": 0,
        "excluded_summer_county_years": 0,
        "normalisation_min_max": stats["normalisation_min_max"],
        "hri_quintile_cut_points": stats["hri_quintile_cut_points"],
        "hot_months_max_observed": int(exposure["hot_months"].max()),
        "geometry": "synthetic-points",
        "synthetic": True,
        "seed": SYNTHETIC_SEED,
        "synthetic_reason": reason,
    }
    print(
        f"synthetic build: {SYNTHETIC_N} counties, "
        f"{stats['counties_joined']} joined"
    )
    return record


def run_offline() -> None:
    """Rebuild all processed files from the committed processed CSVs.

    No network, no re-parse of the raw fixed-width files, and no rewrite
    of data_source.json (a rebuild is not a fetch). The 1961-1990 baseline
    is read from heat_exposure.csv, not re-derived.
    """
    exposure = pd.read_csv(PROCESSED_DIR / "heat_exposure.csv", dtype={"fips": str})
    vulnerability = pd.read_csv(
        PROCESSED_DIR / "vulnerability.csv", dtype={"fips": str}
    )
    annual = pd.read_csv(PROCESSED_DIR / "summer_tmax_annual.csv", dtype={"fips": str})
    risk, stats = join_and_index(exposure, vulnerability)
    top20 = build_top20(risk)
    state_summary = build_state_summary(risk)

    geojson_path = RAW_DIR / "geojson-counties-fips.json"
    if geojson_path.exists():
        geojson = json.loads(geojson_path.read_text(encoding="utf-8"))
        centroids = build_county_centroids(geojson)
    else:
        centroids = pd.read_csv(
            PROCESSED_DIR / "county_centroids.csv", dtype={"fips": str}
        )

    # Trend check: recompute the trend from the committed annual series
    # and compare with the stored trend (rounded inputs, so tolerance).
    annual_check = annual.copy()
    trends: dict[str, float] = {}
    for fips, group in annual_check.groupby("fips"):
        years = group["year"].to_numpy(dtype=float)
        values = group["summer_mean_tmax"].to_numpy(dtype=float)
        trends[str(fips)] = (
            float(np.polyfit(years, values, 1)[0]) * 10.0
            if len(years) >= 2
            else float("nan")
        )
    stored = exposure.set_index("fips")["trend_per_decade"]
    diffs = [
        abs(trends[fips] - float(stored.loc[fips]))
        for fips in stored.index
        if fips in trends and pd.notna(stored.loc[fips])
    ]
    max_diff = max(diffs) if diffs else 0.0
    print(
        f"offline trend check: max |recomputed - stored| = {max_diff:.4f} degF/decade"
    )

    write_processed(
        exposure, vulnerability, annual, risk, top20, state_summary, centroids
    )
    print(
        f"offline rebuild: {stats['counties_joined']} counties joined, "
        f"{len(risk)} rows in county_risk.csv"
    )


def main(argv: list[str] | None = None) -> int:
    """CLI entry point. Returns a process exit code."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--offline",
        "--use-cache",
        dest="offline",
        action="store_true",
        help="rebuild from committed data/processed/*.csv (no network)",
    )
    parser.add_argument(
        "--synthetic",
        action="store_true",
        help="force the labelled synthetic fallback (seed 42)",
    )
    args = parser.parse_args(argv)
    started = time.time()

    if args.offline:
        run_offline()
        return 0

    if args.synthetic:
        mode = "synthetic"
        record = run_synthetic("forced with --synthetic")
    else:
        try:
            mode = "live"
            record = run_live()
        except (requests.RequestException, ValueError, OSError) as exc:
            print(f"WARNING: live fetch failed ({exc}); engaging synthetic fallback.")
            mode = "synthetic"
            record = run_synthetic(str(exc))
    record.update(_fetch_record_base(mode, time.time() - started))
    write_data_source(DATA_DIR / "data_source.json", record)
    print(f"wrote data/data_source.json (synthetic={record['synthetic']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
