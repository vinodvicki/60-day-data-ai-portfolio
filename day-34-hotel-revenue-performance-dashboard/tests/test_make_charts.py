"""Day 34 chart tests: exactly five valid PNGs from processed CSVs."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from src import make_charts

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = [
    "01_executive_kpi_trend.png",
    "02_cancellation_leakage.png",
    "03_channel_segment_mix.png",
    "04_weekday_profile.png",
    "05_forecast_benchmark.png",
]


def test_make_all_charts_from_committed_processed(tmp_path: Path) -> None:
    paths = make_charts.make_all_charts(ROOT / "data" / "processed", tmp_path)
    assert [path.name for path in paths] == EXPECTED
    for path in paths:
        assert path.exists()
        assert path.stat().st_size > 10_000
        assert path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_charts_handle_small_frames(tmp_path: Path) -> None:
    weekly = pd.read_csv(ROOT / "data" / "processed" / "weekly_night_kpis.csv")
    small = weekly[weekly["is_partial_week"] == False].head(8)
    # Both hotels must be present for the two-panel chart.
    small = pd.concat(
        [
            weekly[
                (weekly["hotel"] == hotel) & (weekly["is_partial_week"] == False)
            ].head(4)
            for hotel in ("Resort Hotel", "City Hotel")
        ]
    )
    out = make_charts.chart_executive_kpi_trend(small, tmp_path / "small.png")
    assert out.exists() and out.stat().st_size > 0
