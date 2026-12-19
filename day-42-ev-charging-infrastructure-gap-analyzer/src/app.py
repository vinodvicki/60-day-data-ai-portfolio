"""Day 42 Streamlit dashboard: WA public charging ports vs registered EVs.

Reads only the committed processed CSVs and county GeoJSON; no network
and no recomputation that could drift from the published numbers.
Public ports (AFDC) and registered EVs (WA DOL) are labelled
separately throughout; coverage is not demand met.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.colors import sample_colorscale

ROOT = Path(__file__).resolve().parent.parent
PROCESSED = ROOT / "data" / "processed"
RAW = ROOT / "data" / "raw"

METRICS = {
    "Public ports per 1,000 EVs": "ports_per_1000_ev",
    "DCFC ports per 1,000 BEVs": "dcfc_ports_per_1000_bev",
    "Public ports per 100k population": "ports_per_100k_pop",
}


@st.cache_data
def load(name: str) -> pd.DataFrame:
    return pd.read_csv(PROCESSED / name)


@st.cache_data
def load_geojson() -> dict[str, Any]:
    data: dict[str, Any] = json.loads(
        (RAW / "wa_county_boundaries.geojson").read_text()
    )
    return data


def main() -> None:
    st.set_page_config(
        page_title="EV Charging Infrastructure Gap Analyzer", layout="wide"
    )
    coverage = load("county_coverage.csv")
    ranking = load("county_priority_ranking.csv")
    stations = load("stations_with_county.csv")
    state = load("state_ev_monthly.csv")
    predictions = load("holdout_predictions.csv")
    metrics = load("holdout_metrics.csv")
    forecast = load("ev_forecast_24m.csv")
    trajectory = load("annual_ports_trajectory.csv")
    for frame in (state, predictions, forecast, trajectory):
        date_column = "period_end" if "period_end" in frame.columns else "date"
        frame[date_column] = pd.to_datetime(frame[date_column])
    latest_month = state["date"].max().strftime("%Y-%m")
    benchmark = float(coverage["benchmark_ports_per_1000_ev"].iloc[0])
    total_ports = int(stations["ports_total"].sum())
    state_ev = int(state.sort_values("date")["ev_total"].iloc[-1])
    winner = metrics[metrics["is_winner"].astype(str).str.lower() == "true"].iloc[0]

    st.title("EV Charging Infrastructure Gap Analyzer — Washington")
    st.caption(
        "Public charging ports (U.S. DOE AFDC via NLR) against registered "
        f"EVs by garaging county (WA Dept. of Licensing, {latest_month}), "
        "39 counties. Population: WA OFM April-1 2026 estimate."
    )
    st.warning(
        "Caveats: coverage is not demand met — no utilisation, pricing, "
        "reliability, queueing, home/workplace charging or corridor "
        "through-traffic data in any source, so a low ratio flags where "
        "to look, not proof of unmet demand. Open-date history is "
        "survivor-biased (stations open today only). County EV sums run "
        "about 2.9% below the state file total and are never mixed with "
        "it. Counties with fewer than 1,000 EVs have volatile ratios."
    )

    cols = st.columns(6)
    cols[0].metric("Public stations", f"{len(stations):,}")
    cols[1].metric("Public ports", f"{total_ports:,}")
    cols[2].metric("State ports per 1,000 EVs", f"{1000 * total_ports / state_ev:.2f}")
    cols[3].metric("Median county ratio", f"{benchmark:.2f}", "benchmark")
    cols[4].metric(
        "Total shortfall ports", f"{int(coverage['shortfall_ports'].sum()):,}"
    )
    cols[5].metric(
        "EV forecast +24 months",
        f"{float(forecast['ev_forecast'].iloc[-1]):,.0f}",
        f"+{int(forecast['additional_ports_needed'].iloc[-1]):,} ports to hold ratio",
    )
    st.caption(
        f"Holdout winner: {winner['model']} (WAPE {float(winner['wape_pct']):.2f}%, "
        "train 2017-01 to 2023-12, test 2024-01 to 2026-11)."
    )

    metric_label = st.selectbox("Map metric", list(METRICS))
    metric = METRICS[metric_label]
    # Filled Scattergeo polygons: Plotly's choropleth renders this
    # TIGERweb GeoJSON blank (ring winding), so draw counties directly.
    vmax = float(coverage[metric].quantile(0.85))
    coverage_by_county = coverage.set_index("county")
    fig_map = go.Figure()
    for feature in load_geojson()["features"]:
        county = str(feature["properties"]["NAME"]).removesuffix(" County")
        row = coverage_by_county.loc[county]
        value = float(row[metric])
        colour = sample_colorscale("YlGnBu", [min(value, vmax) / vmax])[0]
        geometry = feature["geometry"]
        polygons = (
            [geometry["coordinates"]]
            if geometry["type"] == "Polygon"
            else geometry["coordinates"]
        )
        for polygon in polygons:
            # Reversed: TIGERweb rings wind opposite to d3-geo, which
            # otherwise fills the complement of each county.
            ring = list(reversed(polygon[0]))
            fig_map.add_scattergeo(
                lon=[point[0] for point in ring],
                lat=[point[1] for point in ring],
                mode="lines",
                fill="toself",
                fillcolor=colour,
                line={"color": "#5a6b7a", "width": 0.6},
                name=county,
                showlegend=False,
                hovertemplate=(
                    f"{county}<br>{metric_label}: {value:.2f}<br>"
                    f"Shortfall ports: {int(row['shortfall_ports']):,}<br>"
                    f"EVs: {int(row['ev_total']):,}<br>"
                    f"Public ports: {int(row['public_ports']):,}<extra></extra>"
                ),
            )
    fig_map.add_scattergeo(
        lon=[None],
        lat=[None],
        mode="markers",
        marker={
            "colorscale": "YlGnBu",
            "cmin": 0.0,
            "cmax": vmax,
            "color": [0.0],
            "showscale": True,
            "colorbar": {"title": metric_label},
        },
        showlegend=False,
        hoverinfo="skip",
    )
    fig_map.update_geos(fitbounds="locations", visible=False)
    fig_map.update_layout(
        title=f"{metric_label} by county ({latest_month} EVs, colour clipped at {vmax:.0f})",
        height=520,
        margin={"l": 0, "r": 0, "t": 50, "b": 0},
    )
    st.plotly_chart(fig_map, width="stretch")

    station_fig = go.Figure()
    for is_dcfc, name, colour in (
        (False, "Level 1/2 only", "#2e7fb8"),
        (True, "Has DC fast charging", "#d95f02"),
    ):
        subset = stations[stations["is_dcfc"] == is_dcfc].copy()
        subset = subset.sort_values("station_id").reset_index(drop=True)
        station_fig.add_scattergeo(
            lon=subset["longitude"],
            lat=subset["latitude"],
            mode="markers",
            name=f"{name} ({len(subset):,})",
            marker={
                "size": 3 + subset["ports_total"].clip(upper=24) * 0.6,
                "color": colour,
                "opacity": 0.6,
            },
            text=subset["city"],
        )
    station_fig.update_geos(fitbounds="locations", visible=False)
    station_fig.update_layout(
        title="Public charging stations (marker size grows with ports)",
        height=520,
        margin={"l": 0, "r": 0, "t": 50, "b": 0},
    )
    st.plotly_chart(station_fig, width="stretch")

    top_n = st.slider("Priority counties shown", 5, 39, 10)
    st.subheader("Priority ranking (equal-weight percentile composite)")
    st.dataframe(
        ranking.head(top_n)[
            [
                "priority_rank",
                "county",
                "priority_score",
                "pct_shortfall",
                "pct_inverse_coverage",
                "pct_ev_cagr_36m",
                "pct_inverse_dcfc_coverage",
                "shortfall_ports",
                "ports_per_1000_ev",
                "ev_cagr_36m_pct",
                "ev_total",
                "small_ev_base",
            ]
        ],
        width="stretch",
        hide_index=True,
    )
    counties = sorted(coverage["county"].unique())
    selected = st.multiselect("Counties (coverage table)", counties, default=counties)
    shown = coverage[coverage["county"].isin(selected)].copy()
    shown = shown.sort_values("ports_per_1000_ev").reset_index(drop=True)
    st.subheader("County coverage (sorted by ports per 1,000 EVs)")
    st.dataframe(
        shown[
            [
                "county",
                "stations",
                "public_ports",
                "ports_dcfc",
                "ev_total",
                "ev_share_pct",
                "population_2026",
                "ports_per_1000_ev",
                "ev_per_port",
                "dcfc_ports_per_1000_bev",
                "ports_per_100k_pop",
                "shortfall_ports",
                "small_ev_base",
            ]
        ],
        width="stretch",
        hide_index=True,
    )

    fig_forecast = go.Figure()
    fig_forecast.add_scatter(
        x=state["date"], y=state["ev_total"], mode="lines", name="Actual EVs"
    )
    for column, name in (
        ("pred_naive", "Naive holdout"),
        ("pred_seasonal_naive", "Seasonal naive holdout"),
        ("pred_log_trend", "Log-trend holdout"),
        ("pred_ridge_fourier", "Ridge holdout (winner)"),
    ):
        fig_forecast.add_scatter(
            x=predictions["date"],
            y=predictions[column],
            mode="lines",
            name=name,
        )
    fig_forecast.add_scatter(
        x=forecast["date"],
        y=forecast["ev_upper_95"],
        mode="lines",
        line={"width": 0},
        showlegend=False,
    )
    fig_forecast.add_scatter(
        x=forecast["date"],
        y=forecast["ev_lower_95"],
        mode="lines",
        line={"width": 0},
        fill="tonexty",
        name="Forecast 95% interval (approx.)",
    )
    fig_forecast.add_scatter(
        x=forecast["date"],
        y=forecast["ev_forecast"],
        mode="lines",
        name="Ridge forecast (24 months)",
        line={"width": 3},
    )
    fig_forecast.update_layout(
        title="Washington EV fleet: holdout and 24-month forecast",
        yaxis_title="Registered EVs (state file)",
        height=460,
    )
    st.plotly_chart(fig_forecast, width="stretch")
    st.dataframe(metrics, width="stretch", hide_index=True)

    fig_trajectory = go.Figure()
    fig_trajectory.add_scatter(
        x=trajectory["period_end"],
        y=trajectory["ports_per_1000_ev_state"],
        mode="lines+markers",
        name="Ports per 1,000 EVs",
    )
    fig_trajectory.update_layout(
        title=(
            "Annual state ports per 1,000 EVs "
            "(currently-open stations by open date, survivor-biased)"
        ),
        yaxis_title="Ports per 1,000 EVs",
        height=380,
    )
    st.plotly_chart(fig_trajectory, width="stretch")


if __name__ == "__main__":
    main()
