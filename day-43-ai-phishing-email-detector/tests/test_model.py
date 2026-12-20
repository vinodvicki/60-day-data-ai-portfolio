"""Metric, threshold, calibration and dashboard-scoring tests."""

from __future__ import annotations

import pandas as pd
import pytest

from src.model import (
    calibration_bins,
    choose_threshold,
    confusion,
    expected_calibration_error,
    metrics_at_threshold,
    ranking_metrics,
    sigmoid,
    tfidf_contributions,
)


def test_confusion_counts() -> None:
    assert confusion([1, 1, 0, 0], [1, 0, 1, 0]) == {"tp": 1, "fp": 1, "tn": 1, "fn": 1}


def test_metrics_at_threshold_hand_values() -> None:
    m = metrics_at_threshold([1, 1, 0, 0], [0.9, 0.4, 0.8, 0.1], 0.5)
    assert m["precision"] == pytest.approx(0.5)
    assert m["recall"] == pytest.approx(0.5)
    assert m["fpr"] == pytest.approx(0.5)


def test_ranking_metrics_perfect() -> None:
    m = ranking_metrics([0, 0, 1, 1], [0.1, 0.2, 0.8, 0.9])
    assert m["pr_auc"] == pytest.approx(1.0)
    assert m["roc_auc"] == pytest.approx(1.0)
    assert m["brier"] < 0.05


def test_choose_threshold_respects_fpr_cap() -> None:
    y = [1] * 10 + [0] * 100
    scores = [0.99] * 10 + [0.98] + [0.1] * 99
    thr = choose_threshold(y, scores, max_fpr=0.01)
    assert metrics_at_threshold(y, scores, thr)["fpr"] <= 0.01
    assert thr == pytest.approx(0.98)


def test_calibration_bins_and_ece() -> None:
    bins = calibration_bins([0, 1], [0.05, 0.95])
    assert bins["n"].sum() == 2
    assert expected_calibration_error(bins) == pytest.approx(0.05)


def test_sigmoid_extremes() -> None:
    assert sigmoid(0) == pytest.approx(0.5)
    assert sigmoid(50) > 0.999
    assert sigmoid(-50) < 0.001


def test_tfidf_contributions_sign_and_sort() -> None:
    vocab = pd.DataFrame(
        {
            "term": ["password", "lunch", "your account"],
            "idf": [2.0, 2.0, 3.0],
            "coefficient": [2.0, -2.0, 1.5],
        }
    )
    out = tfidf_contributions("your account password lunch", vocab)
    assert out[0][2] >= out[-1][2]
    assert {t: c for t, _, c in out}["lunch"] < 0
