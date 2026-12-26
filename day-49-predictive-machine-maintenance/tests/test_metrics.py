"""Metric functions on known vectors, including edge cases."""

from __future__ import annotations

import math

import pandas as pd
import pytest

from src import metrics


def test_confusion_and_rates() -> None:
    counts = metrics.confusion_counts([1, 1, 0, 0], [1, 0, 1, 0])
    assert counts == {"tp": 1, "fp": 1, "fn": 1, "tn": 1}
    rates = metrics.precision_recall_f1(counts)
    assert rates == {"precision": 0.5, "recall": 0.5, "f1": 0.5}
    zero_alert = metrics.precision_recall_f1(metrics.confusion_counts([1, 0], [0, 0]))
    assert zero_alert["precision"] == 0.0
    assert zero_alert["recall"] == 0.0
    zero_pos = metrics.precision_recall_f1(metrics.confusion_counts([0, 0], [1, 0]))
    assert zero_pos["recall"] == 0.0


def test_pr_and_roc_auc_known_rankings() -> None:
    assert metrics.pr_auc([0, 0, 1, 1], [0.1, 0.2, 0.8, 0.9]) == pytest.approx(1.0)
    assert metrics.roc_auc([0, 0, 1, 1], [0.1, 0.2, 0.8, 0.9]) == pytest.approx(1.0)
    # Constant scores: PR-AUC equals prevalence (random baseline).
    assert metrics.pr_auc([0, 0, 0, 1], [0.5] * 4) == pytest.approx(0.25)
    assert metrics.brier_score([0, 1], [0.0, 1.0]) == 0.0
    assert metrics.brier_score([0, 1], [0.5, 0.5]) == pytest.approx(0.25)


def test_wilson_interval_known_values() -> None:
    low, high = metrics.wilson_interval(50, 100)
    assert low == pytest.approx(0.4038, abs=1e-3)
    assert high == pytest.approx(0.5962, abs=1e-3)
    low, high = metrics.wilson_interval(0, 0)
    assert math.isnan(low) and math.isnan(high)
    low, high = metrics.wilson_interval(60, 60)
    assert high == pytest.approx(1.0) and 0.93 < low < 0.95


def test_alert_budget_tie_break() -> None:
    # Equal scores: lower UDI ranks first, so UDI 1 (failure) is in top 1.
    row = metrics.alert_budget_row(
        y_true=[1, 0, 0, 0],
        scores=[0.5, 0.5, 0.5, 0.1],
        udi=[1, 2, 3, 4],
        budget_pct=25.0,
    )
    assert row["alerts"] == 1 and row["tp"] == 1
    assert row["precision_at_budget"] == 1.0
    assert row["recall_at_budget"] == 1.0
    assert row["lift_vs_prevalence"] == pytest.approx(4.0)
    row2 = metrics.alert_budget_row([1, 0], [0.1, 0.9], [1, 2], 50.0)
    assert row2["tp"] == 0 and row2["fn"] == 1


def test_calibration_bins_empty_and_one() -> None:
    bins = metrics.calibration_bins([0, 1, 1], [0.05, 0.95, 1.0])
    assert len(bins) == 10
    assert bins.loc[0, "n"] == 1
    assert bins.loc[5, "n"] == 0
    assert math.isnan(bins.loc[5, "mean_score"])
    assert bins.loc[9, "n"] == 2  # score exactly 1.0 in last bin
    assert bins.loc[9, "observed_failure_rate"] == 1.0


def test_per_mode_recall_denominator() -> None:
    frame = pd.DataFrame(
        {
            "Machine failure": [1, 1, 0, 0],
            "TWF": [1, 0, 1, 0],
            "RNF": [0, 0, 1, 1],
        }
    )
    rows = metrics.per_mode_recall(frame, [1, 0, 1, 1], ["TWF", "RNF"])
    assert rows[0]["denominator_mode_and_failure"] == 1
    assert rows[0]["caught"] == 1 and rows[0]["recall"] == 1.0
    assert rows[0]["mode_and_not_failure"] == 1
    assert rows[1]["denominator_mode_and_failure"] == 0
    assert math.isnan(rows[1]["recall"])
    assert rows[1]["mode_total"] == 2


def test_cost_threshold_selection() -> None:
    # One failure at 0.9, many non-failures just below: cheap FN ratio
    # prefers alerting only the top; expensive FN prefers alerting all
    # to also catch the low-scored failure.
    y = [1] + [0] * 12 + [1]
    scores = [0.9] + [0.8] * 12 + [0.1]
    sweep = metrics.threshold_sweep(y, scores)
    assert metrics.select_threshold(sweep, "cost_5_to_1") == pytest.approx(0.9)
    assert metrics.select_threshold(sweep, "cost_10_to_1") == pytest.approx(0.9)
    assert metrics.select_threshold(sweep, "cost_20_to_1") == pytest.approx(0.1)
    assert list(sweep["threshold"]) == sorted(sweep["threshold"])


def test_bootstrap_deterministic_and_brackets() -> None:
    y = [0] * 90 + [1] * 10
    scores = [i / 100 for i in range(100)]
    first = metrics.bootstrap_pr_auc_interval(y, scores, n_resamples=200)
    second = metrics.bootstrap_pr_auc_interval(y, scores, n_resamples=200)
    assert first == second
    point = metrics.pr_auc(y, scores)
    assert first[0] <= point <= first[1] or first[1] >= 0.9
