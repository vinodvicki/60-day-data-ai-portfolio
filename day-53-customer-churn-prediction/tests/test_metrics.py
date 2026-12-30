"""Hand-computed metric values, including ties and edge cases."""

from __future__ import annotations

import numpy as np
import pytest

from src import metrics


def _arrays(
    y: list[int], score: list[float]
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    return (
        np.asarray(y, dtype=np.int64),
        np.asarray(score, dtype=np.float64),
        np.arange(len(y), dtype=np.int64),
    )


def test_average_precision_hand_computed() -> None:
    y, score, idx = _arrays([1, 0, 1, 0], [0.9, 0.8, 0.7, 0.6])
    # Precisions at positive ranks 1 and 3: 1/1 and 2/3 -> mean 5/6.
    assert metrics.average_precision(y, score, idx) == pytest.approx(5 / 6)


def test_average_precision_ties_broken_by_row_index() -> None:
    y, score, idx = _arrays([0, 1], [0.5, 0.5])
    # Tie broken by row_index asc: negative first, precision at rank 2
    # is 1/2, so AP = 0.5. Reversed row_index flips it to 1.0.
    assert metrics.average_precision(y, score, idx) == pytest.approx(0.5)
    reversed_idx = np.asarray([1, 0], dtype=np.int64)
    assert metrics.average_precision(y, score, reversed_idx) == pytest.approx(1.0)


def test_roc_auc_and_brier_hand_computed() -> None:
    y, score, _ = _arrays([1, 0, 1, 0], [0.9, 0.8, 0.7, 0.6])
    assert metrics.roc_auc(y, score) == pytest.approx(0.75)
    assert metrics.brier(y, score) == pytest.approx((0.01 + 0.64 + 0.09 + 0.36) / 4)
    y_tie, score_tie, _ = _arrays([1, 0], [0.5, 0.5])
    assert metrics.roc_auc(y_tie, score_tie) == pytest.approx(0.5)


def test_calibration_bins_and_ece() -> None:
    y, score, _ = _arrays([0, 1, 1], [0.05, 0.15, 0.95])
    bins = metrics.calibration_bins(y, score)
    assert len(bins) == 10
    assert bins[0]["n"] == 1 and bins[1]["n"] == 1 and bins[9]["n"] == 1
    assert bins[5]["n"] == 0 and bins[5]["mean_predicted"] is None
    expected = (abs(0.05 - 0) + abs(0.15 - 1) + abs(0.95 - 1)) / 3
    assert metrics.expected_calibration_error(y, score) == pytest.approx(expected)


def test_threshold_and_alert_budget() -> None:
    y, score, idx = _arrays([1, 0, 1, 0, 1], [0.9, 0.8, 0.4, 0.3, 0.1])
    entry = metrics.threshold_metrics(y, score, 0.25)
    assert (entry["tp"], entry["fp"], entry["tn"], entry["fn"]) == (2, 2, 0, 1)
    assert entry["precision"] == pytest.approx(0.5)
    assert entry["recall"] == pytest.approx(2 / 3)
    budget = metrics.alert_budget_metrics(y, score, idx, 40)
    assert budget["k"] == 2 and budget["tp"] == 1
    assert budget["precision_at_k"] == pytest.approx(0.5)
    assert budget["recall_at_k"] == pytest.approx(1 / 3)
    assert budget["lift_vs_prevalence"] == pytest.approx(0.5 / 0.6)
    # k > n is capped at n.
    assert metrics.alert_budget_metrics(y, score, idx, 500)["k"] == 5


def test_all_negative_edge() -> None:
    y, score, idx = _arrays([0, 0], [0.9, 0.1])
    with pytest.raises(ValueError):
        metrics.average_precision(y, score, idx)
    entry = metrics.threshold_metrics(y, score, 0.25)
    assert entry["recall"] == 0.0 and entry["tp"] == 0


def test_bootstrap_determinism_and_sign() -> None:
    rng = np.random.default_rng(3)
    y = (rng.uniform(size=200) < 0.3).astype(np.int64)
    good = np.clip(y * 0.7 + rng.uniform(size=200) * 0.3, 0, 1)
    bad = rng.uniform(size=200)
    idx = np.arange(200, dtype=np.int64)

    def ap(yy: np.ndarray, ss: np.ndarray, ii: np.ndarray) -> float:
        return metrics.average_precision(yy, ss, ii)

    first = metrics.bootstrap_paired_difference(y, good, bad, idx, ap, 200)
    second = metrics.bootstrap_paired_difference(y, good, bad, idx, ap, 200)
    assert first == second  # seed 42 determinism
    assert first[0] > 0 and first[1] > 0  # good beats random, CI clear of 0
