"""Day 39 mortgage engine: original amortisation/scenario mathematics.

Pure functions only — no I/O. Every rate/tax/insurance input is an
explicit caller-supplied assumption (see research_brief.md §1.3); this
module computes scenario arithmetic, it does not quote loans or judge
eligibility. Formulas are the standard closed forms, implemented from
scratch for this project.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

FRONT_DTI_BENCHMARK = 0.28
BACK_DTI_BENCHMARK = 0.36
DEFAULT_TAX_RATE = 0.011
DEFAULT_INSURANCE_RATE = 0.0035
DEFAULT_PMI_RATE = 0.005
PMI_LTV_THRESHOLD = 0.80


def _check(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def monthly_pi(loan: float, annual_rate: float, term_years: int) -> float:
    """Monthly principal-and-interest payment for a fixed-rate loan."""
    _check(loan >= 0, "loan must be >= 0")
    _check(annual_rate >= 0, "annual_rate must be >= 0")
    _check(term_years > 0, "term_years must be > 0")
    n = term_years * 12
    if loan == 0:
        return 0.0
    r = annual_rate / 12.0
    if r == 0:
        return loan / n
    return float(loan * r / (1.0 - (1.0 + r) ** -n))


@dataclass(frozen=True)
class PitiBreakdown:
    """Monthly housing-cost breakdown under labelled assumptions."""

    price: float
    down_payment: float
    loan: float
    principal_interest: float
    tax: float
    insurance: float
    hoa: float
    pmi: float
    total: float


def piti_breakdown(
    price: float,
    down_pct: float,
    annual_rate: float,
    term_years: int = 30,
    tax_rate: float = DEFAULT_TAX_RATE,
    insurance_rate: float = DEFAULT_INSURANCE_RATE,
    hoa_monthly: float = 0.0,
    pmi_rate: float = DEFAULT_PMI_RATE,
) -> PitiBreakdown:
    """PITI+PMI+HOA monthly breakdown; PMI only when LTV > 80%."""
    _check(price > 0, "price must be > 0")
    _check(0.0 <= down_pct < 1.0, "down_pct must be in [0, 1)")
    _check(tax_rate >= 0 and insurance_rate >= 0, "tax/insurance >= 0")
    _check(hoa_monthly >= 0 and pmi_rate >= 0, "hoa/pmi >= 0")
    down = price * down_pct
    loan = price - down
    pi = monthly_pi(loan, annual_rate, term_years)
    tax = price * tax_rate / 12.0
    insurance = price * insurance_rate / 12.0
    pmi = loan * pmi_rate / 12.0 if loan > PMI_LTV_THRESHOLD * price else 0.0
    total = pi + tax + insurance + hoa_monthly + pmi
    return PitiBreakdown(
        price=price,
        down_payment=down,
        loan=loan,
        principal_interest=pi,
        tax=tax,
        insurance=insurance,
        hoa=hoa_monthly,
        pmi=pmi,
        total=total,
    )


@dataclass(frozen=True)
class ScheduleRow:
    month: int
    payment: float
    principal: float
    interest: float
    balance: float
    cumulative_interest: float
    cumulative_principal: float


def amortisation_schedule(
    loan: float,
    annual_rate: float,
    term_years: int = 30,
    extra_principal: float = 0.0,
) -> list[ScheduleRow]:
    """Month-by-month schedule; final payment adjusted to clear balance."""
    _check(loan > 0, "loan must be > 0")
    _check(extra_principal >= 0, "extra_principal must be >= 0")
    base = monthly_pi(loan, annual_rate, term_years)
    r = annual_rate / 12.0
    balance = loan
    cum_interest = 0.0
    cum_principal = 0.0
    rows: list[ScheduleRow] = []
    month = 0
    while balance > 1e-9:
        month += 1
        interest = balance * r
        principal = min(base - interest + extra_principal, balance)
        if month == term_years * 12:  # final payment clears float residue
            principal = balance
        payment = principal + interest
        balance -= principal
        cum_interest += interest
        cum_principal += principal
        rows.append(
            ScheduleRow(
                month=month,
                payment=payment,
                principal=principal,
                interest=interest,
                balance=max(balance, 0.0),
                cumulative_interest=cum_interest,
                cumulative_principal=cum_principal,
            )
        )
        _check(month <= term_years * 12, "schedule overran term")
    return rows


def total_interest(loan: float, annual_rate: float, term_years: int = 30) -> float:
    """Lifetime interest at the contractual payment (closed form)."""
    return monthly_pi(loan, annual_rate, term_years) * term_years * 12 - loan


def front_dti(piti_monthly: float, annual_income: float) -> float:
    _check(annual_income > 0, "annual_income must be > 0")
    return piti_monthly * 12.0 / annual_income


def back_dti(
    piti_monthly: float, other_debts_monthly: float, annual_income: float
) -> float:
    _check(other_debts_monthly >= 0, "other_debts_monthly must be >= 0")
    _check(annual_income > 0, "annual_income must be > 0")
    return (piti_monthly + other_debts_monthly) * 12.0 / annual_income


def income_needed(
    piti_monthly: float, dti_target: float = FRONT_DTI_BENCHMARK
) -> float:
    """Gross annual income at which PITI exactly hits the DTI target."""
    _check(0 < dti_target < 1, "dti_target must be in (0, 1)")
    return piti_monthly * 12.0 / dti_target


def max_affordable_price(
    annual_income: float,
    down_pct: float,
    annual_rate: float,
    term_years: int = 30,
    dti_target: float = FRONT_DTI_BENCHMARK,
    tax_rate: float = DEFAULT_TAX_RATE,
    insurance_rate: float = DEFAULT_INSURANCE_RATE,
    hoa_monthly: float = 0.0,
    pmi_rate: float = DEFAULT_PMI_RATE,
    tolerance: float = 1.0,
) -> float:
    """Bisection solver: highest price whose front DTI <= target.

    PITI is strictly increasing in price (tax/insurance scale with
    price; PMI is a step at 20% down, fixed by down_pct), so the
    bracket [0, hi] with hi doubled until infeasible always contains
    the root.
    """
    _check(annual_income > 0, "annual_income must be > 0")

    def feasible(price: float) -> bool:
        piti = piti_breakdown(
            price,
            down_pct,
            annual_rate,
            term_years,
            tax_rate,
            insurance_rate,
            hoa_monthly,
            pmi_rate,
        ).total
        return front_dti(piti, annual_income) <= dti_target

    lo, hi = 1.0, 100_000.0
    while feasible(hi):
        hi *= 2.0
        _check(hi < 1e10, "no infeasible bracket found")
    while hi - lo > tolerance:
        mid = (lo + hi) / 2.0
        if feasible(mid):
            lo = mid
        else:
            hi = mid
    return lo


def refinance_breakeven_months(
    loan: float,
    old_rate: float,
    new_rate: float,
    closing_costs: float,
    term_years: int = 30,
) -> float:
    """Months for P&I saving to repay closing costs (inf if no saving).

    Arithmetic only: ignores term reset, equity path and taxes.
    """
    _check(closing_costs >= 0, "closing_costs must be >= 0")
    saving = monthly_pi(loan, old_rate, term_years) - monthly_pi(
        loan, new_rate, term_years
    )
    if saving <= 0:
        return float("inf")
    return closing_costs / saving


@dataclass(frozen=True)
class OlsResult:
    terms: list[str]
    coefficients: list[float]
    std_errors: list[float]
    r_squared: float
    n: int


def ols(y: np.ndarray, x: np.ndarray, terms: list[str]) -> OlsResult:
    """OLS with classical SEs via numpy lstsq (x includes intercept)."""
    y = np.asarray(y, dtype=float)
    x = np.asarray(x, dtype=float)
    _check(x.ndim == 2 and x.shape[0] == y.shape[0], "shape mismatch")
    _check(x.shape[1] == len(terms), "terms must match columns")
    beta, *_ = np.linalg.lstsq(x, y, rcond=None)
    resid = y - x @ beta
    dof = max(len(y) - x.shape[1], 1)
    sigma2 = float(resid @ resid) / dof
    cov = sigma2 * np.linalg.pinv(x.T @ x)
    se = np.sqrt(np.maximum(np.diag(cov), 0.0))
    ss_tot = float(((y - y.mean()) ** 2).sum())
    r2 = 1.0 - float(resid @ resid) / ss_tot if ss_tot > 0 else 0.0
    return OlsResult(
        terms=terms,
        coefficients=[float(b) for b in beta],
        std_errors=[float(s) for s in se],
        r_squared=r2,
        n=len(y),
    )
