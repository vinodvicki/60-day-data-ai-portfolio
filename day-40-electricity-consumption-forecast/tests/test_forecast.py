"""Unit tests for forecast models and metrics (hand-checkable values)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.forecast import (
    band_for_horizon,
    empirical_coverage,
    fit_holt_winters,
    fit_seasonal_ridge,
    forecast_model,
    holt_winters_forecast,
    interval_offsets,
    mae,
    mape,
    metric_row,
    naive_forecast,
    ridge_forecast,
    rmse,
    rolling_origin_backtest,
    seasonal_design,
    seasonal_naive_forecast,
    summarise_backtest,
    wape,
)


def test_metrics_hand_values() -> None:
    actual = np.array([100.0, 200.0, 400.0])
    predicted = np.array([110.0, 190.0, 400.0])
    assert mae(actual, predicted) == pytest.approx(20.0 / 3.0)
    assert rmse(actual, predicted) == pytest.approx(np.sqrt(200.0 / 3.0))
    assert mape(actual, predicted) == pytest.approx((10.0 + 5.0 + 0.0) / 3.0)
    assert wape(actual, predicted) == pytest.approx(20.0 / 700.0 * 100.0)
    row = metric_row(actual, predicted)
    assert row["n"] == 3.0
    assert row["bias"] == pytest.approx(0.0)


def test_naive_repeats_last_value() -> None:
    assert naive_forecast(np.array([1.0, 2.0, 9.0]), 4).tolist() == [9.0] * 4


def test_seasonal_naive_tiles_last_week() -> None:
    train = np.arange(1.0, 15.0)
    out = seasonal_naive_forecast(train, 10)
    assert out.tolist() == [8, 9, 10, 11, 12, 13, 14, 8, 9, 10]


def _weekly_series(n: int = 210) -> tuple[pd.DatetimeIndex, np.ndarray]:
    dates = pd.date_range("2024-01-01", periods=n, freq="D")
    dow_effect = np.array([0, 100, 120, 110, 90, -300, -400], dtype=float)
    y = 1000.0 + dow_effect[dates.day_of_week.to_numpy()] + np.arange(n) * 0.5
    return dates, y


def test_holt_winters_recovers_weekly_pattern() -> None:
    _, y = _weekly_series()
    fit = fit_holt_winters(y)
    pred = holt_winters_forecast(fit, 7)
    truth = y[-7:] + 3.5  # trend 0.5/day over one week
    assert np.max(np.abs(pred - truth)) < 25.0
    assert 0.0 < fit.alpha <= 0.8


def test_holt_winters_constant_series() -> None:
    fit = fit_holt_winters(np.full(70, 42.0))
    assert holt_winters_forecast(fit, 5) == pytest.approx(np.full(5, 42.0))


def test_ridge_recovers_seasonal_signal() -> None:
    dates, y = _weekly_series(730)
    fit = fit_seasonal_ridge(dates[:700], y[:700])
    pred = ridge_forecast(fit, dates[700:])
    assert mae(y[700:], pred) < 30.0  # vs naive error of hundreds


def test_seasonal_design_shape_and_holiday() -> None:
    dates = pd.DatetimeIndex(["2026-12-25", "2026-12-28", "2027-01-04"])
    x = seasonal_design(dates, dates[0])
    assert x.shape == (3, 16)
    assert x[0, -2] == 1.0  # Christmas Day fixed holiday
    assert x[0, -1] == 1.0  # Christmas period
    assert x[2, -2] == 0.0


def test_forecast_model_dispatch_and_unknown() -> None:
    dates, y = _weekly_series(140)
    future = pd.date_range(dates[-1] + pd.Timedelta(days=1), periods=14)
    for model in ("naive", "seasonal_naive", "holt_winters", "seasonal_ridge"):
        out = forecast_model(model, dates, y, future)
        assert out.shape == (14,)
        assert np.all(np.isfinite(out))
    with pytest.raises(ValueError):
        forecast_model("arima", dates, y, future)


def test_backtest_no_leakage_and_shape() -> None:
    dates, y = _weekly_series(400)
    preds = rolling_origin_backtest(dates, y, horizon=28, n_origins=4)
    assert len(preds) == 4 * 28 * 4
    assert (pd.to_datetime(preds["date"]) > pd.to_datetime(preds["origin_date"])).all()
    assert preds["horizon"].min() == 1 and preds["horizon"].max() == 28
    metrics = summarise_backtest(preds, "daily_total")
    assert len(metrics) == 16  # 4 models x 4 bands
    pooled = metrics[metrics["band"] == "all"]
    seasonal = pooled[pooled["model"] == "seasonal_naive"]["wape_pct"].iloc[0]
    naive = pooled[pooled["model"] == "naive"]["wape_pct"].iloc[0]
    assert seasonal < naive


def test_interval_offsets_and_coverage() -> None:
    dates, y = _weekly_series(400)
    preds = rolling_origin_backtest(dates, y, horizon=28, n_origins=6)
    offsets = interval_offsets(preds, "seasonal_naive", 0.80)
    assert set(offsets) == {"h1_7", "h8_14", "h15_28"}
    for lo, hi in offsets.values():
        assert lo <= hi
    coverage = empirical_coverage(preds, "seasonal_naive", 0.80)
    assert 0.6 <= coverage <= 1.0
    assert band_for_horizon(1) == "h1_7"
    assert band_for_horizon(14) == "h8_14"
    assert band_for_horizon(28) == "h15_28"
