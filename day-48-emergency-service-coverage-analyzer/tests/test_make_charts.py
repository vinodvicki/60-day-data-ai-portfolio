"""Chart tests: exactly five non-empty PNGs from processed data."""

from __future__ import annotations

from pathlib import Path

from src import make_charts

EXPECTED = [
    "01_coverage_gaps_map.png",
    "02_distance_bands_population.png",
    "03_nearest_distance_distribution.png",
    "04_assigned_population_per_station.png",
    "05_redundancy_proximity_counts.png",
]


def test_five_charts_produced(tmp_path: Path) -> None:
    paths = make_charts.make_all(out=tmp_path)
    assert [path.name for path in paths] == EXPECTED
    for path in paths:
        payload = path.read_bytes()
        assert len(payload) > 10_000
        assert payload[:8] == b"\x89PNG\r\n\x1a\n"
