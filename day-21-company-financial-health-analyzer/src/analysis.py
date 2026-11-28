"""Day 21 — pure ratio / classification functions.

No I/O in this module. Every ratio returns ``None`` (never 0) when an
input is missing, so a missing XBRL tag is shown as n/a, not as a
zero-valued ratio. Definitions are frozen in ``research_brief.md`` §3;
this module implements them and nothing else.
"""

from __future__ import annotations

# Altman Z-prime (book-equity variant, Altman 1983) classification bands.
ZPRIME_SAFE = 2.90
ZPRIME_DISTRESS = 1.23


def _div(numerator: float | None, denominator: float | None) -> float | None:
    """Safe division: ``None`` if either input is missing or the denominator is 0."""
    if numerator is None or denominator is None or denominator == 0:
        return None
    return numerator / denominator


def revenue_growth(revenue: float | None, revenue_prev: float | None) -> float | None:
    """Year-over-year revenue growth, fiscal year over fiscal year."""
    ratio = _div(revenue, revenue_prev)
    if ratio is None:
        return None
    return ratio - 1.0


def gross_margin(gross_profit: float | None, revenue: float | None) -> float | None:
    """Gross profit / revenue."""
    return _div(gross_profit, revenue)


def operating_margin(
    operating_income: float | None, revenue: float | None
) -> float | None:
    """Operating income / revenue."""
    return _div(operating_income, revenue)


def net_margin(net_income: float | None, revenue: float | None) -> float | None:
    """Net income / revenue."""
    return _div(net_income, revenue)


def roe(net_income: float | None, equity: float | None) -> float | None:
    """Return on equity (year-end equity)."""
    return _div(net_income, equity)


def roa(net_income: float | None, assets: float | None) -> float | None:
    """Return on assets (year-end assets)."""
    return _div(net_income, assets)


def current_ratio(
    current_assets: float | None, current_liabilities: float | None
) -> float | None:
    """Current assets / current liabilities."""
    return _div(current_assets, current_liabilities)


def quick_ratio(
    current_assets: float | None,
    inventory: float | None,
    current_liabilities: float | None,
) -> float | None:
    """(Current assets - inventory) / current liabilities.

    When inventory is missing (Walmart: no ``InventoryNet`` tag), the
    quick ratio falls back to the current ratio — the caller flags this
    in the output so it is never mistaken for a measured quick ratio.
    """
    if current_assets is None or current_liabilities is None:
        return None
    if inventory is None:
        return _div(current_assets, current_liabilities)
    return _div(current_assets - inventory, current_liabilities)


def debt_to_equity(long_term_debt: float | None, equity: float | None) -> float | None:
    """Long-term debt / stockholders' equity."""
    return _div(long_term_debt, equity)


def total_leverage(liabilities: float | None, assets: float | None) -> float | None:
    """Total liabilities / total assets."""
    return _div(liabilities, assets)


def interest_coverage(
    operating_income: float | None, interest_expense: float | None
) -> float | None:
    """Operating income / interest expense."""
    return _div(operating_income, interest_expense)


def ocf_margin(
    operating_cash_flow: float | None, revenue: float | None
) -> float | None:
    """Operating cash flow / revenue."""
    return _div(operating_cash_flow, revenue)


def free_cash_flow(
    operating_cash_flow: float | None, capex: float | None
) -> float | None:
    """Operating cash flow minus capital expenditure."""
    if operating_cash_flow is None or capex is None:
        return None
    return operating_cash_flow - capex


def altman_zprime(
    working_capital: float | None,
    retained_earnings: float | None,
    ebit: float | None,
    equity: float | None,
    liabilities: float | None,
    revenue: float | None,
    assets: float | None,
) -> float | None:
    """Altman Z-prime (book-equity variant, Altman 1983).

    Z' = 0.717*(WC/TA) + 0.847*(RE/TA) + 3.107*(EBIT/TA)
         + 0.420*(Equity/TL) + 0.998*(Revenue/TA)

    All inputs are reported 10-K figures; book equity is used (not
    market value) because market capitalisation is not in EDGAR filings.
    Returns ``None`` when any input is missing or assets/liabilities
    are zero.
    """
    if (
        working_capital is None
        or retained_earnings is None
        or ebit is None
        or equity is None
        or liabilities is None
        or revenue is None
        or assets is None
        or assets == 0
        or liabilities == 0
    ):
        return None
    x1 = working_capital / assets
    x2 = retained_earnings / assets
    x3 = ebit / assets
    x4 = equity / liabilities
    x5 = revenue / assets
    return 0.717 * x1 + 0.847 * x2 + 3.107 * x3 + 0.420 * x4 + 0.998 * x5


def zprime_band(zprime: float | None) -> str:
    """Z-prime band label: Safe / Grey zone / Distress zone / not available.

    The missing label is the words "not available", not "n/a": pandas
    reads the bare string "n/a" back from CSV as NaN, which would show
    as "nan" in the dashboard.
    """
    if zprime is None:
        return "not available"
    if zprime > ZPRIME_SAFE:
        return "Safe"
    if zprime < ZPRIME_DISTRESS:
        return "Distress zone"
    return "Grey zone"


def health_label(
    band: str,
    current_ratio_value: float | None,
    debt_to_equity_value: float | None,
) -> str:
    """One-line plain-language health label, derived ONLY from the Z-prime
    band and the liquidity/leverage ratios (brief §3).

    - Safe band + current ratio >= 1 + debt/equity < 1 -> "Strong".
    - Distress zone -> "Strained".
    - Anything else -> "Watch".
    """
    if band == "Safe":
        if (
            current_ratio_value is not None
            and current_ratio_value >= 1.0
            and debt_to_equity_value is not None
            and debt_to_equity_value < 1.0
        ):
            return "Strong"
        return "Watch"
    if band == "Distress zone":
        return "Strained"
    if band == "not available":
        return "not available"
    return "Watch"


def cagr(start: float | None, end: float | None, periods: int) -> float | None:
    """Compound annual growth rate over ``periods`` years."""
    if start is None or end is None or start <= 0 or end <= 0 or periods <= 0:
        return None
    return float((end / start) ** (1.0 / periods)) - 1.0
