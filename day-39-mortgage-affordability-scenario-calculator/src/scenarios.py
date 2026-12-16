"""Day 39 scenario builders: state table, grids, stress, regression.

All builders take explicit assumption parameters and return tidy
DataFrames; the pipeline persists them. Reference home = unweighted
median of the 51 state prices/incomes (labelled wherever used).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

try:
    from src import mortgage
except ImportError:  # pragma: no cover - direct script execution
    import mortgage  # type: ignore[no-redef]

BASE_DOWN_PCT = 0.20
BASE_TERM_YEARS = 30


def state_scenarios(
    states: pd.DataFrame,
    rate_30yr: float,
    down_pct: float = BASE_DOWN_PCT,
    tax_rate: float = mortgage.DEFAULT_TAX_RATE,
    insurance_rate: float = mortgage.DEFAULT_INSURANCE_RATE,
    income_scale: float = 1.0,
) -> pd.DataFrame:
    """Per-state PITI/DTI at typical price vs median income."""
    rows: list[dict[str, object]] = []
    for rec in states.itertuples(index=False):
        price = float(rec.zhvi_dec_2025_usd)
        income = float(rec.acs_median_hh_income_2025_usd) * income_scale
        b = mortgage.piti_breakdown(
            price, down_pct, rate_30yr, BASE_TERM_YEARS, tax_rate, insurance_rate
        )
        needed = mortgage.income_needed(b.total)
        rows.append(
            {
                "state": rec.state,
                "state_abbr": rec.state_abbr,
                "typical_price_usd": round(price, 2),
                "median_income_usd": round(income, 2),
                "down_payment_usd": round(b.down_payment, 2),
                "loan_usd": round(b.loan, 2),
                "rate_pct": round(rate_30yr * 100, 4),
                "pi_monthly_usd": round(b.principal_interest, 2),
                "tax_monthly_usd": round(b.tax, 2),
                "insurance_monthly_usd": round(b.insurance, 2),
                "pmi_monthly_usd": round(b.pmi, 2),
                "piti_monthly_usd": round(b.total, 2),
                "front_dti_pct": round(mortgage.front_dti(b.total, income) * 100, 4),
                "income_needed_28pct_usd": round(needed, 2),
                "affordability_gap_usd": round(needed - income, 2),
                "clears_28pct": bool(mortgage.front_dti(b.total, income) <= 0.28),
                "total_interest_usd": round(
                    mortgage.total_interest(b.loan, rate_30yr, BASE_TERM_YEARS), 2
                ),
            }
        )
    frame = pd.DataFrame(rows).sort_values("front_dti_pct").reset_index(drop=True)
    frame.insert(0, "rank_most_affordable", range(1, len(frame) + 1))
    return frame


def reference_home(states: pd.DataFrame) -> tuple[float, float]:
    """Unweighted median state price and income (labelled reference)."""
    return (
        float(states["zhvi_dec_2025_usd"].median()),
        float(states["acs_median_hh_income_2025_usd"].median()),
    )


def sensitivity_grid(
    price: float,
    income: float,
    base_rate: float,
    rate_offsets_pp: tuple[float, ...] = (
        -2.0,
        -1.5,
        -1.0,
        -0.5,
        0.0,
        0.5,
        1.0,
        1.5,
        2.0,
    ),
    down_pcts: tuple[float, ...] = (0.0, 0.03, 0.05, 0.10, 0.20, 0.30),
) -> pd.DataFrame:
    """Rate x down-payment PITI grid for the reference home."""
    rows: list[dict[str, object]] = []
    for offset in rate_offsets_pp:
        rate = base_rate + offset / 100.0
        for down in down_pcts:
            b = mortgage.piti_breakdown(price, down, rate, BASE_TERM_YEARS)
            rows.append(
                {
                    "rate_pct": round(rate * 100, 4),
                    "rate_offset_pp": offset,
                    "down_pct": down,
                    "loan_usd": round(b.loan, 2),
                    "pi_monthly_usd": round(b.principal_interest, 2),
                    "pmi_monthly_usd": round(b.pmi, 2),
                    "piti_monthly_usd": round(b.total, 2),
                    "front_dti_pct": round(
                        mortgage.front_dti(b.total, income) * 100, 4
                    ),
                    "total_interest_usd": round(
                        mortgage.total_interest(b.loan, rate, BASE_TERM_YEARS), 2
                    ),
                }
            )
    return pd.DataFrame(rows)


def tornado(price: float, income: float, base_rate: float) -> pd.DataFrame:
    """One-at-a-time PITI sensitivity around the reference base case."""
    base = mortgage.piti_breakdown(price, BASE_DOWN_PCT, base_rate, BASE_TERM_YEARS)
    variants: list[tuple[str, float, float]] = [
        (
            "Rate -/+1pp",
            mortgage.piti_breakdown(price, 0.20, base_rate - 0.01).total,
            mortgage.piti_breakdown(price, 0.20, base_rate + 0.01).total,
        ),
        (
            "Rate high (helper)",
            base.total,
            mortgage.piti_breakdown(price, 0.20, base_rate + 0.01).total,
        ),
        (
            "Down 10% vs 30%",
            mortgage.piti_breakdown(price, 0.30, base_rate).total,
            mortgage.piti_breakdown(price, 0.10, base_rate).total,
        ),
        (
            "Price -/+10%",
            mortgage.piti_breakdown(price * 0.9, 0.20, base_rate).total,
            mortgage.piti_breakdown(price * 1.1, 0.20, base_rate).total,
        ),
        (
            "Tax rate -/+0.5pp",
            mortgage.piti_breakdown(
                price, 0.20, base_rate, tax_rate=mortgage.DEFAULT_TAX_RATE - 0.005
            ).total,
            mortgage.piti_breakdown(
                price, 0.20, base_rate, tax_rate=mortgage.DEFAULT_TAX_RATE + 0.005
            ).total,
        ),
        (
            "Insurance -/+50%",
            mortgage.piti_breakdown(
                price,
                0.20,
                base_rate,
                insurance_rate=mortgage.DEFAULT_INSURANCE_RATE * 0.5,
            ).total,
            mortgage.piti_breakdown(
                price,
                0.20,
                base_rate,
                insurance_rate=mortgage.DEFAULT_INSURANCE_RATE * 1.5,
            ).total,
        ),
        (
            "Term 15yr vs 30yr",
            mortgage.piti_breakdown(price, 0.20, base_rate, 30).total,
            mortgage.piti_breakdown(price, 0.20, base_rate, 15).total,
        ),
        (
            "HOA 0 vs 300 dollars/mo",
            base.total,
            mortgage.piti_breakdown(price, 0.20, base_rate, hoa_monthly=300.0).total,
        ),
    ]
    # First row is the symmetric rate bar; drop the duplicate helper row.
    variants = [variants[0]] + variants[2:]
    rows = [
        {
            "assumption": name,
            "piti_low_usd": round(low, 2),
            "piti_high_usd": round(high, 2),
            "base_piti_usd": round(base.total, 2),
            "swing_usd": round(high - low, 2),
            "swing_pct_of_base": round((high - low) / base.total * 100, 4),
        }
        for name, low, high in variants
    ]
    frame = pd.DataFrame(rows).sort_values("swing_usd", ascending=False)
    return frame.reset_index(drop=True)


def stress_scenarios(
    states: pd.DataFrame, price: float, income: float, base_rate: float
) -> pd.DataFrame:
    """Stress cases on the reference home + states clearing 28%."""
    cases: list[tuple[str, dict[str, float]]] = [
        ("Base", {}),
        ("Rate +1pp", {"rate": base_rate + 0.01}),
        ("Rate +2pp", {"rate": base_rate + 0.02}),
        ("Rate -/+1pp", {"rate": base_rate - 0.01}),
        ("Tax +20%", {"tax_rate": mortgage.DEFAULT_TAX_RATE * 1.2}),
        ("Insurance +20%", {"insurance_rate": mortgage.DEFAULT_INSURANCE_RATE * 1.2}),
        ("Income -10%", {"income_scale": 0.9}),
        (
            "Combined: rate +2pp, tax/ins +20%, income -10%",
            {
                "rate": base_rate + 0.02,
                "tax_rate": mortgage.DEFAULT_TAX_RATE * 1.2,
                "insurance_rate": mortgage.DEFAULT_INSURANCE_RATE * 1.2,
                "income_scale": 0.9,
            },
        ),
    ]
    rows: list[dict[str, object]] = []
    for name, kw in cases:
        rate = kw.get("rate", base_rate)
        tax = kw.get("tax_rate", mortgage.DEFAULT_TAX_RATE)
        ins = kw.get("insurance_rate", mortgage.DEFAULT_INSURANCE_RATE)
        scale = kw.get("income_scale", 1.0)
        b = mortgage.piti_breakdown(
            price, BASE_DOWN_PCT, rate, BASE_TERM_YEARS, tax, ins
        )
        table = state_scenarios(states, rate, BASE_DOWN_PCT, tax, ins, scale)
        rows.append(
            {
                "scenario": name,
                "rate_pct": round(rate * 100, 4),
                "reference_piti_usd": round(b.total, 2),
                "reference_front_dti_pct": round(
                    mortgage.front_dti(b.total, income * scale) * 100, 4
                ),
                "states_clearing_28pct": int(table["clears_28pct"].sum()),
                "median_state_front_dti_pct": round(
                    float(table["front_dti_pct"].median()), 4
                ),
            }
        )
    return pd.DataFrame(rows)


def amortisation_reference(
    price: float, base_rate: float, extra: float = 200.0
) -> pd.DataFrame:
    """Yearly balance/interest path, base vs extra-principal."""
    loan = price * (1 - BASE_DOWN_PCT)
    base = mortgage.amortisation_schedule(loan, base_rate, BASE_TERM_YEARS)
    fast = mortgage.amortisation_schedule(loan, base_rate, BASE_TERM_YEARS, extra)
    rows: list[dict[str, object]] = []
    for year in range(BASE_TERM_YEARS + 1):

        def at(schedule: list[mortgage.ScheduleRow], y: int) -> tuple[float, float]:
            if y == 0:
                return loan, 0.0
            idx = min(y * 12, len(schedule)) - 1
            return schedule[idx].balance, schedule[idx].cumulative_interest

        bal, cum = at(base, year)
        bal_f, cum_f = at(fast, year)
        rows.append(
            {
                "year": year,
                "balance_base_usd": round(bal, 2),
                "cum_interest_base_usd": round(cum, 2),
                "balance_extra200_usd": round(bal_f, 2),
                "cum_interest_extra200_usd": round(cum_f, 2),
            }
        )
    return pd.DataFrame(rows)


def elasticity_regression(
    states_table: pd.DataFrame, grid: pd.DataFrame
) -> pd.DataFrame:
    """Log-log OLS elasticities (mechanical, not causal)."""
    rows: list[dict[str, object]] = []
    log_price = np.log(states_table["typical_price_usd"].to_numpy())
    log_piti = np.log(states_table["piti_monthly_usd"].to_numpy())
    x1 = np.column_stack([np.ones(len(log_price)), log_price])
    r1 = mortgage.ols(log_piti, x1, ["intercept", "log_price"])
    for term, coef, se in zip(r1.terms, r1.coefficients, r1.std_errors):
        rows.append(
            {
                "model": "log PITI ~ log price (51 states)",
                "term": term,
                "coefficient": round(coef, 6),
                "std_error": round(se, 6),
                "r_squared": round(r1.r_squared, 6),
                "n": r1.n,
            }
        )
    sub = grid[grid["down_pct"] == BASE_DOWN_PCT]
    log_rate = np.log(sub["rate_pct"].to_numpy())
    log_pi = np.log(sub["pi_monthly_usd"].to_numpy())
    x2 = np.column_stack([np.ones(len(log_rate)), log_rate])
    r2 = mortgage.ols(log_pi, x2, ["intercept", "log_rate_pct"])
    for term, coef, se in zip(r2.terms, r2.coefficients, r2.std_errors):
        rows.append(
            {
                "model": "log P&I ~ log rate (grid, 20% down)",
                "term": term,
                "coefficient": round(coef, 6),
                "std_error": round(se, 6),
                "r_squared": round(r2.r_squared, 6),
                "n": r2.n,
            }
        )
    # Multivariate grid: log PITI ~ log rate + down_pct (+PMI step visible).
    log_piti_g = np.log(grid["piti_monthly_usd"].to_numpy())
    x3 = np.column_stack(
        [
            np.ones(len(grid)),
            np.log(grid["rate_pct"].to_numpy()),
            grid["down_pct"].to_numpy(),
        ]
    )
    r3 = mortgage.ols(log_piti_g, x3, ["intercept", "log_rate_pct", "down_pct"])
    for term, coef, se in zip(r3.terms, r3.coefficients, r3.std_errors):
        rows.append(
            {
                "model": "log PITI ~ log rate + down (full grid)",
                "term": term,
                "coefficient": round(coef, 6),
                "std_error": round(se, 6),
                "r_squared": round(r3.r_squared, 6),
                "n": r3.n,
            }
        )
    return pd.DataFrame(rows)


def scenario_comparison(
    price: float, income: float, rate_30: float, rate_15: float
) -> pd.DataFrame:
    """Three named financing scenarios on the reference home."""
    specs = [
        ("A: 20% down, 30-yr PMMS", 0.20, rate_30, 30),
        ("B: 10% down + PMI, 30-yr PMMS", 0.10, rate_30, 30),
        ("C: 20% down, 15-yr PMMS", 0.20, rate_15, 15),
        ("D: 3% down + PMI, 30-yr PMMS", 0.03, rate_30, 30),
    ]
    rows: list[dict[str, object]] = []
    for name, down, rate, term in specs:
        b = mortgage.piti_breakdown(price, down, rate, term)
        rows.append(
            {
                "scenario": name,
                "down_pct": down,
                "rate_pct": round(rate * 100, 4),
                "term_years": term,
                "cash_down_usd": round(b.down_payment, 2),
                "loan_usd": round(b.loan, 2),
                "piti_monthly_usd": round(b.total, 2),
                "pmi_monthly_usd": round(b.pmi, 2),
                "front_dti_pct": round(mortgage.front_dti(b.total, income) * 100, 4),
                "total_interest_usd": round(
                    mortgage.total_interest(b.loan, rate, term), 2
                ),
                "lifetime_piti_usd": round(b.total * term * 12, 2),
            }
        )
    return pd.DataFrame(rows)


def max_price_by_income(base_rate: float) -> pd.DataFrame:
    """Solver ceiling by income at 28% front DTI, 20% down."""
    rows: list[dict[str, object]] = []
    for income in range(50_000, 200_001, 25_000):
        price = mortgage.max_affordable_price(
            float(income), BASE_DOWN_PCT, base_rate, BASE_TERM_YEARS
        )
        b = mortgage.piti_breakdown(price, BASE_DOWN_PCT, base_rate, BASE_TERM_YEARS)
        rows.append(
            {
                "annual_income_usd": income,
                "max_price_28pct_usd": round(price, 2),
                "cash_down_20pct_usd": round(b.down_payment, 2),
                "piti_at_max_usd": round(b.total, 2),
                "front_dti_pct": round(mortgage.front_dti(b.total, income) * 100, 4),
                "price_to_income": round(price / income, 4),
            }
        )
    return pd.DataFrame(rows)


def rate_history_summary(rates: pd.DataFrame) -> pd.DataFrame:
    """Latest/52-week PMMS summary from the weekly slim extract."""
    rows: list[dict[str, object]] = []
    for col, label in [
        ("rate_30yr_pct", "30-yr fixed PMMS"),
        ("rate_15yr_pct", "15-yr fixed PMMS"),
    ]:
        series = rates[col].astype(float)
        last52 = series.tail(52)
        rows.append(
            {
                "series": label,
                "latest_date": str(rates["date"].iloc[-1]),
                "latest_pct": round(float(series.iloc[-1]), 4),
                "weeks": len(series),
                "window_start": str(rates["date"].iloc[0]),
                "mean_52w_pct": round(float(last52.mean()), 4),
                "min_52w_pct": round(float(last52.min()), 4),
                "max_52w_pct": round(float(last52.max()), 4),
                "change_52w_pp": round(float(series.iloc[-1] - series.iloc[-52]), 4),
                "window_min_pct": round(float(series.min()), 4),
                "window_max_pct": round(float(series.max()), 4),
            }
        )
    return pd.DataFrame(rows)


def assumptions_table(rate_30: float, rate_15: float, rate_date: str) -> pd.DataFrame:
    """Assumption register: every non-data number, labelled."""
    return pd.DataFrame(
        [
            ["rate_30yr_pct", rate_30 * 100, f"Freddie Mac PMMS via FRED, {rate_date}"],
            ["rate_15yr_pct", rate_15 * 100, f"Freddie Mac PMMS via FRED, {rate_date}"],
            ["base_down_pct", BASE_DOWN_PCT * 100, "scenario assumption"],
            ["base_term_years", BASE_TERM_YEARS, "scenario assumption"],
            [
                "property_tax_rate_pct_of_price",
                mortgage.DEFAULT_TAX_RATE * 100,
                "labelled assumption, not a state rate",
            ],
            [
                "insurance_rate_pct_of_price",
                mortgage.DEFAULT_INSURANCE_RATE * 100,
                "labelled assumption, not a quote",
            ],
            ["hoa_monthly_usd", 0, "scenario assumption"],
            [
                "pmi_rate_pct_of_loan_below_20pct_down",
                mortgage.DEFAULT_PMI_RATE * 100,
                "flat labelled assumption",
            ],
            [
                "front_dti_benchmark_pct",
                mortgage.FRONT_DTI_BENCHMARK * 100,
                "classic guidepost, lenders vary",
            ],
            [
                "back_dti_benchmark_pct",
                mortgage.BACK_DTI_BENCHMARK * 100,
                "classic guidepost, lenders vary",
            ],
        ],
        columns=["assumption", "value", "basis"],
    )
