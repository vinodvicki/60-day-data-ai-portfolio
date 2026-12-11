"""Day 34 — Hotel Revenue Performance Dashboard (Streamlit).

Reads ONLY data/processed/*.csv, data/data_source.json and
outputs/charts/*.png — never fetches. Sections: (1) title, attribution
and honesty banner; (2) hotel/date filters; (3) KPI tiles; (4) weekly
trend; (5) cancellation leakage; (6) channel/segment mix; (7) weekday
profile; (8) scenario occupancy/RevPAR with an explicit assumed-rooms
slider; (9) seasonal-naive benchmark; (10) KPI definitions; (11)
methodology and limitations.

Occupancy and RevPAR are not observed in this dataset (no room
inventory). Only the labelled occupancy index (95th-percentile day =
100) and scenario figures (explicit assumed rooms) are shown. ADR and
revenue are in currency units as recorded.
"""

from __future__ import annotations

import json
import math
from datetime import date
from pathlib import Path
from typing import Any, cast

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
CHARTS = ROOT / "outputs" / "charts"
ATTRIBUTION = (
    "Data: Antonio, N., de Almeida, A. & Nunes, L. (2019). Hotel booking "
    "demand datasets. Data in Brief, 22, 41-49. "
    "DOI 10.1016/j.dib.2018.11.126 (CC BY 4.0), via the TidyTuesday "
    "mirror (2020-02-11)."
)
HONESTY = (
    "Occupancy and RevPAR are not observed in this dataset (no room "
    "inventory). The occupancy index (95th-percentile day = 100) and "
    "scenario figures (explicit assumed rooms) are labelled proxies — "
    "see docs/kpi_definitions.md. ADR and revenue are in currency units "
    "as recorded (currency not stated in the source)."
)


def load_data() -> dict[str, Any]:
    """Load committed processed tables and the fetch record."""
    data: dict[str, Any] = {
        "summary": pd.read_csv(PROCESSED / "kpi_summary.csv"),
        "daily": pd.read_csv(PROCESSED / "daily_night_kpis.csv"),
        "weekly": pd.read_csv(PROCESSED / "weekly_night_kpis.csv"),
        "cohort": pd.read_csv(PROCESSED / "arrival_cohort_weekly.csv"),
        "slices": pd.read_csv(PROCESSED / "cancellation_summary.csv"),
        "mix": pd.read_csv(
            PROCESSED / "channel_segment_mix.csv", keep_default_na=False
        ),
        "weekday": pd.read_csv(PROCESSED / "weekday_profile.csv"),
        "benchmark": pd.read_csv(PROCESSED / "forecast_benchmark.csv"),
        "audit": pd.read_csv(PROCESSED / "cleaning_audit.csv"),
        "record": json.loads(
            (ROOT / "data" / "data_source.json").read_text(encoding="utf-8")
        ),
    }
    return data


def main() -> None:
    """Render the executive dashboard."""
    st.set_page_config(page_title="Hotel Revenue Performance Dashboard", layout="wide")
    data = load_data()
    summary = cast(pd.DataFrame, data["summary"])
    daily = cast(pd.DataFrame, data["daily"])
    weekly = cast(pd.DataFrame, data["weekly"])
    cohort = cast(pd.DataFrame, data["cohort"])
    slices = cast(pd.DataFrame, data["slices"])
    mix = cast(pd.DataFrame, data["mix"])
    weekday = cast(pd.DataFrame, data["weekday"])
    benchmark = cast(pd.DataFrame, data["benchmark"])
    audit = cast(pd.DataFrame, data["audit"])
    record = cast(dict[str, Any], data["record"])

    st.title("Hotel Revenue Performance Dashboard")
    st.caption(ATTRIBUTION)
    st.warning(HONESTY)
    if record.get("synthetic"):
        st.error("SYNTHETIC — illustrative only (seed 42 fallback data).")

    st.header("Filters")
    hotel_choice = st.selectbox(
        "Hotel",
        ["Resort Hotel", "City Hotel", "Both hotels combined"],
        index=0,
    )
    date_range = st.date_input(
        "Night-date range (night-date grain)",
        value=(date(2015, 8, 1), date(2017, 8, 31)),
        min_value=date(2015, 7, 1),
        max_value=date(2017, 8, 31),
    )
    if isinstance(date_range, tuple) and len(date_range) == 2:
        start, end = date_range
    else:
        start, end = date(2015, 8, 1), date(2017, 8, 31)
    start_text, end_text = start.isoformat(), end.isoformat()
    days = (end - start).days + 1
    hotels = (
        ["Resort Hotel", "City Hotel"]
        if hotel_choice == "Both hotels combined"
        else [hotel_choice]
    )

    daily_sel = daily[
        daily["hotel"].isin(hotels)
        & (daily["night_date"] >= start_text)
        & (daily["night_date"] <= end_text)
    ]
    cohort_sel = cohort[
        cohort["hotel"].isin(hotels)
        & (cohort["week_start"] >= start_text)
        & (cohort["week_start"] <= end_text)
    ]

    st.header("KPI tiles — selected period")
    if daily_sel.empty or int(daily_sel["occupied_room_nights"].sum()) == 0:
        st.info("No occupied room-nights in this selection. Widen the date range.")
    else:
        occupied = int(daily_sel["occupied_room_nights"].sum())
        eligible = int(daily_sel["adr_eligible_room_nights"].sum())
        excluded = int(daily_sel["excluded_adr_le0_room_nights"].sum())
        revenue = float(daily_sel["revenue_proxy"].sum())
        adr = revenue / eligible if eligible else float("nan")
        bookings = int(cohort_sel["bookings"].sum()) if not cohort_sel.empty else 0
        cancelled = (
            int(cohort_sel["canceled"].sum() + cohort_sel["no_show"].sum())
            if not cohort_sel.empty
            else 0
        )
        cancel_rate = cancelled / bookings if bookings else float("nan")
        columns = st.columns(5)
        columns[0].metric("Occupied room-nights (observed)", f"{occupied:,}")
        columns[1].metric(
            "ADR, night-weighted (currency units as recorded)",
            f"{adr:,.2f}",
            help=(
                f"Eligible room-nights: {eligible:,}; excluded adr <= 0 "
                f"room-nights: {excluded:,} (still counted as occupied)."
            ),
        )
        columns[2].metric(
            "Rooms-revenue proxy (currency units as recorded)", f"{revenue:,.0f}"
        )
        columns[3].metric(
            "Cancellation rate (arrival cohort in range)",
            f"{100 * cancel_rate:.1f}%" if bookings else "n/a",
            help=f"Base: {bookings:,} bookings arriving in range (weekly grain).",
        )
        if len(hotels) == 1:
            reference = float(
                summary.loc[
                    summary["hotel"] == hotels[0], "occupancy_reference_daily"
                ].iloc[0]
            )
            index = 100.0 * occupied / (reference * days)
            columns[4].metric(
                "Occupancy index (95th-percentile day = 100)",
                f"{index:.1f}",
                help=(
                    f"Reference: {reference:.0f} occupied room-nights/day "
                    "(95th percentile, 2015-08-01 to 2017-08-31). "
                    "No combined two-hotel index is shown."
                ),
            )
        else:
            columns[4].metric(
                "Occupancy index (95th-percentile day = 100)",
                "per hotel only",
                help="References differ per hotel, so no combined index exists.",
            )
        st.caption(
            f"Night-date grain {start_text} to {end_text} ({days} days). "
            f"ADR base: {eligible:,} eligible room-nights; {excluded:,} "
            "adr <= 0 room-nights excluded from ADR but counted as occupied."
        )

    st.header("Weekly trend (night-date grain)")
    st.image(str(CHARTS / "01_executive_kpi_trend.png"))
    weekly_sel = weekly[
        weekly["hotel"].isin(hotels)
        & (weekly["week_start"] >= start_text)
        & (weekly["week_start"] <= end_text)
    ]
    st.dataframe(
        weekly_sel[
            [
                "hotel",
                "week_start",
                "is_partial_week",
                "occupied_room_nights",
                "adr",
                "occupancy_index",
                "wow_occupied_pct",
                "wow_base_occupied_room_nights",
                "occupied_4w_rolling_mean",
            ]
        ],
        width="stretch",
    )
    st.caption(
        "Week-over-week % change and 4-week rolling means use complete ISO "
        "weeks only; the WoW base is printed beside every change."
    )

    st.header("Cancellation leakage (arrival-cohort grain)")
    st.image(str(CHARTS / "02_cancellation_leakage.png"))
    slice_dimension = st.selectbox(
        "Cancellation slice (association only, n printed)",
        [
            "distribution_channel",
            "market_segment",
            "deposit_type",
            "lead_time_bucket",
            "customer_type",
        ],
    )
    st.dataframe(
        slices[slices["hotel"].isin(hotels) & (slices["dimension"] == slice_dimension)],
        width="stretch",
    )
    st.caption(
        "A slice associated with a higher cancellation rate is not shown "
        "to cause cancellations. Slices with n < 100 are flagged small_n."
    )

    st.header("Channel and segment mix (arrival-cohort grain)")
    st.image(str(CHARTS / "03_channel_segment_mix.png"))
    st.dataframe(
        mix[mix["hotel"].isin(hotels)],
        width="stretch",
    )
    st.caption(
        "Both taxonomies are shown and never merged. Shares cover bookings, "
        "occupied room-nights generated by the cohort, and revenue proxy. "
        "Country rows are top 10 + Other (NA is a country code as recorded)."
    )

    st.header("Weekday profile (night-date grain)")
    st.image(str(CHARTS / "04_weekday_profile.png"))
    st.dataframe(weekday[weekday["hotel"].isin(hotels)], width="stretch")

    st.header("Scenario occupancy and scenario RevPAR (assumption-driven)")
    st.write(
        "Scenario occupancy = occupied room-nights / (assumed rooms x days). "
        "Scenario RevPAR = rooms-revenue proxy / (assumed rooms x days). "
        "Scenario RevPAR is not exactly ADR x scenario occupancy, because "
        "headline ADR excludes adr <= 0 nights while occupied room-nights "
        "include them. Every figure here assumes the stated room count, "
        "which is not in the source data."
    )
    for hotel in hotels:
        reference = float(
            summary.loc[summary["hotel"] == hotel, "occupancy_reference_daily"].iloc[0]
        )
        default_rooms = int(math.ceil(reference / 10.0) * 10)
        assumed = st.slider(
            f"Assumed rooms — {hotel} (illustrative starting point, "
            "not the hotel's actual size)",
            min_value=10,
            max_value=1000,
            value=default_rooms,
            step=10,
        )
        part = daily_sel[daily_sel["hotel"] == hotel]
        if part.empty:
            st.info(f"No data for {hotel} in this selection.")
            continue
        occupied_h = int(part["occupied_room_nights"].sum())
        revenue_h = float(part["revenue_proxy"].sum())
        max_daily = int(part["occupied_room_nights"].max())
        scenario_occupancy = occupied_h / (assumed * days)
        scenario_revpar = revenue_h / (assumed * days)
        cols = st.columns(3)
        cols[0].metric(
            f"Scenario occupancy — assumes {assumed} rooms (not in source data)",
            f"{100 * scenario_occupancy:.1f}%",
        )
        cols[1].metric(
            f"Scenario RevPAR — assumes {assumed} rooms (not in source data)",
            f"{scenario_revpar:,.2f}",
        )
        cols[2].metric("Max daily occupied room-nights in selection", f"{max_daily:,}")
        if assumed < max_daily:
            st.error(
                f"Impossible assumption for {hotel}: {assumed} assumed rooms "
                f"is below the {max_daily} occupied room-nights observed on "
                "the busiest day in this selection, so scenario occupancy "
                "would exceed 100% on that day."
            )

    st.header("Seasonal-naive benchmark (not a forecasting model)")
    st.image(str(CHARTS / "05_forecast_benchmark.png"))
    st.dataframe(
        benchmark[benchmark["row_type"] == "summary"],
        width="stretch",
    )
    st.caption(
        "Seasonal-naive forecast(t) = actual(t-52) weekly occupied "
        "room-nights, backtested on the final 52 complete weeks against a "
        "naive t-1 reference. No future forecast is published."
    )

    st.header("KPI definitions")
    st.markdown("""
| KPI | Definition | Grain |
|---|---|---|
| Occupied room-nights | Check-Out bookings covering the night (nights > 0, any adr) | Night-date |
| ADR (headline) | Rooms-revenue proxy / ADR-eligible room-nights (adr > 0), night-weighted | Night-date |
| Rooms-revenue proxy | Sum of adr over ADR-eligible room-nights (rooms only) | Night-date |
| Occupancy index | 100 x occupied room-nights / (reference daily x days); reference = per-hotel 95th-percentile daily occupied room-nights, 2015-08-01 to 2017-08-31 (Resort 183, City 224) | Night-date |
| Scenario occupancy / scenario RevPAR | Occupied room-nights or revenue proxy / (assumed rooms x days); assumed rooms are explicit and not in the source data | Selected period |
| Cancellation rate | Mean of is_canceled (Canceled + No-Show, split in tables) | Arrival cohort |
| Channel / segment mix | Booking, room-night and revenue-proxy shares, both taxonomies | Arrival cohort |

Full definitions: `docs/kpi_definitions.md`. SQL KPI queries Q1-Q8 live in
`src/sql_queries.py` (stdlib sqlite3, production path with a pandas parity
test). The Power BI-ready pack (`powerbi_fact_daily.csv` plus dimension
CSVs and DAX in `docs/power_bi_measures.md`) is import-ready; it was not
run in Power BI and no .pbix file is claimed.
""")
    st.subheader("Cleaning audit (counts always printed with ADR)")
    st.dataframe(audit, width="stretch")

    st.header("Methodology and limitations")
    st.markdown("""
- Two grains are kept separate: night-date (room-nights, ADR, revenue
  proxy, occupancy index, scenario figures) and arrival cohort
  (bookings, cancellations, mix). Every section names its grain.
- Cleaning rules were fixed before results were seen: adr <= 0 and
  zero-night Check-Out bookings are excluded from headline ADR
  numerator and denominator (counts above); adr > 1000 stays in the
  headline with a labelled sensitivity in `kpi_summary.csv`. In this
  data the single adr = 5400 booking is Canceled, so no Check-Out
  booking exceeds 1000.
- Partial years: 2015 is Jul-Dec and 2017 is Jan-Aug, so annual totals
  are never compared; year-over-year uses the Jul 2016-Aug 2017 overlap
  only. Seasonality rests on at most two observations of each calendar
  month.
- Night-dates before 2015-08-01 and after 2017-08-31 are
  edge-truncated and flagged in the daily file.
- Slice differences are associations, not causal effects. Cancelled
  booking attributes are as last recorded before arrival.
- True occupancy and RevPAR would require daily available-room
  inventory per hotel, which this dataset does not contain.
""")
    st.caption(ATTRIBUTION)


if __name__ == "__main__":
    main()
