"""Day 28 — Taxi Demand Hotspot Prediction: hourly forecast (backtest).

Pure functions; no I/O except through explicit arguments. Two
forecast methods, both arithmetic on the zone-hour aggregates — no
model file, no ML library (Holt-Winters was excluded by the plan):

* ``seasonal_naive`` (primary): forecast for test hour h is
  ``pickups(z, h - 168h)`` — the same hour of the previous week.
* ``hour_of_week_profile`` (secondary): forecast is the mean of
  ``pickups(z, .)`` for the same hour-of-week slot across the
  training weeks (3 observations per slot; Monday slots include
  Labor Day, Sep 7, per the plan's annotate-don't-exclude decision).
* ``flat_mean_baseline``: the zone's training mean for every test
  hour — the success-bar baseline (seasonal naive must beat it on
  citywide test-week MAE).

Split: train Sep 1-23 (552 hours), test Sep 24-30 (168 hours, exactly
one week, no holiday). Per-zone metric rows are only reported where a
zone's mean hourly pickups >= 5 (plan rule H2).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

TRAIN_END = pd.Timestamp("2026-09-24")
TEST_HOURS = 168
LAG_HOURS = 168
MIN_MEAN_FOR_METRICS = 5.0
CITYWIDE = "CITYWIDE"

METHOD_SEASONAL_NAIVE = "seasonal_naive"
METHOD_PROFILE = "profile"
METHOD_FLAT_MEAN = "flat_mean"


def _as_datetime_hour(frame: pd.DataFrame) -> pd.DataFrame:
    """Return a copy with ``hour`` as naive ``pd.Timestamp``."""
    out = frame.copy()
    parsed = pd.to_datetime(out["hour"])
    if parsed.dt.tz is not None:
        parsed = parsed.dt.tz_localize(None)
    out["hour"] = parsed
    return out


def _full_grid(zone_hour: pd.DataFrame) -> pd.DataFrame:
    """Reindex to the full 263 x 720 grid (missing zone-hours are 0)."""
    frame = _as_datetime_hour(zone_hour)
    hours = pd.date_range("2026-09-01", "2026-10-01", freq="h", inclusive="left")
    index = pd.MultiIndex.from_product(
        [range(1, 264), hours], names=["location_id", "hour"]
    )
    grid = (
        frame.set_index(["location_id", "hour"])["pickups"]
        .reindex(index, fill_value=0)
        .reset_index()
    )
    return grid


def split_train_test(
    zone_hour: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Split the zone-hour frame into train (Sep 1-23) and test (Sep 24-30)."""
    frame = _as_datetime_hour(zone_hour)
    train = frame[frame["hour"] < TRAIN_END].reset_index(drop=True)
    test = frame[frame["hour"] >= TRAIN_END].reset_index(drop=True)
    return train, test


def seasonal_naive(train: pd.DataFrame, test_hours: pd.DatetimeIndex) -> pd.DataFrame:
    """Lag-168 lookup per zone: forecast for h is pickups at h - 168h.

    Returns columns ``location_id, hour, predicted_seasonal_naive``.
    Every test hour's lag lies in the training window (Sep 17-23), so
    no fallback is needed; a missing lag would raise rather than
    silently invent a value.
    """
    frame = _as_datetime_hour(train)
    lag_hours = test_hours - pd.Timedelta(hours=LAG_HOURS)
    lookup = frame.set_index(["location_id", "hour"])["pickups"]
    rows: list[dict] = []
    for location_id in sorted(frame["location_id"].unique()):
        lid = int(location_id)
        for hour, lag_hour in zip(test_hours, lag_hours):
            rows.append(
                {
                    "location_id": lid,
                    "hour": hour,
                    "predicted_seasonal_naive": int(lookup.loc[(lid, lag_hour)]),
                }
            )
    return pd.DataFrame(rows)


def hour_of_week_profile(train: pd.DataFrame) -> pd.DataFrame:
    """Mean pickups per (zone, day-of-week, hour-of-day) over training.

    Returns columns ``location_id, dow, hour_of_day,
    profile_pickups``. Each slot has 3 training observations (Monday
    slots include Labor Day, Sep 7 — flagged, not excluded).
    """
    frame = _as_datetime_hour(train)
    frame = frame.assign(
        dow=frame["hour"].dt.day_of_week, hour_of_day=frame["hour"].dt.hour
    )
    profile = (
        frame.groupby(["location_id", "dow", "hour_of_day"])["pickups"]
        .mean()
        .reset_index()
        .rename(columns={"pickups": "profile_pickups"})
    )
    return profile


def flat_mean_baseline(train: pd.DataFrame) -> pd.DataFrame:
    """Per-zone training mean pickups (the flat baseline).

    Returns columns ``location_id, flat_mean``.
    """
    frame = _as_datetime_hour(train)
    baseline = (
        frame.groupby("location_id")["pickups"]
        .mean()
        .reset_index()
        .rename(columns={"pickups": "flat_mean"})
    )
    return baseline


def evaluate(actual: pd.Series, predicted: pd.Series) -> dict:
    """MAE, RMSE, bias and n for one series pair.

    Bias is ``mean(actual - predicted)``: positive means the forecast
    under-predicts. MAE/RMSE are >= 0; bias is signed.
    """
    if len(actual) != len(predicted):
        raise ValueError("actual and predicted have different lengths")
    if len(actual) == 0:
        raise ValueError("empty series")
    diff = np.asarray(actual, dtype=float) - np.asarray(predicted, dtype=float)
    mae = float(np.mean(np.abs(diff)))
    rmse = float(np.sqrt(np.mean(diff**2)))
    bias = float(np.mean(diff))
    return {"mae": mae, "rmse": rmse, "bias": bias, "n": len(diff)}


def _series_forecasts(
    series: pd.Series, train: pd.DataFrame
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Forecasts for one hourly series (a zone or the citywide total).

    ``series`` is the full 720-hour series indexed by hour; ``train``
    is the training slice of the same series. Returns ``(actual,
    seasonal_naive, profile)`` arrays over the 168 test hours.
    """
    test_hours = pd.date_range("2026-09-24", "2026-10-01", freq="h", inclusive="left")
    actual = series.loc[test_hours].to_numpy(dtype=float)
    lag_hours = test_hours - pd.Timedelta(hours=LAG_HOURS)
    pred_sn = series.loc[lag_hours].to_numpy(dtype=float)
    train_df = pd.DataFrame({"hour": train.index, "pickups": train.to_numpy()})
    profile = hour_of_week_profile(train_df.assign(location_id=0))
    prof_map = {
        (int(row["dow"]), int(row["hour_of_day"])): float(row["profile_pickups"])
        for _, row in profile.iterrows()
    }
    pred_prof = np.array(
        [prof_map[(int(h.day_of_week), int(h.hour))] for h in test_hours],
        dtype=float,
    )
    return actual, pred_sn, pred_prof


def forecast_all(
    zone_hour: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Test-week forecasts for all zones + citywide, and the metrics table.

    Returns ``(forecasts, metrics)``:

    * ``forecasts`` — one row per (series, test hour) for all 263
      zones + the citywide total (264 x 168 = 44,352 rows), columns
      ``location_id, hour, actual, predicted_seasonal_naive,
      predicted_profile``. ``location_id`` is the zone id as a string,
      or ``"CITYWIDE"``.
    * ``metrics`` — one row per (series, method) for the top-20 zones
      by total volume + citywide (21 series x 3 methods = 63 rows),
      columns ``location_id, method, mae, rmse, bias, n_test_hours,
      mean_hourly_pickups``. Per-zone rows only where the zone's
      training mean hourly pickups >= 5 (rule H2); the top-20 all
      clear it by construction and this is verified by the caller.
    """
    grid = _full_grid(zone_hour)
    test_hours = pd.date_range("2026-09-24", "2026-10-01", freq="h", inclusive="left")

    # Top-20 zones by total September volume (stable, location_id tie-break).
    totals = (
        grid.groupby("location_id")["pickups"]
        .sum()
        .reset_index()
        .sort_values(["pickups", "location_id"], ascending=[False, True], kind="stable")
    )
    top20 = [int(z) for z in totals.head(20)["location_id"]]

    pivot = grid.pivot(index="hour", columns="location_id", values="pickups")
    citywide = pivot.sum(axis=1)
    citywide.name = "pickups"

    forecast_rows: list[dict] = []
    metrics_rows: list[dict] = []

    def _record(
        label: str,
        actual: np.ndarray,
        pred_sn: np.ndarray,
        pred_prof: np.ndarray,
        flat: float,
        mean_hourly: float,
    ) -> None:
        for hour, a, s, p in zip(test_hours, actual, pred_sn, pred_prof):
            forecast_rows.append(
                {
                    "location_id": label,
                    "hour": hour,
                    "actual": int(a),
                    "predicted_seasonal_naive": round(float(s), 4),
                    "predicted_profile": round(float(p), 4),
                }
            )
        # Metrics only for the top-20 zones + citywide, and per-zone
        # rows only where the zone's training mean hourly pickups >= 5
        # (rule H2 — thin zones get no per-zone error row).
        if (label == CITYWIDE or label in {str(z) for z in top20}) and (
            label == CITYWIDE or mean_hourly >= MIN_MEAN_FOR_METRICS
        ):
            for method, pred in [
                (METHOD_SEASONAL_NAIVE, pred_sn),
                (METHOD_PROFILE, pred_prof),
                (METHOD_FLAT_MEAN, np.full(len(actual), flat)),
            ]:
                result = evaluate(pd.Series(actual), pd.Series(pred))
                metrics_rows.append(
                    {
                        "location_id": label,
                        "method": method,
                        "mae": round(result["mae"], 4),
                        "rmse": round(result["rmse"], 4),
                        "bias": round(result["bias"], 4),
                        "n_test_hours": result["n"],
                        "mean_hourly_pickups": round(float(mean_hourly), 4),
                    }
                )

    for location_id in range(1, 264):
        series = pivot[location_id]
        train_series = series.loc[series.index < TRAIN_END]
        actual, pred_sn, pred_prof = _series_forecasts(series, train_series)
        _record(
            str(location_id),
            actual,
            pred_sn,
            pred_prof,
            float(train_series.mean()),
            float(train_series.mean()),
        )
    train_city = citywide.loc[citywide.index < TRAIN_END]
    actual, pred_sn, pred_prof = _series_forecasts(citywide, train_city)
    _record(
        CITYWIDE,
        actual,
        pred_sn,
        pred_prof,
        float(train_city.mean()),
        float(train_city.mean()),
    )

    forecasts = pd.DataFrame(forecast_rows)
    metrics = pd.DataFrame(metrics_rows)
    # Deterministic order: zones numeric ascending, citywide last;
    # methods in fixed order (seasonal naive, profile, flat mean).
    forecasts["series_rank"] = forecasts["location_id"].apply(
        lambda v: 9999 if v == CITYWIDE else int(v)
    )
    forecasts = (
        forecasts.sort_values(["series_rank", "hour"], kind="stable")
        .drop(columns=["series_rank"])
        .reset_index(drop=True)
    )
    method_order = {
        METHOD_SEASONAL_NAIVE: 0,
        METHOD_PROFILE: 1,
        METHOD_FLAT_MEAN: 2,
    }
    # Volume rank (top-20 order), citywide last — metrics.csv reads in
    # volume order, not numeric zone order.
    volume_rank = {str(z): i for i, z in enumerate(top20)}
    metrics["series_rank"] = metrics["location_id"].apply(
        lambda v: 9999 if v == CITYWIDE else volume_rank.get(v, 9000 + int(v))
    )
    metrics["method_rank"] = metrics["method"].map(method_order)
    metrics = (
        metrics.sort_values(["series_rank", "method_rank"], kind="stable")
        .drop(columns=["series_rank", "method_rank"])
        .reset_index(drop=True)
    )
    return forecasts, metrics
