"""Day 24 — chart tests: the 4 frozen PNGs render from the processed CSVs."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.make_charts import (
    chart_01_trend,
    chart_02_momentum,
    chart_03_clusters,
    chart_04_nlp,
)

ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = ROOT / "data" / "processed"
CHARTS_DIR = ROOT / "outputs" / "charts"

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def _assert_png(path: Path) -> None:
    """A chart file exists, is non-empty, and starts with the PNG magic."""
    assert path.exists(), f"missing chart {path}"
    assert path.stat().st_size > 0
    assert path.read_bytes()[:8] == PNG_MAGIC


def test_chart_01_trend_renders(tmp_path: Path) -> None:
    """Chart 01 renders from new_repo_counts.csv (51 rows)."""
    counts = pd.read_csv(PROCESSED_DIR / "new_repo_counts.csv")
    path = chart_01_trend(counts, tmp_path)
    _assert_png(path)


def test_chart_02_momentum_renders(tmp_path: Path) -> None:
    """Chart 02 renders from indicators.csv (17 rows)."""
    indicators = pd.read_csv(PROCESSED_DIR / "indicators.csv")
    path = chart_02_momentum(indicators, tmp_path)
    _assert_png(path)


def test_chart_03_clusters_renders(tmp_path: Path) -> None:
    """Chart 03 renders from the indicators/health/clusters CSVs."""
    indicators = pd.read_csv(PROCESSED_DIR / "indicators.csv")
    health = pd.read_csv(PROCESSED_DIR / "flagship_health.csv")
    clusters = pd.read_csv(PROCESSED_DIR / "clusters.csv")
    path = chart_03_clusters(indicators, health, clusters, tmp_path)
    _assert_png(path)


def test_chart_04_nlp_renders(tmp_path: Path) -> None:
    """Chart 04 renders from nlp_terms.csv."""
    nlp_terms = pd.read_csv(PROCESSED_DIR / "nlp_terms.csv")
    path = chart_04_nlp(nlp_terms, tmp_path)
    _assert_png(path)


def test_committed_charts_exist_and_are_png() -> None:
    """All 4 committed charts exist in outputs/charts/ and are valid PNGs."""
    for name in (
        "01_trend_new_repos.png",
        "02_momentum_ranking.png",
        "03_cluster_scatter.png",
        "04_nlp_top_terms.png",
    ):
        _assert_png(CHARTS_DIR / name)
