"""Day 42 data pipeline: live fetch once, committed raw, processed CSVs.

Sources (plan.md section 3, verified 2026-12-19, copied verbatim):
AFDC public EV stations in WA via developer.nlr.gov (CSV, paginated,
DEMO_KEY or NREL_API_KEY env), WA DOL EV registrations by county and
state (data.wa.gov Socrata, ODbL), WA OFM county population (Public
Domain), Census TIGERweb county boundaries (GeoJSON).

Live mode caches the raw AFDC pages (gitignored), writes slim raw
CSVs + GeoJSON, builds the nine processed CSVs and records provenance
in data/data_source.json. `--offline` / `--use-cache` rebuilds the
processed CSVs from the committed raw files byte-identically, with no
network and without touching data_source.json.
"""

from __future__ import annotations

import argparse
import calendar
import csv
import hashlib
import io
import json
import math
import os
import statistics
import sys
import time
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import requests

try:
    from src.gap_model import (
        MODEL_ORDER,
        CountyGeometry,
        assign_county,
        ev_cagr,
        forecast_model,
        interval_half_widths,
        pick_winner,
        ports_needed,
        priority_composite,
        ratio_per,
        regression_metrics,
        shortfall_ports,
    )
except ImportError:  # running as a script inside src/
    from gap_model import (  # type: ignore[no-redef]
        MODEL_ORDER,
        CountyGeometry,
        assign_county,
        ev_cagr,
        forecast_model,
        interval_half_widths,
        pick_winner,
        ports_needed,
        priority_composite,
        ratio_per,
        regression_metrics,
        shortfall_ports,
    )

ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
DATA_SOURCE = ROOT / "data" / "data_source.json"

USER_AGENT = (
    "60-day-data-ai-portfolio day-42 EV charging gap analyzer "
    "(educational; contact via github.com/vinodvicki)"
)
AFDC_URL = "https://developer.nlr.gov/api/alt-fuel-stations/v1.csv"
AFDC_PAGE_LIMIT = 200
DOL_COUNTY_URL = "https://data.wa.gov/resource/3d5d-sdqb.json"
DOL_STATE_URL = "https://data.wa.gov/resource/d886-d5q2.json"
OFM_URL = "https://data.wa.gov/resource/2hia-rqet.json"
TIGERWEB_URL = (
    "https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/"
    "State_County/MapServer/1/query"
)
HOLDOUT_TRAIN_END = "2023-12-31"
FORECAST_HORIZON = 24

PROCESSED_FILES = (
    "county_coverage.csv",
    "county_priority_ranking.csv",
    "stations_with_county.csv",
    "state_ev_monthly.csv",
    "holdout_metrics.csv",
    "holdout_predictions.csv",
    "ev_forecast_24m.csv",
    "forecast_sensitivity.csv",
    "annual_ports_trajectory.csv",
)

# Fixed per-column formatting (plan section 5.2): ratios 4 dp, pct 2 dp,
# scores/percentiles 2 dp, forecasts 1 dp, integers as integers,
# booleans true/false, missing = empty field.
FLOAT_FORMATS: dict[str, dict[str, str]] = {
    "county_coverage.csv": {
        "dcfc_share_pct": ".2f",
        "ev_share_pct": ".2f",
        "ports_per_1000_ev": ".4f",
        "ev_per_port": ".4f",
        "dcfc_ports_per_1000_bev": ".4f",
        "ports_per_100k_pop": ".4f",
        "benchmark_ports_per_1000_ev": ".4f",
    },
    "county_priority_ranking.csv": {
        "priority_score": ".2f",
        "pct_shortfall": ".2f",
        "pct_inverse_coverage": ".2f",
        "pct_ev_cagr_36m": ".2f",
        "pct_inverse_dcfc_coverage": ".2f",
        "ports_per_1000_ev": ".4f",
        "ev_cagr_36m_pct": ".2f",
        "dcfc_ports_per_1000_bev": ".4f",
    },
    "stations_with_county.csv": {"latitude": ".6f", "longitude": ".6f"},
    "state_ev_monthly.csv": {"county_vs_state_gap_pct": ".2f"},
    "holdout_metrics.csv": {
        "mae": ".1f",
        "rmse": ".1f",
        "wape_pct": ".2f",
        "r2": ".4f",
        "bias": ".1f",
    },
    "holdout_predictions.csv": {
        "pred_naive": ".1f",
        "pred_seasonal_naive": ".1f",
        "pred_log_trend": ".1f",
        "pred_ridge_fourier": ".1f",
    },
    "ev_forecast_24m.csv": {
        "ev_forecast": ".1f",
        "ev_lower_80": ".1f",
        "ev_upper_80": ".1f",
        "ev_lower_95": ".1f",
        "ev_upper_95": ".1f",
    },
    "forecast_sensitivity.csv": {
        "ev_forecast_end": ".1f",
        "diff_vs_main_pct": ".2f",
    },
    "annual_ports_trajectory.csv": {"ports_per_1000_ev_state": ".4f"},
}


class FetchError(RuntimeError):
    """A live source could not be fetched after retries."""


def _get_with_retry(
    url: str,
    params: dict[str, Any],
    *,
    retries: int = 5,
    timeout: int = 60,
) -> requests.Response:
    """GET with exponential backoff on 429/5xx and network errors."""
    last_error: Exception | None = None
    for attempt in range(retries):
        try:
            response = requests.get(
                url,
                params=params,
                headers={"User-Agent": USER_AGENT},
                timeout=timeout,
            )
        except requests.RequestException as exc:  # network-level failure
            last_error = exc
        else:
            if response.status_code == 200:
                return response
            if response.status_code not in (429, 500, 502, 503, 504):
                raise FetchError(
                    f"GET {url} -> HTTP {response.status_code}: "
                    f"{response.text[:200]}"
                )
            last_error = FetchError(f"GET {url} -> HTTP {response.status_code}")
        if attempt < retries - 1:
            time.sleep(min(60.0, 2.0**attempt * 2.0))
    raise FetchError(f"GET {url} failed after {retries} attempts: {last_error}")


# ---------------------------------------------------------------------------
# Parsing (pure; unit-tested on fixtures, no network)
# ---------------------------------------------------------------------------


def _port_count(value: str | None) -> int:
    """AFDC port-count field: blank means 0 (recorded in provenance)."""
    if value is None or str(value).strip() == "":
        return 0
    return int(float(str(value).strip()))


def slim_afdc_rows(rows: list[dict[str, str]]) -> tuple[pd.DataFrame, int]:
    """Slim raw AFDC CSV rows to the committed schema; dedupe by ID."""
    seen: set[int] = set()
    duplicates = 0
    records: list[dict[str, Any]] = []
    for row in rows:
        station_id = int(float(row["ID"]))
        if station_id in seen:
            duplicates += 1
            continue
        seen.add(station_id)
        ports_l1 = _port_count(row.get("EV Level1 EVSE Num"))
        ports_l2 = _port_count(row.get("EV Level2 EVSE Num"))
        ports_dcfc = _port_count(row.get("EV DC Fast Count"))
        records.append(
            {
                "station_id": station_id,
                "station_name": (row.get("Station Name") or "").strip(),
                "city": (row.get("City") or "").strip(),
                "zip": (row.get("ZIP") or "").strip(),
                "latitude": float(row["Latitude"]),
                "longitude": float(row["Longitude"]),
                "open_date": (row.get("Open Date") or "").strip(),
                "ports_l1": ports_l1,
                "ports_l2": ports_l2,
                "ports_dcfc": ports_dcfc,
                "ports_total": ports_l1 + ports_l2 + ports_dcfc,
                "connector_types": (row.get("EV Connector Types") or "").strip(),
                "network": (row.get("EV Network") or "").strip(),
                "access_code": (row.get("Access Code") or "").strip(),
                "status_code": (row.get("Status Code") or "").strip(),
                "date_last_confirmed": (row.get("Date Last Confirmed") or "").strip(),
            }
        )
    frame = pd.DataFrame.from_records(records).sort_values("station_id")
    return frame.reset_index(drop=True), duplicates


def parse_dol_county(rows: list[dict[str, Any]]) -> pd.DataFrame:
    records = [
        {
            "date": str(row["date"])[:10],
            "county": str(row["county"]).strip(),
            "bev": int(float(row["bev"])),
            "phev": int(float(row["phev"])),
            "ev_total": int(float(row["ev_total"])),
            "total_vehicles": int(float(row["total_vehicles"])),
        }
        for row in rows
    ]
    frame = pd.DataFrame.from_records(records)
    return frame.sort_values(["date", "county"]).reset_index(drop=True)


def parse_dol_state(rows: list[dict[str, Any]]) -> pd.DataFrame:
    records: list[dict[str, Any]] = []
    for row in rows:
        total = row.get("total_vehicles")
        records.append(
            {
                "date": str(row["date"])[:10],
                "bev": int(float(row["battery_electric_vehicle"])),
                "phev": int(float(row["plug_in_hybrid_electric"])),
                "ev_total": int(float(row["electric_vehicle_total"])),
                "total_vehicles": (
                    int(float(total)) if total not in (None, "") else None
                ),
            }
        )
    frame = pd.DataFrame.from_records(records)
    return frame.sort_values("date").reset_index(drop=True)


def normalise_county_name(name: str) -> str:
    """Strip the trailing ' County' suffix (TIGERweb NAME -> DOL name)."""
    cleaned = name.strip()
    cleaned = cleaned.removesuffix(" County")
    return cleaned


def parse_ofm_population(rows: list[dict[str, Any]]) -> pd.DataFrame:
    """Exactly the 39 county rows; the Incorporated-King trap is excluded."""
    records: list[dict[str, Any]] = []
    for row in rows:
        county = normalise_county_name(str(row["county"]))
        if str(row.get("jurisdiction", "")).strip() != f"{county} County":
            continue
        records.append(
            {
                "county": county,
                "pop_2020": int(float(row["pop_2020"])),
                "pop_2023": int(float(row["pop_2023"])),
                "pop_2024": int(float(row["pop_2024"])),
                "pop_2025": int(float(row["pop_2025"])),
                "pop_2026": int(float(row["pop_2026"])),
            }
        )
    frame = pd.DataFrame.from_records(records)
    return frame.sort_values("county").reset_index(drop=True)


def parse_county_boundaries(geojson: dict[str, Any]) -> list[CountyGeometry]:
    counties = [
        CountyGeometry(
            name=normalise_county_name(str(feature["properties"]["NAME"])),
            geoid=str(feature["properties"]["GEOID"]),
            geometry=feature["geometry"],
        )
        for feature in geojson["features"]
    ]
    return sorted(counties, key=lambda c: c.geoid)


# ---------------------------------------------------------------------------
# Deterministic CSV writing
# ---------------------------------------------------------------------------


def _format_value(value: Any, fmt: str | None) -> str:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return ""
    if isinstance(value, (bool, np.bool_)):
        return "true" if value else "false"
    if fmt is not None:
        return format(float(value), fmt)
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


def write_frame(frame: pd.DataFrame, path: Path, float_formats: dict[str, str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(list(frame.columns))
        for row in frame.itertuples(index=False, name=None):
            writer.writerow(
                [
                    _format_value(value, float_formats.get(column))
                    for column, value in zip(frame.columns, row, strict=True)
                ]
            )


def _read_raw_csv(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def _to_int(series: pd.Series) -> pd.Series:
    return series.astype(float).astype(int)


# ---------------------------------------------------------------------------
# Processed build (shared by live and offline; reads committed raw only)
# ---------------------------------------------------------------------------


def _month_end(year: int, month: int) -> date:
    return date(year, month, calendar.monthrange(year, month)[1])


def _add_months(year: int, month: int, offset: int) -> tuple[int, int]:
    total = (year * 12 + (month - 1)) + offset
    return total // 12, total % 12 + 1


def build_processed(
    raw_dir: Path = RAW_DIR,
) -> tuple[dict[str, pd.DataFrame], dict[str, Any]]:
    """Build all nine processed frames plus a summary dict from raw files."""
    stations_raw = _read_raw_csv(raw_dir / "afdc_wa_public_stations.csv")
    for column in (
        "station_id",
        "ports_l1",
        "ports_l2",
        "ports_dcfc",
        "ports_total",
    ):
        stations_raw[column] = _to_int(stations_raw[column])
    stations_raw["latitude"] = stations_raw["latitude"].astype(float)
    stations_raw["longitude"] = stations_raw["longitude"].astype(float)

    county_ev = _read_raw_csv(raw_dir / "wa_dol_ev_by_county_monthly.csv")
    for column in ("bev", "phev", "ev_total", "total_vehicles"):
        county_ev[column] = _to_int(county_ev[column])
    state_ev = _read_raw_csv(raw_dir / "wa_dol_ev_state_monthly.csv")
    for column in ("bev", "phev", "ev_total"):
        state_ev[column] = _to_int(state_ev[column])
    if "total_vehicles" not in state_ev.columns:
        state_ev["total_vehicles"] = [""] * len(state_ev)
    state_ev["total_vehicles"] = [
        int(float(v)) if v != "" else None for v in state_ev["total_vehicles"]
    ]
    population = _read_raw_csv(raw_dir / "wa_ofm_county_population.csv")
    for column in ("pop_2020", "pop_2023", "pop_2024", "pop_2025", "pop_2026"):
        population[column] = _to_int(population[column])
    geojson = json.loads((raw_dir / "wa_county_boundaries.geojson").read_text())
    counties = parse_county_boundaries(geojson)

    latest_date = str(county_ev["date"].max())
    latest = county_ev[county_ev["date"] == latest_date].copy()
    boundary_names = {c.name for c in counties}
    dol_names = set(latest["county"])
    ofm_names = set(population["county"])
    if not (boundary_names == dol_names == ofm_names) or len(boundary_names) != 39:
        raise ValueError(
            "county name mismatch across sources: "
            f"boundaries-only={sorted(boundary_names - dol_names - ofm_names)}, "
            f"dol-only={sorted(dol_names - boundary_names)}, "
            f"ofm-only={sorted(ofm_names - boundary_names)}"
        )

    # --- station -> county assignment (point-in-polygon, plan 4.1) ---
    assignments = [
        assign_county(float(row.longitude), float(row.latitude), counties)
        for row in stations_raw.itertuples(index=False)
    ]
    stations_raw["county"] = [a.county or "" for a in assignments]
    stations_raw["assigned_by_nearest"] = [a.assigned_by_nearest for a in assignments]
    nearest_count = sum(1 for a in assignments if a.assigned_by_nearest)
    unassigned = [a for a in assignments if a.county is None]
    multi_hit_count = sum(1 for a in assignments if a.polygon_hits > 1)

    stations_with_county = pd.DataFrame(
        {
            "station_id": stations_raw["station_id"],
            "city": stations_raw["city"],
            "latitude": stations_raw["latitude"],
            "longitude": stations_raw["longitude"],
            "open_date": stations_raw["open_date"],
            "ports_total": stations_raw["ports_total"],
            "ports_dcfc": stations_raw["ports_dcfc"],
            "is_dcfc": stations_raw["ports_dcfc"] > 0,
            "county": stations_raw["county"],
            "assigned_by_nearest": stations_raw["assigned_by_nearest"],
        }
    ).sort_values("station_id")

    total_stations = len(stations_raw)
    total_ports = int(stations_raw["ports_total"].sum())
    total_dcfc_ports = int(stations_raw["ports_dcfc"].sum())
    unassigned_ports = int(
        stations_raw.loc[stations_raw["county"] == "", "ports_total"].sum()
    )

    # --- county coverage (plan 4.2) ---
    assigned = stations_raw[stations_raw["county"] != ""]
    by_county = assigned.groupby("county").agg(
        stations=("station_id", "count"),
        public_ports=("ports_total", "sum"),
        ports_l1=("ports_l1", "sum"),
        ports_l2=("ports_l2", "sum"),
        ports_dcfc=("ports_dcfc", "sum"),
    )
    geoid_by_name = {c.name: c.geoid for c in counties}
    latest_indexed = latest.set_index("county")
    pop_indexed = population.set_index("county")
    coverage_records: list[dict[str, Any]] = []
    for name in sorted(boundary_names):
        agg = by_county.loc[name] if name in by_county.index else None
        ports = int(agg["public_ports"]) if agg is not None else 0
        dcfc = int(agg["ports_dcfc"]) if agg is not None else 0
        ev_row = latest_indexed.loc[name]
        ev_total = int(ev_row["ev_total"])
        bev = int(ev_row["bev"])
        pop_2026 = int(pop_indexed.loc[name, "pop_2026"])
        coverage_records.append(
            {
                "county": name,
                "geoid": geoid_by_name[name],
                "stations": int(agg["stations"]) if agg is not None else 0,
                "public_ports": ports,
                "ports_l1": int(agg["ports_l1"]) if agg is not None else 0,
                "ports_l2": int(agg["ports_l2"]) if agg is not None else 0,
                "ports_dcfc": dcfc,
                "dcfc_share_pct": ratio_per(dcfc, ports, 100.0),
                "ev_total": ev_total,
                "bev": bev,
                "phev": int(ev_row["phev"]),
                "total_vehicles": int(ev_row["total_vehicles"]),
                "ev_share_pct": ratio_per(
                    ev_total, int(ev_row["total_vehicles"]), 100.0
                ),
                "population_2026": pop_2026,
                "ports_per_1000_ev": ratio_per(ports, ev_total, 1000.0),
                "ev_per_port": ratio_per(ev_total, ports, 1.0),
                "dcfc_ports_per_1000_bev": ratio_per(dcfc, bev, 1000.0),
                "ports_per_100k_pop": ratio_per(ports, pop_2026, 100000.0),
                "small_ev_base": ev_total < 1000,
            }
        )
    ratios = [
        float(r["ports_per_1000_ev"])
        for r in coverage_records
        if r["ports_per_1000_ev"] is not None
    ]
    benchmark = float(statistics.median(ratios))
    ratios_large = [
        float(r["ports_per_1000_ev"])
        for r in coverage_records
        if r["ports_per_1000_ev"] is not None and not r["small_ev_base"]
    ]
    benchmark_excl_small = float(statistics.median(ratios_large))

    state_latest = state_ev[state_ev["date"] == state_ev["date"].max()].iloc[0]
    state_ev_latest = int(state_latest["ev_total"])
    aggregate_ratio = 1000.0 * total_ports / state_ev_latest
    for record in coverage_records:
        record["benchmark_ports_per_1000_ev"] = benchmark
        record["shortfall_ports"] = shortfall_ports(
            record["ev_total"], record["public_ports"], benchmark
        )
        record["shortfall_ports_aggregate_benchmark"] = shortfall_ports(
            record["ev_total"], record["public_ports"], aggregate_ratio
        )
    coverage_columns = [
        "county",
        "geoid",
        "stations",
        "public_ports",
        "ports_l1",
        "ports_l2",
        "ports_dcfc",
        "dcfc_share_pct",
        "ev_total",
        "bev",
        "phev",
        "total_vehicles",
        "ev_share_pct",
        "population_2026",
        "ports_per_1000_ev",
        "ev_per_port",
        "dcfc_ports_per_1000_bev",
        "ports_per_100k_pop",
        "benchmark_ports_per_1000_ev",
        "shortfall_ports",
        "shortfall_ports_aggregate_benchmark",
        "small_ev_base",
    ]
    county_coverage = pd.DataFrame.from_records(coverage_records)[coverage_columns]

    # --- priority composite (plan 4.2) ---
    latest_year, latest_month = int(latest_date[:4]), int(latest_date[5:7])
    earlier_year, earlier_month = _add_months(latest_year, latest_month, -36)
    earlier_prefix = f"{earlier_year:04d}-{earlier_month:02d}"
    earlier = county_ev[county_ev["date"].str.startswith(earlier_prefix)].set_index(
        "county"
    )
    cagrs: dict[str, float | None] = {}
    for record in coverage_records:
        name = record["county"]
        base = int(earlier.loc[name, "ev_total"]) if name in earlier.index else 0
        cagrs[name] = ev_cagr(record["ev_total"], base, years=3.0)
    priority = priority_composite(
        names=[r["county"] for r in coverage_records],
        shortfalls=[float(r["shortfall_ports"]) for r in coverage_records],
        ports_per_1000_ev=[r["ports_per_1000_ev"] for r in coverage_records],
        ev_cagrs=[cagrs[r["county"]] for r in coverage_records],
        dcfc_per_1000_bev=[r["dcfc_ports_per_1000_bev"] for r in coverage_records],
    )
    ranking_records: list[dict[str, Any]] = []
    for i, record in enumerate(coverage_records):
        cagr = cagrs[record["county"]]
        ranking_records.append(
            {
                "priority_rank": priority.ranks[i],
                "county": record["county"],
                "priority_score": priority.scores[i],
                "pct_shortfall": priority.pct_shortfall[i],
                "pct_inverse_coverage": priority.pct_inverse_coverage[i],
                "pct_ev_cagr_36m": priority.pct_ev_cagr_36m[i],
                "pct_inverse_dcfc_coverage": priority.pct_inverse_dcfc_coverage[i],
                "shortfall_ports": record["shortfall_ports"],
                "ports_per_1000_ev": record["ports_per_1000_ev"],
                "ev_cagr_36m_pct": None if cagr is None else 100.0 * cagr,
                "dcfc_ports_per_1000_bev": record["dcfc_ports_per_1000_bev"],
                "ev_total": record["ev_total"],
                "small_ev_base": record["small_ev_base"],
                "priority_rank_no_cagr": priority.ranks_no_cagr[i],
            }
        )
    county_priority = (
        pd.DataFrame.from_records(ranking_records)
        .sort_values("priority_rank")
        .reset_index(drop=True)
    )

    # --- state monthly series with county-sum reconciliation ---
    county_sum = county_ev.groupby("date")["ev_total"].sum()
    state_records: list[dict[str, Any]] = []
    for row in state_ev.itertuples(index=False):
        summed = int(county_sum.loc[row.date]) if row.date in county_sum.index else 0
        state_records.append(
            {
                "date": row.date,
                "bev": int(row.bev),
                "phev": int(row.phev),
                "ev_total": int(row.ev_total),
                "total_vehicles": row.total_vehicles,
                "county_sum_ev_total": summed,
                "county_vs_state_gap_pct": (
                    100.0 * (int(row.ev_total) - summed) / int(row.ev_total)
                ),
            }
        )
    state_monthly = pd.DataFrame.from_records(state_records)

    # --- holdout + forecast (plan 4.3) ---
    y = state_monthly["ev_total"].to_numpy(dtype=float)
    dates = list(state_monthly["date"])
    start_month = int(dates[0][5:7])
    train_mask = [d <= HOLDOUT_TRAIN_END for d in dates]
    n_train = sum(train_mask)
    y_train, y_test = y[:n_train], y[n_train:]
    test_dates = dates[n_train:]
    predictions = {
        model: forecast_model(model, y_train, len(y_test), start_month)
        for model in MODEL_ORDER
    }
    metrics_by_model = {
        model: regression_metrics(y_test, predictions[model]) for model in MODEL_ORDER
    }
    winner = pick_winner(
        {model: metrics_by_model[model]["wape_pct"] for model in MODEL_ORDER}
    )
    holdout_metrics = pd.DataFrame.from_records(
        [
            {
                "model": model,
                **metrics_by_model[model],
                "is_winner": model == winner,
            }
            for model in MODEL_ORDER
        ]
    ).sort_values("wape_pct")
    holdout_predictions = pd.DataFrame(
        {
            "date": test_dates,
            "actual_ev_total": [int(v) for v in y_test],
            "pred_naive": predictions["naive"],
            "pred_seasonal_naive": predictions["seasonal_naive"],
            "pred_log_trend": predictions["log_trend"],
            "pred_ridge_fourier": predictions["ridge_fourier"],
        }
    )

    sigma = float(np.std(y_test - predictions[winner], ddof=1))
    ports_per_ev = total_ports / state_ev_latest
    forecast = forecast_model(winner, y, FORECAST_HORIZON, start_month)
    half80 = interval_half_widths(sigma, FORECAST_HORIZON, 1.2816)
    half95 = interval_half_widths(sigma, FORECAST_HORIZON, 1.9600)
    forecast_records: list[dict[str, Any]] = []
    for step in range(FORECAST_HORIZON):
        year, month = _add_months(latest_year, latest_month, step + 1)
        needed = ports_needed(float(forecast[step]), ports_per_ev)
        forecast_records.append(
            {
                "date": _month_end(year, month).isoformat(),
                "horizon_months": step + 1,
                "ev_forecast": float(forecast[step]),
                "ev_lower_80": max(0.0, float(forecast[step] - half80[step])),
                "ev_upper_80": float(forecast[step] + half80[step]),
                "ev_lower_95": max(0.0, float(forecast[step] - half95[step])),
                "ev_upper_95": float(forecast[step] + half95[step]),
                "ports_needed_hold_ratio": needed,
                "additional_ports_needed": needed - total_ports,
            }
        )
    ev_forecast = pd.DataFrame.from_records(forecast_records)

    county_series = state_monthly["county_sum_ev_total"].to_numpy(dtype=float)
    sensitivity_variants: list[tuple[str, np.ndarray, tuple[int, int]]] = [
        ("main", forecast, _add_months(latest_year, latest_month, FORECAST_HORIZON)),
        (
            "exclude_last_2_months",
            forecast_model(winner, y[:-2], FORECAST_HORIZON, start_month),
            _add_months(latest_year, latest_month, FORECAST_HORIZON - 2),
        ),
        (
            "county_sum_series",
            forecast_model(winner, county_series, FORECAST_HORIZON, start_month),
            _add_months(latest_year, latest_month, FORECAST_HORIZON),
        ),
    ]
    main_end = float(forecast[-1])
    sensitivity_records: list[dict[str, Any]] = []
    for variant, values, (year, month) in sensitivity_variants:
        end_value = float(values[-1])
        sensitivity_records.append(
            {
                "variant": variant,
                "winner_model": winner,
                "forecast_end_date": _month_end(year, month).isoformat(),
                "ev_forecast_end": end_value,
                "diff_vs_main_pct": 100.0 * (end_value - main_end) / main_end,
                "ports_needed_end": ports_needed(end_value, ports_per_ev),
            }
        )
    forecast_sensitivity = pd.DataFrame.from_records(sensitivity_records)

    # --- annual trajectory (survivor-biased open dates) ---
    open_dates = [d for d in stations_raw["open_date"] if d]
    missing_open = total_stations - len(open_dates)
    ports_by_open = stations_raw[stations_raw["open_date"] != ""]
    state_by_date = {r["date"]: r["ev_total"] for r in state_records}
    trajectory_records: list[dict[str, Any]] = []
    periods = [(year, 12) for year in range(2017, 2026)] + [(latest_year, latest_month)]
    for year, month in periods:
        period_end = _month_end(year, month).isoformat()
        opened = ports_by_open[ports_by_open["open_date"] <= period_end]
        cumulative = int(opened["ports_total"].sum())
        in_year = opened[opened["open_date"].str.startswith(f"{year:04d}-")]
        ev_at = state_by_date.get(period_end)
        trajectory_records.append(
            {
                "period_end": period_end,
                "cumulative_ports_open_survivor": cumulative,
                "ports_opened_in_year_survivor": int(in_year["ports_total"].sum()),
                "state_ev_total": ev_at,
                "ports_per_1000_ev_state": (
                    None if ev_at is None else 1000.0 * cumulative / ev_at
                ),
            }
        )
    annual_trajectory = pd.DataFrame.from_records(trajectory_records)

    pace_years = [
        int(
            annual_trajectory.loc[
                annual_trajectory["period_end"] == f"{year}-12-31",
                "ports_opened_in_year_survivor",
            ].iloc[0]
        )
        for year in (2023, 2024, 2025)
    ]
    ytd_opened = int(trajectory_records[-1]["ports_opened_in_year_survivor"])
    summary: dict[str, Any] = {
        "latest_month": latest_date,
        "total_stations": total_stations,
        "total_ports": total_ports,
        "total_dcfc_ports": total_dcfc_ports,
        "nearest_assigned_stations": nearest_count,
        "unassigned_stations": len(unassigned),
        "unassigned_ports": unassigned_ports,
        "multi_hit_stations": multi_hit_count,
        "missing_open_date_stations": missing_open,
        "benchmark_ports_per_1000_ev_median": benchmark,
        "benchmark_median_excl_small_ev_base": benchmark_excl_small,
        "state_aggregate_ports_per_1000_ev": aggregate_ratio,
        "county_sum_ev_latest": int(latest["ev_total"].sum()),
        "state_ev_latest": state_ev_latest,
        "winner_model": winner,
        "holdout_train_months": n_train,
        "holdout_test_months": len(y_test),
        "residual_sigma": sigma,
        "ports_per_ev_state_aggregate": ports_per_ev,
        "additions_pace_2023_2025_ports_per_year": float(np.mean(pace_years)),
        "additions_by_year_2023_2025": pace_years,
        "additions_latest_year_ytd": ytd_opened,
        "additions_latest_year_annualised": ytd_opened / latest_month * 12.0,
        "priority_spearman_no_cagr": priority.spearman_no_cagr,
        "priority_top10_overlap_no_cagr": priority.top10_overlap_no_cagr,
    }
    frames = {
        "county_coverage.csv": county_coverage,
        "county_priority_ranking.csv": county_priority,
        "stations_with_county.csv": stations_with_county,
        "state_ev_monthly.csv": state_monthly,
        "holdout_metrics.csv": holdout_metrics,
        "holdout_predictions.csv": holdout_predictions,
        "ev_forecast_24m.csv": ev_forecast,
        "forecast_sensitivity.csv": forecast_sensitivity,
        "annual_ports_trajectory.csv": annual_trajectory,
    }
    return frames, summary


def write_processed(frames: dict[str, pd.DataFrame], output_dir: Path) -> None:
    for name in PROCESSED_FILES:
        write_frame(frames[name], output_dir / name, FLOAT_FORMATS[name])


def run_offline(output_dir: Path | None = None) -> dict[str, pd.DataFrame]:
    """Rebuild processed CSVs from committed raw; never touches provenance."""
    frames, summary = build_processed(RAW_DIR)
    write_processed(frames, output_dir or PROCESSED_DIR)
    print(
        f"offline rebuild: {summary['total_stations']} stations, "
        f"{summary['total_ports']} ports, latest month {summary['latest_month']}"
    )
    return frames


# ---------------------------------------------------------------------------
# Live fetch (once; endpoints verbatim from plan section 3)
# ---------------------------------------------------------------------------


def fetch_afdc(
    api_key: str, refresh: bool = False
) -> tuple[pd.DataFrame, list[dict[str, Any]], int]:
    """Paginate AFDC CSV pages, caching each raw page; dedupe by ID."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    all_rows: list[dict[str, str]] = []
    page_records: list[dict[str, Any]] = []
    offset = 0
    while True:
        params = {
            "api_key": api_key,
            "fuel_type": "ELEC",
            "state": "WA",
            "access": "public",
            "status": "E",
            "limit": AFDC_PAGE_LIMIT,
            "offset": offset,
        }
        page_path = RAW_DIR / f"afdc_page_{offset:04d}.csv"
        if page_path.exists() and not refresh:
            content = page_path.read_bytes()
            print(f"AFDC offset {offset}: cached page reused")
        else:
            response = _get_with_retry(AFDC_URL, params)
            content = response.content
            page_path.write_bytes(content)
        rows = list(csv.DictReader(io.StringIO(content.decode("utf-8"))))
        page_records.append(
            {
                "file": page_path.name,
                "offset": offset,
                "rows": len(rows),
                "bytes": len(content),
                "sha256": hashlib.sha256(content).hexdigest(),
            }
        )
        print(f"AFDC offset {offset}: {len(rows)} rows")
        all_rows.extend(rows)
        if len(rows) < AFDC_PAGE_LIMIT:
            break
        offset += AFDC_PAGE_LIMIT
        if offset > 10000:
            raise FetchError("AFDC pagination did not terminate by offset 10000")
        time.sleep(1.5)
    frame, duplicates = slim_afdc_rows(all_rows)
    return frame, page_records, duplicates


def fetch_json(url: str, params: dict[str, Any]) -> Any:
    response = _get_with_retry(url, params)
    return response.json()


def run_live(refresh: bool = False) -> dict[str, pd.DataFrame]:
    api_key = os.environ.get("NREL_API_KEY") or "DEMO_KEY"
    fetched_at = datetime.now(UTC).isoformat()
    stations, page_records, duplicates = fetch_afdc(api_key, refresh=refresh)

    county_rows = fetch_json(
        DOL_COUNTY_URL,
        {
            "$select": (
                "date,county,"
                "sum(battery_electric_vehicles_bevs_) as bev,"
                "sum(plug_in_hybrid_electric_vehicles_phevs_) as phev,"
                "sum(electric_vehicle_ev_total) as ev_total,"
                "sum(total_vehicles) as total_vehicles"
            ),
            "$where": "state='WA'",
            "$group": "date,county",
            "$order": "date,county",
            "$limit": 50000,
        },
    )
    state_rows = fetch_json(DOL_STATE_URL, {"$order": "date", "$limit": 500})
    ofm_rows = fetch_json(
        OFM_URL,
        {
            "$select": "county,jurisdiction,pop_2020,pop_2023,pop_2024,pop_2025,pop_2026",
            "$where": "jurisdiction=county||' County'",
            "$limit": 50,
        },
    )
    tiger_response = _get_with_retry(
        TIGERWEB_URL,
        {
            "where": "STATE='53'",
            "outFields": "NAME,GEOID",
            "returnGeometry": "true",
            "f": "geojson",
            "maxAllowableOffset": 0.01,
            "geometryPrecision": 4,
        },
    )
    geojson = tiger_response.json()
    if len(geojson.get("features", [])) != 39:
        raise FetchError(
            f"TIGERweb returned {len(geojson.get('features', []))} features, "
            "expected 39"
        )

    county_ev = parse_dol_county(county_rows)
    state_ev = parse_dol_state(state_rows)
    population = parse_ofm_population(ofm_rows)
    if len(population) != 39:
        raise FetchError(f"OFM returned {len(population)} county rows, expected 39")

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    write_frame(
        stations,
        RAW_DIR / "afdc_wa_public_stations.csv",
        {"latitude": ".6f", "longitude": ".6f"},
    )
    write_frame(county_ev, RAW_DIR / "wa_dol_ev_by_county_monthly.csv", {})
    state_raw = state_ev
    if state_ev["total_vehicles"].isna().all():
        state_raw = state_ev.drop(columns=["total_vehicles"])
    write_frame(state_raw, RAW_DIR / "wa_dol_ev_state_monthly.csv", {})
    write_frame(population, RAW_DIR / "wa_ofm_county_population.csv", {})
    (RAW_DIR / "wa_county_boundaries.geojson").write_bytes(tiger_response.content)

    frames, summary = build_processed(RAW_DIR)
    write_processed(frames, PROCESSED_DIR)

    confirmed = sorted(d for d in stations["date_last_confirmed"] if d)
    fetch_date = fetched_at[:10]
    stale_cutoff = (
        date.fromisoformat(fetch_date) - pd.Timedelta(days=365).to_pytimedelta()
    ).isoformat()
    provenance: dict[str, Any] = {
        "synthetic": False,
        "fetched_at_utc": fetched_at,
        "geography": "Washington state, 39 counties",
        "latest_ev_month": summary["latest_month"],
        "sources": {
            "afdc_stations": {
                "url": (
                    f"{AFDC_URL}?api_key=REDACTED&fuel_type=ELEC&state=WA"
                    "&access=public&status=E&limit=200&offset={0,200,...}"
                ),
                "key": "NREL_API_KEY env var if set, else public DEMO_KEY",
                "attribution": (
                    "U.S. Department of Energy, Alternative Fuels Data "
                    "Center (AFDC), via NLR"
                ),
                "pages": page_records,
                "stations_after_dedupe": summary["total_stations"],
                "duplicate_station_ids_dropped": duplicates,
                "public_ports_total": summary["total_ports"],
                "dcfc_ports_total": summary["total_dcfc_ports"],
                "blank_port_counts_treated_as_zero": True,
                "missing_open_date_stations": summary["missing_open_date_stations"],
                "date_last_confirmed": {
                    "missing": int(len(stations) - len(confirmed)),
                    "earliest": confirmed[0] if confirmed else None,
                    "median": (confirmed[len(confirmed) // 2] if confirmed else None),
                    "latest": confirmed[-1] if confirmed else None,
                    "share_older_than_1_year_pct": (
                        round(
                            100.0
                            * sum(1 for d in confirmed if d < stale_cutoff)
                            / len(confirmed),
                            2,
                        )
                        if confirmed
                        else None
                    ),
                },
            },
            "wa_dol_ev_by_county": {
                "url": (
                    f"{DOL_COUNTY_URL}?$select=date,county,sum(...) as bev/phev/"
                    "ev_total/total_vehicles&$where=state='WA'"
                    "&$group=date,county&$order=date,county&$limit=50000"
                ),
                "dataset": "3d5d-sdqb",
                "licence": "ODbL 1.0",
                "attribution": "Washington State Department of Licensing",
                "rows": len(county_ev),
            },
            "wa_dol_ev_state": {
                "url": f"{DOL_STATE_URL}?$order=date&$limit=500",
                "dataset": "d886-d5q2",
                "licence": "ODbL 1.0",
                "attribution": "Washington State Department of Licensing",
                "rows": len(state_ev),
            },
            "wa_ofm_population": {
                "url": (
                    f"{OFM_URL}?$select=county,jurisdiction,pop_2020,pop_2023,"
                    "pop_2024,pop_2025,pop_2026"
                    "&$where=jurisdiction=county||' County'&$limit=50"
                ),
                "dataset": "2hia-rqet",
                "licence": "Public Domain",
                "attribution": "Washington State Office of Financial Management",
                "rows": len(population),
                "denominator": "pop_2026 (April 1 estimate)",
            },
            "census_tigerweb_boundaries": {
                "url": (
                    f"{TIGERWEB_URL}?where=STATE='53'&outFields=NAME,GEOID"
                    "&returnGeometry=true&f=geojson&maxAllowableOffset=0.01"
                    "&geometryPrecision=4"
                ),
                "attribution": "U.S. Census Bureau (TIGERweb)",
                "features": 39,
                "bytes": len(tiger_response.content),
                "sha256": hashlib.sha256(tiger_response.content).hexdigest(),
            },
        },
        "county_assignment": {
            "method": (
                "ray-casting point-in-polygon; zero-hit stations assigned "
                "to nearest county by vertex haversine only if <= 5 km, "
                "flagged assigned_by_nearest"
            ),
            "nearest_assigned_stations": summary["nearest_assigned_stations"],
            "unassigned_stations_over_5km": summary["unassigned_stations"],
            "unassigned_ports": summary["unassigned_ports"],
            "multi_polygon_hit_stations": summary["multi_hit_stations"],
        },
        "ev_reconciliation_latest_month": {
            "county_sum_ev_total": summary["county_sum_ev_latest"],
            "state_file_ev_total": summary["state_ev_latest"],
            "gap_pct_of_state": round(
                100.0
                * (summary["state_ev_latest"] - summary["county_sum_ev_latest"])
                / summary["state_ev_latest"],
                2,
            ),
            "note": (
                "County denominators use the county file; the state "
                "forecast series uses the state file. Never mixed."
            ),
        },
        "derived_headlines": {
            key: summary[key]
            for key in (
                "benchmark_ports_per_1000_ev_median",
                "benchmark_median_excl_small_ev_base",
                "state_aggregate_ports_per_1000_ev",
                "winner_model",
                "holdout_train_months",
                "holdout_test_months",
                "additions_pace_2023_2025_ports_per_year",
                "additions_by_year_2023_2025",
                "additions_latest_year_ytd",
                "additions_latest_year_annualised",
                "priority_spearman_no_cagr",
                "priority_top10_overlap_no_cagr",
            )
        },
        "caveats": [
            (
                "Coverage is not demand met: no utilisation, pricing, "
                "reliability, queueing, home/workplace charging or corridor "
                "through-traffic in any source."
            ),
            (
                "Open-date history is survivor-biased: the API lists "
                "stations open today, so cumulative ports by open date is "
                "a lower bound on the historical fleet."
            ),
            (
                "Registered EVs are garaging-address counts, not where "
                "charging happens; PHEVs rarely DC-charge."
            ),
        ],
    }
    DATA_SOURCE.write_text(json.dumps(provenance, indent=2) + "\n", encoding="utf-8")
    print(
        f"live fetch complete: {summary['total_stations']} stations, "
        f"{summary['total_ports']} ports, latest month {summary['latest_month']}, "
        f"winner {summary['winner_model']}"
    )
    return frames


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--offline",
        "--use-cache",
        action="store_true",
        dest="offline",
        help="rebuild processed CSVs from committed raw data, no network",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="write processed CSVs here instead of data/processed",
    )
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="ignore cached AFDC pages and refetch them live",
    )
    args = parser.parse_args(argv)
    if args.offline:
        run_offline(args.output_dir)
    else:
        if args.output_dir is not None:
            parser.error("--output-dir is only supported with --offline")
        run_live(refresh=args.refresh)
    return 0


if __name__ == "__main__":
    sys.exit(main())
