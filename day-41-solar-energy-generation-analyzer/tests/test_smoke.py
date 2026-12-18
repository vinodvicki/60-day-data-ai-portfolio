"""Smoke tests: app imports, KPI values finite, paths resolve."""

from __future__ import annotations

import math
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent


def test_app_imports_without_running() -> None:
    from src import app

    assert app.PROCESSED == ROOT / "data" / "processed"
    assert callable(app.main)


def test_kpi_values_finite(
    daily: pd.DataFrame, city_yield: pd.DataFrame, metrics: pd.DataFrame
) -> None:
    assert math.isfinite(float(daily["generation_gwh"].mean()))
    assert math.isfinite(float(daily["generation_gwh"].max()))
    city_means = city_yield.groupby("city")["yield_kwh_per_kwp_day_pr080"].mean()
    assert city_means.notna().all()
    winner = metrics[metrics["is_winner"] == True]
    assert len(winner) == 1
    assert math.isfinite(float(winner["wape_pct"].iloc[0]))


def test_holdout_split_chronological(metrics: pd.DataFrame) -> None:
    row = metrics.iloc[0]
    assert row["train_start"] == "2024-01-01"
    assert row["train_end"] < row["test_start"] <= row["test_end"]
    assert int(row["n_train"]) + int(row["n_test"]) == 1082


def test_correlations_cover_scopes(correlations: pd.DataFrame) -> None:
    assert set(correlations["scope"]) == {"pooled", "per_year", "per_city"}
    pooled = correlations[correlations["scope"] == "pooled"]
    assert set(pooled["variable"]) == {"radiation", "daytime_cloud", "temperature"}
    assert correlations["pearson_r"].between(-1, 1).all()
