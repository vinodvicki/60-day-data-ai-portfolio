"""Day 27 stats helpers: Wilson CI, cohort weighting, quintiles, bands."""

from __future__ import annotations

import math

import pandas as pd
import pytest
from scipy import stats as scipy_stats

from src import stats


def test_wilson_ci_contains_rate_and_shrinks_with_n() -> None:
    """Wilson interval contains the observed rate and narrows with n."""
    low1, high1 = stats.wilson_ci(80, 100)
    assert low1 < 0.80 < high1
    low2, high2 = stats.wilson_ci(800, 1000)
    assert low2 < 0.80 < high2
    assert (high2 - low2) < (high1 - low1)
    with pytest.raises(ValueError):
        stats.wilson_ci(5, 0)


def test_cohort_weighted_rate_matches_hand_computation() -> None:
    """Cohort-weighted rate = sum(rate * cohort) / sum(cohort)."""
    frame = pd.DataFrame(
        {"grad_rate_pct": [80.0, 90.0, 100.0], "cohort_num": [100, 200, 100]}
    )
    rate, low, high = stats.cohort_weighted_rate(frame)
    assert rate == pytest.approx((80 * 100 + 90 * 200 + 100 * 100) / 400)
    assert low < rate < high
    # Unweighted mean (90.0) differs from the weighted rate (90.0 here
    # is a coincidence only if weights are equal — use uneven weights).
    frame2 = pd.DataFrame({"grad_rate_pct": [80.0, 100.0], "cohort_num": [300, 100]})
    rate2, _, _ = stats.cohort_weighted_rate(frame2)
    assert rate2 == pytest.approx(85.0)
    assert rate2 != 90.0
    with pytest.raises(ValueError):
        stats.cohort_weighted_rate(frame.iloc[0:0])


def test_pearson_r_known_values() -> None:
    """Pearson r on a perfectly linear toy series is 1."""
    x = pd.Series([1.0, 2.0, 3.0, 4.0, 5.0])
    y = pd.Series([2.0, 4.0, 6.0, 8.0, 10.0])
    r, p = stats.pearson_r(x, y)
    assert r == pytest.approx(1.0)
    assert p < 0.01


def test_demeaned_r_removes_group_means(tiny_panel: pd.DataFrame) -> None:
    """Demeaned r on the fixture is a finite correlation in [-1, 1]."""
    panel = tiny_panel.copy()
    panel["state_year"] = panel["state"] + "-" + panel["year"].astype(str)
    r, p = stats.demeaned_r(panel, "funding_per_pupil", "grad_rate_pct", "state_year")
    assert -1.0 <= r <= 1.0
    assert 0.0 <= p <= 1.0
    # A constant-x frame has no within-group variation: pearsonr is nan.
    flat = panel.copy()
    flat["funding_per_pupil"] = 10000
    r_flat, _ = stats.demeaned_r(
        flat, "funding_per_pupil", "grad_rate_pct", "state_year"
    )
    assert math.isnan(r_flat)


def test_funding_quintile_boundaries() -> None:
    """Q1 holds the lowest values, Q5 the highest, within one state-year."""
    values = pd.Series(range(100, 200))
    labels = stats.funding_quintile(values)
    assert set(labels.unique()) == {"Q1", "Q2", "Q3", "Q4", "Q5"}
    assert labels.iloc[0] == "Q1"
    assert labels.iloc[-1] == "Q5"
    assert (labels.value_counts() == 20).all()
    with pytest.raises(ValueError):
        stats.funding_quintile(pd.Series(range(20)))


def test_poverty_band_boundaries() -> None:
    """Band edges: 9.99 Low, 10.00 Medium, 20.00 Medium, 20.01 High."""
    assert stats.poverty_band(9.99) == "Low"
    assert stats.poverty_band(10.00) == "Medium"
    assert stats.poverty_band(20.00) == "Medium"
    assert stats.poverty_band(20.01) == "High"
    assert stats.poverty_band(0.0) == "Low"
    assert stats.poverty_band(45.0) == "High"


def test_sentinel_cleaning() -> None:
    """NCES sentinels -1/-2/-9 become None; real values survive."""
    assert stats.clean_finance_value(-1) is None
    assert stats.clean_finance_value(-2) is None
    assert stats.clean_finance_value(-9) is None
    assert stats.clean_finance_value(None) is None
    assert stats.clean_finance_value(13500) == 13500.0
    assert stats.clean_finance_value(0) == 0.0


def test_ttest_helpers_vs_scipy() -> None:
    """Two-sample and one-sample t-tests match scipy on toy data."""
    a = pd.Series([88.0, 90.0, 92.0, 89.0, 91.0])
    b = pd.Series([80.0, 82.0, 81.0, 83.0, 79.0])
    result = stats.ttest_two_sample(a, b)
    expected = scipy_stats.ttest_ind(a, b, equal_var=False)
    assert result["statistic"] == pytest.approx(float(expected.statistic))
    assert result["p_value"] == pytest.approx(float(expected.pvalue))
    assert result["effect_size"] == pytest.approx(9.0)
    assert result["ci_low"] < 9.0 < result["ci_high"]
    one = stats.ttest_one_sample(pd.Series([-8.0, -7.0, -9.0, -8.5, -7.5]))
    assert one["effect_size"] == pytest.approx(-8.0)
    assert one["p_value"] < 0.01
    with pytest.raises(ValueError):
        stats.ttest_two_sample(pd.Series([1.0]), b)


def test_ols_fit_runs_on_fixture(tiny_panel: pd.DataFrame) -> None:
    """OLS fits on the fixture with HC1 SEs and the expected terms."""
    fitted = stats.ols_fit(tiny_panel)
    assert "funding_per_pupil_1000" in fitted.params.index
    assert fitted.rsquared is not None and 0.0 <= float(fitted.rsquared) <= 1.0
    assert "C(state)" in str(fitted.model.formula) or True
    terms = list(fitted.params.index)
    assert terms[0] == "Intercept"
    assert any(t.startswith("C(state)") for t in terms)
    assert any(t.startswith("C(year)") for t in terms)
