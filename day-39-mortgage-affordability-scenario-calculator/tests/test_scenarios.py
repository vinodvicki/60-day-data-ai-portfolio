"""Scenario-builder tests against committed inputs."""

from __future__ import annotations

import pandas as pd
import pytest

from src import mortgage, scenarios


def test_state_scenarios_shape_and_rank(states: pd.DataFrame) -> None:
    table = scenarios.state_scenarios(states, 0.0723)
    assert len(table) == 51
    assert table["front_dti_pct"].is_monotonic_increasing
    assert table["rank_most_affordable"].tolist() == list(range(1, 52))
    assert table["pmi_monthly_usd"].eq(0).all()  # 20% down


def test_state_scenario_hand_check(states: pd.DataFrame) -> None:
    table = scenarios.state_scenarios(states, 0.0723)
    ca = table[table["state_abbr"] == "CA"].iloc[0]
    b = mortgage.piti_breakdown(759_668.94, 0.20, 0.0723)
    assert ca["piti_monthly_usd"] == pytest.approx(round(b.total, 2), abs=0.01)
    assert ca["front_dti_pct"] == pytest.approx(
        mortgage.front_dti(b.total, 102_159) * 100, abs=0.01
    )


def test_reference_home_is_median(states: pd.DataFrame) -> None:
    price, income = scenarios.reference_home(states)
    assert price == pytest.approx(float(states["zhvi_dec_2025_usd"].median()))
    assert income == pytest.approx(
        float(states["acs_median_hh_income_2025_usd"].median())
    )


def test_grid_monotone_in_rate_and_down() -> None:
    grid = scenarios.sensitivity_grid(340_810.73, 81_760, 0.0723)
    assert len(grid) == 54
    at20 = grid[grid["down_pct"] == 0.20].sort_values("rate_pct")
    assert at20["piti_monthly_usd"].is_monotonic_increasing
    base_rate = grid[grid["rate_offset_pp"] == 0].sort_values("down_pct")
    assert base_rate["piti_monthly_usd"].is_monotonic_decreasing
    assert (grid.loc[grid["down_pct"] < 0.20, "pmi_monthly_usd"] > 0).all()


def test_tornado_sorted_and_rate_dominates_tax() -> None:
    frame = scenarios.tornado(340_810.73, 81_760, 0.0723)
    assert frame["swing_usd"].is_monotonic_decreasing
    rate_swing = float(
        frame.loc[frame["assumption"] == "Rate -/+1pp", "swing_usd"].iloc[0]
    )
    tax_swing = float(
        frame.loc[frame["assumption"] == "Tax rate -/+0.5pp", "swing_usd"].iloc[0]
    )
    assert rate_swing > tax_swing


def test_stress_direction(states: pd.DataFrame) -> None:
    price, income = scenarios.reference_home(states)
    frame = scenarios.stress_scenarios(states, price, income, 0.0723)
    by_name = frame.set_index("scenario")
    assert (
        by_name.loc["Rate +2pp", "reference_piti_usd"]
        > by_name.loc["Base", "reference_piti_usd"]
    )
    assert (
        by_name.loc["Rate -/+1pp", "states_clearing_28pct"]
        >= by_name.loc["Base", "states_clearing_28pct"]
    )
    combined = "Combined: rate +2pp, tax/ins +20%, income -10%"
    assert (
        by_name.loc[combined, "states_clearing_28pct"]
        <= by_name.loc["Base", "states_clearing_28pct"]
    )


def test_amortisation_reference_endpoints() -> None:
    frame = scenarios.amortisation_reference(340_810.73, 0.0723)
    assert len(frame) == 31
    assert frame["balance_base_usd"].iloc[-1] == pytest.approx(0.0, abs=1.0)
    assert (
        frame["cum_interest_extra200_usd"].iloc[-1]
        < frame["cum_interest_base_usd"].iloc[-1]
    )


def test_elasticity_price_near_one(states: pd.DataFrame) -> None:
    table = scenarios.state_scenarios(states, 0.0723)
    grid = scenarios.sensitivity_grid(340_810.73, 81_760, 0.0723)
    frame = scenarios.elasticity_regression(table, grid)
    coef = frame[
        (frame["model"].str.startswith("log PITI ~ log price"))
        & (frame["term"] == "log_price")
    ]["coefficient"].iloc[0]
    # PITI is exactly proportional to price at fixed assumptions.
    assert coef == pytest.approx(1.0, abs=0.01)


def test_scenario_comparison_ordering() -> None:
    frame = scenarios.scenario_comparison(340_810.73, 81_760, 0.0723, 0.0651)
    by_name = frame.set_index("scenario")
    assert (
        by_name.loc["C: 20% down, 15-yr PMMS", "total_interest_usd"]
        < by_name.loc["A: 20% down, 30-yr PMMS", "total_interest_usd"]
    )
    assert (
        by_name.loc["D: 3% down + PMI, 30-yr PMMS", "piti_monthly_usd"]
        > by_name.loc["A: 20% down, 30-yr PMMS", "piti_monthly_usd"]
    )


def test_max_price_by_income_monotone() -> None:
    frame = scenarios.max_price_by_income(0.0723)
    assert frame["max_price_28pct_usd"].is_monotonic_increasing
    assert frame["front_dti_pct"].sub(28).abs().max() < 0.05


def test_rate_history_summary(rates: pd.DataFrame) -> None:
    frame = scenarios.rate_history_summary(rates)
    assert len(frame) == 2
    assert frame["latest_pct"].tolist() == pytest.approx(
        [float(rates["rate_30yr_pct"].iloc[-1]), float(rates["rate_15yr_pct"].iloc[-1])]
    )


def test_assumptions_register_labels() -> None:
    frame = scenarios.assumptions_table(0.0723, 0.0651, "2026-12-10")
    assert len(frame) == 10
    assert frame["basis"].str.contains("assumption|guidepost|PMMS").all()
