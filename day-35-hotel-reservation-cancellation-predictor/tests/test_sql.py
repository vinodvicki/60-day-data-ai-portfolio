"""SQL Q1-Q6 parity with pandas + published-table agreement."""

from __future__ import annotations

import pandas as pd
import pytest

from src import sql_queries


def test_sql_pandas_parity(featured: pd.DataFrame) -> None:
    sql = sql_queries.cancellation_rates_sql(featured)
    pandas = sql_queries.cancellation_rates_pandas(featured)
    merged = sql.merge(pandas, on=["dimension", "category"], suffixes=("_sql", "_pd"))
    assert len(merged) == len(sql) == len(pandas)
    assert (merged["n_sql"] == merged["n_pd"]).all()
    assert (merged["did_not_stay_sql"] == merged["did_not_stay_pd"]).all()
    assert merged["rate_sql"].tolist() == pytest.approx(
        merged["rate_pd"].tolist(), abs=1e-9
    )


def test_published_rates_cover_six_dimensions(
    processed: dict[str, pd.DataFrame],
) -> None:
    rates = processed["cancellation_rates.csv"]
    assert rates["dimension"].nunique() == 6
    for _, group in rates.groupby("dimension"):
        assert group["n"].sum() == 119_390
        assert group["did_not_stay"].sum() == 44_224
