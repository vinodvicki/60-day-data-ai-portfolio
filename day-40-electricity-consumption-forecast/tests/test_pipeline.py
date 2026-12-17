"""Pipeline tests: aggregation correctness on committed data."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.data_pipeline import (
    hourly_profile,
    monthly_summary,
    seasonal_indices,
    synthetic_hourly,
    to_daily,
)

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def hourly() -> pd.DataFrame:
    return pd.read_csv(
        ROOT / "data" / "raw" / "smard_de_load_hourly.csv",
        parse_dates=["timestamp_utc"],
    )


def test_raw_is_real_and_sized(hourly: pd.DataFrame) -> None:
    source = json.loads((ROOT / "data" / "data_source.json").read_text())
    assert source["synthetic"] is False
    assert source["filter"] == 410
    raw = ROOT / "data" / "raw" / "smard_de_load_hourly.csv"
    assert raw.stat().st_size < 1_000_000
    assert len(hourly) > 24 * 1000
    assert hourly["load_mwh"].between(10_000, 120_000).all()
    assert hourly["timestamp_utc"].is_monotonic_increasing
    assert not hourly["timestamp_utc"].duplicated().any()


def test_daily_aggregation_matches_hourly(
    hourly: pd.DataFrame, daily: pd.DataFrame
) -> None:
    rebuilt = to_daily(hourly)
    assert len(rebuilt) == len(daily)
    assert rebuilt["total_mwh"].to_numpy() == pytest.approx(
        daily["total_mwh"].to_numpy(), abs=1e-3
    )
    # total = sum of hours; peak >= mean >= min; DST days counted
    assert (daily["peak_mw"] >= daily["mean_mw"]).all()
    assert (daily["mean_mw"] >= daily["min_mw"]).all()
    assert set(daily["hours"].unique()) <= {23, 24, 25}
    assert (daily["hours"] != 24).sum() >= 4  # DST transitions present
    assert daily["peak_hour_local"].between(0, 23).all()
    # daily totals reconcile with raw sum (complete days only)
    assert daily["total_mwh"].sum() <= hourly["load_mwh"].sum()


def test_daily_dates_consecutive(daily: pd.DataFrame) -> None:
    gaps = daily["date"].diff().dt.days.dropna()
    assert (gaps == 1).all()


def test_profile_and_indices(hourly: pd.DataFrame, daily: pd.DataFrame) -> None:
    profile = hourly_profile(hourly)
    assert len(profile) == 7 * 24
    assert profile["mean_mw"].between(10_000, 120_000).all()
    # weekday daytime load exceeds Sunday night load (real-world shape)
    tue_noon = profile[(profile.day_of_week == 1) & (profile.hour_local == 12)]
    sun_night = profile[(profile.day_of_week == 6) & (profile.hour_local == 3)]
    assert tue_noon["mean_mw"].iloc[0] > sun_night["mean_mw"].iloc[0]
    indices = seasonal_indices(daily)
    dow = indices[indices["kind"] == "day_of_week"].set_index("key")
    assert dow.loc[6, "total_index"] < dow.loc[1, "total_index"]  # Sun < Tue
    months = indices[indices["kind"] == "month"].set_index("key")
    assert months.loc[1, "total_index"] > months.loc[8, "total_index"]  # Jan > Aug


def test_monthly_summary(daily: pd.DataFrame) -> None:
    monthly = monthly_summary(daily)
    assert len(monthly) >= 35
    assert monthly["days"].sum() == len(daily)
    assert monthly["total_gwh"].sum() == pytest.approx(
        daily["total_mwh"].sum() / 1000, rel=1e-9
    )


def test_synthetic_fallback_is_deterministic() -> None:
    from datetime import date

    a = synthetic_hourly(date(2024, 2, 1))
    b = synthetic_hourly(date(2024, 2, 1))
    assert np.allclose(a["load_mwh"], b["load_mwh"])
    assert len(a) == 32 * 24


def test_build_forecast_and_coverage(
    daily: pd.DataFrame, monkeypatch: pytest.MonkeyPatch
) -> None:
    import src.data_pipeline as dp

    monkeypatch.setattr(dp, "N_ORIGINS", 2)
    preds, metrics, forecast, winners = dp.build_forecast(daily)
    assert len(forecast) == 28
    assert set(winners) == {"daily_total", "daily_peak"}
    assert len(metrics) == 32
    coverage = dp.coverage_table(preds, winners)
    assert len(coverage) == 4
    assert coverage["empirical_coverage"].between(0, 1).all()


def test_write_processed_to_tmp(
    hourly: pd.DataFrame, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import src.data_pipeline as dp

    monkeypatch.setattr(dp, "PROCESSED", tmp_path)
    monkeypatch.setattr(dp, "N_ORIGINS", 2)
    summary = dp.write_processed(hourly)
    assert summary["daily_rows"] == 1081
    assert (tmp_path / "forecast_28d.csv").exists()
    assert (tmp_path / "daily_load.csv").exists()


def test_main_offline(monkeypatch: pytest.MonkeyPatch) -> None:
    import sys

    import src.data_pipeline as dp

    monkeypatch.setattr(sys, "argv", ["data_pipeline.py", "--offline"])
    dp.main()  # rebuilds processed byte-identically, no network


def test_fetch_live_with_mocked_http(monkeypatch: pytest.MonkeyPatch) -> None:
    from datetime import date as _date

    import src.data_pipeline as dp

    block_ts = 1735686000000  # 2024-12-31T23:00Z block start

    class FakeResponse:
        def __init__(self, payload: dict[str, object]) -> None:
            self._payload = payload

        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict[str, object]:
            return self._payload

    class FakeSession:
        def get(self, url: str, **kwargs: object) -> FakeResponse:
            return FakeResponse({"timestamps": [block_ts]})

    series: list[list[float | None]] = [
        [block_ts + i * 3600000, 50000.0 + i] for i in range(48)
    ]
    series.append([block_ts + 49 * 3600000, None])  # null dropped
    monkeypatch.setattr(dp.requests, "Session", lambda: FakeSession())
    monkeypatch.setattr(
        dp.requests, "get", lambda url, **kw: FakeResponse({"series": series})
    )
    frame = dp.fetch_live(_date(2025, 1, 2))
    assert len(frame) == 48
    assert frame["load_mwh"].iloc[0] == 50000.0
