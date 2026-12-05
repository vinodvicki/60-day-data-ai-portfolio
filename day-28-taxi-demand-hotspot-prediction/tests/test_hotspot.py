"""Day 28 hotspot tests: z-score, both-conditions flag, ranking, shares."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from src import hotspot

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"


def _toy_series() -> pd.Series:
    hours = pd.date_range("2026-09-01", periods=3, freq="h")
    index = pd.MultiIndex.from_product([[1, 2], hours], names=["location_id", "hour"])
    values = [10, 20, 30, 5, 5, 5]
    return pd.Series(values, index=index)


def test_zscore_matches_hand_computed_values() -> None:
    """Zone 1 [10, 20, 30]: mean 20, sample std 10 -> z = [-1, 0, 1]."""
    result = hotspot.zscore(_toy_series())
    zone1 = result.loc[1]
    assert [round(float(v), 6) for v in zone1] == [-1.0, 0.0, 1.0]


def test_zscore_std_zero_is_zero_never_nan() -> None:
    """A constant zone (std 0) gets z-score 0 for every hour, never NaN."""
    result = hotspot.zscore(_toy_series())
    zone2 = result.loc[2]
    assert all(float(v) == 0.0 for v in zone2)
    assert not zone2.isna().any()


def test_hotspot_flag_needs_both_conditions() -> None:
    """H1: z >= 2.0 AND pickups >= 50 — either alone is not a hotspot."""
    frame = pd.DataFrame(
        {
            "location_id": [1, 1, 1],
            "hour": pd.date_range("2026-09-01", periods=3, freq="h"),
            "pickups": [49, 500, 500],
            "zscore": [3.0, 1.9, 2.5],
        }
    )
    flagged = hotspot.flag_hotspots(frame)
    assert flagged["is_hotspot"].tolist() == [0, 0, 1]


def test_top_zones_by_total_with_stable_tie_break() -> None:
    """Top-n is by total pickups; ties break by location_id ascending."""
    summary = pd.DataFrame(
        {
            "location_id": [3, 1, 2],
            "total_pickups": [100, 100, 50],
        }
    )
    top = hotspot.top_zones(summary, n=2)
    assert top["location_id"].tolist() == [1, 3]


def test_hotspot_summary_columns_and_rank() -> None:
    """Summary has the frozen columns; rank 1 is the top zone by volume."""
    summary = pd.read_csv(PROCESSED / "hotspot_summary.csv")
    assert list(summary.columns) == [
        "location_id",
        "borough",
        "zone",
        "total_pickups",
        "mean_hourly_pickups",
        "std_hourly_pickups",
        "max_hourly_pickups",
        "busiest_hour",
        "hotspot_hours",
        "hotspot_share_pct",
        "rank_total",
    ]
    assert len(summary) == 263
    assert summary.iloc[0]["rank_total"] == 1
    assert summary["total_pickups"].is_monotonic_decreasing
    assert summary.iloc[0]["location_id"] == 237
    assert summary.iloc[0]["total_pickups"] == 172832


def test_hotspot_share_equals_hours_over_720() -> None:
    """hotspot_share_pct = hotspot_hours / 720 * 100, recomputed from raw rows."""
    zone_hour = pd.read_csv(PROCESSED / "zone_hour.csv")
    summary = pd.read_csv(PROCESSED / "hotspot_summary.csv")
    for location_id in [237, 161, 79]:
        expected = int(
            (
                (zone_hour["location_id"] == location_id)
                & (zone_hour["zscore"] >= 2.0)
                & (zone_hour["pickups"] >= 50)
            ).sum()
        )
        row = summary[summary["location_id"] == location_id].iloc[0]
        assert int(row["hotspot_hours"]) == expected
        assert abs(float(row["hotspot_share_pct"]) - expected / 720 * 100) < 0.01


def test_busiest_zone_hour_matches_max_row() -> None:
    """Each zone's busiest_hour is the ISO hour of its max-pickups row."""
    zone_hour = pd.read_csv(PROCESSED / "zone_hour.csv")
    summary = pd.read_csv(PROCESSED / "hotspot_summary.csv")
    row = summary[summary["location_id"] == 79].iloc[0]
    assert row["busiest_hour"] == "2026-09-13T01:00:00-04:00"
    assert row["max_hourly_pickups"] == 794
    max_row = zone_hour[zone_hour["location_id"] == 79].loc[
        zone_hour[zone_hour["location_id"] == 79]["pickups"].idxmax()
    ]
    assert max_row["hour"] == row["busiest_hour"]


def test_hotspot_raises_on_empty_frame() -> None:
    """Hotspot functions raise (never silently return) on empty input."""
    empty = pd.DataFrame({"location_id": [], "pickups": []})
    with pytest.raises(ValueError):
        hotspot.zone_stats(empty)
    with pytest.raises(ValueError):
        hotspot.flag_hotspots(empty)
