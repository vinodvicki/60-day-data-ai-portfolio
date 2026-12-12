"""Chart generation smoke (offline, into a temp tree)."""

from __future__ import annotations

import shutil
from pathlib import Path

from src import make_charts

ROOT: Path = Path(__file__).resolve().parents[1]
EXPECTED = [
    "01_roc_pr_curves.png",
    "02_calibration.png",
    "03_feature_importance.png",
    "04_cancellation_rates.png",
    "05_risk_tiers_segments.png",
]


def test_charts_exist_and_nonempty() -> None:
    for name in EXPECTED:
        path = ROOT / "outputs" / "charts" / name
        assert path.exists(), name
        assert path.stat().st_size > 10_000, name


def test_chart_functions_regenerate(tmp_path: Path) -> None:
    # Copy only what the non-refit charts need; curves refit is covered by
    # the pipeline/make_charts run in CI, not re-run per test.
    processed = tmp_path / "data" / "processed"
    processed.mkdir(parents=True)
    for csv in (ROOT / "data" / "processed").glob("*.csv"):
        shutil.copy(csv, processed / csv.name)
    out = tmp_path / "charts"
    make_charts.chart_calibration(tmp_path, out)
    make_charts.chart_importance(tmp_path, out)
    make_charts.chart_rates(tmp_path, out)
    make_charts.chart_tiers(tmp_path, out)
    for name in EXPECTED[1:]:
        assert (out / name).stat().st_size > 10_000
