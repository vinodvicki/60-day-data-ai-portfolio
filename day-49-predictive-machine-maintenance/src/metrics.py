"""Pure evaluation metrics: no I/O, no model fitting.

Headline metric is PR-AUC (average precision) with the prevalence
random baseline stated wherever it appears; accuracy is reference-only
because never-alerting scores 96.61% at 3.39% prevalence.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

WILSON_Z = 1.959963984540054  # 95% normal quantile


def confusion_counts(y_true: Any, y_pred: Any) -> dict[str, int]:
    """TP/FP/FN/TN for binary 0/1 vectors."""
    truth = np.asarray(y_true, dtype=int)
    pred = np.asarray(y_pred, dtype=int)
    return {
        "tp": int(((pred == 1) & (truth == 1)).sum()),
        "fp": int(((pred == 1) & (truth == 0)).sum()),
        "fn": int(((pred == 0) & (truth == 1)).sum()),
        "tn": int(((pred == 0) & (truth == 0)).sum()),
    }


def precision_recall_f1(counts: dict[str, int]) -> dict[str, float]:
    """Precision/recall/F1 from confusion counts (0.0 on empty denom)."""
    tp, fp, fn = counts["tp"], counts["fp"], counts["fn"]
    precision = tp / (tp + fp) if tp + fp > 0 else 0.0
    recall = tp / (tp + fn) if tp + fn > 0 else 0.0
    f1 = (
        2.0 * precision * recall / (precision + recall)
        if precision + recall > 0
        else 0.0
    )
    return {"precision": precision, "recall": recall, "f1": f1}


def pr_auc(y_true: Any, scores: Any) -> float:
    """Average precision (PR-AUC); random baseline = prevalence."""
    return float(average_precision_score(np.asarray(y_true), np.asarray(scores)))


def roc_auc(y_true: Any, scores: Any) -> float:
    """ROC-AUC (secondary; flatters at low prevalence)."""
    return float(roc_auc_score(np.asarray(y_true), np.asarray(scores)))


def brier_score(y_true: Any, scores: Any) -> float:
    """Mean squared error of scores against binary outcomes."""
    truth = np.asarray(y_true, dtype=float)
    vals = np.asarray(scores, dtype=float)
    return float(np.mean((vals - truth) ** 2))


def wilson_interval(successes: int, total: int) -> tuple[float, float]:
    """Wilson 95% interval for a binomial proportion; NaNs if total 0."""
    if total == 0:
        return (float("nan"), float("nan"))
    p_hat = successes / total
    denom = 1.0 + WILSON_Z**2 / total
    centre = (p_hat + WILSON_Z**2 / (2.0 * total)) / denom
    half = (
        WILSON_Z
        * math.sqrt(p_hat * (1.0 - p_hat) / total + WILSON_Z**2 / (4.0 * total**2))
        / denom
    )
    return (max(0.0, centre - half), min(1.0, centre + half))


def bootstrap_pr_auc_interval(
    y_true: Any, scores: Any, n_resamples: int = 2000, seed: int = 42
) -> tuple[float, float]:
    """Seeded percentile bootstrap 95% interval for PR-AUC."""
    truth = np.asarray(y_true, dtype=int)
    vals = np.asarray(scores, dtype=float)
    rng = np.random.default_rng(seed)
    estimates: list[float] = []
    for _ in range(n_resamples):
        idx = rng.integers(0, len(truth), len(truth))
        if truth[idx].sum() == 0:
            continue
        estimates.append(float(average_precision_score(truth[idx], vals[idx])))
    low, high = np.percentile(np.asarray(estimates), [2.5, 97.5])
    return (float(low), float(high))


def ranked_order(scores: Any, udi: Any) -> np.ndarray:
    """Indices ranked score descending, UDI ascending tie-break."""
    frame = pd.DataFrame({"score": np.asarray(scores), "udi": np.asarray(udi)})
    ordered = frame.sort_values(
        ["score", "udi"], ascending=[False, True], kind="mergesort"
    )
    result: np.ndarray = ordered.index.to_numpy()
    return result


def alert_budget_row(
    y_true: Any, scores: Any, udi: Any, budget_pct: float
) -> dict[str, Any]:
    """Precision/recall when inspecting the top budget_pct of records."""
    truth = np.asarray(y_true, dtype=int)
    n = len(truth)
    alerts: int = round(n * budget_pct / 100.0)
    order = ranked_order(scores, udi)
    top = order[:alerts]
    tp = int(truth[top].sum())
    fp = alerts - tp
    positives = int(truth.sum())
    fn = positives - tp
    precision = tp / alerts if alerts else 0.0
    recall = tp / positives if positives else 0.0
    prevalence = positives / n if n else 0.0
    return {
        "budget_pct": budget_pct,
        "alerts": alerts,
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision_at_budget": precision,
        "recall_at_budget": recall,
        "lift_vs_prevalence": precision / prevalence if prevalence else 0.0,
    }


def threshold_sweep(y_true: Any, scores: Any) -> pd.DataFrame:
    """Full validation sweep: alert iff score >= threshold (unique scores)."""
    truth = np.asarray(y_true, dtype=int)
    vals = np.asarray(scores, dtype=float)
    rows: list[dict[str, Any]] = []
    for threshold in sorted(set(vals.tolist())):
        counts = confusion_counts(truth, (vals >= threshold).astype(int))
        rates = precision_recall_f1(counts)
        rows.append(
            {
                "threshold": float(threshold),
                **counts,
                **rates,
                "cost_5_to_1": 5 * counts["fn"] + counts["fp"],
                "cost_10_to_1": 10 * counts["fn"] + counts["fp"],
                "cost_20_to_1": 20 * counts["fn"] + counts["fp"],
            }
        )
    return pd.DataFrame(rows)


def select_threshold(sweep: pd.DataFrame, cost_column: str) -> float:
    """Threshold minimising a cost column; ties -> highest threshold."""
    best_cost = sweep[cost_column].min()
    candidates = sweep.loc[sweep[cost_column] == best_cost, "threshold"]
    return float(candidates.max())


def calibration_bins(y_true: Any, scores: Any) -> pd.DataFrame:
    """10 fixed-width bins [0,0.1)...[0.9,1.0]; empty bins kept."""
    truth = np.asarray(y_true, dtype=float)
    vals = np.asarray(scores, dtype=float)
    rows: list[dict[str, Any]] = []
    for i in range(10):
        low, high = i / 10.0, (i + 1) / 10.0
        if i < 9:
            mask = (vals >= low) & (vals < high)
        else:
            mask = (vals >= low) & (vals <= high)
        n = int(mask.sum())
        rows.append(
            {
                "bin_low": low,
                "bin_high": high,
                "n": n,
                "mean_score": float(vals[mask].mean()) if n else float("nan"),
                "observed_failure_rate": (
                    float(truth[mask].mean()) if n else float("nan")
                ),
            }
        )
    return pd.DataFrame(rows)


def per_mode_recall(
    frame: pd.DataFrame, alerts: Any, modes: list[str]
) -> list[dict[str, Any]]:
    """Recall per mode; denominator = mode=1 AND Machine failure=1."""
    alert_arr = np.asarray(alerts, dtype=int)
    failure = frame["Machine failure"].to_numpy(dtype=int)
    rows: list[dict[str, Any]] = []
    for mode in modes:
        mode_arr = frame[mode].to_numpy(dtype=int)
        denom_mask = (mode_arr == 1) & (failure == 1)
        denominator = int(denom_mask.sum())
        caught = int((denom_mask & (alert_arr == 1)).sum())
        rows.append(
            {
                "mode": mode,
                "denominator_mode_and_failure": denominator,
                "caught": caught,
                "recall": caught / denominator if denominator else float("nan"),
                "mode_total": int((mode_arr == 1).sum()),
                "mode_and_not_failure": int(((mode_arr == 1) & (failure == 0)).sum()),
            }
        )
    return rows
