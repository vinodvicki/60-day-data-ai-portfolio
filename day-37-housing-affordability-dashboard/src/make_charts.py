"""Day 37 — five charts from processed CSVs (offline, plan §6).

Every ratio chart carries its caveat caption: screening ratios, not
mortgage affordability; ZHVI is a typical home value, not a median sale
price; state rent is ACS gross rent while metro rent is ZORI market
rent — the two price-to-rent series are never spliced or jointly
ranked. No 30% cost-burden line is drawn anywhere (plan §3.2).
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

try:
    from src import tile_map
except ImportError:  # pragma: no cover - direct script execution
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from src import tile_map

SOURCE_NOTE: str = (
    "Source: Zillow Research (ZHVI/ZORI); U.S. Census Bureau ACS 1-year; FHFA"
)
CAVEAT: str = (
    "Screening ratios only — not mortgage affordability (no rate, down "
    "payment, tax or insurance modelled)."
)
BLUE: str = "#2b6cb0"
ORANGE: str = "#c05621"
GREY: str = "#a0aec0"
DARK: str = "#2d3748"


def project_root() -> Path:
    """Day folder root, resolved from this file."""
    return Path(__file__).resolve().parents[1]


def _save(fig: Any, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return path


def _caption(fig: Any, text: str) -> None:
    fig.text(0.01, -0.01, text, fontsize=8, color=DARK, ha="left", va="top", wrap=True)


def chart_tile_map(processed: Path, out: Path) -> Path:
    """01: tile-grid affordability map, both 2025 state ratios."""
    panel = pd.read_csv(processed / "state_affordability_annual.csv")
    latest = panel[panel["year"] == 2025]
    pti = dict(zip(latest["state_abbr"], latest["price_to_income"], strict=True))
    rti = dict(zip(latest["state_abbr"], latest["rent_to_income_pct"], strict=True))
    fig = tile_map.two_panel_figure(
        pti,
        rti,
        "Price-to-income, 2025",
        "Median-rent-to-median-income, 2025",
        left_format="{:.1f}",
        right_format="{:.0f}%",
        left_label="years of median HH income",
        right_label="% of median HH income",
    )
    fig.suptitle(
        "Housing affordability by state — tile-grid map (51 states incl. DC)",
        fontsize=14,
        fontweight="bold",
    )
    _caption(
        fig,
        f"{CAVEAT} State ratios mix metros and rural areas within a state; "
        "DC is a city-state. Rent ratio uses ACS gross rent and an "
        f"all-household income denominator (a proxy, not renter burden). "
        f"{SOURCE_NOTE}.",
    )
    return _save(fig, out)


def chart_scatter(processed: Path, out: Path) -> Path:
    """02: 2025 price-to-income vs rent-to-income scatter, extremes labelled."""
    panel = pd.read_csv(processed / "state_affordability_annual.csv")
    sub = panel[panel["year"] == 2025].copy()
    fig, ax = plt.subplots(figsize=(10, 6.5))
    ax.scatter(
        sub["rent_to_income_pct"],
        sub["price_to_income"],
        color=BLUE,
        edgecolor="white",
        s=70,
        zorder=3,
    )
    median_x = float(sub["rent_to_income_pct"].median())
    median_y = float(sub["price_to_income"].median())
    ax.axvline(median_x, color=GREY, linestyle="--", linewidth=1)
    ax.axhline(median_y, color=GREY, linestyle="--", linewidth=1)
    labelled = pd.concat(
        [
            sub.nlargest(4, "price_to_income"),
            sub.nsmallest(3, "price_to_income"),
            sub.nlargest(2, "rent_to_income_pct"),
            sub.nsmallest(2, "rent_to_income_pct"),
            sub[sub["state_abbr"] == "DC"],
        ]
    ).drop_duplicates(subset=["state_abbr"])
    for record in labelled.to_dict("records"):
        ax.annotate(
            str(record["state_abbr"]),
            (record["rent_to_income_pct"], record["price_to_income"]),
            textcoords="offset points",
            xytext=(5, 5),
            fontsize=9,
            fontweight="bold",
        )
    ax.set_xlabel("Median-rent-to-median-income ratio, 2025 (% of median HH income)")
    ax.set_ylabel("Price-to-income, 2025 (years of median HH income)")
    ax.set_title(
        "Owning vs renting pressure by state, 2025 (51 states incl. DC)",
        fontweight="bold",
    )
    ax.grid(alpha=0.25)
    _caption(
        fig,
        f"Dashed lines are median-state values. No 30% line: that threshold "
        f"applies to individual households, not this ratio. {CAVEAT} "
        f"{SOURCE_NOTE}.",
    )
    return _save(fig, out)


def chart_trends(processed: Path, out: Path) -> Path:
    """03: indexed median-state trends + FHFA vs ZHVI growth cross-check."""
    national = pd.read_csv(processed / "national_trend_indexed.csv")
    panel_years = national[national["year"].between(2021, 2025)]
    crosscheck = pd.read_csv(processed / "fhfa_growth_crosscheck.csv")
    primary = crosscheck[crosscheck["flavour"] == "purchase-only"]
    fig, (top, bottom) = plt.subplots(2, 1, figsize=(10, 8))
    for column, label, colour in (
        ("zhvi_index_2021", "Typical home value (ZHVI, annual mean)", BLUE),
        ("income_index_2021", "Median HH income (ACS)", ORANGE),
        ("rent_index_2021", "Median gross rent (ACS)", "#276749"),
    ):
        top.plot(
            panel_years["year"],
            panel_years[column],
            marker="o",
            label=label,
            color=colour,
            linewidth=2,
        )
    top.set_xticks([2021, 2022, 2023, 2024, 2025])
    top.set_ylabel("Index, 2021 = 100 (nominal)")
    top.set_title(
        "Median state (not population-weighted, not a U.S. estimate): "
        "values, income, rent",
        fontweight="bold",
        fontsize=11,
    )
    top.legend(fontsize=9)
    top.grid(alpha=0.25)
    bottom.scatter(
        primary["zhvi_growth_2021_2025_pct"],
        primary["fhfa_growth_2021_2025_pct"],
        color=BLUE,
        edgecolor="white",
        s=60,
        zorder=3,
    )
    low = (
        min(
            primary["zhvi_growth_2021_2025_pct"].min(),
            primary["fhfa_growth_2021_2025_pct"].min(),
        )
        - 2
    )
    high = (
        max(
            primary["zhvi_growth_2021_2025_pct"].max(),
            primary["fhfa_growth_2021_2025_pct"].max(),
        )
        + 2
    )
    bottom.plot(
        [low, high],
        [low, high],
        color=GREY,
        linestyle="--",
        linewidth=1,
        label="equal growth",
    )
    extremes = pd.concat(
        [
            primary.nlargest(2, "gap_2021_2025_pp"),
            primary.nsmallest(2, "gap_2021_2025_pp"),
        ]
    ).drop_duplicates(subset=["state_abbr"])
    for record in extremes.to_dict("records"):
        bottom.annotate(
            str(record["state_abbr"]),
            (record["zhvi_growth_2021_2025_pct"], record["fhfa_growth_2021_2025_pct"]),
            textcoords="offset points",
            xytext=(5, 5),
            fontsize=9,
            fontweight="bold",
        )
    bottom.set_xlabel("ZHVI annual-mean growth 2021-2025 (% nominal)")
    bottom.set_ylabel("FHFA purchase-only (SA) growth 2021-2025 (%)")
    bottom.set_title(
        "Cross-check: FHFA repeat-sales index vs ZHVI typical value, by state",
        fontweight="bold",
        fontsize=11,
    )
    bottom.legend(fontsize=9)
    bottom.grid(alpha=0.25)
    _caption(
        fig,
        "FHFA is a repeat-sales index (growth only, arbitrary base); "
        "divergence from ZHVI is expected and reported, not averaged. "
        f"{SOURCE_NOTE}.",
    )
    fig.tight_layout()
    return _save(fig, out)


def chart_metro(processed: Path, out: Path) -> Path:
    """04: metro price-to-rent lines 2015-2026 + latest ranking bars."""
    monthly = pd.read_csv(processed / "metro_price_to_rent_monthly.csv")
    latest = pd.read_csv(processed / "metro_price_to_rent_latest.csv")
    ranked = latest[latest["rank"].notna()].sort_values(
        ["price_to_rent", "metro"], ascending=[True, True], kind="mergesort"
    )
    us_value = float(
        latest.loc[latest["metro"] == "United States", "price_to_rent"].iloc[0]
    )
    highlighted = {
        str(ranked.iloc[-1]["metro"]): ORANGE,
        str(ranked.iloc[0]["metro"]): "#276749",
        str(ranked.iloc[len(ranked) // 2]["metro"]): BLUE,
        "United States": DARK,
    }
    fig, (top, bottom) = plt.subplots(2, 1, figsize=(11, 8.5))
    for metro, group in monthly.groupby("metro"):
        group = group.sort_values("month", kind="mergesort")
        dates = pd.to_datetime(group["month"] + "-01")
        if metro in highlighted:
            top.plot(
                dates,
                group["price_to_rent"],
                label=str(metro),
                color=highlighted[str(metro)],
                linewidth=2,
            )
        else:
            top.plot(
                dates, group["price_to_rent"], color=GREY, linewidth=0.7, alpha=0.55
            )
    top.set_ylabel("Price-to-rent (ZHVI / 12 x ZORI)")
    top.set_title(
        "Metro price-to-rent, 2015-2026: U.S. + 25 largest metros "
        "(highest / median / lowest highlighted)",
        fontweight="bold",
        fontsize=11,
    )
    top.legend(fontsize=9, ncol=2)
    top.grid(alpha=0.25)
    bottom.barh(ranked["metro"], ranked["price_to_rent"], color=BLUE)
    bottom.axvline(
        us_value,
        color=DARK,
        linestyle="--",
        linewidth=1.2,
        label=f"United States ({us_value:.1f})",
    )
    bottom.set_xlabel("Price-to-rent at latest month (2026-10)")
    bottom.set_title("Latest-month ranking, 25 metros", fontweight="bold", fontsize=11)
    bottom.tick_params(labelsize=8)
    bottom.legend(fontsize=9)
    bottom.grid(axis="x", alpha=0.25)
    _caption(
        fig,
        "Market-rent (ZORI, asking/new-lease) concept at metro geography — "
        "not comparable to the state ACS price-to-rent. High price-to-rent "
        f"is a relative own-vs-rent signal, not 'overvalued'. {SOURCE_NOTE}.",
    )
    fig.tight_layout()
    return _save(fig, out)


def chart_ranking(processed: Path, out: Path) -> Path:
    """05: state price-to-income dumbbell, 2021 vs 2025, all 51 states."""
    panel = pd.read_csv(processed / "state_affordability_annual.csv")
    wide = panel.pivot(index="state_abbr", columns="year", values="price_to_income")
    wide = wide.sort_values(
        [2025, "state_abbr"], ascending=[True, True], kind="mergesort"
    )
    fig, ax = plt.subplots(figsize=(10, 12))
    positions = range(len(wide))
    ax.hlines(positions, wide[2021], wide[2025], color=GREY, linewidth=1.4)
    ax.scatter(wide[2021], positions, color=GREY, s=42, label="2021", zorder=3)
    ax.scatter(wide[2025], positions, color=ORANGE, s=52, label="2025", zorder=3)
    ax.set_yticks(list(positions))
    ax.set_yticklabels(list(wide.index), fontsize=9)
    ax.set_xlabel("Price-to-income (years of median HH income)")
    ax.set_title(
        "State price-to-income ranking, 2021 vs 2025 (51 states)", fontweight="bold"
    )
    ax.legend(fontsize=10)
    ax.grid(axis="x", alpha=0.25)
    _caption(
        fig,
        "ACS income margins of error are in the processed CSV; small gaps "
        f"may be sampling noise. {CAVEAT} {SOURCE_NOTE}.",
    )
    return _save(fig, out)


CHARTS: tuple[tuple[str, Any], ...] = (
    ("01_tile_grid_affordability_map.png", chart_tile_map),
    ("02_price_vs_rent_to_income_scatter.png", chart_scatter),
    ("03_indexed_trends_fhfa_crosscheck.png", chart_trends),
    ("04_metro_price_to_rent.png", chart_metro),
    ("05_state_ranking_2021_vs_2025.png", chart_ranking),
)


def make_all(root: Path | None = None) -> list[Path]:
    """Render all five charts from the processed CSVs."""
    base = root or project_root()
    processed = base / "data" / "processed"
    charts_dir = base / "outputs" / "charts"
    return [func(processed, charts_dir / name) for name, func in CHARTS]


def main() -> int:
    """CLI entry point."""
    for path in make_all():
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
