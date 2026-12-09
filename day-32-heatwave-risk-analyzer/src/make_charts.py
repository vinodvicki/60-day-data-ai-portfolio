"""Day 32 — Heatwave Risk Analyzer: charts.

Five matplotlib charts, drawn from the committed processed CSVs only
(+ the cached county GeoJSON for the choropleth). No GeoPandas, no
Plotly geo, no kaleido, no CDN basemap.

Chart 01 is a county choropleth drawn with matplotlib polygons from the
Plotly county GeoJSON. If the GeoJSON cache is missing at chart time it
degrades to a labelled state tile-grid cartogram (plan section 6) — no
invented county geometry.

Hot-months proxy wording: the hot-months count is a MONTHLY-MEAN PROXY,
NOT a count of days >= 90 degF. That wording appears wherever the proxy
is shown.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.collections import PatchCollection
from matplotlib.patches import Polygon as MplPolygon
from matplotlib.patches import Rectangle

SOURCE_LINE = "Source: NOAA nClimDiv + CDC/ATSDR SVI 2022, CONUS only"
PROXY_NOTE = (
    "Hot-months proxy: monthly-mean tmax >= 90 degF — NOT a count of days >= 90 degF"
)

TIER_COLORS: dict[str, str] = {
    "Very high": "#bd0026",
    "High": "#f03b20",
    "Moderate": "#fd8d3c",
    "Low": "#fecc5c",
    "Very low": "#ffffb2",
}
TIER_ORDER: list[str] = ["Very high", "High", "Moderate", "Low", "Very low"]

# State tile-grid cartogram layout (plan section 6), row 0 first.
TILE_LAYOUT: list[list[str]] = [
    ["AK", ".", ".", ".", ".", ".", ".", ".", ".", ".", "ME"],
    [".", ".", ".", ".", ".", "WI", ".", ".", ".", "VT", "NH"],
    ["WA", "ID", "MT", "ND", "MN", "IL", "MI", "NY", "MA", ".", "."],
    ["OR", "NV", "WY", "SD", "IA", "IN", "OH", "PA", "NJ", "CT", "RI"],
    ["CA", "UT", "CO", "NE", "MO", "KY", "WV", "VA", "MD", "DE", "."],
    [".", "AZ", "NM", "KS", "AR", "TN", "NC", "SC", ".", "DC", "."],
    [".", ".", ".", "OK", "LA", "MS", "AL", "GA", ".", ".", "."],
    ["HI", ".", ".", "TX", ".", ".", ".", "FL", ".", ".", "."],
]


def _save(fig: Any, out: Path) -> Path:
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return out


def _tier_color(tier: str) -> str:
    return TIER_COLORS.get(tier, "#cccccc")


def _load_geojson_polygons(geojson_path: Path) -> dict[str, list[list[list[float]]]]:
    """Map FIPS -> list of exterior rings (each a list of [lon, lat])."""
    geojson = json.loads(geojson_path.read_text(encoding="utf-8"))
    polygons: dict[str, list[list[list[float]]]] = {}
    for feature in geojson.get("features", []):
        fips = str(feature.get("id", "")).strip().zfill(5)
        geometry = feature.get("geometry") or {}
        geom_type = geometry.get("type")
        coordinates = geometry.get("coordinates") or []
        rings: list[list[list[float]]] = []
        if geom_type == "Polygon":
            rings = [coordinates[0]] if coordinates else []
        elif geom_type == "MultiPolygon":
            rings = [polygon[0] for polygon in coordinates if polygon]
        if rings:
            polygons[fips] = rings
    return polygons


def chart_priority_map(
    risk: pd.DataFrame, geojson_path: Path, centroids: pd.DataFrame, out: Path
) -> Path:
    """County choropleth of HRI (chart 01), or the tile-grid fallback."""
    if not geojson_path.exists():
        return _chart_tile_grid(risk, out)
    polygons = _load_geojson_polygons(geojson_path)
    centroid_map = {
        str(row["fips"]): (float(row["lon"]), float(row["lat"]))
        for _, row in centroids.iterrows()
    }
    patches: list[MplPolygon] = []
    colors: list[str] = []
    missing: list[str] = []
    for _, row in risk.iterrows():
        fips = str(row["fips"])
        rings = polygons.get(fips)
        if not rings:
            missing.append(fips)
            continue
        for ring in rings:
            patches.append(MplPolygon(ring, closed=True))
            colors.append(_tier_color(str(row["tier"])))
    fig, ax = plt.subplots(figsize=(14, 8.5))
    collection = PatchCollection(
        patches, facecolor=colors, edgecolor="#ffffff", linewidth=0.15
    )
    ax.add_collection(collection)
    ax.set_xlim(-125, -66)
    ax.set_ylim(24.5, 49.6)
    ax.set_aspect("equal")
    ax.set_xticks([])
    ax.set_yticks([])
    for spine in ax.spines.values():
        spine.set_visible(False)
    # Top-5 county annotations at their centroids. The top counties cluster
    # (Yuma/Imperial in the Southwest, three in south Texas), so each label
    # gets its own offset + leader line instead of one shared offset.
    label_offsets: dict[str, tuple[int, int]] = {
        "04027": (12, -30),  # Yuma, AZ — below the point (left is the legend)
        "06025": (10, 12),  # Imperial, CA
        "48505": (10, -24),  # Zapata, TX
        "48127": (-88, 14),  # Dimmit, TX
        "48323": (12, 14),  # Maverick, TX
    }
    for _, row in risk.sort_values("hri", ascending=False).head(5).iterrows():
        lon_lat = centroid_map.get(str(row["fips"]))
        if lon_lat is None:
            continue
        offset = label_offsets.get(str(row["fips"]), (6, 6))
        ax.annotate(
            f"{row['county'].replace(' County', '')}, {row['state']}",
            xy=lon_lat,
            xytext=offset,
            textcoords="offset points",
            fontsize=8,
            color="#1a1a1a",
            arrowprops={
                "arrowstyle": "-",
                "color": "#333333",
                "linewidth": 0.7,
            },
            bbox={"facecolor": "white", "alpha": 0.75, "edgecolor": "none", "pad": 1},
        )
    # Discrete colourbar with quintile cut points.
    import matplotlib.patches as mpatches

    handles = [
        mpatches.Patch(color=TIER_COLORS[tier], label=tier) for tier in TIER_ORDER
    ]
    ax.legend(
        handles=handles,
        title="HRI tier (quintile)",
        loc="lower left",
        fontsize=9,
        title_fontsize=10,
        framealpha=0.9,
    )
    missing_note = ""
    if missing:
        names = ", ".join(
            f"{row['county']} ({row['state']})"
            for _, row in risk[risk["fips"].isin(missing)].iterrows()
        )
        missing_note = (
            f" {len(missing)} of {len(risk)} counties have no polygon in the "
            f"GeoJSON and are not drawn: {names}."
        )
    ax.set_title(
        "Heat Risk Index by county, contiguous US (1995–2024 vs 1961–1990)",
        fontsize=14,
        fontweight="bold",
        pad=12,
    )
    fig.text(
        0.01,
        0.01,
        f"{SOURCE_LINE}. HRI = 0.5 x exposure + 0.5 x SVI. "
        f"{len(risk) - len(missing)} of {len(risk)} counties drawn.{missing_note}",
        fontsize=8,
        color="#555555",
    )
    return _save(fig, out)


def _chart_tile_grid(risk: pd.DataFrame, out: Path) -> Path:
    """State tile-grid cartogram fallback for chart 01 (plan section 6)."""
    state_hri = risk.groupby("state")["hri"].mean()
    fig, ax = plt.subplots(figsize=(13, 8))
    for r, row in enumerate(TILE_LAYOUT):
        for c, abbrev in enumerate(row):
            if abbrev == ".":
                continue
            value = state_hri.get(abbrev)
            color = (
                "#eeeeee"
                if value is None or pd.isna(value)
                else _tier_color(_tier_for_value(float(value), risk))
            )
            ax.add_patch(
                Rectangle((c, -r), 0.92, 0.92, facecolor=color, edgecolor="white")
            )
            ax.text(
                c + 0.46,
                -r + 0.46,
                abbrev,
                ha="center",
                va="center",
                fontsize=9,
                fontweight="bold",
            )
    ax.set_xlim(-0.1, 11)
    ax.set_ylim(-8, 1)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(
        "Mean Heat Risk Index by state — tile-grid cartogram "
        "(county geometry unavailable)",
        fontsize=13,
        fontweight="bold",
        pad=12,
    )
    fig.text(
        0.01,
        0.01,
        f"{SOURCE_LINE}. Each tile is one state, coloured by mean HRI tier.",
        fontsize=8,
        color="#555555",
    )
    return _save(fig, out)


def _tier_for_value(value: float, risk: pd.DataFrame) -> str:
    if len(risk) == 0:
        return "Very low"
    cuts = np.quantile(risk["hri"].to_numpy(dtype=float), [0.2, 0.4, 0.6, 0.8])
    if value >= cuts[3]:
        return "Very high"
    if value >= cuts[2]:
        return "High"
    if value >= cuts[1]:
        return "Moderate"
    if value >= cuts[0]:
        return "Low"
    return "Very low"


def chart_exposure_vs_vulnerability(risk: pd.DataFrame, out: Path) -> Path:
    """Scatter: exposure score vs SVI rank, coloured by tier (chart 02)."""
    fig, ax = plt.subplots(figsize=(11, 8))
    ax.axhspan(0.5, 1.0, xmin=0.5, xmax=1.0, color="#bd0026", alpha=0.07)
    ax.axvline(0.5, color="#999999", linewidth=0.8, linestyle="--")
    ax.axhline(0.5, color="#999999", linewidth=0.8, linestyle="--")
    for tier in reversed(TIER_ORDER):
        subset = risk[risk["tier"] == tier]
        ax.scatter(
            subset["exposure_score"],
            subset["rpl_themes"],
            s=14,
            c=TIER_COLORS[tier],
            label=tier,
            alpha=0.75,
            edgecolors="none",
        )
    high_high = int(
        ((risk["exposure_score"] >= 0.5) & (risk["rpl_themes"] >= 0.5)).sum()
    )
    high_low = int(((risk["exposure_score"] >= 0.5) & (risk["rpl_themes"] < 0.5)).sum())
    low_high = int(((risk["exposure_score"] < 0.5) & (risk["rpl_themes"] >= 0.5)).sum())
    low_low = int(((risk["exposure_score"] < 0.5) & (risk["rpl_themes"] < 0.5)).sum())
    # Top-10 labels: the top counties cluster at exposure 0.75–0.89 and
    # vulnerability 0.92–1.00, so full names cannot fit beside the points.
    # Number the points (1–10) with tiny offsets and put the key in the
    # caption below the plot — legible at any zoom, nothing clipped.
    top10 = risk.sort_values("hri", ascending=False).head(10)
    for rank, (_, row) in enumerate(top10.iterrows()):
        rpl = float(row["rpl_themes"])
        dx = 8 if rank % 2 == 0 else -16
        # Fan the numbers down in rank order so the tight cluster
        # (all rpl > 0.92) does not stack them on top of each other.
        dy = -(12 + rank * 9) if rpl > 0.985 else 8
        ax.annotate(
            str(rank + 1),
            xy=(float(row["exposure_score"]), rpl),
            xytext=(dx, dy),
            textcoords="offset points",
            fontsize=8,
            fontweight="bold",
            ha="center",
            va="center",
            bbox={"facecolor": "white", "alpha": 0.85, "edgecolor": "none", "pad": 0.5},
        )
    key_parts = [
        f"{rank + 1} {str(row['county']).replace(' County', '')}, "
        f"{row['state']} ({float(row['hri']):.4f})"
        for rank, (_, row) in enumerate(top10.iterrows())
    ]
    top10_key = "Top 10 by HRI (numbered on the plot): " + " · ".join(key_parts)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.set_xlabel("Exposure score (0–1; hotter, faster-warming, more hot months)")
    ax.set_ylabel("Social vulnerability — SVI RPL_THEMES (0–1)")
    ax.set_title(
        "Where heat and vulnerability overlap — and where they do not",
        fontsize=14,
        fontweight="bold",
        pad=12,
    )
    ax.legend(title="HRI tier", fontsize=9, title_fontsize=10, loc="upper left")
    fig.text(
        0.01,
        0.01,
        f"{SOURCE_LINE}. Quadrants split at 0.5/0.5: high–high {high_high}, "
        f"hot but resilient {high_low}, mild but vulnerable {low_high}, "
        f"low–low {low_low} counties.\n{top10_key}",
        fontsize=8,
        color="#555555",
    )
    return _save(fig, out)


def chart_top20_priority(top20: pd.DataFrame, out: Path) -> Path:
    """Top-20 stacked-contribution bar (chart 03)."""
    frame = top20.sort_values("hri", ascending=True).copy()
    frame["exposure_contrib"] = 0.5 * frame["exposure_score"]
    frame["vulnerability_contrib"] = 0.5 * frame["rpl_themes"]
    labels = [
        f"{row['county'].replace(' County', '')}, {row['state']}"
        for _, row in frame.iterrows()
    ]
    fig, ax = plt.subplots(figsize=(12, 9))
    y = np.arange(len(frame))
    ax.barh(
        y,
        frame["exposure_contrib"],
        color="#fc4e2a",
        label="0.5 x exposure score",
    )
    ax.barh(
        y,
        frame["vulnerability_contrib"],
        left=frame["exposure_contrib"],
        color="#4292c6",
        label="0.5 x SVI (RPL_THEMES)",
    )
    for i, (_, row) in enumerate(frame.iterrows()):
        ax.text(
            float(row["hri"]) + 0.015,
            i,
            f"{float(row['hri']):.4f}",
            va="center",
            fontsize=8,
        )
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=9)
    ax.set_xlim(0, 1.1)
    ax.set_xlabel("Heat Risk Index (HRI = 0.5 x exposure + 0.5 x SVI)")
    ax.set_title(
        "Top 20 priority counties — what drives each ranking",
        fontsize=14,
        fontweight="bold",
        pad=12,
    )
    ax.legend(fontsize=9, loc="upper center", bbox_to_anchor=(0.5, -0.06), ncol=2)
    fig.text(
        0.01,
        0.01,
        f"{SOURCE_LINE}. Bars show the two HRI components, so the driver is visible.",
        fontsize=8,
        color="#555555",
    )
    return _save(fig, out)


def chart_summer_trend(annual: pd.DataFrame, risk: pd.DataFrame, out: Path) -> Path:
    """National summer trend + tier split (chart 04)."""
    yearly = annual.groupby("year")["summer_mean_tmax"].mean()
    years = yearly.index.to_numpy(dtype=float)
    values = yearly.to_numpy(dtype=float)
    if len(years) >= 2:
        slope, intercept = np.polyfit(years, values, 1)
    else:  # low-n input: no trend line, chart still renders
        slope, intercept = 0.0, float(values[0]) if len(values) else 0.0
    slope_decade = slope * 10.0
    baseline_mean = (
        float(risk["baseline_summer_mean_tmax"].mean()) if len(risk) else 0.0
    )

    tiered = annual.merge(risk[["fips", "tier"]], on="fips", how="inner")
    very_high = (
        tiered[tiered["tier"] == "Very high"].groupby("year")["summer_mean_tmax"].mean()
    )
    very_low = (
        tiered[tiered["tier"] == "Very low"].groupby("year")["summer_mean_tmax"].mean()
    )

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 9), sharex=True)
    ax1.plot(
        years,
        values,
        marker="o",
        markersize=3,
        color="#1f77b4",
        label="CONUS mean Jun–Aug tmax",
    )
    ax1.plot(
        years,
        slope * years + intercept,
        color="#d62728",
        linewidth=2,
        label=f"OLS trend: {slope_decade:+.2f} degF/decade",
    )
    ax1.axhline(
        baseline_mean,
        color="#888888",
        linestyle="--",
        linewidth=1.5,
        label=f"1961–1990 baseline mean: {baseline_mean:.2f} degF",
    )
    ax1.set_ylabel("Jun–Aug mean daily max (degF)")
    ax1.set_title(
        "Summer heat is rising — CONUS mean Jun–Aug daily max, 1995–2024",
        fontsize=14,
        fontweight="bold",
        pad=12,
    )
    ax1.legend(fontsize=9, loc="upper left")
    ax1.grid(alpha=0.3)

    ax2.plot(
        very_high.index.to_numpy(dtype=float),
        very_high.to_numpy(dtype=float),
        marker="o",
        markersize=3,
        color="#bd0026",
        label="Very-high HRI tier",
    )
    ax2.plot(
        very_low.index.to_numpy(dtype=float),
        very_low.to_numpy(dtype=float),
        marker="o",
        markersize=3,
        color="#4292c6",
        label="Very-low HRI tier",
    )
    ax2.set_xlabel("Year")
    ax2.set_ylabel("Jun–Aug mean daily max (degF)")
    ax2.set_title(
        "Highest-risk counties run hotter every year than lowest-risk ones",
        fontsize=12,
        fontweight="bold",
    )
    ax2.legend(fontsize=9, loc="upper left")
    ax2.grid(alpha=0.3)
    fig.text(
        0.01,
        0.005,
        f"{SOURCE_LINE}. Baseline is the county-average 1961–1990 summer mean.",
        fontsize=8,
        color="#555555",
    )
    return _save(fig, out)


def chart_vulnerability_themes(risk: pd.DataFrame, out: Path) -> Path:
    """Theme ranks + EP shares: Very-high tier vs all vs Very-low (chart 05)."""
    themes = ["rpl_theme1", "rpl_theme2", "rpl_theme3", "rpl_theme4"]
    theme_labels = [
        "1 Socioeconomic",
        "2 Household\ncharacteristics",
        "3 Minority\nstatus",
        "4 Housing /\ntransport",
    ]
    groups = {
        "Very-high tier": risk[risk["tier"] == "Very high"],
        "All counties": risk,
        "Very-low tier": risk[risk["tier"] == "Very low"],
    }
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 7))
    x = np.arange(len(themes))
    width = 0.25
    for i, (label, group) in enumerate(groups.items()):
        means = [float(group[theme].mean()) for theme in themes]
        ax1.bar(x + (i - 1) * width, means, width, label=f"{label} (n={len(group)})")
    ax1.set_xticks(x)
    ax1.set_xticklabels(theme_labels, fontsize=9)
    ax1.set_ylabel("Mean SVI theme rank (0–1)")
    ax1.set_ylim(0, 1)
    ax1.set_title(
        "Which vulnerability themes dominate\nthe highest-risk tier?",
        fontsize=12,
        fontweight="bold",
    )
    ax1.legend(fontsize=8)
    ax1.grid(axis="y", alpha=0.3)

    ep_cols = [
        ("ep_pov150", "Below 150%\npoverty"),
        ("ep_age65", "Age 65+"),
        ("ep_disabl", "Disability"),
        ("ep_noveh", "No vehicle"),
        ("ep_mobile", "Mobile home"),
        ("ep_crowd", "Crowded\nhousing"),
        ("ep_minrty", "Minority"),
        ("ep_age17", "Age ≤ 17"),
    ]
    top20 = risk.sort_values("hri", ascending=False).head(20)
    x2 = np.arange(len(ep_cols))
    top_means = [float(top20[col].mean()) for col, _ in ep_cols]
    all_means = [float(risk[col].mean()) for col, _ in ep_cols]
    ax2.bar(x2 - width / 2, top_means, width, label="Top-20 counties", color="#bd0026")
    ax2.bar(x2 + width / 2, all_means, width, label="All counties", color="#4292c6")
    ax2.set_xticks(x2)
    ax2.set_xticklabels(
        [label for _, label in ep_cols], fontsize=8, rotation=30, ha="right"
    )
    ax2.set_ylabel("Mean share of population (%)")
    ax2.set_title(
        "Who lives in the top-20 counties?\n(mean EP_* shares)",
        fontsize=12,
        fontweight="bold",
    )
    ax2.legend(fontsize=8)
    ax2.grid(axis="y", alpha=0.3)
    fig.suptitle(
        "Vulnerability breakdown — SVI themes and population shares",
        fontsize=14,
        fontweight="bold",
    )
    fig.text(0.01, 0.005, SOURCE_LINE, fontsize=8, color="#555555")
    return _save(fig, out)


def make_all_charts(processed_dir: Path, charts_dir: Path) -> list[Path]:
    """Build all 5 charts from data/processed/*.csv (+ cached GeoJSON)."""
    risk = pd.read_csv(processed_dir / "county_risk.csv", dtype={"fips": str})
    top20 = pd.read_csv(processed_dir / "top20_priority.csv", dtype={"fips": str})
    annual = pd.read_csv(processed_dir / "summer_tmax_annual.csv", dtype={"fips": str})
    centroids = pd.read_csv(processed_dir / "county_centroids.csv", dtype={"fips": str})
    geojson_path = processed_dir.parent / "raw" / "geojson-counties-fips.json"
    charts_dir.mkdir(parents=True, exist_ok=True)
    return [
        chart_priority_map(
            risk, geojson_path, centroids, charts_dir / "01_priority_map.png"
        ),
        chart_exposure_vs_vulnerability(
            risk, charts_dir / "02_exposure_vs_vulnerability.png"
        ),
        chart_top20_priority(top20, charts_dir / "03_top20_priority.png"),
        chart_summer_trend(annual, risk, charts_dir / "04_summer_trend.png"),
        chart_vulnerability_themes(risk, charts_dir / "05_vulnerability_themes.png"),
    ]


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    paths = make_all_charts(root / "data" / "processed", root / "outputs" / "charts")
    for path in paths:
        print(f"{path} ({path.stat().st_size:,} bytes)")
