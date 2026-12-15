"""Schema, leakage, cleaning and band-edge tests (plan §4.1-§4.2)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src import features


def test_schema_partition_complete_and_disjoint(cleaned: pd.DataFrame) -> None:
    features.assert_schema(cleaned)
    assert len(features.RAW_FEATURE_COLUMNS) == 74
    assert len(features.MODEL_FEATURES) == 76
    assert not set(features.NUMERIC_FEATURES) & set(features.NOMINAL_FEATURES)


def test_leakage_deny_list_absent_from_features() -> None:
    deny_clean = {features.CLEAN_NAME[c] for c in features.LEAKAGE_DENY_RAW}
    assert not deny_clean & set(features.MODEL_FEATURES)
    assert "Order" not in features.SLIM_COLUMNS
    assert "PID" not in features.SLIM_COLUMNS
    assert len(features.SLIM_COLUMNS) == 80


def test_name_mapping_unique() -> None:
    clean = [features.CLEAN_NAME[c] for c in features.SOURCE_COLUMNS]
    assert len(clean) == len(set(clean)) == 82
    assert features.clean_name("1st Flr SF") == "first_flr_sf"
    assert features.clean_name("2nd Flr SF") == "second_flr_sf"
    assert features.clean_name("3Ssn Porch") == "three_season_porch"


def test_band_edges() -> None:
    assert features.assign_band(99_999) == "<$100k"
    assert features.assign_band(100_000) == "$100k-<$150k"
    assert features.assign_band(149_999) == "$100k-<$150k"
    assert features.assign_band(150_000) == "$150k-<$200k"
    assert features.assign_band(200_000) == "$200k-<$300k"
    assert features.assign_band(299_999) == "$200k-<$300k"
    assert features.assign_band(300_000) == ">=$300k"


def test_band_counts_sum_to_n(cleaned: pd.DataFrame, primary: pd.DataFrame) -> None:
    full = cleaned["price_band"].value_counts()
    assert [int(full[b]) for b in features.BAND_LABELS] == [237, 1016, 801, 638, 238]
    prim = primary["price_band"].value_counts()
    assert [int(prim[b]) for b in features.BAND_LABELS] == [237, 1016, 798, 638, 236]
    assert int(prim.sum()) == 2925


def test_structural_na_is_none_category(cleaned: pd.DataFrame) -> None:
    # No pool / no alley are structural absence, never imputed away.
    assert (cleaned["pool_qc"] == "None").sum() == 2917
    assert (cleaned["alley"] == "None").sum() == 2732
    assert cleaned["pool_qc"].notna().all()
    # The one non-structural categorical NA becomes "Missing".
    assert (cleaned["electrical"] == "Missing").sum() == 1


def test_derived_features(primary: pd.DataFrame) -> None:
    row = primary.iloc[0]
    assert row["house_age_2010"] == max(0, 2010 - row["year_built"])
    assert row["total_sf"] == row["total_bsmt_sf"] + row["gr_liv_area"]
    expected_bath = (
        row["full_bath"]
        + 0.5 * row["half_bath"]
        + row["bsmt_full_bath"]
        + 0.5 * row["bsmt_half_bath"]
    )
    assert row["total_bathrooms"] == pytest.approx(expected_bath)
    assert primary["mas_vnr_area"].notna().all()


def test_median_imputation_fit_on_train_only() -> None:
    # Constructed case: train median differs from full-sample median, and
    # the fitted imputer must use the training value only.
    frame = pd.DataFrame(
        {
            name: (
                [1.0, 2.0, 3.0, 100.0]
                if name in features.NUMERIC_FEATURES
                else ["A"] * 4
            )
            for name in features.MODEL_FEATURES
        }
    )
    frame["lot_frontage"] = [10.0, 20.0, np.nan, 1000.0]
    preprocessor = features.build_preprocessor()
    preprocessor.fit(frame.iloc[:3])
    numeric = preprocessor.named_transformers_["numeric"]
    imputer = numeric.named_steps["impute"]
    lot_index = list(features.NUMERIC_FEATURES).index("lot_frontage")
    assert imputer.statistics_[lot_index] == pytest.approx(15.0)
    assert float(frame["lot_frontage"].median()) != pytest.approx(15.0)
    transformed = preprocessor.transform(frame.iloc[2:3])
    assert np.isfinite(transformed).all()


def test_feature_dictionary_rows() -> None:
    rows = features.feature_dictionary_rows()
    assert len(rows) == 80
    roles = pd.Series([r["role"] for r in rows]).value_counts().to_dict()
    assert roles == {"feature": 74, "diagnostic": 5, "target": 1}
