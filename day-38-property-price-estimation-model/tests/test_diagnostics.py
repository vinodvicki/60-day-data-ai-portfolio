"""Metric hand-checks on constructed frames (plan §4.5)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src import diagnostics


def test_regression_metrics_hand_check() -> None:
    actual = np.array([100_000.0, 200_000.0, 300_000.0])
    predicted = np.array([110_000.0, 180_000.0, 300_000.0])
    metrics = diagnostics.regression_metrics(actual, predicted)
    assert metrics["n"] == 3
    assert metrics["mae_usd"] == pytest.approx(10_000.0)
    assert metrics["rmse_usd"] == pytest.approx(np.sqrt((100 + 400) / 3) * 1000)
    assert metrics["mape_pct"] == pytest.approx((10 + 10 + 0) / 3)
    assert metrics["median_ape_pct"] == pytest.approx(10.0)
    assert metrics["bias_usd"] == pytest.approx(-10_000.0 / 3)
    assert metrics["bias_pct"] == pytest.approx(0.0)
    assert metrics["within_10_pct"] == pytest.approx(100.0)
    assert metrics["within_20_pct"] == pytest.approx(100.0)
    assert metrics["median_actual_usd"] == pytest.approx(200_000.0)


def test_regression_metrics_rejects_mismatch() -> None:
    with pytest.raises(ValueError):
        diagnostics.regression_metrics(np.array([]), np.array([]))
    with pytest.raises(ValueError):
        diagnostics.regression_metrics(np.array([1.0]), np.array([1.0, 2.0]))


def test_error_by_band_rows(processed: dict[str, pd.DataFrame]) -> None:
    bands = processed["error_by_band"]
    assert len(bands) == 30  # 6 models x 5 bands
    winner = bands[bands["model"] == "ridge"]
    assert int(winner["n"].sum()) == 2925
    assert winner["share_pct"].sum() == pytest.approx(100.0, abs=1e-4)
    top = winner[winner["price_band"] == ">=$300k"].iloc[0]
    assert pd.isna(top["band_high_usd"])


def test_predicted_band_summary(processed: dict[str, pd.DataFrame]) -> None:
    summary = processed["predicted_band_summary"]
    assert len(summary) == 5
    assert int(summary["n"].sum()) == 2925
    assert (summary["actual_over_pred_p10"] < summary["actual_over_pred_p90"]).all()


def test_subgroup_error(processed: dict[str, pd.DataFrame]) -> None:
    subgroup = processed["subgroup_error"]
    condition = subgroup[subgroup["dimension"] == "sale_condition"]
    assert int(condition["n"].sum()) == 2925
    years = subgroup[subgroup["dimension"] == "yr_sold"]
    assert int(years["n"].sum()) == 2925
    assert set(years["group"].astype(int)) == {2006, 2007, 2008, 2009, 2010}
