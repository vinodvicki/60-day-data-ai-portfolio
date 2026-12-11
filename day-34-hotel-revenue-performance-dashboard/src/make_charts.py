"""Day 34 — the five charts (matplotlib, processed CSVs only).

Every chart names its grain and window, labels axes with units
(room-nights; currency units as recorded; %), and carries the source
line. No unlabelled occupancy/RevPAR, no causal wording: slice
differences are associations.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
CHARTS = ROOT / "outputs" / "charts"
SOURCE_LINE: str = (
    "Source: Antonio, de Almeida & Nunes (2019), CC BY 4.0, via TidyTuesday. "
    "ADR/revenue in currency units as recorded."
)
RESORT_COLOUR: str = "#1b7f79"
CITY_COLOUR: str = "#7a4fa3"
HOTEL_COLOURS: dict[str, str] = {
    "Resort Hotel": RESORT_COLOUR,
    "City Hotel": CITY_COLOUR,
}


def _finish(fig: plt.Figure, out: Path) -> Path:
    """Add source line, save at README-legible size, close."""
    fig.text(0.01, 0.005, SOURCE_LINE, fontsize=7, color="#555555", wrap=True)
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return out


def chart_executive_kpi_trend(weekly: pd.DataFrame, out: Path) -> Path:
    """Chart 1: weekly occupied room-nights (bars) + ADR (line) per hotel.

    Night-date grain, complete ISO weeks only (partial/edge weeks
    excluded and stated). Occupancy-index reference annotated.
    """
    complete = weekly[weekly["is_partial_week"] == False]
    fig, axes = plt.subplots(2, 1, figsize=(12, 7), sharex=True)
    references = {"Resort Hotel": 183.0, "City Hotel": 224.0}
    for axis, hotel in zip(axes, ["Resort Hotel", "City Hotel"], strict=True):
        part = complete[complete["hotel"] == hotel].sort_values("week_start")
        dates = pd.to_datetime(part["week_start"])
        axis.bar(
            dates,
            part["occupied_room_nights"],
            width=6,
            color=HOTEL_COLOURS[hotel],
            alpha=0.55,
            label="Occupied room-nights per week",
        )
        axis.set_ylabel("Occupied room-nights / week")
        axis.set_title(
            f"{hotel} — occupancy index reference "
            f"{references[hotel]:.0f} room-nights/day (95th-percentile day = 100)",
            fontsize=10,
            loc="left",
        )
        twin = axis.twinx()
        twin.plot(
            dates,
            part["adr"],
            color="#c0392b",
            linewidth=1.6,
            label="ADR (night-weighted)",
        )
        twin.set_ylabel("ADR (currency units as recorded)")
        lines, labels = axis.get_legend_handles_labels()
        twin_lines, twin_labels = twin.get_legend_handles_labels()
        axis.legend(
            lines + twin_lines, labels + twin_labels, fontsize=8, loc="upper left"
        )
        axis.grid(axis="y", alpha=0.25)
    axes[-1].set_xlabel("ISO week starting (Monday), night-date grain")
    fig.suptitle(
        "Executive KPI trend — weekly occupied room-nights and ADR by hotel\n"
        "Night-date grain, complete ISO weeks 2015-08-03 to 2017-08-21 "
        "(partial/edge weeks excluded)",
        fontsize=12,
    )
    fig.tight_layout(rect=(0, 0.03, 1, 0.94))
    return _finish(fig, out)


def chart_cancellation_leakage(
    cohort_weekly: pd.DataFrame, slices: pd.DataFrame, out: Path
) -> Path:
    """Chart 2: weekly cancellation split, cancelled room-nights, slices.

    Arrival-cohort grain. The weekly rate is split into Canceled vs
    No-Show (4-week rolling means of each component, complete weeks),
    cancelled room-nights are plotted per week with overall totals,
    and the lead-time slice panel keeps n printed (association only).
    """
    fig, axes = plt.subplots(2, 2, figsize=(13, 8.5))
    complete = cohort_weekly[cohort_weekly["is_partial_week"] == False]

    axis = axes[0][0]
    for hotel in ["Resort Hotel", "City Hotel"]:
        part = complete[complete["hotel"] == hotel].sort_values("week_start").copy()
        dates = pd.to_datetime(part["week_start"])
        for column, style, label in [
            ("canceled_rate", "-", "Canceled"),
            ("no_show_rate", ":", "No-Show"),
        ]:
            rolling = part[column].rolling(4, min_periods=1).mean()
            axis.plot(
                dates,
                100 * rolling,
                color=HOTEL_COLOURS[hotel],
                linestyle=style,
                linewidth=1.8,
                label=f"{hotel} {label}",
            )
    axis.axhline(27.8, color=RESORT_COLOUR, linestyle="--", linewidth=1)
    axis.axhline(41.7, color=CITY_COLOUR, linestyle="--", linewidth=1)
    totals = cohort_weekly.groupby("hotel")[["bookings", "canceled", "no_show"]].sum()
    split_text = "\n".join(
        f"{hotel}: Canceled "
        f"{100 * totals.loc[hotel, 'canceled'] / totals.loc[hotel, 'bookings']:.1f}%"
        f" + No-Show "
        f"{100 * totals.loc[hotel, 'no_show'] / totals.loc[hotel, 'bookings']:.1f}%"
        for hotel in ["Resort Hotel", "City Hotel"]
    )
    axis.text(
        0.01,
        0.96,
        "Dashed: overall combined 27.8% Resort / 41.7% City\n" + split_text,
        transform=axis.transAxes,
        fontsize=8,
        va="top",
    )
    axis.set_ylabel("Rate (% of arrival cohort, 4-week rolling)")
    axis.set_xlabel("Arrival ISO week starting (Monday)")
    axis.set_title(
        "Weekly cancellation rate, Canceled vs No-Show split\n"
        "(arrival-cohort grain, complete weeks)",
        fontsize=10,
    )
    axis.legend(fontsize=8, loc="center right")
    axis.grid(axis="y", alpha=0.25)
    plt.setp(axis.get_xticklabels(), rotation=30, ha="right")

    axis = axes[0][1]
    cancelled_totals = cohort_weekly.groupby("hotel")["cancelled_room_nights"].sum()
    for hotel in ["Resort Hotel", "City Hotel"]:
        part = complete[complete["hotel"] == hotel].sort_values("week_start")
        axis.bar(
            pd.to_datetime(part["week_start"]),
            part["cancelled_room_nights"],
            width=6,
            color=HOTEL_COLOURS[hotel],
            alpha=0.55,
            label=(
                f"{hotel} (total {int(cancelled_totals[hotel]):,} "
                "cancelled room-nights)"
            ),
        )
    axis.set_ylabel("Cancelled room-nights / arrival week")
    axis.set_xlabel("Arrival ISO week starting (Monday)")
    axis.set_title(
        "Cancelled room-nights by arrival week\n"
        "(Canceled + No-Show; complete weeks plotted, totals all weeks)",
        fontsize=10,
    )
    axis.legend(fontsize=8)
    axis.grid(axis="y", alpha=0.25)
    plt.setp(axis.get_xticklabels(), rotation=30, ha="right")

    axis = axes[1][0]
    lead = slices[slices["dimension"] == "lead_time_bucket"].copy()
    order = ["0-7", "8-30", "31-90", "91-180", "181+"]
    lead["sort_key"] = lead["category"].map({name: i for i, name in enumerate(order)})
    lead = lead.sort_values(["hotel", "sort_key"])
    width = 0.38
    positions = range(len(order))
    for offset, hotel in zip(
        [-width / 2, width / 2], ["Resort Hotel", "City Hotel"], strict=True
    ):
        part = lead[lead["hotel"] == hotel]
        axis.bar(
            [pos + offset for pos in positions],
            100 * part["cancellation_rate"],
            width=width,
            color=HOTEL_COLOURS[hotel],
            label=hotel,
        )
        for pos, row in zip(positions, part.itertuples(), strict=True):
            axis.text(
                pos + offset,
                100 * row.cancellation_rate + 1,
                f"n={row.n:,}",
                ha="center",
                fontsize=6.5,
                rotation=90,
            )
    axis.set_xticks(list(positions))
    axis.set_xticklabels(order)
    axis.set_xlabel("Lead-time bucket (days)")
    axis.set_ylabel("Cancellation rate (%)")
    axis.set_title(
        "Cancellation rate by lead-time bucket\n(association only; n printed)",
        fontsize=10,
    )
    axis.legend(fontsize=8)
    axis.grid(axis="y", alpha=0.25)

    axis = axes[1][1]
    axis.axis("off")
    axis.text(
        0.0,
        0.95,
        "How to read this chart\n\n"
        "Top left: of bookings due to arrive in a week, the share that\n"
        "never stayed, split into Canceled (solid) and No-Show (dotted,\n"
        "near 1% throughout). Dashed lines are each hotel's overall\n"
        "combined rate.\n\n"
        "Top right: the room-nights those cancellations and no-shows\n"
        "would have occupied, by arrival week; legend totals cover\n"
        "the full window.\n\n"
        "Bottom left: cancellation rate by lead-time bucket with slice\n"
        "n printed. Slice differences are associations, not causes.",
        fontsize=10,
        va="top",
    )
    fig.suptitle(
        "Cancellation leakage — arrival-cohort grain, 2015-07-01 to 2017-08-31",
        fontsize=12,
    )
    fig.tight_layout(rect=(0, 0.03, 1, 0.95))
    return _finish(fig, out)


def chart_channel_segment_mix(
    mix: pd.DataFrame, slices: pd.DataFrame, out: Path
) -> Path:
    """Chart 3: three shares + cancellation rate, channel and segment.

    Arrival-cohort grain. Top panels: booking, occupied room-night
    and revenue-proxy shares per hotel for both taxonomies (never
    merged). Bottom panels: cancellation rate by channel/segment
    with slice n printed (association only; * = small_n, n < 100).
    """
    share_specs = [
        ("booking_share", "Bookings", ""),
        ("room_night_share", "Room-nights", "//"),
        ("revenue_share", "Revenue proxy", ".."),
    ]
    fig, axes = plt.subplots(2, 2, figsize=(13, 10))
    for column, taxonomy, title in [
        (0, "distribution_channel", "Distribution channel"),
        (1, "market_segment", "Market segment"),
    ]:
        part = mix[mix["taxonomy"] == taxonomy].copy()
        categories = (
            part.groupby("category")["booking_share"].sum().sort_values(ascending=True)
        )
        categories = categories[categories > 0.005]
        labels = list(categories.index)
        axis = axes[0][column]
        height = 0.13
        offsets = [-2.5, -1.5, -0.5, 0.5, 1.5, 2.5]
        combos = [
            (hotel, spec)
            for hotel in ["Resort Hotel", "City Hotel"]
            for spec in share_specs
        ]
        for offset, (hotel, (share_col, share_label, hatch)) in zip(
            offsets, combos, strict=True
        ):
            hotel_part = part[part["hotel"] == hotel].set_index("category")
            shares = [
                (
                    100 * hotel_part.loc[label, share_col]
                    if label in hotel_part.index
                    else 0
                )
                for label in labels
            ]
            axis.barh(
                [pos + offset * height for pos in range(len(labels))],
                shares,
                height=height,
                color=HOTEL_COLOURS[hotel],
                hatch=hatch,
                edgecolor="white",
                label=f"{hotel} — {share_label}",
            )
        axis.set_yticks(list(range(len(labels))))
        axis.set_yticklabels(labels, fontsize=8)
        axis.set_xlabel("Share (%)")
        axis.set_title(
            f"{title}: bookings vs room-nights vs revenue proxy", fontsize=10
        )
        axis.grid(axis="x", alpha=0.25)
        axis.legend(fontsize=7, loc="lower right")

        axis = axes[1][column]
        slice_part = slices[slices["dimension"] == taxonomy].copy()
        slice_labels = (
            slice_part.groupby("category")["n"].sum().sort_values(ascending=True)
        )
        slice_labels = list(slice_labels.index)
        width = 0.38
        for offset, hotel in zip(
            [-width / 2, width / 2], ["Resort Hotel", "City Hotel"], strict=True
        ):
            hotel_part = slice_part[slice_part["hotel"] == hotel].set_index("category")
            rates = [
                (
                    100 * hotel_part.loc[label, "cancellation_rate"]
                    if label in hotel_part.index
                    else 0
                )
                for label in slice_labels
            ]
            axis.barh(
                [pos + offset for pos in range(len(slice_labels))],
                rates,
                height=width,
                color=HOTEL_COLOURS[hotel],
                label=hotel,
            )
            for pos, label in enumerate(slice_labels):
                if label not in hotel_part.index:
                    continue
                row = hotel_part.loc[label]
                marker = "*" if bool(row["small_n"]) else ""
                axis.text(
                    100 * float(row["cancellation_rate"]) + 1,
                    pos + offset,
                    f"n={int(row['n']):,}{marker}",
                    va="center",
                    fontsize=7,
                )
        axis.set_yticks(list(range(len(slice_labels))))
        axis.set_yticklabels(slice_labels, fontsize=8)
        axis.set_xlabel("Cancellation rate (% of bookings, Canceled + No-Show)")
        axis.set_title(
            f"{title}: cancellation rate by category\n"
            "(association only; n printed, * = n < 100)",
            fontsize=10,
        )
        axis.set_xlim(0, 118)
        axis.grid(axis="x", alpha=0.25)
        axis.legend(fontsize=8, loc="center right", bbox_to_anchor=(0.99, 0.42))
    fig.suptitle(
        "Channel and segment mix — arrival-cohort grain, both taxonomies, "
        "never merged\n"
        "Share panels omit categories under 0.5% combined booking share "
        "(in channel_segment_mix.csv)",
        fontsize=12,
    )
    fig.tight_layout(rect=(0, 0.02, 1, 0.95))
    return _finish(fig, out)


def chart_weekday_profile(profile: pd.DataFrame, out: Path) -> Path:
    """Chart 4: weekday room-nights, ADR and occupancy index per hotel.

    Night-date grain. Bars are mean daily occupied room-nights with
    the mean occupancy index (95th-percentile day = 100) printed on
    each bar — the index is exactly proportional to the bar height
    (index = 100 x mean room-nights / reference), so the labels are
    to scale. ADR is the line on the secondary axis. Weekend (Sat/Sun)
    vs weekday means are annotated per panel.
    """
    fig, axes = plt.subplots(1, 2, figsize=(13, 6), sharex=True)
    for axis, hotel in zip(axes, ["Resort Hotel", "City Hotel"], strict=True):
        part = profile[profile["hotel"] == hotel].sort_values("weekday_num")
        colours = [
            "#c0392b" if weekend else HOTEL_COLOURS[hotel]
            for weekend in part["is_weekend"]
        ]
        axis.bar(
            part["weekday"],
            part["mean_occupied_room_nights"],
            color=colours,
            alpha=0.75,
            label="Mean occupied room-nights/day (index printed on bar)",
        )
        for row in part.itertuples():
            axis.text(
                row.weekday,
                row.mean_occupied_room_nights + 2,
                f"{row.mean_occupancy_index:.1f}",
                ha="center",
                fontsize=8,
                fontweight="bold",
            )
        axis.set_ylabel("Mean occupied room-nights / day")
        axis.set_ylim(0, float(part["mean_occupied_room_nights"].max()) * 1.18)
        reference = float(part["occupancy_reference_daily"].iloc[0])
        weighted = part.groupby("is_weekend").apply(
            lambda group: group["total_occupied_room_nights"].sum()
            / group["days"].sum(),
            include_groups=False,
        )
        weekday_mean = float(weighted.loc[False])
        weekend_mean = float(weighted.loc[True])
        axis.set_title(
            f"{hotel} — occupancy index reference {reference:.0f}/day "
            "(95th-percentile day = 100)\n"
            f"Weekday mean {weekday_mean:.1f} room-nights/day "
            f"(index {100 * weekday_mean / reference:.1f}) vs weekend "
            f"{weekend_mean:.1f} (index {100 * weekend_mean / reference:.1f})",
            fontsize=10,
        )
        twin = axis.twinx()
        twin.plot(
            part["weekday"],
            part["adr"],
            color="#222222",
            marker="o",
            linewidth=1.8,
            label="ADR (night-weighted)",
        )
        twin.set_ylabel("ADR (currency units as recorded)")
        twin.set_ylim(float(part["adr"].min()) * 0.85, float(part["adr"].max()) * 1.15)
        lines, labels = axis.get_legend_handles_labels()
        twin_lines, twin_labels = twin.get_legend_handles_labels()
        axis.legend(lines + twin_lines, labels + twin_labels, fontsize=8)
        axis.grid(axis="y", alpha=0.25)
    fig.suptitle(
        "Weekday profile — mean daily occupied room-nights, occupancy index "
        "(on bars) and ADR\n"
        "Night-date grain, non-edge dates 2015-08-01 to 2017-08-31 "
        "(red = Sat/Sun)",
        fontsize=12,
    )
    fig.tight_layout(rect=(0, 0.04, 1, 0.92))
    return _finish(fig, out)


def chart_forecast_benchmark(benchmark: pd.DataFrame, out: Path) -> Path:
    """Chart 5: seasonal-naive backtest actual vs forecast per hotel."""
    weeks = benchmark[benchmark["row_type"] == "week"]
    summary = benchmark[benchmark["row_type"] == "summary"].set_index("hotel")
    fig, axes = plt.subplots(2, 1, figsize=(12, 7), sharex=True)
    for axis, hotel in zip(axes, ["Resort Hotel", "City Hotel"], strict=True):
        part = weeks[weeks["hotel"] == hotel].sort_values("week_start")
        dates = pd.to_datetime(part["week_start"])
        axis.plot(
            dates,
            part["actual_occupied_room_nights"],
            color="#222222",
            linewidth=1.8,
            label="Actual",
        )
        axis.plot(
            dates,
            part["seasonal_naive_forecast"],
            color=HOTEL_COLOURS[hotel],
            linestyle="--",
            linewidth=1.6,
            label="Seasonal-naive forecast (t-52)",
        )
        row = summary.loc[hotel]
        axis.set_title(
            f"{hotel} — MAE {row['mae_seasonal_naive']:.1f} room-nights, "
            f"MAPE {100 * row['mape_seasonal_naive']:.1f}% (t-52) vs "
            f"MAE {row['mae_naive']:.1f}, MAPE {100 * row['mape_naive']:.1f}% (t-1)",
            fontsize=10,
            loc="left",
        )
        axis.set_ylabel("Occupied room-nights / week")
        axis.legend(fontsize=8)
        axis.grid(axis="y", alpha=0.25)
    axes[-1].set_xlabel("ISO week starting (Monday), night-date grain")
    fig.suptitle(
        "Seasonal-naive benchmark backtest — final 52 complete weeks\n"
        "Benchmark, not a forecasting model; no future forecast is published",
        fontsize=12,
    )
    fig.tight_layout(rect=(0, 0.03, 1, 0.94))
    return _finish(fig, out)


def make_all_charts(processed_dir: Path, charts_dir: Path) -> list[Path]:
    """Build exactly the five charts from processed CSVs."""
    weekly = pd.read_csv(processed_dir / "weekly_night_kpis.csv")
    cohort = pd.read_csv(processed_dir / "arrival_cohort_weekly.csv")
    slices = pd.read_csv(processed_dir / "cancellation_summary.csv")
    mix = pd.read_csv(processed_dir / "channel_segment_mix.csv", keep_default_na=False)
    profile = pd.read_csv(processed_dir / "weekday_profile.csv")
    benchmark = pd.read_csv(processed_dir / "forecast_benchmark.csv")
    return [
        chart_executive_kpi_trend(weekly, charts_dir / "01_executive_kpi_trend.png"),
        chart_cancellation_leakage(
            cohort, slices, charts_dir / "02_cancellation_leakage.png"
        ),
        chart_channel_segment_mix(
            mix, slices, charts_dir / "03_channel_segment_mix.png"
        ),
        chart_weekday_profile(profile, charts_dir / "04_weekday_profile.png"),
        chart_forecast_benchmark(benchmark, charts_dir / "05_forecast_benchmark.png"),
    ]


def main() -> int:
    """Build all charts into outputs/charts/."""
    paths = make_all_charts(PROCESSED, CHARTS)
    for path in paths:
        print(f"Wrote {path} ({path.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
