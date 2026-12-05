"""Day 28 forecast tests: split, methods, evaluation, H2 gate, success bar."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from src import forecast as fc

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"


def _toy_grid() -> pd.DataFrame:
    """3 zones x full September grid (test-only synthetic).

    Zone 1: 100 pickups every hour. Zone 2: 3 every hour (thin —
    mean 3 < 5, so H2 must drop it from metrics). Zone 3: 0.
    """
    hours = pd.date_range("2026-09-01", "2026-10-01", freq="h", inclusive="left")
    rows = []
    for location_id, value in [(1, 100), (2, 3), (3, 0)]:
        for hour in hours:
            rows.append({"location_id": location_id, "hour": hour, "pickups": value})
    return pd.DataFrame(rows)


def test_split_is_sep1_23_train_sep24_30_test() -> None:
    """Train is Sep 1-23 (552 h), test is Sep 24-30 (168 h, no holiday)."""
    grid = _toy_grid()
    train, test = fc.split_train_test(grid)
    assert len(train) == 3 * 552
    assert len(test) == 3 * 168
    assert test["hour"].min() == pd.Timestamp("2026-09-24")
    assert test["hour"].max() == pd.Timestamp("2026-09-30 23:00")
    zone_hour = pd.read_csv(PROCESSED / "zone_hour.csv")
    test_week = zone_hour[(zone_hour["hour"] >= "2026-09-24T00:00:00-04:00")]
    assert int(test_week["is_holiday"].sum()) == 0


def test_seasonal_naive_equals_lag_168_on_toy_series() -> None:
    """Seasonal naive for test hour h is the pickups at h - 168h."""
    hours = pd.date_range("2026-09-01", "2026-10-01", freq="h", inclusive="left")
    values = list(range(720))
    frame = pd.DataFrame({"location_id": [1] * 720, "hour": hours, "pickups": values})
    train, _ = fc.split_train_test(frame)
    test_hours = pd.date_range("2026-09-24", "2026-10-01", freq="h", inclusive="left")
    result = fc.seasonal_naive(train, test_hours)
    # Test hour Sep 24 00:00 lags to Sep 17 00:00 = hour index 384.
    assert int(result.iloc[0]["predicted_seasonal_naive"]) == 384
    assert int(result.iloc[1]["predicted_seasonal_naive"]) == 385
    assert len(result) == 168


def test_profile_forecast_equals_training_hour_of_week_mean() -> None:
    """Profile forecast is the training mean for the (dow, hour) slot."""
    hours = pd.date_range("2026-09-01", "2026-09-24", freq="h", inclusive="left")
    # Zone 1: pickups = hour-of-day, so each slot's mean is its hour.
    frame = pd.DataFrame(
        {
            "location_id": [1] * len(hours),
            "hour": hours,
            "pickups": [int(h.hour) for h in hours],
        }
    )
    profile = fc.hour_of_week_profile(frame)
    monday_8am = profile[(profile["dow"] == 0) & (profile["hour_of_day"] == 8)]
    assert len(monday_8am) == 1
    assert float(monday_8am.iloc[0]["profile_pickups"]) == 8.0


def test_flat_mean_baseline_is_constant_per_zone() -> None:
    """The flat baseline is one constant (the training mean) per zone."""
    grid = _toy_grid()
    train, _ = fc.split_train_test(grid)
    baseline = fc.flat_mean_baseline(train)
    assert float(baseline[baseline["location_id"] == 1].iloc[0]["flat_mean"]) == 100.0
    assert float(baseline[baseline["location_id"] == 2].iloc[0]["flat_mean"]) == 3.0


def test_evaluate_matches_hand_computed_values() -> None:
    """MAE/RMSE/bias vs hand-computed: actual [10, 20], pred [12, 18]."""
    result = fc.evaluate(pd.Series([10, 20]), pd.Series([12, 18]))
    assert result == {"mae": 2.0, "rmse": 2.0, "bias": 0.0, "n": 2}


def test_metrics_non_negative_and_bias_signed() -> None:
    """Real metrics: MAE/RMSE >= 0, bias signed, n = 168 everywhere."""
    metrics = pd.read_csv(PROCESSED / "metrics.csv")
    assert len(metrics) == 63
    assert (metrics["mae"] >= 0).all()
    assert (metrics["rmse"] >= 0).all()
    assert (metrics["n_test_hours"] == 168).all()
    assert set(metrics["method"]) == {"seasonal_naive", "profile", "flat_mean"}
    assert (metrics["mean_hourly_pickups"] >= 5).all()


def test_no_metric_row_for_thin_zone() -> None:
    """H2: a zone with mean hourly pickups < 5 gets no per-zone metric row."""
    _forecasts, metrics = fc.forecast_all(_toy_grid())
    labels = set(metrics["location_id"])
    assert "1" in labels  # mean 100 — reported
    assert "2" not in labels  # mean 3 — too thin, no row
    assert "3" not in labels  # mean 0 — too thin, no row
    assert "CITYWIDE" in labels


def test_seasonal_naive_beats_flat_mean_citywide() -> None:
    """Success bar (§8): seasonal naive beats the flat-mean baseline citywide."""
    metrics = pd.read_csv(PROCESSED / "metrics.csv")
    city = metrics[metrics["location_id"] == "CITYWIDE"].set_index("method")
    sn_mae = float(city.loc["seasonal_naive", "mae"])
    flat_mae = float(city.loc["flat_mean", "mae"])
    assert sn_mae < flat_mae, (
        f"seasonal naive MAE {sn_mae} did not beat flat-mean MAE {flat_mae} — "
        "the forecast claim is NOT supported and must be stated plainly"
    )
    assert sn_mae == 557.3869
    assert flat_mae == 2455.2484


def test_forecast_deterministic_on_repeat() -> None:
    """Re-running forecast_all on the toy grid gives identical metrics."""
    _f1, m1 = fc.forecast_all(_toy_grid())
    _f2, m2 = fc.forecast_all(_toy_grid())
    assert m1.equals(m2)


def test_forecasts_csv_shape_and_citywide_row() -> None:
    """forecasts.csv is the top-20 + citywide subset: 3,528 rows."""
    forecasts = pd.read_csv(PROCESSED / "forecasts.csv")
    assert len(forecasts) == 3528
    assert list(forecasts.columns) == [
        "location_id",
        "hour",
        "actual",
        "predicted_seasonal_naive",
        "predicted_profile",
    ]
    assert "CITYWIDE" in set(forecasts["location_id"])
    assert forecasts["actual"].sum() > 0
    assert np.allclose(
        forecasts[forecasts["location_id"] == "CITYWIDE"]["actual"].sum(),
        pd.read_csv(PROCESSED / "zone_hour.csv")
        .query("hour >= '2026-09-24T00:00:00-04:00'")["pickups"]
        .sum(),
    )
