"""Day 21 — tests for the pure ratio / classification functions.

Hand-computed expectations use the textbook definitions in
``research_brief.md`` §3; the numbers below were worked out by hand
from the inputs, not copied from the pipeline output.
"""

from __future__ import annotations

import pytest

from src.analysis import (
    altman_zprime,
    cagr,
    current_ratio,
    debt_to_equity,
    free_cash_flow,
    gross_margin,
    health_label,
    interest_coverage,
    net_margin,
    ocf_margin,
    operating_margin,
    quick_ratio,
    revenue_growth,
    roa,
    roe,
    total_leverage,
    zprime_band,
)


def test_revenue_growth() -> None:
    assert revenue_growth(110.0, 100.0) == pytest.approx(0.10)
    assert revenue_growth(90.0, 100.0) == pytest.approx(-0.10)
    assert revenue_growth(100.0, None) is None
    assert revenue_growth(100.0, 0.0) is None
    assert revenue_growth(None, 100.0) is None


def test_margins() -> None:
    assert gross_margin(40.0, 100.0) == pytest.approx(0.40)
    assert operating_margin(25.0, 100.0) == pytest.approx(0.25)
    assert net_margin(20.0, 100.0) == pytest.approx(0.20)
    assert gross_margin(None, 100.0) is None
    assert net_margin(20.0, 0.0) is None


def test_returns() -> None:
    assert roe(20.0, 100.0) == pytest.approx(0.20)
    assert roa(20.0, 200.0) == pytest.approx(0.10)
    assert roe(20.0, None) is None
    assert roa(None, 200.0) is None


def test_liquidity() -> None:
    assert current_ratio(150.0, 100.0) == pytest.approx(1.5)
    assert quick_ratio(150.0, 50.0, 100.0) == pytest.approx(1.0)
    # Missing inventory falls back to the current ratio (Walmart case).
    assert quick_ratio(150.0, None, 100.0) == pytest.approx(1.5)
    assert quick_ratio(None, 50.0, 100.0) is None
    assert current_ratio(150.0, 0.0) is None


def test_leverage() -> None:
    assert debt_to_equity(50.0, 100.0) == pytest.approx(0.5)
    assert total_leverage(150.0, 200.0) == pytest.approx(0.75)
    assert interest_coverage(30.0, 3.0) == pytest.approx(10.0)
    assert interest_coverage(30.0, None) is None
    assert debt_to_equity(50.0, 0.0) is None


def test_cash_flow() -> None:
    assert ocf_margin(30.0, 100.0) == pytest.approx(0.30)
    assert free_cash_flow(30.0, 10.0) == pytest.approx(20.0)
    assert free_cash_flow(30.0, None) is None
    assert free_cash_flow(None, 10.0) is None


def test_altman_zprime_formula() -> None:
    # Hand-computed: WC=100, RE=200, EBIT=150, Eq=300, TL=400, Rev=500, TA=1000
    # x1=0.1, x2=0.2, x3=0.15, x4=0.75, x5=0.5
    # 0.717*0.1 + 0.847*0.2 + 3.107*0.15 + 0.420*0.75 + 0.998*0.5
    # = 0.0717 + 0.1694 + 0.46605 + 0.315 + 0.499 = 1.52115
    value = altman_zprime(100.0, 200.0, 150.0, 300.0, 400.0, 500.0, 1000.0)
    assert value == pytest.approx(1.52115, abs=1e-9)
    assert altman_zprime(None, 200.0, 150.0, 300.0, 400.0, 500.0, 1000.0) is None
    assert altman_zprime(100.0, 200.0, 150.0, 300.0, 400.0, 500.0, 0.0) is None
    assert altman_zprime(100.0, 200.0, 150.0, 300.0, 0.0, 500.0, 1000.0) is None


def test_zprime_bands() -> None:
    assert zprime_band(5.26) == "Safe"
    assert zprime_band(2.90) == "Grey zone"  # boundary: above 2.90 is Safe
    assert zprime_band(2.91) == "Safe"
    assert zprime_band(1.23) == "Grey zone"  # boundary: below 1.23 is Distress
    assert zprime_band(1.22) == "Distress zone"
    assert zprime_band(None) == "not available"


def test_health_label() -> None:
    assert health_label("Safe", 3.91, 0.05) == "Strong"
    assert health_label("Safe", 0.79, 0.35) == "Watch"  # Safe band, weak liquidity
    assert health_label("Safe", 1.5, 1.2) == "Watch"  # Safe band, high leverage
    assert health_label("Grey zone", 1.02, 0.61) == "Watch"
    assert health_label("Distress zone", 0.8, 2.0) == "Strained"
    assert health_label("not available", 1.03, 0.48) == "not available"


def test_cagr() -> None:
    # 100 -> 200 over 7 years: 2**(1/7) - 1 = 0.104089...
    assert cagr(100.0, 200.0, 7) == pytest.approx(0.104089, abs=1e-6)
    assert cagr(100.0, 100.0, 7) == pytest.approx(0.0)
    assert cagr(None, 200.0, 7) is None
    assert cagr(0.0, 200.0, 7) is None
    assert cagr(100.0, 200.0, 0) is None


def test_apple_fy2026_net_margin_from_facts() -> None:
    # Cross-check against the committed panel (not a recomputation from
    # the pipeline): AAPL FY2026 net income 132,175 / revenue 478,834.
    assert net_margin(132175000000.0, 478834000000.0) == pytest.approx(
        0.276035, abs=1e-6
    )
