"""Day 40 pipeline: SMARD Germany total load -> daily series + forecasts.

Live mode fetches hourly blocks from SMARD (filter 410, region DE, no
API key) and writes the slim raw CSV plus data_source.json provenance.
``--offline`` rebuilds every processed CSV from the committed raw CSV
with no network, byte-identically. Synthetic fallback (seed 42) is used
only if the live fetch fails entirely and no raw file exists; it is
labelled in data_source.json and never overwrites real data.
"""

from __future__ import annotations

import argparse
import json
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import requests

try:
    from src.forecast import (
        MODELS,
        band_for_horizon,
        empirical_coverage,
        forecast_model,
        interval_offsets,
        rolling_origin_backtest,
        summarise_backtest,
    )
except ImportError:  # direct script run from inside src/
    from forecast import (  # type: ignore[no-redef]
        MODELS,
        band_for_horizon,
        empirical_coverage,
        forecast_model,
        interval_offsets,
        rolling_origin_backtest,
        summarise_backtest,
    )

ROOT = Path(__file__).resolve().parent.parent
RAW_PATH = ROOT / "data" / "raw" / "smard_de_load_hourly.csv"
SOURCE_PATH = ROOT / "data" / "data_source.json"
PROCESSED = ROOT / "data" / "processed"
BERLIN = ZoneInfo("Europe/Berlin")
START = date(2024, 1, 1)
INDEX_URL = "https://www.smard.de/app/chart_data/410/DE/index_hour.json"
BLOCK_URL = "https://www.smard.de/app/chart_data/410/DE/410_DE_hour_{ts}.json"
HEADERS = {"User-Agent": "60-day-data-ai-portfolio Day40 (educational)"}
HORIZON = 28
N_ORIGINS = 26


# ------------------------------------------------------------------ fetch
def fetch_live(end_day: date) -> pd.DataFrame:
    """Fetch hourly load 2024-01-01..end_day (Berlin) from SMARD."""
    session = requests.Session()
    resp = session.get(INDEX_URL, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    blocks = resp.json()["timestamps"]
    start_ms = int(
        datetime(START.year, START.month, START.day, tzinfo=BERLIN).timestamp() * 1000
    )
    end_ms = int(
        datetime(end_day.year, end_day.month, end_day.day, tzinfo=BERLIN).timestamp()
        * 1000
    )
    week_ms = 7 * 24 * 3600 * 1000
    wanted = [b for b in blocks if start_ms - week_ms < b <= end_ms]

    def fetch_block(ts: int) -> list[tuple[int, float]]:
        # One stalled block must not kill the whole fetch (observed
        # 2026-12-17): retry with backoff, 4 workers, polite pacing.
        for attempt in range(5):
            try:
                r = requests.get(BLOCK_URL.format(ts=ts), headers=HEADERS, timeout=20)
                r.raise_for_status()
                return [
                    (int(ms), float(value))
                    for ms, value in r.json()["series"]
                    if value is not None and start_ms <= ms <= end_ms + 23 * 3600 * 1000
                ]
            except requests.RequestException:
                if attempt == 4:
                    raise
                time.sleep(2.0**attempt)
        return []

    rows: list[tuple[int, float]] = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        for block_rows in pool.map(fetch_block, wanted):
            rows.extend(block_rows)
    frame = pd.DataFrame(rows, columns=["epoch_ms", "load_mwh"])
    frame = frame.drop_duplicates("epoch_ms").sort_values("epoch_ms")
    frame["timestamp_utc"] = pd.to_datetime(frame["epoch_ms"], unit="ms", utc=True)
    return frame[["timestamp_utc", "load_mwh"]].reset_index(drop=True)


def synthetic_hourly(end_day: date, seed: int = 42) -> pd.DataFrame:
    """Labelled synthetic fallback; only if live fetch is impossible."""
    rng = np.random.default_rng(seed)
    index = pd.date_range(
        datetime(START.year, START.month, START.day, tzinfo=BERLIN),
        datetime(end_day.year, end_day.month, end_day.day, 23, tzinfo=BERLIN),
        freq="h",
    )
    local = index.tz_convert(BERLIN)
    hour = local.hour.to_numpy(dtype=float)
    dow = local.day_of_week.to_numpy(dtype=float)
    doy = local.day_of_year.to_numpy(dtype=float)
    load = (
        55000
        + 9000 * np.sin(2 * np.pi * (hour - 6) / 24)
        - 7000 * (dow >= 5)
        + 6000 * np.cos(2 * np.pi * (doy - 15) / 365.25)
        + rng.normal(0, 1500, len(index))
    )
    return pd.DataFrame(
        {"timestamp_utc": index.tz_convert("UTC"), "load_mwh": np.round(load, 2)}
    )


# -------------------------------------------------------------- transform
def to_daily(hourly: pd.DataFrame) -> pd.DataFrame:
    """Aggregate hourly MWh to Berlin calendar days."""
    frame = hourly.copy()
    frame["local"] = pd.to_datetime(frame["timestamp_utc"], utc=True).dt.tz_convert(
        BERLIN
    )
    frame["date"] = frame["local"].dt.date
    frame["hour_local"] = frame["local"].dt.hour
    records: list[dict[str, object]] = []
    for day, group in frame.groupby("date"):
        peak_idx = group["load_mwh"].idxmax()
        records.append(
            {
                "date": day,
                "total_mwh": float(group["load_mwh"].sum()),
                "peak_mw": float(group["load_mwh"].max()),
                "peak_hour_local": int(group.loc[peak_idx, "hour_local"]),
                "mean_mw": float(group["load_mwh"].mean()),
                "min_mw": float(group["load_mwh"].min()),
                "hours": len(group),
            }
        )
    daily = pd.DataFrame(records).sort_values("date").reset_index(drop=True)
    daily["date"] = pd.to_datetime(daily["date"])
    # keep only complete days (23/24/25 local hours, DST aware)
    daily = daily[daily["hours"].isin([23, 24, 25])].reset_index(drop=True)
    return daily


def hourly_profile(hourly: pd.DataFrame) -> pd.DataFrame:
    frame = hourly.copy()
    local = pd.to_datetime(frame["timestamp_utc"], utc=True).dt.tz_convert(BERLIN)
    frame["day_of_week"] = local.dt.day_of_week
    frame["hour_local"] = local.dt.hour
    profile = (
        frame.groupby(["day_of_week", "hour_local"])["load_mwh"]
        .agg(mean_mw="mean", n="size")
        .reset_index()
    )
    return profile


def monthly_summary(daily: pd.DataFrame) -> pd.DataFrame:
    frame = daily.copy()
    frame["month"] = frame["date"].dt.to_period("M").astype(str)
    out = (
        frame.groupby("month")
        .agg(
            days=("date", "size"),
            total_gwh=("total_mwh", lambda s: float(s.sum()) / 1000.0),
            mean_daily_gwh=("total_mwh", lambda s: float(s.mean()) / 1000.0),
            mean_peak_mw=("peak_mw", "mean"),
            max_peak_mw=("peak_mw", "max"),
        )
        .reset_index()
    )
    return out


def seasonal_indices(daily: pd.DataFrame) -> pd.DataFrame:
    frame = daily.copy()
    frame["day_of_week"] = frame["date"].dt.day_of_week
    frame["month"] = frame["date"].dt.month
    overall_total = frame["total_mwh"].mean()
    overall_peak = frame["peak_mw"].mean()
    rows: list[dict[str, object]] = []
    for kind, col in (("day_of_week", "day_of_week"), ("month", "month")):
        grouped = frame.groupby(col).agg(
            total=("total_mwh", "mean"), peak=("peak_mw", "mean"), n=("date", "size")
        )
        for key, row in grouped.iterrows():
            rows.append(
                {
                    "kind": kind,
                    "key": int(key),
                    "total_index": float(row["total"] / overall_total),
                    "peak_index": float(row["peak"] / overall_peak),
                    "n": int(row["n"]),
                }
            )
    return pd.DataFrame(rows)


def build_forecast(
    daily: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict[str, str]]:
    """Backtest both series, pick WAPE winners, forecast 28 days."""
    dates = pd.DatetimeIndex(daily["date"])
    future = pd.date_range(dates[-1] + pd.Timedelta(days=1), periods=HORIZON)
    all_preds: list[pd.DataFrame] = []
    all_metrics: list[pd.DataFrame] = []
    winners: dict[str, str] = {}
    forecast_cols: dict[str, object] = {"date": future}
    for series, col in (("daily_total", "total_mwh"), ("daily_peak", "peak_mw")):
        y = daily[col].to_numpy(dtype=float)
        preds = rolling_origin_backtest(dates, y, HORIZON, N_ORIGINS)
        preds.insert(0, "series", series)
        metrics = summarise_backtest(preds, series)
        pooled = metrics[metrics["band"] == "all"]
        winner = str(pooled.loc[pooled["wape_pct"].idxmin(), "model"])
        winners[series] = winner
        point = forecast_model(winner, dates, y, future)
        prefix = "total" if series == "daily_total" else "peak"
        forecast_cols[f"{prefix}_forecast"] = point
        forecast_cols[f"{prefix}_model"] = winner
        for level in (0.80, 0.95):
            offsets = interval_offsets(preds, winner, level)
            lo = np.array(
                [offsets[band_for_horizon(h)][0] for h in range(1, HORIZON + 1)]
            )
            hi = np.array(
                [offsets[band_for_horizon(h)][1] for h in range(1, HORIZON + 1)]
            )
            tag = int(level * 100)
            forecast_cols[f"{prefix}_lo{tag}"] = point + lo
            forecast_cols[f"{prefix}_hi{tag}"] = point + hi
        all_preds.append(preds)
        all_metrics.append(metrics)
    # expected peak hour: median historical peak hour per day-of-week
    medians = daily.groupby(daily["date"].dt.day_of_week)["peak_hour_local"].median()
    forecast_cols["expected_peak_hour_local"] = [
        round(float(medians[d.day_of_week])) for d in future
    ]
    forecast = pd.DataFrame(forecast_cols)
    return (
        pd.concat(all_preds, ignore_index=True),
        pd.concat(all_metrics, ignore_index=True),
        forecast,
        winners,
    )


def coverage_table(preds: pd.DataFrame, winners: dict[str, str]) -> pd.DataFrame:
    rows = []
    for series, winner in winners.items():
        sub = preds[preds["series"] == series]
        for level in (0.80, 0.95):
            rows.append(
                {
                    "series": series,
                    "model": winner,
                    "level": level,
                    "empirical_coverage": empirical_coverage(sub, winner, level),
                }
            )
    return pd.DataFrame(rows)


# ------------------------------------------------------------------- main
def write_processed(hourly: pd.DataFrame) -> dict[str, object]:
    PROCESSED.mkdir(parents=True, exist_ok=True)
    daily = to_daily(hourly)
    preds, metrics, forecast, winners = build_forecast(daily)
    coverage = coverage_table(preds, winners)
    outputs = {
        "daily_load.csv": daily.assign(date=daily["date"].dt.date),
        "hourly_profile.csv": hourly_profile(hourly),
        "monthly_summary.csv": monthly_summary(daily),
        "seasonal_indices.csv": seasonal_indices(daily),
        "backtest_metrics.csv": metrics,
        "backtest_predictions.csv": preds.assign(
            origin_date=pd.to_datetime(preds["origin_date"]).dt.date,
            date=pd.to_datetime(preds["date"]).dt.date,
        ),
        "forecast_28d.csv": forecast.assign(date=forecast["date"].dt.date),
        "interval_coverage.csv": coverage,
    }
    for name, frame in outputs.items():
        frame.to_csv(PROCESSED / name, index=False, float_format="%.6f")
    return {
        "daily_rows": len(daily),
        "hourly_rows": len(hourly),
        "first_day": str(daily["date"].min().date()),
        "last_day": str(daily["date"].max().date()),
        "winners": winners,
        "models": list(MODELS),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true", help="rebuild from raw CSV")
    args = parser.parse_args()
    if args.offline:
        hourly = pd.read_csv(RAW_PATH, parse_dates=["timestamp_utc"])
        summary = write_processed(hourly)
        print(f"offline rebuild: {summary}")
        return
    end_day = datetime.now(BERLIN).date() - timedelta(days=1)
    synthetic = False
    try:
        hourly = fetch_live(end_day)
        if len(hourly) < 24 * 365:
            raise RuntimeError(f"only {len(hourly)} hourly rows fetched")
    except Exception as exc:  # noqa: BLE001 - labelled fallback, never overwrite real
        if RAW_PATH.exists():
            raise SystemExit(f"live fetch failed ({exc}); raw exists, not touching it")
        print(f"live fetch failed ({exc}); using labelled synthetic fallback")
        hourly = synthetic_hourly(end_day)
        synthetic = True
    RAW_PATH.parent.mkdir(parents=True, exist_ok=True)
    hourly.to_csv(RAW_PATH, index=False, float_format="%.2f")
    summary = write_processed(hourly)
    provenance = {
        "source": "SMARD (Bundesnetzagentur) chart_data API",
        "filter": 410,
        "filter_meaning": "actual total electricity consumption / total grid load",
        "region": "DE",
        "resolution": "hourly, MWh per hour (= mean MW)",
        "index_url": INDEX_URL,
        "block_url_pattern": BLOCK_URL,
        "licence": "CC BY 4.0 (Bundesnetzagentur | SMARD.de)",
        "fetched_at_utc": datetime.now(UTC).isoformat(),
        "window_start_berlin": str(START),
        "synthetic": synthetic,
        "seed": 42 if synthetic else None,
        **summary,
    }
    SOURCE_PATH.write_text(json.dumps(provenance, indent=2) + "\n", encoding="utf-8")
    print(f"live build: {summary} synthetic={synthetic}")


if __name__ == "__main__":
    main()
