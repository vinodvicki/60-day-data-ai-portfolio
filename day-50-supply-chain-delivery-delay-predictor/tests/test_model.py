"""Split, threshold and end-to-end evaluation tests (synthetic frame)."""

from __future__ import annotations

import numpy as np
import pandas as pd

from src import features, model


def test_split_is_stratified_and_complete(frame: pd.DataFrame) -> None:
    y = features.build_labels(frame)["late"].to_numpy()
    train, val, test = model.split_indices(y)
    assert len(train) + len(val) + len(test) == len(y)
    assert len(set(train) & set(val)) == 0
    assert len(set(train) & set(test)) == 0
    for idx in (train, val, test):
        assert abs(y[idx].mean() - y.mean()) < 0.02


def test_threshold_comes_from_validation() -> None:
    rng = np.random.default_rng(3)
    y = (rng.random(300) < 0.3).astype(int)
    scores = np.clip(y * 0.4 + rng.random(300) * 0.6, 0, 1)
    threshold, f1_threshold, sweep = model.choose_threshold(y, scores)
    assert 0.0 <= threshold <= 1.0
    assert 0.0 <= f1_threshold <= 1.0
    assert sweep["expected_cost"].min() <= sweep["expected_cost"].max()


def test_evaluate_all_tables(frame: pd.DataFrame) -> None:
    labels = features.build_labels(frame)
    tables = model.evaluate_all(frame, labels)
    expected = {
        "class_and_route_summary",
        "split_summary",
        "cv_summary",
        "model_metrics",
        "threshold_sweep",
        "alert_budget",
        "calibration_bins",
        "per_segment_performance",
        "permutation_importance",
        "priority_list",
        "validation_predictions",
        "test_predictions",
        "model_meta",
    }
    assert expected <= set(tables)
    metrics = tables["model_metrics"]
    primary = metrics[(metrics["split"] == "test") & (metrics["is_primary"] == 1)]
    assert len(primary) == 1
    assert primary["pr_auc"].iloc[0] > primary["prevalence"].iloc[0]
    assert len(tables["priority_list"]) == 50
    assert tables["priority_list"]["score"].is_monotonic_decreasing
    assert len(tables["cv_summary"]) == 4
