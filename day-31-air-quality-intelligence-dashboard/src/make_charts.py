"""Day 31 — chart builders (exactly 4 charts, plan.md §6).

All charts are matplotlib, labelled axes with units in µg/m³ / AQI
points / %, title + source line ("EPA AirData, daily PM2.5 2023–2024"),
legible at README width (>= 1000 px wide, no clipped labels).
``make_all_charts`` reads only ``data/processed/*.csv`` and writes
exactly the 4 files. Map rule (Day 7 lesson): matplotlib scatter on
lat/lon axes only — no Plotly geo, no CDN topojson, no external basemap.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

SOURCE_LINE = "Source: EPA AirData, daily PM2.5 2023–2024"
TITLE_WINDOW = "2023–2024"

CATEGORY_COLORS: dict[str, str] = {
    "Good": "#2ca02c",
    "Moderate": "#ffbf00",
    "USG": "#ff7f0e",
    "Unhealthy": "#d62728",
    "Very Unhealthy": "#9467bd",
    "Hazardous": "#7f0000",
}
CATEGORY_ORDER: list[str] = [
    "Good",
    "Moderate",
    "USG",
    "Unhealthy",
    "Very Unhealthy",
    "Hazardous",
]
# Sites below this coverage are drawn with a distinct hollow marker on the
# map: low coverage is a data-quality fact, not a clean-air fact.
LOW_COVERAGE_PCT = 95.0


def _save(fig: plt.Figure, out: Path) -> Path:
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return out


def chart_site_ranking(scorecard: pd.DataFrame, out: Path) -> Path:
    """Horizontal bars: annual mean PM2.5 by site, dirtiest → cleanest."""
    fig, ax = plt.subplots(figsize=(10, 6))
    if scorecard.empty:
        ax.text(0.5, 0.5, "No data", ha="center", va="center")
        ax.set_title(f"Annual mean PM2.5 by site — {TITLE_WINDOW}")
        return _save(fig, out)
    ordered = scorecard.sort_values("mean_pm25", ascending=True)
    colors = plt.cm.RdYlGn_r(
        np.linspace(0.15, 0.85, len(ordered)) if len(ordered) > 1 else [0.5]
    )
    ax.barh(ordered["city"], ordered["mean_pm25"], color=colors)
    ax.set_xlabel("Annual mean PM2.5 (µg/m³, observed days only)")
    ax.set_ylabel("Site (city)")
    ax.set_title(f"Annual mean PM2.5 by site — California, {TITLE_WINDOW}")
    for i, (_, row) in enumerate(ordered.iterrows()):
        label = (
            f"{row['mean_pm25']:.2f} µg/m³  ·  mean AQI {row['mean_aqi']:.0f}  ·  "
            f"coverage {row['coverage_pct']:.0f}% (n={int(row['observed_days'])})"
        )
        ax.text(row["mean_pm25"] + 0.2, i, label, va="center", fontsize=8)
    ax.set_xlim(0, float(ordered["mean_pm25"].max()) * 1.75)
    fig.text(0.01, -0.01, SOURCE_LINE, fontsize=8, color="#555555")
    fig.tight_layout()
    return _save(fig, out)


def chart_monthly_seasonal(monthly: pd.DataFrame, out: Path) -> Path:
    """Monthly mean PM2.5, pooled across sites, 2023 vs 2024 as two lines.

    The year split is shown, never averaged away; winter (Dec–Feb) and
    summer (Jun–Aug) bands are shaded.
    """
    fig, ax = plt.subplots(figsize=(10, 5.5))
    split = monthly[monthly["year"] != "pooled"].copy()
    if split.empty:
        ax.text(0.5, 0.5, "No data", ha="center", va="center")
        ax.set_title(f"Monthly mean PM2.5 — {TITLE_WINDOW}")
        return _save(fig, out)
    split["year"] = split["year"].astype(int)
    pooled = (
        split.groupby(["year", "month"])
        .apply(
            lambda g: pd.Series(
                {"mean_pm25": float(np.average(g["mean_pm25"], weights=g["n"]))}
            ),
            include_groups=False,
        )
        .reset_index()
    )
    months = list(range(1, 13))
    month_labels = [
        "Jan",
        "Feb",
        "Mar",
        "Apr",
        "May",
        "Jun",
        "Jul",
        "Aug",
        "Sep",
        "Oct",
        "Nov",
        "Dec",
    ]
    for year, color in ((2023, "#1f77b4"), (2024, "#d62728")):
        series = pooled[pooled["year"] == year].set_index("month")["mean_pm25"]
        ax.plot(
            months,
            [series.get(m, float("nan")) for m in months],
            marker="o",
            color=color,
            label=f"{year}",
        )
    ax.axvspan(0.5, 2.5, color="#1f77b4", alpha=0.08, label="Winter (Dec–Feb)")
    ax.axvspan(11.5, 12.5, color="#1f77b4", alpha=0.08)
    ax.axvspan(5.5, 8.5, color="#ff7f0e", alpha=0.10, label="Summer (Jun–Aug)")
    ax.set_xticks(months)
    ax.set_xticklabels(month_labels)
    ax.set_ylabel("Monthly mean PM2.5 (µg/m³, pooled across sites)")
    ax.set_xlabel("Month")
    ax.set_title(
        f"Seasonal profile — monthly mean PM2.5, pooled across sites, {TITLE_WINDOW}"
    )
    ax.legend(fontsize=9, loc="upper right")
    fig.text(0.01, -0.01, SOURCE_LINE, fontsize=8, color="#555555")
    fig.tight_layout()
    return _save(fig, out)


def chart_aqi_category_share(category_summary: pd.DataFrame, out: Path) -> Path:
    """Stacked horizontal bars: share of observed days per AQI category.

    Sites ranked by USG-or-worse share (descending); n annotated per site.
    """
    fig, ax = plt.subplots(figsize=(10, 6))
    if category_summary.empty:
        ax.text(0.5, 0.5, "No data", ha="center", va="center")
        ax.set_title(f"Share of days by AQI category — {TITLE_WINDOW}")
        return _save(fig, out)
    pivot = category_summary.pivot_table(
        index="city", columns="aqi_category", values="share_pct", fill_value=0.0
    )
    for cat in CATEGORY_ORDER:
        if cat not in pivot.columns:
            pivot[cat] = 0.0
    pivot = pivot[CATEGORY_ORDER]
    usg_or_worse = pivot[["USG", "Unhealthy", "Very Unhealthy", "Hazardous"]].sum(
        axis=1
    )
    order = usg_or_worse.sort_values(ascending=True).index
    pivot = pivot.loc[order]
    n_lookup = category_summary.drop_duplicates("city").set_index("city")["n"]
    left = np.zeros(len(pivot))
    for cat in CATEGORY_ORDER:
        values = pivot[cat].to_numpy()
        ax.barh(pivot.index, values, left=left, color=CATEGORY_COLORS[cat], label=cat)
        left = left + values
    ax.set_yticks(range(len(pivot)))
    ax.set_yticklabels([f"{city} (n={int(n_lookup[city])})" for city in pivot.index])
    ax.set_xlim(0, 100)
    ax.set_xlabel("Share of observed days (%)")
    ax.set_ylabel("Site (city)")
    ax.set_title(
        f"Share of observed days by AQI category — ranked by USG-or-worse, {TITLE_WINDOW}"
    )
    ax.legend(fontsize=8, loc="center left", bbox_to_anchor=(1.01, 0.5), ncols=1)
    fig.text(0.01, -0.01, SOURCE_LINE, fontsize=8, color="#555555")
    fig.tight_layout()
    return _save(fig, out)


def chart_site_map(sites: pd.DataFrame, scorecard: pd.DataFrame, out: Path) -> Path:
    """GIS scatter map of the 12 sites (lon × lat), coloured by mean PM2.5.

    Low-coverage sites (< 95%) keep their colour but get a thick red ring
    and are named in the legend; every site is annotated with city +
    coverage %. A red ring marks a data-quality fact, not a clean-air fact.
    """
    fig, ax = plt.subplots(figsize=(10, 6.5))
    merged = sites.merge(
        scorecard[["city", "mean_pm25"]],
        on="city",
        how="left",
    )
    usable = merged.dropna(subset=["latitude", "longitude", "mean_pm25"])
    if usable.empty:
        ax.text(0.5, 0.5, "No site coordinates", ha="center", va="center")
        ax.set_title(f"Site map — California, {TITLE_WINDOW}")
        return _save(fig, out)
    low = usable["coverage_pct"] < LOW_COVERAGE_PCT
    solid = usable[~low]
    hollow = usable[low]
    norm = plt.Normalize(
        vmin=float(usable["mean_pm25"].min()),
        vmax=float(usable["mean_pm25"].max()),
    )
    cmap = plt.cm.RdYlGn_r
    scatter = ax.scatter(
        solid["longitude"],
        solid["latitude"],
        c=solid["mean_pm25"],
        s=220,
        cmap=cmap,
        norm=norm,
        edgecolors="#333333",
        linewidths=0.6,
        alpha=0.9,
        label="Site (coverage ≥ 95%)",
    )
    if not hollow.empty:
        # Low-coverage sites keep their colour (the value still matters)
        # but get a thick red ring so they are visually distinct: low
        # coverage is a data-quality fact, not a clean-air fact.
        ax.scatter(
            hollow["longitude"],
            hollow["latitude"],
            c=hollow["mean_pm25"],
            s=260,
            cmap=cmap,
            norm=norm,
            edgecolors="#d62728",
            linewidths=2.4,
            alpha=0.95,
            label=f"Low coverage (< {LOW_COVERAGE_PCT:.0f}%) — red ring, data-quality flag",
        )
    cbar = fig.colorbar(scatter, ax=ax, shrink=0.8)
    cbar.set_label("Annual mean PM2.5 (µg/m³)")
    # Manual label offsets: the Bay Area and LA Basin clusters are tight.
    label_offsets: dict[str, tuple[float, float, str]] = {
        "San Francisco": (-8, 8, "right"),
        "Oakland": (4, 8, "left"),
        "San Jose": (4, -16, "left"),
        "Los Angeles (Downtown)": (-8, 8, "right"),
        "Long Beach": (4, -16, "left"),
        "Riverside": (4, -16, "left"),
        "San Bernardino": (4, 8, "left"),
    }
    for _, row in usable.iterrows():
        dx, dy, ha = label_offsets.get(str(row["city"]), (4, 4, "left"))
        ax.annotate(
            f"{row['city']} ({row['coverage_pct']:.0f}%)",
            (row["longitude"], row["latitude"]),
            fontsize=8,
            ha=ha,
            xytext=(dx, dy),
            textcoords="offset points",
        )
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.set_title(f"Monitoring sites — annual mean PM2.5, California, {TITLE_WINDOW}")
    ax.set_aspect("equal", adjustable="datalim")
    ax.legend(fontsize=8, loc="lower left")
    fig.text(0.01, -0.01, SOURCE_LINE, fontsize=8, color="#555555")
    fig.tight_layout()
    return _save(fig, out)


def make_all_charts(processed_dir: Path, charts_dir: Path) -> list[Path]:
    """Build all 4 charts from ``data/processed/*.csv`` only."""
    processed_dir = Path(processed_dir)
    charts_dir = Path(charts_dir)
    scorecard = pd.read_csv(processed_dir / "site_scorecard.csv")
    monthly = pd.read_csv(processed_dir / "monthly_summary.csv")
    category = pd.read_csv(processed_dir / "aqi_category_summary.csv")
    sites = pd.read_csv(processed_dir / "sites.csv")
    return [
        chart_site_ranking(scorecard, charts_dir / "01_site_ranking.png"),
        chart_monthly_seasonal(monthly, charts_dir / "02_monthly_seasonal.png"),
        chart_aqi_category_share(category, charts_dir / "03_aqi_category_share.png"),
        chart_site_map(sites, scorecard, charts_dir / "04_site_map.png"),
    ]
