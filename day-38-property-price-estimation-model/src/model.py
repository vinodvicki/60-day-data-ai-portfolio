"""Baselines, frozen model specs, OOF runner, sensitivities, what-if.

Protocol frozen in plan §4.3-§4.4: 5-fold shuffled seed-42 OOF, median
and $/sq-ft baselines per training fold, Ridge/RandomForest/
HistGradientBoosting on log1p(SalePrice), raw-target HGB as a
non-selectable comparator, no tuning, no holdout, no smearing.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.compose import TransformedTargetRegressor
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.model_selection import GroupKFold, KFold, train_test_split
from sklearn.pipeline import Pipeline

try:
    from src.diagnostics import regression_metrics
    from src.features import (
        MODEL_FEATURES,
        NOMINAL_FEATURES,
        assign_band,
        build_preprocessor,
    )
except ImportError:  # pragma: no cover - direct src/ execution fallback
    from diagnostics import regression_metrics  # type: ignore[no-redef]
    from features import (  # type: ignore[no-redef]
        MODEL_FEATURES,
        NOMINAL_FEATURES,
        assign_band,
        build_preprocessor,
    )

# model name -> (role, target_transform)
MODEL_SPECS: dict[str, tuple[str, str]] = {
    "median_baseline": ("baseline", "none"),
    "sqft_baseline": ("baseline", "none"),
    "ridge": ("primary", "log1p"),
    "random_forest": ("primary", "log1p"),
    "hist_gradient_boosting": ("primary", "log1p"),
    "hgb_raw": ("comparator", "raw"),
}
PRIMARY_MODELS: tuple[str, ...] = ("ridge", "random_forest", "hist_gradient_boosting")
# Tie-break simplicity order (plan §4.3).
SIMPLICITY_ORDER: dict[str, int] = {name: i for i, name in enumerate(PRIMARY_MODELS)}

WHAT_IF_INPUTS: tuple[str, ...] = (
    "neighborhood",
    "overall_qual",
    "gr_liv_area",
    "total_bsmt_sf",
    "lot_area",
    "year_built",
    "full_bath",
    "half_bath",
    "garage_cars",
    "kitchen_qual",
)


def _estimator(name: str) -> Any:
    if name == "ridge":
        return Ridge(alpha=10.0)
    if name == "random_forest":
        return RandomForestRegressor(
            n_estimators=300,
            min_samples_leaf=2,
            max_features="sqrt",
            n_jobs=-1,
            random_state=42,
        )
    if name in {"hist_gradient_boosting", "hgb_raw"}:
        return HistGradientBoostingRegressor(
            learning_rate=0.05,
            max_iter=500,
            max_leaf_nodes=31,
            min_samples_leaf=20,
            l2_regularization=0.1,
            early_stopping=False,
            random_state=42,
        )
    raise ValueError(f"unknown model: {name}")


def make_model(name: str) -> Pipeline:
    """Full pipeline: train-fold preprocessing + (log-target) estimator."""
    if name not in MODEL_SPECS or MODEL_SPECS[name][0] == "baseline":
        raise ValueError(f"not a fitted model: {name}")
    estimator = _estimator(name)
    if MODEL_SPECS[name][1] == "log1p":
        estimator = TransformedTargetRegressor(
            regressor=estimator, func=np.log1p, inverse_func=np.expm1
        )
    return Pipeline([("preprocess", build_preprocessor()), ("model", estimator)])


def baseline_predictions(
    train: pd.DataFrame, test: pd.DataFrame
) -> dict[str, np.ndarray]:
    """Median and $/sq-ft baselines from the training fold only."""
    median_price = float(train["sale_price"].median())
    median_per_sqft = float((train["sale_price"] / train["gr_liv_area"]).median())
    return {
        "median_baseline": np.full(len(test), median_price),
        "sqft_baseline": median_per_sqft * test["gr_liv_area"].to_numpy(dtype=float),
    }


def _fit_predict(name: str, train: pd.DataFrame, test: pd.DataFrame) -> np.ndarray:
    if MODEL_SPECS[name][0] == "baseline":
        return baseline_predictions(train, test)[name]
    model = make_model(name)
    model.fit(train[list(MODEL_FEATURES)], train["sale_price"])
    return np.asarray(model.predict(test[list(MODEL_FEATURES)]), dtype=float)


def run_oof(frame: pd.DataFrame) -> pd.DataFrame:
    """5-fold shuffled seed-42 OOF predictions for all six models."""
    predictions = {name: np.full(len(frame), np.nan) for name in MODEL_SPECS}
    splitter = KFold(n_splits=5, shuffle=True, random_state=42)
    for train_idx, test_idx in splitter.split(frame):
        train, test = frame.iloc[train_idx], frame.iloc[test_idx]
        for name in MODEL_SPECS:
            predictions[name][test_idx] = _fit_predict(name, train, test)
    result = pd.DataFrame(predictions, index=frame.index)
    if result.isna().any().any():
        raise AssertionError("OOF predictions contain NaN")
    return result


def model_comparison_rows(
    frame: pd.DataFrame, oof: pd.DataFrame, winner: str
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for name, (role, transform) in MODEL_SPECS.items():
        metrics = regression_metrics(
            frame["sale_price"].to_numpy(dtype=float), oof[name].to_numpy(dtype=float)
        )
        rows.append(
            {
                "model": name,
                "role": role,
                "target_transform": transform,
                "is_winner": name == winner,
                "n": int(metrics["n"]),
                "mae_usd": metrics["mae_usd"],
                "rmse_usd": metrics["rmse_usd"],
                "mape_pct": metrics["mape_pct"],
                "median_ape_pct": metrics["median_ape_pct"],
                "bias_usd": metrics["bias_usd"],
                "bias_pct": metrics["bias_pct"],
                "within_10_pct": metrics["within_10_pct"],
                "within_20_pct": metrics["within_20_pct"],
                "r2": metrics["r2"],
                "rmsle": metrics["rmsle"],
            }
        )
    return rows


def select_winner(comparison: list[dict[str, Any]]) -> str:
    """Lowest OOF MAE among log-target primaries; tie-breaks per plan §4.3."""
    primaries = [r for r in comparison if r["role"] == "primary"]
    primaries.sort(
        key=lambda r: (
            round(float(r["mae_usd"]), 9),
            round(float(r["median_ape_pct"]), 9),
            SIMPLICITY_ORDER[str(r["model"])],
        )
    )
    return str(primaries[0]["model"])


def _scenario_row(
    scenario: str,
    model: str,
    n_train: int,
    actual: np.ndarray,
    predicted: np.ndarray,
    note: str,
) -> dict[str, Any]:
    metrics = regression_metrics(actual, predicted)
    return {
        "scenario": scenario,
        "model": model,
        "n_train": n_train,
        "n_eval": int(metrics["n"]),
        "mae_usd": metrics["mae_usd"],
        "rmse_usd": metrics["rmse_usd"],
        "mape_pct": metrics["mape_pct"],
        "median_ape_pct": metrics["median_ape_pct"],
        "bias_usd": metrics["bias_usd"],
        "within_10_pct": metrics["within_10_pct"],
        "within_20_pct": metrics["within_20_pct"],
        "note": note,
    }


def _oof_for_models(
    frame: pd.DataFrame, models: tuple[str, ...], splitter: Any
) -> dict[str, np.ndarray]:
    predictions = {name: np.full(len(frame), np.nan) for name in models}
    groups = frame["neighborhood"] if isinstance(splitter, GroupKFold) else None
    for train_idx, test_idx in splitter.split(frame, groups=groups):
        train, test = frame.iloc[train_idx], frame.iloc[test_idx]
        for name in models:
            predictions[name][test_idx] = _fit_predict(name, train, test)
    return predictions


def sensitivity_rows(
    primary: pd.DataFrame, full: pd.DataFrame, winner: str
) -> list[dict[str, Any]]:
    """Fixed sensitivity set (plan §4.3): winner + both baselines each."""
    models = (winner, "median_baseline", "sqft_baseline")
    rows: list[dict[str, Any]] = []

    train = primary[primary["yr_sold"] <= 2009]
    test = primary[primary["yr_sold"] == 2010]
    for name in models:
        rows.append(
            _scenario_row(
                "temporal_2010",
                name,
                len(train),
                test["sale_price"].to_numpy(dtype=float),
                _fit_predict(name, train, test),
                "train Yr Sold <= 2009, test 2010 (partial year, crisis drift)",
            )
        )

    grouped = _oof_for_models(primary, models, GroupKFold(n_splits=5))
    for name in models:
        rows.append(
            _scenario_row(
                "neighbourhood_groupkfold",
                name,
                len(primary) - len(primary) // 5,
                primary["sale_price"].to_numpy(dtype=float),
                grouped[name],
                "GroupKFold by Neighborhood: unseen-neighbourhood error",
            )
        )

    normal = primary[primary["sale_condition"] == "Normal"].reset_index(drop=True)
    normal_oof = _oof_for_models(
        normal, models, KFold(n_splits=5, shuffle=True, random_state=42)
    )
    for name in models:
        rows.append(
            _scenario_row(
                "normal_only_refit",
                name,
                len(normal) - len(normal) // 5,
                normal["sale_price"].to_numpy(dtype=float),
                normal_oof[name],
                "5-fold OOF refit on Normal sales only (primary population)",
            )
        )

    full_reset = full.reset_index(drop=True)
    full_oof = _oof_for_models(
        full_reset, models, KFold(n_splits=5, shuffle=True, random_state=42)
    )
    for name in models:
        rows.append(
            _scenario_row(
                "include_outliers_refit",
                name,
                len(full_reset) - len(full_reset) // 5,
                full_reset["sale_price"].to_numpy(dtype=float),
                full_oof[name],
                "5-fold OOF refit including the 5 Gr Liv Area > 4000 outliers",
            )
        )
    return rows


def fit_final(primary: pd.DataFrame, winner: str) -> Pipeline:
    """Winner family refit on all primary rows (calculator; no pickle)."""
    model = make_model(winner)
    model.fit(primary[list(MODEL_FEATURES)], primary["sale_price"])
    return model


def permutation_split(
    primary: pd.DataFrame, winner: str
) -> tuple[Pipeline, pd.DataFrame, pd.Series]:
    """Fixed 80/20 split (seed 42, stratified by band) for importance."""
    train, test = train_test_split(
        primary,
        test_size=0.2,
        random_state=42,
        stratify=primary["price_band"],
    )
    model = make_model(winner)
    model.fit(train[list(MODEL_FEATURES)], train["sale_price"])
    return model, test, test["sale_price"]


def defaults_and_ranges(
    primary: pd.DataFrame,
) -> tuple[pd.DataFrame, dict[str, tuple[float, float]]]:
    """Median/mode template row + observed ranges (descriptive, plan §6.3)."""
    template: dict[str, Any] = {}
    for column in MODEL_FEATURES:
        if column in NOMINAL_FEATURES:
            template[column] = primary[column].mode(dropna=True).iloc[0]
        else:
            template[column] = float(primary[column].median())
    # Non-feature inputs the calculator also needs at their defaults.
    template["year_built"] = float(primary["year_built"].median())
    ranges = {
        column: (float(primary[column].min()), float(primary[column].max()))
        for column in (
            "overall_qual",
            "gr_liv_area",
            "total_bsmt_sf",
            "lot_area",
            "year_built",
            "full_bath",
            "half_bath",
            "garage_cars",
        )
    }
    return pd.DataFrame([template]), ranges


def clamp_inputs(
    inputs: dict[str, Any], ranges: dict[str, tuple[float, float]]
) -> dict[str, Any]:
    """Clamp numeric what-if inputs to observed primary-sample ranges."""
    clamped = dict(inputs)
    for column, (low, high) in ranges.items():
        if column in clamped:
            clamped[column] = float(min(max(float(clamped[column]), low), high))
    return clamped


def build_what_if_row(
    template: pd.DataFrame,
    inputs: dict[str, Any],
    ranges: dict[str, tuple[float, float]],
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Apply the 10 bounded inputs to the median/mode template row."""
    clamped = clamp_inputs(inputs, ranges)
    row = template.copy()
    for column in (
        "neighborhood",
        "overall_qual",
        "gr_liv_area",
        "total_bsmt_sf",
        "lot_area",
        "full_bath",
        "half_bath",
        "garage_cars",
        "kitchen_qual",
    ):
        if column in clamped:
            row[column] = clamped[column]
    if "year_built" in clamped:
        row["year_built"] = clamped["year_built"]
        row["house_age_2010"] = max(0.0, 2010.0 - float(clamped["year_built"]))
    row["total_bathrooms"] = (
        float(row["full_bath"].iloc[0])
        + 0.5 * float(row["half_bath"].iloc[0])
        + float(row["bsmt_full_bath"].iloc[0])
        + 0.5 * float(row["bsmt_half_bath"].iloc[0])
    )
    row["total_sf"] = float(row["total_bsmt_sf"].iloc[0]) + float(
        row["gr_liv_area"].iloc[0]
    )
    return row, clamped


def predict_what_if(
    fitted: Pipeline,
    template: pd.DataFrame,
    inputs: dict[str, Any],
    ranges: dict[str, tuple[float, float]],
    predicted_band_summary: pd.DataFrame,
) -> dict[str, Any]:
    """Bounded estimate + predicted-band error + ratio interval (§6.3)."""
    row, clamped = build_what_if_row(template, inputs, ranges)
    estimate = float(fitted.predict(row[list(MODEL_FEATURES)])[0])
    band = assign_band(estimate)
    summary = predicted_band_summary[
        predicted_band_summary["predicted_band"] == band
    ].iloc[0]
    return {
        "estimate_usd": estimate,
        "predicted_band": band,
        "band_n": int(summary["n"]),
        "band_mae_usd": float(summary["mae_usd"]),
        "band_median_ape_pct": float(summary["median_ape_pct"]),
        "band_within_10_pct": float(summary["within_10_pct"]),
        "band_within_20_pct": float(summary["within_20_pct"]),
        "interval_low_usd": estimate * float(summary["actual_over_pred_p10"]),
        "interval_high_usd": estimate * float(summary["actual_over_pred_p90"]),
        "clamped_inputs": clamped,
    }
