"""Forecast models and accuracy metrics for Day 40 (original code).

Four models, all implemented from scratch with numpy/pandas (no
statsmodels in the pinned deps): naive, seasonal naive (lag 7),
additive Holt-Winters with weekly seasonality, and ridge regression on
calendar seasonal variables. Plus rolling-origin backtesting and
residual-quantile prediction intervals.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

MODELS = ("naive", "seasonal_naive", "holt_winters", "seasonal_ridge")
FIXED_HOLIDAYS = {(1, 1), (5, 1), (10, 3), (12, 25), (12, 26)}


# ---------------------------------------------------------------- metrics
def mae(actual: np.ndarray, predicted: np.ndarray) -> float:
    return float(np.mean(np.abs(actual - predicted)))


def rmse(actual: np.ndarray, predicted: np.ndarray) -> float:
    return float(np.sqrt(np.mean((actual - predicted) ** 2)))


def mape(actual: np.ndarray, predicted: np.ndarray) -> float:
    """Mean absolute percentage error, in percent."""
    return float(np.mean(np.abs(actual - predicted) / np.abs(actual)) * 100.0)


def wape(actual: np.ndarray, predicted: np.ndarray) -> float:
    """Weighted absolute percentage error, in percent."""
    return float(np.sum(np.abs(actual - predicted)) / np.sum(np.abs(actual)) * 100.0)


def metric_row(actual: np.ndarray, predicted: np.ndarray) -> dict[str, float]:
    return {
        "mae": mae(actual, predicted),
        "rmse": rmse(actual, predicted),
        "mape_pct": mape(actual, predicted),
        "wape_pct": wape(actual, predicted),
        "bias": float(np.mean(predicted - actual)),
        "n": float(len(actual)),
    }


# ------------------------------------------------------------------ naive
def naive_forecast(train: np.ndarray, horizon: int) -> np.ndarray:
    return np.full(horizon, float(train[-1]))


def seasonal_naive_forecast(
    train: np.ndarray, horizon: int, period: int = 7
) -> np.ndarray:
    last_cycle = train[-period:]
    reps = int(np.ceil(horizon / period))
    return np.tile(last_cycle, reps)[:horizon].astype(float)


# ----------------------------------------------------------- Holt-Winters
@dataclass
class HoltWintersFit:
    alpha: float
    beta: float
    gamma: float
    level: float
    trend: float
    seasonal: np.ndarray  # length = period, aligned to next step first
    sse: float
    period: int = 7


def _hw_run(
    y: np.ndarray, alpha: float, beta: float, gamma: float, period: int
) -> HoltWintersFit:
    """Additive Holt-Winters; initialised from the first two cycles."""
    first = y[:period]
    second = y[period : 2 * period]
    level = float(first.mean())
    trend = float((second.mean() - first.mean()) / period)
    seasonal = (first - level).astype(float).copy()
    sse = 0.0
    n = len(y)
    for t in range(n):
        s = seasonal[t % period]
        if t >= period:  # one-step-ahead error after warm-up cycle
            sse += float((y[t] - (level + trend + s)) ** 2)
        prev_level = level
        level = alpha * (y[t] - s) + (1.0 - alpha) * (level + trend)
        trend = beta * (level - prev_level) + (1.0 - beta) * trend
        seasonal[t % period] = gamma * (y[t] - level) + (1.0 - gamma) * s
    # rotate seasonal so index 0 is the next forecast step
    seasonal = np.roll(seasonal, -(n % period))
    return HoltWintersFit(alpha, beta, gamma, level, trend, seasonal, sse, period)


def fit_holt_winters(y: np.ndarray, period: int = 7) -> HoltWintersFit:
    """Grid-search smoothing parameters on one-step SSE (deterministic)."""
    grid = (0.05, 0.15, 0.3, 0.5, 0.8)
    best: HoltWintersFit | None = None
    for alpha in grid:
        for beta in (0.01, 0.05, 0.15, 0.3):
            for gamma in grid:
                fit = _hw_run(y, alpha, beta, gamma, period)
                if best is None or fit.sse < best.sse:
                    best = fit
    assert best is not None
    return best


def holt_winters_forecast(fit: HoltWintersFit, horizon: int) -> np.ndarray:
    steps = np.arange(1, horizon + 1, dtype=float)
    seasonal = np.tile(fit.seasonal, int(np.ceil(horizon / fit.period)))[:horizon]
    return np.asarray(fit.level + steps * fit.trend + seasonal, dtype=float)


# ---------------------------------------------------------- seasonal ridge
def seasonal_design(dates: pd.DatetimeIndex, origin: pd.Timestamp) -> np.ndarray:
    """Calendar seasonal variables known in advance for any future date.

    Columns: intercept, trend (years since origin), day-of-week dummies
    (Tue..Sun, Mon baseline), annual Fourier K=3, fixed-holiday dummy,
    Christmas-period dummy (Dec 24 - Jan 1).
    """
    n = len(dates)
    trend = (dates - origin).days.to_numpy(dtype=float) / 365.25
    dow = dates.day_of_week.to_numpy()
    doy = dates.day_of_year.to_numpy(dtype=float)
    cols: list[np.ndarray] = [np.ones(n), trend]
    for d in range(1, 7):
        cols.append((dow == d).astype(float))
    for k in (1, 2, 3):
        cols.append(np.sin(2.0 * np.pi * k * doy / 365.25))
        cols.append(np.cos(2.0 * np.pi * k * doy / 365.25))
    holiday = np.array(
        [(m, d) in FIXED_HOLIDAYS for m, d in zip(dates.month, dates.day)],
        dtype=float,
    )
    christmas = np.array(
        [
            (m == 12 and d >= 24) or (m == 1 and d == 1)
            for m, d in zip(dates.month, dates.day)
        ],
        dtype=float,
    )
    cols.extend([holiday, christmas])
    return np.column_stack(cols)


@dataclass
class RidgeFit:
    coef: np.ndarray
    origin: pd.Timestamp
    lam: float


def fit_seasonal_ridge(
    dates: pd.DatetimeIndex, y: np.ndarray, lam: float = 10.0
) -> RidgeFit:
    origin = dates[0]
    x = seasonal_design(dates, origin)
    penalty = lam * np.eye(x.shape[1])
    penalty[0, 0] = 0.0  # never penalise the intercept
    coef = np.linalg.solve(x.T @ x + penalty, x.T @ y)
    return RidgeFit(coef=coef, origin=origin, lam=lam)


def ridge_forecast(fit: RidgeFit, dates: pd.DatetimeIndex) -> np.ndarray:
    return np.asarray(seasonal_design(dates, fit.origin) @ fit.coef, dtype=float)


# ------------------------------------------------------------- dispatch
def forecast_model(
    model: str,
    train_dates: pd.DatetimeIndex,
    train_y: np.ndarray,
    future_dates: pd.DatetimeIndex,
) -> np.ndarray:
    horizon = len(future_dates)
    if model == "naive":
        return naive_forecast(train_y, horizon)
    if model == "seasonal_naive":
        return seasonal_naive_forecast(train_y, horizon)
    if model == "holt_winters":
        return holt_winters_forecast(fit_holt_winters(train_y), horizon)
    if model == "seasonal_ridge":
        return ridge_forecast(fit_seasonal_ridge(train_dates, train_y), future_dates)
    raise ValueError(f"unknown model: {model}")


# --------------------------------------------------------------- backtest
def rolling_origin_backtest(
    dates: pd.DatetimeIndex,
    y: np.ndarray,
    horizon: int = 28,
    n_origins: int = 26,
    step: int = 7,
    models: tuple[str, ...] = MODELS,
) -> pd.DataFrame:
    """Expanding-window backtest; each origin trains only on its past."""
    n = len(y)
    last_origin_end = n - horizon  # train is y[:end], forecast y[end:end+h]
    ends = [last_origin_end - step * i for i in range(n_origins)][::-1]
    rows: list[dict[str, object]] = []
    for end in ends:
        train_dates, train_y = dates[:end], y[:end]
        future_dates, actual = dates[end : end + horizon], y[end : end + horizon]
        for model in models:
            pred = forecast_model(model, train_dates, train_y, future_dates)
            for h in range(horizon):
                rows.append(
                    {
                        "origin_date": train_dates[-1],
                        "date": future_dates[h],
                        "horizon": h + 1,
                        "model": model,
                        "actual": float(actual[h]),
                        "predicted": float(pred[h]),
                    }
                )
    return pd.DataFrame(rows)


def summarise_backtest(preds: pd.DataFrame, series: str) -> pd.DataFrame:
    """Pooled + horizon-band metrics per model for one series."""
    bands = {"all": (1, 28), "h1_7": (1, 7), "h8_14": (8, 14), "h15_28": (15, 28)}
    rows: list[dict[str, object]] = []
    for model in MODELS:
        sub = preds[preds["model"] == model]
        for band, (lo, hi) in bands.items():
            part = sub[(sub["horizon"] >= lo) & (sub["horizon"] <= hi)]
            row: dict[str, object] = {"series": series, "model": model, "band": band}
            row.update(
                metric_row(
                    part["actual"].to_numpy(dtype=float),
                    part["predicted"].to_numpy(dtype=float),
                )
            )
            rows.append(row)
    return pd.DataFrame(rows)


def interval_offsets(
    preds: pd.DataFrame, model: str, level: float
) -> dict[str, tuple[float, float]]:
    """Residual (actual - predicted) quantile offsets by horizon band."""
    tail = (1.0 - level) / 2.0
    bands = {"h1_7": (1, 7), "h8_14": (8, 14), "h15_28": (15, 28)}
    sub = preds[preds["model"] == model]
    out: dict[str, tuple[float, float]] = {}
    for band, (lo, hi) in bands.items():
        resid = sub[(sub["horizon"] >= lo) & (sub["horizon"] <= hi)]
        r = (resid["actual"] - resid["predicted"]).to_numpy(dtype=float)
        out[band] = (float(np.quantile(r, tail)), float(np.quantile(r, 1.0 - tail)))
    return out


def band_for_horizon(horizon: int) -> str:
    if horizon <= 7:
        return "h1_7"
    if horizon <= 14:
        return "h8_14"
    return "h15_28"


def empirical_coverage(preds: pd.DataFrame, model: str, level: float) -> float:
    """Share of backtest actuals inside the residual-quantile interval.

    In-sample with respect to the residuals used to build the offsets,
    so it is a calibration check, not an out-of-sample guarantee.
    """
    offsets = interval_offsets(preds, model, level)
    sub = preds[preds["model"] == model]
    inside = 0
    for _, row in sub.iterrows():
        lo, hi = offsets[band_for_horizon(int(row["horizon"]))]
        if row["predicted"] + lo <= row["actual"] <= row["predicted"] + hi:
            inside += 1
    return inside / len(sub) if len(sub) else float("nan")
