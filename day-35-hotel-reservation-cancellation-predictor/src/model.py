"""Day 35 — leakage-free cancellation-risk models and evaluation.

Temporal split (train arrivals < 2017-01-01, test 2017 Jan-Aug), threshold
frozen from a 2016-H2 validation slice before the test period is touched,
prevalence baseline always reported alongside (plan section 2.3).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    log_loss,
    precision_recall_curve,
    roc_auc_score,
    roc_curve,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, OrdinalEncoder, StandardScaler

try:
    from src import features
except ImportError:  # pragma: no cover - direct script execution
    import features  # type: ignore[no-redef]

SEED: int = 42
TRAIN_END: str = "2017-01-01"
VALIDATION_START: str = "2016-07-01"
RISK_TIERS: list[tuple[str, float, float]] = [
    ("0.0-0.2", 0.0, 0.2),
    ("0.2-0.4", 0.2, 0.4),
    ("0.4-0.6", 0.4, 0.6),
    ("0.6-0.8", 0.6, 0.8),
    ("0.8-1.0", 0.8, 1.000001),
]


@dataclass
class FittedModel:
    """A fitted estimator plus the exact feature lists it was trained on."""

    name: str
    estimator: Any
    numeric: list[str]
    categorical: list[str]
    threshold: float

    def predict_risk(self, frame: pd.DataFrame) -> np.ndarray:
        """Predicted P(did not stay) for each row."""
        columns = self.numeric + self.categorical
        proba = self.estimator.predict_proba(frame[columns])
        return np.asarray(proba[:, 1], dtype=float)


def split_temporal(
    frame: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Train = arrivals before 2017-01-01; test = 2017 Jan-Aug arrivals."""
    dates = pd.to_datetime(frame["arrival_date"])
    train = frame[dates < TRAIN_END].copy()
    test = frame[dates >= TRAIN_END].copy()
    return train, test


def _logistic_pipeline(numeric: list[str], categorical: list[str]) -> Pipeline:
    pre = ColumnTransformer(
        [
            ("num", StandardScaler(), numeric),
            (
                "cat",
                OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                categorical,
            ),
        ]
    )
    return Pipeline(
        [
            ("pre", pre),
            ("clf", LogisticRegression(C=1.0, max_iter=1000, random_state=SEED)),
        ]
    )


def _hgb_pipeline(numeric: list[str], categorical: list[str]) -> Pipeline:
    pre = ColumnTransformer(
        [
            ("num", "passthrough", numeric),
            (
                "cat",
                OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1),
                categorical,
            ),
        ]
    )
    n_num = len(numeric)
    categorical_idx = list(range(n_num, n_num + len(categorical)))
    clf = HistGradientBoostingClassifier(
        learning_rate=0.06,
        max_iter=400,
        max_leaf_nodes=31,
        min_samples_leaf=40,
        categorical_features=categorical_idx,
        random_state=SEED,
    )
    return Pipeline([("pre", pre), ("clf", clf)])


_BUILDERS: dict[str, Any] = {
    "logistic_regression": _logistic_pipeline,
    "hist_gradient_boosting": _hgb_pipeline,
}


def _fit_one(
    name: str, train: pd.DataFrame, numeric: list[str], categorical: list[str]
) -> Any:
    estimator = _BUILDERS[name](numeric, categorical)
    estimator.fit(train[numeric + categorical], train[features.TARGET])
    return estimator


def choose_threshold(y_true: np.ndarray, risk: np.ndarray) -> float:
    """Threshold maximising F1 on the validation slice (grid 0.05..0.95)."""
    best_threshold, best_f1 = 0.5, -1.0
    for threshold in np.arange(0.05, 0.951, 0.01):
        predicted = risk >= threshold
        tp = int(((predicted == 1) & (y_true == 1)).sum())
        fp = int(((predicted == 1) & (y_true == 0)).sum())
        fn = int(((predicted == 0) & (y_true == 1)).sum())
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = (
            2 * precision * recall / (precision + recall) if precision + recall else 0.0
        )
        if f1 > best_f1:
            best_f1, best_threshold = f1, float(round(float(threshold), 2))
    return best_threshold


def fit_models(
    train: pd.DataFrame, booking_time: bool = False
) -> dict[str, FittedModel]:
    """Fit both models; thresholds frozen from the 2016-H2 validation slice.

    Threshold-selection models are trained only on arrivals before
    2016-07-01; final models refit on the full training period.
    """
    numeric, categorical = features.feature_lists(booking_time=booking_time)
    dates = pd.to_datetime(train["arrival_date"])
    pre_validation = train[dates < VALIDATION_START]
    validation = train[dates >= VALIDATION_START]
    fitted: dict[str, FittedModel] = {}
    for name in _BUILDERS:
        selector = _fit_one(name, pre_validation, numeric, categorical)
        columns = numeric + categorical
        val_risk = np.asarray(
            selector.predict_proba(validation[columns])[:, 1], dtype=float
        )
        threshold = choose_threshold(validation[features.TARGET].to_numpy(), val_risk)
        estimator = _fit_one(name, train, numeric, categorical)
        fitted[name] = FittedModel(name, estimator, numeric, categorical, threshold)
    return fitted


def metric_row(
    model: str, period: str, y_true: np.ndarray, risk: np.ndarray
) -> dict[str, object]:
    """One evaluation row; AUCs are NaN for a constant (baseline) score."""
    clipped = np.clip(risk, 1e-9, 1 - 1e-9)
    constant = bool(np.all(risk == risk[0])) if len(risk) else True
    return {
        "model": model,
        "period": period,
        "n": len(y_true),
        "prevalence": float(np.mean(y_true)) if len(y_true) else float("nan"),
        "roc_auc": float("nan") if constant else float(roc_auc_score(y_true, risk)),
        "pr_auc": float(average_precision_score(y_true, risk)),
        "brier": float(brier_score_loss(y_true, risk)),
        "log_loss": float(log_loss(y_true, clipped, labels=[0, 1])),
    }


def confusion_row(
    model: str,
    threshold_label: str,
    threshold: float,
    y_true: np.ndarray,
    risk: np.ndarray,
) -> dict[str, object]:
    """Confusion counts + precision/recall/F1 at one threshold."""
    predicted = (risk >= threshold).astype(int)
    tp = int(((predicted == 1) & (y_true == 1)).sum())
    fp = int(((predicted == 1) & (y_true == 0)).sum())
    tn = int(((predicted == 0) & (y_true == 0)).sum())
    fn = int(((predicted == 0) & (y_true == 1)).sum())
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "model": model,
        "threshold_label": threshold_label,
        "threshold": threshold,
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "flagged_share": float(np.mean(predicted)) if len(predicted) else 0.0,
    }


def calibration_table(model: str, y_true: np.ndarray, risk: np.ndarray) -> pd.DataFrame:
    """Observed vs mean predicted rate by predicted-risk decile."""
    frame = pd.DataFrame({"y": y_true, "risk": risk})
    frame["decile"] = pd.qcut(frame["risk"], 10, labels=False, duplicates="drop")
    grouped = (
        frame.groupby("decile")
        .agg(
            n=("y", "size"),
            mean_predicted=("risk", "mean"),
            observed_rate=("y", "mean"),
        )
        .reset_index()
    )
    grouped.insert(0, "model", model)
    grouped["decile"] = grouped["decile"].astype(int) + 1
    return grouped


def risk_tier_table(model: str, y_true: np.ndarray, risk: np.ndarray) -> pd.DataFrame:
    """Observed rate + lift per fixed predicted-probability tier."""
    prevalence = float(np.mean(y_true)) if len(y_true) else float("nan")
    rows: list[dict[str, object]] = []
    for label, low, high in RISK_TIERS:
        mask = (risk >= low) & (risk < high)
        n = int(mask.sum())
        observed = float(np.mean(y_true[mask])) if n else float("nan")
        rows.append(
            {
                "model": model,
                "tier": label,
                "n": n,
                "share": n / len(y_true) if len(y_true) else 0.0,
                "mean_predicted": float(np.mean(risk[mask])) if n else float("nan"),
                "observed_rate": observed,
                "lift_vs_prevalence": observed / prevalence if n else float("nan"),
            }
        )
    return pd.DataFrame(rows)


def segment_table(model: str, test: pd.DataFrame, risk: np.ndarray) -> pd.DataFrame:
    """Headline-model performance by hotel / channel / lead-time band."""
    frame = test.copy()
    frame["risk"] = risk
    rows: list[dict[str, object]] = []
    for dimension in ["hotel", "distribution_channel", "lead_time_band"]:
        for category, group in frame.groupby(dimension, sort=True):
            y = group[features.TARGET].to_numpy()
            r = group["risk"].to_numpy(dtype=float)
            single_class = len(np.unique(y)) < 2
            rows.append(
                {
                    "model": model,
                    "dimension": dimension,
                    "category": str(category),
                    "n": len(group),
                    "prevalence": float(np.mean(y)),
                    "mean_predicted": float(np.mean(r)),
                    "roc_auc": (
                        float("nan") if single_class else float(roc_auc_score(y, r))
                    ),
                    "brier": float(brier_score_loss(y, r)),
                    "small_n_flag": bool(len(group) < 200),
                }
            )
    return pd.DataFrame(rows)


def logistic_coefficients(fitted: FittedModel) -> pd.DataFrame:
    """Odds ratios for the logistic model (one-hot + scaled numerics)."""
    pre = fitted.estimator.named_steps["pre"]
    clf = fitted.estimator.named_steps["clf"]
    names = list(pre.get_feature_names_out())
    coef = np.asarray(clf.coef_[0], dtype=float)
    table = pd.DataFrame(
        {"feature": names, "coefficient": coef, "odds_ratio": np.exp(coef)}
    )
    return table.sort_values("coefficient", key=abs, ascending=False).reset_index(
        drop=True
    )


def permutation_importance_table(
    fitted: FittedModel, test: pd.DataFrame, max_rows: int = 20_000
) -> pd.DataFrame:
    """Permutation importance (ROC-AUC drop) on a fixed test subsample."""
    sample = test.sample(n=min(max_rows, len(test)), random_state=SEED)
    columns = fitted.numeric + fitted.categorical
    result = permutation_importance(
        fitted.estimator,
        sample[columns],
        sample[features.TARGET],
        n_repeats=5,
        random_state=SEED,
        scoring="roc_auc",
    )
    table = pd.DataFrame(
        {
            "feature": columns,
            "importance_mean": np.asarray(result.importances_mean, dtype=float),
            "importance_std": np.asarray(result.importances_std, dtype=float),
        }
    )
    return table.sort_values("importance_mean", ascending=False).reset_index(drop=True)


def curve_points(
    y_true: np.ndarray, risk: np.ndarray
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """ROC and PR curve points for charting (downsampled to <=400 rows)."""
    fpr, tpr, _ = roc_curve(y_true, risk)
    precision, recall, _ = precision_recall_curve(y_true, risk)
    roc = pd.DataFrame({"fpr": fpr, "tpr": tpr})
    pr = pd.DataFrame({"recall": recall, "precision": precision})
    if len(roc) > 400:
        roc = roc.iloc[:: len(roc) // 400 + 1]
    if len(pr) > 400:
        pr = pr.iloc[:: len(pr) // 400 + 1]
    return roc.reset_index(drop=True), pr.reset_index(drop=True)
