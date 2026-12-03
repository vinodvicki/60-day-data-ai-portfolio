"""Day 26 chart tests: the four charts render from the processed CSVs
(files exist, non-empty, valid PNG headers)."""

from __future__ import annotations

from pathlib import Path

from src import make_charts

ROOT = Path(__file__).resolve().parents[1]
CHARTS = ROOT / "outputs" / "charts"

CHART_NAMES = [
    "01_target_distribution.png",
    "02_signals.png",
    "03_fairness.png",
    "04_classifier.png",
]


def test_charts_render_from_processed_csvs() -> None:
    """make_charts.main() renders all four charts from the CSVs."""
    make_charts.main()
    for name in CHART_NAMES:
        path = CHARTS / name
        assert path.exists(), f"missing chart {name}"
        assert path.stat().st_size > 10_000, f"chart {name} suspiciously small"
        assert path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n", f"{name} is not a PNG"


def test_charts_are_1280px_wide() -> None:
    """Charts are drawn at the plan's 1280 px width (within the
    tight-bbox tolerance)."""
    import struct

    for name in CHART_NAMES:
        path = CHARTS / name
        assert path.exists()
        width, _ = struct.unpack(">II", path.read_bytes()[16:24])
        assert 1200 <= width <= 1350, f"{name} width {width}"
