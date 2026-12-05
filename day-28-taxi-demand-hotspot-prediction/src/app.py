"""Day 28 — Taxi Demand Hotspot Prediction: Streamlit dashboard.

Reads the SQLite DB + processed CSVs + ``zone_geo.json`` only — never
the live API, never a raw file. Layout (plan §5.1): header, controls,
KPI row, interactive hotspot map (Plotly choropleth on the derived
GeoJSON — no tile token), hourly forecast panel, top-zones panel,
methodology and limitations panel (always visible), footer
attribution. A visible "synthetic fallback data" label appears if
``data_source.json`` says the data is synthetic.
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

ATTRIBUTION = (
    "Source: NYC Taxi & Limousine Commission, TLC Trip Record Data — "
    "September 2026 yellow taxi trips, "
    "https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page. "
    "Accessed 2026-12-05."
)
DISCLAIMER = (
    "The trip data was collected and provided by TPEP technology "
    "providers, not created by TLC, and TLC makes no representation "
    "as to its accuracy."
)
SCOPE = (
    "September 2026, yellow taxi only, zones 1–263 — a single-month, "
    "single-city case study, not a claim about other months or taxi types."
)

DOW_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


@st.cache_data
def load_data() -> dict:
    """Load the processed files + SQLite DB (cached per session)."""
    source = json.loads((DATA / "data_source.json").read_text())
    zones = pd.read_csv(PROCESSED / "zones.csv")
    zone_hour = pd.read_csv(PROCESSED / "zone_hour.csv")
    summary = pd.read_csv(PROCESSED / "hotspot_summary.csv")
    forecasts = pd.read_csv(PROCESSED / "forecasts.csv")
    metrics = pd.read_csv(PROCESSED / "metrics.csv")
    geojson = json.loads((PROCESSED / "zone_geo.json").read_text())
    with sqlite3.connect(PROCESSED / "taxi_hotspots.sqlite") as conn:
        db_zones = pd.read_sql_query("SELECT COUNT(*) AS n FROM zones", conn)
    return {
        "source": source,
        "zones": zones,
        "zone_hour": zone_hour,
        "summary": summary,
        "forecasts": forecasts,
        "metrics": metrics,
        "geojson": geojson,
        "db_zone_count": int(db_zones["n"].iloc[0]),
    }


def main() -> None:
    """Render the hotspot dashboard."""
    data = load_data()
    source = data["source"]
    zones = data["zones"]
    zone_hour = data["zone_hour"]
    summary = data["summary"]
    forecasts = data["forecasts"]
    metrics = data["metrics"]
    geojson = data["geojson"]
    synthetic = bool(source.get("synthetic", False))

    st.set_page_config(page_title="Taxi Demand Hotspots — Sep 2026", layout="wide")
    st.title("Taxi Demand Hotspot Prediction")
    st.markdown(f"**Scope:** {SCOPE}")
    st.markdown(f"*{ATTRIBUTION}*")
    if synthetic:
        st.warning(
            "SYNTHETIC FALLBACK DATA — the live TLC fetch failed; "
            "all figures below are simulated (seed 42), not real trips."
        )

    zone_hour = zone_hour.copy()
    zone_hour["hour_dt"] = pd.to_datetime(zone_hour["hour"])
    busiest = zone_hour.loc[zone_hour["pickups"].idxmax()]
    busiest_dow = int(busiest["hour_dt"].day_of_week)
    busiest_hod = int(busiest["hour_dt"].hour)

    # --- Controls (sidebar) ---
    st.sidebar.header("Controls")
    day_name = st.sidebar.selectbox("Day of week", DOW_NAMES, index=busiest_dow)
    hour_of_day = st.sidebar.slider("Hour of day", 0, 23, value=busiest_hod)
    boroughs = sorted(zones["borough"].dropna().unique().tolist())
    picked_boroughs = st.sidebar.multiselect("Boroughs", boroughs, default=boroughs)
    top_n = st.sidebar.slider("Top-N zones highlighted on the map", 5, 20, value=10)
    method = st.sidebar.radio("Forecast method", ["seasonal_naive", "profile"], index=0)
    zone_options = summary["location_id"].tolist()
    default_zone = int(summary.iloc[0]["location_id"])
    picked_zone = st.sidebar.selectbox(
        "Zone for the forecast panel",
        zone_options,
        index=zone_options.index(default_zone),
    )

    dow = DOW_NAMES.index(day_name)
    if dow == 0:
        st.sidebar.info(
            "Monday slots include Labor Day (Mon Sep 7, flagged "
            "is_holiday=1, kept in the series — annotated, not excluded)."
        )

    # --- KPI row ---
    total_trips = int(zone_hour["pickups"].sum())
    flagged = zone_hour[(zone_hour["zscore"] >= 2.0) & (zone_hour["pickups"] >= 50)]
    hotspot_share = len(flagged) / (263 * 720) * 100
    city_metrics = metrics[metrics["location_id"] == "CITYWIDE"].set_index("method")
    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Total September pickups", f"{total_trips:,}")
    col2.metric("Ranked zones", "263")
    busiest_zone_name = summary[
        summary["location_id"] == int(busiest["location_id"])
    ].iloc[0]["zone"]
    col3.metric(
        "Busiest zone-hour",
        f"{int(busiest['pickups'])}",
        f"{busiest_zone_name} (zone {int(busiest['location_id'])})",
    )
    col4.metric("Hotspot zone-hours", f"{hotspot_share:.2f}%")
    col5.metric(
        "Test-week MAE",
        f"{float(city_metrics.loc['seasonal_naive', 'mae']):.0f} / "
        f"{float(city_metrics.loc['profile', 'mae']):.0f}",
    )

    # --- Hotspot map panel ---
    st.header("Hotspot map")
    slot = zone_hour[
        (zone_hour["dow"] == dow) & (zone_hour["hour_of_day"] == hour_of_day)
    ]
    slot_mean = (
        slot.groupby("location_id")["pickups"]
        .mean()
        .reset_index()
        .rename(columns={"pickups": "mean_pickups"})
    )
    slot_z = (
        slot.groupby("location_id")["zscore"]
        .max()
        .reset_index()
        .rename(columns={"zscore": "max_zscore"})
    )
    map_frame = (
        zones[zones["borough"].isin(picked_boroughs)]
        .merge(slot_mean, on="location_id", how="left")
        .merge(slot_z, on="location_id", how="left")
    )
    map_frame["mean_pickups"] = map_frame["mean_pickups"].fillna(0.0)
    map_frame["max_zscore"] = map_frame["max_zscore"].fillna(0.0)
    map_frame["is_top"] = (
        map_frame["mean_pickups"].rank(ascending=False, method="first") <= top_n
    )
    map_frame["hotspot"] = (map_frame["max_zscore"] >= 2.0) & (
        map_frame["mean_pickups"] >= 50
    )
    fig = px.choropleth(
        map_frame,
        geojson=geojson,
        locations="location_id",
        featureidkey="properties.LocationID",
        color="mean_pickups",
        color_continuous_scale="YlOrRd",
        hover_name="zone",
        hover_data={
            "borough": True,
            "mean_pickups": ":.1f",
            "max_zscore": ":.2f",
            "hotspot": True,
            "location_id": False,
        },
        title=(
            f"Mean pickups per {day_name} {hour_of_day:02d}:00 hour "
            f"(September 2026; markers = top-{top_n} zones)"
        ),
    )
    # Highlight the top-N zones with centroid markers (the plan's
    # map-highlight control): centroids computed from the GeoJSON rings.
    centroids: dict[int, tuple[float, float]] = {}
    for feature in geojson["features"]:
        geometry = feature["geometry"]
        rings: list[list[list[float]]] = []
        if geometry["type"] == "Polygon":
            rings = geometry["coordinates"]
        elif geometry["type"] == "MultiPolygon":
            rings = [ring for poly in geometry["coordinates"] for ring in poly]
        elif geometry["type"] == "Point":
            lon, lat = geometry["coordinates"]
            centroids[int(feature["properties"]["LocationID"])] = (lon, lat)
            continue
        xs = [c[0] for ring in rings for c in ring]
        ys = [c[1] for ring in rings for c in ring]
        if xs:
            centroids[int(feature["properties"]["LocationID"])] = (
                sum(xs) / len(xs),
                sum(ys) / len(ys),
            )
    top_frame = map_frame[map_frame["is_top"]].copy()
    top_frame["lon"] = top_frame["location_id"].map(
        lambda v: centroids.get(int(v), (0.0, 0.0))[0]
    )
    top_frame["lat"] = top_frame["location_id"].map(
        lambda v: centroids.get(int(v), (0.0, 0.0))[1]
    )
    top_frame = top_frame[(top_frame["lon"] != 0.0) & (top_frame["lat"] != 0.0)]
    fig.add_trace(
        go.Scattergeo(
            lon=top_frame["lon"],
            lat=top_frame["lat"],
            mode="markers",
            marker={
                "size": 10,
                "color": "black",
                "symbol": "circle-open",
                "line": {"width": 2},
            },
            hoverinfo="skip",
            showlegend=False,
        )
    )
    fig.update_geos(
        fitbounds="locations",
        showland=False,
        showcoastlines=False,
        showcountries=False,
        showframe=False,
    )
    fig.update_layout(height=600, margin={"l": 0, "r": 0, "t": 40, "b": 0})
    # Plotly's geo subplot fetches the world topojson from cdn.plot.ly
    # at render time; that fetch fails in offline/sandbox browsers and
    # then NO geo polygon draws at all (verified 2026-12-05). The file
    # is vendored in static/un/world_110m.json (served by Streamlit at
    # /app/static/) so the dashboard stays self-contained — the same
    # reason the plan chose choropleth over choropleth_mapbox.
    # Note: Plotly appends "world_110m.json" to topojsonURL, so the
    # base must end in "un/".
    st.plotly_chart(
        fig,
        width="stretch",
        config={"topojsonURL": "/app/static/un/"},
    )
    st.caption(
        "Choropleth of mean pickups for the selected hour-of-week slot "
        "(4–5 occurrences in September). Hover shows zone, borough, mean "
        "pickups, max z-score and the hotspot flag (z ≥ 2.0 and "
        "pickups ≥ 50). Zones 264/265 are excluded from ranking."
    )

    # --- Hourly forecast panel ---
    st.header("Hourly forecast — test week Sep 24–30")
    series_options = ["CITYWIDE"] + [str(z) for z in summary.head(20)["location_id"]]
    picked_series = st.selectbox(
        "Series",
        series_options,
        index=(
            series_options.index(str(picked_zone))
            if str(picked_zone) in series_options
            else 0
        ),
    )
    series = forecasts[forecasts["location_id"].astype(str) == picked_series].copy()
    series["hour_dt"] = pd.to_datetime(series["hour"])
    series = series.sort_values("hour_dt")
    pred_col = (
        "predicted_seasonal_naive"
        if method == "seasonal_naive"
        else "predicted_profile"
    )
    chart = pd.DataFrame(
        {
            "hour": series["hour_dt"],
            "Actual": series["actual"],
            "Forecast": series[pred_col],
        }
    ).set_index("hour")
    st.line_chart(chart)
    st.caption(
        f"Test-week actual vs {method} forecast for {picked_series} "
        f"(n = 168 hours). The flat-mean baseline is shown in the "
        f"metrics table below so the success bar is visible."
    )
    st.subheader("Forecast errors — top-20 zones + citywide")
    st.dataframe(
        metrics[
            [
                "location_id",
                "method",
                "mae",
                "rmse",
                "bias",
                "n_test_hours",
                "mean_hourly_pickups",
            ]
        ],
        width="stretch",
    )

    # --- Top-zones panel ---
    st.header("Top zones")
    st.image(
        str(ROOT / "outputs" / "charts" / "03_top_zones.png"),
        caption="Top-10 zones by total September pickups, with hotspot share.",
    )
    st.markdown(
        f"**Busiest zone-hour of the month:** {busiest_zone_name} "
        f"(zone {int(busiest['location_id'])}) at {busiest['hour']} with "
        f"{int(busiest['pickups'])} pickups."
    )

    # --- Methodology and limitations (always visible) ---
    st.header("Methodology and limitations")
    st.markdown("""
- **Unit:** zone-hour — one row per (pickup zone, floored pickup hour),
  zones 1–263, 720 hours of September 2026. A missing row means zero.
- **Hotspot rules:** a zone-hour is a hotspot when z-score ≥ 2.0 **and**
  pickups ≥ 50 (both required); per-zone forecast errors are only
  reported where mean hourly pickups ≥ 5.
- **Forecast backtest:** train Sep 1–23 (552 h), test Sep 24–30
  (168 h). Seasonal naive = same hour last week; hour-of-week profile
  = training mean for the slot (3 observations); flat hourly mean is
  the baseline. Seasonal naive beats the flat baseline on citywide
  test-week MAE (see the metrics table).
- **Labor Day (Mon Sep 7):** kept in the series, lags and profile
  means, flagged is_holiday=1 — annotated, not excluded. Sep 14
  forecasts inherit the holiday dip, so Sep 14 errors run larger.
- **Limits:** one month only; yellow taxi only; no GPS in the data, so
  the map is a zone choropleth, not a point map; thin zones are
  excluded from per-zone errors; the forecast is a one-week backtest,
  not a live prediction.
        """)
    st.markdown(f"*{ATTRIBUTION}*")
    st.markdown(f"*{DISCLAIMER}*")


if __name__ == "__main__":
    main()
