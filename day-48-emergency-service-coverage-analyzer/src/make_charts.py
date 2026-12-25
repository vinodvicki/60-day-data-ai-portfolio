"""Five matplotlib charts from processed data only (plan section 6).

Every chart carries the proxy subtitle: distances are straight-line
centroid distances, not response times. Band colours are one
sequential scale, lightest = shortest proxy; there is no red
"danger" scale and no covered/uncovered labelling.
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import Patch
from matplotlib.patches import Polygon as MplPolygon

try:
    from src import metrics
except ImportError:  # running as `python src/make_charts.py`
    import metrics  # type: ignore[no-redef]

ROOT = Path(__file__).resolve().parent.parent
PROCESSED = ROOT / "data" / "processed"
CHARTS = ROOT / "outputs" / "charts"

BAND_COLORS = ["#deebf7", "#9ecae1", "#4292c6", "#08519c", "#08306b"]
LAYER_COLORS = {"fire": "#c55a11", "ems": "#5b4b8a"}
LAYER_LABELS = {"fire": "Firehouses", "ems": "FDNY ambulance stations"}
SUBTITLE = (
    "straight-line centroid proxy — not response time; "
    "stations Jul 2026, population 2018 ACS"
)


def _load(processed: Path) -> dict[str, pd.DataFrame]:
    names = [
        "area_coverage",
        "station_assigned_population",
        "band_summary",
        "layer_summary",
        "borough_summary",
        "redundancy_summary",
    ]
    return {
        name: pd.read_csv(processed / f"{name}.csv", dtype={"modzcta": str})
        for name in names
    }


def _station_counts(layer_summary: pd.DataFrame) -> dict[str, int]:
    return {str(row.layer): int(row.stations) for row in layer_summary.itertuples()}


def _finish(fig: plt.Figure, path: Path) -> Path:
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return path


def chart_coverage_map(
    data: dict[str, pd.DataFrame], processed: Path, out: Path
) -> Path:
    """01: two-panel banded choropleth + station overlay (deliverable)."""
    coverage = data["area_coverage"]
    assigned = data["station_assigned_population"]
    counts = _station_counts(data["layer_summary"])
    geojson = json.loads((processed / "modzcta_simplified.geojson").read_text())
    band_by_area = {
        layer: dict(zip(coverage["modzcta"], coverage[f"{layer}_band"], strict=True))
        for layer in metrics.LAYERS
    }
    fig, axes = plt.subplots(1, 2, figsize=(13, 7.2), sharex=True, sharey=True)
    for axis, layer in zip(axes, metrics.LAYERS, strict=True):
        for feature in geojson["features"]:
            modzcta = feature["properties"]["modzcta"]
            band = band_by_area[layer][modzcta]
            color = BAND_COLORS[metrics.BAND_LABELS.index(band)]
            for polygon in feature["geometry"]["coordinates"]:
                for ring in polygon:
                    axis.add_patch(
                        MplPolygon(
                            ring,
                            closed=True,
                            facecolor=color,
                            edgecolor="white",
                            linewidth=0.25,
                        )
                    )
        stations = assigned[assigned["layer"] == layer]
        axis.scatter(
            stations["longitude"],
            stations["latitude"],
            s=7,
            color=LAYER_COLORS[layer],
            edgecolors="white",
            linewidths=0.3,
            zorder=5,
        )
        axis.set_aspect(1.0 / metrics.COS_REFERENCE)
        axis.set_title(f"{LAYER_LABELS[layer]} (n={counts[layer]})", fontsize=12)
        axis.set_xlabel("longitude")
        axis.tick_params(labelsize=8)
    axes[0].set_ylabel("latitude")
    handles = [
        Patch(facecolor=color, edgecolor="#666666", label=label)
        for color, label in zip(BAND_COLORS, metrics.BAND_LABELS, strict=True)
    ]
    fig.legend(
        handles=handles,
        title=(
            "Straight-line distance from area centroid to nearest listed\n"
            "firehouse / FDNY ambulance station (proxy — not response time)"
        ),
        loc="lower center",
        ncol=5,
        fontsize=9,
        title_fontsize=9,
        bbox_to_anchor=(0.5, -0.02),
    )
    fig.suptitle(
        "Coverage-gaps map: longer straight-line proxy by MODZCTA\n" + SUBTITLE,
        fontsize=13,
    )
    fig.text(
        0.5,
        -0.06,
        "Boundaries simplified for display. Waterfront/island areas are where the "
        "straight-line proxy is weakest\n(rivers/bridges absent). Longer proxy "
        "does not mean uncovered or unsafe. Dots = listed stations.",
        ha="center",
        fontsize=9,
    )
    return _finish(fig, out / "01_coverage_gaps_map.png")


def chart_distance_bands(data: dict[str, pd.DataFrame], out: Path) -> Path:
    """02: population share per band, fire vs EMS, area counts shown."""
    bands = data["band_summary"]
    counts = _station_counts(data["layer_summary"])
    total_population = int(data["layer_summary"]["total_population"].iloc[0])
    fig, axis = plt.subplots(figsize=(11, 6.2))
    positions = np.arange(len(metrics.BAND_LABELS))
    width = 0.38
    for offset, layer in zip((-width / 2, width / 2), metrics.LAYERS, strict=True):
        rows = bands[bands["layer"] == layer].set_index("band").loc[metrics.BAND_LABELS]
        bars = axis.bar(
            positions + offset,
            rows["population_share"] * 100,
            width=width,
            color=LAYER_COLORS[layer],
            label=f"{LAYER_LABELS[layer]} (n={counts[layer]})",
        )
        for bar, areas in zip(bars, rows["areas"], strict=True):
            axis.annotate(
                f"{int(areas)} areas",
                (bar.get_x() + bar.get_width() / 2, bar.get_height()),
                ha="center",
                va="bottom",
                fontsize=8,
            )
    axis.set_xticks(positions, metrics.BAND_LABELS)
    axis.set_xlabel("Distance band (nearest-station centroid proxy)")
    axis.set_ylabel(f"Share of population (%) — denominator {total_population:,}")
    axis.set_ylim(0, axis.get_ylim()[1] * 1.15)
    axis.legend()
    axis.set_title("Population by distance band, fire vs EMS\n" + SUBTITLE, fontsize=12)
    fig.text(
        0.5,
        -0.01,
        "Project-chosen descriptive bands; no FDNY/NFPA standard is implied. "
        "EMS has about one-sixth as many listed stations as fire.",
        ha="center",
        fontsize=9,
    )
    return _finish(fig, out / "02_distance_bands_population.png")


def chart_distance_distribution(data: dict[str, pd.DataFrame], out: Path) -> Path:
    """03: area histogram + population-weighted cumulative share."""
    coverage = data["area_coverage"]
    counts = _station_counts(data["layer_summary"])
    total_population = int(coverage["pop_est"].sum())
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 6.2))
    cap = 3.0
    bins = np.arange(0, cap + 0.5, 0.25)  # last bin is the >3.0 overflow
    for layer in metrics.LAYERS:
        values = coverage[f"{layer}_nearest_km"].to_numpy(dtype=float)
        capped = np.minimum(values, cap + 0.125)
        axes[0].hist(
            capped,
            bins=bins,
            histtype="step",
            linewidth=2,
            color=LAYER_COLORS[layer],
            label=f"{LAYER_LABELS[layer]} (n={counts[layer]})",
        )
        median = float(np.median(values))
        axes[0].axvline(median, color=LAYER_COLORS[layer], linestyle="--", linewidth=1)
    axes[0].set_xlabel("Nearest-station centroid proxy (km); last bin = >3.0 km")
    axes[0].set_ylabel(f"Areas (denominator {len(coverage)} MODZCTAs)")
    axes[0].set_title("A. Area distribution (dashed = area median)")
    axes[0].legend(fontsize=9)
    for layer in metrics.LAYERS:
        ordered = coverage.sort_values(f"{layer}_nearest_km", kind="mergesort")
        cumulative = np.cumsum(ordered["pop_est"].to_numpy(dtype=float))
        axes[1].step(
            ordered[f"{layer}_nearest_km"],
            cumulative / total_population * 100,
            where="post",
            color=LAYER_COLORS[layer],
            linewidth=2,
            label=f"{LAYER_LABELS[layer]} (n={counts[layer]})",
        )
        weighted_median = float(
            data["layer_summary"]
            .set_index("layer")
            .loc[layer, "pop_weighted_median_nearest_km"]
        )
        axes[1].plot([weighted_median], [50], marker="o", color=LAYER_COLORS[layer])
    for cut in metrics.BAND_CUT_KM:
        axes[1].axvline(cut, color="#999999", linestyle=":", linewidth=1)
    axes[1].set_xlim(0, cap)
    axes[1].set_ylim(0, 100)
    axes[1].set_xlabel("Nearest-station centroid proxy (km, truncated at 3.0)")
    axes[1].set_ylabel(
        f"Cumulative share of population (%) — denominator {total_population:,}"
    )
    axes[1].set_title("B. Population-weighted cumulative (dot = weighted median)")
    axes[1].legend(fontsize=9)
    fig.suptitle(
        "Nearest-station proxy distance distribution\n" + SUBTITLE, fontsize=12
    )
    return _finish(fig, out / "03_nearest_distance_distribution.png")


def chart_assigned_population(data: dict[str, pd.DataFrame], out: Path) -> Path:
    """04: assigned-population histogram + borough assigned totals."""
    assigned = data["station_assigned_population"]
    borough = data["borough_summary"]
    counts = _station_counts(data["layer_summary"])
    fig = plt.figure(figsize=(12.5, 6.4))
    grid = fig.add_gridspec(1, 3, width_ratios=[1, 1, 1.35])
    for index, layer in enumerate(metrics.LAYERS):
        axis = fig.add_subplot(grid[0, index])
        values = assigned.loc[assigned["layer"] == layer, "assigned_population"]
        axis.hist(values / 1000, bins=18, color=LAYER_COLORS[layer])
        median = float(values.median()) / 1000
        q1, q3 = (float(values.quantile(q)) / 1000 for q in (0.25, 0.75))
        axis.axvline(median, color="black", linestyle="--", linewidth=1)
        axis.set_title(
            f"{LAYER_LABELS[layer]} (n={counts[layer]})\n"
            f"median {median:,.0f}k, IQR {q1:,.0f}k–{q3:,.0f}k",
            fontsize=10,
        )
        axis.set_xlabel("Assigned population per station (thousands)")
        axis.set_ylabel("Stations")
    axis = fig.add_subplot(grid[0, 2])
    positions = np.arange(len(metrics.BOROUGH_ORDER))
    width = 0.38
    for offset, layer in zip((-width / 2, width / 2), metrics.LAYERS, strict=True):
        rows = (
            borough[borough["layer"] == layer]
            .set_index("borough")
            .loc[metrics.BOROUGH_ORDER]
        )
        bars = axis.bar(
            positions + offset,
            rows["assigned_population"] / 1e6,
            width=width,
            color=LAYER_COLORS[layer],
            label=f"{LAYER_LABELS[layer]} (n={counts[layer]})",
        )
        for bar, stations in zip(bars, rows["stations"], strict=True):
            axis.annotate(
                f"{int(stations)} stns",
                (bar.get_x() + bar.get_width() / 2, bar.get_height()),
                ha="center",
                va="bottom",
                fontsize=7.5,
                rotation=90,
            )
    axis.set_xticks(
        positions,
        [name.title() for name in metrics.BOROUGH_ORDER],
        rotation=25,
        ha="right",
        fontsize=8.5,
    )
    axis.set_ylabel("Assigned population (millions, by station borough)")
    axis.set_title("Assigned population by station borough", fontsize=10)
    axis.legend(fontsize=8.5, loc="upper left")
    axis.set_ylim(0, 3.55)
    zero_counts = {
        layer: int(
            (assigned.loc[assigned["layer"] == layer, "assigned_areas"] == 0).sum()
        )
        for layer in metrics.LAYERS
    }
    fig.suptitle(
        "Assigned population per station (centroid assignment)\n" + SUBTITLE,
        fontsize=12,
        y=1.04,
    )
    fig.text(
        0.5,
        -0.01,
        f"Stations assigned zero areas: fire {zero_counts['fire']} of "
        f"{counts['fire']}, EMS {zero_counts['ems']} of {counts['ems']} "
        "(included in the histograms).\nCentroid assignment is not a catchment, "
        "service area or workload; assignment crosses borough lines.",
        ha="center",
        fontsize=9,
    )
    return _finish(fig, out / "04_assigned_population_per_station.png")


def chart_redundancy(data: dict[str, pd.DataFrame], out: Path) -> Path:
    """05: population share by stations-within-radius category."""
    redundancy = data["redundancy_summary"]
    counts = _station_counts(data["layer_summary"])
    total_population = int(data["layer_summary"]["total_population"].iloc[0])
    categories = ["0", "1", "2", "3+"]
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 6.2), sharey=True)
    for axis, radius in zip(axes, (1.0, 2.0), strict=True):
        positions = np.arange(len(categories))
        width = 0.38
        for offset, layer in zip((-width / 2, width / 2), metrics.LAYERS, strict=True):
            rows = (
                redundancy[
                    (redundancy["layer"] == layer) & (redundancy["radius_km"] == radius)
                ]
                .set_index("category")
                .loc[categories]
            )
            bars = axis.bar(
                positions + offset,
                rows["population_share"] * 100,
                width=width,
                color=LAYER_COLORS[layer],
                label=f"{LAYER_LABELS[layer]} (n={counts[layer]})",
            )
            for bar, areas in zip(bars, rows["areas"], strict=True):
                axis.annotate(
                    f"{int(areas)}",
                    (bar.get_x() + bar.get_width() / 2, bar.get_height()),
                    ha="center",
                    va="bottom",
                    fontsize=8,
                )
        axis.set_xticks(positions, categories)
        axis.set_xlabel(f"Listed stations within {radius:.0f} km of centroid")
        axis.set_title(f"Within {radius:.0f} km (labels = areas)")
        axis.legend(fontsize=9)
    axes[0].set_ylabel(f"Share of population (%) — denominator {total_population:,}")
    fig.suptitle("Redundancy proximity counts, fire vs EMS\n" + SUBTITLE, fontsize=12)
    fig.text(
        0.5,
        -0.01,
        "Proximity counts only — a second nearby station is not backup "
        "capacity or availability.",
        ha="center",
        fontsize=9,
    )
    return _finish(fig, out / "05_redundancy_proximity_counts.png")


def make_all(processed: Path = PROCESSED, out: Path = CHARTS) -> list[Path]:
    """Build exactly the five plan charts; returns their paths."""
    out.mkdir(parents=True, exist_ok=True)
    data = _load(processed)
    return [
        chart_coverage_map(data, processed, out),
        chart_distance_bands(data, out),
        chart_distance_distribution(data, out),
        chart_assigned_population(data, out),
        chart_redundancy(data, out),
    ]


def main() -> None:
    for path in make_all():
        print(f"{path} ({path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
