"""Chart tests: exactly five non-empty PNGs from processed CSVs."""

from __future__ import annotations

import shutil
from pathlib import Path

from src import make_charts

PROCESSED = Path(__file__).resolve().parent.parent / "data" / "processed"

EXPECTED = [
    "01_agency_volume_open.png",
    "02_complaint_mix.png",
    "03_response_time_by_agency.png",
    "04_backlog_age.png",
    "05_grid_hotspots.png",
]


def test_five_charts_produced(tmp_path: Path) -> None:
    fixture_processed = tmp_path / "processed"
    shutil.copytree(PROCESSED, fixture_processed)
    out = tmp_path / "charts"
    paths = make_charts.make_all(fixture_processed, out, label="2026-12-23")
    assert [path.name for path in paths] == EXPECTED
    for path in paths:
        data = path.read_bytes()
        assert len(data) > 10_000
        assert data[:8] == b"\x89PNG\r\n\x1a\n"
