"""Pipeline aggregation tests (DST, timezone trap) + committed schema."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.data_pipeline import (
    _expected_berlin_hours,
    aggregate_smard_daily,
    aggregate_weather_daily,
    complete_analysis_window,
    parse_openmeteo_hourly,
    parse_smard_series,
    synthetic_inputs,
)

ROOT = Path(__file__).resolve().parent.parent


def test_expected_berlin_hours_dst() -> None:
    assert _expected_berlin_hours(pd.Timestamp("2024-03-31")) == 23
    assert _expected_berlin_hours(pd.Timestamp("2024-10-27")) == 25
    assert _expected_berlin_hours(pd.Timestamp("2024-06-15")) == 24


def test_smard_daily_aggregation_dst_day() -> None:
    # Berlin 2024-03-31 has 23 hours: 2024-03-30 23:00 UTC onwards.
    timestamps = pd.date_range("2024-03-30 23:00", periods=23, freq="h", tz="UTC")
    hourly = pd.DataFrame(
        {"timestamp_utc": timestamps, "generation_mwh": np.full(23, 100.0)}
    )
    hourly.loc[12, "generation_mwh"] = 500.0
    daily = aggregate_smard_daily(hourly)
    assert len(daily) == 1
    row = daily.iloc[0]
    assert row["date"] == pd.Timestamp("2024-03-31")
    assert row["hours"] == 23
    assert row["generation_mwh"] == pytest.approx(22 * 100.0 + 500.0)
    assert row["peak_mw"] == pytest.approx(500.0)


def test_weather_daily_radiation_and_daytime_cloud() -> None:
    # One full Berlin summer day: 2024-06-14 22:00 UTC = 2024-06-15 00:00 CEST.
    timestamps = pd.date_range("2024-06-14 22:00", periods=24, freq="h", tz="UTC")
    radiation = np.zeros(24)
    radiation[6:18] = 500.0  # 12 daylight hours
    cloud = np.full(24, 90.0)
    cloud[6:18] = 30.0
    hourly = pd.DataFrame(
        {
            "timestamp_utc": timestamps,
            "city": "Munich",
            "shortwave_radiation_w_m2": radiation,
            "cloud_cover_pct": cloud,
            "temperature_2m_c": np.full(24, 20.0),
        }
    )
    daily = aggregate_weather_daily(hourly)
    assert len(daily) == 1
    row = daily.iloc[0]
    assert row["date"] == pd.Timestamp("2024-06-15")
    assert row["radiation_kwh_m2_day"] == pytest.approx(12 * 500.0 / 1000.0)
    assert row["daytime_cloud_pct"] == pytest.approx(30.0)  # daylight only
    assert row["temp_mean_c"] == pytest.approx(20.0)


def test_weather_incomplete_day_dropped() -> None:
    timestamps = pd.date_range("2024-06-14 22:00", periods=24, freq="h", tz="UTC")
    hourly = pd.DataFrame(
        {
            "timestamp_utc": timestamps,
            "city": "Berlin",
            "shortwave_radiation_w_m2": np.full(24, 100.0),
            "cloud_cover_pct": np.full(24, 50.0),
            "temperature_2m_c": np.full(24, 15.0),
        }
    )
    hourly.loc[3, "temperature_2m_c"] = np.nan
    assert len(aggregate_weather_daily(hourly)) == 0


def test_summer_peak_lands_13_berlin() -> None:
    # Radiation peak at 11:00 UTC in June is 13:00 CEST, not 12:00:
    # the verified Open-Meteo fixed-offset trap this pipeline avoids.
    payload = {
        "hourly": {
            "time": ["2025-06-15T11:00"],
            "shortwave_radiation": [805.0],
            "cloud_cover": [5.0],
            "temperature_2m": [28.0],
        }
    }
    frame = parse_openmeteo_hourly("Munich", payload)
    berlin_hour = frame["timestamp_utc"].dt.tz_convert("Europe/Berlin").dt.hour.iloc[0]
    assert berlin_hour == 13


def test_parse_smard_series_drops_nulls() -> None:
    payload = {"series": [[1000, 10.5], [2000, None], [3000, 12.0]]}
    assert parse_smard_series(payload) == [(1000, 10.5), (3000, 12.0)]


def test_complete_window_trims_to_both_sources() -> None:
    days = pd.date_range("2024-01-01", periods=5, freq="D")
    smard = pd.DataFrame({"date": days, "hours": [24] * 5})
    weather = pd.DataFrame(
        [
            {"date": day, "city": city}
            for day in days[:3]
            for city in ("Hamburg", "Berlin", "Cologne", "Frankfurt", "Munich")
        ]
    )
    start, end = complete_analysis_window(smard, weather)
    assert start == date(2024, 1, 1)
    assert end == date(2024, 1, 3)


def test_synthetic_inputs_are_labelled_shape() -> None:
    smard, weather = synthetic_inputs(date(2024, 1, 31), seed=42)
    assert set(weather["city"]) == {
        "Hamburg",
        "Berlin",
        "Cologne",
        "Frankfurt",
        "Munich",
    }
    assert (smard["generation_mwh"] > 0).all()


def test_committed_daily_schema_and_window(daily: pd.DataFrame) -> None:
    expected = {
        "date",
        "generation_mwh",
        "generation_gwh",
        "peak_mw",
        "peak_hour_berlin",
        "hours",
        "p99_hourly_mw_trailing365",
        "cf_proxy",
        "radiation_kwh_m2_day_5city_mean",
        "daytime_cloud_pct_5city_mean",
        "temp_mean_c_5city_mean",
    }
    assert expected <= set(daily.columns)
    assert daily["date"].min() == pd.Timestamp("2024-01-01")
    assert daily["date"].is_monotonic_increasing
    assert daily["date"].diff().dropna().eq(pd.Timedelta(days=1)).all()
    assert set(daily["hours"]) <= {23, 24, 25}
    assert daily["cf_proxy"].between(0, 1).all()
    assert (daily["generation_gwh"] > 0).all()


def test_committed_city_yield_schema(city_yield: pd.DataFrame) -> None:
    assert set(city_yield["city"]) == {
        "Hamburg",
        "Berlin",
        "Cologne",
        "Frankfurt",
        "Munich",
    }
    recomputed = city_yield["radiation_kwh_m2_day"] * 0.80
    assert np.allclose(recomputed, city_yield["yield_kwh_per_kwp_day_pr080"], atol=1e-5)


def test_data_source_provenance() -> None:
    source = json.loads((ROOT / "data" / "data_source.json").read_text())
    assert source["synthetic"] is False
    assert source["smard"]["filter"] == 4068
    assert source["analysis_window_berlin"]["start"] == "2024-01-01"
    for city in ("Hamburg", "Berlin", "Cologne", "Frankfurt", "Munich"):
        entry = source["openmeteo"]["cities"][city]
        assert "timezone=UTC" in entry["url"]
        assert len(entry["raw_cache_sha256"]) == 64
    for check in source["smard"]["day_block_crosscheck"]:
        assert abs(check["difference_pct"]) < 0.1


def test_committed_data_size_rule() -> None:
    committed = [
        path
        for path in (ROOT / "data").rglob("*")
        if path.is_file() and not path.name.startswith("openmeteo_hourly_")
    ]
    assert committed
    for path in committed:
        assert path.stat().st_size < 1_000_000, path
    assert sum(path.stat().st_size for path in committed) < 5_000_000


def test_build_processed_from_synthetic_inputs() -> None:
    from src.data_pipeline import PROCESSED_FILES, build_processed

    smard, weather = synthetic_inputs(date(2025, 6, 30), seed=42)
    frames = build_processed(smard, weather)
    assert set(frames) == set(PROCESSED_FILES)
    assert len(frames["daily_solar.csv"]) == 547
    assert frames["holdout_metrics.csv"]["is_winner"].sum() == 1


def test_fetch_smard_hourly_parses_blocks(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import src.data_pipeline as pipeline

    start_ms = int(pd.Timestamp("2023-01-01", tz="Europe/Berlin").timestamp() * 1000)

    def fake_get_json(url: str) -> dict[str, object]:
        if "index_hour" in url:
            return {"timestamps": [start_ms]}
        return {
            "series": [
                [start_ms, 100.0],
                [start_ms + 3600_000, None],
                [start_ms + 2 * 3600_000, 120.0],
            ]
        }

    monkeypatch.setattr(pipeline, "_get_json", fake_get_json)
    frame = pipeline.fetch_smard_hourly(date(2023, 1, 2))
    assert frame["generation_mwh"].tolist() == [100.0, 120.0]


def test_fetch_openmeteo_caches_and_parses(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import json as json_module

    import src.data_pipeline as pipeline

    class FakeResponse:
        content = json_module.dumps(
            {
                "latitude": 53.53,
                "longitude": 9.98,
                "elevation": 3.0,
                "hourly": {
                    "time": ["2023-12-31T23:00"],
                    "shortwave_radiation": [0.0],
                    "cloud_cover": [80.0],
                    "temperature_2m": [4.0],
                },
            }
        ).encode()

        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict[str, object]:
            result: dict[str, object] = json_module.loads(self.content)
            return result

    monkeypatch.setattr(pipeline, "RAW_DIR", tmp_path)
    monkeypatch.setattr(pipeline.requests, "get", lambda *a, **k: FakeResponse())
    frame, provenance = pipeline.fetch_openmeteo(date(2024, 1, 2))
    assert set(frame["city"]) == set(pipeline.CITIES)
    assert (tmp_path / "openmeteo_hourly_hamburg.json").exists()
    assert len(provenance["Hamburg"]["raw_cache_sha256"]) == 64
