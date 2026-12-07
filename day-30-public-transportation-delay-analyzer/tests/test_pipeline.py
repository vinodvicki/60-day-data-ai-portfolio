"""Tests for the Day 30 pipeline: delay, scorecard, stops, hours, dedupe."""

from __future__ import annotations

import pandas as pd
import pytest

from src.data_pipeline import (
    PREDICTION_COLUMNS,
    SYNTHETIC_ROUTE_MEANS,
    build_hourly_summary,
    build_naive_baseline,
    build_route_scorecard,
    build_stop_summary,
    compute_delay,
    dedupe_predictions,
    generate_synthetic,
    parse_predictions,
)


def _frame_with_delays(delays: list[float], route: str = "Red") -> pd.DataFrame:
    """Minimal frame with the given delays (one row per delay)."""
    base = pd.Timestamp("2026-12-07 09:00:00", tz="America/New_York")
    rows: list[dict[str, object]] = []
    for i, delay in enumerate(delays):
        scheduled = base + pd.Timedelta(minutes=10 * i)
        rows.append(
            {
                "prediction_id": f"p-{i}",
                "route": route,
                "stop_id": "s1",
                "stop_name": "Test Station",
                "direction_id": 0,
                "scheduled_time": scheduled,
                "predicted_time": scheduled + pd.Timedelta(minutes=delay),
                "delay_minutes": delay,
                "trip_id": f"t-{i}",
                "fetched_at": "2026-12-07T09:05:00-05:00",
                "scheduled_hour": 9,
                "latitude": 42.35,
                "longitude": -71.06,
            }
        )
    return pd.DataFrame(rows, columns=PREDICTION_COLUMNS)


def test_compute_delay_arrival_preferred() -> None:
    """Arrival time wins when both arrival and departure are present."""
    payload = {
        "data": [
            {
                "id": "p1",
                "attributes": {
                    "arrival_time": "2026-12-07T09:10:00-05:00",
                    "departure_time": "2026-12-07T09:12:00-05:00",
                    "direction_id": 0,
                },
                "relationships": {
                    "route": {"data": {"id": "Red"}},
                    "stop": {"data": {"id": "s1"}},
                    "trip": {"data": {"id": "t1"}},
                    "schedule": {"data": {"id": "sch1"}},
                },
            }
        ]
    }
    included = [
        {
            "id": "sch1",
            "type": "schedule",
            "attributes": {
                "arrival_time": "2026-12-07T09:07:00-05:00",
                "departure_time": "2026-12-07T09:07:30-05:00",
            },
        }
    ]
    frame = parse_predictions(payload, included, "2026-12-07T09:05:00-05:00")
    assert frame.loc[0, "delay_minutes"] == pytest.approx(3.0)
    assert int(frame.loc[0, "scheduled_hour"]) == 9


def test_compute_delay_departure_fallback() -> None:
    """Departure time is used when arrival is null on either side."""
    frame = pd.DataFrame(
        [
            {
                "prediction_id": "p1",
                "route": "Blue",
                "stop_id": "s1",
                "stop_name": "Test",
                "direction_id": 1,
                "scheduled_time": "2026-12-07T09:15:00-05:00",
                "predicted_time": "2026-12-07T09:20:00-05:00",
                "delay_minutes": None,
                "trip_id": "t1",
                "fetched_at": "2026-12-07T09:05:00-05:00",
                "scheduled_hour": None,
                "latitude": None,
                "longitude": None,
            }
        ],
        columns=PREDICTION_COLUMNS,
    )
    out = compute_delay(frame)
    assert out.loc[0, "delay_minutes"] == pytest.approx(5.0)


def test_compute_delay_null_times_stay_null() -> None:
    """A row with no usable time on either side keeps a null delay."""
    frame = _frame_with_delays([1.0])
    frame.loc[0, "scheduled_time"] = pd.NaT
    frame.loc[0, "predicted_time"] = pd.NaT
    out = compute_delay(frame)
    assert pd.isna(out.loc[0, "delay_minutes"])
    assert pd.isna(out.loc[0, "scheduled_hour"])


def test_on_time_window_boundaries() -> None:
    """-1.0 and +5.0 are on time; -1.01 and +5.01 are not."""
    frame = _frame_with_delays([-1.0, 5.0, -1.01, 5.01])
    card = build_route_scorecard(frame)
    assert len(card) == 1
    assert card.loc[0, "on_time_pct"] == pytest.approx(50.0)
    assert card.loc[0, "pct_late"] == pytest.approx(25.0)
    assert card.loc[0, "n"] == 4


def test_strict_3min_sensitivity_column() -> None:
    """±3 min window: -3.0 and +3.0 pass, +3.01 fails; -3.0 is early for -1…+5."""
    frame = _frame_with_delays([-3.0, 3.0, 3.01, 0.0])
    card = build_route_scorecard(frame)
    assert card.loc[0, "on_time_pct_strict_3min"] == pytest.approx(75.0)
    assert card.loc[0, "on_time_pct"] == pytest.approx(75.0)


def test_reliability_score_hand_computed() -> None:
    """Score formula against hand-computed cases (plan §2.2)."""
    perfect = _frame_with_delays([0.0, 0.0, 0.0, 0.0])
    card = build_route_scorecard(perfect)
    # 0.5*100 + 0.3*100 + 0.2*100 = 100
    assert card.loc[0, "reliability_score"] == pytest.approx(100.0)

    bad = _frame_with_delays([10.0, 10.0, 10.0, 10.0])
    card = build_route_scorecard(bad)
    # 0.5*0 + 0.3*max(0,100-100) + 0.2*max(0,100-50) = 10
    assert card.loc[0, "reliability_score"] == pytest.approx(10.0)
    assert card.loc[0, "pct_severely_late"] == pytest.approx(0.0)
    assert card.loc[0, "pct_late"] == pytest.approx(100.0)


def test_scorecard_excludes_null_delay_rows() -> None:
    """Rows without a computable delay do not enter the denominators."""
    frame = _frame_with_delays([0.0, 2.0])
    frame.loc[len(frame)] = {
        "prediction_id": "p-null",
        "route": "Red",
        "stop_id": "s1",
        "stop_name": "Test Station",
        "direction_id": 0,
        "scheduled_time": pd.NaT,
        "predicted_time": pd.NaT,
        "delay_minutes": float("nan"),
        "trip_id": "t-null",
        "fetched_at": "2026-12-07T09:05:00-05:00",
        "scheduled_hour": float("nan"),
        "latitude": 42.35,
        "longitude": -71.06,
    }
    card = build_route_scorecard(frame)
    assert card.loc[0, "n"] == 2
    assert card.loc[0, "on_time_pct"] == pytest.approx(100.0)


def test_stop_summary_low_n_flagging(predictions_frame: pd.DataFrame) -> None:
    """Stops with n < min_n are flagged low-n and carry their n."""
    summary = build_stop_summary(predictions_frame, min_n=5)
    assert "low_n" in summary.columns
    assert "n" in summary.columns
    flagged = summary[summary["low_n"]]
    assert (flagged["n"] < 5).all()
    unflagged = summary[~summary["low_n"]]
    assert (unflagged["n"] >= 5).all()
    # Worst stop first (descending mean delay).
    assert summary["mean_delay_min"].is_monotonic_decreasing


def test_aggregations_align_on_sparse_index(predictions_frame: pd.DataFrame) -> None:
    """Regression: flag concat must align positionally on a sparse index.

    The in-memory frame keeps a sparse index (0..4382 after the snapshot
    union + dedupe), so a flags frame built from the delay series would
    misalign on ``pd.concat`` and pad the frame with NaN rows (a phantom
    NaN stop group and biased on-time %). Aggregations must count exactly
    the rows with a computable delay, with no NaN group.
    """
    frame = predictions_frame.copy()
    # Simulate the pipeline's sparse post-dedupe index.
    frame.index = pd.RangeIndex(start=100, step=2, stop=100 + 2 * len(frame))
    usable = frame.dropna(subset=["delay_minutes"])
    summary = build_stop_summary(frame, min_n=5)
    assert summary["stop_id"].isna().sum() == 0
    assert int(summary["n"].sum()) == len(usable)
    card = build_route_scorecard(frame)
    assert int(card["n"].sum()) == len(usable)
    hourly = build_hourly_summary(frame)
    assert int(hourly["n"].sum()) == len(usable)


def test_hourly_binning(predictions_frame: pd.DataFrame) -> None:
    """Hourly summary bins by scheduled hour and counts rows."""
    hourly = build_hourly_summary(predictions_frame)
    assert set(hourly.columns) == {
        "scheduled_hour",
        "n",
        "mean_delay_min",
        "on_time_pct",
    }
    usable = predictions_frame.dropna(subset=["delay_minutes", "scheduled_hour"])
    assert int(hourly["n"].sum()) == len(usable)
    assert hourly["scheduled_hour"].is_monotonic_increasing


def test_naive_baseline_low_n_flagging(predictions_frame: pd.DataFrame) -> None:
    """Baseline cells with n < 3 are flagged low-n."""
    baseline = build_naive_baseline(predictions_frame, min_n=3)
    assert set(baseline.columns) == {
        "route",
        "scheduled_hour",
        "n",
        "mean_delay_min",
        "low_n",
    }
    assert (baseline.loc[baseline["low_n"], "n"] < 3).all()


def test_dedupe_by_prediction_id() -> None:
    """Union of snapshots dedupes by prediction id, earliest fetch kept."""
    frame = _frame_with_delays([1.0, 2.0])
    dup = frame.copy()
    dup["fetched_at"] = "2026-12-07T09:25:00-05:00"
    dup["delay_minutes"] = 99.0
    combined = pd.concat([frame, dup], ignore_index=True)
    deduped = dedupe_predictions(combined)
    assert len(deduped) == 2
    assert (
        deduped.loc[deduped["prediction_id"] == "p-0", "delay_minutes"].iloc[0] == 1.0
    )


def test_synthetic_generator_deterministic() -> None:
    """Seed 42 produces an identical frame on repeat runs."""
    first = generate_synthetic()
    second = generate_synthetic()
    pd.testing.assert_frame_equal(first, second)
    assert len(first) == 1200
    assert set(first["route"].unique()) == set(SYNTHETIC_ROUTE_MEANS)


def test_synthetic_route_means_within_tolerance() -> None:
    """Synthetic per-route means sit near the brief's parameters (±1.5 min)."""
    frame = generate_synthetic()
    for route, expected in SYNTHETIC_ROUTE_MEANS.items():
        actual = frame.loc[frame["route"] == route, "delay_minutes"].mean()
        assert actual == pytest.approx(expected, abs=1.5)
