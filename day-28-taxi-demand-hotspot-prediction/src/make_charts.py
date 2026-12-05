"""Day 28 — Taxi Demand Hotspot Prediction: chart builder.

Draws the 4 charts from the processed CSVs (+ the GeoJSON for chart
01) only, to scale, legible, 1280 px wide. Every rate/count is shown
with its n. Run as ``python -m src.make_charts`` from the day folder.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib import pyplot as plt
from matplotlib.collections import PolyCollection

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
CHARTS = ROOT / "outputs" / "charts"

WIDTH_PX = 1280
DPI = 100

plt.rcParams.update(
    {
        "font.size": 11,
        "axes.titlesize": 13,
        "axes.labelsize": 11,
        "figure.dpi": DPI,
    }
)


def _save(fig: plt.Figure, out: Path) -> Path:
    """Save a figure to ``out`` (creating the parent dir if needed)."""
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=DPI)
    plt.close(fig)
    return out


def _figsize(height_px: int) -> tuple[float, float]:
    return (WIDTH_PX / DPI, height_px / DPI)


def chart_hotspot_map(
    zone_hour: pd.DataFrame, summary: pd.DataFrame, geojson: dict, out: Path
) -> Path:
    """01 — zone choropleth of pickups for the busiest hour of the month.

    The busiest zone-hour overall sets the hour; the top-10 zones by
    pickups in that hour are outlined. Geometry comes from the derived
    GeoJSON (already WGS84 lon/lat, simplified).
    """
    busiest = zone_hour.loc[zone_hour["pickups"].idxmax()]
    hour = str(busiest["hour"])
    hour_frame = zone_hour[zone_hour["hour"] == hour].set_index("location_id")
    top10 = set(
        hour_frame.sort_values("pickups", ascending=False).head(10).index.tolist()
    )
    values = hour_frame["pickups"]
    vmax = float(values.max()) if len(values) else 1.0

    fig, ax = plt.subplots(figsize=_figsize(720))
    for feature in geojson["features"]:
        location_id = int(feature["properties"]["LocationID"])
        geometry = feature["geometry"]
        rings: list[list[list[float]]] = []
        if geometry["type"] == "Polygon":
            rings = geometry["coordinates"]
        elif geometry["type"] == "MultiPolygon":
            rings = [ring for poly in geometry["coordinates"] for ring in poly]
        elif geometry["type"] == "Point":
            lon, lat = geometry["coordinates"]
            ax.plot(lon, lat, "o", color="#d73027", markersize=4)
            continue
        if not rings:
            continue
        pickups = float(values.get(location_id, 0.0))
        color = plt.cm.YlOrRd(pickups / vmax if vmax else 0.0)
        coll = PolyCollection(
            rings,
            facecolor=color,
            edgecolor="#7f0000" if location_id in top10 else "#666666",
            linewidth=1.2 if location_id in top10 else 0.3,
        )
        ax.add_collection(coll)
    ax.autoscale_view()
    ax.set_aspect("equal")
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    sm = plt.cm.ScalarMappable(cmap="YlOrRd", norm=plt.Normalize(0, vmax))
    fig.colorbar(sm, ax=ax, label="Pickups in the hour")
    busiest_zone = summary[summary["location_id"] == int(busiest["location_id"])].iloc[
        0
    ]
    ax.set_title(
        f"Hotspot map — busiest hour {hour}\n"
        f"Busiest zone-hour: {busiest_zone['zone']} "
        f"({int(busiest['location_id'])}) with {int(busiest['pickups'])} "
        f"pickups; 263 zones; top-10 zones outlined in red"
    )
    fig.tight_layout()
    return _save(fig, out)


def chart_hourly_profile(zone_hour: pd.DataFrame, out: Path) -> Path:
    """02 — weekday-vs-weekend hourly curves + 7x24 hour-of-week heatmap.

    Citywide totals by hour of day, split weekday vs weekend (panel
    a), and mean citywide pickups by (day of week, hour) (panel b).
    Labor Day (Mon Sep 7) is annotated.
    """
    frame = zone_hour.copy()
    frame["hour"] = pd.to_datetime(frame["hour"])
    frame["date"] = frame["hour"].dt.date
    citywide = frame.groupby("hour")["pickups"].sum().reset_index()
    citywide["dow"] = citywide["hour"].dt.day_of_week
    citywide["hod"] = citywide["hour"].dt.hour
    citywide["is_weekend"] = (citywide["dow"] >= 5).astype(int)
    # Mean citywide pickups per hour-of-day, weekday vs weekend.
    prof = (
        citywide.groupby(["is_weekend", "hod"])["pickups"]
        .mean()
        .unstack(0)
        .reindex(range(24))
    )
    heat = (
        citywide.groupby(["dow", "hod"])["pickups"]
        .mean()
        .unstack(0)
        .T.reindex(range(7))
    )

    fig, (ax_a, ax_b) = plt.subplots(2, 1, figsize=_figsize(900))
    ax_a.plot(range(24), prof[0], marker="o", label="Weekday (Mon-Fri, n=22 days)")
    ax_a.plot(range(24), prof[1], marker="s", label="Weekend (Sat-Sun, n=8 days)")
    ax_a.set_xlabel("Hour of day")
    ax_a.set_ylabel("Mean citywide pickups / hour")
    total_trips = int(zone_hour["pickups"].sum())
    ax_a.set_title(
        "Hourly profile — citywide pickups by hour of day "
        f"(September 2026, {total_trips:,} trips)"
    )
    ax_a.legend()
    ax_a.grid(alpha=0.3)
    im = ax_b.imshow(heat.values, aspect="auto", cmap="YlOrRd")
    ax_b.set_xticks(range(24))
    ax_b.set_xticklabels(range(24))
    ax_b.set_yticks(range(7))
    ax_b.set_yticklabels(["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"])
    ax_b.set_xlabel("Hour of day")
    ax_b.set_ylabel("Day of week")
    ax_b.set_title(
        "Hour-of-week heatmap — mean citywide pickups "
        "(Mon Sep 7 = Labor Day, annotated not excluded)"
    )
    fig.colorbar(im, ax=ax_b, label="Mean pickups / hour")
    fig.tight_layout()
    return _save(fig, out)


def chart_top_zones(summary: pd.DataFrame, out: Path) -> Path:
    """03 — top-10 zones by total September pickups + hotspot share."""
    top = summary.head(10).copy()
    total_trips = int(summary["total_pickups"].sum())
    labels = [f"{row['zone']} ({int(row['location_id'])})" for _, row in top.iterrows()]
    fig, ax = plt.subplots(figsize=_figsize(640))
    bars = ax.barh(labels[::-1], top["total_pickups"][::-1], color="#2c7fb8")
    for bar, (_, row) in zip(bars, top.iloc[::-1].iterrows()):
        ax.text(
            bar.get_width() + 2000,
            bar.get_y() + bar.get_height() / 2,
            f"{int(row['total_pickups']):,} trips · "
            f"{row['hotspot_share_pct']:.2f}% hotspot "
            f"({int(row['hotspot_hours'])} h)",
            va="center",
        )
    ax.set_xlabel("Total September pickups")
    ax.set_title(f"Top-10 zones by total September pickups (n = {total_trips:,} trips)")
    ax.set_xlim(0, 250_000)
    fig.tight_layout()
    return _save(fig, out)


def chart_forecast(forecasts: pd.DataFrame, metrics: pd.DataFrame, out: Path) -> Path:
    """04 — test-week actual vs forecasts (citywide) + per-zone MAE bars."""
    city = forecasts[forecasts["location_id"] == "CITYWIDE"].copy()
    city["hour"] = pd.to_datetime(city["hour"])
    city = city.sort_values("hour")
    city_metrics = metrics[metrics["location_id"] == "CITYWIDE"].set_index("method")
    sn_mae = float(city_metrics.loc["seasonal_naive", "mae"])
    prof_mae = float(city_metrics.loc["profile", "mae"])
    flat_mae = float(city_metrics.loc["flat_mean", "mae"])

    # metrics.csv is ordered by volume rank (top-20 zones, then citywide):
    # take the first 10 distinct non-citywide series, in file order.
    ordered_ids: list = []
    for value in metrics["location_id"]:
        if value != "CITYWIDE" and value not in ordered_ids:
            ordered_ids.append(value)
    top10_ids = ordered_ids[:10]
    sn = metrics[metrics["method"] == "seasonal_naive"].set_index("location_id")
    prof = metrics[metrics["method"] == "profile"].set_index("location_id")
    mae_sn = sn.loc[top10_ids, "mae"]
    mae_prof = prof.loc[top10_ids, "mae"]
    labels = [str(v) for v in top10_ids]

    fig, (ax_a, ax_b) = plt.subplots(2, 1, figsize=_figsize(900))
    ax_a.plot(
        city["hour"], city["actual"], label="Actual", color="black", linewidth=1.2
    )
    ax_a.plot(
        city["hour"],
        city["predicted_seasonal_naive"],
        label=f"Seasonal naive (MAE {sn_mae:.0f})",
        color="#2c7fb8",
        linewidth=1,
    )
    ax_a.plot(
        city["hour"],
        city["predicted_profile"],
        label=f"Hour-of-week profile (MAE {prof_mae:.0f})",
        color="#d73027",
        linewidth=1,
    )
    flat_value = float(city_metrics.loc["flat_mean", "mean_hourly_pickups"])
    ax_a.axhline(
        flat_value,
        color="grey",
        linestyle="--",
        linewidth=1,
        label=f"Flat-mean baseline (MAE {flat_mae:.0f})",
    )
    ax_a.set_ylabel("Citywide pickups / hour")
    ax_a.set_title("Test week Sep 24-30 — citywide actual vs forecasts (n = 168 hours)")
    ax_a.legend(fontsize=9)
    ax_a.grid(alpha=0.3)
    x = np.arange(len(labels))
    width = 0.38
    ax_b.bar(x - width / 2, mae_sn.values, width, label="Seasonal naive")
    ax_b.bar(x + width / 2, mae_prof.values, width, label="Profile")
    ax_b.set_xticks(x)
    ax_b.set_xticklabels(labels)
    ax_b.set_xlabel("Zone (location_id, top-10 by volume)")
    ax_b.set_ylabel("Test-week MAE (pickups / hour)")
    ax_b.set_title("Per-zone MAE, top-10 zones by volume (n = 168 test hours each)")
    ax_b.legend()
    ax_b.grid(alpha=0.3, axis="y")
    fig.tight_layout()
    return _save(fig, out)


def main() -> None:
    """Build all 4 charts from the processed files."""
    zone_hour = pd.read_csv(PROCESSED / "zone_hour.csv")
    summary = pd.read_csv(PROCESSED / "hotspot_summary.csv")
    forecasts = pd.read_csv(PROCESSED / "forecasts.csv")
    metrics = pd.read_csv(PROCESSED / "metrics.csv")
    geojson = json.loads((PROCESSED / "zone_geo.json").read_text())
    chart_hotspot_map(zone_hour, summary, geojson, CHARTS / "01_hotspot_map.png")
    chart_hourly_profile(zone_hour, CHARTS / "02_hourly_profile.png")
    chart_top_zones(summary, CHARTS / "03_top_zones.png")
    chart_forecast(forecasts, metrics, CHARTS / "04_forecast.png")
    print("charts written to", CHARTS)


if __name__ == "__main__":
    main()
