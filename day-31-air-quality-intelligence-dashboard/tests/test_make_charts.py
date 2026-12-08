"""Tests for the Day 31 charts (plan.md §5.8): exactly 4 real PNGs."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.data_pipeline import (
    build_aqi_category_summary,
    build_monthly_summary,
    build_site_scorecard,
)
from src.make_charts import (
    chart_site_map,
    make_all_charts,
)

ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = ROOT / "data" / "processed"
CHARTS_DIR = ROOT / "outputs" / "charts"

CHART_NAMES = [
    "01_site_ranking.png",
    "02_monthly_seasonal.png",
    "03_aqi_category_share.png",
    "04_site_map.png",
]
PNG_HEADER = b"\x89PNG\r\n\x1a\n"


def _write_fixture_processed(
    tmp_path: Path, daily_frame: pd.DataFrame, sites_frame: pd.DataFrame
) -> Path:
    """Write the fixture aggregations to a tmp processed dir."""
    processed = tmp_path / "processed"
    processed.mkdir()
    daily_frame.to_csv(processed / "pm25_daily.csv", index=False)
    sites_out = sites_frame.copy()
    sites_out["coverage_pct"] = (sites_out["observed_days"] / 731.0 * 100.0).round(2)
    sites_out.to_csv(processed / "sites.csv", index=False)
    build_site_scorecard(daily_frame, sites_frame).to_csv(
        processed / "site_scorecard.csv", index=False
    )
    build_monthly_summary(daily_frame, sites_frame).to_csv(
        processed / "monthly_summary.csv", index=False
    )
    build_aqi_category_summary(daily_frame, sites_frame).to_csv(
        processed / "aqi_category_summary.csv", index=False
    )
    return processed


def test_make_all_charts_produces_four_valid_pngs(
    tmp_path: Path, daily_frame: pd.DataFrame, sites_frame: pd.DataFrame
) -> None:
    """make_all_charts on fixture CSVs produces exactly the 4 files in §6,
    each a non-empty valid PNG > 10 KB."""
    processed = _write_fixture_processed(tmp_path, daily_frame, sites_frame)
    charts = tmp_path / "charts"
    paths = make_all_charts(processed, charts)
    assert [p.name for p in paths] == CHART_NAMES
    assert sorted(p.name for p in charts.iterdir()) == sorted(CHART_NAMES)
    for path in paths:
        data = path.read_bytes()
        assert data[:8] == PNG_HEADER
        assert len(data) > 10_000


def test_charts_handle_empty_input(tmp_path: Path) -> None:
    """Chart builders do not crash on an empty/low-n input."""
    empty = pd.DataFrame(
        columns=["city", "mean_pm25", "mean_aqi", "observed_days", "coverage_pct"]
    )
    out = tmp_path / "empty.png"
    from src.make_charts import chart_site_ranking

    result = chart_site_ranking(empty, out)
    assert result.exists()
    assert result.read_bytes()[:8] == PNG_HEADER


def test_site_map_marks_low_coverage_distinctly(
    tmp_path: Path, daily_frame: pd.DataFrame, sites_frame: pd.DataFrame
) -> None:
    """The site map renders differently when a site is low-coverage: the
    low-coverage marker is drawn distinctly (red ring) from the rest."""
    scorecard = build_site_scorecard(daily_frame, sites_frame)
    sites = sites_frame.copy()
    sites["coverage_pct"] = [99.0, 99.0, 99.0]
    high = chart_site_map(sites, scorecard, tmp_path / "high.png")
    sites_low = sites_frame.copy()
    sites_low["coverage_pct"] = [50.0, 99.0, 99.0]
    low = chart_site_map(sites_low, scorecard, tmp_path / "low.png")
    assert high.read_bytes() != low.read_bytes()
    assert low.stat().st_size > 10_000


def test_committed_charts_exist_and_are_real() -> None:
    """The 4 committed charts exist, are valid PNGs, and are ≥ 1000 px wide."""
    from PIL import Image

    for name in CHART_NAMES:
        path = CHARTS_DIR / name
        assert path.exists(), f"{name} missing"
        assert path.read_bytes()[:8] == PNG_HEADER
        assert path.stat().st_size > 10_000
        with Image.open(path) as img:
            assert img.size[0] >= 1000, f"{name} too narrow: {img.size}"
