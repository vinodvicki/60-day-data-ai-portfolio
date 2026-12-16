"""Chart builders run and write PNGs (regenerates committed charts)."""

from __future__ import annotations

import pandas as pd

from src import make_charts


def test_all_charts_build(
    processed: dict[str, pd.DataFrame], rates: pd.DataFrame
) -> None:
    paths = [
        make_charts.chart_state_dti(processed["state_scenarios"]),
        make_charts.chart_heatmap(processed["sensitivity_grid"]),
        make_charts.chart_tornado(processed["tornado_sensitivity"]),
        make_charts.chart_amortisation(processed["amortisation_reference"]),
        make_charts.chart_rates(rates),
    ]
    for path in paths:
        assert path.exists() and path.stat().st_size > 10_000


def test_charts_main() -> None:
    assert make_charts.main() == 0
