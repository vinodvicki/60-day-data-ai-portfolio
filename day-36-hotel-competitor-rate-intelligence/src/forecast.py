"""Day 36 — monthly realised-ADR forecast scenario (plan §2.4, exact).

Candidates: (A) seasonal-naive with drift, (B) damped Holt-Winters on log
ADR (additive seasonality on the log scale), plus plain seasonal-naive as a
no-trend reference that is not headline-eligible. Rolling-origin backtest:
9 origins (Aug 2016–Apr 2017), horizons h = 1–4, primary metric pooled
MAPE; headline = lower pooled MAPE of A vs B, ties (< 0.1 pp) to A.
Intervals are empirical 80% backtest-residual intervals (9 origins) —
indicative, not validated coverage. This is a scenario, not a promise and
never a pricing recommendation. Pure numpy, deterministic, no I/O.
Original code written for this project; no statsmodels/sklearn.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import numpy as np

PERIOD: int = 12
HORIZONS: tuple[int, ...] = (1, 2, 3, 4)
METHOD_DRIFT: str = "seasonal_naive_drift"
METHOD_HW: str = "holt_winters_log"
METHOD_PLAIN: str = "seasonal_naive"
BACKTEST_ORIGIN_INDICES: tuple[int, ...] = tuple(range(13, 22))  # 9 origins

ALPHAS: tuple[float, ...] = tuple(round(0.05 * i, 2) for i in range(1, 20))
BETAS: tuple[float, ...] = (0.01, 0.05, 0.10, 0.20, 0.30)
GAMMAS: tuple[float, ...] = (0.01, 0.05, 0.10, 0.20, 0.30, 0.50)
PHIS: tuple[float, ...] = (0.80, 0.85, 0.90, 0.95, 0.98, 1.00)


@dataclass(frozen=True)
class HoltWintersFit:
    """Fitted damped Holt-Winters state on log ADR."""

    alpha: float
    beta: float
    gamma: float
    phi: float
    level: float
    trend: float
    seasonal: tuple[float, ...]  # indexed by position % 12 in the series
    sse: float  # one-step SSE on log ADR over t >= 12


def seasonal_naive_forecast(
    series: np.ndarray, origin: int, horizon: int, drift: float
) -> float:
    """Same month last year, scaled by (1 + drift). Origin = last train idx."""
    return float(series[origin + horizon - PERIOD] * (1.0 + drift))


def mean_yoy_drift(series: np.ndarray, origin: int) -> float:
    """Mean YoY growth ADR(t)/ADR(t-12) - 1 over matched t <= origin."""
    growth = [
        float(series[t] / series[t - PERIOD] - 1.0) for t in range(PERIOD, origin + 1)
    ]
    if not growth:
        return 0.0
    return float(np.mean(growth))


def _hw_run(
    y: np.ndarray, alpha: float, beta: float, gamma: float, phi: float
) -> HoltWintersFit:
    """Error-correction recursions exactly as plan §2.4 specifies."""
    first_year = y[:PERIOD]
    seasonal = [float(v - first_year.mean()) for v in first_year]
    centre = float(np.mean(seasonal))
    seasonal = [s - centre for s in seasonal]
    level = float(first_year.mean())
    deseasonalised = [float(y[i] - seasonal[i]) for i in range(PERIOD)]
    trend = (
        float(np.mean(deseasonalised[6:12])) - float(np.mean(deseasonalised[0:6]))
    ) / 6.0
    sse = 0.0
    for t in range(PERIOD, len(y)):
        slot = t % PERIOD
        y_hat = level + phi * trend + seasonal[slot]
        error = float(y[t] - y_hat)
        sse += error * error
        old_trend = trend
        level = level + phi * old_trend + alpha * error
        trend = phi * old_trend + beta * error
        seasonal[slot] = seasonal[slot] + gamma * error
    return HoltWintersFit(
        alpha=alpha,
        beta=beta,
        gamma=gamma,
        phi=phi,
        level=level,
        trend=trend,
        seasonal=tuple(seasonal),
        sse=sse,
    )


def fit_holt_winters(series: np.ndarray) -> HoltWintersFit:
    """Grid search (plan §2.4 bounds) minimising one-step SSE on log ADR."""
    if len(series) <= PERIOD:
        raise ValueError("Holt-Winters needs more than 12 training months")
    if bool(np.any(series <= 0)):
        raise ValueError("log ADR requires strictly positive ADR values")
    y = np.log(series.astype(float))
    best: HoltWintersFit | None = None
    for alpha in ALPHAS:
        for beta in BETAS:
            for gamma in GAMMAS:
                for phi in PHIS:
                    fit = _hw_run(y, alpha, beta, gamma, phi)
                    if best is None or fit.sse < best.sse:
                        best = fit
    assert best is not None  # grid is non-empty by construction
    return best


def holt_winters_forecast(
    fit: HoltWintersFit, train_length: int, horizon: int
) -> float:
    """exp(level + (phi + ... + phi^h) * trend + seasonal slot).

    No lognormal bias correction: the exponentiated log forecast is
    approximately a median (plan §2.4).
    """
    damped = sum(fit.phi**k for k in range(1, horizon + 1))
    slot = (train_length - 1 + horizon) % PERIOD
    return float(math.exp(fit.level + damped * fit.trend + fit.seasonal[slot]))


def method_forecasts(
    series: np.ndarray, origin: int, horizons: tuple[int, ...] = HORIZONS
) -> dict[str, dict[int, float]]:
    """All three methods' forecasts from one origin (last training index)."""
    train = series[: origin + 1]
    drift = mean_yoy_drift(series, origin)
    fit = fit_holt_winters(train)
    return {
        METHOD_DRIFT: {
            h: seasonal_naive_forecast(series, origin, h, drift) for h in horizons
        },
        METHOD_PLAIN: {
            h: seasonal_naive_forecast(series, origin, h, 0.0) for h in horizons
        },
        METHOD_HW: {h: holt_winters_forecast(fit, len(train), h) for h in horizons},
    }


def backtest(series: np.ndarray) -> list[dict[str, Any]]:
    """Rolling-origin backtest rows: 9 origins x h=1-4 x 3 methods."""
    rows: list[dict[str, Any]] = []
    for origin in BACKTEST_ORIGIN_INDICES:
        forecasts = method_forecasts(series, origin)
        for method, by_horizon in forecasts.items():
            for horizon, forecast in by_horizon.items():
                actual = float(series[origin + horizon])
                rows.append(
                    {
                        "origin_index": origin,
                        "horizon": horizon,
                        "method": method,
                        "actual_adr": actual,
                        "forecast_adr": forecast,
                        "error": actual - forecast,
                        "abs_pct_error": 100.0 * abs(actual - forecast) / actual,
                        "pct_residual": (actual - forecast) / forecast,
                    }
                )
    return rows


def score_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """MAE/RMSE/MAPE/sMAPE per method x horizon (1-4 and pooled)."""
    scores: list[dict[str, Any]] = []
    methods = sorted({str(r["method"]) for r in rows})
    for method in methods:
        method_rows = [r for r in rows if r["method"] == method]
        for label in ("1", "2", "3", "4", "pooled"):
            subset = (
                method_rows
                if label == "pooled"
                else [r for r in method_rows if str(r["horizon"]) == label]
            )
            errors = np.asarray([float(r["error"]) for r in subset], dtype=float)
            actuals = np.asarray([float(r["actual_adr"]) for r in subset], dtype=float)
            forecasts = np.asarray(
                [float(r["forecast_adr"]) for r in subset], dtype=float
            )
            scores.append(
                {
                    "method": method,
                    "horizon": label,
                    "n_cells": len(subset),
                    "mae": float(np.mean(np.abs(errors))),
                    "rmse": float(np.sqrt(np.mean(errors**2))),
                    "mape_pct": float(
                        np.mean([float(r["abs_pct_error"]) for r in subset])
                    ),
                    "smape_pct": float(
                        100.0
                        * np.mean(
                            2.0
                            * np.abs(actuals - forecasts)
                            / (np.abs(actuals) + np.abs(forecasts))
                        )
                    ),
                }
            )
    return scores


def pooled_mape(scores: list[dict[str, Any]], method: str) -> float:
    """Pooled-horizon MAPE (%) for one method — the primary metric."""
    for row in scores:
        if row["method"] == method and row["horizon"] == "pooled":
            return float(row["mape_pct"])
    raise KeyError(f"no pooled score for {method}")


def choose_winner(scores: list[dict[str, Any]]) -> str:
    """Pre-registered rule: lower pooled MAPE; gap < 0.1 pp -> drift (A)."""
    mape_drift = pooled_mape(scores, METHOD_DRIFT)
    mape_hw = pooled_mape(scores, METHOD_HW)
    if abs(mape_drift - mape_hw) < 0.1:
        return METHOD_DRIFT
    return METHOD_DRIFT if mape_drift < mape_hw else METHOD_HW


def residual_interval(
    rows: list[dict[str, Any]], method: str, horizon: int, forecast: float
) -> tuple[float, float]:
    """Empirical 80% interval from h-specific backtest % residuals.

    low = forecast * (1 + q10(r)), high = forecast * (1 + q90(r)),
    r = (actual - forecast) / forecast, numpy linear-interpolation
    quantiles, 9 residuals per cell (plan §2.4).
    """
    residuals = np.asarray(
        [
            float(r["pct_residual"])
            for r in rows
            if r["method"] == method and int(r["horizon"]) == horizon
        ],
        dtype=float,
    )
    if len(residuals) == 0:
        raise ValueError(f"no backtest residuals for {method} h={horizon}")
    low = forecast * (1.0 + float(np.quantile(residuals, 0.10)))
    high = forecast * (1.0 + float(np.quantile(residuals, 0.90)))
    return low, high
