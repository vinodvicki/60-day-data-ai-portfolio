"""SQL Q1-Q6 parity with pandas twins (plan §5.1)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from src import sql_queries


@pytest.mark.parametrize("query_id", ["Q1", "Q2", "Q3", "Q4", "Q5", "Q6"])
def test_sql_parity(query_id: str, root: Path) -> None:
    sql = sql_queries.run_query(query_id, root)
    twin = sql_queries.PANDAS_TWINS[query_id](root)
    assert list(sql.columns) == list(twin.columns)
    assert len(sql) == len(twin)
    for column in sql.columns:
        if pd.api.types.is_numeric_dtype(sql[column]):
            assert sql[column].tolist() == pytest.approx(
                twin[column].tolist(), abs=1e-6
            ), column
        else:
            assert sql[column].tolist() == twin[column].tolist(), column


def test_run_all_and_unknown(root: Path) -> None:
    results = sql_queries.run_all(root)
    assert sorted(results) == ["Q1", "Q2", "Q3", "Q4", "Q5", "Q6"]
    assert len(results["Q1"]) == 51
    assert len(results["Q4"]) == 25
    with pytest.raises(KeyError):
        sql_queries.run_query("Q9", root)
