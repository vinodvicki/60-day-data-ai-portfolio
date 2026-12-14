"""Ratio identities and aggregation rules (plan §3)."""

from __future__ import annotations

import pandas as pd
import pytest

from src import affordability_metrics as am


def test_ratio_identities_carry_x12() -> None:
    assert am.price_to_income(500_000.0, 100_000.0) == pytest.approx(5.0)
    assert am.rent_to_income_pct(1_500.0, 60_000.0) == pytest.approx(30.0)
    assert am.price_to_rent(360_000.0, 1_500.0) == pytest.approx(20.0)


def test_growth_and_index() -> None:
    assert am.growth_pct(100.0, 125.0) == pytest.approx(25.0)
    assert am.index_to_base(250.0, 200.0) == pytest.approx(125.0)


def test_panel_ratios_recompute(panel: pd.DataFrame) -> None:
    for record in panel.to_dict("records"):
        assert record["price_to_income"] == pytest.approx(
            record["zhvi_annual_mean_usd"] / record["acs_median_hh_income_usd"],
            abs=1e-6,
        )
        assert record["rent_to_income_pct"] == pytest.approx(
            100.0
            * 12.0
            * record["acs_median_gross_rent_usd"]
            / record["acs_median_hh_income_usd"],
            abs=1e-6,
        )
        assert record["price_to_rent_state"] == pytest.approx(
            record["zhvi_annual_mean_usd"]
            / (12.0 * record["acs_median_gross_rent_usd"]),
            abs=1e-6,
        )


def test_annual_mean_differs_from_december(panel: pd.DataFrame) -> None:
    assert (panel["zhvi_annual_mean_usd"] != panel["zhvi_dec_usd"]).all()
    ca = panel[(panel["state_abbr"] == "CA") & (panel["year"] == 2025)].iloc[0]
    assert ca["price_to_income"] == pytest.approx(
        ca["zhvi_annual_mean_usd"] / ca["acs_median_hh_income_usd"], abs=1e-6
    )


def test_ranked_latest_year_deterministic(panel: pd.DataFrame) -> None:
    ranked = am.ranked_latest_year(panel, 2025)
    assert len(ranked) == 51
    assert ranked["rank"].tolist() == list(range(1, 52))
    assert ranked.iloc[0]["state_abbr"] == "HI"
    assert ranked.iloc[-1]["state_abbr"] == "WV"
    values = ranked["price_to_income"].tolist()
    assert values == sorted(values, reverse=True)
