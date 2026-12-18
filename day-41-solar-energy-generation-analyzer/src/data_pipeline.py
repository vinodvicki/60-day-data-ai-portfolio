"""Day 41 pipeline: SMARD measured PV feed-in + Open-Meteo ERA5 weather.

Live mode fetches, once, SMARD filter 4068 hourly PV generation for
Germany (2023 warm-up year for the capacity-factor proxy, analysis from
2024-01-01) and hourly ERA5 weather for five cities from the
Open-Meteo archive (always ``timezone=UTC``; Europe/Berlin calendar
aggregation happens here, because the API's fixed +01:00 "Berlin" offset
shifts summer days by one hour). It writes slim committed raw CSVs,
the raw hourly weather JSON cache (gitignored, >1 MB per city), every
processed CSV, and ``data/data_source.json`` provenance.

``--offline`` / ``--use-cache`` rebuilds every processed CSV from the
committed raw CSVs with no network, byte-identically, and never touches
``data_source.json``. A labelled synthetic fallback (seed 42) exists
only for the case where the live fetch fails and no committed raw data
exists; it never overwrites real data.

Measured vs modelled, never conflated: SMARD is measured grid feed-in
(excludes behind-the-meter self-consumption); ERA5 weather and the
city yields derived from it (radiation x assumed PR 0.80) are modelled.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import requests

try:
    from src.solar_model import (
        OLS_FEATURES,
        PR_SENSITIVITY,
        RIDGE_ALPHA,
        RIDGE_FEATURES,
        SEASONAL_LAG,
        add_model_features,
        capacity_factor_proxy,
        chronological_split,
        design_matrix,
        fit_ols,
        fit_ridge,
        pearson_r,
        pick_winner,
        realised_yield_by_year,
        regression_metrics,
        seasonal_naive,
    )
except ImportError:  # direct script run from inside src/
    from solar_model import (  # type: ignore[no-redef]
        OLS_FEATURES,
        PR_SENSITIVITY,
        RIDGE_ALPHA,
        RIDGE_FEATURES,
        SEASONAL_LAG,
        add_model_features,
        capacity_factor_proxy,
        chronological_split,
        design_matrix,
        fit_ols,
        fit_ridge,
        pearson_r,
        pick_winner,
        realised_yield_by_year,
        regression_metrics,
        seasonal_naive,
    )

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
SOURCE_PATH = ROOT / "data" / "data_source.json"
BERLIN = ZoneInfo("Europe/Berlin")
WARMUP_START = date(2023, 1, 1)
ANALYSIS_START = date(2024, 1, 1)
SMARD_INDEX_URL = "https://www.smard.de/app/chart_data/4068/DE/index_hour.json"
SMARD_BLOCK_URL = "https://www.smard.de/app/chart_data/4068/DE/4068_DE_hour_{ts}.json"
SMARD_DAY_INDEX_URL = "https://www.smard.de/app/chart_data/4068/DE/index_day.json"
SMARD_DAY_BLOCK_URL = (
    "https://www.smard.de/app/chart_data/4068/DE/4068_DE_day_{ts}.json"
)
OPENMETEO_URL = (
    "https://archive-api.open-meteo.com/v1/archive?latitude={lat}"
    "&longitude={lon}&start_date={start}&end_date={end}"
    "&hourly=shortwave_radiation,cloud_cover,temperature_2m&timezone=UTC"
)
CITIES: dict[str, tuple[float, float]] = {
    "Hamburg": (53.551, 9.993),
    "Berlin": (52.520, 13.405),
    "Cologne": (50.938, 6.960),
    "Frankfurt": (50.110, 8.682),
    "Munich": (48.137, 11.575),
}
HEADERS = {"User-Agent": "60-day-data-ai-portfolio Day41 (educational, one fetch)"}
PROCESSED_FILES = (
    "daily_solar.csv",
    "city_daily_yield.csv",
    "monthly_yield_by_city.csv",
    "annual_realised_yield.csv",
    "hourly_profile.csv",
    "correlations.csv",
    "regression_coefficients.csv",
    "holdout_metrics.csv",
    "holdout_predictions.csv",
)


class FetchError(RuntimeError):
    """Network fetch failure (the only synthetic-fallback trigger)."""


# ------------------------------------------------------------------ fetch
def _get_json(url: str, attempts: int = 5) -> Any:
    """GET JSON with retry/backoff; one stalled block must not kill us."""
    last_error: Exception | None = None
    for attempt in range(attempts):
        try:
            response = requests.get(url, headers=HEADERS, timeout=30)
            response.raise_for_status()
            return response.json()
        except requests.RequestException as error:  # retry transient failures
            last_error = error
            if attempt < attempts - 1:
                time.sleep(2.0**attempt)
    raise FetchError(f"GET failed after {attempts} attempts: {url}") from last_error


def parse_smard_series(payload: dict[str, Any]) -> list[tuple[int, float]]:
    """Parse a SMARD block payload, dropping future null hours."""
    return [
        (int(ms), float(value)) for ms, value in payload["series"] if value is not None
    ]


def fetch_smard_hourly(end_day: date) -> pd.DataFrame:
    """Fetch SMARD 4068 hourly PV feed-in, warm-up start to end_day."""
    blocks = _get_json(SMARD_INDEX_URL)["timestamps"]
    start_ms = int(
        datetime(
            WARMUP_START.year, WARMUP_START.month, WARMUP_START.day, tzinfo=BERLIN
        ).timestamp()
        * 1000
    )
    end_ms = int(
        datetime(end_day.year, end_day.month, end_day.day, tzinfo=BERLIN).timestamp()
        * 1000
    )
    week_ms = 7 * 24 * 3600 * 1000
    wanted = [int(b) for b in blocks if start_ms - week_ms < b <= end_ms]

    def fetch_block(ts: int) -> list[tuple[int, float]]:
        rows = parse_smard_series(_get_json(SMARD_BLOCK_URL.format(ts=ts)))
        return [(ms, v) for ms, v in rows if start_ms <= ms <= end_ms + 23 * 3600_000]

    rows: list[tuple[int, float]] = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        for block_rows in pool.map(fetch_block, wanted):
            rows.extend(block_rows)
    frame = pd.DataFrame(rows, columns=["epoch_ms", "generation_mwh"])
    frame = frame.drop_duplicates("epoch_ms").sort_values("epoch_ms")
    frame["timestamp_utc"] = pd.to_datetime(frame["epoch_ms"], unit="ms", utc=True)
    return frame[["timestamp_utc", "generation_mwh"]].reset_index(drop=True)


def parse_openmeteo_hourly(city: str, payload: dict[str, Any]) -> pd.DataFrame:
    """Parse one Open-Meteo archive payload into an hourly frame (UTC)."""
    hourly = payload["hourly"]
    frame = pd.DataFrame(
        {
            "timestamp_utc": pd.to_datetime(hourly["time"], utc=True),
            "city": city,
            "shortwave_radiation_w_m2": hourly["shortwave_radiation"],
            "cloud_cover_pct": hourly["cloud_cover"],
            "temperature_2m_c": hourly["temperature_2m"],
        }
    )
    return frame


def fetch_openmeteo(end_day: date) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Fetch hourly ERA5 weather for the five cities; cache raw JSON."""
    frames: list[pd.DataFrame] = []
    provenance: dict[str, Any] = {}
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    for city, (lat, lon) in CITIES.items():
        # Start one UTC day early: Berlin 2024-01-01 begins 2023-12-31
        # 23:00 UTC, so a 2024-01-01 UTC start would leave that Berlin
        # day one hour short. Aggregation trims back to the window.
        url = OPENMETEO_URL.format(
            lat=lat,
            lon=lon,
            start=(ANALYSIS_START - timedelta(days=1)).isoformat(),
            end=end_day.isoformat(),
        )
        payload: dict[str, Any] | None = None
        last_error: Exception | None = None
        for attempt in range(5):
            try:
                response = requests.get(url, headers=HEADERS, timeout=60)
                response.raise_for_status()
                cache_path = RAW_DIR / f"openmeteo_hourly_{city.lower()}.json"
                cache_path.write_bytes(response.content)
                payload = response.json()
                digest = hashlib.sha256(response.content).hexdigest()
                break
            except requests.RequestException as error:
                last_error = error
                if attempt < 4:
                    time.sleep(2.0**attempt)
        if payload is None:
            raise FetchError(f"Open-Meteo fetch failed for {city}") from last_error
        frames.append(parse_openmeteo_hourly(city, payload))
        provenance[city] = {
            "requested_latitude": lat,
            "requested_longitude": lon,
            "snapped_latitude": payload.get("latitude"),
            "snapped_longitude": payload.get("longitude"),
            "elevation_m": payload.get("elevation"),
            "url": url,
            "raw_cache_file": f"data/raw/openmeteo_hourly_{city.lower()}.json",
            "raw_cache_sha256": digest,
            "hourly_rows_returned": len(frames[-1]),
        }
        time.sleep(0.5)  # polite pacing; five calls is trivial vs limits
    return pd.concat(frames, ignore_index=True), provenance


def smard_day_crosscheck(daily: pd.DataFrame) -> list[dict[str, Any]]:
    """Compare 3 daily totals against SMARD day-resolution yearly blocks."""
    blocks = [int(b) for b in _get_json(SMARD_DAY_INDEX_URL)["timestamps"]]
    checks: list[dict[str, Any]] = []
    daily_indexed = daily.set_index("date")["generation_mwh"]
    for check_day in (date(2024, 6, 15), date(2025, 6, 15), date(2026, 6, 15)):
        if pd.Timestamp(check_day) not in daily_indexed.index:
            continue
        day_ms = int(
            datetime(
                check_day.year, check_day.month, check_day.day, tzinfo=BERLIN
            ).timestamp()
            * 1000
        )
        block = max(b for b in blocks if b <= day_ms)
        series = dict(
            parse_smard_series(_get_json(SMARD_DAY_BLOCK_URL.format(ts=block)))
        )
        reference = series.get(day_ms)
        ours = float(daily_indexed.loc[pd.Timestamp(check_day)])
        checks.append(
            {
                "date": check_day.isoformat(),
                "hourly_aggregate_mwh": ours,
                "smard_day_block_mwh": reference,
                "difference_pct": (
                    None
                    if reference in (None, 0)
                    else 100.0 * (ours - float(reference)) / float(reference)
                ),
            }
        )
    return checks


# ------------------------------------------------------------- aggregation
def aggregate_smard_daily(hourly: pd.DataFrame) -> pd.DataFrame:
    """Aggregate hourly feed-in to Europe/Berlin calendar days.

    DST days keep their 23/25 hours; the count is recorded, never padded.
    """
    frame = hourly.copy()
    local = frame["timestamp_utc"].dt.tz_convert(BERLIN)
    frame["date"] = local.dt.normalize().dt.tz_localize(None)
    frame["hour_berlin"] = local.dt.hour
    rows: list[dict[str, Any]] = []
    for day, group in frame.groupby("date"):
        peak = group.loc[group["generation_mwh"].idxmax()]
        rows.append(
            {
                "date": day,
                "generation_mwh": float(group["generation_mwh"].sum()),
                "generation_gwh": float(group["generation_mwh"].sum()) / 1000.0,
                "peak_mw": float(group["generation_mwh"].max()),
                "peak_hour_berlin": int(peak["hour_berlin"]),
                "hours": len(group),
            }
        )
    return pd.DataFrame(rows).sort_values("date").reset_index(drop=True)


def aggregate_weather_daily(hourly: pd.DataFrame) -> pd.DataFrame:
    """Aggregate hourly ERA5 weather to Berlin days, per city.

    Radiation: hourly W/m2 are preceding-hour means, so the daily sum
    divided by 1000 is kWh/m2/day. Daytime cloud is the mean cloud %
    over hours with radiation > 0. Incomplete days (any null variable)
    are dropped here and therefore bound the analysis window honestly.
    """
    frame = hourly.copy()
    local = frame["timestamp_utc"].dt.tz_convert(BERLIN)
    frame["date"] = local.dt.normalize().dt.tz_localize(None)
    rows: list[dict[str, Any]] = []
    for (city, day), group in frame.groupby(["city", "date"]):
        expected = _expected_berlin_hours(day)
        if (
            len(group) != expected
            or group[
                ["shortwave_radiation_w_m2", "cloud_cover_pct", "temperature_2m_c"]
            ]
            .isna()
            .any()
            .any()
        ):
            continue
        daytime = group[group["shortwave_radiation_w_m2"] > 0]
        rows.append(
            {
                "date": day,
                "city": city,
                "radiation_kwh_m2_day": float(group["shortwave_radiation_w_m2"].sum())
                / 1000.0,
                "daytime_cloud_pct": (
                    float(daytime["cloud_cover_pct"].mean())
                    if len(daytime)
                    else float("nan")
                ),
                "temp_mean_c": float(group["temperature_2m_c"].mean()),
                "hours": len(group),
            }
        )
    result = pd.DataFrame(
        rows,
        columns=[
            "date",
            "city",
            "radiation_kwh_m2_day",
            "daytime_cloud_pct",
            "temp_mean_c",
            "hours",
        ],
    )
    return result.sort_values(["date", "city"]).reset_index(drop=True)


def _expected_berlin_hours(day: pd.Timestamp) -> int:
    """23/24/25 hours in a Berlin calendar day (DST-aware)."""
    start = datetime(day.year, day.month, day.day, tzinfo=BERLIN)
    end = start + timedelta(days=1)
    # timedelta on an aware datetime keeps the same tz; the UTC delta
    # between the two Berlin midnights is the true day length.
    end_utc = datetime(end.year, end.month, end.day, tzinfo=BERLIN).astimezone(UTC)
    return int((end_utc - start.astimezone(UTC)).total_seconds() // 3600)


def complete_analysis_window(
    smard_daily: pd.DataFrame, city_daily: pd.DataFrame
) -> tuple[date, date]:
    """First/last contiguous complete Berlin days present in both sources."""
    smard_ok = {
        row.date.date()
        for row in smard_daily.itertuples(index=False)
        if int(row.hours) == _expected_berlin_hours(pd.Timestamp(row.date))
    }
    weather_counts = city_daily.groupby("date")["city"].nunique()
    weather_ok = {
        pd.Timestamp(day).date()
        for day, count in weather_counts.items()
        if count == len(CITIES)
    }
    both = sorted(smard_ok & weather_ok)
    both = [d for d in both if d >= ANALYSIS_START]
    if not both or both[0] != ANALYSIS_START:
        raise RuntimeError("analysis window does not start at 2024-01-01")
    end = both[0]
    for day in both[1:]:
        if day == end + timedelta(days=1):
            end = day
        else:
            break
    return ANALYSIS_START, end


# ------------------------------------------------------------- processed
def build_processed(
    smard_hourly: pd.DataFrame, city_daily: pd.DataFrame
) -> dict[str, pd.DataFrame]:
    """Build every processed frame from raw hourly SMARD + city daily."""
    smard_daily_all = aggregate_smard_daily(smard_hourly)
    start, end = complete_analysis_window(smard_daily_all, city_daily)
    city_daily = city_daily[
        (city_daily["date"] >= pd.Timestamp(start))
        & (city_daily["date"] <= pd.Timestamp(end))
    ].copy()

    hourly_local = smard_hourly.copy()
    local = hourly_local["timestamp_utc"].dt.tz_convert(BERLIN)
    hourly_local["date"] = local.dt.normalize().dt.tz_localize(None)
    hourly_local["hour_berlin"] = local.dt.hour

    national = smard_daily_all[
        (smard_daily_all["date"] >= pd.Timestamp(start))
        & (smard_daily_all["date"] <= pd.Timestamp(end))
    ].copy()
    cf = capacity_factor_proxy(national, hourly_local)
    national = national.merge(
        cf[["date", "p99_hourly_mw_trailing365", "cf_proxy"]], on="date", how="left"
    )
    weather_mean = (
        city_daily.groupby("date")[
            ["radiation_kwh_m2_day", "daytime_cloud_pct", "temp_mean_c"]
        ]
        .mean()
        .rename(
            columns={
                "radiation_kwh_m2_day": "radiation_kwh_m2_day_5city_mean",
                "daytime_cloud_pct": "daytime_cloud_pct_5city_mean",
                "temp_mean_c": "temp_mean_c_5city_mean",
            }
        )
        .reset_index()
    )
    daily = national.merge(weather_mean, on="date", how="inner")
    daily = daily.sort_values("date").reset_index(drop=True)
    assert len(daily) == (end - start).days + 1

    city_yield = city_daily.copy()
    for pr in PR_SENSITIVITY:
        label = f"yield_kwh_per_kwp_day_pr{round(pr * 100):03d}"
        city_yield[label] = city_yield["radiation_kwh_m2_day"] * pr
    city_yield = city_yield.sort_values(["date", "city"]).reset_index(drop=True)

    monthly_source = city_yield.copy()
    monthly_source["month"] = monthly_source["date"].dt.strftime("%Y-%m")
    monthly = (
        monthly_source.groupby(["month", "city"])
        .agg(
            days=("date", "nunique"),
            mean_radiation_kwh_m2_day=("radiation_kwh_m2_day", "mean"),
            mean_daily_yield_kwh_per_kwp_pr080=(
                "yield_kwh_per_kwp_day_pr080",
                "mean",
            ),
            total_yield_kwh_per_kwp_pr075=("yield_kwh_per_kwp_day_pr075", "sum"),
            total_yield_kwh_per_kwp_pr080=("yield_kwh_per_kwp_day_pr080", "sum"),
            total_yield_kwh_per_kwp_pr085=("yield_kwh_per_kwp_day_pr085", "sum"),
        )
        .reset_index()
        .sort_values(["month", "city"])
        .reset_index(drop=True)
    )

    annual = realised_yield_by_year(daily)

    profile_source = hourly_local[
        (hourly_local["date"] >= pd.Timestamp(start))
        & (hourly_local["date"] <= pd.Timestamp(end))
    ].copy()
    month_to_season = {
        12: "winter",
        1: "winter",
        2: "winter",
        3: "spring",
        4: "spring",
        5: "spring",
        6: "summer",
        7: "summer",
        8: "summer",
        9: "autumn",
        10: "autumn",
        11: "autumn",
    }
    profile_source["season"] = profile_source["date"].dt.month.map(month_to_season)
    profile = (
        profile_source.groupby(["season", "hour_berlin"])["generation_mwh"]
        .agg(mean_mw="mean", median_mw="median", n="size")
        .reset_index()
    )
    season_order = {"winter": 0, "spring": 1, "summer": 2, "autumn": 3}
    profile["_order"] = profile["season"].map(season_order)
    profile = (
        profile.sort_values(["_order", "hour_berlin"])
        .drop(columns="_order")
        .reset_index(drop=True)
    )

    correlations = _correlations(daily, city_daily)
    coefficients, metrics, predictions = _holdout(daily)

    return {
        "daily_solar.csv": _format_dates(daily),
        "city_daily_yield.csv": _format_dates(city_yield),
        "monthly_yield_by_city.csv": monthly,
        "annual_realised_yield.csv": annual,
        "hourly_profile.csv": profile,
        "correlations.csv": correlations,
        "regression_coefficients.csv": coefficients,
        "holdout_metrics.csv": metrics,
        "holdout_predictions.csv": _format_dates(predictions),
    }


def _format_dates(frame: pd.DataFrame) -> pd.DataFrame:
    result = frame.copy()
    if "date" in result.columns:
        result["date"] = pd.to_datetime(result["date"]).dt.strftime("%Y-%m-%d")
    return result


def _correlations(daily: pd.DataFrame, city_daily: pd.DataFrame) -> pd.DataFrame:
    variables = {
        "radiation_kwh_m2_day_5city_mean": "radiation",
        "daytime_cloud_pct_5city_mean": "daytime_cloud",
        "temp_mean_c_5city_mean": "temperature",
    }
    rows: list[dict[str, Any]] = []
    for column, label in variables.items():
        rows.append(
            {
                "scope": "pooled",
                "group": "all",
                "variable": label,
                "pearson_r": pearson_r(daily[column], daily["generation_gwh"]),
                "n": len(daily),
            }
        )
        for year, group in daily.groupby(daily["date"].dt.year):
            rows.append(
                {
                    "scope": "per_year",
                    "group": str(int(year)),
                    "variable": label,
                    "pearson_r": pearson_r(group[column], group["generation_gwh"]),
                    "n": len(group),
                }
            )
    merged = city_daily.merge(daily[["date", "generation_gwh"]], on="date", how="inner")
    for city, group in merged.groupby("city"):
        rows.append(
            {
                "scope": "per_city",
                "group": city,
                "variable": "radiation",
                "pearson_r": pearson_r(
                    group["radiation_kwh_m2_day"], group["generation_gwh"]
                ),
                "n": len(group),
            }
        )
    return pd.DataFrame(rows)


def _holdout(
    daily: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    frame = add_model_features(daily)
    n_train = chronological_split(len(frame))
    train = frame.iloc[:n_train]
    test = frame.iloc[n_train:]
    target_train = train["generation_gwh"].to_numpy(dtype=float)
    target_test = test["generation_gwh"].to_numpy(dtype=float)

    ols = fit_ols(design_matrix(train, OLS_FEATURES), target_train, OLS_FEATURES)
    ridge = fit_ridge(
        design_matrix(train, RIDGE_FEATURES),
        target_train,
        RIDGE_FEATURES,
        alpha=RIDGE_ALPHA,
    )
    naive_all = seasonal_naive(frame["generation_gwh"], lag=SEASONAL_LAG)
    predictions = pd.DataFrame(
        {
            "date": test["date"].to_numpy(),
            "actual_gwh": target_test,
            "seasonal_naive_gwh": naive_all.iloc[n_train:].to_numpy(dtype=float),
            "radiation_ols_gwh": ols.predict(design_matrix(test, OLS_FEATURES)),
            "ridge_gwh": ridge.predict(design_matrix(test, RIDGE_FEATURES)),
        }
    )
    metric_rows: list[dict[str, Any]] = []
    for model, column in (
        ("seasonal_naive", "seasonal_naive_gwh"),
        ("radiation_ols", "radiation_ols_gwh"),
        ("ridge", "ridge_gwh"),
    ):
        row: dict[str, Any] = {
            "model": model,
            "n_train": int(n_train),
            "n_test": len(test),
            "train_start": train["date"].iloc[0].strftime("%Y-%m-%d"),
            "train_end": train["date"].iloc[-1].strftime("%Y-%m-%d"),
            "test_start": test["date"].iloc[0].strftime("%Y-%m-%d"),
            "test_end": test["date"].iloc[-1].strftime("%Y-%m-%d"),
        }
        row.update(
            regression_metrics(target_test, predictions[column].to_numpy(dtype=float))
        )
        metric_rows.append(row)
    metrics = pd.DataFrame(metric_rows)
    winner = pick_winner(metrics)
    metrics["is_winner"] = metrics["model"] == winner

    coefficient_rows: list[dict[str, Any]] = []
    for fitted in (ols, ridge):
        coefficient_rows.append(
            {
                "model": fitted.name,
                "feature": "intercept",
                "coefficient_raw": fitted.intercept,
                "coefficient_standardised": float("nan"),
            }
        )
        for name, raw, standardised in zip(
            fitted.feature_names,
            fitted.coefficients_raw,
            fitted.coefficients_standardised,
            strict=True,
        ):
            coefficient_rows.append(
                {
                    "model": fitted.name,
                    "feature": name,
                    "coefficient_raw": float(raw),
                    "coefficient_standardised": float(standardised),
                }
            )
    return pd.DataFrame(coefficient_rows), metrics, predictions


def write_processed(frames: dict[str, pd.DataFrame], output_dir: Path) -> None:
    """Write processed CSVs deterministically (fixed float formatting)."""
    output_dir.mkdir(parents=True, exist_ok=True)
    for name in PROCESSED_FILES:
        frames[name].to_csv(output_dir / name, index=False, float_format="%.6f")


def write_raw(smard_hourly: pd.DataFrame, city_daily: pd.DataFrame, end: date) -> None:
    """Write slim committed raw CSVs (SMARD split by Berlin year)."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    frame = smard_hourly.copy()
    local = frame["timestamp_utc"].dt.tz_convert(BERLIN)
    frame["berlin_date"] = local.dt.normalize().dt.tz_localize(None)
    frame = frame[
        (frame["berlin_date"] >= pd.Timestamp(WARMUP_START))
        & (frame["berlin_date"] <= pd.Timestamp(end))
    ]
    for year, group in frame.groupby(frame["berlin_date"].dt.year):
        out = group[["timestamp_utc", "generation_mwh"]].sort_values("timestamp_utc")
        out.to_csv(
            RAW_DIR / f"smard_de_pv_hourly_{int(year)}.csv",
            index=False,
            float_format="%.6f",
        )
    weather = city_daily[
        (city_daily["date"] >= pd.Timestamp(ANALYSIS_START))
        & (city_daily["date"] <= pd.Timestamp(end))
    ].copy()
    weather = _format_dates(weather.sort_values(["date", "city"]))
    weather.to_csv(
        RAW_DIR / "openmeteo_city_daily_weather.csv",
        index=False,
        float_format="%.6f",
    )


def read_committed_raw() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Read committed raw CSVs (the offline rebuild inputs)."""
    parts = []
    for path in sorted(RAW_DIR.glob("smard_de_pv_hourly_*.csv")):
        part = pd.read_csv(path, parse_dates=["timestamp_utc"])
        parts.append(part)
    if not parts:
        raise FileNotFoundError(f"no SMARD raw CSVs in {RAW_DIR}")
    smard = pd.concat(parts, ignore_index=True).sort_values("timestamp_utc")
    smard["timestamp_utc"] = pd.to_datetime(smard["timestamp_utc"], utc=True)
    weather = pd.read_csv(
        RAW_DIR / "openmeteo_city_daily_weather.csv", parse_dates=["date"]
    )
    return smard.reset_index(drop=True), weather


def run_offline(output_dir: Path = PROCESSED_DIR) -> dict[str, pd.DataFrame]:
    """Rebuild processed CSVs from committed raw; no network, no clobber."""
    smard, weather = read_committed_raw()
    frames = build_processed(smard, weather)
    write_processed(frames, output_dir)
    return frames


# ------------------------------------------------------------- synthetic
def synthetic_inputs(
    end_day: date, seed: int = 42
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Labelled synthetic fallback inputs (only if live fetch impossible)."""
    rng = np.random.default_rng(seed)
    index = pd.date_range(
        datetime(WARMUP_START.year, 1, 1, tzinfo=BERLIN),
        datetime(end_day.year, end_day.month, end_day.day, 23, tzinfo=BERLIN),
        freq="h",
    )
    local = index.tz_convert(BERLIN)
    hour = local.hour.to_numpy(dtype=float)
    doy = local.day_of_year.to_numpy(dtype=float)
    daylight = np.clip(np.sin(np.pi * (hour - 6) / 12.0), 0, None)
    seasonal = 0.55 + 0.45 * np.cos(2 * np.pi * (doy - 200) / 365.25)
    generation = 45000 * daylight**1.5 * seasonal
    generation = generation * rng.uniform(0.35, 1.0, len(index)) + 53
    smard = pd.DataFrame(
        {"timestamp_utc": index.tz_convert(UTC), "generation_mwh": generation}
    )
    days = pd.date_range(ANALYSIS_START, end_day, freq="D")
    weather_rows: list[dict[str, Any]] = []
    for city in CITIES:
        radiation = np.clip(
            3.2
            + 2.8 * np.cos(2 * np.pi * (days.day_of_year - 200) / 365.25)
            + rng.normal(0, 0.9, len(days)),
            0.05,
            None,
        )
        for day, rad in zip(days, radiation, strict=True):
            weather_rows.append(
                {
                    "date": day,
                    "city": city,
                    "radiation_kwh_m2_day": float(rad),
                    "daytime_cloud_pct": float(np.clip(80 - 9 * rad, 2, 98)),
                    "temp_mean_c": float(
                        10 + 9 * np.cos(2 * np.pi * (day.day_of_year - 210) / 365.25)
                    ),
                    "hours": _expected_berlin_hours(day),
                }
            )
    return smard, pd.DataFrame(weather_rows)


# ------------------------------------------------------------------- main
def run_live() -> dict[str, Any]:
    """Fetch live once, write raw + processed + provenance."""
    today_berlin = datetime.now(BERLIN).date()
    smard_hourly = fetch_smard_hourly(today_berlin)
    weather_hourly, city_provenance = fetch_openmeteo(today_berlin)
    city_daily = aggregate_weather_daily(weather_hourly)
    smard_daily = aggregate_smard_daily(smard_hourly)
    start, end = complete_analysis_window(smard_daily, city_daily)
    write_raw(smard_hourly, city_daily, end)
    smard_trimmed, weather_trimmed = read_committed_raw()
    frames = build_processed(smard_trimmed, weather_trimmed)
    write_processed(frames, PROCESSED_DIR)
    metrics = frames["holdout_metrics.csv"]
    provenance: dict[str, Any] = {
        "synthetic": False,
        "seed": None,
        "fetched_at_utc": datetime.now(UTC).isoformat(),
        "analysis_window_berlin": {"start": start.isoformat(), "end": end.isoformat()},
        "warmup_start_berlin": WARMUP_START.isoformat(),
        "daily_rows": len(frames["daily_solar.csv"]),
        "smard": {
            "source": "SMARD (Bundesnetzagentur) chart_data API",
            "filter": 4068,
            "filter_meaning": "realised photovoltaic generation, region DE",
            "index_url": SMARD_INDEX_URL,
            "block_url_pattern": SMARD_BLOCK_URL,
            "licence": "CC BY 4.0, attribution: Bundesnetzagentur | SMARD.de",
            "units": "MWh per hour (= mean MW); epoch-ms UTC interval start",
            "note": (
                "Measured grid feed-in; excludes behind-the-meter "
                "self-consumption, so it understates total PV production."
            ),
            "hourly_rows_committed": len(smard_trimmed),
            "day_block_crosscheck": smard_day_crosscheck(smard_daily),
        },
        "openmeteo": {
            "source": "Open-Meteo archive API (ERA5 reanalysis, modelled)",
            "licence": "CC BY 4.0, attribution: Open-Meteo; free tier non-commercial",
            "timezone_requested": "UTC (Berlin aggregation done in pandas)",
            "cities": city_provenance,
            "city_daily_rows_committed": len(weather_trimmed),
        },
        "methods": {
            "performance_ratio_assumed": 0.80,
            "performance_ratio_sensitivity": list(PR_SENSITIVITY),
            "cf_proxy": (
                "daily MWh / (24 x P99 hourly MWh, trailing 365 Berlin "
                "days inclusive); a proxy, not nameplate capacity factor"
            ),
            "holdout": (
                "chronological 80/20; seasonal-naive lag 364 vs "
                "radiation-only OLS vs ridge (alpha 1.0, Fourier K=2); "
                "winner = lowest WAPE, tie within 0.05 pp to simpler model"
            ),
            "holdout_winner": str(metrics.loc[metrics["is_winner"], "model"].iloc[0]),
            "train_start": str(metrics["train_start"].iloc[0]),
            "train_end": str(metrics["train_end"].iloc[0]),
            "test_start": str(metrics["test_start"].iloc[0]),
            "test_end": str(metrics["test_end"].iloc[0]),
        },
    }
    SOURCE_PATH.write_text(json.dumps(provenance, indent=2) + "\n", encoding="utf-8")
    return provenance


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--offline",
        "--use-cache",
        action="store_true",
        dest="offline",
        help="rebuild processed CSVs from committed raw CSVs, no network",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=PROCESSED_DIR,
        help="processed output directory (offline mode; used by tests)",
    )
    args = parser.parse_args(argv)
    if args.offline:
        frames = run_offline(args.output_dir)
        print(f"offline rebuild: {len(frames['daily_solar.csv'])} daily rows")
        return 0
    try:
        provenance = run_live()
    except FetchError as error:  # only network failure may fall back
        if list(RAW_DIR.glob("smard_de_pv_hourly_*.csv")):
            raise RuntimeError(
                "live fetch failed but committed raw data exists; "
                "refusing to overwrite real data with synthetic data"
            ) from error
        end_day = datetime.now(BERLIN).date() - timedelta(days=6)
        smard, weather = synthetic_inputs(end_day)
        write_raw(smard, weather, end_day)
        frames = build_processed(smard, weather)
        write_processed(frames, PROCESSED_DIR)
        (RAW_DIR / "solar_synthetic.json").write_text(
            json.dumps({"synthetic": True, "seed": 42, "error": str(error)}),
            encoding="utf-8",
        )
        SOURCE_PATH.write_text(
            json.dumps({"synthetic": True, "seed": 42, "error": str(error)}, indent=2)
            + "\n",
            encoding="utf-8",
        )
        print(
            "WARNING: synthetic fallback used (seed 42), labelled in data_source.json"
        )
        return 0
    window = provenance["analysis_window_berlin"]
    print(
        f"live fetch complete: {window['start']} to {window['end']}, "
        f"{provenance['daily_rows']} daily rows, synthetic=false"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
