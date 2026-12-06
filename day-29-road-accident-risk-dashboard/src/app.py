"""Day 29 — Road Accident Risk Dashboard: Streamlit dashboard.

Reads the SQLite DB + processed CSVs (+ ``borough_geo.json`` when
present) only — never the live API, never a raw file. Layout (plan
§5.1): header, controls, KPI row, interactive hotspot map, temporal
panel, context panel, incident summaries panel, methodology and
limitations panel (always visible), footer attribution. A visible
"SYNTHETIC DATA" banner appears when ``data_source.json`` says so.

Note: the app reads aggregate tables only, so the sidebar controls
act on the views that carry each dimension (borough filters the
borough and street tables; day/hour pick a focus hour and day shown
in the temporal panel; top-N and hotspot-only filter the map).
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
DATA = ROOT / "data"
CHARTS = ROOT / "outputs" / "charts"

ATTRIBUTION = (
    "Source: NYC Open Data, NYPD Motor Vehicle Collisions – Crashes "
    "(data.cityofnewyork.us). Accessed 2026-12-06. Data as of 2026-12-02."
)
SCOPE = (
    "Most recent 12 months, NYPD crash records — a single-year, "
    "single-city case study, not a claim about other years or cities."
)
DOW_NAMES = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
]


@st.cache_data
def load_data() -> dict:
    """Load the processed files + SQLite DB (cached per session)."""
    source = json.loads((DATA / "data_source.json").read_text())
    monthly = pd.read_csv(PROCESSED / "monthly_counts.csv")
    hourly = pd.read_csv(PROCESSED / "hourly_counts.csv")
    dow = pd.read_csv(PROCESSED / "dow_counts.csv")
    borough = pd.read_csv(PROCESSED / "borough_counts.csv")
    cells = pd.read_csv(PROCESSED / "hotspot_cells.csv")
    streets = pd.read_csv(PROCESSED / "top_streets.csv")
    factors = pd.read_csv(PROCESSED / "factors.csv")
    vehicles = pd.read_csv(PROCESSED / "vehicles.csv")
    severity = pd.read_csv(PROCESSED / "severity_summary.csv")
    geojson = None
    geo_path = PROCESSED / "borough_geo.json"
    if geo_path.exists():
        geojson = json.loads(geo_path.read_text())
    with sqlite3.connect(PROCESSED / "crashes.sqlite") as conn:
        db_total = pd.read_sql_query(
            "SELECT SUM(crashes) AS n FROM borough_counts", conn
        )
    return {
        "source": source,
        "monthly": monthly,
        "hourly": hourly,
        "dow": dow,
        "borough": borough,
        "cells": cells,
        "streets": streets,
        "factors": factors,
        "vehicles": vehicles,
        "severity": severity,
        "geojson": geojson,
        "db_total": int(db_total["n"].iloc[0]),
    }


def _borough_outlines(fig: go.Figure, geojson: dict | None) -> go.Figure:
    if geojson is None:
        return fig
    for feature in geojson["features"]:
        for polygon in feature["geometry"]["coordinates"]:
            for ring in polygon:
                xs = [pt[0] for pt in ring]
                ys = [pt[1] for pt in ring]
                fig.add_trace(
                    go.Scatter(
                        x=xs,
                        y=ys,
                        mode="lines",
                        line={"color": "#888888", "width": 1},
                        showlegend=False,
                        hoverinfo="skip",
                    )
                )
    return fig


def main() -> None:
    """Render the crash hotspot dashboard."""
    data = load_data()
    source = data["source"]
    monthly = data["monthly"]
    hourly = data["hourly"]
    dow = data["dow"]
    borough = data["borough"]
    cells = data["cells"]
    streets = data["streets"]
    severity = data["severity"]
    synthetic = bool(source.get("synthetic", False))

    st.set_page_config(page_title="Road Accident Risk Dashboard", layout="wide")
    st.title("Road Accident Risk Dashboard — New York City")
    st.write(SCOPE)
    st.write(
        f"Window: **{source['window_start']} → {source['window_end']}** · "
        f"Data as of **{source['data_as_of']}** · "
        f"Accessed **{source['access_date']}**"
    )
    if synthetic:
        st.error("SYNTHETIC DATA — live API unreachable at build time")
    st.write(ATTRIBUTION)

    total = int(monthly["crashes"].sum())
    injured = int(monthly["persons_injured"].sum())
    killed = int(monthly["persons_killed"].sum())
    geocoded = total - int(source["rows_missing_coordinates"])
    geocoded_share = geocoded / total * 100 if total else 0.0
    hotspots = cells[cells["is_hotspot"] == 1]
    peak_hour = int(hourly.groupby("hour_of_day")["crashes"].sum().idxmax())
    peak_dow = str(dow.loc[dow["crashes"].idxmax(), "day_name"])

    # --- Controls ---
    st.sidebar.header("Controls")
    borough_options = borough["borough"].tolist()
    selected_boroughs = st.sidebar.multiselect(
        "Borough", borough_options, default=borough_options
    )
    selected_dow = st.sidebar.selectbox("Day of week", ["All"] + DOW_NAMES, index=0)
    selected_hour = st.sidebar.slider(
        "Hour of day", 0, 23, value=peak_hour, help="Focus hour for the temporal panel"
    )
    top_n = st.sidebar.slider("Top-N cells highlighted on the map", 1, 25, value=10)
    hotspot_only = st.sidebar.toggle("Hotspot cells only", value=False)

    # --- KPI row ---
    col1, col2, col3, col4, col5, col6 = st.columns(6)
    col1.metric("Total crashes", f"{total:,}")
    col2.metric("Persons injured", f"{injured:,}")
    col3.metric("Persons killed", f"{killed:,}")
    col4.metric(
        "Geocoded share",
        f"{geocoded_share:.1f}%",
        help=f"{geocoded:,} geocoded; {int(source['rows_missing_coordinates']):,} excluded from the map",
    )
    col5.metric("Hotspot cells", f"{len(hotspots)} / {len(cells):,}")
    col6.metric(f"Peak hour ({peak_dow[:3]})", f"{peak_hour}:00")

    # --- Hotspot map ---
    st.header("Hotspot map")
    map_cells = cells[cells["is_hotspot"] == 1] if hotspot_only else cells
    top_cells = cells.head(top_n)
    fig = px.scatter(
        map_cells,
        x="cell_lon",
        y="cell_lat",
        size="crashes",
        color="crashes",
        color_continuous_scale="YlOrRd",
        hover_data={
            "cell_lat": True,
            "cell_lon": True,
            "crashes": True,
            "zscore": True,
            "is_hotspot": True,
            "top_street": True,
        },
        labels={
            "cell_lon": "Longitude",
            "cell_lat": "Latitude",
            "crashes": "Crashes",
            "zscore": "Z-score",
            "is_hotspot": "Hotspot (z ≥ 2.0 and ≥ 5 crashes)",
            "top_street": "Most common street",
        },
        title=(
            f"Grid-cell crash counts, {source['window_start']} → {source['window_end']} "
            f"({len(cells):,} populated cells; top cell: {int(cells.iloc[0]['crashes'])} crashes)"
        ),
    )
    fig.add_trace(
        go.Scatter(
            x=top_cells["cell_lon"],
            y=top_cells["cell_lat"],
            mode="markers",
            marker={
                "size": 16,
                "color": "rgba(0,0,0,0)",
                "line": {"color": "#d62728", "width": 2},
            },
            name=f"Top-{top_n} cells",
            hoverinfo="skip",
        )
    )
    fig = _borough_outlines(fig, data["geojson"])
    fig.update_layout(height=600, yaxis={"scaleanchor": "x", "scaleratio": 1})
    st.plotly_chart(fig, width="stretch")
    st.caption(
        f"{int(source['rows_missing_coordinates']):,} crashes "
        f"({int(source['rows_missing_coordinates']) / total * 100:.2f}%) have no "
        "coordinates and are excluded from this map, but stay in every other metric. "
        "Cells are ≈1.1 km; a hotspot needs z ≥ 2.0 AND ≥ 5 crashes."
    )

    # --- Temporal panel ---
    st.header("When do crashes happen?")
    hour_focus = hourly[hourly["hour_of_day"] == selected_hour]
    dow_focus = dow if selected_dow == "All" else dow[dow["day_name"] == selected_dow]
    st.write(
        f"Focus hour **{selected_hour}:00** — "
        f"{int(hour_focus['crashes'].sum()):,} crashes in the window; "
        f"focus day **{selected_dow}** — "
        f"{int(dow_focus['crashes'].sum()):,} crashes in the window."
    )
    tcol1, tcol2 = st.columns(2)
    tcol1.image(
        str(CHARTS / "02_hourly_profile.png"), caption="Hourly profile and day of week"
    )
    tcol2.image(
        str(CHARTS / "03_monthly_trend.png"), caption="Monthly trend and severity"
    )
    st.write(f"Peak hour: **{peak_hour}:00** · Peak day: **{peak_dow}**.")

    # --- Context panel ---
    st.header("What context drives the crashes?")
    ccol1, ccol2 = st.columns(2)
    ccol1.image(
        str(CHARTS / "04_contributing_factors.png"), caption="Factors and vehicle mix"
    )
    ccol2.image(str(CHARTS / "05_top_streets.png"), caption="Top-10 streets")
    st.write(
        f"Unknown factor share (Unspecified / Does Not Apply): "
        f"**{source['unspecified_factor_share_pct']:.2f}%** — reported as unknown, "
        "never ranked as a cause."
    )

    # --- Borough comparison (filtered by the sidebar) ---
    st.header("Borough comparison")
    borough_view = borough[borough["borough"].isin(selected_boroughs)]
    st.dataframe(borough_view, width="stretch", hide_index=True)
    st.caption(
        "Borough shares are labels only, not per-capita rates (no population denominator)."
    )

    # --- Incident summaries ---
    st.header("Incident summaries — top-10 hotspot cells")
    incident = hotspots.head(10)[
        [
            "cell_lat",
            "cell_lon",
            "crashes",
            "persons_injured",
            "persons_killed",
            "zscore",
            "is_hotspot",
            "top_street",
        ]
    ]
    st.dataframe(incident, width="stretch", hide_index=True)
    st.caption(
        "Centre lat/lon, crash count, persons injured and killed in the cell, "
        "z-score, hotspot flag, and the most common street in the cell. Cells "
        "are ≈1.1 km, so the street names the cell, not a pinpointed address."
    )

    # --- Top streets (filtered by the sidebar) ---
    st.header("Top streets")
    streets_view = streets[streets["borough"].isin(selected_boroughs)]
    st.dataframe(streets_view, width="stretch", hide_index=True)

    # --- Severity split ---
    st.header("Severity split")
    st.dataframe(severity, width="stretch", hide_index=True)

    # --- Methodology and limitations (always visible) ---
    st.header("Methodology and limitations")
    st.write(
        "One crash is one row. Crashes are binned into ≈0.01° lat/lon grid "
        "cells (≈1.1 km); a cell is a hotspot when its crash count is at "
        "least 2 standard deviations above the mean cell count (z ≥ 2.0) "
        "AND it holds at least 5 crashes. Only rows with coordinates enter "
        "the map. Blank boroughs are grouped as “Unknown”. "
        "“Unspecified” / “Does Not Apply” contributing factors are reported "
        "as unknown, never as a cause. The window is the 12 months ending "
        f"at the verified max crash date ({source['data_as_of']}); NYPD "
        "reporting lags by about 4 days. The hotspot z-score is a "
        "descriptive flag on one year of data, not a trained prediction."
    )
    st.write(
        "Limitations: one 12-month window only, NYC only; grid cells are "
        "approximate, not exact addresses; borough shares are not "
        "per-capita rates; the NYPD data is as reported."
    )
    st.write(f"SQLite cross-check: borough totals sum to {data['db_total']:,} crashes.")
    st.write(ATTRIBUTION)


if __name__ == "__main__":
    main()
