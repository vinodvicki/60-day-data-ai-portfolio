"""Unit tests for the pure solar model logic (hand-computed values)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.solar_model import (
    add_model_features,
    capacity_factor_proxy,
    chronological_split,
    city_yield_kwh_per_kwp,
    fit_ols,
    fit_ridge,
    pearson_r,
    pick_winner,
    realised_yield_by_year,
    regression_metrics,
    seasonal_naive,
)


def _hourly(days: int, value: float) -> pd.DataFrame:
    dates = pd.date_range("2023-01-01", periods=days, freq="D")
    return pd.DataFrame(
        {
            "date": np.repeat(dates, 24),
            "generation_mwh": np.full(days * 24, value),
        }
    )


def test_cf_proxy_known_p99() -> None:
    hourly = _hourly(365, 100.0)
    daily = pd.DataFrame(
        {"date": [pd.Timestamp("2023-12-31")], "generation_mwh": [1200.0]}
    )
    result = capacity_factor_proxy(daily, hourly)
    assert result["p99_hourly_mw_trailing365"].iloc[0] == pytest.approx(100.0)
    assert result["cf_proxy"].iloc[0] == pytest.approx(1200.0 / 2400.0)
    assert result["cf_window_days"].iloc[0] == 365


def test_cf_proxy_warmup_guard_and_no_lookahead() -> None:
    hourly = _hourly(400, 100.0)
    # A huge future day must not change an earlier day's proxy.
    hourly.loc[hourly["date"] == pd.Timestamp("2024-02-03"), "generation_mwh"] = 1e6
    daily = pd.DataFrame(
        {
            "date": [pd.Timestamp("2023-03-01"), pd.Timestamp("2023-12-31")],
            "generation_mwh": [1200.0, 1200.0],
        }
    )
    result = capacity_factor_proxy(daily, hourly)
    assert np.isnan(result["cf_proxy"].iloc[0])  # <180 days of history
    assert result["cf_proxy"].iloc[1] == pytest.approx(0.5)


def test_city_yield_is_radiation_times_pr() -> None:
    assert city_yield_kwh_per_kwp(4.0, 0.80) == pytest.approx(3.2)
    assert city_yield_kwh_per_kwp(4.0, 0.75) == pytest.approx(3.0)
    assert city_yield_kwh_per_kwp(4.0, 0.85) == pytest.approx(3.4)


def test_pearson_r_perfect_and_constant() -> None:
    x = pd.Series([1.0, 2.0, 3.0, 4.0])
    assert pearson_r(x, 2 * x) == pytest.approx(1.0)
    assert np.isnan(pearson_r(x, pd.Series([1.0, 1.0, 1.0, 1.0])))


def test_realised_yield_by_year() -> None:
    daily = pd.DataFrame(
        {
            "date": pd.to_datetime(["2024-01-01", "2024-01-02", "2025-01-01"]),
            "generation_gwh": [100.0, 200.0, 150.0],
            "radiation_kwh_m2_day_5city_mean": [2.0, 4.0, 2.0],
            "cf_proxy": [0.1, 0.2, 0.15],
        }
    )
    result = realised_yield_by_year(daily)
    row2024 = result[result["year"] == 2024].iloc[0]
    assert row2024["realised_ratio_gwh_per_kwh_m2"] == pytest.approx(300.0 / 6.0)
    assert row2024["regression_slope_gwh_per_kwh_m2"] == pytest.approx(50.0)
    assert result[result["year"] == 2025].iloc[0][
        "realised_ratio_gwh_per_kwh_m2"
    ] == pytest.approx(75.0)


def test_fourier_and_trend_features() -> None:
    daily = pd.DataFrame({"date": pd.date_range("2024-01-01", periods=366, freq="D")})
    featured = add_model_features(daily)
    assert featured["trend_years"].iloc[0] == pytest.approx(0.0)
    assert featured["trend_years"].iloc[365] == pytest.approx(365 / 365.25)
    for column in (
        "fourier_sin_1",
        "fourier_cos_1",
        "fourier_sin_2",
        "fourier_cos_2",
    ):
        assert featured[column].abs().max() <= 1.0


def test_ols_recovers_known_coefficients() -> None:
    x = np.arange(20, dtype=float).reshape(-1, 1)
    y = 3.0 + 2.5 * x[:, 0]
    model = fit_ols(x, y, ("x",))
    assert model.intercept == pytest.approx(3.0)
    assert model.coefficients_raw[0] == pytest.approx(2.5)
    assert model.predict(x) == pytest.approx(y)


def test_ridge_shrinks_and_matches_closed_form() -> None:
    rng = np.random.default_rng(7)
    x = rng.normal(size=(60, 2))
    y = 5.0 + 3.0 * x[:, 0] - 1.0 * x[:, 1] + rng.normal(0, 0.1, 60)
    ols = fit_ols(x, y, ("a", "b"))
    ridge = fit_ridge(x, y, ("a", "b"), alpha=50.0)
    assert np.linalg.norm(ridge.coefficients_standardised) < np.linalg.norm(
        ols.coefficients_standardised
    )
    # Closed form recomputed independently.
    means, scales = x.mean(axis=0), x.std(axis=0, ddof=0)
    standardised = (x - means) / scales
    beta = np.linalg.solve(
        standardised.T @ standardised + 50.0 * np.eye(2),
        standardised.T @ (y - y.mean()),
    )
    assert ridge.coefficients_standardised == pytest.approx(beta)
    assert ridge.predict(x) == pytest.approx(y.mean() + standardised @ beta)


def test_seasonal_naive_lag_364() -> None:
    values = pd.Series(np.arange(400, dtype=float))
    predicted = seasonal_naive(values)
    assert np.isnan(predicted.iloc[363])
    assert predicted.iloc[364] == pytest.approx(0.0)
    assert predicted.iloc[399] == pytest.approx(35.0)


def test_chronological_split_80_20() -> None:
    assert chronological_split(1082) == 865
    assert chronological_split(100) == 80
    with pytest.raises(ValueError):
        chronological_split(0)


def test_metrics_hand_computed() -> None:
    actual = np.array([100.0, 200.0])
    predicted = np.array([110.0, 180.0])
    result = regression_metrics(actual, predicted)
    assert result["mae_gwh"] == pytest.approx(15.0)
    assert result["rmse_gwh"] == pytest.approx(np.sqrt(250.0))
    assert result["wape_pct"] == pytest.approx(10.0)
    assert result["bias_gwh"] == pytest.approx(-5.0)
    assert result["r2"] == pytest.approx(1.0 - 500.0 / 5000.0)


def test_winner_lowest_wape_and_tie_break() -> None:
    metrics = pd.DataFrame(
        {
            "model": ["seasonal_naive", "radiation_ols", "ridge"],
            "wape_pct": [30.0, 12.0, 9.0],
        }
    )
    assert pick_winner(metrics) == "ridge"
    tied = metrics.copy()
    tied["wape_pct"] = [30.0, 9.03, 9.0]  # within 0.05 pp: simpler wins
    assert pick_winner(tied) == "radiation_ols"
