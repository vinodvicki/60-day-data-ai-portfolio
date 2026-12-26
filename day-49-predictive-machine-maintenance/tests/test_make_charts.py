"""Five charts from fixture processed data, non-empty PNGs."""

from __future__ import annotations

import shutil
from pathlib import Path

from conftest import PROCESSED

from src import make_charts

EXPECTED = [
    "01_failure_modes_and_prevalence.png",
    "02_pr_roc_curves.png",
    "03_alert_budget.png",
    "04_per_mode_recall.png",
    "05_calibration_and_scores.png",
]


def test_make_all_five_charts(tmp_path: Path) -> None:
    fixture = tmp_path / "processed"
    shutil.copytree(PROCESSED, fixture)
    out = tmp_path / "charts"
    paths = make_charts.make_all(processed=fixture, out=out)
    assert [p.name for p in paths] == EXPECTED
    for path in paths:
        data = path.read_bytes()
        assert len(data) > 10_000
        assert data[:8] == b"\x89PNG\r\n\x1a\n"
