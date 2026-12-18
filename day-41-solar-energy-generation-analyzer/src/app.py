"""Day 41 Streamlit dashboard: solar generation vs weather, Germany.

Reads only the committed processed CSVs; no network and no recomputation
that could drift from the published numbers (the PR slider rescales
modelled yield arithmetically from committed radiation, nothing else).
Measured feed-in (SMARD, excludes self-consumption) and modelled city
yield (ERA5 x assumed PR) are labelled separately throughout.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
PROCESSED = ROOT / "data" / "processed"


@st.cache_data
def load(name: str) -> pd.DataFrame:
    return pd.read_csv(PROCESSED / name)


def main() -> None:
    st.set_page_config(page_title="Solar Energy Generation Analyzer", layout="wide")
    daily = load("daily_solar.csv")
    city_yield = load("city_daily_yield.csv")
    correlations = load("correlations.csv")
    coefficients = load("regression_coefficients.csv")
    metrics = load("holdout_metrics.csv")
    predictions = load("holdout_predictions.csv")
    daily["date"] = pd.to_datetime(daily["date"])
    city_yield["date"] = pd.to_datetime(city_yield["date"])
    predictions["date"] = pd.to_datetime(predictions["date"])

    st.title("Solar Energy Generation Analyzer — Germany")
    st.caption(
        f"Measured PV feed-in (SMARD filter 4068, Bundesnetzagentur | "
        f"SMARD.de, CC BY 4.0) vs modelled ERA5 weather/yield "
        f"(Open-Meteo, CC BY 4.0), {daily['date'].min().date()} to "
        f"{daily['date'].max().date()} (Europe/Berlin days)."
    )
    st.warning(
        "Caveats: feed-in excludes behind-the-meter self-consumption, so "
        "it understates total PV production. ERA5 weather is modelled "
        "reanalysis (GHI, not panel-plane). City yield assumes a "
        "performance ratio (PR slider below) — it is a weather-only "
        "comparison, not a site or production estimate. The capacity "
        "factor shown is a trailing-P99 proxy, not nameplate CF."
    )

    pooled_r = float(
        correlations[
            (correlations["scope"] == "pooled")
            & (correlations["variable"] == "radiation")
        ]["pearson_r"].iloc[0]
    )
    city_means = city_yield.groupby("city")["yield_kwh_per_kwp_day_pr080"].mean()
    best_city = str(city_means.idxmax())
    winner_row = metrics[metrics["is_winner"] == True].iloc[0]
    cols = st.columns(5)
    cols[0].metric("Mean daily feed-in", f"{daily['generation_gwh'].mean():.1f} GWh")
    cols[1].metric("Peak daily feed-in", f"{daily['generation_gwh'].max():.1f} GWh")
    cols[2].metric(
        f"Best city yield, {best_city} (kWh/kWp/day)",
        f"{city_means.max():.2f}",
        "modelled, PR 0.80",
    )
    cols[3].metric("Radiation correlation r", f"{pooled_r:.3f}", "pooled daily")
    cols[4].metric(
        "Holdout winner",
        str(winner_row["model"]),
        f"WAPE {float(winner_row['wape_pct']):.2f}%",
    )

    years = sorted(daily["date"].dt.year.unique())
    selected_years = st.multiselect("Years shown", years, default=years)
    cities = sorted(city_yield["city"].unique())
    selected_cities = st.multiselect("Cities (yield)", cities, default=cities)
    pr = st.slider(
        "Assumed performance ratio PR (modelled yield only)",
        0.70,
        0.90,
        0.80,
        0.01,
    )

    shown = daily[daily["date"].dt.year.isin(selected_years)].copy()
    shown = shown.sort_values("date").reset_index(drop=True)
    shown["rolling_28d"] = shown["generation_gwh"].rolling(28, center=True).mean()
    fig = go.Figure()
    fig.add_scatter(
        x=shown["date"],
        y=shown["generation_gwh"],
        mode="lines",
        name="Daily feed-in (GWh)",
        line={"width": 1},
    )
    fig.add_scatter(
        x=shown["date"],
        y=shown["rolling_28d"],
        mode="lines",
        name="28-day rolling mean",
        line={"width": 3},
    )
    fig.update_layout(
        title="Measured daily PV feed-in (excludes self-consumption)",
        xaxis_title="Date",
        yaxis_title="GWh/day",
        height=420,
    )
    st.plotly_chart(fig, width="stretch")

    yield_shown = city_yield[
        city_yield["city"].isin(selected_cities)
        & city_yield["date"].dt.year.isin(selected_years)
    ].copy()
    yield_shown["month"] = yield_shown["date"].dt.to_period("M").dt.to_timestamp()
    yield_shown["yield_at_pr"] = yield_shown["radiation_kwh_m2_day"] * pr
    monthly = yield_shown.groupby(["month", "city"])["yield_at_pr"].mean().reset_index()
    fig_yield = go.Figure()
    for city, group in monthly.groupby("city"):
        fig_yield.add_scatter(
            x=group["month"],
            y=group["yield_at_pr"],
            mode="lines+markers",
            name=str(city),
        )
    fig_yield.update_layout(
        title=f"Modelled monthly mean daily yield by city (PR {pr:.2f} assumed)",
        xaxis_title="Month",
        yaxis_title="kWh/kWp/day",
        height=420,
    )
    st.plotly_chart(fig_yield, width="stretch")

    fig_scatter = go.Figure()
    for year, group in shown.groupby(shown["date"].dt.year):
        fig_scatter.add_scatter(
            x=group["radiation_kwh_m2_day_5city_mean"],
            y=group["generation_gwh"],
            mode="markers",
            name=str(int(year)),
            marker={"size": 5, "opacity": 0.55},
        )
    fig_scatter.update_layout(
        title="Radiation vs generation by year (upward shift = fleet growth)",
        xaxis_title="5-city mean radiation (kWh/m2/day, ERA5 modelled)",
        yaxis_title="Measured feed-in (GWh/day)",
        height=420,
    )
    st.plotly_chart(fig_scatter, width="stretch")

    fig_holdout = go.Figure()
    fig_holdout.add_scatter(
        x=predictions["date"],
        y=predictions["actual_gwh"],
        mode="lines",
        name="Actual",
        line={"width": 3},
    )
    for column, label in (
        ("seasonal_naive_gwh", "Seasonal-naive (lag 364)"),
        ("radiation_ols_gwh", "Radiation-only OLS"),
        ("ridge_gwh", "Ridge (weather+trend+Fourier)"),
    ):
        fig_holdout.add_scatter(
            x=predictions["date"], y=predictions[column], mode="lines", name=label
        )
    fig_holdout.update_layout(
        title="Holdout (chronological last 20%): actual vs predicted",
        xaxis_title="Date",
        yaxis_title="GWh/day",
        height=420,
    )
    st.plotly_chart(fig_holdout, width="stretch")
    st.subheader("Holdout metrics (winner = lowest WAPE, pre-registered)")
    st.dataframe(metrics, width="stretch")

    left, right = st.columns(2)
    with left:
        st.subheader("Correlations with daily feed-in")
        st.dataframe(correlations, width="stretch")
    with right:
        st.subheader("Regression coefficients (train block)")
        st.dataframe(
            coefficients.rename(
                columns={
                    "coefficient_raw": "coef_raw",
                    "coefficient_standardised": "coef_std",
                }
            ).assign(
                feature=lambda frame: frame["feature"]
                .str.replace("_kwh_m2_day_5city_mean", "", regex=False)
                .str.replace("_pct_5city_mean", "_pct", regex=False)
                .str.replace("_mean_c_5city_mean", "_c", regex=False)
            ),
            width="stretch",
        )
    st.caption(
        "5-city weather mean is unweighted; the PV fleet is concentrated "
        "in the south/east, so it is a proxy, not fleet-weighted "
        "irradiance. Holdout test block is seasonally narrow, so its "
        "metrics are not annual-average skill."
    )


if __name__ == "__main__":
    main()
