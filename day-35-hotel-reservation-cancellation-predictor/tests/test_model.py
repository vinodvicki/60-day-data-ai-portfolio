"""Leakage allow-list, temporal split, metrics vs baseline, tiers."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src import features, model


def test_no_leakage_in_feature_lists() -> None:
    for booking_time in (False, True):
        numeric, categorical = features.feature_lists(booking_time=booking_time)
        assert not (set(numeric + categorical) & features.FORBIDDEN_FEATURES)
    with pytest.raises(ValueError):
        features.assert_no_leakage(["lead_time", "reservation_status"])


def test_booking_time_excludes_late_features() -> None:
    numeric, categorical = features.feature_lists(booking_time=True)
    assert not (set(numeric + categorical) & features.BOOKING_TIME_EXCLUDED)


def test_temporal_split_is_disjoint_and_ordered(
    featured: pd.DataFrame,
) -> None:
    train, test = model.split_temporal(featured)
    assert pd.to_datetime(train["arrival_date"]).max() < pd.Timestamp("2017-01-01")
    assert pd.to_datetime(test["arrival_date"]).min() >= pd.Timestamp("2017-01-01")
    assert len(train) + len(test) == len(featured)
    assert 0.30 < train["is_canceled"].mean() < 0.45
    assert 0.30 < test["is_canceled"].mean() < 0.45


def test_choose_threshold_bounds() -> None:
    rng = np.random.default_rng(0)
    y = rng.integers(0, 2, 500)
    risk = np.clip(y * 0.6 + rng.random(500) * 0.4, 0, 1)
    threshold = model.choose_threshold(y, risk)
    assert 0.05 <= threshold <= 0.95


def test_metric_and_confusion_rows() -> None:
    y = np.array([0, 0, 1, 1])
    risk = np.array([0.1, 0.4, 0.6, 0.9])
    row = model.metric_row("toy", "test", y, risk)
    assert row["roc_auc"] == 1.0
    assert row["prevalence"] == 0.5
    confusion = model.confusion_row("toy", "fixed_0.50", 0.5, y, risk)
    assert (confusion["tp"], confusion["fp"]) == (2, 0)
    assert (confusion["tn"], confusion["fn"]) == (2, 0)
    baseline = model.metric_row("base", "test", y, np.full(4, 0.5))
    assert np.isnan(float(baseline["roc_auc"]))  # type: ignore[arg-type]
    assert baseline["pr_auc"] == pytest.approx(0.5)


def test_published_metrics_beat_baseline(
    processed: dict[str, pd.DataFrame],
) -> None:
    metrics = processed["model_metrics.csv"].set_index("model")
    baseline = metrics.loc["prevalence_baseline"]
    for name in ("logistic_regression", "hist_gradient_boosting"):
        assert metrics.loc[name, "roc_auc"] > 0.75
        assert metrics.loc[name, "pr_auc"] > baseline["pr_auc"]
        assert metrics.loc[name, "brier"] < baseline["brier"]
    # Booking-time sensitivity is reported and cannot beat primary by much.
    for name in ("logistic_regression", "hist_gradient_boosting"):
        delta = (
            metrics.loc[f"{name}_booking_time", "roc_auc"]
            - metrics.loc[name, "roc_auc"]
        )
        assert delta < 0.02


def test_risk_tiers_monotone_and_complete(
    processed: dict[str, pd.DataFrame],
) -> None:
    tiers = processed["risk_tiers.csv"]
    assert tiers["share"].sum() == pytest.approx(1.0, abs=1e-5)
    rates = tiers["observed_rate"].to_numpy()
    assert (np.diff(rates) > 0).all()
    assert tiers["lift_vs_prevalence"].iloc[-1] > 1.5
    assert tiers["lift_vs_prevalence"].iloc[0] < 0.6


def test_calibration_deciles_complete(
    processed: dict[str, pd.DataFrame],
) -> None:
    calibration = processed["calibration_deciles.csv"]
    for _, group in calibration.groupby("model"):
        assert len(group) == 10
        assert group["mean_predicted"].is_monotonic_increasing


def test_segment_performance_shape(
    processed: dict[str, pd.DataFrame],
) -> None:
    segments = processed["segment_performance.csv"]
    assert set(segments["dimension"]) == {
        "hotel",
        "distribution_channel",
        "lead_time_band",
    }
    hotels = segments[segments["dimension"] == "hotel"]
    assert set(hotels["category"]) == {"Resort Hotel", "City Hotel"}
    assert hotels["roc_auc"].between(0.5, 1.0).all()


def test_confusion_counts_sum_to_test_n(
    processed: dict[str, pd.DataFrame],
) -> None:
    confusion = processed["confusion_thresholds.csv"]
    metrics = processed["model_metrics.csv"].set_index("model")
    test_n = int(metrics.loc["logistic_regression", "n"])
    totals = confusion[["tp", "fp", "tn", "fn"]].sum(axis=1)
    assert (totals == test_n).all()
    assert set(confusion["threshold_label"]) == {
        "frozen_validation_f1",
        "fixed_0.50",
    }
