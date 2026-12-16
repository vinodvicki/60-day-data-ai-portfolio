"""Day 39 Streamlit app: interactive mortgage scenario calculator.

Scenario arithmetic only — not lending advice, a quote, or an
eligibility judgement. Tax/insurance/PMI defaults are labelled
assumptions (research_brief.md §1.3); rates anchor on Freddie Mac
PMMS via FRED, state prices on Zillow ZHVI, incomes on Census ACS.
Run: streamlit run src/app.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src import mortgage, scenarios

st.set_page_config(page_title="Day 39 — Mortgage Scenario Calculator", layout="wide")


@st.cache_data
def load() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    states = pd.read_csv(ROOT / "data" / "raw" / "state_inputs_2025.csv")
    rates = pd.read_csv(ROOT / "data" / "raw" / "fred_mortgage_rates_weekly.csv")
    table = pd.read_csv(ROOT / "data" / "processed" / "state_scenarios.csv")
    return states, rates, table


states, rates, state_table = load()
rate_30 = float(rates["rate_30yr_pct"].iloc[-1]) / 100.0
rate_15 = float(rates["rate_15yr_pct"].iloc[-1]) / 100.0
rate_date = str(rates["date"].iloc[-1])
ref_price, ref_income = scenarios.reference_home(states)

st.title("Mortgage Affordability Scenario Calculator")
st.caption(
    f"Day 39 · PMMS anchor {rate_30:.2%} 30-yr / {rate_15:.2%} 15-yr "
    f"({rate_date}, Freddie Mac via FRED) · ZHVI Dec-2025 typical prices · "
    "ACS 2025 median incomes · Scenario arithmetic only — not lending advice."
)

with st.sidebar:
    st.header("Your scenario")
    state_name = st.selectbox(
        "Start from a state typical home (optional)",
        ["Reference (median state)"] + sorted(states["state"].tolist()),
    )
    if state_name == "Reference (median state)":
        default_price, default_income = ref_price, ref_income
    else:
        row = states[states["state"] == state_name].iloc[0]
        default_price = float(row["zhvi_dec_2025_usd"])
        default_income = float(row["acs_median_hh_income_2025_usd"])
    price = st.slider(
        "Home price ($)",
        50_000,
        1_500_000,
        int(round(default_price / 1000) * 1000),
        5_000,
    )
    down_pct = st.slider("Down payment (%)", 0, 50, 20, 1) / 100.0
    rate = (
        st.slider("Interest rate (%)", 2.0, 12.0, round(rate_30 * 100, 2), 0.05) / 100.0
    )
    term = st.select_slider("Term (years)", [10, 15, 20, 30], value=30)
    tax_rate = (
        st.slider("Property tax (% of price/yr, assumption)", 0.0, 3.0, 1.10, 0.05)
        / 100.0
    )
    ins_rate = (
        st.slider("Insurance (% of price/yr, assumption)", 0.0, 1.5, 0.35, 0.05) / 100.0
    )
    hoa = st.slider("HOA ($/mo)", 0, 1_000, 0, 25)
    pmi_rate = (
        st.slider("PMI if <20% down (% of loan/yr, assumption)", 0.0, 1.5, 0.50, 0.05)
        / 100.0
    )
    income = st.slider(
        "Gross annual income ($)",
        20_000,
        400_000,
        int(round(default_income / 1000) * 1000),
        1_000,
    )
    debts = st.slider("Other monthly debts ($)", 0, 3_000, 0, 50)
    extra = st.slider("Extra principal ($/mo)", 0, 2_000, 0, 50)

b = mortgage.piti_breakdown(
    price, down_pct, rate, term, tax_rate, ins_rate, float(hoa), pmi_rate
)
front = mortgage.front_dti(b.total, float(income))
back = mortgage.back_dti(b.total, float(debts), float(income))
schedule = mortgage.amortisation_schedule(b.loan, rate, term, float(extra))
base_schedule = mortgage.amortisation_schedule(b.loan, rate, term)
interest_saved = (
    base_schedule[-1].cumulative_interest - schedule[-1].cumulative_interest
)

cols = st.columns(5)
cols[0].metric("Monthly PITI", f"${b.total:,.0f}")
cols[1].metric("Principal & interest", f"${b.principal_interest:,.0f}")
cols[2].metric(
    "Front DTI",
    f"{front:.1%}",
    delta="clears 28% guidepost" if front <= 0.28 else "above 28%",
    delta_color="normal" if front <= 0.28 else "inverse",
)
cols[3].metric("Back DTI", f"{back:.1%}")
cols[4].metric("Income needed at 28%", f"${mortgage.income_needed(b.total):,.0f}")

left, right = st.columns(2)
with left:
    st.subheader("Monthly breakdown")
    breakdown = pd.DataFrame(
        {
            "component": [
                "Principal & interest",
                "Property tax",
                "Insurance",
                "HOA",
                "PMI",
            ],
            "usd": [b.principal_interest, b.tax, b.insurance, b.hoa, b.pmi],
        }
    )
    st.plotly_chart(
        px.bar(
            breakdown,
            x="usd",
            y="component",
            orientation="h",
            labels={"usd": "$/month", "component": ""},
        ),
        width="stretch",
    )
    st.write(
        f"Loan ${b.loan:,.0f} after ${b.down_payment:,.0f} down · "
        f"lifetime interest ${schedule[-1].cumulative_interest:,.0f} · "
        f"payoff in {len(schedule) / 12:.1f} years"
        + (f" · extra principal saves ${interest_saved:,.0f} interest" if extra else "")
    )
    max_price = mortgage.max_affordable_price(
        float(income),
        down_pct,
        rate,
        term,
        0.28,
        tax_rate,
        ins_rate,
        float(hoa),
        pmi_rate,
    )
    st.metric(
        "Max price at 28% front DTI (same assumptions)",
        f"${max_price:,.0f}",
        delta=f"cash down ${max_price * down_pct:,.0f}",
    )
with right:
    st.subheader("DTI bands (guideposts, lenders vary)")
    gauge = go.Figure(
        go.Indicator(
            mode="gauge+number",
            value=front * 100,
            number={"suffix": "%"},
            gauge={
                "axis": {"range": [0, 60]},
                "bar": {"color": "#0f766e" if front <= 0.28 else "#b45309"},
                "steps": [
                    {"range": [0, 28], "color": "#ccfbf1"},
                    {"range": [28, 36], "color": "#fef3c7"},
                    {"range": [36, 60], "color": "#fee2e2"},
                ],
                "threshold": {"line": {"color": "black", "width": 3}, "value": 28},
            },
            title={"text": "Front DTI vs 28% guidepost"},
        )
    )
    st.plotly_chart(gauge, width="stretch")

st.subheader("Amortisation path")
sched_frame = pd.DataFrame(
    {
        "month": [r.month for r in schedule],
        "balance": [r.balance for r in schedule],
        "cumulative_interest": [r.cumulative_interest for r in schedule],
    }
)
st.plotly_chart(
    px.line(
        sched_frame.melt("month", var_name="series", value_name="usd"),
        x="month",
        y="usd",
        color="series",
        labels={"usd": "$", "month": "Month"},
    ),
    width="stretch",
)

st.subheader("Sensitivity: rate x down payment (your price/income)")
grid = scenarios.sensitivity_grid(float(price), float(income), rate)
pivot = grid.pivot(index="rate_pct", columns="down_pct", values="piti_monthly_usd")
st.dataframe(pivot.style.format("${:,.0f}"), width="stretch")
st.caption("PMI (flat labelled assumption) applies below 20% down.")

st.subheader("Save & compare scenarios (this session)")
if "saved" not in st.session_state:
    st.session_state["saved"] = []
if st.button("Save current scenario") and len(st.session_state["saved"]) < 3:
    st.session_state["saved"].append(
        {
            "price": price,
            "down_%": down_pct * 100,
            "rate_%": rate * 100,
            "term": term,
            "PITI": round(b.total, 2),
            "front_DTI_%": round(front * 100, 2),
            "lifetime_interest": round(schedule[-1].cumulative_interest, 2),
        }
    )
if st.session_state["saved"]:
    st.dataframe(pd.DataFrame(st.session_state["saved"]), width="stretch")
    if st.button("Clear saved scenarios"):
        st.session_state["saved"] = []

st.subheader("All 51 states at the PMMS anchor (20% down, labelled tax/insurance)")
st.dataframe(
    state_table[
        [
            "rank_most_affordable",
            "state",
            "typical_price_usd",
            "median_income_usd",
            "piti_monthly_usd",
            "front_dti_pct",
            "income_needed_28pct_usd",
            "affordability_gap_usd",
            "clears_28pct",
        ]
    ],
    width="stretch",
)
st.caption(
    "Sources: Freddie Mac PMMS via FRED; Zillow ZHVI; Census ACS 2025. "
    "Tax 1.10%, insurance 0.35% of price/yr and PMI 0.50% of loan/yr are "
    "labelled assumptions, not state rates or quotes. 28%/36% are classic "
    "guideposts; lenders vary. This calculator is not lending advice."
)
