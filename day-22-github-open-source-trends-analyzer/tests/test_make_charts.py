"""Day 22 — chart tests: the 4 frozen charts render from the processed CSVs."""

from __future__ import annotations

from pathlib import Path

from src.make_charts import CHART_NAMES, build_all

ROOT = Path(__file__).resolve().parents[1]
CHARTS_DIR = ROOT / "outputs" / "charts"

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def test_charts_render_and_are_valid_pngs() -> None:
    """All 4 charts exist, are non-empty, and start with a PNG header."""
    paths = build_all(ROOT)
    assert len(paths) == 4
    assert [p.name for p in paths] == CHART_NAMES
    for path in paths:
        assert path.exists(), f"missing chart {path}"
        assert path.stat().st_size > 10_000, f"{path} suspiciously small"
        assert path.read_bytes()[:8] == PNG_MAGIC, f"{path} is not a PNG"


def test_chart_names_match_plan() -> None:
    """Chart filenames are exactly the 4 frozen names (plan §6)."""
    assert CHART_NAMES == [
        "01_stars_and_growth.png",
        "02_issue_activity.png",
        "03_release_cadence.png",
        "04_maintenance_momentum.png",
    ]
    for name in CHART_NAMES:
        assert (CHARTS_DIR / name).exists()
