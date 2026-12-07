"""Tests for the Day 30 chart builders."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.data_pipeline import (
    build_hourly_summary,
    build_route_scorecard,
    build_stop_summary,
)
from src.make_charts import (
    chart_delay_distribution,
    chart_hourly_profile,
    chart_route_scorecard,
    chart_stop_map,
    make_all_charts,
)

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
CHART_NAMES = [
    "01_route_scorecard.png",
    "02_delay_distribution.png",
    "03_hourly_profile.png",
    "04_stop_map.png",
]


def _write_fixture_processed(tmp_path: Path, frame: pd.DataFrame) -> Path:
    """Write fixture processed CSVs the way the pipeline does."""
    processed = tmp_path / "processed"
    processed.mkdir(parents=True)
    csv_frame = frame.copy()
    csv_frame["scheduled_time"] = csv_frame["scheduled_time"].astype(str)
    csv_frame["predicted_time"] = csv_frame["predicted_time"].astype(str)
    csv_frame.to_csv(processed / "predictions.csv", index=False)
    build_route_scorecard(frame).to_csv(processed / "route_scorecard.csv", index=False)
    build_stop_summary(frame).to_csv(processed / "stop_summary.csv", index=False)
    build_hourly_summary(frame).to_csv(processed / "hourly_summary.csv", index=False)
    return processed


def test_make_all_charts_produces_exactly_four(
    tmp_path: Path, predictions_frame: pd.DataFrame
) -> None:
    """make_all_charts writes exactly the 4 named charts, each a real PNG."""
    processed = _write_fixture_processed(tmp_path, predictions_frame)
    charts_dir = tmp_path / "charts"
    paths = make_all_charts(processed, charts_dir)
    assert [p.name for p in paths] == CHART_NAMES
    assert sorted(p.name for p in charts_dir.iterdir()) == sorted(CHART_NAMES)
    for path in paths:
        data = path.read_bytes()
        assert data[:8] == PNG_MAGIC
        assert (
            len(data) > 10_000
        ), f"{path.name} is suspiciously small: {len(data)} bytes"


def test_chart_functions_handle_empty_input(tmp_path: Path) -> None:
    """Chart builders do not crash on empty / low-n input."""
    empty_scorecard = pd.DataFrame(
        columns=["route", "reliability_score", "on_time_pct", "mean_delay_min"]
    )
    empty_frame = pd.DataFrame(columns=["route", "delay_minutes"])
    empty_hourly = pd.DataFrame(
        columns=["scheduled_hour", "mean_delay_min", "on_time_pct"]
    )
    empty_stops = pd.DataFrame(
        columns=["stop_id", "stop_name", "mean_delay_min", "latitude", "longitude"]
    )
    chart_route_scorecard(empty_scorecard, tmp_path / "c1.png")
    chart_delay_distribution(empty_frame, tmp_path / "c2.png")
    chart_hourly_profile(empty_hourly, tmp_path / "c3.png")
    chart_stop_map(empty_stops, tmp_path / "c4.png")
    for name in ("c1.png", "c2.png", "c3.png", "c4.png"):
        assert (tmp_path / name).read_bytes()[:8] == PNG_MAGIC
