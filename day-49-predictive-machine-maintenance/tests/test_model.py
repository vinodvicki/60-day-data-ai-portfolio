"""Split, frozen hyperparameters, selection, calibration, priority list."""

from __future__ import annotations

import numpy as np
import pandas as pd
from conftest import make_frame

from src import model


def test_split_stratified_disjoint_reproducible() -> None:
    frame = make_frame(1000)
    train, validation, test = model.make_splits(frame)
    assert (len(train), len(validation), len(test)) == (600, 200, 200)
    assert set(train["UDI"]).isdisjoint(validation["UDI"])
    assert set(train["UDI"]).isdisjoint(test["UDI"])
    assert set(train["UDI"]) | set(validation["UDI"]) | set(test["UDI"]) == set(
        frame["UDI"]
    )
    for part in (train, validation, test):
        assert abs(part["Machine failure"].mean() - 0.05) < 0.01
    again = model.make_splits(frame)
    assert list(again[2]["UDI"]) == list(test["UDI"])


def test_frozen_hyperparameters() -> None:
    for model_id in ("logreg_raw", "logreg_engineered"):
        clf = model.build_pipeline(model_id).named_steps["clf"]
        params = clf.get_params()
        assert params["C"] == 1.0
        assert params["solver"] == "lbfgs"
        assert params["max_iter"] == 1000
        assert params["class_weight"] == "balanced"
    rf = model.build_pipeline("random_forest_engineered").named_steps["clf"]
    params = rf.get_params()
    assert params["n_estimators"] == 500
    assert params["min_samples_leaf"] == 2
    assert params["max_features"] == "sqrt"
    assert params["class_weight"] == "balanced_subsample"
    assert params["random_state"] == 42
    assert params["n_jobs"] == 1


def test_primary_selection_tie_break() -> None:
    assert (
        model.select_primary(
            {
                "logreg_raw": 0.40,
                "logreg_engineered": 0.404,
                "random_forest_engineered": 0.80,
            }
        )
        == "random_forest_engineered"
    )
    # Within 0.005 of best: simpler model wins.
    assert (
        model.select_primary(
            {
                "logreg_raw": 0.798,
                "logreg_engineered": 0.799,
                "random_forest_engineered": 0.80,
            }
        )
        == "logreg_raw"
    )
    assert (
        model.select_primary(
            {
                "logreg_raw": 0.70,
                "logreg_engineered": 0.799,
                "random_forest_engineered": 0.80,
            }
        )
        == "logreg_engineered"
    )


def test_platt_monotonic() -> None:
    scores = np.linspace(0.01, 0.99, 100)
    y = (scores > 0.5).astype(int)
    platt = model.fit_platt(scores, y)
    calibrated = model.apply_platt(platt, scores)
    assert np.all(np.diff(calibrated) >= 0)
    assert list(np.argsort(scores)) == list(np.argsort(calibrated))


def test_run_modelling_tables_and_priority() -> None:
    frame = make_frame(1000)
    results = model.run_modelling(frame)
    assert len(results["model_metrics"]) == 12
    assert len(results["alert_budget"]) == 12
    assert len(results["per_mode_recall"]) == 15
    assert len(results["test_predictions"]) == 200
    priority = results["priority_list"]
    assert len(priority) == 50
    assert list(priority["rank"]) == list(range(1, 51))
    assert priority["risk_score"].is_monotonic_decreasing
    test_udis = set(results["splits"]["test"]["UDI"])
    assert set(priority["UDI"]) <= test_udis
    # No resampling: train size into fit equals the split size.
    assert results["split_summary"].loc[0, "n"] == 600
    assert results["primary_model"] in model.ML_MODELS


def test_preprocessing_fitted_on_train_only() -> None:
    frame = make_frame(1000)
    train, _, _ = model.make_splits(frame)
    pipe = model.build_pipeline("logreg_raw")
    x_train = model.feature_frame(train, "logreg_raw")
    pipe.fit(x_train, train["Machine failure"])
    scaler = pipe.named_steps["prep"].named_transformers_["numeric"]
    expected = x_train["Air temperature [K]"].mean()
    assert abs(float(scaler.mean_[0]) - float(expected)) < 1e-9
    assert isinstance(pipe.predict_proba(x_train.head()), np.ndarray)
    assert isinstance(x_train, pd.DataFrame)
