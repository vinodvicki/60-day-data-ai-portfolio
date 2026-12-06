"""Day 29 chart tests: the 5 charts render from the processed CSVs."""

from __future__ import annotations

from pathlib import Path

from src import make_charts

ROOT = Path(__file__).resolve().parents[1]
CHARTS = ROOT / "outputs" / "charts"

CHART_FILES = [
    "01_hotspot_map.png",
    "02_hourly_profile.png",
    "03_monthly_trend.png",
    "04_contributing_factors.png",
    "05_top_streets.png",
]


def test_charts_render_from_processed_csvs() -> None:
    """make_charts.main() renders all 5 charts as valid non-empty PNGs."""
    make_charts.main()
    for name in CHART_FILES:
        path = CHARTS / name
        assert path.exists(), name
        assert path.stat().st_size > 10_000, name
        assert path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n", name


def test_charts_are_1280px_wide() -> None:
    """Every chart is 1280 px wide (plan §5)."""
    import struct

    for name in CHART_FILES:
        path = CHARTS / name
        assert path.exists(), name
        with path.open("rb") as handle:
            handle.seek(16)
            width = struct.unpack(">I", handle.read(4))[0]
        assert width == 1280, f"{name}: width {width}"
