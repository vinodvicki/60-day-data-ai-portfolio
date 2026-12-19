"""Day 42 charts: exactly five matplotlib PNGs from committed data.

01 + 02 + 03 are the roadmap deliverable (coverage map, station map,
priority-location analysis). Every map carries attribution and the
"coverage is not demand met" caveat on-chart; open-date series are
labelled survivor-biased.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.collections import PatchCollection
from matplotlib.colors import Normalize
from matplotlib.patches import Polygon as MplPolygon

try:
    from src.gap_model import geometry_polygons
except ImportError:  # running as a script inside src/
    from gap_model import geometry_polygons  # type: ignore[no-redef]

ROOT = Path(__file__).resolve().parent.parent
PROCESSED = ROOT / "data" / "processed"
RAW = ROOT / "data" / "raw"
CHARTS = ROOT / "outputs" / "charts"
ATTRIBUTION = (
    "Ports: U.S. DOE AFDC via NLR (public, available). EVs: WA Dept. of "
    "Licensing (ODbL). Boundaries: U.S. Census TIGERweb. "
    "Coverage is not demand met (no utilisation/home-charging data)."
)
plt.rcParams.update(
    {"font.size": 11, "axes.titlesize": 13, "axes.labelsize": 11, "figure.dpi": 150}
)


def _load(name: str) -> pd.DataFrame:
    return pd.read_csv(PROCESSED / name)


def _counties() -> list[dict[str, Any]]:
    geojson = json.loads((RAW / "wa_county_boundaries.geojson").read_text())
    return list(geojson["features"])


def _county_name(feature: dict[str, Any]) -> str:
    name = str(feature["properties"]["NAME"])
    return name.removesuffix(" County")


def _finish(fig: plt.Figure, path: Path) -> Path:
    fig.text(0.01, 0.005, ATTRIBUTION, fontsize=7.5, color="#555555", wrap=True)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def _draw_outlines(ax: plt.Axes) -> None:
    for feature in _counties():
        for polygon in geometry_polygons(feature["geometry"]):
            for ring in polygon:
                xs = [p[0] for p in ring]
                ys = [p[1] for p in ring]
                ax.plot(xs, ys, color="#9aa5b1", lw=0.6)
    ax.set_aspect(1.35)  # approx. lon/lat degree ratio at 47N
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")


def chart_choropleth(output_dir: Path = CHARTS) -> Path:
    """01: county choropleth of public ports per 1,000 registered EVs."""
    coverage = _load("county_coverage.csv").set_index("county")
    values = coverage["ports_per_1000_ev"]
    vmax = float(values.quantile(0.85))
    norm = Normalize(vmin=0.0, vmax=vmax)
    cmap = plt.get_cmap("YlGnBu")
    fig, ax = plt.subplots(figsize=(11, 6.8))
    patches: list[MplPolygon] = []
    facecolors: list[Any] = []
    hatch_patches: list[MplPolygon] = []
    centroids: dict[str, tuple[float, float]] = {}
    for feature in _counties():
        name = _county_name(feature)
        value = float(coverage.loc[name, "ports_per_1000_ev"])
        for polygon in geometry_polygons(feature["geometry"]):
            ring = polygon[0]
            patches.append(MplPolygon(ring, closed=True))
            facecolors.append(cmap(norm(min(value, vmax))))
            if bool(coverage.loc[name, "small_ev_base"]):
                hatch_patches.append(MplPolygon(ring, closed=True))
        largest = max(
            geometry_polygons(feature["geometry"]),
            key=lambda poly: len(poly[0]),
        )[0]
        centroids[name] = (
            sum(p[0] for p in largest) / len(largest),
            sum(p[1] for p in largest) / len(largest),
        )
    ax.add_collection(
        PatchCollection(
            patches, facecolors=facecolors, edgecolors="#5a6b7a", linewidths=0.5
        )
    )
    ax.add_collection(
        PatchCollection(
            hatch_patches,
            facecolors="none",
            edgecolors="#8a5a00",
            linewidths=0.0,
            hatch="///",
        )
    )
    for name in (
        "King",
        "Snohomish",
        "Pierce",
        "Spokane",
        "Clark",
        "Garfield",
        "Mason",
    ):
        x, y = centroids[name]
        ax.annotate(
            f"{name}\n{float(coverage.loc[name, 'ports_per_1000_ev']):.1f}",
            (x, y),
            fontsize=8,
            ha="center",
            color="#10243e",
        )
    ax.autoscale_view()
    ax.set_aspect(1.35)
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.set_title(
        "Washington public charging ports per 1,000 registered EVs, by county\n"
        "(Nov 2026 EVs; hatched = fewer than 1,000 EVs, ratio volatile; "
        f"colour clipped at {vmax:.0f})"
    )
    scalar = plt.cm.ScalarMappable(norm=norm, cmap=cmap)
    fig.colorbar(scalar, ax=ax, label="Public ports per 1,000 registered EVs")
    return _finish(fig, output_dir / "01_choropleth_ports_per_1000_ev.png")


def chart_station_scatter(output_dir: Path = CHARTS) -> Path:
    """02: every public station over county outlines, size by ports."""
    stations = _load("stations_with_county.csv")
    fig, ax = plt.subplots(figsize=(11, 6.8))
    _draw_outlines(ax)
    dcfc = stations[stations["is_dcfc"] == True]
    other = stations[stations["is_dcfc"] != True]
    ax.scatter(
        other["longitude"],
        other["latitude"],
        s=6 + other["ports_total"] * 2,
        color="#2e7fb8",
        alpha=0.55,
        label=f"Level 1/2 only ({len(other):,} stations)",
    )
    ax.scatter(
        dcfc["longitude"],
        dcfc["latitude"],
        s=10 + dcfc["ports_total"] * 2,
        color="#d95f02",
        alpha=0.75,
        label=f"Has DC fast charging ({len(dcfc):,} stations)",
    )
    unassigned = stations[stations["county"].isna()]
    if len(unassigned):
        ax.scatter(
            unassigned["longitude"],
            unassigned["latitude"],
            s=140,
            marker="x",
            color="#c00000",
            linewidths=2,
            label=f"Unassigned to a county ({len(unassigned)})",
        )
    ax.set_title(
        "Public EV charging stations in Washington (marker size grows with ports)\n"
        f"{len(stations):,} stations, {int(stations['ports_total'].sum()):,} ports"
    )
    ax.legend(loc="lower left", fontsize=9, framealpha=0.9)
    return _finish(fig, output_dir / "02_station_scatter_map.png")


def chart_priority_top10(output_dir: Path = CHARTS) -> Path:
    """03: top-10 priority counties, bars = shortfall ports."""
    ranking = _load("county_priority_ranking.csv").head(10).iloc[::-1]
    benchmark = float(
        _load("county_coverage.csv")["benchmark_ports_per_1000_ev"].iloc[0]
    )
    fig, ax = plt.subplots(figsize=(11, 6.5))
    colours = ["#c9a227" if small else "#2e7fb8" for small in ranking["small_ev_base"]]
    bars = ax.barh(ranking["county"], ranking["shortfall_ports"], color=colours)
    for bar, row in zip(bars, ranking.itertuples(index=False), strict=True):
        ax.text(
            bar.get_width() + 40,
            bar.get_y() + bar.get_height() / 2,
            f"rank {int(row.priority_rank)}, score {row.priority_score:.1f}, "
            f"EV CAGR {row.ev_cagr_36m_pct:.1f}%/yr",
            va="center",
            fontsize=9,
        )
    ax.set_xlim(0, float(ranking["shortfall_ports"].max()) * 1.45)
    ax.set_xlabel(
        "Shortfall: ports to reach the median county's coverage "
        f"({benchmark:.2f} ports per 1,000 EVs)"
    )
    ax.set_title(
        "Priority counties: largest port shortfalls among the top-10 priority ranks\n"
        "(gold = fewer than 1,000 EVs, volatile; shortfall is a relative gap, "
        "not proven unmet demand)"
    )
    ax.grid(axis="x", alpha=0.3)
    return _finish(fig, output_dir / "03_priority_top10_shortfall.png")


def chart_holdout_forecast(output_dir: Path = CHARTS) -> Path:
    """04: EV history, holdout actual vs 4 models, 24-month forecast."""
    state = _load("state_ev_monthly.csv")
    state["date"] = pd.to_datetime(state["date"])
    predictions = _load("holdout_predictions.csv")
    predictions["date"] = pd.to_datetime(predictions["date"])
    metrics = _load("holdout_metrics.csv").set_index("model")
    forecast = _load("ev_forecast_24m.csv")
    forecast["date"] = pd.to_datetime(forecast["date"])
    fig, ax = plt.subplots(figsize=(11, 6.5))
    ax.plot(state["date"], state["ev_total"], color="#10243e", lw=2, label="Actual EVs")
    ax.axvspan(
        predictions["date"].min(),
        predictions["date"].max(),
        color="#f2d492",
        alpha=0.35,
        label="Holdout test (2024-01 to 2026-11)",
    )
    styles = {
        "pred_naive": ("naive", "#999999", ":"),
        "pred_seasonal_naive": ("seasonal_naive", "#7a7a7a", "--"),
        "pred_log_trend": ("log_trend", "#2e7fb8", "-."),
        "pred_ridge_fourier": ("ridge_fourier", "#d95f02", "-"),
    }
    for column, (model, colour, style) in styles.items():
        wape = float(metrics.loc[model, "wape_pct"])
        ax.plot(
            predictions["date"],
            predictions[column],
            color=colour,
            ls=style,
            lw=1.6,
            label=f"{model} holdout (WAPE {wape:.2f}%)",
        )
    ax.fill_between(
        forecast["date"],
        forecast["ev_lower_95"],
        forecast["ev_upper_95"],
        color="#d95f02",
        alpha=0.15,
        label="Forecast 95% interval (approx.)",
    )
    ax.fill_between(
        forecast["date"],
        forecast["ev_lower_80"],
        forecast["ev_upper_80"],
        color="#d95f02",
        alpha=0.3,
        label="Forecast 80% interval (approx.)",
    )
    ax.plot(
        forecast["date"],
        forecast["ev_forecast"],
        color="#d95f02",
        lw=2.2,
        label="Ridge forecast, refit on all data (24 months)",
    )
    ax.yaxis.set_major_formatter(lambda v, _: f"{v / 1000:.0f}k")
    ax.xaxis.set_major_locator(mdates.YearLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.set_ylabel("Registered EVs in Washington (state file)")
    ax.set_title(
        "Washington EV fleet: holdout model comparison and 24-month forecast\n"
        "(winner by pre-registered WAPE: ridge_fourier; interval is "
        "residual-based, approximate, not calibrated)"
    )
    ax.legend(loc="upper left", fontsize=9)
    ax.grid(alpha=0.3)
    return _finish(fig, output_dir / "04_ev_holdout_and_forecast.png")


def chart_annual_trajectory(output_dir: Path = CHARTS) -> Path:
    """05: annual state ports per 1,000 EVs with survivor ports and EVs."""
    trajectory = _load("annual_ports_trajectory.csv")
    trajectory["date"] = pd.to_datetime(trajectory["period_end"])
    fig, axes = plt.subplots(3, 1, figsize=(11, 7.5), sharex=True)
    axes[0].plot(
        trajectory["date"],
        trajectory["ports_per_1000_ev_state"],
        marker="o",
        color="#1a7a4a",
        lw=2,
    )
    for row in trajectory.itertuples(index=False):
        axes[0].annotate(
            f"{row.ports_per_1000_ev_state:.1f}",
            (row.date, row.ports_per_1000_ev_state),
            textcoords="offset points",
            xytext=(0, 7),
            ha="center",
            fontsize=8,
        )
    axes[0].set_ylabel("Ports per\n1,000 EVs")
    axes[0].set_title(
        "State ports per 1,000 EVs each December (latest point Nov 2026)\n"
        "Ports are currently-open stations by open date (survivor-biased lower bound)"
    )
    axes[0].grid(alpha=0.3)
    axes[1].bar(
        trajectory["date"],
        trajectory["cumulative_ports_open_survivor"],
        width=220,
        color="#2e7fb8",
    )
    axes[1].set_ylabel("Cumulative ports\n(survivor)")
    axes[1].grid(axis="y", alpha=0.3)
    axes[2].plot(
        trajectory["date"],
        trajectory["state_ev_total"] / 1000.0,
        marker="o",
        color="#10243e",
        lw=2,
    )
    axes[2].set_ylabel("Registered EVs\n(thousands)")
    axes[2].set_xticks(trajectory["date"])
    axes[2].set_xticklabels(
        [d.strftime("%Y-%m") for d in trajectory["date"]], rotation=30, ha="left"
    )
    axes[2].set_xlabel("December (latest point is Nov 2026)")
    axes[2].grid(alpha=0.3)
    return _finish(fig, output_dir / "05_annual_ports_per_1000_ev_trajectory.png")


CHART_FUNCTIONS = (
    chart_choropleth,
    chart_station_scatter,
    chart_priority_top10,
    chart_holdout_forecast,
    chart_annual_trajectory,
)


def main(output_dir: Path = CHARTS) -> list[Path]:
    paths = [function(output_dir) for function in CHART_FUNCTIONS]
    for path in paths:
        print(f"wrote {path} ({path.stat().st_size:,} bytes)")
    return paths


if __name__ == "__main__":
    main()
