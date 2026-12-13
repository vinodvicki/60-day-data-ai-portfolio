"""Day 36 — five charts from processed CSVs (offline, plan §6).

Every ADR axis/caption states "currency units as recorded"; small-n slices
(< 100 eligible realised bookings) are hatched/flagged and unranked; the
small-n Undefined channel parity bar is suppressed (CSV row kept).
``adr`` is achieved rate, not a published rack/BAR rate.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

RESORT_COLOUR: str = "#c05621"
CITY_COLOUR: str = "#2b6cb0"
COMBINED_COLOUR: str = "#4a5568"
CURRENCY_NOTE: str = "currency units as recorded"


def project_root() -> Path:
    """Day folder root from this file's location."""
    return Path(__file__).resolve().parents[1]


def lead_time_n_label(eligible_realised_bookings: float) -> str:
    """Chart 04 n label: eligible realised bookings, not total bookings."""
    return f"n={int(eligible_realised_bookings)}"


def charted_crude_parity(crude_parity: float, small_n: bool) -> float:
    """Crude parity to draw; small-n channels are suppressed, kept in CSV."""
    return float("nan") if small_n else float(crude_parity)


def _save(fig: Any, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return path


def chart_monthly_index(processed: Path, out: Path) -> Path:
    """01: monthly realised ADR + booked sensitivity; index vs combined."""
    monthly = pd.read_csv(processed / "monthly_adr_index.csv")
    fig, (top, bottom) = plt.subplots(2, 1, figsize=(11, 7), sharex=True)
    for hotel, colour in (
        ("Resort Hotel", RESORT_COLOUR),
        ("City Hotel", CITY_COLOUR),
        ("Combined", COMBINED_COLOUR),
    ):
        sub = monthly[monthly["hotel"] == hotel]
        top.plot(
            sub["arrival_month"],
            sub["realised_adr"],
            label=f"{hotel} realised",
            color=colour,
            linewidth=2 if hotel != "Combined" else 1.2,
            linestyle="-" if hotel != "Combined" else "--",
        )
        if hotel != "Combined":
            top.plot(
                sub["arrival_month"],
                sub["booked_adr"],
                label=f"{hotel} booked (sensitivity)",
                color=colour,
                linewidth=1,
                linestyle=":",
            )
            bottom.plot(
                sub["arrival_month"],
                sub["rate_index_vs_combined"],
                label=hotel,
                color=colour,
                linewidth=2,
            )
    top.set_ylabel(f"Realised ADR ({CURRENCY_NOTE})")
    top.set_title(
        "Monthly realised ADR by arrival month (achieved rate, not published rate)"
    )
    top.legend(fontsize=8, ncol=3)
    top.grid(alpha=0.3)
    bottom.axhline(100, color="black", linewidth=1)
    bottom.set_ylabel("Rate index vs combined\ntwo-property market (=100)")
    bottom.set_xlabel("Arrival month (2015-07 to 2017-08, 26 months)")
    bottom.legend(fontsize=8)
    bottom.grid(alpha=0.3)
    plt.setp(bottom.get_xticklabels(), rotation=60, ha="left", fontsize=8)
    fig.text(
        0.01,
        -0.02,
        "Booked ADR (dotted) includes cancelled/no-show rates never realised. "
        "Two properties in different markets (Algarve resort vs Lisbon city) — "
        "not a competitor set.",
        fontsize=8,
        wrap=True,
    )
    return _save(fig, out / "01_monthly_adr_index.png")


def chart_room_type_premium(processed: Path, out: Path) -> Path:
    """02: within-hotel room-type premium % vs modal base code."""
    premiums = pd.read_csv(processed / "room_type_premiums.csv")
    fig, axes = plt.subplots(1, 2, figsize=(11, 5), sharex=True)
    for ax, hotel, colour in zip(
        axes, ("Resort Hotel", "City Hotel"), (RESORT_COLOUR, CITY_COLOUR), strict=True
    ):
        sub = premiums[premiums["hotel"] == hotel].sort_values("premium_pct_vs_base")
        bars = ax.barh(
            sub["reserved_room_type"],
            sub["premium_pct_vs_base"],
            color=colour,
            alpha=0.85,
        )
        for bar, (_, row) in zip(bars, sub.iterrows(), strict=True):
            if bool(row["small_n"]):
                bar.set_hatch("///")
                bar.set_alpha(0.45)
            ax.text(
                float(row["premium_pct_vs_base"]),
                bar.get_y() + bar.get_height() / 2,
                f" n={int(row['eligible_realised_bookings'])}",
                va="center",
                fontsize=8,
            )
        base = str(sub.loc[sub["is_base"], "reserved_room_type"].iloc[0])
        ax.axvline(0, color="black", linewidth=1)
        ax.set_title(f"{hotel} (base code {base} = 0%)")
        ax.set_xlabel("Premium vs base code (%)")
        ax.grid(axis="x", alpha=0.3)
    fig.suptitle(
        "Reserved room-type premium within hotel (anonymised codes; "
        "hatched = small n < 100, unranked)"
    )
    fig.text(
        0.01,
        -0.02,
        f"Realised ADR in {CURRENCY_NOTE}; codes are property-specific — "
        "no cross-hotel same-letter comparison, no product ranking. "
        "Code P has zero eligible realised bookings at both hotels (see CSV).",
        fontsize=8,
    )
    return _save(fig, out / "02_room_type_premium.png")


def chart_channel_parity_segment(processed: Path, out: Path) -> Path:
    """03: channel parity vs Direct (crude + standardised) and segment ADR."""
    parity = pd.read_csv(processed / "channel_parity.csv")
    segment = pd.read_csv(processed / "segment_adr.csv")
    fig, (left, right) = plt.subplots(1, 2, figsize=(12, 5.5))
    channels = ["TA/TO", "Direct", "Corporate", "GDS", "Undefined"]
    x = range(len(channels))
    width = 0.38
    for offset, hotel, colour in (
        (-width / 2, "Resort Hotel", RESORT_COLOUR),
        (width / 2, "City Hotel", CITY_COLOUR),
    ):
        sub = parity[parity["hotel"] == hotel].set_index("distribution_channel")
        crude = [
            charted_crude_parity(
                float(sub.loc[c, "crude_parity_vs_direct"]),
                bool(sub.loc[c, "small_n"]),
            )
            for c in channels
        ]
        std = [sub.loc[c, "standardised_parity_vs_direct"] for c in channels]
        bars = left.bar(
            [i + offset for i in x], crude, width=width, label=hotel, color=colour
        )
        for bar, channel in zip(bars, channels, strict=True):
            if bool(sub.loc[channel, "small_n"]) or bool(sub.loc[channel, "absent"]):
                bar.set_hatch("///")
                bar.set_alpha(0.45)
        left.scatter(
            [i + offset for i in x],
            std,
            color="black",
            marker="D",
            s=28,
            label=f"{hotel} month-standardised",
            zorder=5,
        )
    left.axhline(100, color="black", linewidth=1)
    left.set_xticks(list(x), channels, rotation=20)
    left.set_ylabel("Channel parity vs Direct (=100)")
    left.set_title("Channel parity: crude bars, standardised diamonds")
    left.legend(fontsize=7)
    left.grid(axis="y", alpha=0.3)
    segments = sorted(segment["market_segment"].unique())
    y = range(len(segments))
    for offset, hotel, colour in (
        (-width / 2, "Resort Hotel", RESORT_COLOUR),
        (width / 2, "City Hotel", CITY_COLOUR),
    ):
        sub = segment[segment["hotel"] == hotel].set_index("market_segment")
        values = [
            sub.loc[s, "realised_adr"] if s in sub.index else float("nan")
            for s in segments
        ]
        bars = right.barh(
            [i + offset for i in y], values, height=width, label=hotel, color=colour
        )
        for bar, seg in zip(bars, segments, strict=True):
            if seg in sub.index and bool(sub.loc[seg, "small_n"]):
                bar.set_hatch("///")
                bar.set_alpha(0.45)
    right.set_yticks(list(y), segments, fontsize=8)
    right.set_xlabel(f"Realised ADR ({CURRENCY_NOTE})")
    right.set_title("Segment realised ADR (separate taxonomy)")
    right.legend(fontsize=8)
    right.grid(axis="x", alpha=0.3)
    fig.suptitle("Channel parity and segment ADR — gross achieved-rate gaps only")
    fig.text(
        0.01,
        -0.03,
        "No taxes/fees/commissions: parity is never net revenue. Standardisation "
        "removes arrival-month mix only. GDS absent at Resort (no bar, not zero); "
        "Undefined parity not charted (small-n: Resort 1 eligible realised "
        "booking, City 0; values in channel_parity.csv, unranked).",
        fontsize=8,
    )
    return _save(fig, out / "03_channel_parity_segment.png")


def chart_lead_time(processed: Path, out: Path) -> Path:
    """04: realised vs booked ADR by lead-time band + did-not-stay overlay."""
    lead = pd.read_csv(processed / "lead_time_curve.csv")
    bands = ["0-7", "8-30", "31-90", "91-180", "181-365", "366+"]
    fig, axes = plt.subplots(1, 2, figsize=(11, 5), sharey=True)
    for ax, hotel, colour in zip(
        axes, ("Resort Hotel", "City Hotel"), (RESORT_COLOUR, CITY_COLOUR), strict=True
    ):
        sub = lead[lead["hotel"] == hotel].set_index("lead_time_band").loc[bands]
        ax.plot(bands, sub["realised_adr"], marker="o", color=colour, label="Realised")
        ax.plot(
            bands,
            sub["booked_adr"],
            marker="s",
            color=colour,
            linestyle="--",
            label="Booked (sensitivity)",
        )
        for band, row in sub.iterrows():
            ax.annotate(
                lead_time_n_label(float(row["eligible_realised_bookings"])),
                (band, float(row["realised_adr"])),
                fontsize=7,
                textcoords="offset points",
                xytext=(0, 6),
                ha="center",
            )
        ax.set_title(hotel)
        ax.set_xlabel("Lead-time band (days)")
        ax.tick_params(axis="x", rotation=30)
        ax.grid(alpha=0.3)
        twin = ax.twinx()
        twin.bar(bands, 100 * sub["did_not_stay_rate"], color="grey", alpha=0.25)
        twin.set_ylabel("Did-not-stay rate (%)")
        twin.set_ylim(0, 100)
        ax.legend(fontsize=8)
    axes[0].set_ylabel(f"ADR ({CURRENCY_NOTE})")
    fig.suptitle("Lead-time curve: realised ADR is a survivor rate")
    fig.text(
        0.01,
        -0.08,
        "n = eligible realised bookings per band (not total bookings). "
        "Grey bars: did-not-stay rate. The realised-booked gap at long lead is "
        "largely cancellation selection, not a pricing lever.",
        fontsize=8,
    )
    return _save(fig, out / "04_lead_time_curve.png")


def chart_forecast(processed: Path, out: Path) -> Path:
    """05: history + Sep-Dec 2017 headline scenario with 80% interval."""
    forecast = pd.read_csv(processed / "forecast_monthly.csv")
    scores = pd.read_csv(processed / "forecast_scores.csv")
    fig, axes = plt.subplots(1, 2, figsize=(11, 5), sharey=True)
    for ax, hotel, colour in zip(
        axes, ("Resort Hotel", "City Hotel"), (RESORT_COLOUR, CITY_COLOUR), strict=True
    ):
        headline = forecast[
            (forecast["hotel"] == hotel) & (forecast["is_headline"])
        ].sort_values("month")
        history = headline[~headline["is_forecast"]]
        future = headline[headline["is_forecast"]]
        method = str(headline["method"].iloc[0])
        mape = float(
            scores[
                (scores["hotel"] == hotel)
                & (scores["method"] == method)
                & (scores["horizon"] == "pooled")
            ]["mape_pct"].iloc[0]
        )
        ax.plot(history["month"], history["actual_adr"], color=colour, label="Actual")
        ax.plot(
            future["month"],
            future["forecast_adr"],
            color=colour,
            linestyle="--",
            marker="o",
            label="Scenario forecast",
        )
        ax.fill_between(
            future["month"],
            future["interval_low"],
            future["interval_high"],
            color=colour,
            alpha=0.2,
            label="80% backtest-residual interval (9 origins)",
        )
        ax.set_title(f"{hotel}\n{method}, backtest pooled MAPE {mape:.2f}%")
        ax.set_xlabel("Arrival month")
        ax.tick_params(axis="x", rotation=60, labelsize=7)
        for label in ax.get_xticklabels()[::3]:
            label.set_visible(True)
        ax.grid(alpha=0.3)
        ax.legend(fontsize=7)
    axes[0].set_ylabel(f"Realised ADR ({CURRENCY_NOTE})")
    fig.suptitle("Sep-Dec 2017 ADR scenario — scenario, not promise", y=1.04)
    fig.text(
        0.01,
        -0.08,
        "Backtested on 26 monthly points (9 origins, h=1-4); interval is "
        "indicative, not validated coverage. Never a pricing recommendation.",
        fontsize=8,
    )
    return _save(fig, out / "05_adr_forecast.png")


CHART_BUILDERS: tuple[Any, ...] = (
    chart_monthly_index,
    chart_room_type_premium,
    chart_channel_parity_segment,
    chart_lead_time,
    chart_forecast,
)


def make_all_charts(root: Path | None = None) -> list[Path]:
    """Build all five named charts from data/processed into outputs/charts."""
    base = root if root is not None else project_root()
    processed = base / "data" / "processed"
    out = base / "outputs" / "charts"
    return [builder(processed, out) for builder in CHART_BUILDERS]


def main() -> int:
    """CLI entry point."""
    for path in make_all_charts():
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
