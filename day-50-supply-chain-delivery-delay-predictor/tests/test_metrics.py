"""Metric unit tests with hand-computed values."""

from __future__ import annotations

import numpy as np
import pytest

from src import metrics


def test_confusion_at_hand_values() -> None:
    y = np.array([1, 1, 0, 0, 1, 0])
    scores = np.array([0.9, 0.4, 0.8, 0.1, 0.6, 0.3])
    conf = metrics.confusion_at(y, scores, 0.5)
    assert conf["tp"] == 2 and conf["fp"] == 1
    assert conf["fn"] == 1 and conf["tn"] == 2
    assert conf["precision"] == pytest.approx(2 / 3)
    assert conf["recall"] == pytest.approx(2 / 3)


def test_precision_at_k_hand_values() -> None:
    y = np.array([1, 0, 1, 0, 0, 1, 0, 0, 0, 0])
    scores = np.array([0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3, 0.2, 0.1, 0.0])
    result = metrics.precision_at_k(y, scores, 0.2)
    assert result["k"] == 2 and result["hits"] == 1
    assert result["precision_at_k"] == pytest.approx(0.5)
    assert result["recall_at_k"] == pytest.approx(1 / 3)


def test_scenario_precision_formula() -> None:
    # sens=0.8, fpr=0.1, prevalence=0.05 -> 0.04 / (0.04+0.095)
    assert metrics.scenario_precision(0.8, 0.1, 0.05) == pytest.approx(0.04 / 0.135)
    assert metrics.scenario_precision(0.8, 0.1, 0.5) > metrics.scenario_precision(
        0.8, 0.1, 0.05
    )


def test_calibration_bins_counts() -> None:
    y = np.array([0, 1, 1, 0])
    scores = np.array([0.05, 0.15, 0.95, 0.85])
    bins = metrics.calibration_bins(y, scores, n_bins=10)
    assert bins["count"].sum() == 4
    assert bins.loc[bins["bin_lo"] == 0.9, "observed_rate"].iloc[0] == 1.0


def test_ranking_metrics_perfect() -> None:
    y = np.array([0, 0, 1, 1])
    scores = np.array([0.1, 0.2, 0.8, 0.9])
    result = metrics.ranking_metrics(y, scores)
    assert result["pr_auc"] == pytest.approx(1.0)
    assert result["roc_auc"] == pytest.approx(1.0)
    assert result["prevalence"] == pytest.approx(0.5)


def test_bootstrap_ci_deterministic_and_ordered() -> None:
    rng = np.random.default_rng(0)
    y = (rng.random(200) < 0.3).astype(int)
    scores = np.clip(y * 0.5 + rng.random(200) * 0.5, 0, 1)
    first = metrics.bootstrap_pr_auc_ci(y, scores, n_resamples=100)
    second = metrics.bootstrap_pr_auc_ci(y, scores, n_resamples=100)
    assert first == second
    assert 0.0 <= first[0] <= first[1] <= 1.0


def test_expected_cost_hand_value() -> None:
    y = np.array([1, 0])
    scores = np.array([0.1, 0.9])  # one FN, one FP at 0.5
    assert metrics.expected_cost(y, scores, 0.5, 5.0, 1.0) == pytest.approx(3.0)
