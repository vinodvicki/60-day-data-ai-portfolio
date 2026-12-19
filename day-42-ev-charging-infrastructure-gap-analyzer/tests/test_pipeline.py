"""Pipeline parsing fixtures and committed-CSV schema checks."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.data_pipeline import (
    PROCESSED_FILES,
    normalise_county_name,
    parse_dol_state,
    parse_ofm_population,
    slim_afdc_rows,
)

ROOT = Path(__file__).resolve().parent.parent


def _afdc_row(station_id: str, l1: str, l2: str, dcfc: str) -> dict[str, str]:
    return {
        "ID": station_id,
        "Station Name": "Test Station",
        "City": "Seattle",
        "ZIP": "98101",
        "Latitude": "47.6",
        "Longitude": "-122.3",
        "Open Date": "2020-01-01",
        "EV Level1 EVSE Num": l1,
        "EV Level2 EVSE Num": l2,
        "EV DC Fast Count": dcfc,
        "EV Connector Types": "J1772",
        "EV Network": "ChargePoint Network",
        "Access Code": "public",
        "Status Code": "E",
        "Date Last Confirmed": "2026-12-19",
    }


def test_slim_afdc_blank_ports_and_dedupe() -> None:
    rows = [
        _afdc_row("1", "", "4", "2"),
        _afdc_row("1", "", "4", "2"),  # duplicate ID dropped
        _afdc_row("2", "1", "", ""),
    ]
    frame, duplicates = slim_afdc_rows(rows)
    assert duplicates == 1
    assert len(frame) == 2
    assert int(frame.loc[frame["station_id"] == 1, "ports_total"].iloc[0]) == 6
    assert int(frame.loc[frame["station_id"] == 2, "ports_total"].iloc[0]) == 1


def test_parse_dol_state_fields() -> None:
    frame = parse_dol_state(
        [
            {
                "date": "2026-11-30T00:00:00.000",
                "battery_electric_vehicle": "246636",
                "plug_in_hybrid_electric": "59025",
                "electric_vehicle_total": "305661",
            }
        ]
    )
    assert frame.iloc[0]["date"] == "2026-11-30"
    assert int(frame.iloc[0]["ev_total"]) == 305661
    assert frame.iloc[0]["total_vehicles"] is None


def test_parse_ofm_excludes_incorporated_trap() -> None:
    rows = [
        {
            "county": "King",
            "jurisdiction": "King County",
            "pop_2020": "2269675",
            "pop_2023": "2336000",
            "pop_2024": "2380000",
            "pop_2025": "2406000",
            "pop_2026": "2424700",
        },
        {
            "county": "King",
            "jurisdiction": "Incorporated King County",
            "pop_2020": "2000000",
            "pop_2023": "2050000",
            "pop_2024": "2100000",
            "pop_2025": "2140000",
            "pop_2026": "2174160",
        },
    ]
    frame = parse_ofm_population(rows)
    assert len(frame) == 1
    assert int(frame.iloc[0]["pop_2026"]) == 2424700


def test_normalise_county_name() -> None:
    assert normalise_county_name("King County") == "King"
    assert normalise_county_name("San Juan") == "San Juan"


def test_committed_raw_schemas_and_counts() -> None:
    stations = pd.read_csv(ROOT / "data/raw/afdc_wa_public_stations.csv")
    assert len(stations) == 3263
    assert stations["station_id"].is_unique
    assert int(stations["ports_total"].sum()) == 9223
    county = pd.read_csv(ROOT / "data/raw/wa_dol_ev_by_county_monthly.csv")
    assert len(county) == 4641
    assert county["county"].nunique() == 39
    state = pd.read_csv(ROOT / "data/raw/wa_dol_ev_state_monthly.csv")
    assert len(state) == 119
    population = pd.read_csv(ROOT / "data/raw/wa_ofm_county_population.csv")
    assert len(population) == 39


def test_processed_schemas() -> None:
    expected_rows = {
        "county_coverage.csv": 39,
        "county_priority_ranking.csv": 39,
        "stations_with_county.csv": 3263,
        "state_ev_monthly.csv": 119,
        "holdout_metrics.csv": 4,
        "holdout_predictions.csv": 35,
        "ev_forecast_24m.csv": 24,
        "forecast_sensitivity.csv": 3,
        "annual_ports_trajectory.csv": 10,
    }
    for name in PROCESSED_FILES:
        frame = pd.read_csv(ROOT / "data/processed" / name)
        assert len(frame) == expected_rows[name], name
    coverage = pd.read_csv(ROOT / "data/processed/county_coverage.csv")
    assert coverage["county"].is_unique
    assert coverage["benchmark_ports_per_1000_ev"].nunique() == 1


def test_no_inf_or_nan_strings_in_processed() -> None:
    for name in PROCESSED_FILES:
        text = (ROOT / "data/processed" / name).read_text()
        assert "inf" not in text.lower().replace("information", ""), name
        assert ",NaN" not in text and ",nan" not in text, name


def test_latest_month_and_reconciliation(state_monthly: pd.DataFrame) -> None:
    latest = state_monthly.sort_values("date").iloc[-1]
    assert latest["date"] == "2026-11-30"
    assert int(latest["ev_total"]) == 305661
    assert int(latest["county_sum_ev_total"]) == 296925
    assert 2.8 < float(latest["county_vs_state_gap_pct"]) < 2.9
