"""Baselines, logistic regression, gradient boosting, Platt (plan 4.2-4.6).

Own code on scikit-learn only. Scalers are fitted inside training folds
only; Platt parameters are fitted on train out-of-fold predictions only;
the test holdout is evaluated once with locked configs refit on train.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.preprocessing import StandardScaler

try:
    from src import features, metrics
    from src.features import FloatArray, IntArray
except ImportError:  # pragma: no cover - script-mode fallback
    import features  # type: ignore[no-redef]
    import metrics  # type: ignore[no-redef]
    from features import FloatArray, IntArray  # type: ignore[no-redef]

SEED = 42
LR_C_GRID: list[float] = [0.01, 0.1, 1.0, 10.0]
HGB_GRID: list[dict[str, float | int]] = [
    {"learning_rate": lr, "max_leaf_nodes": leaves, "min_samples_leaf": leaf_min}
    for lr in (0.05, 0.1)
    for leaves in (15, 31)
    for leaf_min in (20, 50)
]


@dataclass
class FittedModel:
    """A fitted learner plus its fold-local scaler (logistic only)."""

    family: str
    config: dict[str, float | int]
    estimator: Any
    scaler: StandardScaler | None


def config_id(family: str, config: dict[str, float | int]) -> str:
    """Deterministic config identifier used in validation_tuning.csv."""
    if family == "logistic":
        return f"lr_c{float(config['C']):g}"
    return (
        f"hgb_lr{float(config['learning_rate']):g}"
        f"_leaves{int(config['max_leaf_nodes'])}"
        f"_minleaf{int(config['min_samples_leaf'])}"
    )


def config_params_string(config: dict[str, float | int]) -> str:
    """Deterministic ``k=v;...`` parameter string, keys sorted."""
    parts = []
    for key in sorted(config):
        value = config[key]
        rendered = f"{float(value):g}" if isinstance(value, float) else str(value)
        parts.append(f"{key}={rendered}")
    return ";".join(parts)


def simplicity_key(
    family: str, config: dict[str, float | int]
) -> tuple[float, float, float]:
    """Lower is simpler: smaller C; fewer leaves, larger min-leaf, lower lr."""
    if family == "logistic":
        return (float(config["C"]), 0.0, 0.0)
    return (
        float(config["max_leaf_nodes"]),
        -float(config["min_samples_leaf"]),
        float(config["learning_rate"]),
    )


def build_estimator(family: str, config: dict[str, float | int]) -> Any:
    """Construct an unfitted estimator with locked fixed settings."""
    if family == "logistic":
        return LogisticRegression(C=float(config["C"]), solver="lbfgs", max_iter=1000)
    if family == "hgb":
        return HistGradientBoostingClassifier(
            learning_rate=float(config["learning_rate"]),
            max_leaf_nodes=int(config["max_leaf_nodes"]),
            min_samples_leaf=int(config["min_samples_leaf"]),
            max_iter=200,
            l2_regularization=0.0,
            early_stopping=False,
            random_state=SEED,
        )
    raise ValueError(f"unknown model family: {family}")


def fit_model(
    family: str,
    config: dict[str, float | int],
    x_train: FloatArray,
    y_train: IntArray,
) -> FittedModel:
    """Fit one model; the logistic scaler sees training rows only."""
    scaler: StandardScaler | None = None
    matrix = x_train
    if family == "logistic":
        scaler = StandardScaler()
        matrix = np.asarray(scaler.fit_transform(x_train), dtype=np.float64)
    estimator = build_estimator(family, config)
    estimator.fit(matrix, y_train)
    return FittedModel(
        family=family, config=dict(config), estimator=estimator, scaler=scaler
    )


def predict_scores(fitted: FittedModel, x: FloatArray) -> FloatArray:
    """Positive-class probabilities in [0, 1]."""
    matrix = x
    if fitted.scaler is not None:
        matrix = np.asarray(fitted.scaler.transform(x), dtype=np.float64)
    probabilities = np.asarray(fitted.estimator.predict_proba(matrix), dtype=np.float64)
    return probabilities[:, 1].astype(np.float64)


def grouped_folds(
    y: IntArray, groups: list[tuple[float, ...]], n_splits: int = 5
) -> list[tuple[IntArray, IntArray]]:
    """StratifiedGroupKFold(5, shuffle, seed 42) index pairs."""
    splitter = StratifiedGroupKFold(n_splits=n_splits, shuffle=True, random_state=SEED)
    dummy_x = np.zeros((len(y), 1), dtype=np.float64)
    # Factorise tuple keys to integer group codes for sklearn.
    codes: dict[tuple[float, ...], int] = {}
    group_codes = np.empty(len(groups), dtype=np.int64)
    for i, key in enumerate(groups):
        group_codes[i] = codes.setdefault(key, len(codes))
    return [
        (train_idx.astype(np.int64), val_idx.astype(np.int64))
        for train_idx, val_idx in splitter.split(dummy_x, y, groups=group_codes)
    ]


def oof_predictions(
    df: pd.DataFrame,
    feature_list: list[str],
    family: str,
    config: dict[str, float | int],
    folds: list[tuple[IntArray, IntArray]],
) -> FloatArray:
    """Out-of-fold scores aligned to ``df`` row order (positional)."""
    matrix = features.transform(df, feature_list)
    y = df[features.LABEL].to_numpy(dtype=np.int64)
    scores = np.full(len(df), np.nan, dtype=np.float64)
    for train_idx, val_idx in folds:
        fitted = fit_model(family, config, matrix[train_idx], y[train_idx])
        scores[val_idx] = predict_scores(fitted, matrix[val_idx])
    if bool(np.isnan(scores).any()):
        raise ValueError("OOF predictions incomplete: a fold was not scored")
    return scores


def rule_scores(train_df: pd.DataFrame, eval_df: pd.DataFrame) -> FloatArray:
    """Rule tier score = train churn rate of the tier (train rows only)."""
    train_tier = features.rule_tier(train_df)
    train_y = train_df[features.LABEL].to_numpy(dtype=np.float64)
    rates = np.zeros(3, dtype=np.float64)
    for tier in range(3):
        mask = train_tier == tier
        rates[tier] = float(train_y[mask].mean()) if mask.any() else 0.0
    return rates[features.rule_tier(eval_df)].astype(np.float64)


def rule_oof_scores(
    df: pd.DataFrame, folds: list[tuple[IntArray, IntArray]]
) -> FloatArray:
    """Rule OOF scores with tier rates fitted on training folds only."""
    scores = np.full(len(df), np.nan, dtype=np.float64)
    for train_idx, val_idx in folds:
        scores[val_idx] = rule_scores(df.iloc[train_idx], df.iloc[val_idx])
    return scores


def _logit(probabilities: FloatArray) -> FloatArray:
    clipped = np.clip(probabilities, 1e-6, 1.0 - 1e-6)
    return np.log(clipped / (1.0 - clipped)).astype(np.float64)


def platt_fit(y_true: IntArray, probabilities: FloatArray) -> tuple[float, float]:
    """Platt scaling: logistic regression of y on logit(p), own wiring.

    Returns (a, b) for p_calibrated = sigmoid(a * logit(p) + b). Fitted
    on train out-of-fold predictions only (caller enforces this).
    """
    logits = _logit(probabilities).reshape(-1, 1)
    calibrator = LogisticRegression(C=1e6, solver="lbfgs", max_iter=1000)
    calibrator.fit(logits, y_true)
    a = float(calibrator.coef_[0][0])
    b = float(calibrator.intercept_[0])
    if not (np.isfinite(a) and np.isfinite(b)):
        raise ValueError("Platt parameters are not finite")
    return a, b


def platt_apply(probabilities: FloatArray, a: float, b: float) -> FloatArray:
    """Apply fitted Platt parameters; monotone in the raw score."""
    z = a * _logit(probabilities) + b
    return (1.0 / (1.0 + np.exp(-z))).astype(np.float64)


def select_config(
    rows: list[dict[str, Any]],
) -> dict[str, Any]:
    """Pick by OOF PR-AUC desc, then OOF Brier asc, then simpler config.

    Each row needs family, config, oof_pr_auc and oof_brier. Selection
    uses validation (OOF) numbers only, never test numbers.
    """
    return min(
        rows,
        key=lambda r: (
            -float(r["oof_pr_auc"]),
            float(r["oof_brier"]),
            simplicity_key(str(r["family"]), r["config"]),
        ),
    )


def headline_family(lr_oof_pr_auc: float, hgb_oof_pr_auc: float) -> str:
    """Headline = better OOF family; gap < 0.005 -> logistic (locked)."""
    if abs(lr_oof_pr_auc - hgb_oof_pr_auc) < 0.005:
        return "logistic"
    return "logistic" if lr_oof_pr_auc > hgb_oof_pr_auc else "hgb"


def permutation_importance_oof(
    df: pd.DataFrame,
    feature_list: list[str],
    family: str,
    config: dict[str, float | int],
    folds: list[tuple[IntArray, IntArray]],
    repeats: int = 10,
) -> list[dict[str, Any]]:
    """OOF permutation importance per feature plus the grouped usage block.

    Within each fold the column(s) are permuted in the held-out fold and
    scored by that fold's model; OOF scores are reassembled and the
    PR-AUC drop recorded. Seeds 42..51 across repeats. The usage block
    is permuted jointly with one shared row permutation.
    """
    y = df[features.LABEL].to_numpy(dtype=np.int64)
    row_index = df["row_index"].to_numpy(dtype=np.int64)
    fold_models: list[tuple[IntArray, FittedModel]] = []
    baseline = np.full(len(df), np.nan, dtype=np.float64)
    matrix = features.transform(df, feature_list)
    for train_idx, val_idx in folds:
        fitted = fit_model(family, config, matrix[train_idx], y[train_idx])
        fold_models.append((val_idx, fitted))
        baseline[val_idx] = predict_scores(fitted, matrix[val_idx])
    baseline_pr_auc = metrics.average_precision(y, baseline, row_index)

    blocks: list[tuple[str, str, list[str]]] = [
        (feature, "single_feature", [feature]) for feature in feature_list
    ]
    usage = [f for f in features.USAGE_BLOCK if f in feature_list]
    if usage:
        blocks.append(("usage_block", "grouped_block", usage))

    results: list[dict[str, Any]] = []
    for name, block_type, columns in blocks:
        drops: list[float] = []
        for repeat in range(repeats):
            rng = np.random.default_rng(SEED + repeat)
            permuted_scores = np.full(len(df), np.nan, dtype=np.float64)
            for val_idx, fitted in fold_models:
                val_df = df.iloc[val_idx].copy()
                permutation = rng.permutation(len(val_idx))
                for column in columns:
                    val_df[column] = val_df[column].to_numpy()[permutation]
                permuted_matrix = features.transform(val_df, feature_list)
                permuted_scores[val_idx] = predict_scores(fitted, permuted_matrix)
            permuted_pr_auc = metrics.average_precision(y, permuted_scores, row_index)
            drops.append(baseline_pr_auc - permuted_pr_auc)
        results.append(
            {
                "feature_or_block": name,
                "block_type": block_type,
                "baseline_oof_pr_auc": baseline_pr_auc,
                "mean_drop": float(np.mean(drops)),
                "std_drop": float(np.std(drops, ddof=1)) if repeats > 1 else 0.0,
                "repeats": repeats,
            }
        )
    results.sort(key=lambda r: -float(r["mean_drop"]))
    for rank, entry in enumerate(results, start=1):
        entry["rank"] = rank
    return results
