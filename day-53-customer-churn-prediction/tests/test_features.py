"""Schema, deny-list, transforms and duplicate-group disjointness."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src import features, model


def test_header_normalisation() -> None:
    raw = pd.DataFrame(columns=list(features.RAW_TO_NORMALISED))
    normalised = features.normalise_columns(raw)
    assert list(normalised.columns) == features.ALL_COLUMNS
    with pytest.raises(ValueError):
        features.normalise_columns(pd.DataFrame(columns=["Nope"]))


def test_schema_and_age_determinism(synthetic_df: pd.DataFrame) -> None:
    features.assert_schema(synthetic_df)
    broken = synthetic_df.copy()
    broken.loc[0, "age"] = 99
    with pytest.raises(ValueError):
        features.assert_schema(broken)


def test_leakage_deny_list() -> None:
    for variant, feature_list in features.ABLATION_VARIANTS.items():
        features.assert_no_denied_features(feature_list, variant)
        assert "churn" not in feature_list
        assert "age" not in feature_list
        assert "customer_id" not in features.ALL_COLUMNS
    assert "customer_value" not in features.PRIMARY_FEATURES
    assert len(features.PRIMARY_FEATURES) == 11
    with pytest.raises(ValueError):
        features.assert_no_denied_features(
            [*features.PRIMARY_FEATURES, "customer_value"], "primary"
        )
    with pytest.raises(ValueError):
        features.assert_no_denied_features(["churn"], "primary")


def test_duplicate_stats_and_group_key(synthetic_df: pd.DataFrame) -> None:
    dup_rows, groups, conflicting = features.duplicate_stats(
        synthetic_df, features.GROUP_KEY_COLUMNS
    )
    assert dup_rows >= 2
    assert groups >= 2
    assert conflicting >= 1
    keys = features.group_keys(synthetic_df)
    assert keys[0] == keys[1]
    assert keys[2] == keys[3]
    assert len(keys[0]) == 12


def test_transforms(synthetic_df: pd.DataFrame) -> None:
    matrix = features.transform(synthetic_df, features.PRIMARY_FEATURES)
    assert matrix.shape == (len(synthetic_df), 11)
    zero_row = synthetic_df.iloc[[0]].copy()
    zero_row["seconds_of_use"] = 0
    zero_row["tariff_plan"] = 2
    zero_row["status"] = 2
    transformed = features.transform(zero_row, features.PRIMARY_FEATURES)[0]
    by_name = dict(zip(features.PRIMARY_FEATURES, transformed, strict=True))
    assert by_name["seconds_of_use"] == 0.0  # log1p(0) = 0
    assert by_name["tariff_plan"] == 1.0  # contractual recode
    assert by_name["status"] == 1.0  # non-active recode


def test_duplicate_group_split_disjointness(
    synthetic_df: pd.DataFrame,
) -> None:
    y = synthetic_df["churn"].to_numpy(dtype=np.int64)
    keys = features.group_keys(synthetic_df)
    folds = model.grouped_folds(y, keys)
    assert len(folds) == 5
    for train_idx, val_idx in folds:
        features.assert_split_disjoint(train_idx, val_idx, keys)
    # The conflicting duplicate pair must never straddle a fold.
    for train_idx, val_idx in folds:
        sides = {0 in set(train_idx.tolist()), 1 in set(train_idx.tolist())}
        assert len(sides) == 1
    with pytest.raises(ValueError):
        features.assert_split_disjoint(
            np.array([0], dtype=np.int64), np.array([1], dtype=np.int64), keys
        )


def test_rule_tiers_and_retention_waterfall(
    synthetic_df: pd.DataFrame,
) -> None:
    tiers = features.rule_tier(synthetic_df)
    complainers = synthetic_df["complains"].to_numpy() == 1
    assert bool((tiers[complainers] == 2).all())
    segments = features.retention_segment(synthetic_df)
    assert len(segments) == len(synthetic_df)
    assert set(segments) <= {
        "1_complainers",
        "2_non_active_pay_as_you_go",
        "3_non_active_contractual",
        "4_active_pay_as_you_go_charge_0",
        "5_active_other",
    }
