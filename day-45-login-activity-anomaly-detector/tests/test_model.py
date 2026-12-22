"""Rules, threshold rule, calibration, scenarios, model builders."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.features import NUMERIC_FEATURES
from src.model import (
    PlattCalibrator,
    calibration_table,
    choose_threshold,
    confusion_at,
    expected_calibration_error,
    make_model,
    rates,
    raw_scores,
    rule_conditions,
    rule_scores,
    scenario_metrics,
    select_winner,
    wilson_interval,
)


def _feature_frame(**overrides: float) -> pd.DataFrame:
    row = {name: 0.0 for name in NUMERIC_FEATURES}
    row.update(overrides)
    return pd.DataFrame([row])


def test_rules_fire_on_causal_features() -> None:
    frame = _feature_frame(
        user_failures_prior_10m=6,
        user_failures_prior_1h=9,
        consecutive_prior_failures=5,
        is_new_ip=1,
        is_new_device=1,
        user_hour_deviation_z=4,
        region_changed_since_last=1,
        log1p_implied_speed_kmh=float(np.log1p(1500.0)),
        ip_distinct_users_prior_1h=12,
        ip_failures_prior_1h=12,
    )
    conditions = rule_conditions(frame)
    assert all(bool(values[0]) for values in conditions.values())
    score, alert = rule_scores(frame)
    assert score[0] == 3 + 3 + 3 + 2 + 2 + 3 + 2
    assert bool(alert[0])
    quiet_score, quiet_alert = rule_scores(_feature_frame())
    assert quiet_score[0] == 0
    assert not bool(quiet_alert[0])


def test_choose_threshold_lowest_within_fpr_budget() -> None:
    y = np.array([0] * 100 + [1] * 10)
    scores = np.concatenate([np.linspace(0, 0.99, 100), np.linspace(0.5, 0.95, 10)])
    threshold = choose_threshold(y, scores, max_fpr=0.01)
    conf = confusion_at(y, scores, threshold)
    assert rates(conf)["fpr"] <= 0.01
    lower_candidates = [s for s in np.unique(scores) if s < threshold]
    assert lower_candidates
    lower = max(lower_candidates)
    assert rates(confusion_at(y, scores, float(lower)))["fpr"] > 0.01
    # Tied scores alert as a block.
    tied_y = np.array([0, 0, 1, 1])
    tied_scores = np.array([0.9, 0.9, 0.9, 0.1])
    assert choose_threshold(tied_y, tied_scores, max_fpr=0.0) > 0.9


def test_confusion_rates_wilson_scenario() -> None:
    conf = confusion_at(np.array([1, 1, 0, 0]), np.array([0.9, 0.1, 0.8, 0.2]), 0.5)
    assert conf == {"tp": 1, "fp": 1, "tn": 1, "fn": 1}
    assert rates(conf)["precision"] == 0.5
    low, high = wilson_interval(61, 84)
    assert low < 61 / 84 < high
    assert wilson_interval(0, 0) == (0.0, 1.0)
    scenario = scenario_metrics(0.90, 0.01, 0.001)
    assert scenario["precision"] == pytest.approx(0.083, abs=0.001)
    assert scenario["alerts_per_10000"] == pytest.approx(109.0, abs=1.0)


def test_platt_calibration_monotonic_and_bins() -> None:
    rng = np.random.default_rng(42)
    scores = rng.random(2000)
    y = (rng.random(2000) < scores).astype(int)
    calibrator = PlattCalibrator().fit(scores, y)
    calibrated = calibrator.predict(np.array([0.01, 0.5, 0.99]))
    assert calibrated[0] < calibrated[1] < calibrated[2]
    table = calibration_table(y, calibrator.predict(scores))
    assert table["n"].sum() == 2000
    assert 0.0 <= expected_calibration_error(table) <= 1.0


def test_make_model_all_families_fit_tiny() -> None:
    rng = np.random.default_rng(42)
    frame = pd.DataFrame(
        {
            "signal": np.concatenate([rng.normal(0, 1, 200), rng.normal(3, 1, 50)]),
            "noise": rng.normal(0, 1, 250),
            "device_type": ["laptop"] * 250,
        }
    )
    y = np.array([0] * 200 + [1] * 50)
    for name in ("isolation_forest", "logistic", "histgb"):
        model = make_model(
            name,
            ["signal", "noise"],
            ["device_type"],
            {"C": 0.1} if name == "logistic" else None,
            n_normal_train=200,
        )
        fit_frame = frame[y == 0] if name == "isolation_forest" else frame
        fit_y = y[y == 0] if name == "isolation_forest" else y
        model.fit(fit_frame, fit_y)
        scores = raw_scores(model, name, frame)
        assert scores.shape == (250,)
        assert scores[y == 1].mean() > scores[y == 0].mean()
    with pytest.raises(ValueError):
        make_model("unknown", ["signal"], [])


def test_select_winner_tie_breaks() -> None:
    winner = select_winner(
        [
            {"model": "isolation_forest", "pr_auc": 0.9, "brier": float("inf")},
            {"model": "logistic", "pr_auc": 0.9, "brier": 0.01},
            {"model": "histgb", "pr_auc": 0.8, "brier": 0.001},
        ]
    )
    assert winner["model"] == "logistic"
    winner = select_winner(
        [
            {"model": "logistic", "pr_auc": 0.9, "brier": 0.02},
            {"model": "histgb", "pr_auc": 0.9, "brier": 0.01},
        ]
    )
    assert winner["model"] == "histgb"
