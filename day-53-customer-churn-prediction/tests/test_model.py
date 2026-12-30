"""Baselines, learners, tuning selection, Platt, importance."""

from __future__ import annotations

import numpy as np
import pandas as pd

from src import features, metrics, model


def test_rule_scores_are_train_tier_rates(
    synthetic_df: pd.DataFrame,
) -> None:
    scores = model.rule_scores(synthetic_df, synthetic_df)
    tiers = features.rule_tier(synthetic_df)
    y = synthetic_df["churn"].to_numpy(dtype=float)
    for tier in range(3):
        expected = float(y[tiers == tier].mean())
        assert np.allclose(scores[tiers == tier], expected)


def test_learners_fit_and_predict_in_unit_interval(
    synthetic_df: pd.DataFrame,
) -> None:
    x = features.transform(synthetic_df, features.PRIMARY_FEATURES)
    y = synthetic_df["churn"].to_numpy(dtype=np.int64)
    for family, config in (
        ("logistic", {"C": 1.0}),
        (
            "hgb",
            {"learning_rate": 0.1, "max_leaf_nodes": 15, "min_samples_leaf": 20},
        ),
    ):
        fitted = model.fit_model(family, config, x, y)
        scores = model.predict_scores(fitted, x)
        assert scores.shape == (len(y),)
        assert bool(((scores >= 0) & (scores <= 1)).all())


def test_tuning_selection_uses_oof_only() -> None:
    rows = [
        {
            "family": "logistic",
            "config": {"C": 0.01},
            "oof_pr_auc": 0.70,
            "oof_brier": 0.10,
        },
        {
            "family": "logistic",
            "config": {"C": 10.0},
            "oof_pr_auc": 0.70,
            "oof_brier": 0.09,
        },
        {
            "family": "logistic",
            "config": {"C": 1.0},
            "oof_pr_auc": 0.69,
            "oof_brier": 0.01,
        },
    ]
    # Highest PR-AUC wins; the 0.70 tie breaks on lower Brier.
    assert model.select_config(rows)["config"] == {"C": 10.0}
    assert len(model.LR_C_GRID) == 4 and len(model.HGB_GRID) == 8


def test_headline_tie_rule() -> None:
    assert model.headline_family(0.800, 0.803) == "logistic"  # gap < 0.005
    assert model.headline_family(0.800, 0.820) == "hgb"
    assert model.headline_family(0.820, 0.800) == "logistic"


def test_platt_fit_on_oof_is_monotone_and_finite() -> None:
    rng = np.random.default_rng(11)
    y = (rng.uniform(size=300) < 0.2).astype(np.int64)
    raw = np.clip(y * 0.5 + rng.uniform(size=300) * 0.5, 0.001, 0.999)
    a, b = model.platt_fit(y, raw.astype(np.float64))
    assert np.isfinite(a) and np.isfinite(b) and a > 0
    calibrated = model.platt_apply(raw.astype(np.float64), a, b)
    order = np.argsort(raw)
    assert bool((np.diff(calibrated[order]) >= -1e-12).all())


def test_oof_predictions_cover_every_row(
    synthetic_df: pd.DataFrame,
) -> None:
    y = synthetic_df["churn"].to_numpy(dtype=np.int64)
    folds = model.grouped_folds(y, features.group_keys(synthetic_df))
    oof = model.oof_predictions(
        synthetic_df, features.PRIMARY_FEATURES, "logistic", {"C": 1.0}, folds
    )
    assert not bool(np.isnan(oof).any())
    rule_oof = model.rule_oof_scores(synthetic_df, folds)
    assert not bool(np.isnan(rule_oof).any())


def test_permutation_importance_determinism(
    synthetic_df: pd.DataFrame,
) -> None:
    y = synthetic_df["churn"].to_numpy(dtype=np.int64)
    folds = model.grouped_folds(y, features.group_keys(synthetic_df))
    kwargs = {
        "df": synthetic_df,
        "feature_list": features.PRIMARY_FEATURES,
        "family": "logistic",
        "config": {"C": 1.0},
        "folds": folds,
        "repeats": 3,
    }
    first = model.permutation_importance_oof(**kwargs)
    second = model.permutation_importance_oof(**kwargs)
    assert [r["mean_drop"] for r in first] == [r["mean_drop"] for r in second]
    names = {str(r["feature_or_block"]) for r in first}
    assert "usage_block" in names
    assert len(first) == 12  # 11 features + grouped usage block
    block = next(r for r in first if r["feature_or_block"] == "usage_block")
    assert block["block_type"] == "grouped_block"
    baseline = metrics.average_precision(
        y,
        model.oof_predictions(
            synthetic_df, features.PRIMARY_FEATURES, "logistic", {"C": 1.0}, folds
        ),
        synthetic_df["row_index"].to_numpy(dtype=np.int64),
    )
    assert abs(float(first[0]["baseline_oof_pr_auc"]) - baseline) < 1e-12
