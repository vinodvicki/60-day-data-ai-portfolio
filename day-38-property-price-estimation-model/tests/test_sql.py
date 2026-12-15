"""SQL Q1-Q6 parity with pandas twins (plan §5.1)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from src import sql_queries


def test_sql_pandas_parity(root: Path) -> None:
    processed = root / "data" / "processed"
    sql = sql_queries.run_all(processed)
    twins = sql_queries.pandas_twins(processed)
    assert set(sql) == {f"q{i}" for i in range(1, 7)}
    for key in sql:
        left, right = sql[key], twins[key]
        assert list(left.columns) == list(right.columns), key
        assert len(left) == len(right), key
        for column in left.columns:
            if pd.api.types.is_numeric_dtype(left[column]):
                pd.testing.assert_series_equal(
                    left[column].astype(float).reset_index(drop=True),
                    right[column].astype(float).reset_index(drop=True),
                    check_names=False,
                    rtol=1e-6,
                    atol=1e-6,
                )
            else:
                assert list(left[column].astype(str)) == list(
                    right[column].astype(str)
                ), (key, column)


def test_sql_headline_values(root: Path) -> None:
    sql = sql_queries.run_all(root / "data" / "processed")
    assert sql["q1"].iloc[0]["model"] == "ridge"
    assert len(sql["q2"]) == 5
    assert int(sql["q2"]["n"].sum()) == 2925
    assert (sql["q3"]["improvement_usd"] > 0).all()
    assert (sql["q4"]["n"] >= 30).all()
    assert len(sql["q5"]) == 15
    assert sql["q6"]["share_pct"].sum() == pytest.approx(100.0)
