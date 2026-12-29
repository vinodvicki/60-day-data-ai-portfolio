"""Ranking metrics: P@K, R@K, NDCG@K, HitRate@K, coverage, bootstrap.

Pure functions on ranked lists and relevant sets. Binary relevance.
Precision@K is the primary metric (roadmap deliverable); Recall@K has
an arithmetic ceiling because relevant baskets average 20+ items.
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence

import numpy as np
import pandas as pd


def hits_at_k(ranked: Sequence[str], relevant: set[str], k: int) -> int:
    return sum(1 for item in ranked[:k] if item in relevant)


def precision_at_k(ranked: Sequence[str], relevant: set[str], k: int) -> float:
    if k <= 0:
        raise ValueError("k must be positive")
    return hits_at_k(ranked, relevant, k) / k


def recall_at_k(ranked: Sequence[str], relevant: set[str], k: int) -> float:
    if not relevant:
        return 0.0
    return hits_at_k(ranked, relevant, k) / len(relevant)


def ndcg_at_k(ranked: Sequence[str], relevant: set[str], k: int) -> float:
    if not relevant:
        return 0.0
    dcg = sum(
        1.0 / math.log2(rank + 2)
        for rank, item in enumerate(ranked[:k])
        if item in relevant
    )
    ideal = sum(1.0 / math.log2(rank + 2) for rank in range(min(k, len(relevant))))
    return dcg / ideal if ideal > 0 else 0.0


def hit_rate_at_k(ranked: Sequence[str], relevant: set[str], k: int) -> float:
    return 1.0 if hits_at_k(ranked, relevant, k) > 0 else 0.0


def catalog_coverage(
    recommendations: Mapping[int, Sequence[str]], catalog_size: int, k: int
) -> float:
    """Share of train catalog recommended to at least one customer."""
    if catalog_size <= 0:
        return 0.0
    seen: set[str] = set()
    for ranked in recommendations.values():
        seen.update(ranked[:k])
    return len(seen) / catalog_size


def evaluate_rankings(
    recommendations: Mapping[int, Sequence[str]],
    relevant: Mapping[int, set[str]],
    catalog_size: int,
    ks: tuple[int, ...] = (5, 10),
) -> dict[str, float]:
    """Macro-averaged metrics over customers present in both mappings."""
    customers = sorted(set(recommendations) & set(relevant))
    result: dict[str, float] = {"n_customers": float(len(customers))}
    for k in ks:
        result[f"precision_at_{k}"] = float(
            np.mean(
                [precision_at_k(recommendations[c], relevant[c], k) for c in customers]
            )
        )
        result[f"recall_at_{k}"] = float(
            np.mean(
                [recall_at_k(recommendations[c], relevant[c], k) for c in customers]
            )
        )
        result[f"ndcg_at_{k}"] = float(
            np.mean([ndcg_at_k(recommendations[c], relevant[c], k) for c in customers])
        )
        result[f"hit_rate_at_{k}"] = float(
            np.mean(
                [hit_rate_at_k(recommendations[c], relevant[c], k) for c in customers]
            )
        )
        result[f"catalog_coverage_at_{k}"] = catalog_coverage(
            {c: recommendations[c] for c in customers}, catalog_size, k
        )
    return result


def per_customer_frame(
    recommendations: Mapping[int, Sequence[str]],
    relevant: Mapping[int, set[str]],
    segments: Mapping[int, str],
    model: str,
) -> pd.DataFrame:
    """One row per eligible customer with hits and K=5/10 metrics."""
    rows: list[dict[str, object]] = []
    for customer_id in sorted(set(recommendations) & set(relevant)):
        ranked = recommendations[customer_id]
        rel = relevant[customer_id]
        rows.append(
            {
                "customer_id": customer_id,
                "model": model,
                "relevant_count": len(rel),
                "hits_at_5": hits_at_k(ranked, rel, 5),
                "hits_at_10": hits_at_k(ranked, rel, 10),
                "precision_at_5": precision_at_k(ranked, rel, 5),
                "precision_at_10": precision_at_k(ranked, rel, 10),
                "recall_at_10": recall_at_k(ranked, rel, 10),
                "ndcg_at_10": ndcg_at_k(ranked, rel, 10),
                "history_segment": segments.get(customer_id, ""),
            }
        )
    return pd.DataFrame(rows)


def bootstrap_paired_difference(
    model_values: np.ndarray,
    baseline_values: np.ndarray,
    resamples: int = 1000,
    seed: int = 42,
) -> tuple[float, float, float]:
    """Customer-level paired bootstrap 95% CI for mean difference.

    Returns (mean_difference, ci_low, ci_high). Deterministic by seed.
    """
    model_values = np.asarray(model_values, dtype=np.float64)
    baseline_values = np.asarray(baseline_values, dtype=np.float64)
    if model_values.shape != baseline_values.shape or model_values.size == 0:
        raise ValueError("paired arrays must be non-empty and equal shape")
    diffs = model_values - baseline_values
    rng = np.random.default_rng(seed)
    n = diffs.size
    boot = np.empty(resamples, dtype=np.float64)
    for i in range(resamples):
        boot[i] = diffs[rng.integers(0, n, size=n)].mean()
    low, high = np.percentile(boot, [2.5, 97.5])
    return float(diffs.mean()), float(low), float(high)


def segment_summary(per_customer: pd.DataFrame) -> pd.DataFrame:
    """Mean P@10/R@10/NDCG@10 by history segment and model."""
    grouped = (
        per_customer.groupby(["history_segment", "model"], observed=True)
        .agg(
            n_customers=("customer_id", "count"),
            precision_at_10=("precision_at_10", "mean"),
            recall_at_10=("recall_at_10", "mean"),
            ndcg_at_10=("ndcg_at_10", "mean"),
        )
        .reset_index()
    )
    return grouped
