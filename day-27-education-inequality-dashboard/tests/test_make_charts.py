"""Day 27 charts: the 4 PNGs render from the processed CSVs."""

from __future__ import annotations

from pathlib import Path

from src import make_charts

ROOT = Path(__file__).resolve().parents[1]
CHARTS = ROOT / "outputs" / "charts"

CHART_FILES = [
    "01_funding_vs_graduation.png",
    "02_quintile_gap.png",
    "03_poverty_trends.png",
    "04_classifier.png",
]


def test_charts_render_from_processed_csvs() -> None:
    """make_charts.main() draws all 4 charts; each is a valid non-empty PNG."""
    make_charts.main()
    for name in CHART_FILES:
        path = CHARTS / name
        assert path.exists(), name
        assert path.stat().st_size > 10_000, name
        assert path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n", name
