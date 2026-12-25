"""Day 48 Streamlit dashboard: emergency service coverage proxy.

Reads processed CSVs + simplified GeoJSON only; no network, no map
tiles. The headline caveat banner renders before any number. Sidebar
filters apply only to the area explorer table; headline sections stay
unfiltered. Layers are never pooled, including on the map. This
dashboard publishes no unsafe/worst-served/uncovered ranking.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
PROCESSED = ROOT / "data" / "processed"

BAND_LABELS = ["≤0.5 km", ">0.5–1.0 km", ">1.0–1.5 km", ">1.5–2.0 km", ">2.0 km"]
BAND_COLORS = ["#deebf7", "#9ecae1", "#4292c6", "#08519c", "#08306b"]
LAYER_COLORS = {"fire": "#c55a11", "ems": "#5b4b8a"}
LAYER_LABELS = {"fire": "Firehouses", "ems": "FDNY ambulance stations"}
BOROUGH_ORDER = ["BRONX", "BROOKLYN", "MANHATTAN", "QUEENS", "STATEN ISLAND"]
COS_40_70 = 0.758963  # cos(40.70 degrees), map aspect correction

HEADLINE_CAVEAT = (
    "Every distance here is a straight-line (haversine) distance from a "
    "population area's geometric centroid to the nearest listed station "
    "point. It is not a travel distance, not a response time, and not a "
    "measure of service quality or safety. Areas with a longer proxy are "
    "not 'uncovered' or 'unsafe', and this project publishes no "
    "worst-served ranking."
)


@st.cache_data
def load(name: str) -> pd.DataFrame:
    return pd.read_csv(PROCESSED / name, dtype={"modzcta": str, "category": str})


@st.cache_data
def load_geojson() -> dict[str, Any]:
    result: dict[str, Any] = json.loads(
        (PROCESSED / "modzcta_simplified.geojson").read_text()
    )
    return result


@st.cache_data
def load_source() -> dict[str, Any]:
    result: dict[str, Any] = json.loads(
        (ROOT / "data" / "data_source.json").read_text()
    )
    return result


def map_figure(
    coverage: pd.DataFrame,
    assigned: pd.DataFrame,
    geojson: dict[str, Any],
    layer: str,
    show_stations: bool,
) -> go.Figure:
    """Tile-free Plotly polygon choropleth, one trace per band."""
    band_by_area = dict(
        zip(coverage["modzcta"], coverage[f"{layer}_band"], strict=True)
    )
    figure = go.Figure()
    for band, color in zip(BAND_LABELS, BAND_COLORS, strict=True):
        lons: list[float | None] = []
        lats: list[float | None] = []
        for feature in geojson["features"]:
            if band_by_area[feature["properties"]["modzcta"]] != band:
                continue
            for polygon in feature["geometry"]["coordinates"]:
                for ring in polygon:
                    lons.extend(point[0] for point in ring)
                    lons.append(None)
                    lats.extend(point[1] for point in ring)
                    lats.append(None)
        figure.add_trace(
            go.Scatter(
                x=lons,
                y=lats,
                fill="toself",
                fillcolor=color,
                line={"color": "white", "width": 0.4},
                mode="lines",
                name=band,
                hoverinfo="skip",
            )
        )
    if show_stations:
        stations = assigned[assigned["layer"] == layer]
        figure.add_trace(
            go.Scatter(
                x=stations["longitude"],
                y=stations["latitude"],
                mode="markers",
                marker={
                    "size": 5,
                    "color": LAYER_COLORS[layer],
                    "line": {"color": "white", "width": 0.5},
                },
                name=LAYER_LABELS[layer],
                text=stations["facname"],
                hoverinfo="text",
            )
        )
    figure.update_layout(
        title=(
            "Straight-line distance from area centroid to nearest listed "
            f"{'firehouse' if layer == 'fire' else 'FDNY ambulance station'} "
            "(proxy — not response time)"
        ),
        xaxis_title="longitude",
        yaxis_title="latitude",
        height=640,
        legend_title="Centroid proxy band",
        margin={"l": 40, "r": 20, "t": 60, "b": 40},
    )
    figure.update_xaxes(range=[-74.27, -73.68])
    figure.update_yaxes(range=[40.48, 40.93], scaleanchor="x", scaleratio=COS_40_70)
    return figure


def band_figure(band_summary: pd.DataFrame) -> go.Figure:
    figure = go.Figure()
    for layer in ("fire", "ems"):
        rows = band_summary[band_summary["layer"] == layer]
        figure.add_trace(
            go.Bar(
                x=rows["band"],
                y=rows["population_share"] * 100,
                name=LAYER_LABELS[layer],
                marker_color=LAYER_COLORS[layer],
                text=[f"{int(a)} areas" for a in rows["areas"]],
                textposition="outside",
            )
        )
    figure.update_layout(
        barmode="group",
        title="Population share by distance band (denominator: total population)",
        xaxis_title="Distance band (centroid proxy)",
        yaxis_title="Share of population (%)",
        yaxis={"rangemode": "tozero"},
    )
    return figure


def cumulative_figure(coverage: pd.DataFrame) -> go.Figure:
    total = int(coverage["pop_est"].sum())
    figure = go.Figure()
    for layer in ("fire", "ems"):
        ordered = coverage.sort_values(f"{layer}_nearest_km", kind="mergesort")
        figure.add_trace(
            go.Scatter(
                x=ordered[f"{layer}_nearest_km"],
                y=ordered["pop_est"].cumsum() / total * 100,
                mode="lines",
                line={"shape": "hv", "color": LAYER_COLORS[layer], "width": 2},
                name=LAYER_LABELS[layer],
            )
        )
    figure.update_layout(
        title="Population-weighted cumulative share vs centroid proxy",
        xaxis_title="Nearest-station centroid proxy (km)",
        yaxis_title=f"Cumulative share of population (%) of {total:,}",
        xaxis={"range": [0, 3]},
        yaxis={"range": [0, 100]},
    )
    return figure


def redundancy_figure(redundancy: pd.DataFrame, radius: float) -> go.Figure:
    figure = go.Figure()
    for layer in ("fire", "ems"):
        rows = redundancy[
            (redundancy["layer"] == layer) & (redundancy["radius_km"] == radius)
        ]
        figure.add_trace(
            go.Bar(
                x=rows["category"],
                y=rows["population_share"] * 100,
                name=LAYER_LABELS[layer],
                marker_color=LAYER_COLORS[layer],
                text=[f"{int(a)} areas" for a in rows["areas"]],
                textposition="outside",
            )
        )
    figure.update_layout(
        barmode="group",
        title=f"Stations within {radius:.0f} km of centroid (proximity counts)",
        xaxis_title="Listed stations within radius",
        yaxis_title="Share of population (%)",
        yaxis={"rangemode": "tozero"},
    )
    return figure


def main() -> None:
    st.set_page_config(
        page_title="Day 48 — Emergency Service Coverage Analyzer",
        layout="wide",
    )
    coverage = load("area_coverage.csv")
    assigned = load("station_assigned_population.csv")
    band_summary = load("band_summary.csv")
    layer_summary = load("layer_summary.csv").set_index("layer")
    borough = load("borough_summary.csv")
    redundancy = load("redundancy_summary.csv")
    sensitivity = load("sensitivity_summary.csv")
    quality = load("data_quality.csv")
    geojson = load_geojson()
    source = load_source()
    counts = source["counts"]
    fetched = str(source["fetched_at_utc"])[:10]
    total_population = int(counts["pop_total"])

    st.title("Day 48 — Emergency Service Coverage Analyzer")
    st.warning(HEADLINE_CAVEAT)
    st.caption(
        f"Stations as listed in FacDB (Jul 2026): {counts['fire']} firehouses "
        f"and {counts['ems']} FDNY ambulance stations, analysed as separate "
        "layers and never pooled; 31 excluded rows counted in the "
        "data-quality panel. Population: 2018 ACS 5-year residential "
        f"population on 2010 boundaries, {len(coverage)} MODZCTAs, "
        f"{total_population:,} residents. Fetched {fetched} from NYC Open "
        "Data (ji82-xba5, pri4-ifjk; FDNY listing hc8x-tcnd cross-check). "
        "A station point says nothing about staffing, apparatus/ambulances "
        "available, call volume, or whether a unit is in quarters."
    )

    fire = layer_summary.loc["fire"]
    ems = layer_summary.loc["ems"]
    columns = st.columns(6)
    columns[0].metric("Firehouses", f"{int(fire['stations'])}")
    columns[1].metric("EMS stations", f"{int(ems['stations'])}")
    columns[2].metric("2018 population", f"{total_population:,}")
    columns[3].metric(
        "Wtd median proxy, fire",
        f"{float(fire['pop_weighted_median_nearest_km']):.2f} km",
    )
    columns[4].metric(
        "Wtd median proxy, EMS",
        f"{float(ems['pop_weighted_median_nearest_km']):.2f} km",
    )
    columns[5].metric(
        ">2.0 km pop., EMS",
        f"{float(ems['pop_share_no_station_within_2km']) * 100:.1f}%",
        help="Longer straight-line proxy — never 'uncovered'. "
        f"Fire share {float(fire['pop_share_no_station_within_2km']) * 100:.1f}%. "
        f"Denominator {total_population:,} residents.",
    )
    st.caption(
        "Weighted medians use the full population denominator "
        f"({total_population:,}); population share in the >2.0 km band is "
        f"{float(ems['pop_share_no_station_within_2km']) * 100:.1f}% for EMS "
        f"vs {float(fire['pop_share_no_station_within_2km']) * 100:.1f}% for "
        "fire. EMS distances are longer arithmetically given about "
        "one-sixth as many listed stations — not a measure of EMS "
        "performance, and the ambulance deployment model is not in the data."
    )

    st.sidebar.header("Map")
    layer_choice = st.sidebar.radio(
        "Map layer", ["Firehouses", "FDNY ambulance stations"]
    )
    layer = "fire" if layer_choice == "Firehouses" else "ems"
    show_stations = st.sidebar.checkbox("Show station points", value=True)
    st.sidebar.header("Area explorer filters")
    st.sidebar.caption("These filters apply only to the area explorer table.")
    fire_bands = st.sidebar.multiselect("Fire band", BAND_LABELS, default=BAND_LABELS)
    ems_bands = st.sidebar.multiselect("EMS band", BAND_LABELS, default=BAND_LABELS)
    min_population = st.sidebar.number_input(
        "Minimum population", min_value=0, value=0, step=1000
    )

    st.header("Coverage-gaps map (longer straight-line proxy)")
    st.plotly_chart(
        map_figure(coverage, assigned, geojson, layer, show_stations),
        width="stretch",
    )
    st.caption(
        "Boundaries simplified for display; no basemap. Rivers, bridges, "
        "one-way systems, traffic and station turnout are absent. "
        "Waterfront and island areas (Staten Island, the Rockaways, "
        "City Island-type geographies) are where the proxy is weakest. "
        "Longer proxy does not mean uncovered or unsafe."
    )

    st.header("Bands and distribution")
    left, right = st.columns(2)
    left.plotly_chart(band_figure(band_summary), width="stretch")
    right.plotly_chart(cumulative_figure(coverage), width="stretch")
    st.caption(
        "Distance bands (≤0.5 / >0.5–1.0 / >1.0–1.5 / >1.5–2.0 / >2.0 km) "
        "are project-chosen descriptive cut points. No FDNY/NFPA response "
        "standard is verified or implied."
    )
    st.dataframe(band_summary, width="stretch", hide_index=True)

    st.header("Assigned population and boroughs")
    st.caption(
        "Assigned population is the residential population of areas whose "
        "centroid is nearest to this station — not a catchment, service "
        "area or workload. Areas are assigned whole by centroid and "
        "assignment crosses borough lines. Borough rows are by station "
        "borough in fixed order; no borough population denominator exists, "
        "so there is no borough per-100k rate."
    )
    st.dataframe(
        layer_summary.reset_index()[
            [
                "layer",
                "stations",
                "stations_per_100k",
                "pop_weighted_mean_nearest_km",
                "pop_weighted_median_nearest_km",
                "area_median_nearest_km",
                "assigned_population_median",
                "assigned_population_q1",
                "assigned_population_q3",
                "assigned_population_max",
                "stations_assigned_zero_areas",
            ]
        ],
        width="stretch",
        hide_index=True,
    )
    st.dataframe(borough, width="stretch", hide_index=True)

    st.header("Redundancy proximity")
    st.caption(
        "Proximity counts only — a second nearby station is not backup "
        "capacity or availability. Population-weighted median "
        "second-nearest proxy: fire "
        f"{float(fire['pop_weighted_median_second_nearest_km']):.2f} km, "
        f"EMS {float(ems['pop_weighted_median_second_nearest_km']):.2f} km "
        f"(denominator {total_population:,} residents)."
    )
    left, right = st.columns(2)
    left.plotly_chart(redundancy_figure(redundancy, 1.0), width="stretch")
    right.plotly_chart(redundancy_figure(redundancy, 2.0), width="stretch")

    st.header("Area explorer")
    st.caption(
        "Default order is MODZCTA ascending — no best/worst labelling. "
        "Sorting by a centroid proxy km column is the reader's action; "
        "longer proxy is not 'uncovered' or 'unsafe'. " + HEADLINE_CAVEAT
    )
    explorer = coverage[
        coverage["fire_band"].isin(fire_bands)
        & coverage["ems_band"].isin(ems_bands)
        & (coverage["pop_est"] >= min_population)
    ].sort_values("modzcta", kind="mergesort")
    st.write(
        f"Showing {len(explorer)} of {len(coverage)} areas; population "
        f"{int(explorer['pop_est'].sum()):,} of {total_population:,}."
    )
    st.dataframe(
        explorer[
            [
                "modzcta",
                "label",
                "pop_est",
                "fire_nearest_km",
                "fire_band",
                "fire_nearest_station_name",
                "fire_stations_within_1km",
                "fire_stations_within_2km",
                "ems_nearest_km",
                "ems_band",
                "ems_nearest_station_name",
                "ems_stations_within_1km",
                "ems_stations_within_2km",
                "centroid_outside_polygon",
            ]
        ].rename(
            columns={
                "fire_nearest_km": "fire centroid proxy km",
                "ems_nearest_km": "ems centroid proxy km",
            }
        ),
        width="stretch",
        hide_index=True,
    )

    st.header("Data quality and sensitivity")
    validation = source["fdny_validation"]
    st.write(
        "FDNY firehouse listing cross-check (hc8x-tcnd): "
        f"status {validation['status']}, total {validation['total']}, "
        f"borough counts {validation['borough_counts']}."
    )
    st.dataframe(quality, width="stretch", hide_index=True)
    st.caption(
        "Sensitivity (footnote only): EMS figures if the 25 excluded "
        "NYCHHC rows are included, deduplicated on rounded coordinates. "
        "Whether those rows are active ambulance bases is undocumented."
    )
    st.dataframe(sensitivity, width="stretch", hide_index=True)

    with st.expander("Methods and caveats"):
        st.markdown(
            "Full formulas, station-definition rationale and caveats: "
            "`docs/methods_and_caveats.md`. Headline findings: "
            "`outputs/insights_summary.md`. Provenance and queries: "
            "`data/README.md` and `data/data_source.json`.\n\n"
            + HEADLINE_CAVEAT
            + "\n\nThe centroid is the geometric centre of a "
            "2010-ZCTA-based polygon, not where residents live; "
            "within-area population distribution is unknown. Stations "
            "as listed in FacDB (Jul 2026) are compared with 2018 ACS "
            "5-year residential population on 2010 boundaries; daytime, "
            "commuter and tourist population are absent. Only NYC-listed "
            "stations are included; mutual aid is not modelled."
        )


if __name__ == "__main__":
    main()
