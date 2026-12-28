"""Multiclass metrics and association effect sizes.

Everything is computed from plain label/probability arrays so the unit
tests can check each function against hand-computed values. Effect
sizes (Cramér's V, epsilon-squared) sit beside every p-value in the
processed tables; Benjamini-Hochberg controls the false discovery rate
across each family of association tests.
"""

from __future__ import annotations

from typing import cast

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    confusion_matrix,
    f1_score,
    log_loss,
    precision_recall_fscore_support,
)


def macro_f1(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """Unweighted mean of per-class F1 (primary metric; imbalance)."""
    return float(f1_score(y_true, y_pred, average="macro", zero_division=0))


def balanced_accuracy(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """Mean per-class recall."""
    return float(balanced_accuracy_score(y_true, y_pred))


def accuracy(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    """Overall accuracy — context only, never the headline."""
    return float(accuracy_score(y_true, y_pred))


def multiclass_log_loss(
    y_true: np.ndarray, proba: np.ndarray, classes: list[str]
) -> float:
    """Multiclass log loss; sklearn wants lexicographic label order."""
    order = sorted(range(len(classes)), key=lambda j: classes[j])
    return float(log_loss(y_true, proba[:, order], labels=sorted(classes)))


def per_class_pr_auc(
    y_true: np.ndarray, proba: np.ndarray, classes: list[str]
) -> dict[str, float]:
    """One-vs-rest average precision per class."""
    out: dict[str, float] = {}
    for j, cls in enumerate(classes):
        binary = (y_true == cls).astype(int)
        out[cls] = float(average_precision_score(binary, proba[:, j]))
    return out


def macro_pr_auc(y_true: np.ndarray, proba: np.ndarray, classes: list[str]) -> float:
    """Macro-averaged one-vs-rest PR-AUC (average precision)."""
    values = per_class_pr_auc(y_true, proba, classes)
    return float(np.mean([values[c] for c in classes]))


def per_class_table(
    y_true: np.ndarray, y_pred: np.ndarray, proba: np.ndarray, classes: list[str]
) -> pd.DataFrame:
    """Per-class precision/recall/F1 with support, prevalence, PR-AUC."""
    precision, recall, f1, support = precision_recall_fscore_support(
        y_true, y_pred, labels=classes, zero_division=0
    )
    pr_auc = per_class_pr_auc(y_true, proba, classes)
    total = len(y_true)
    return pd.DataFrame(
        {
            "fault_type": classes,
            "precision": np.asarray(precision, dtype=float),
            "recall": np.asarray(recall, dtype=float),
            "f1": np.asarray(f1, dtype=float),
            "support": np.asarray(support, dtype=int),
            "prevalence": np.asarray(support, dtype=float) / total,
            "pr_auc": [pr_auc[c] for c in classes],
        }
    )


def confusion_long(
    y_true: np.ndarray, y_pred: np.ndarray, classes: list[str]
) -> pd.DataFrame:
    """Confusion matrix in long form: counts plus row-normalised shares."""
    matrix = confusion_matrix(y_true, y_pred, labels=classes)
    rows: list[dict[str, object]] = []
    for i, true_cls in enumerate(classes):
        row_total = int(matrix[i].sum())
        for j, pred_cls in enumerate(classes):
            count = int(matrix[i, j])
            rows.append(
                {
                    "true_label": true_cls,
                    "predicted_label": pred_cls,
                    "count": count,
                    "row_share": count / row_total if row_total else 0.0,
                }
            )
    return pd.DataFrame(rows)


def bootstrap_macro_f1_ci(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    n_resamples: int = 1000,
    seed: int = 42,
) -> tuple[float, float]:
    """Percentile 95% CI for macro-F1 from resampled test rows."""
    rng = np.random.default_rng(seed)
    n = len(y_true)
    scores = np.empty(n_resamples, dtype=float)
    for b in range(n_resamples):
        idx = rng.integers(0, n, size=n)
        scores[b] = macro_f1(y_true[idx], y_pred[idx])
    low, high = np.percentile(scores, [2.5, 97.5])
    return float(low), float(high)


def cramers_v(table: np.ndarray) -> tuple[float, float, float]:
    """Chi-square test on a contingency table.

    Returns (chi2 statistic, p-value, Cramér's V) where
    V = sqrt(chi2 / (n * min(r-1, c-1))).
    """
    chi2, p_value, _, _ = stats.chi2_contingency(table, correction=False)
    n = float(table.sum())
    k = min(table.shape[0] - 1, table.shape[1] - 1)
    v = float(np.sqrt(float(chi2) / (n * k))) if n and k else 0.0
    return float(chi2), float(p_value), v


def standardised_residuals(table: np.ndarray) -> np.ndarray:
    """Adjusted standardised residuals for a contingency table."""
    observed = table.astype(float)
    n = observed.sum()
    row_share = observed.sum(axis=1, keepdims=True) / n
    col_share = observed.sum(axis=0, keepdims=True) / n
    expected = n * row_share @ col_share
    denom = np.sqrt(expected * (1 - row_share) * (1 - col_share))
    return cast(np.ndarray, (observed - expected) / denom)


def kruskal_epsilon_squared(groups: list[np.ndarray]) -> tuple[float, float, float]:
    """Kruskal-Wallis H, p-value and epsilon-squared effect size.

    epsilon^2 = (H - k + 1) / (n - k), floored at 0, where k is the
    number of groups and n the total sample size.
    """
    result = stats.kruskal(*groups)
    h_stat, p_value = float(result.statistic), float(result.pvalue)
    n = sum(len(g) for g in groups)
    k = len(groups)
    epsilon2 = max(0.0, (h_stat - k + 1) / (n - k)) if n > k else 0.0
    return h_stat, p_value, float(epsilon2)


def bh_fdr(p_values: list[float]) -> list[float]:
    """Benjamini-Hochberg adjusted p-values, original order preserved."""
    m = len(p_values)
    if m == 0:
        return []
    order = np.argsort(p_values)
    ranked = np.asarray(p_values, dtype=float)[order]
    adjusted = ranked * m / (np.arange(m) + 1)
    adjusted = np.minimum.accumulate(adjusted[::-1])[::-1]
    adjusted = np.clip(adjusted, 0.0, 1.0)
    out = np.empty(m, dtype=float)
    out[order] = adjusted
    return [float(x) for x in out]
