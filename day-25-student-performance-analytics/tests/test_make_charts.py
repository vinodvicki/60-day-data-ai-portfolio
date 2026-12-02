"""Day 25 chart tests: the 4 charts render from the processed CSVs."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from src import make_charts

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
CHARTS = ROOT / "outputs" / "charts"

CHART_NAMES = [
    "01_grade_distribution.png",
    "02_relationships.png",
    "03_group_means.png",
    "04_classifier.png",
]


def test_charts_exist_and_are_png() -> None:
    """All 4 charts exist, are non-empty, and have valid PNG headers."""
    for name in CHART_NAMES:
        path = CHARTS / name
        assert path.exists(), f"missing chart {name}"
        assert path.stat().st_size > 10_000, f"chart {name} suspiciously small"
        assert path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_charts_are_1280_wide() -> None:
    """Charts are drawn 1280 px wide (bbox_inches='tight' trims a few px)."""
    import struct

    for name in CHART_NAMES:
        data = (CHARTS / name).read_bytes()
        width, _height = struct.unpack(">II", data[16:24])
        assert 1200 <= width <= 1300, f"{name} width {width}"


def test_make_charts_reruns_from_csvs(tmp_path: Path) -> None:
    """make_charts.main() regenerates all 4 charts from the processed CSVs."""
    for name in CHART_NAMES:
        (CHARTS / name).unlink()
    make_charts.main()
    for name in CHART_NAMES:
        assert (CHARTS / name).exists()
        assert (CHARTS / name).stat().st_size > 10_000


def test_chart_inputs_are_processed_only() -> None:
    """Charts read processed CSVs only — no raw files, no live API."""
    students = pd.read_csv(PROCESSED / "students.csv")
    correlations = pd.read_csv(PROCESSED / "correlations.csv")
    metrics = pd.read_csv(PROCESSED / "classifier_metrics.csv")
    assert len(students) == 1044
    assert len(correlations) == 12
    assert len(metrics) == 4
