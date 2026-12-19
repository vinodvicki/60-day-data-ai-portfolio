"""Exactly five valid, non-trivial chart PNGs."""

from __future__ import annotations

from pathlib import Path

from src.make_charts import CHART_FUNCTIONS, main

ROOT = Path(__file__).resolve().parent.parent
EXPECTED = [
    "01_choropleth_ports_per_1000_ev.png",
    "02_station_scatter_map.png",
    "03_priority_top10_shortfall.png",
    "04_ev_holdout_and_forecast.png",
    "05_annual_ports_per_1000_ev_trajectory.png",
]


def test_committed_charts_exist_and_are_valid_pngs() -> None:
    charts = sorted(p.name for p in (ROOT / "outputs/charts").glob("*.png"))
    assert charts == EXPECTED
    for name in EXPECTED:
        path = ROOT / "outputs/charts" / name
        assert path.stat().st_size > 20_000, name
        assert path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n", name


def test_chart_functions_run_on_committed_data(tmp_path: Path) -> None:
    paths = main(tmp_path)
    assert [p.name for p in paths] == EXPECTED
    assert len(CHART_FUNCTIONS) == 5
    for path in paths:
        assert path.stat().st_size > 20_000
