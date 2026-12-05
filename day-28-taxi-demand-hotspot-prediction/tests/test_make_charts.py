"""Day 28 chart tests: committed PNGs valid + functions render on toy data."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from src import make_charts

ROOT = Path(__file__).resolve().parents[1]
CHARTS = ROOT / "outputs" / "charts"

CHART_FILES = [
    "01_hotspot_map.png",
    "02_hourly_profile.png",
    "03_top_zones.png",
    "04_forecast.png",
]

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def test_committed_charts_exist_nonempty_valid_png() -> None:
    """The 4 charts exist, are non-empty, have valid PNG headers, 1280 px wide."""
    from PIL import Image

    for name in CHART_FILES:
        path = CHARTS / name
        assert path.exists(), name
        assert path.stat().st_size > 10_000, name
        assert path.read_bytes()[:8] == PNG_MAGIC, name
        with Image.open(path) as image:
            assert image.size[0] == 1280, name


def _toy_geojson() -> dict:
    return {
        "type": "FeatureCollection",
        "features": [
            {
                "type": "Feature",
                "properties": {"LocationID": 1, "borough": "Manhattan", "zone": "A"},
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [
                        [
                            [-74.0, 40.7],
                            [-73.9, 40.7],
                            [-73.9, 40.8],
                            [-74.0, 40.8],
                            [-74.0, 40.7],
                        ]
                    ],
                },
            },
            {
                "type": "Feature",
                "properties": {"LocationID": 2, "borough": "Queens", "zone": "B"},
                "geometry": {
                    "type": "Polygon",
                    "coordinates": [
                        [
                            [-73.9, 40.7],
                            [-73.8, 40.7],
                            [-73.8, 40.8],
                            [-73.9, 40.8],
                            [-73.9, 40.7],
                        ]
                    ],
                },
            },
        ],
    }


def test_chart_hotspot_map_renders(tmp_path: Path) -> None:
    """Chart 01 renders from toy zone-hour rows + toy GeoJSON."""
    zone_hour = pd.DataFrame(
        {
            "location_id": [1, 2, 1, 2],
            "hour": [
                "2026-09-01T00:00:00-04:00",
                "2026-09-01T00:00:00-04:00",
                "2026-09-01T01:00:00-04:00",
                "2026-09-01T01:00:00-04:00",
            ],
            "pickups": [100, 60, 90, 70],
            "zscore": [2.5, 1.0, 2.1, 0.5],
        }
    )
    summary = pd.DataFrame(
        {"location_id": [1, 2], "zone": ["A", "B"], "total_pickups": [190, 130]}
    )
    out = tmp_path / "01_hotspot_map.png"
    result = make_charts.chart_hotspot_map(zone_hour, summary, _toy_geojson(), out)
    assert result.exists()
    assert result.read_bytes()[:8] == PNG_MAGIC


def test_chart_hourly_profile_renders(tmp_path: Path) -> None:
    """Chart 02 renders from a toy 7-day x 24-hour citywide frame."""
    hours = pd.date_range("2026-09-01", "2026-09-08", freq="h", inclusive="left")
    zone_hour = pd.DataFrame(
        {
            "location_id": [1] * len(hours),
            "hour": [h.isoformat() for h in hours],
            "pickups": [100 + int(h.hour) * 10 for h in hours],
        }
    )
    out = tmp_path / "02_hourly_profile.png"
    result = make_charts.chart_hourly_profile(zone_hour, out)
    assert result.exists()
    assert result.read_bytes()[:8] == PNG_MAGIC


def test_chart_top_zones_renders(tmp_path: Path) -> None:
    """Chart 03 renders from a toy top-10 summary."""
    summary = pd.DataFrame(
        {
            "location_id": [1, 2],
            "zone": ["A", "B"],
            "total_pickups": [1000, 800],
            "hotspot_share_pct": [5.0, 2.5],
            "hotspot_hours": [36, 18],
        }
    )
    out = tmp_path / "03_top_zones.png"
    result = make_charts.chart_top_zones(summary, out)
    assert result.exists()
    assert result.read_bytes()[:8] == PNG_MAGIC


def test_chart_forecast_renders(tmp_path: Path) -> None:
    """Chart 04 renders from toy test-week forecasts + metrics."""
    hours = pd.date_range("2026-09-24", "2026-10-01", freq="h", inclusive="left")
    forecasts = pd.DataFrame(
        {
            "location_id": ["CITYWIDE"] * 168 + ["1"] * 168,
            "hour": [h.isoformat() for h in hours] * 2,
            "actual": [100] * 336,
            "predicted_seasonal_naive": [95] * 336,
            "predicted_profile": [98] * 336,
        }
    )
    metrics = pd.DataFrame(
        {
            "location_id": ["CITYWIDE"] * 3 + ["1"] * 3,
            "method": ["seasonal_naive", "profile", "flat_mean"] * 2,
            "mae": [5.0, 4.0, 50.0, 5.0, 4.0, 50.0],
            "rmse": [6.0, 5.0, 55.0, 6.0, 5.0, 55.0],
            "bias": [1.0, 0.5, 2.0, 1.0, 0.5, 2.0],
            "n_test_hours": [168] * 6,
            "mean_hourly_pickups": [100.0] * 6,
        }
    )
    out = tmp_path / "04_forecast.png"
    result = make_charts.chart_forecast(forecasts, metrics, out)
    assert result.exists()
    assert result.read_bytes()[:8] == PNG_MAGIC
