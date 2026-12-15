"""Metric definitions and diagnostic tables (plan §4.5-§4.7).

One shared implementation: every surface (pipeline CSVs, notebook,
dashboard, SQL twins) uses these definitions. All metrics are computed
in dollars/percent after back-transform; RMSLE is the one log-space
metric and is labelled as such.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance

try:
    from src.features import BAND_LABELS, MODEL_FEATURES, PRICE_BANDS, assign_bands
except ImportError:  # pragma: no cover - direct src/ execution fallback
    from features import (  # type: ignore[no-redef]
        BAND_LABELS,
        MODEL_FEATURES,
        PRICE_BANDS,
        assign_bands,
    )


def regression_metrics(actual: np.ndarray, predicted: np.ndarray) -> dict[str, float]:
    """Overall/band metrics for one actual/predicted pair of arrays."""
    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)
    if len(actual) == 0 or len(actual) != len(predicted):
        raise ValueError("actual/predicted must be non-empty and equal length")
    residual = predicted - actual
    ape = np.abs(residual) / actual * 100.0
    ss_res = float(np.sum(residual**2))
    ss_tot = float(np.sum((actual - actual.mean()) ** 2))
    return {
        "n": float(len(actual)),
        "median_actual_usd": float(np.median(actual)),
        "mae_usd": float(np.mean(np.abs(residual))),
        "rmse_usd": float(np.sqrt(np.mean(residual**2))),
        "mape_pct": float(np.mean(ape)),
        "median_ape_pct": float(np.median(ape)),
        "bias_usd": float(np.mean(residual)),
        "bias_pct": float(np.mean(residual / actual) * 100.0),
        "within_10_pct": float(np.mean(ape <= 10.0) * 100.0),
        "within_20_pct": float(np.mean(ape <= 20.0) * 100.0),
        "r2": float(1.0 - ss_res / ss_tot) if ss_tot > 0 else float("nan"),
        "rmsle": float(
            np.sqrt(
                np.mean((np.log1p(np.clip(predicted, 0, None)) - np.log1p(actual)) ** 2)
            )
        ),
    }


def error_by_band_rows(
    model: str, actual: pd.Series, predicted: pd.Series
) -> list[dict[str, Any]]:
    """Five fixed-band rows for one model (bands by actual price)."""
    bands = assign_bands(actual)
    total = len(actual)
    rows: list[dict[str, Any]] = []
    for label, low, high in PRICE_BANDS:
        mask = (bands == label).to_numpy()
        metrics = regression_metrics(
            actual.to_numpy()[mask], predicted.to_numpy()[mask]
        )
        rows.append(
            {
                "model": model,
                "price_band": label,
                "band_low_usd": low,
                "band_high_usd": high,
                "n": int(metrics["n"]),
                "share_pct": metrics["n"] / total * 100.0,
                "median_actual_usd": metrics["median_actual_usd"],
                "mae_usd": metrics["mae_usd"],
                "rmse_usd": metrics["rmse_usd"],
                "mape_pct": metrics["mape_pct"],
                "median_ape_pct": metrics["median_ape_pct"],
                "bias_usd": metrics["bias_usd"],
                "bias_pct": metrics["bias_pct"],
                "within_10_pct": metrics["within_10_pct"],
                "within_20_pct": metrics["within_20_pct"],
            }
        )
    return rows


def subgroup_error_rows(
    frame: pd.DataFrame, predicted: pd.Series
) -> list[dict[str, Any]]:
    """Winner OOF error by sale condition and by year sold (plan §4.6)."""
    rows: list[dict[str, Any]] = []
    for dimension, column in (
        ("sale_condition", "sale_condition"),
        ("yr_sold", "yr_sold"),
    ):
        for group, idx in frame.groupby(column, sort=True).groups.items():
            sub = frame.loc[idx]
            metrics = regression_metrics(
                sub["sale_price"].to_numpy(dtype=float),
                predicted.loc[idx].to_numpy(dtype=float),
            )
            rows.append(
                {
                    "dimension": dimension,
                    "group": (
                        str(group) if dimension == "sale_condition" else int(group)
                    ),
                    "n": int(metrics["n"]),
                    "median_actual_usd": metrics["median_actual_usd"],
                    "mae_usd": metrics["mae_usd"],
                    "mape_pct": metrics["mape_pct"],
                    "median_ape_pct": metrics["median_ape_pct"],
                    "bias_usd": metrics["bias_usd"],
                    "within_10_pct": metrics["within_10_pct"],
                }
            )
    return rows


def predicted_band_rows(
    actual: pd.Series, predicted: pd.Series
) -> list[dict[str, Any]]:
    """Same fixed edges applied to predicted price (plan §4.7).

    This is the calculator's error context: homes the model prices in a
    band, how far off it historically was, and the actual/predicted
    ratio percentiles behind the empirical interval.
    """
    bands = assign_bands(predicted)
    rows: list[dict[str, Any]] = []
    for label in BAND_LABELS:
        mask = (bands == label).to_numpy()
        act = actual.to_numpy(dtype=float)[mask]
        pred = predicted.to_numpy(dtype=float)[mask]
        metrics = regression_metrics(act, pred)
        ratio = act / pred
        rows.append(
            {
                "predicted_band": label,
                "n": int(metrics["n"]),
                "median_predicted_usd": float(np.median(pred)),
                "median_actual_usd": metrics["median_actual_usd"],
                "mae_usd": metrics["mae_usd"],
                "median_ape_pct": metrics["median_ape_pct"],
                "bias_usd": metrics["bias_usd"],
                "within_10_pct": metrics["within_10_pct"],
                "within_20_pct": metrics["within_20_pct"],
                "actual_over_pred_p10": float(np.percentile(ratio, 10)),
                "actual_over_pred_p90": float(np.percentile(ratio, 90)),
            }
        )
    return rows


def permutation_importance_rows(
    fitted: Any, features: pd.DataFrame, actual: pd.Series
) -> list[dict[str, Any]]:
    """Split-based permutation importance through the full pipeline.

    MAE increase in dollars per original feature column (plan §4.6):
    model reliance on a held-out split, not causation; correlated
    features share/dilute importance.
    """
    result = permutation_importance(
        fitted,
        features[list(MODEL_FEATURES)],
        actual,
        n_repeats=5,
        scoring="neg_mean_absolute_error",
        random_state=42,
        n_jobs=-1,
    )
    rows = [
        {
            "feature": feature,
            "mae_increase_mean_usd": float(result.importances_mean[i]),
            "mae_increase_sd_usd": float(result.importances_std[i]),
        }
        for i, feature in enumerate(MODEL_FEATURES)
    ]
    rows.sort(
        key=lambda r: (-float(r["mae_increase_mean_usd"]), str(r["feature"]))  # type: ignore[arg-type]
    )
    return [{"rank": rank + 1, **row} for rank, row in enumerate(rows)]
