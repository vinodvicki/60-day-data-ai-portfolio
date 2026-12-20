"""Metrics, threshold rule and dashboard scoring for Day 43."""

from __future__ import annotations

import itertools
import math
import re
from collections.abc import Sequence

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

TOKEN_RE = re.compile(r"(?u)\b\w\w+\b")


def confusion(y_true: Sequence[int], y_pred: Sequence[int]) -> dict[str, int]:
    yt = np.asarray(y_true, dtype=int)
    yp = np.asarray(y_pred, dtype=int)
    return {
        "tp": int(((yt == 1) & (yp == 1)).sum()),
        "fp": int(((yt == 0) & (yp == 1)).sum()),
        "tn": int(((yt == 0) & (yp == 0)).sum()),
        "fn": int(((yt == 1) & (yp == 0)).sum()),
    }


def metrics_at_threshold(
    y_true: Sequence[int], scores: Sequence[float], threshold: float
) -> dict[str, float]:
    """Precision/recall/FPR/F1 + confusion counts at one threshold."""
    pred = [1 if s >= threshold else 0 for s in scores]
    c = confusion(y_true, pred)
    precision = c["tp"] / max(c["tp"] + c["fp"], 1)
    recall = c["tp"] / max(c["tp"] + c["fn"], 1)
    fpr = c["fp"] / max(c["fp"] + c["tn"], 1)
    f1 = 2 * precision * recall / max(precision + recall, 1e-12)
    return {
        "threshold": float(threshold),
        "precision": precision,
        "recall": recall,
        "fpr": fpr,
        "f1": f1,
        **{k: float(v) for k, v in c.items()},
    }


def ranking_metrics(y_true: Sequence[int], scores: Sequence[float]) -> dict[str, float]:
    yt = np.asarray(y_true, dtype=int)
    sc = np.asarray(scores, dtype=float)
    brier = float(np.mean((sc - yt) ** 2))
    return {
        "pr_auc": float(average_precision_score(yt, sc)),
        "roc_auc": float(roc_auc_score(yt, sc)),
        "brier": brier,
    }


def choose_threshold(
    y_true: Sequence[int], scores: Sequence[float], max_fpr: float = 0.01
) -> float:
    """Lowest threshold with FPR <= max_fpr (max recall under the cap).

    Candidates are the observed scores. If no candidate satisfies the
    cap, return the threshold minimising FPR, then maximising recall.
    """
    candidates = sorted({float(s) for s in scores})
    feasible = [
        t
        for t in candidates
        if metrics_at_threshold(y_true, scores, t)["fpr"] <= max_fpr
    ]
    if feasible:
        return float(min(feasible))
    best = min(
        candidates,
        key=lambda t: (
            metrics_at_threshold(y_true, scores, t)["fpr"],
            -metrics_at_threshold(y_true, scores, t)["recall"],
        ),
    )
    return float(best)


def calibration_bins(
    y_true: Sequence[int], scores: Sequence[float], n_bins: int = 10
) -> pd.DataFrame:
    yt = np.asarray(y_true, dtype=float)
    sc = np.asarray(scores, dtype=float)
    rows: list[dict[str, float]] = []
    for i in range(n_bins):
        lo, hi = i / n_bins, (i + 1) / n_bins
        mask = (sc >= lo) & (sc < hi if i < n_bins - 1 else sc <= hi)
        n = int(mask.sum())
        rows.append(
            {
                "bin_lo": lo,
                "bin_hi": hi,
                "n": float(n),
                "mean_score": float(sc[mask].mean()) if n else float("nan"),
                "observed_rate": float(yt[mask].mean()) if n else float("nan"),
            }
        )
    return pd.DataFrame(rows)


def expected_calibration_error(bins: pd.DataFrame) -> float:
    total = float(bins["n"].sum())
    if total == 0:
        return float("nan")
    valid = bins[bins["n"] > 0]
    return float(
        (
            (valid["n"] / total) * (valid["mean_score"] - valid["observed_rate"]).abs()
        ).sum()
    )


def tfidf_contributions(
    text: str, vocab: pd.DataFrame
) -> list[tuple[str, float, float]]:
    """Exact linear contributions (term, tfidf value, coef x tfidf).

    Replicates sklearn TfidfVectorizer(sublinear_tf=True, norm='l2',
    token_pattern=r'(?u)\\b\\w\\w+\\b', ngram_range=(1, 2)) using the
    committed vocabulary/idf/coefficient table — no pickle needed.
    """
    tokens = TOKEN_RE.findall(text.lower())
    terms = list(tokens) + [f"{a} {b}" for a, b in itertools.pairwise(tokens)]
    counts: dict[str, int] = {}
    for term in terms:
        counts[term] = counts.get(term, 0) + 1
    lookup = {
        str(row.term): (float(row.idf), float(row.coefficient))
        for row in vocab.itertuples()
    }
    raw: dict[str, float] = {}
    for term, count in counts.items():
        if term in lookup:
            raw[term] = (1.0 + math.log(count)) * lookup[term][0]
    norm = math.sqrt(sum(v * v for v in raw.values())) or 1.0
    out = [
        (term, value / norm, (value / norm) * lookup[term][1])
        for term, value in raw.items()
    ]
    return sorted(out, key=lambda item: item[2], reverse=True)


def sigmoid(value: float) -> float:
    if value >= 0:
        return 1.0 / (1.0 + math.exp(-value))
    exp_v = math.exp(value)
    return exp_v / (1.0 + exp_v)
