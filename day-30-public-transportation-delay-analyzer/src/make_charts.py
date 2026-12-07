"""Day 30 — chart builders (exactly 4 charts, plan.md §6).

All charts are matplotlib, labelled axes with units in minutes, title +
source line ("MBTA V3 API, morning snapshot 2026-12-07"), legible at
README width (>= 1000 px wide, no clipped labels). ``make_all_charts``
reads only ``data/processed/*.csv`` and writes exactly the 4 files.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

SOURCE_LINE = "Source: MBTA V3 API, morning snapshot 2026-12-07 (America/New_York)"
TITLE_DATE = "2026-12-07 morning"

ROUTE_COLORS: dict[str, str] = {
    "Red": "#DA291C",
    "Orange": "#ED8B00",
    "Blue": "#003DA5",
    "Green-B": "#00843D",
    "Green-C": "#00843D",
    "Green-D": "#00843D",
    "Green-E": "#00843D",
    "Mattapan": "#DA291C",
}


def _route_color(route: str) -> str:
    return ROUTE_COLORS.get(route, "#555555")


def _save(fig: plt.Figure, out: Path) -> Path:
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return out


def chart_route_scorecard(scorecard: pd.DataFrame, out: Path) -> Path:
    """Horizontal bar chart of reliability score by route, best -> worst."""
    fig, ax = plt.subplots(figsize=(10, 5.5))
    if scorecard.empty:
        ax.text(0.5, 0.5, "No data", ha="center", va="center")
        ax.set_title(f"Reliability score by route — {TITLE_DATE}")
        return _save(fig, out)
    ordered = scorecard.sort_values("reliability_score", ascending=True)
    colors = [_route_color(r) for r in ordered["route"]]
    ax.barh(ordered["route"], ordered["reliability_score"], color=colors)
    ax.set_xlim(0, 100)
    ax.set_xlabel("Reliability score (0–100)")
    ax.set_ylabel("Route")
    ax.set_title(f"MBTA reliability score by route — {TITLE_DATE}")
    for i, (_, row) in enumerate(ordered.iterrows()):
        label = (
            f"{row['reliability_score']:.1f}  ·  on-time {row['on_time_pct']:.0f}%  ·  "
            f"mean {row['mean_delay_min']:+.1f} min"
        )
        if row["reliability_score"] >= 75:
            # Long bar: annotate inside it so the label is never clipped.
            ax.text(
                row["reliability_score"] - 1,
                i,
                label,
                va="center",
                ha="right",
                fontsize=9,
                color="white",
                fontweight="bold",
            )
        else:
            ax.text(
                row["reliability_score"] + 1,
                i,
                label,
                va="center",
                fontsize=9,
            )
    fig.text(0.01, -0.01, SOURCE_LINE, fontsize=8, color="#555555")
    fig.tight_layout()
    return _save(fig, out)


def chart_delay_distribution(df: pd.DataFrame, out: Path) -> Path:
    """Delay distribution by route (boxplots), on-time window shaded."""
    fig, ax = plt.subplots(figsize=(10, 5.5))
    usable = df.dropna(subset=["delay_minutes"])
    if usable.empty:
        ax.text(0.5, 0.5, "No data", ha="center", va="center")
        ax.set_title(f"Delay distribution by route — {TITLE_DATE}")
        return _save(fig, out)
    routes = sorted(usable["route"].dropna().unique())
    data = [
        usable.loc[usable["route"] == r, "delay_minutes"].to_numpy() for r in routes
    ]
    ax.axhspan(-1, 5, color="#2ca02c", alpha=0.15, label="On-time window (−1…+5 min)")
    ax.boxplot(data, tick_labels=routes, showfliers=False)
    ax.axhline(0, color="#333333", linewidth=0.8)
    ax.set_ylabel("Delay (minutes; > 0 = late)")
    ax.set_xlabel("Route")
    ax.set_title(f"Delay distribution by route — {TITLE_DATE}")
    ax.legend(fontsize=9, loc="upper left")
    fig.text(0.01, -0.01, SOURCE_LINE, fontsize=8, color="#555555")
    fig.tight_layout()
    return _save(fig, out)


def chart_hourly_profile(hourly: pd.DataFrame, out: Path) -> Path:
    """Mean delay (bars) and on-time % (line) by scheduled hour bin."""
    fig, ax1 = plt.subplots(figsize=(10, 5.5))
    if hourly.empty:
        ax1.text(0.5, 0.5, "No data", ha="center", va="center")
        ax1.set_title(f"Delay by time of day — {TITLE_DATE}")
        return _save(fig, out)
    hours = hourly["scheduled_hour"].to_numpy()
    labels = [f"{int(h):02d}:00" for h in hours]
    ax1.bar(
        labels,
        hourly["mean_delay_min"],
        color="#1f77b4",
        label="Mean delay (min)",
    )
    ax1.axhline(0, color="#333333", linewidth=0.8)
    ax1.set_ylabel("Mean delay (minutes)")
    ax1.set_xlabel("Scheduled hour (America/New_York)")
    ax1.set_title(f"Delay by time of day — {TITLE_DATE} (morning sample)")
    ax2 = ax1.twinx()
    ax2.plot(
        labels,
        hourly["on_time_pct"],
        color="#d62728",
        marker="o",
        label="On-time %",
    )
    ax2.set_ylabel("On-time %")
    ax2.set_ylim(0, 100)
    ax1.legend(loc="upper left", fontsize=9)
    ax2.legend(loc="upper right", fontsize=9)
    fig.text(0.01, -0.01, SOURCE_LINE, fontsize=8, color="#555555")
    fig.tight_layout()
    return _save(fig, out)


def chart_stop_map(stop_summary: pd.DataFrame, out: Path) -> Path:
    """GIS scatter map of stops (lon × lat), coloured/sized by mean delay."""
    fig, ax = plt.subplots(figsize=(10, 6.5))
    usable = stop_summary.dropna(subset=["latitude", "longitude"])
    if usable.empty:
        ax.text(0.5, 0.5, "No stop coordinates", ha="center", va="center")
        ax.set_title(f"Stop mean delay map — {TITLE_DATE}")
        return _save(fig, out)
    sizes = 20 + 12 * np.clip(usable["mean_delay_min"].abs(), 0, 15)
    scatter = ax.scatter(
        usable["longitude"],
        usable["latitude"],
        c=usable["mean_delay_min"],
        s=sizes,
        cmap="RdYlGn_r",
        vmin=-2,
        vmax=10,
        edgecolors="#333333",
        linewidths=0.4,
        alpha=0.85,
    )
    cbar = fig.colorbar(scatter, ax=ax, shrink=0.8)
    cbar.set_label("Mean delay (minutes; > 0 = late)")
    worst = usable.sort_values("mean_delay_min", ascending=False).head(10)
    for _, row in worst.iterrows():
        name = str(row["stop_name"]) if row["stop_name"] else str(row["stop_id"])
        ax.annotate(
            name,
            (row["longitude"], row["latitude"]),
            fontsize=7,
            xytext=(3, 3),
            textcoords="offset points",
        )
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.set_title(f"Mean delay by stop — Boston, {TITLE_DATE} (worst 10 labelled)")
    ax.set_aspect("equal", adjustable="datalim")
    fig.text(0.01, -0.01, SOURCE_LINE, fontsize=8, color="#555555")
    fig.tight_layout()
    return _save(fig, out)


def make_all_charts(processed_dir: Path, charts_dir: Path) -> list[Path]:
    """Build all 4 charts from ``data/processed/*.csv`` only."""
    processed_dir = Path(processed_dir)
    charts_dir = Path(charts_dir)
    scorecard = pd.read_csv(processed_dir / "route_scorecard.csv")
    predictions = pd.read_csv(processed_dir / "predictions.csv")
    hourly = pd.read_csv(processed_dir / "hourly_summary.csv")
    stop_summary = pd.read_csv(processed_dir / "stop_summary.csv")
    return [
        chart_route_scorecard(scorecard, charts_dir / "01_route_scorecard.png"),
        chart_delay_distribution(predictions, charts_dir / "02_delay_distribution.png"),
        chart_hourly_profile(hourly, charts_dir / "03_hourly_profile.png"),
        chart_stop_map(stop_summary, charts_dir / "04_stop_map.png"),
    ]
