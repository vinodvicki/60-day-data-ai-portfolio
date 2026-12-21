"""Metric helpers against hand-computed values."""

from __future__ import annotations

import numpy as np

from src.model import (
    calibration_table,
    choose_threshold,
    confusion_at,
    expected_calibration_error,
    rates,
    scenario_metrics,
    wilson_interval,
)


def test_confusion_and_rates() -> None:
    y = np.array([1, 1, 0, 0, 0])
    scores = np.array([0.9, 0.4, 0.8, 0.2, 0.1])
    conf = confusion_at(y, scores, 0.5)
    assert conf == {"tp": 1, "fp": 1, "tn": 2, "fn": 1}
    result = rates(conf)
    assert result["precision"] == 0.5
    assert result["recall"] == 0.5
    assert abs(result["fpr"] - 1 / 3) < 1e-12


def test_choose_threshold_lowest_within_fpr_cap() -> None:
    # 100 negatives: scores 0.01..1.00 step .01 would be messy; use
    # explicit case: cap 1% allows 1 FP among 100 negatives.
    negatives = np.linspace(0.0, 0.99, 100)
    positives = np.array([0.995, 0.6, 0.3])
    y = np.r_[np.zeros(100, dtype=int), np.ones(3, dtype=int)]
    scores = np.r_[negatives, positives]
    threshold = choose_threshold(y, scores, max_fpr=0.01)
    conf = confusion_at(y, scores, threshold)
    assert conf["fp"] <= 1
    # Any lower distinct score would add a second false positive.
    lower = scores[scores < threshold].max()
    assert confusion_at(y, scores, float(lower))["fp"] > 1


def test_choose_threshold_ties_blocked() -> None:
    y = np.array([0, 0, 1, 1])
    scores = np.array([0.5, 0.5, 0.5, 0.9])
    # Threshold 0.5 flags both negatives (FPR 1.0 > cap 0.4), so the
    # rule must move above the tie block.
    threshold = choose_threshold(y, scores, max_fpr=0.4)
    assert threshold == 0.9


def test_calibration_and_ece() -> None:
    y = np.array([0, 0, 1, 1])
    scores = np.array([0.05, 0.15, 0.85, 0.95])
    table = calibration_table(y, scores, bins=10)
    assert int(table["n"].sum()) == 4
    assert 0.0 <= expected_calibration_error(table) <= 1.0


def test_wilson_interval_bounds() -> None:
    low, high = wilson_interval(1, 1)
    assert 0.0 < low < 1.0
    assert high == 1.0
    assert wilson_interval(0, 0) == (0.0, 1.0)


def test_scenario_precision_collapses_at_low_prevalence() -> None:
    high = scenario_metrics(0.99, 0.01, 0.10)
    low = scenario_metrics(0.99, 0.01, 0.001)
    assert high["precision"] > 0.9
    assert low["precision"] < 0.1
    assert abs(low["false_alerts_per_10000"] - 99.9) < 1e-9
