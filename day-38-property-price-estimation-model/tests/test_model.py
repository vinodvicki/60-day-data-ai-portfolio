"""Frozen specs, baselines, winner rule, clamping, determinism (plan §4)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src import model


def test_frozen_hyperparameters() -> None:
    ridge = model.make_model("ridge").named_steps["model"].regressor
    assert ridge.alpha == 10.0
    forest = model.make_model("random_forest").named_steps["model"].regressor
    assert forest.n_estimators == 300
    assert forest.min_samples_leaf == 2
    assert forest.max_features == "sqrt"
    assert forest.random_state == 42
    hgb = model.make_model("hist_gradient_boosting").named_steps["model"].regressor
    assert hgb.learning_rate == 0.05
    assert hgb.max_iter == 500
    assert hgb.max_leaf_nodes == 31
    assert hgb.min_samples_leaf == 20
    assert hgb.l2_regularization == 0.1
    assert hgb.early_stopping is False
    raw = model.make_model("hgb_raw").named_steps["model"]
    assert not hasattr(raw, "regressor")  # no target transform on comparator
    with pytest.raises(ValueError):
        model.make_model("median_baseline")
    with pytest.raises(ValueError):
        model.make_model("nope")


def test_baselines_from_training_fold_only() -> None:
    train = pd.DataFrame(
        {
            "sale_price": [100_000.0, 200_000.0, 300_000.0],
            "gr_liv_area": [1000.0, 1000.0, 1000.0],
        }
    )
    test = pd.DataFrame({"sale_price": [999_999.0], "gr_liv_area": [1500.0]})
    predictions = model.baseline_predictions(train, test)
    assert predictions["median_baseline"][0] == pytest.approx(200_000.0)
    # Training median $/sq ft = median(100, 200, 300) = 200.
    assert predictions["sqft_baseline"][0] == pytest.approx(300_000.0)


def test_winner_selection_rule() -> None:
    rows = [
        {
            "model": "median_baseline",
            "role": "baseline",
            "mae_usd": 1.0,
            "median_ape_pct": 1.0,
        },
        {
            "model": "hgb_raw",
            "role": "comparator",
            "mae_usd": 2.0,
            "median_ape_pct": 1.0,
        },
        {"model": "ridge", "role": "primary", "mae_usd": 100.0, "median_ape_pct": 9.0},
        {
            "model": "random_forest",
            "role": "primary",
            "mae_usd": 100.0,
            "median_ape_pct": 8.0,
        },
        {
            "model": "hist_gradient_boosting",
            "role": "primary",
            "mae_usd": 100.0,
            "median_ape_pct": 8.0,
        },
    ]
    # MAE tie -> median APE tie -> simpler model (RF before HGB).
    assert model.select_winner(rows) == "random_forest"


def test_oof_covers_every_primary_row_once(
    processed: dict[str, pd.DataFrame], primary: pd.DataFrame
) -> None:
    oof = processed["oof_predictions"]
    assert len(oof) == 2925
    assert oof["record_index"].is_unique
    assert set(oof["record_index"]) == set(primary["record_index"])
    pred_cols = [c for c in oof.columns if c.startswith("pred_")]
    assert len(pred_cols) == 7
    assert oof[pred_cols].notna().all().all()
    comparison = processed["model_comparison"]
    assert int(comparison["is_winner"].astype(str).eq("True").sum()) == 1
    winner = comparison[comparison["is_winner"].astype(str) == "True"].iloc[0]
    baselines = comparison[comparison["role"] == "baseline"]
    assert (winner["mae_usd"] < baselines["mae_usd"]).all()


def test_deterministic_refit_subsample(primary: pd.DataFrame) -> None:
    sample = primary.head(400)
    first = model.make_model("hist_gradient_boosting")
    second = model.make_model("hist_gradient_boosting")
    from src.features import MODEL_FEATURES

    first.fit(sample[list(MODEL_FEATURES)], sample["sale_price"])
    second.fit(sample[list(MODEL_FEATURES)], sample["sale_price"])
    np.testing.assert_allclose(
        first.predict(sample[list(MODEL_FEATURES)]),
        second.predict(sample[list(MODEL_FEATURES)]),
    )


def test_what_if_clamping_and_interval(
    primary: pd.DataFrame, processed: dict[str, pd.DataFrame]
) -> None:
    template, ranges = model.defaults_and_ranges(primary)
    assert ranges["gr_liv_area"][1] <= 4000.0
    fitted = model.fit_final(primary, "ridge")
    result = model.predict_what_if(
        fitted,
        template,
        {
            "neighborhood": str(template.iloc[0]["neighborhood"]),
            "overall_qual": 99.0,
            "gr_liv_area": 999_999.0,
            "total_bsmt_sf": -5.0,
            "lot_area": float(template.iloc[0]["lot_area"]),
            "year_built": 1200.0,
            "full_bath": 2.0,
            "half_bath": 1.0,
            "garage_cars": 99.0,
            "kitchen_qual": str(template.iloc[0]["kitchen_qual"]),
        },
        ranges,
        processed["predicted_band_summary"],
    )
    clamped = result["clamped_inputs"]
    assert clamped["gr_liv_area"] == ranges["gr_liv_area"][1]
    assert clamped["total_bsmt_sf"] == ranges["total_bsmt_sf"][0]
    assert clamped["overall_qual"] == ranges["overall_qual"][1]
    assert clamped["year_built"] == ranges["year_built"][0]
    assert clamped["garage_cars"] == ranges["garage_cars"][1]
    assert result["interval_low_usd"] < result["estimate_usd"]
    assert result["interval_high_usd"] > result["estimate_usd"]
    summary = processed["predicted_band_summary"]
    band_row = summary[summary["predicted_band"] == result["predicted_band"]].iloc[0]
    assert result["interval_low_usd"] == pytest.approx(
        result["estimate_usd"] * band_row["actual_over_pred_p10"]
    )
    assert result["band_mae_usd"] == pytest.approx(band_row["mae_usd"])
