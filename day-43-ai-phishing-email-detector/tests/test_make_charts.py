"""Chart files exist and are non-trivial PNGs."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXPECTED = [
    "01_pr_roc_curves.png",
    "02_threshold_tradeoff.png",
    "03_calibration.png",
    "04_top_coefficients.png",
    "05_subgroup_error_rates.png",
]


def test_five_charts_present() -> None:
    charts = ROOT / "outputs" / "charts"
    assert sorted(p.name for p in charts.glob("*.png")) == EXPECTED
    for name in EXPECTED:
        data = (charts / name).read_bytes()
        assert data[:8] == b"\x89PNG\r\n\x1a\n"
        assert len(data) > 20_000


def test_chart_functions_regenerate() -> None:
    from src.make_charts import (
        chart_calibration,
        chart_coefficients,
        chart_curves,
        chart_subgroups,
        chart_threshold,
    )

    for fn in (
        chart_curves,
        chart_threshold,
        chart_calibration,
        chart_coefficients,
        chart_subgroups,
    ):
        path = fn()
        assert path.exists() and path.stat().st_size > 20_000
