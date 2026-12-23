"""Unit tests for src/metrics.py pure functions (plan S7)."""

from __future__ import annotations

from datetime import datetime, timedelta

import numpy as np
import pandas as pd
import pytest

from src import metrics

FETCH_LOCAL = datetime(2026, 12, 23, 9, 4, 58)


def test_normalisation_merge_and_display_label(
    raw_complaint_counts: pd.DataFrame,
) -> None:
    mapping = metrics.resolve_display_labels(raw_complaint_counts)
    heat = mapping[mapping["complaint_key"] == "HEAT/HOT WATER"]
    assert heat["n"].sum() == 145
    assert set(heat["display_label"]) == {"HEAT/HOT WATER"}
    # Tie at n=30 breaks alphabetically: "NOISE" < "Noise".
    noise = mapping[mapping["complaint_key"] == "NOISE"]
    assert set(noise["display_label"]) == {"NOISE"}
    assert metrics.normalise_key("  Heat/Hot Water ") == "HEAT/HOT WATER"
    assert metrics.normalise_key(None) == ""
    assert metrics.normalise_key(float("nan")) == ""


@pytest.mark.parametrize(
    ("status", "created", "closed", "expected"),
    [
        ("Closed", datetime(2026, 11, 2), datetime(2026, 11, 3), "valid_closed"),
        ("Closed", datetime(2026, 11, 2), datetime(2026, 11, 2), "valid_closed"),
        (
            "Closed",
            datetime(2026, 11, 3),
            datetime(2026, 11, 2),
            "closed_before_created",
        ),
        ("Closed", datetime(2026, 11, 2), None, "closed_without_date"),
        (
            "Open",
            datetime(2026, 11, 2),
            datetime(2026, 11, 3),
            "not_closed_with_date",
        ),
        (
            "Closed",
            datetime(2026, 11, 2),
            FETCH_LOCAL + timedelta(days=1),
            "closed_after_fetch",
        ),
        ("In Progress", datetime(2026, 11, 2), None, "not_closed"),
    ],
)
def test_response_classification(
    status: str,
    created: datetime,
    closed: datetime | None,
    expected: str,
) -> None:
    assert metrics.classify_response(status, created, closed, FETCH_LOCAL) == expected


def test_duration_zero_and_dst_crossing() -> None:
    moment = datetime(2026, 11, 1, 0, 30)
    assert metrics.duration_days(moment, moment) == 0.0
    # Naive wall-clock across the 2026-11-01 fall-back: exactly 2 days
    # of wall time (true elapsed differs by <=1h, noted in methods).
    assert metrics.duration_days(
        datetime(2026, 10, 31, 12), datetime(2026, 11, 2, 12)
    ) == pytest.approx(2.0)


def test_median_p90_known_vector() -> None:
    values = pd.Series([0.0, 1.0, 2.0, 3.0, 10.0])
    summary = metrics.response_summary(values)
    assert summary["valid_closed_n"] == 5
    assert summary["median_days"] == pytest.approx(2.0)
    assert summary["p90_days"] == pytest.approx(7.2)  # linear interpolation
    assert summary["mean_days"] == pytest.approx(3.2)
    empty = metrics.response_summary(pd.Series(dtype=float))
    assert empty["valid_closed_n"] == 0
    assert np.isnan(empty["median_days"])


def test_closure_thresholds_and_30d_subset() -> None:
    created = pd.Series(
        pd.to_datetime(["2026-11-01", "2026-11-10", "2026-11-20", "2026-11-29"])
    )
    durations = pd.Series([0.5, 5.0, 20.0, np.nan])
    result = metrics.closure_thresholds(durations, 4, created, FETCH_LOCAL)
    assert result["closed_within_1d_n"] == 1
    assert result["share_1d"] == pytest.approx(0.25)
    assert result["share_7d"] == pytest.approx(0.5)
    assert result["share_14d"] == pytest.approx(0.5)
    # Fetch - 30d = 2026-11-23 09:04:58, so Nov 29 is outside the subset.
    assert result["subset_30d_n"] == 3
    assert result["closed_within_30d_n"] == 3
    assert result["share_30d_subset"] == pytest.approx(1.0)


def test_backlog_buckets_at_boundaries() -> None:
    assert metrics.backlog_age_bucket(30.0) == "le30"
    assert metrics.backlog_age_bucket(30.5) == "31_45"
    assert metrics.backlog_age_bucket(45.0) == "31_45"
    assert metrics.backlog_age_bucket(45.5) == "gt45"
    summary = metrics.backlog_age_summary(pd.Series([10.0, 40.0, 50.0, 50.0]))
    assert summary["sampled_backlog_n"] == 4
    assert summary["bucket_le30_share"] == pytest.approx(0.25)
    assert summary["bucket_gt45_share"] == pytest.approx(0.5)
    assert set(metrics.BACKLOG_STATUSES) == {
        "Open",
        "In Progress",
        "Assigned",
        "Pending",
        "Unspecified",
    }


def test_suppression_and_share() -> None:
    assert metrics.is_suppressed(29)
    assert not metrics.is_suppressed(30)
    assert metrics.share(1, 4) == pytest.approx(0.25)
    assert metrics.share(1, 0) == 0.0


def test_grid_aggregation_and_suppression() -> None:
    latitudes = pd.Series([40.721, 40.729, 40.722, 40.723, 40.724, 40.801])
    longitudes = pd.Series([-73.991, -73.999, -73.992, -73.993, -73.994, -73.901])
    cells, suppressed_cells, suppressed_n = metrics.grid_cells(latitudes, longitudes)
    assert len(cells) == 1
    assert int(cells.iloc[0]["sampled_n"]) == 5
    assert float(cells.iloc[0]["lat_cell"]) == pytest.approx(40.72)
    assert suppressed_cells == 1
    assert suppressed_n == 1
    empty, cells_n, n = metrics.grid_cells(
        pd.Series(dtype=float), pd.Series(dtype=float)
    )
    assert empty.empty and cells_n == 0 and n == 0


def test_validation_max_diff() -> None:
    exact = pd.Series({"A": 80, "B": 20})
    sampled = pd.Series({"A": 30, "B": 20})
    frame = metrics.validation_rows("agency", exact, sampled)
    # Exact shares 80/20, sample shares 60/40 -> max diff 20 pp.
    assert metrics.max_abs_diff_pp(frame) == pytest.approx(20.0)
    assert metrics.max_abs_diff_pp(pd.DataFrame()) == 0.0
