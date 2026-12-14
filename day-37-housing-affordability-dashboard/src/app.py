"""Day 37 — Housing Affordability Dashboard (Streamlit).

Caveats above the first chart on every tab: ratios are screening
ratios, not mortgage affordability; ZHVI is a typical home value, not
a median sale price; state rent is ACS gross rent (sitting tenants)
while metro rent is ZORI market rent (asking/new lease) — different
concepts and geographies, never blended into one ranking.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

try:
    from src import tile_map
except ImportError:  # pragma: no cover - streamlit script execution
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from src import tile_map

CAVEAT: str = (
    "Screening ratios only — **not mortgage affordability** (no interest "
    "rate, down payment, taxes, insurance or HOA modelled) and no "
    "buy/rent advice. ZHVI is a typical home value, not a median sale "
    "price. State ratios use ACS gross rent and all-household median "
    "income (a rent-burden proxy, not renter burden; the 30% threshold "
    "does not apply). Metro price-to-rent uses ZORI market rent — a "
    "different geography and rent concept. Nominal dollars throughout."
)
ATTRIBUTION: str = (
    "Source: Zillow Research (ZHVI/ZORI); U.S. Census Bureau ACS 1-year "
    "2021-2025; Source: FHFA House Price Index; not endorsed/certified "
    "by FHFA."
)


def project_root() -> Path:
    """Day folder root from this file's location."""
    return Path(__file__).resolve().parents[1]


@st.cache_data
def load_csv(name: str) -> pd.DataFrame:
    """Load one processed CSV (offline; no network in the dashboard)."""
    return pd.read_csv(project_root() / "data" / "processed" / name)


def caveat_banner() -> None:
    """Caveats above the first chart on every tab (plan §6)."""
    st.warning(CAVEAT)


def overview_tab(panel: pd.DataFrame, metro_latest: pd.DataFrame) -> None:
    """KPI tiles + tile-grid affordability map."""
    caveat_banner()
    latest = panel[panel["year"] == 2025]
    highest = latest.loc[latest["price_to_income"].idxmax()]
    lowest = latest.loc[latest["price_to_income"].idxmin()]
    us = metro_latest[metro_latest["metro"] == "United States"].iloc[0]
    cols = st.columns(4)
    cols[0].metric(
        "Median state price-to-income, 2025",
        f"{latest['price_to_income'].median():.2f} years",
    )
    cols[1].metric(
        "Median state rent-to-income, 2025",
        f"{latest['rent_to_income_pct'].median():.1f}%",
    )
    cols[2].metric(
        "Highest / lowest price-to-income",
        f"{highest['state_abbr']} {highest['price_to_income']:.1f} / "
        f"{lowest['state_abbr']} {lowest['price_to_income']:.1f}",
    )
    cols[3].metric(
        "U.S. metro price-to-rent, 2026-10",
        f"{us['price_to_rent']:.1f}",
    )
    st.caption(
        "Median state = median across 51 states (not population-weighted, "
        "not a U.S. estimate). " + ATTRIBUTION
    )
    pti = dict(zip(latest["state_abbr"], latest["price_to_income"], strict=True))
    rti = dict(zip(latest["state_abbr"], latest["rent_to_income_pct"], strict=True))
    fig = tile_map.two_panel_figure(
        pti,
        rti,
        "Price-to-income, 2025 (years)",
        "Median-rent-to-median-income, 2025 (%)",
        left_format="{:.1f}",
        right_format="{:.0f}%",
        left_label="years of median HH income",
        right_label="% of median HH income",
    )
    st.pyplot(fig)


def states_tab(panel: pd.DataFrame) -> None:
    """Year selector, table with MOEs, scatter, ranking dumbbell."""
    caveat_banner()
    year = st.selectbox("Year", sorted(panel["year"].unique(), reverse=True))
    sub = panel[panel["year"] == year].sort_values(
        ["price_to_income", "state_abbr"],
        ascending=[False, True],
        kind="mergesort",
    )
    st.dataframe(sub, width="stretch", hide_index=True)
    scatter = px.scatter(
        sub,
        x="rent_to_income_pct",
        y="price_to_income",
        text="state_abbr",
        labels={
            "rent_to_income_pct": "Median-rent-to-median-income (% )",
            "price_to_income": "Price-to-income (years)",
        },
        title=f"Owning vs renting pressure by state, {year}",
    )
    scatter.update_traces(textposition="top center")
    st.plotly_chart(scatter, width="stretch")
    wide = panel.pivot(index="state_abbr", columns="year", values="price_to_income")
    dumbbell = pd.DataFrame({"2021": wide[2021], "2025": wide[2025]}).sort_values(
        ["2025", "state_abbr"], ascending=[True, True], kind="mergesort"
    )
    st.subheader("Price-to-income, 2021 vs 2025 (ranked by 2025)")
    connector_x: list[float | None] = []
    connector_y: list[str | None] = []
    for state_abbr, row in dumbbell.iterrows():
        connector_x.extend([float(row["2021"]), float(row["2025"]), None])
        connector_y.extend([str(state_abbr), str(state_abbr), None])
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=connector_x,
            y=connector_y,
            mode="lines",
            line={"color": "#a0aec0", "width": 1.4},
            hoverinfo="skip",
            showlegend=False,
        )
    )
    fig.add_trace(
        go.Scatter(
            x=dumbbell["2021"],
            y=dumbbell.index,
            mode="markers",
            name="2021",
            marker={"color": "#718096", "size": 8},
        )
    )
    fig.add_trace(
        go.Scatter(
            x=dumbbell["2025"],
            y=dumbbell.index,
            mode="markers",
            name="2025",
            marker={"color": "#c05621", "size": 9},
        )
    )
    fig.update_layout(
        height=1100,
        xaxis_title="Price-to-income (years of median HH income)",
        yaxis_title="State",
        yaxis={"dtick": 1, "automargin": True, "tickfont": {"size": 10}},
        legend={"orientation": "h"},
    )
    st.plotly_chart(fig, width="stretch")
    st.caption(
        "ACS income margins of error are in the table above; small gaps "
        "may be sampling noise."
    )


def trends_tab(
    national: pd.DataFrame, trend: pd.DataFrame, crosscheck: pd.DataFrame
) -> None:
    """Indexed trends, ZHVI state selector, FHFA cross-check."""
    caveat_banner()
    panel_years = national[national["year"].between(2021, 2025)]
    indexed = panel_years.melt(
        id_vars="year",
        value_vars=["zhvi_index_2021", "income_index_2021", "rent_index_2021"],
        var_name="series",
        value_name="index",
    )
    st.plotly_chart(
        px.line(
            indexed,
            x="year",
            y="index",
            color="series",
            markers=True,
            title="Median state, indexed 2021 = 100 (nominal)",
        ),
        width="stretch",
    )
    state = st.selectbox("State ZHVI trend", sorted(trend["state"].unique()))
    sub = trend[trend["state"] == state].sort_values("year", kind="mergesort")
    st.plotly_chart(
        px.line(
            sub,
            x="year",
            y="zhvi_annual_mean_usd",
            markers=True,
            title=f"{state}: annual-mean ZHVI (2026 partial year, Jan-Oct)",
        ),
        width="stretch",
    )
    st.caption(
        "2026 is a partial year (Jan-Oct) and is excluded from the ratio "
        "panel. FHFA below is a repeat-sales index: growth only."
    )
    primary = crosscheck[crosscheck["flavour"] == "purchase-only"]
    st.plotly_chart(
        px.scatter(
            primary,
            x="zhvi_growth_2021_2025_pct",
            y="fhfa_growth_2021_2025_pct",
            text="state_abbr",
            title="FHFA purchase-only (SA) vs ZHVI growth 2021-2025 (%)",
        ),
        width="stretch",
    )
    st.dataframe(crosscheck, width="stretch", hide_index=True)


def metros_tab(monthly: pd.DataFrame, latest: pd.DataFrame) -> None:
    """Metro price-to-rent lines, ranking table, metro selector."""
    caveat_banner()
    st.plotly_chart(
        px.line(
            monthly,
            x="month",
            y="price_to_rent",
            color="metro",
            title="Metro price-to-rent (ZHVI / 12 x ZORI), 2015-2026",
        ),
        width="stretch",
    )
    metro = st.selectbox("Metro", sorted(monthly["metro"].unique()))
    sub = monthly[monthly["metro"] == metro].sort_values("month", kind="mergesort")
    st.dataframe(sub.tail(12), width="stretch", hide_index=True)
    st.subheader("Latest month ranking (U.S. unranked)")
    st.dataframe(latest, width="stretch", hide_index=True)


def methods_tab() -> None:
    """Definitions and caveats in full (plan §3, §8.1)."""
    caveat_banner()
    st.markdown("""
### Definitions
- **Price-to-income** = annual-mean ZHVI / ACS median household income
  (years of median household income). ZHVI is a smoothed, seasonally
  adjusted typical home value (35th-65th percentile, all homes incl.
  unsold, model-estimated) — not a median sale price; history was
  re-based in Jan 2023 and revises monthly.
- **Median-rent-to-median-income** = 12 x ACS median gross rent / ACS
  median household income. Gross rent includes utilities paid by the
  renter and reflects sitting tenants. The denominator is all
  households, not renters: a burden proxy below true renter burden.
  The 30% cost-burden threshold applies to individual households and
  must not be applied to this ratio.
- **Price-to-rent (state)** = annual-mean ZHVI / (12 x ACS gross rent).
  **Price-to-rent (metro)** = ZHVI / (12 x ZORI), where ZORI is a
  typical market/asking rent. No state-level ZORI exists. The two
  series are never spliced, averaged or jointly ranked. High
  price-to-rent is a relative own-vs-rent signal, not "overvalued".

### Caveats
- Screening ratios only — not mortgage affordability; no buy/rent advice.
- State ratios mix metros and rural areas; DC is a city-state.
- ACS 2021-2025 are five separate 1-year surveys; changes mix real
  change with sampling error. Margins of error are shown in the States
  tab; small rank gaps may be noise. Puerto Rico is excluded to match
  ZHVI's 51 states.
- Nominal throughout: same-year ratios are inflation-free by
  construction; multi-year comparisons are nominal and labelled so.
- FHFA HPI is a repeat-sales index (growth only, arbitrary base);
  purchase-only (SA) is primary, all-transactions (NSA) is sensitivity.
  Divergence from ZHVI growth is expected and reported.
- Medians/typical values hide distribution; nothing here describes any
  individual household. Descriptive comparison only — no causal claim,
  no forecast.
- Vintage: Zillow through 2026-10, ACS 1-year 2021-2025, FHFA through
  2026Q3 (slim extract from 2000Q1); all revise.
""")
    st.caption(ATTRIBUTION)


def main() -> None:
    """Render the five-tab dashboard (plan §6)."""
    st.set_page_config(page_title="Day 37 — Housing Affordability", layout="wide")
    st.title("Housing Affordability Dashboard")
    st.caption(
        "Typical home values, rents and median household income across "
        "51 states (2021-2025 ratios; ZHVI trends 2000-2026) and the 25 "
        "largest metros (price-to-rent 2015-2026)."
    )
    panel = load_csv("state_affordability_annual.csv")
    national = load_csv("national_trend_indexed.csv")
    trend = load_csv("state_zhvi_trend_annual.csv")
    crosscheck = load_csv("fhfa_growth_crosscheck.csv")
    monthly = load_csv("metro_price_to_rent_monthly.csv")
    latest = load_csv("metro_price_to_rent_latest.csv")
    tabs = st.tabs(["Overview", "States", "Trends", "Metros", "Methods & caveats"])
    with tabs[0]:
        overview_tab(panel, latest)
    with tabs[1]:
        states_tab(panel)
    with tabs[2]:
        trends_tab(national, trend, crosscheck)
    with tabs[3]:
        metros_tab(monthly, latest)
    with tabs[4]:
        methods_tab()


if __name__ == "__main__":
    main()
