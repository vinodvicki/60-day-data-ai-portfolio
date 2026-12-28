"""Label asserts, feature-set membership and the leakage guard."""

from __future__ import annotations

import pandas as pd
import pytest

from src.features import (
    DERIVED_FEATURES,
    FEATURE_SETS,
    FEATURES,
    INDICATORS,
    LABEL,
    RAW_FEATURES,
    assert_no_leakage,
    build_labels,
    feature_group,
)


def test_feature_set_sizes() -> None:
    assert len(FEATURES) == 27
    assert len(RAW_FEATURES) == 14
    assert len(DERIVED_FEATURES) == 13
    assert len(FEATURE_SETS["all_27"]) == 27
    assert len(FEATURE_SETS["raw_14"]) == 14
    assert len(FEATURE_SETS["no_position_23"]) == 23
    for position in ("X_Minimum", "X_Maximum", "Y_Minimum", "Y_Maximum"):
        assert position not in FEATURE_SETS["no_position_23"]


def test_leakage_guard_all_feature_sets() -> None:
    for columns in FEATURE_SETS.values():
        assert_no_leakage(columns)
        assert not set(columns) & set(INDICATORS)
        assert LABEL not in columns
    with pytest.raises(ValueError, match="leakage"):
        assert_no_leakage([*FEATURES, "Bumps"])
    with pytest.raises(ValueError, match="leakage"):
        assert_no_leakage([LABEL])


def test_build_labels_known(synthetic: tuple[pd.DataFrame, pd.Series]) -> None:
    df, expected = synthetic
    labels = build_labels(df)
    assert labels.tolist() == expected.tolist()


def test_build_labels_rejects_bad_rowsum(
    synthetic: tuple[pd.DataFrame, pd.Series],
) -> None:
    df, _ = synthetic
    df.loc[0, "Bumps"] = 1  # row 0 now has two indicators set
    with pytest.raises(ValueError, match="row sum"):
        build_labels(df)


def test_build_labels_rejects_nonbinary(
    synthetic: tuple[pd.DataFrame, pd.Series],
) -> None:
    df, _ = synthetic
    df.loc[0, "Pastry"] = 2
    with pytest.raises(ValueError, match="outside"):
        build_labels(df)


def test_feature_group() -> None:
    assert feature_group("Steel_Plate_Thickness") == "process_context"
    assert feature_group("Edges_Index") == "derived_indexes"
    with pytest.raises(ValueError, match="unknown"):
        feature_group("nope")
