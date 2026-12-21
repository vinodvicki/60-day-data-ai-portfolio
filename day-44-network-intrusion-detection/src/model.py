"""Metric helpers: ranking, threshold rule, calibration, scenarios."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, brier_score_loss, roc_auc_score


def confusion_at(
    y_true: np.ndarray, scores: np.ndarray, threshold: float
) -> dict[str, int]:
    """TP/FP/TN/FN predicting attack when score >= threshold."""
    pred = scores >= threshold
    pos = y_true == 1
    return {
        "tp": int((pred & pos).sum()),
        "fp": int((pred & ~pos).sum()),
        "tn": int((~pred & ~pos).sum()),
        "fn": int((~pred & pos).sum()),
    }


def rates(conf: dict[str, int]) -> dict[str, float]:
    """Precision / recall / FPR / accuracy from a confusion dict."""
    tp, fp, tn, fn = conf["tp"], conf["fp"], conf["tn"], conf["fn"]
    total = tp + fp + tn + fn
    return {
        "precision": tp / (tp + fp) if tp + fp else 0.0,
        "recall": tp / (tp + fn) if tp + fn else 0.0,
        "fpr": fp / (fp + tn) if fp + tn else 0.0,
        "accuracy": (tp + tn) / total if total else 0.0,
        "alerts_per_10000": 10000.0 * (tp + fp) / total if total else 0.0,
    }


def ranking_metrics(
    y_true: np.ndarray,
    scores: np.ndarray,
    sample_weight: np.ndarray | None = None,
) -> dict[str, float]:
    """PR-AUC, ROC-AUC and Brier score (optionally weighted)."""
    return {
        "pr_auc": float(
            average_precision_score(y_true, scores, sample_weight=sample_weight)
        ),
        "roc_auc": float(roc_auc_score(y_true, scores, sample_weight=sample_weight)),
        "brier": float(brier_score_loss(y_true, scores, sample_weight=sample_weight)),
    }


def choose_threshold(
    y_true: np.ndarray, scores: np.ndarray, max_fpr: float = 0.01
) -> float:
    """Lowest threshold whose false-positive rate is <= ``max_fpr``.

    Pre-registered operating rule (plan.md §3.6), applied to
    validation scores only. Ties are handled as a block: predicting
    ``score >= threshold`` includes every tied score.
    """
    negatives = int((y_true == 0).sum())
    if negatives == 0:
        return float(np.min(scores)) if len(scores) else 1.0
    order = np.argsort(-scores, kind="stable")
    sorted_scores = scores[order]
    sorted_y = y_true[order]
    cum_fp = np.cumsum(sorted_y == 0)
    # End index of each distinct score value.
    distinct_end = np.flatnonzero(np.r_[sorted_scores[:-1] != sorted_scores[1:], True])
    allowed_fp = max_fpr * negatives
    valid = distinct_end[cum_fp[distinct_end] <= allowed_fp]
    if len(valid) == 0:
        return float(np.nextafter(sorted_scores[0], np.inf))
    return float(sorted_scores[valid[-1]])


def calibration_table(
    y_true: np.ndarray, scores: np.ndarray, bins: int = 10
) -> pd.DataFrame:
    """Equal-width calibration bins with observed attack rate."""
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
    """Precision and alert volume if attack prevalence were different.

    Uses test sensitivity/FPR as if they transported unchanged — a
    scenario calculation, not a forecast (plan.md S5).
    """
    tp_rate = sensitivity * prevalence
    fp_rate = fpr * (1.0 - prevalence)
    alerts = tp_rate + fp_rate
    return {
        "prevalence": prevalence,
        "precision": tp_rate / alerts if alerts else 0.0,
        "alerts_per_10000": 10000.0 * alerts,
        "false_alerts_per_10000": 10000.0 * fp_rate,
        "missed_attacks_per_10000": 10000.0 * (1.0 - sensitivity) * prevalence,
    }
