"""Pure ranking / calibration metrics on (y_true, y_score) (plan 4.5).

Deterministic tie handling everywhere: stable sort by score descending,
then ``row_index`` ascending. ``numpy.argpartition`` is never used.
"""

from __future__ import annotations

import math
from collections.abc import Callable

import numpy as np
from numpy.typing import NDArray

FloatArray = NDArray[np.float64]
IntArray = NDArray[np.int64]


def ranking_order(score: FloatArray, row_index: IntArray) -> IntArray:
    """Indices sorted by score desc, then row_index asc (stable)."""
    order = np.lexsort((row_index, -score))
    return order.astype(np.int64)


def average_precision(
    y_true: IntArray, score: FloatArray, row_index: IntArray
) -> float:
    """PR-AUC as average precision over the locked ranking order."""
    positives = int(y_true.sum())
    if positives == 0:
        raise ValueError("average precision undefined with no positives")
    ranked_y = y_true[ranking_order(score, row_index)].astype(np.float64)
    cumulative_tp = np.cumsum(ranked_y)
    ranks = np.arange(1, len(ranked_y) + 1, dtype=np.float64)
    precision_at_rank = cumulative_tp / ranks
    return float((precision_at_rank * ranked_y).sum() / positives)


def roc_auc(y_true: IntArray, score: FloatArray) -> float:
    """ROC-AUC via Mann-Whitney U with average ranks for ties."""
    positives = int(y_true.sum())
    negatives = len(y_true) - positives
    if positives == 0 or negatives == 0:
        raise ValueError("ROC-AUC undefined for a single class")
    order = np.argsort(score, kind="stable")
    sorted_score = score[order]
    ranks = np.empty(len(score), dtype=np.float64)
    start = 0
    while start < len(score):
        end = start
        while end + 1 < len(score) and sorted_score[end + 1] == sorted_score[start]:
            end += 1
        ranks[order[start : end + 1]] = (start + end) / 2.0 + 1.0
        start = end + 1
    rank_sum_pos = float(ranks[y_true == 1].sum())
    return float(
        (rank_sum_pos - positives * (positives + 1) / 2.0) / (positives * negatives)
    )


def brier(y_true: IntArray, score: FloatArray) -> float:
    """Mean squared probability error."""
    return float(np.mean((score - y_true.astype(np.float64)) ** 2))


def calibration_bins(
    y_true: IntArray, score: FloatArray, n_bins: int = 10
) -> list[dict[str, float | int | None]]:
    """Equal-width bins [0,0.1)...[0.9,1]; empty bins kept with n=0."""
    bins: list[dict[str, float | int | None]] = []
    for b in range(n_bins):
        lower = b / n_bins
        upper = (b + 1) / n_bins
        if b == n_bins - 1:
            mask = (score >= lower) & (score <= upper)
        else:
            mask = (score >= lower) & (score < upper)
        n = int(mask.sum())
        bins.append(
            {
                "bin": b,
                "bin_lower": lower,
                "bin_upper": upper,
                "n": n,
                "mean_predicted": float(score[mask].mean()) if n else None,
                "observed_rate": float(y_true[mask].mean()) if n else None,
            }
        )
    return bins


def expected_calibration_error(y_true: IntArray, score: FloatArray) -> float:
    """ECE = sum_b (n_b / N) * |mean_pred_b - observed_b| over 10 bins."""
    total = len(y_true)
    ece = 0.0
    for entry in calibration_bins(y_true, score):
        n = int(entry["n"])  # type: ignore[arg-type]
        if n == 0:
            continue
        mean_pred = float(entry["mean_predicted"])  # type: ignore[arg-type]
        observed = float(entry["observed_rate"])  # type: ignore[arg-type]
        ece += (n / total) * abs(mean_pred - observed)
    return float(ece)


def threshold_metrics(
    y_true: IntArray, score: FloatArray, threshold: float
) -> dict[str, float | int]:
    """Confusion counts and precision/recall/F1 alerting at >= threshold."""
    alert = score >= threshold
    tp = int(((alert) & (y_true == 1)).sum())
    fp = int(((alert) & (y_true == 0)).sum())
    tn = int(((~alert) & (y_true == 0)).sum())
    fn = int(((~alert) & (y_true == 1)).sum())
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2.0 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "precision": float(precision),
        "recall": float(recall),
        "f1": float(f1),
        "alert_count": tp + fp,
        "alert_rate": float((tp + fp) / len(y_true)),
    }


def alert_budget_metrics(
    y_true: IntArray, score: FloatArray, row_index: IntArray, budget_pct: int
) -> dict[str, float | int]:
    """Precision@k / recall@k / lift for the top budget_pct% scored."""
    n = len(y_true)
    k = min(n, math.ceil(budget_pct / 100.0 * n))
    top = ranking_order(score, row_index)[:k]
    tp = int(y_true[top].sum())
    positives = int(y_true.sum())
    prevalence = positives / n
    precision_at_k = tp / k if k else 0.0
    return {
        "k": k,
        "tp": tp,
        "precision_at_k": float(precision_at_k),
        "recall_at_k": float(tp / positives) if positives else 0.0,
        "lift_vs_prevalence": float(precision_at_k / prevalence) if prevalence else 0.0,
    }


def bootstrap_paired_difference(
    y_true: IntArray,
    score_a: FloatArray,
    score_b: FloatArray,
    row_index: IntArray,
    metric: Callable[[IntArray, FloatArray, IntArray], float],
    resamples: int = 1000,
    seed: int = 42,
) -> tuple[float, float, float]:
    """Paired customer-level bootstrap CI for metric(a) - metric(b)."""
    estimate = metric(y_true, score_a, row_index) - metric(y_true, score_b, row_index)
    rng = np.random.default_rng(seed)
    n = len(y_true)
    differences: list[float] = []
    for _ in range(resamples):
        idx = rng.integers(0, n, size=n).astype(np.int64)
        y_resampled = y_true[idx]
        if int(y_resampled.sum()) == 0 or int(y_resampled.sum()) == n:
            continue
        differences.append(
            metric(y_resampled, score_a[idx], row_index[idx])
            - metric(y_resampled, score_b[idx], row_index[idx])
        )
    lower, upper = np.percentile(np.asarray(differences), [2.5, 97.5])
    return float(estimate), float(lower), float(upper)
