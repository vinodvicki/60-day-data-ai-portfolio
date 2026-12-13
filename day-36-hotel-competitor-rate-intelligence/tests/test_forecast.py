"""Forecast backtest protocol: 9 origins, winner rule, intervals (plan §2.4)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src import forecast as fc


def _series(processed: dict[str, pd.DataFrame], hotel: str) -> np.ndarray:
    monthly = processed["monthly_adr_index"]
    sub = monthly[monthly["hotel"] == hotel].sort_values("arrival_month")
    return np.asarray(sub["realised_adr"].to_numpy(dtype=float), dtype=float)


def test_backtest_protocol_shape(processed: dict[str, pd.DataFrame]) -> None:
    backtest = processed["forecast_backtest"]
    assert backtest["origin_month"].nunique() == 9
    assert min(backtest["origin_month"].unique()) == "2016-08"
    assert max(backtest["origin_month"].unique()) == "2017-04"
    assert set(backtest["horizon"]) == {1, 2, 3, 4}
    assert set(backtest["method"]) == {
        "seasonal_naive_drift",
        "holt_winters_log",
        "seasonal_naive",
    }
    # 9 origins x 4 horizons x 3 methods x 2 hotels
    assert len(backtest) == 216
    assert backtest["forecast_month"].max() == "2017-08"


def test_winner_rule_and_scores(processed: dict[str, pd.DataFrame]) -> None:
    scores = processed["forecast_scores"]
    pooled = scores[scores["horizon"] == "pooled"]
    assert (pooled["n_cells"] == 36).all()
    for hotel in ("Resort Hotel", "City Hotel"):
        sub = pooled[pooled["hotel"] == hotel].set_index("method")
        drift = float(sub.loc["seasonal_naive_drift", "mape_pct"])
        hw = float(sub.loc["holt_winters_log", "mape_pct"])
        expected = (
            "seasonal_naive_drift"
            if abs(drift - hw) < 0.1 or drift < hw
            else "holt_winters_log"
        )
        winner = sub[sub["is_winner"]].index.tolist()
        assert winner == [expected]
    # City is the pre-registered tie case: gap under 0.1 pp, simpler wins.
    city = pooled[pooled["hotel"] == "City Hotel"].set_index("method")
    gap = abs(
        float(city.loc["seasonal_naive_drift", "mape_pct"])
        - float(city.loc["holt_winters_log", "mape_pct"])
    )
    assert gap < 0.1


def test_forecast_monthly_scenario(processed: dict[str, pd.DataFrame]) -> None:
    forecast = processed["forecast_monthly"]
    future = forecast[forecast["is_forecast"]]
    assert set(future["month"]) == {"2017-09", "2017-10", "2017-11", "2017-12"}
    assert set(future["method"]) == {"seasonal_naive_drift", "holt_winters_log"}
    assert (future["interval_low"] < future["interval_high"]).all()
    # Point forecast may sit above interval_high when drift extrapolates
    # strong YoY growth but backtest residuals were mostly negative
    # (City Nov/Dec 2017) — documented in insights, not hidden.
    plain = forecast[forecast["method"] == "seasonal_naive"]
    assert not plain["is_forecast"].any()  # reference rows in-sample only
    headline = future[future["is_headline"]]
    assert set(headline["method"]) == {"seasonal_naive_drift"}


def test_seasonal_naive_and_drift_units() -> None:
    series = np.arange(1.0, 27.0) * 10.0
    assert fc.seasonal_naive_forecast(series, 13, 1, 0.0) == series[2]
    drift = fc.mean_yoy_drift(series, 13)
    expected = float(np.mean([series[12] / series[0] - 1, series[13] / series[1] - 1]))
    assert drift == pytest.approx(expected)


def test_holt_winters_deterministic_and_positive(
    processed: dict[str, pd.DataFrame],
) -> None:
    series = _series(processed, "Resort Hotel")
    fit_a = fc.fit_holt_winters(series)
    fit_b = fc.fit_holt_winters(series)
    assert fit_a == fit_b
    assert fit_a.alpha in fc.ALPHAS and fit_a.phi in fc.PHIS
    for horizon in fc.HORIZONS:
        assert fc.holt_winters_forecast(fit_a, len(series), horizon) > 0
    with pytest.raises(ValueError):
        fc.fit_holt_winters(series[:12])


def test_residual_interval_construction(
    processed: dict[str, pd.DataFrame],
) -> None:
    series = _series(processed, "City Hotel")
    rows = fc.backtest(series)
    assert len(rows) == 9 * 4 * 3
    low, high = fc.residual_interval(rows, fc.METHOD_DRIFT, 1, 100.0)
    residuals = np.asarray(
        [
            float(r["pct_residual"])
            for r in rows
            if r["method"] == fc.METHOD_DRIFT and r["horizon"] == 1
        ]
    )
    assert len(residuals) == 9
    assert low == pytest.approx(100.0 * (1 + float(np.quantile(residuals, 0.10))))
    assert high == pytest.approx(100.0 * (1 + float(np.quantile(residuals, 0.90))))
    scores = fc.score_rows(rows)
    assert fc.choose_winner(scores) == fc.METHOD_DRIFT
