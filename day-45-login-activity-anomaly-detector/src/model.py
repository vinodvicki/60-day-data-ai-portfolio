"""Rules, model builders, calibration, thresholds and metric helpers.

Day 45 protocol (plan.md sections 5-6): pre-registered outcome-free
rules R1-R7, IsolationForest on normal-only train, logistic and
HistGradientBoosting small grids, winner by full-validation PR-AUC,
Platt calibration on val-A, threshold = lowest val-B threshold with
FPR <= 1%. Synthetic data only; no threshold here is deployable.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier, IsolationForest
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

SEED = 42
ML_MODELS = ("isolation_forest", "logistic", "histgb")
PROBABILISTIC_MODELS = ("logistic", "histgb")
LOGISTIC_GRID: tuple[dict[str, Any], ...] = ({"C": 0.1}, {"C": 1.0})
HISTGB_GRID: tuple[dict[str, Any], ...] = (
    {"max_leaf_nodes": 31, "learning_rate": 0.06, "max_iter": 300},
    {"max_leaf_nodes": 15, "learning_rate": 0.06, "max_iter": 300},
    {"max_leaf_nodes": 31, "learning_rate": 0.03, "max_iter": 500},
)
RULE_WEIGHTS: dict[str, int] = {
    "R1": 3,
    "R2": 3,
    "R3": 3,
    "R4": 2,
    "R5": 2,
    "R6": 3,
    "R7": 2,
}


def rule_conditions(features: pd.DataFrame) -> dict[str, np.ndarray]:
    """Pre-registered rule conditions R1-R7 (causal features only)."""
    speed = np.expm1(features["log1p_implied_speed_kmh"].to_numpy(dtype=float))
    return {
        "R1": features["user_failures_prior_10m"].to_numpy(dtype=float) >= 5,
        "R2": (features["region_changed_since_last"].to_numpy(dtype=float) == 1)
        & (speed > 900),
        "R3": (features["consecutive_prior_failures"].to_numpy(dtype=float) >= 4)
        & (features["is_new_ip"].to_numpy(dtype=float) == 1),
        "R4": (features["is_new_device"].to_numpy(dtype=float) == 1)
        & (features["is_new_ip"].to_numpy(dtype=float) == 1),
        "R5": (features["user_hour_deviation_z"].to_numpy(dtype=float) >= 3)
        & (features["is_new_ip"].to_numpy(dtype=float) == 1),
        "R6": (features["ip_distinct_users_prior_1h"].to_numpy(dtype=float) >= 10)
        & (features["ip_failures_prior_1h"].to_numpy(dtype=float) >= 10),
        "R7": features["user_failures_prior_1h"].to_numpy(dtype=float) >= 8,
    }


def rule_scores(features: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    """Weighted rule score and any-rule alert flag."""
    conditions = rule_conditions(features)
    score = np.zeros(len(features), dtype=float)
    alert = np.zeros(len(features), dtype=bool)
    for name in sorted(conditions):
        score += RULE_WEIGHTS[name] * conditions[name].astype(float)
        alert |= conditions[name]
    return score, alert


def build_preprocessor(
    numeric: list[str], categorical: list[str], scale: bool
) -> ColumnTransformer:
    """Median-impute numeric (+ optional scaling); one-hot categorical."""
    numeric_steps: list[tuple[str, Any]] = [("impute", SimpleImputer())]
    if scale:
        numeric_steps.append(("scale", StandardScaler()))
    transformers: list[tuple[str, Any, list[str]]] = [
        ("num", Pipeline(numeric_steps), numeric)
    ]
    if categorical:
        transformers.append(
            (
                "cat",
                OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                categorical,
            )
        )
    return ColumnTransformer(transformers)


def make_model(
    name: str,
    numeric: list[str],
    categorical: list[str],
    params: dict[str, Any] | None = None,
    n_normal_train: int = 4096,
) -> Pipeline:
    """One pre-registered model pipeline (plan.md section 6)."""
    params = params or {}
    if name == "isolation_forest":
        estimator: Any = IsolationForest(
            n_estimators=300,
            max_samples=min(4096, n_normal_train),
            max_features=0.8,
            bootstrap=False,
            contamination="auto",
            n_jobs=-1,
            random_state=SEED,
        )
        scale = True
    elif name == "logistic":
        estimator = LogisticRegression(
            C=float(params.get("C", 1.0)),
            class_weight="balanced",
            solver="lbfgs",
            max_iter=1000,
            random_state=SEED,
        )
        scale = True
    elif name == "histgb":
        estimator = HistGradientBoostingClassifier(
            max_leaf_nodes=int(params.get("max_leaf_nodes", 31)),
            learning_rate=float(params.get("learning_rate", 0.06)),
            max_iter=int(params.get("max_iter", 300)),
            class_weight="balanced",
            min_samples_leaf=20,
            l2_regularization=0.1,
            early_stopping=False,
            random_state=SEED,
        )
        scale = False
    else:
        raise ValueError(f"unknown model: {name}")
    return Pipeline(
        [("prep", build_preprocessor(numeric, categorical, scale)), ("clf", estimator)]
    )


def raw_scores(model: Pipeline, name: str, frame: pd.DataFrame) -> np.ndarray:
    """Ranking score: probability, or -decision_function for IF."""
    if name == "isolation_forest":
        return np.asarray(-model.decision_function(frame), dtype=float)
    return np.asarray(model.predict_proba(frame)[:, 1], dtype=float)


class PlattCalibrator:
    """Platt scaling: logistic regression on clipped logit (val-A fit)."""

    def __init__(self) -> None:
        self.model = LogisticRegression(max_iter=1000, random_state=SEED)

    @staticmethod
    def _logit(scores: np.ndarray) -> np.ndarray:
        clipped = np.clip(np.asarray(scores, dtype=float), 1e-12, 1.0 - 1e-12)
        return np.asarray(np.log(clipped / (1.0 - clipped)).reshape(-1, 1), dtype=float)

    def fit(self, scores: np.ndarray, y_true: np.ndarray) -> PlattCalibrator:
        self.model.fit(self._logit(scores), y_true)
        return self

    def predict(self, scores: np.ndarray) -> np.ndarray:
        return np.asarray(
            self.model.predict_proba(self._logit(scores))[:, 1], dtype=float
        )


def confusion_at(
    y_true: np.ndarray, scores: np.ndarray, threshold: float
) -> dict[str, int]:
    """TP/FP/TN/FN alerting when score >= threshold."""
    pred = scores >= threshold
    pos = y_true == 1
    return {
        "tp": int((pred & pos).sum()),
        "fp": int((pred & ~pos).sum()),
        "tn": int((~pred & ~pos).sum()),
        "fn": int((~pred & pos).sum()),
    }


def rates(conf: dict[str, int]) -> dict[str, float]:
    """Precision / recall / FPR / alerts-per-10k from a confusion dict."""
    tp, fp, tn, fn = conf["tp"], conf["fp"], conf["tn"], conf["fn"]
    total = tp + fp + tn + fn
    return {
        "precision": tp / (tp + fp) if tp + fp else 0.0,
        "recall": tp / (tp + fn) if tp + fn else 0.0,
        "fpr": fp / (fp + tn) if fp + tn else 0.0,
        "alerts_per_10000": 10000.0 * (tp + fp) / total if total else 0.0,
    }


def pr_auc(y_true: np.ndarray, scores: np.ndarray) -> float:
    return float(average_precision_score(y_true, scores))


def roc_auc(y_true: np.ndarray, scores: np.ndarray) -> float:
    if len(np.unique(y_true)) < 2:
        return float("nan")
    return float(roc_auc_score(y_true, scores))


def brier(y_true: np.ndarray, scores: np.ndarray) -> float:
    return float(brier_score_loss(y_true, np.clip(scores, 0.0, 1.0)))


def choose_threshold(
    y_true: np.ndarray, scores: np.ndarray, max_fpr: float = 0.01
) -> float:
    """Lowest threshold whose false-positive rate is <= ``max_fpr``.

    Candidates are unique scores; ties alert as a block
    (``score >= threshold``). Applied to val-B only (plan.md s.6).
    """
    negatives = int((y_true == 0).sum())
    if negatives == 0:
        return float(np.min(scores)) if len(scores) else 1.0
    order = np.argsort(-scores, kind="stable")
    sorted_scores = scores[order]
    sorted_y = y_true[order]
    cum_fp = np.cumsum(sorted_y == 0)
    distinct_end = np.flatnonzero(np.r_[sorted_scores[:-1] != sorted_scores[1:], True])
    allowed_fp = max_fpr * negatives
    valid = distinct_end[cum_fp[distinct_end] <= allowed_fp]
    if len(valid) == 0:
        return float(np.nextafter(sorted_scores[0], np.inf))
    return float(sorted_scores[valid[-1]])


def calibration_table(
    y_true: np.ndarray, scores: np.ndarray, bins: int = 10
) -> pd.DataFrame:
    """Equal-width calibration bins with observed anomaly rate."""
    edges = np.linspace(0.0, 1.0, bins + 1)
    index = np.clip(np.digitize(scores, edges[1:-1], right=False), 0, bins - 1)
    rows = []
    for b in range(bins):
        mask = index == b
        rows.append(
            {
                "bin_low": float(edges[b]),
                "bin_high": float(edges[b + 1]),
                "n": int(mask.sum()),
                "mean_score": float(scores[mask].mean()) if mask.any() else np.nan,
                "observed_rate": float(y_true[mask].mean()) if mask.any() else np.nan,
            }
        )
    return pd.DataFrame(rows)


def expected_calibration_error(table: pd.DataFrame) -> float:
    """ECE from a calibration table (n-weighted |score - observed|)."""
    total = int(table["n"].sum())
    if total == 0:
        return 0.0
    filled = table.dropna(subset=["mean_score", "observed_rate"])
    return float(
        (filled["n"] * (filled["mean_score"] - filled["observed_rate"]).abs()).sum()
        / total
    )


def wilson_interval(successes: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Wilson score interval for a binomial proportion."""
    if n == 0:
        return (0.0, 1.0)
    p = successes / n
    denom = 1.0 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return (max(0.0, centre - half), min(1.0, centre + half))


def scenario_metrics(
    sensitivity: float, fpr: float, prevalence: float
) -> dict[str, float]:
    """Precision/alert volume if prevalence differed (plan.md s.6).

    Applies measured test sensitivity/FPR as if they transported
    unchanged -- a scenario calculation, not a forecast.
    """
    tp_rate = sensitivity * prevalence
    fp_rate = fpr * (1.0 - prevalence)
    alerts = tp_rate + fp_rate
    return {
        "prevalence": prevalence,
        "precision": tp_rate / alerts if alerts else 0.0,
        "alerts_per_10000": 10000.0 * alerts,
        "false_alerts_per_10000": 10000.0 * fp_rate,
        "missed_per_10000": 10000.0 * (1.0 - sensitivity) * prevalence,
    }


def select_winner(candidates: list[dict[str, Any]]) -> dict[str, Any]:
    """Winner by validation PR-AUC with the plan's tie-breaks.

    Exact tie (<1e-12): lower validation Brier wins, and a
    probabilistic model beats IsolationForest (so calibrated alert
    probabilities exist).
    """
    best: dict[str, Any] | None = None
    for candidate in candidates:
        if best is None:
            best = candidate
            continue
        diff = float(candidate["pr_auc"]) - float(best["pr_auc"])
        if diff > 1e-12:
            best = candidate
        elif abs(diff) <= 1e-12:
            cand_prob = candidate["model"] in PROBABILISTIC_MODELS
            best_prob = best["model"] in PROBABILISTIC_MODELS
            if (
                cand_prob
                and not best_prob
                or cand_prob == best_prob
                and float(candidate.get("brier", math.inf))
                < float(best.get("brier", math.inf))
            ):
                best = candidate
    if best is None:
        raise ValueError("no candidates")
    return best
