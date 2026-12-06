"""Day 29 — draw the 5 charts from the processed CSVs only.

Reads ``data/processed/*.csv`` (+ ``borough_geo.json`` for chart 01
when present) and ``data/data_source.json`` (window + synthetic flag).
Static charts use matplotlib; every chart is 1280 px wide. When the
data is synthetic, every chart carries a visible SYNTHETIC DATA banner.
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
CHARTS = ROOT / "outputs" / "charts"

DPI = 100
WIDTH_PX = 1280
COLORS = {
    "weekday": "#1f77b4",
    "weekend": "#ff7f0e",
    "injured": "#2ca02c",
    "killed": "#d62728",
    "hotspot": "#d62728",
    "cell": "#1f77b4",
}


def _load_source() -> dict:
    source: dict = json.loads((ROOT / "data" / "data_source.json").read_text())
    return source


def _banner(fig: plt.Figure, synthetic: bool) -> None:
    if synthetic:
        fig.suptitle(
            "SYNTHETIC DATA — live API unreachable at build time",
            fontsize=11,
            color="#d62728",
            fontweight="bold",
        )


def _save(fig: plt.Figure, name: str) -> None:
    CHARTS.mkdir(parents=True, exist_ok=True)
    fig.savefig(CHARTS / name, dpi=DPI)
    plt.close(fig)


def _figsize(height_in: float) -> tuple[float, float]:
    return (WIDTH_PX / DPI, height_in)


def chart_hotspot_map(source: dict) -> None:
    """01 — grid-cell crash map with borough outlines when available."""
    cells = pd.read_csv(PROCESSED / "hotspot_cells.csv")
    hotspots = cells[cells["is_hotspot"] == 1]
    top10 = cells.head(10)
    fig, ax = plt.subplots(figsize=_figsize(7.2))
    geo_path = PROCESSED / "borough_geo.json"
    if geo_path.exists():
        geojson = json.loads(geo_path.read_text())
        for feature in geojson["features"]:
            for polygon in feature["geometry"]["coordinates"]:
                for ring in polygon:
                    xs = [pt[0] for pt in ring]
                    ys = [pt[1] for pt in ring]
                    ax.plot(xs, ys, color="#888888", linewidth=0.7, alpha=0.8)
    scatter = ax.scatter(
        cells["cell_lon"],
        cells["cell_lat"],
        s=cells["crashes"] * 2.0,
        c=cells["crashes"],
        cmap="YlOrRd",
        alpha=0.7,
        edgecolors="none",
    )
    ax.scatter(
        top10["cell_lon"],
        top10["cell_lat"],
        s=top10["crashes"] * 2.0 + 60,
        facecolors="none",
        edgecolors=COLORS["hotspot"],
        linewidths=1.6,
        label="Top-10 hotspot cells",
    )
    offsets = [
        (6, 4),
        (-4, 8),
        (6, -14),
        (-8, 6),
        (6, 4),
        (-4, -14),
        (6, 4),
        (-8, 6),
        (6, -14),
        (-4, 6),
    ]
    for row, (dx, dy) in zip(top10.itertuples(), offsets):
        label = (
            row.top_street
            if row.top_street
            else f"({row.cell_lat:.2f}, {row.cell_lon:.2f})"
        )
        ax.annotate(
            label,
            (row.cell_lon, row.cell_lat),
            fontsize=7,
            ha="left" if dx >= 0 else "right",
            va="bottom" if dy >= 0 else "top",
            xytext=(dx, dy),
            textcoords="offset points",
            bbox={
                "facecolor": "white",
                "alpha": 0.75,
                "edgecolor": "none",
                "pad": 1.2,
            },
        )
    fig.colorbar(scatter, ax=ax, label="Crashes per cell")
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.set_title(
        f"Crash hotspot map — {source['window_start']} to {source['window_end']}\n"
        f"({len(cells):,} populated cells, {int(hotspots['is_hotspot'].sum())} hotspots; "
        f"top cell: {int(top10.iloc[0]['crashes'])} crashes)",
        fontsize=11,
    )
    from matplotlib.lines import Line2D

    ax.legend(
        handles=[
            Line2D(
                [0],
                [0],
                marker="o",
                color="w",
                markerfacecolor="none",
                markeredgecolor=COLORS["hotspot"],
                markeredgewidth=1.6,
                markersize=10,
                label="Top-10 hotspot cells",
            )
        ],
        loc="lower left",
        fontsize=8,
    )
    ax.set_aspect("equal", adjustable="box")
    _banner(fig, bool(source.get("synthetic")))
    fig.tight_layout()
    _save(fig, "01_hotspot_map.png")


def chart_hourly_profile(source: dict) -> None:
    """02 — hourly profile (weekday vs weekend) + day-of-week bars."""
    hourly = pd.read_csv(PROCESSED / "hourly_counts.csv")
    dow = pd.read_csv(PROCESSED / "dow_counts.csv")
    total = int(hourly["crashes"].sum())
    weekday = hourly[hourly["is_weekend"] == 0].sort_values("hour_of_day")
    weekend = hourly[hourly["is_weekend"] == 1].sort_values("hour_of_day")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=_figsize(4.8))
    ax1.plot(
        weekday["hour_of_day"],
        weekday["crashes"],
        marker="o",
        color=COLORS["weekday"],
        label="Weekday",
    )
    ax1.plot(
        weekend["hour_of_day"],
        weekend["crashes"],
        marker="o",
        color=COLORS["weekend"],
        label="Weekend",
    )
    peak_hour = int(hourly.groupby("hour_of_day")["crashes"].sum().idxmax())
    peak_n = int(hourly.groupby("hour_of_day")["crashes"].sum().max())
    peak_weekday = int(
        weekday.loc[weekday["hour_of_day"] == peak_hour, "crashes"].iloc[0]
    )
    ax1.axvline(peak_hour, color="grey", linestyle="--", linewidth=0.8)
    ax1.annotate(
        f"Peak {peak_hour}:00\n({peak_n:,} crashes)",
        (peak_hour, peak_weekday),
        fontsize=8,
        ha="right",
        va="center",
        xytext=(-12, 0),
        textcoords="offset points",
    )
    ax1.set_xlabel("Hour of day")
    ax1.set_ylabel("Crashes")
    ax1.set_title(f"Crashes by hour (n = {total:,})")
    ax1.legend(fontsize=8, loc="upper left")
    ax1.set_xticks(range(0, 24, 3))
    peak_dow = dow.loc[dow["crashes"].idxmax(), "day_name"]
    ax2.bar(
        dow["day_name"].str[:3],
        dow["crashes"],
        color=[
            COLORS["hotspot"] if d == peak_dow else COLORS["cell"]
            for d in dow["day_name"]
        ],
    )
    ax2.set_xlabel("Day of week")
    ax2.set_ylabel("Crashes")
    ax2.set_title(f"Crashes by day of week — peak: {peak_dow} (n = {total:,})")
    fig.suptitle("When do crashes happen?")
    _banner(fig, bool(source.get("synthetic")))
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    _save(fig, "02_hourly_profile.png")


def chart_monthly_trend(source: dict) -> None:
    """03 — monthly crash trend + monthly injured/killed."""
    monthly = pd.read_csv(PROCESSED / "monthly_counts.csv")
    total = int(monthly["crashes"].sum())
    worst = monthly.loc[monthly["crashes"].idxmax()]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=_figsize(4.8))
    ax1.bar(monthly["month"], monthly["crashes"], color=COLORS["cell"], alpha=0.8)
    ax1.plot(monthly["month"], monthly["crashes"], color=COLORS["hotspot"], marker="o")
    ax1.set_ylim(0, int(monthly["crashes"].max()) * 1.18)
    ax1.annotate(
        f"Worst: {worst['month']}\n({int(worst['crashes']):,} crashes)",
        (worst["month"], int(worst["crashes"])),
        fontsize=8,
        ha="center",
        va="bottom",
        xytext=(0, 6),
        textcoords="offset points",
    )
    ax1.set_xlabel("Month")
    ax1.set_ylabel("Crashes")
    ax1.set_title(f"Crashes per month (n = {total:,})")
    ax1.tick_params(axis="x", rotation=45)
    ax2.plot(
        monthly["month"],
        monthly["persons_injured"],
        marker="o",
        color=COLORS["injured"],
        label="Persons injured",
    )
    ax2.plot(
        monthly["month"],
        monthly["persons_killed"],
        marker="o",
        color=COLORS["killed"],
        label="Persons killed",
    )
    ax2.set_xlabel("Month")
    ax2.set_ylabel("Persons")
    ax2.set_title("Persons injured and killed per month")
    ax2.legend(fontsize=8)
    ax2.tick_params(axis="x", rotation=45)
    fig.suptitle("Monthly trend over the 12-month window")
    _banner(fig, bool(source.get("synthetic")))
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    _save(fig, "03_monthly_trend.png")


def chart_factors(source: dict) -> None:
    """04 — top-10 contributing factors + top-10 vehicle types."""
    factors = pd.read_csv(PROCESSED / "factors.csv")
    vehicles = pd.read_csv(PROCESSED / "vehicles.csv")
    total = int(pd.read_csv(PROCESSED / "monthly_counts.csv")["crashes"].sum())
    unknown_share = source["unspecified_factor_share_pct"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=_figsize(5.4))
    ax1.barh(
        factors["factor"][::-1],
        factors["crashes"][::-1],
        color=COLORS["cell"],
    )
    ax1.set_xlabel("Crashes")
    ax1.set_title(
        f"Top-10 contributing factors (n = {total:,})\n"
        f"Unknown factor share: {unknown_share:.1f}% — not ranked as a cause"
    )
    ax2.barh(
        vehicles["vehicle_type"][::-1],
        vehicles["crashes"][::-1],
        color=COLORS["weekend"],
    )
    ax2.set_xlabel("Crashes")
    ax2.set_title(f"Top-10 vehicle types (n = {total:,})")
    fig.suptitle("What context drives the crashes?")
    _banner(fig, bool(source.get("synthetic")))
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    _save(fig, "04_contributing_factors.png")


def chart_top_streets(source: dict) -> None:
    """05 — top-10 streets by crash count, with borough + severity."""
    streets = pd.read_csv(PROCESSED / "top_streets.csv")
    total = int(pd.read_csv(PROCESSED / "monthly_counts.csv")["crashes"].sum())
    fig, ax = plt.subplots(figsize=_figsize(6.0))
    labels = [f"{row.on_street_name} ({row.borough})" for row in streets.itertuples()]
    ax.barh(labels[::-1], streets["crashes"][::-1], color=COLORS["cell"])
    ax.set_xlim(0, int(streets["crashes"].max()) * 1.5)
    for i, row in enumerate(streets.itertuples()):
        ax.text(
            int(row.crashes) + 30,
            len(streets) - 1 - i,
            f"{int(row.crashes):,} crashes · {int(row.persons_injured)} injured · "
            f"{int(row.persons_killed)} killed",
            va="center",
            fontsize=8,
        )
    ax.set_xlabel("Crashes")
    ax.set_title(f"Top-10 streets by crash count (n = {total:,} crashes in window)")
    _banner(fig, bool(source.get("synthetic")))
    fig.tight_layout()
    _save(fig, "05_top_streets.png")


def main() -> None:
    """Draw all five charts from the processed CSVs."""
    source = _load_source()
    chart_hotspot_map(source)
    chart_hourly_profile(source)
    chart_monthly_trend(source)
    chart_factors(source)
    chart_top_streets(source)
    print("Charts written to outputs/charts/")


if __name__ == "__main__":
    main()
