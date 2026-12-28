"""Parse fixture, schema/order, association table shapes."""

from __future__ import annotations

import pandas as pd
import pytest

from src.data_pipeline import (
    class_summary,
    data_quality,
    feature_associations,
    parse_raw,
    process_associations,
)
from src.features import ALL_COLUMNS, INDICATORS


def _fixture_text(n_rows: int = 1941) -> str:
    row = " ".join(["1"] * 27 + ["1"] + ["0"] * 6)
    return "\n".join([row] * n_rows)


def test_parse_raw_schema_and_order() -> None:
    df = parse_raw(_fixture_text(), "\n".join(ALL_COLUMNS))
    assert df.shape == (1941, 34)
    assert list(df.columns) == ALL_COLUMNS


def test_parse_raw_rejects_wrong_shape() -> None:
    with pytest.raises(ValueError, match="expected"):
        parse_raw(_fixture_text(10), "\n".join(ALL_COLUMNS))


def test_parse_raw_rejects_wrong_columns() -> None:
    with pytest.raises(ValueError, match="column list"):
        parse_raw(_fixture_text(), "a b c")


def test_summary_tables(synthetic: tuple[pd.DataFrame, pd.Series]) -> None:
    df, labels = synthetic
    summary = class_summary(df, labels)
    assert summary["count"].sum() == len(df)
    assert summary["cumulative_share_pct"].iloc[-1] == pytest.approx(100.0)
    assert set(summary["fault_type"]) == set(INDICATORS)
    quality = data_quality(df, labels).set_index("check")["value"]
    assert quality["rows"] == len(df)
    assert quality["indicator_rowsum_violations"] == 0
    assert quality["missing_total"] == 0


def test_association_tables(synthetic: tuple[pd.DataFrame, pd.Series]) -> None:
    df, labels = synthetic
    process = process_associations(df, labels)
    assert set(process["analysis"]) >= {
        "steel_type_mix",
        "Steel_Plate_Thickness_by_fault",
        "Length_of_Conveyer_by_fault",
        "thickness_by_steel_type",
    }
    mix = process[process["analysis"] == "steel_type_mix"]
    assert mix.groupby("category")["n"].sum().sum() == len(df)
    features = feature_associations(df, labels)
    assert len(features) == 27
    assert features["effect_size"].is_monotonic_decreasing
    assert features["p_value_bh"].between(0, 1).all()
