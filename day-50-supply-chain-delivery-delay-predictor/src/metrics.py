"""Evaluation metrics for imbalanced late-delivery classification."""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    roc_auc_score,
)


def confusion_at(
    y_true: np.ndarray, scores: np.ndarray, threshold: float
) -> dict[str, float]:
    """Confusion counts and precision/recall/F1 at a threshold."""
    pred = (scores >= threshold).astype(int)
    tp = int(((pred == 1) & (y_true == 1)).sum())
    fp = int(((pred == 1) & (y_true == 0)).sum())
    fn = int(((pred == 0) & (y_true == 1)).sum())
    tn = int(((pred == 0) & (y_true == 0)).sum())
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "tp": float(tp),
        "fp": float(fp),
        "fn": float(fn),
        "tn": float(tn),
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "alert_rate": float(pred.mean()) if len(pred) else 0.0,
    }


def ranking_metrics(y_true: np.ndarray, scores: np.ndarray) -> dict[str, float]:
    """PR-AUC (primary), ROC-AUC and Brier score."""
    return {
        "pr_auc": float(average_precision_score(y_true, scores)),
        "roc_auc": float(roc_auc_score(y_true, scores)),
        "brier": float(brier_score_loss(y_true, scores)),
        "prevalence": float(np.mean(y_true)),
        "n": float(len(y_true)),
        "positives": float(np.sum(y_true)),
    }


def precision_at_k(
    y_true: np.ndarray, scores: np.ndarray, fraction: float
) -> dict[str, float]:
    """Precision/recall when alerting on the top ``fraction`` of scores.

    Ties break by original order (stable sort) for determinism.
    """
    n = len(y_true)
    k = max(1, round(fraction * n))
    order = np.argsort(-scores, kind="stable")
    top = order[:k]
    hits = int(y_true[top].sum())
    total_pos = int(y_true.sum())
    return {
        "budget_fraction": fraction,
        "k": float(k),
        "hits": float(hits),
        "precision_at_k": hits / k,
        "recall_at_k": hits / total_pos if total_pos else 0.0,
        "lift_vs_prevalence": (hits / k) / (total_pos / n) if total_pos else 0.0,
    }


def scenario_precision(
    sensitivity: float,
    false_positive_rate: float,
    prevalence: float,
) -> float:
    """Precision if prevalence changed but sens/FPR stayed fixed."""
    numerator = sensitivity * prevalence
    denominator = numerator + false_positive_rate * (1.0 - prevalence)
    return numerator / denominator if denominator else 0.0


def calibration_bins(
    y_true: np.ndarray, scores: np.ndarray, n_bins: int = 10
) -> pd.DataFrame:
    """Equal-width calibration table (empty bins kept, count 0)."""
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    rows: list[dict[str, float]] = []
    for i in range(n_bins):
        lo, hi = edges[i], edges[i + 1]
        mask = (scores >= lo) & (scores < hi if i < n_bins - 1 else scores <= hi)
        count = int(mask.sum())
        rows.append(
            {
                "bin_lo": float(lo),
                "bin_hi": float(hi),
                "count": float(count),
                "mean_score": float(scores[mask].mean()) if count else 0.0,
                "observed_rate": float(y_true[mask].mean()) if count else 0.0,
            }
        )
    return pd.DataFrame(rows)


def bootstrap_pr_auc_ci(
    y_true: np.ndarray,
    scores: np.ndarray,
    n_resamples: int = 1000,
    seed: int = 42,
) -> tuple[float, float]:
    """Percentile bootstrap 95% CI for PR-AUC (deterministic)."""
    rng = np.random.default_rng(seed)
    n = len(y_true)
    values: list[float] = []
    for _ in range(n_resamples):
        idx = rng.integers(0, n, size=n)
        if len(np.unique(y_true[idx])) < 2:
            continue
        values.append(float(average_precision_score(y_true[idx], scores[idx])))
    lo, hi = np.percentile(values, [2.5, 97.5])
    return float(np.clip(lo, 0.0, 1.0)), float(np.clip(hi, 0.0, 1.0))


def expected_cost(
    y_true: np.ndarray,
    scores: np.ndarray,
    threshold: float,
    miss_cost: float = 5.0,
    alert_cost: float = 1.0,
) -> float:
    """Mean cost per shipment under a labelled cost assumption."""
    conf = confusion_at(y_true, scores, threshold)
    return float((miss_cost * conf["fn"] + alert_cost * conf["fp"]) / len(y_true))
