"""Smoke tests: forecast/metrics sanity + app compiles."""

from __future__ import annotations

import py_compile
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent


def test_forecast_shape_and_intervals(forecast: pd.DataFrame) -> None:
    assert len(forecast) == 28
    assert forecast["date"].is_monotonic_increasing
    for prefix in ("total", "peak"):
        assert (forecast[f"{prefix}_lo95"] <= forecast[f"{prefix}_lo80"]).all()
        assert (forecast[f"{prefix}_lo80"] <= forecast[f"{prefix}_forecast"]).all()
        assert (forecast[f"{prefix}_forecast"] <= forecast[f"{prefix}_hi80"]).all()
        assert (forecast[f"{prefix}_hi80"] <= forecast[f"{prefix}_hi95"]).all()
    assert forecast["expected_peak_hour_local"].between(0, 23).all()
    # forecast peak is a weekday-scale value, not a Sunday trough
    assert forecast["peak_forecast"].max() > forecast["peak_forecast"].min()


def test_metrics_complete_and_winner_is_min_wape(metrics: pd.DataFrame) -> None:
    assert len(metrics) == 2 * 4 * 4  # series x models x bands
    pooled = metrics[metrics["band"] == "all"]
    assert (pooled["n"] == 26 * 28).all()
    for series in ("daily_total", "daily_peak"):
        sub = pooled[pooled["series"] == series]
        winner = sub.loc[sub["wape_pct"].idxmin(), "model"]
        forecast = pd.read_csv(ROOT / "data" / "processed" / "forecast_28d.csv")
        col = "total_model" if series == "daily_total" else "peak_model"
        assert forecast[col].iloc[0] == winner
    # seasonal models must beat plain naive on this strongly weekly series
    total = pooled[pooled["series"] == "daily_total"].set_index("model")
    assert total.loc["seasonal_naive", "wape_pct"] < total.loc["naive", "wape_pct"]


def test_coverage_table() -> None:
    coverage = pd.read_csv(ROOT / "data" / "processed" / "interval_coverage.csv")
    assert len(coverage) == 4
    assert coverage["empirical_coverage"].between(0.5, 1.0).all()


def test_app_compiles() -> None:
    py_compile.compile(str(ROOT / "src" / "app.py"), doraise=True)
    py_compile.compile(str(ROOT / "src" / "data_pipeline.py"), doraise=True)
    py_compile.compile(str(ROOT / "src" / "forecast.py"), doraise=True)
    py_compile.compile(str(ROOT / "src" / "make_charts.py"), doraise=True)
