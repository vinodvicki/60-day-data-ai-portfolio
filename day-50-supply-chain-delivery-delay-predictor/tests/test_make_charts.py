"""Chart builders produce the five expected PNGs."""

from __future__ import annotations

from conftest import ROOT

from src import make_charts

EXPECTED = [
    "01_late_rate_by_route_structure.png",
    "02_pr_roc_curves.png",
    "03_alert_budget.png",
    "04_per_segment_performance.png",
    "05_calibration_and_scores.png",
]


def test_charts_exist_and_nonempty() -> None:
    charts_dir = ROOT / "outputs" / "charts"
    for name in EXPECTED:
        path = charts_dir / name
        assert path.exists(), name
        assert path.stat().st_size > 10_000, name


def test_chart_builders_run() -> None:
    for builder in (
        make_charts.chart_route_structure,
        make_charts.chart_pr_roc,
        make_charts.chart_alert_budget,
        make_charts.chart_segments,
        make_charts.chart_calibration_scores,
    ):
        path = builder()
        assert path.exists() and path.stat().st_size > 10_000
