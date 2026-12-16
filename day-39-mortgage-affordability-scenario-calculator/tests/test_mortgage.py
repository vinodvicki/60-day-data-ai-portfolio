"""Engine tests: closed form vs schedule, solver, edges."""

from __future__ import annotations

import math

import numpy as np
import pytest

from src import mortgage


def test_monthly_pi_known_value() -> None:
    # $300k, 6%, 30yr is the textbook $1,798.65.
    assert mortgage.monthly_pi(300_000, 0.06, 30) == pytest.approx(1798.65, abs=0.01)


def test_monthly_pi_zero_rate_and_zero_loan() -> None:
    assert mortgage.monthly_pi(120_000, 0.0, 10) == pytest.approx(1000.0)
    assert mortgage.monthly_pi(0, 0.07, 30) == 0.0


def test_monthly_pi_rejects_nonsense() -> None:
    with pytest.raises(ValueError):
        mortgage.monthly_pi(-1, 0.06, 30)
    with pytest.raises(ValueError):
        mortgage.monthly_pi(1000, -0.01, 30)
    with pytest.raises(ValueError):
        mortgage.monthly_pi(1000, 0.06, 0)


def test_schedule_clears_and_matches_closed_form() -> None:
    loan, rate = 272_648.58, 0.0723
    schedule = mortgage.amortisation_schedule(loan, rate, 30)
    assert len(schedule) == 360
    assert schedule[-1].balance == pytest.approx(0.0, abs=1e-6)
    assert schedule[-1].cumulative_principal == pytest.approx(loan, abs=0.01)
    closed = mortgage.total_interest(loan, rate, 30)
    assert schedule[-1].cumulative_interest == pytest.approx(closed, abs=0.05)
    assert schedule[0].payment == pytest.approx(
        mortgage.monthly_pi(loan, rate, 30), abs=1e-9
    )


def test_extra_principal_shortens_and_saves() -> None:
    base = mortgage.amortisation_schedule(300_000, 0.07, 30)
    fast = mortgage.amortisation_schedule(300_000, 0.07, 30, extra_principal=200)
    assert len(fast) < len(base)
    assert fast[-1].cumulative_interest < base[-1].cumulative_interest


def test_piti_pmi_threshold() -> None:
    at20 = mortgage.piti_breakdown(400_000, 0.20, 0.07)
    at10 = mortgage.piti_breakdown(400_000, 0.10, 0.07)
    assert at20.pmi == 0.0
    assert at10.pmi == pytest.approx(360_000 * 0.005 / 12)
    assert at20.tax == pytest.approx(400_000 * 0.011 / 12)
    assert at20.total == pytest.approx(
        at20.principal_interest + at20.tax + at20.insurance
    )


def test_dti_and_income_needed_inverse() -> None:
    piti = 2_400.0
    needed = mortgage.income_needed(piti, 0.28)
    assert mortgage.front_dti(piti, needed) == pytest.approx(0.28)
    assert mortgage.back_dti(piti, 400, needed) > 0.28


def test_max_price_solver_hits_target() -> None:
    price = mortgage.max_affordable_price(100_000, 0.20, 0.0723)
    b = mortgage.piti_breakdown(price, 0.20, 0.0723)
    assert mortgage.front_dti(b.total, 100_000) == pytest.approx(0.28, abs=0.0005)
    higher = mortgage.max_affordable_price(150_000, 0.20, 0.0723)
    assert higher > price


def test_max_price_with_pmi_and_hoa() -> None:
    plain = mortgage.max_affordable_price(100_000, 0.10, 0.0723)
    with_hoa = mortgage.max_affordable_price(100_000, 0.10, 0.0723, hoa_monthly=300)
    assert with_hoa < plain


def test_refinance_breakeven() -> None:
    months = mortgage.refinance_breakeven_months(300_000, 0.08, 0.06, 6_000)
    saving = mortgage.monthly_pi(300_000, 0.08, 30) - mortgage.monthly_pi(
        300_000, 0.06, 30
    )
    assert months == pytest.approx(6_000 / saving)
    assert math.isinf(mortgage.refinance_breakeven_months(300_000, 0.06, 0.08, 6_000))


def test_ols_recovers_line() -> None:
    x = np.column_stack([np.ones(50), np.linspace(0, 10, 50)])
    y = 2.0 + 3.0 * x[:, 1]
    result = mortgage.ols(y, x, ["intercept", "x"])
    assert result.coefficients == pytest.approx([2.0, 3.0], abs=1e-8)
    assert result.r_squared == pytest.approx(1.0)
    assert result.n == 50
