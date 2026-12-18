"""Pure domain logic for Day 41: solar yield, CF proxy and holdout models.

No I/O and no network here, so every function is unit-testable on tiny
hand-built frames. Two quantities are kept strictly separate throughout
the project:

* measured national PV feed-in (SMARD filter 4068, excludes
  behind-the-meter self-consumption), and
* modelled city specific yield (ERA5 radiation x an assumed
  performance ratio, PR).

The capacity-factor proxy normalises daily feed-in by the trailing
365-day 99th percentile of hourly output. It is a proxy, not the true
capacity factor: P99 hourly output is weather-dependent and sits below
nameplate capacity. All models are closed-form numpy (OLS / ridge from
scratch); scikit-learn is pinned for portfolio parity only.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

PR_DEFAULT = 0.80
PR_SENSITIVITY = (0.75, 0.80, 0.85)
RIDGE_ALPHA = 1.0
FOURIER_K = 2
SEASONAL_LAG = 364
HOLDOUT_FRACTION = 0.80
# Simplicity order for the pre-registered winner tie-break.
MODEL_ORDER = ("seasonal_naive", "radiation_ols", "ridge")
RIDGE_FEATURES = (
    "radiation_kwh_m2_day_5city_mean",
    "daytime_cloud_pct_5city_mean",
    "temp_mean_c_5city_mean",
    "trend_years",
    "fourier_sin_1",
    "fourier_cos_1",
    "fourier_sin_2",
    "fourier_cos_2",
)
OLS_FEATURES = ("radiation_kwh_m2_day_5city_mean",)


@dataclass(frozen=True)
class LinearModel:
    """A fitted linear model in standardised feature space."""

    name: str
    feature_names: tuple[str, ...]
    intercept: float  # in original feature units
    coefficients_raw: np.ndarray  # per original feature unit
    coefficients_standardised: np.ndarray  # per train SD of the feature
    feature_means: np.ndarray
    feature_scales: np.ndarray
    target_mean: float

    def predict(self, features: np.ndarray) -> np.ndarray:
        """Predict from a raw (unstandardised) feature matrix."""
        matrix = np.asarray(features, dtype=float)
        standardised = (matrix - self.feature_means) / self.feature_scales
        result: np.ndarray = (
            self.target_mean + standardised @ self.coefficients_standardised
        )
        return result


def capacity_factor_proxy(
    daily: pd.DataFrame,
    hourly: pd.DataFrame,
    window_days: int = 365,
    min_history_days: int = 180,
) -> pd.DataFrame:
    """Trailing-window P99 hourly output and the CF proxy per day.

    ``daily`` needs ``date`` and ``generation_mwh``; ``hourly`` needs
    ``date`` (Europe/Berlin calendar day) and ``generation_mwh``. The
    window for a day is the ``window_days`` Berlin days ending that day
    inclusive, so there is no future lookahead. Days with fewer than
    ``min_history_days`` distinct hourly days in the window get NaN
    (the 2023 warm-up year means analysis days always have a full
    window). ``cf_proxy = daily_mwh / (24 * p99_hourly_mw)``.
    """
    hourly = hourly.copy()
    hourly["date"] = pd.to_datetime(hourly["date"]).dt.normalize()
    by_day: dict[pd.Timestamp, np.ndarray] = {
        day: group["generation_mwh"].to_numpy(dtype=float)
        for day, group in hourly.groupby("date")
    }
    days_sorted = sorted(by_day)
    rows: list[dict[str, object]] = []
    for record in daily.itertuples(index=False):
        day = pd.Timestamp(record.date).normalize()
        start = day - pd.Timedelta(days=window_days - 1)
        window_days_present = [d for d in days_sorted if start <= d <= day]
        if len(window_days_present) < min_history_days:
            p99 = float("nan")
            cf = float("nan")
        else:
            values = np.concatenate([by_day[d] for d in window_days_present])
            p99 = float(np.percentile(values, 99, method="linear"))
            cf = (
                float(record.generation_mwh) / (24.0 * p99) if p99 > 0 else float("nan")
            )
        rows.append(
            {
                "date": day,
                "p99_hourly_mw_trailing365": p99,
                "cf_proxy": cf,
                "cf_window_days": len(window_days_present),
            }
        )
    return pd.DataFrame(rows)


def city_yield_kwh_per_kwp(
    radiation_kwh_m2_day: float, pr: float = PR_DEFAULT
) -> float:
    """Modelled specific yield: radiation (kWh/m2/day) x assumed PR."""
    return float(radiation_kwh_m2_day) * float(pr)


def pearson_r(x: pd.Series, y: pd.Series) -> float:
    """Pearson correlation on pairwise-complete observations."""
    frame = pd.DataFrame(
        {"x": np.asarray(x, dtype=float), "y": np.asarray(y, dtype=float)}
    )
    frame = frame.dropna()
    if len(frame) < 3 or frame["x"].std() == 0 or frame["y"].std() == 0:
        return float("nan")
    return float(np.corrcoef(frame["x"], frame["y"])[0, 1])


def realised_yield_by_year(daily: pd.DataFrame) -> pd.DataFrame:
    """Per-year realised national yield: GWh per kWh/m2 of radiation.

    The ratio is totals-based (sum GWh / sum radiation); the slope and
    intercept come from an OLS fit of daily GWh on daily 5-city mean
    radiation within the year. Rising values mostly reflect fleet
    growth, not better weather.
    """
    frame = daily.copy()
    frame["date"] = pd.to_datetime(frame["date"])
    frame["year"] = frame["date"].dt.year
    rows: list[dict[str, object]] = []
    for year, group in frame.groupby("year"):
        radiation = group["radiation_kwh_m2_day_5city_mean"].to_numpy(dtype=float)
        generation = group["generation_gwh"].to_numpy(dtype=float)
        design = np.column_stack([np.ones(len(group)), radiation])
        coef, *_ = np.linalg.lstsq(design, generation, rcond=None)
        rows.append(
            {
                "year": int(year),
                "n_days": len(group),
                "total_generation_gwh": float(generation.sum()),
                "mean_daily_generation_gwh": float(generation.mean()),
                "mean_radiation_kwh_m2_day": float(radiation.mean()),
                "realised_ratio_gwh_per_kwh_m2": float(
                    generation.sum() / radiation.sum()
                ),
                "regression_slope_gwh_per_kwh_m2": float(coef[1]),
                "regression_intercept_gwh": float(coef[0]),
                "correlation_r": pearson_r(pd.Series(radiation), pd.Series(generation)),
                "mean_cf_proxy": float(group["cf_proxy"].mean()),
            }
        )
    return pd.DataFrame(rows).sort_values("year").reset_index(drop=True)


def add_model_features(daily: pd.DataFrame) -> pd.DataFrame:
    """Add trend (years since first row) and annual Fourier K=2 terms."""
    frame = daily.copy()
    frame["date"] = pd.to_datetime(frame["date"])
    frame = frame.sort_values("date").reset_index(drop=True)
    elapsed_days = (frame["date"] - frame["date"].iloc[0]).dt.days.to_numpy(dtype=float)
    frame["trend_years"] = elapsed_days / 365.25
    day_of_year = frame["date"].dt.day_of_year.to_numpy(dtype=float)
    for harmonic in range(1, FOURIER_K + 1):
        angle = 2.0 * np.pi * harmonic * day_of_year / 365.25
        frame[f"fourier_sin_{harmonic}"] = np.sin(angle)
        frame[f"fourier_cos_{harmonic}"] = np.cos(angle)
    return frame


def design_matrix(frame: pd.DataFrame, feature_names: tuple[str, ...]) -> np.ndarray:
    """Raw feature matrix in the given column order."""
    result: np.ndarray = frame[list(feature_names)].to_numpy(dtype=float)
    return result


def fit_ols(
    features: np.ndarray, target: np.ndarray, feature_names: tuple[str, ...]
) -> LinearModel:
    """Ordinary least squares with intercept, via numpy lstsq."""
    matrix = np.asarray(features, dtype=float)
    y = np.asarray(target, dtype=float)
    design = np.column_stack([np.ones(len(y)), matrix])
    coef, *_ = np.linalg.lstsq(design, y, rcond=None)
    scales = matrix.std(axis=0, ddof=0)
    scales = np.where(scales == 0, 1.0, scales)
    return LinearModel(
        name="radiation_ols",
        feature_names=feature_names,
        intercept=float(coef[0]),
        coefficients_raw=coef[1:].astype(float),
        coefficients_standardised=(coef[1:] * scales).astype(float),
        feature_means=matrix.mean(axis=0),
        feature_scales=scales,
        target_mean=float(y.mean()),
    )


def fit_ridge(
    features: np.ndarray,
    target: np.ndarray,
    feature_names: tuple[str, ...],
    alpha: float = RIDGE_ALPHA,
) -> LinearModel:
    """Ridge with train-standardised features and unpenalised intercept.

    Closed form on standardised features and the centred target:
    ``beta = (X'X + alpha I)^-1 X'(y - mean(y))``. Alpha is frozen at
    1.0 by the plan; nothing is tuned on the test block.
    """
    matrix = np.asarray(features, dtype=float)
    y = np.asarray(target, dtype=float)
    means = matrix.mean(axis=0)
    scales = matrix.std(axis=0, ddof=0)
    scales = np.where(scales == 0, 1.0, scales)
    standardised = (matrix - means) / scales
    target_mean = float(y.mean())
    gram = standardised.T @ standardised + alpha * np.eye(matrix.shape[1])
    beta = np.linalg.solve(gram, standardised.T @ (y - target_mean))
    raw = beta / scales
    intercept = target_mean - float(means @ raw)
    return LinearModel(
        name="ridge",
        feature_names=feature_names,
        intercept=float(intercept),
        coefficients_raw=raw.astype(float),
        coefficients_standardised=beta.astype(float),
        feature_means=means,
        feature_scales=scales,
        target_mean=target_mean,
    )


def seasonal_naive(values: pd.Series, lag: int = SEASONAL_LAG) -> pd.Series:
    """Seasonal-naive prediction: the value ``lag`` rows earlier."""
    return values.shift(lag)


def chronological_split(n_rows: int, fraction: float = HOLDOUT_FRACTION) -> int:
    """Number of training rows in a chronological split (floor)."""
    if n_rows <= 0:
        raise ValueError("n_rows must be positive")
    return int(n_rows * fraction)


def regression_metrics(actual: np.ndarray, predicted: np.ndarray) -> dict[str, float]:
    """MAE, RMSE, WAPE (%), R2 and bias (mean predicted - actual)."""
    y = np.asarray(actual, dtype=float)
    p = np.asarray(predicted, dtype=float)
    errors = p - y
    ss_res = float(np.sum((y - p) ** 2))
    ss_tot = float(np.sum((y - y.mean()) ** 2))
    return {
        "mae_gwh": float(np.mean(np.abs(errors))),
        "rmse_gwh": float(np.sqrt(np.mean(errors**2))),
        "wape_pct": float(100.0 * np.sum(np.abs(errors)) / np.sum(np.abs(y))),
        "r2": float(1.0 - ss_res / ss_tot) if ss_tot > 0 else float("nan"),
        "bias_gwh": float(np.mean(errors)),
    }


def pick_winner(metrics: pd.DataFrame) -> str:
    """Lowest WAPE wins; ties within 0.05 pp go to the simpler model."""
    best_wape = float(metrics["wape_pct"].min())
    candidates = metrics[metrics["wape_pct"] <= best_wape + 0.05]
    for model in MODEL_ORDER:
        if model in set(candidates["model"]):
            return model
    return str(candidates.sort_values("wape_pct")["model"].iloc[0])
