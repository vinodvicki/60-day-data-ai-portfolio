"""Hand-computed ranking metrics and bootstrap determinism."""

from __future__ import annotations

import math

import numpy as np
import pytest

from src import metrics


def test_hand_computed_metrics() -> None:
    ranked = ["a", "b", "c", "d", "e"]
    relevant = {"b", "d", "z"}
    assert metrics.hits_at_k(ranked, relevant, 5) == 2
    assert metrics.precision_at_k(ranked, relevant, 5) == pytest.approx(0.4)
    assert metrics.recall_at_k(ranked, relevant, 5) == pytest.approx(2 / 3)
    dcg = 1 / math.log2(3) + 1 / math.log2(5)
    ideal = 1 + 1 / math.log2(3) + 1 / math.log2(4)
    assert metrics.ndcg_at_k(ranked, relevant, 5) == pytest.approx(dcg / ideal)
    assert metrics.hit_rate_at_k(ranked, relevant, 1) == 0.0
    assert metrics.hit_rate_at_k(ranked, relevant, 2) == 1.0


def test_empty_and_short_cases() -> None:
    assert metrics.precision_at_k(["a"], set(), 10) == 0.0
    assert metrics.recall_at_k(["a"], set(), 10) == 0.0
    assert metrics.ndcg_at_k([], {"a"}, 10) == 0.0
    assert metrics.precision_at_k(["a", "b"], {"a"}, 10) == pytest.approx(0.1)


def test_coverage_and_evaluate() -> None:
    recs = {1: ["a", "b"], 2: ["b", "c"]}
    relevant = {1: {"a"}, 2: {"c"}}
    assert metrics.catalog_coverage(recs, 4, 2) == pytest.approx(0.75)
    result = metrics.evaluate_rankings(recs, relevant, 4, ks=(2,))
    assert result["n_customers"] == 2
    assert result["precision_at_2"] == pytest.approx(0.5)


def test_bootstrap_determinism_and_sign() -> None:
    model_values = np.array([0.2, 0.3, 0.1, 0.4, 0.2])
    baseline = np.array([0.1, 0.1, 0.1, 0.1, 0.1])
    first = metrics.bootstrap_paired_difference(model_values, baseline)
    second = metrics.bootstrap_paired_difference(model_values, baseline)
    assert first == second
    assert first[0] == pytest.approx(0.14)
    assert first[1] > 0


def test_per_customer_and_segments() -> None:
    frame = metrics.per_customer_frame(
        {1: ["a", "b"], 2: ["c", "d"]},
        {1: {"a"}, 2: {"d"}},
        {1: "1", 2: "4+"},
        "popularity",
    )
    assert list(frame["hits_at_5"]) == [1, 1]
    summary = metrics.segment_summary(frame)
    assert set(summary["history_segment"]) == {"1", "4+"}
