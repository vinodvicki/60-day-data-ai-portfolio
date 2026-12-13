"""Day 36 — Hotel Competitor Rate Intelligence dashboard (Streamlit).

Market pricing comparison dashboard with caveats above the first chart on
every tab: ``adr`` is the achieved/booked per-night rate from PMS records —
not a published rack/BAR rate, not scraped/live competitor pricing; the two
properties are in different markets and are not a competitor set; currency
units as recorded. No RevPAR (no occupancy denominator).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd
import plotly.express as px
import streamlit as st

CAVEAT: str = (
    "ADR here is the achieved per-night rate recorded in the PMS — **not** a "
    "published rack/BAR rate and not scraped or live competitor pricing. "
    "Two properties only, in different markets (Algarve resort vs Lisbon "
    "city) — not a competitor set. Currency units as recorded. "
    "No occupancy denominator, so no RevPAR."
)
HOTELS: tuple[str, str] = ("Resort Hotel", "City Hotel")


def project_root() -> Path:
    """Day folder root from this file's location."""
    return Path(__file__).resolve().parents[1]


@st.cache_data
def load_csv(name: str) -> pd.DataFrame:
    """Load one processed CSV (offline; no network in the dashboard)."""
    return pd.read_csv(project_root() / "data" / "processed" / name)


def caveat_banner() -> None:
    """Caveats above the first chart on every tab (plan §6)."""
    st.warning(CAVEAT)


def whole_window(monthly: pd.DataFrame, hotel: str) -> dict[str, Any]:
    """Whole-window realised ADR/index recomputed from monthly sums."""
    sub = monthly[monthly["hotel"] == hotel]
    combined = monthly[monthly["hotel"] == "Combined"]
    adr = float(
        (sub["realised_adr"] * sub["realised_room_nights"]).sum()
        / sub["realised_room_nights"].sum()
    )
    combined_adr = float(
        (combined["realised_adr"] * combined["realised_room_nights"]).sum()
        / combined["realised_room_nights"].sum()
    )
    bookings = int(sub["bookings"].sum())
    realised = int(sub["eligible_realised_bookings"].sum())
    return {
        "adr": adr,
        "index": 100.0 * adr / combined_adr,
        "eligible_bookings": realised,
        "room_nights": int(sub["realised_room_nights"].sum()),
        "did_not_stay_rate": float(
            1.0 - (sub["bookings"] * (1.0 - sub["did_not_stay_rate"])).sum() / bookings
        ),
    }


def main() -> None:
    """Render the five-tab dashboard (plan §6)."""
    st.set_page_config(page_title="Day 36 — Hotel Rate Intelligence", layout="wide")
    st.title("Hotel Competitor Rate Intelligence")
    st.caption(
        "Achieved-rate positioning for two anonymised Portuguese properties, "
        "arrivals 2015-07 to 2017-08 (119,390 bookings). Method transfer, "
        "not a live comp set."
    )
    monthly = load_csv("monthly_adr_index.csv")
    months = sorted(monthly["arrival_month"].unique())
    with st.sidebar:
        st.header("Filters")
        hotels = st.multiselect("Hotel", list(HOTELS), default=list(HOTELS))
        population = st.selectbox(
            "Population",
            ["realised (headline)", "booked (sensitivity)"],
            index=0,
        )
        month_range = st.select_slider(
            "Arrival month range",
            options=months,
            value=(months[0], months[-1]),
        )
    booked_selected = population.startswith("booked")
    if booked_selected:
        st.error(
            "Booked ADR is an on-books sensitivity: cancelled/no-show rates "
            "were never realised. Headline results use realised ADR."
        )
    adr_column = "booked_adr" if booked_selected else "realised_adr"
    filtered = monthly[
        monthly["hotel"].isin([*hotels, "Combined"])
        & (monthly["arrival_month"] >= month_range[0])
        & (monthly["arrival_month"] <= month_range[1])
    ]

    tabs = st.tabs(
        [
            "Overview",
            "Date & forecast",
            "Room type",
            "Booking conditions",
            "Methods & caveats",
        ]
    )

    with tabs[0]:
        caveat_banner()
        columns = st.columns(max(len(hotels), 1))
        for column, hotel in zip(columns, hotels, strict=False):
            stats = whole_window(monthly, hotel)
            with column:
                st.metric(
                    f"{hotel} realised ADR (currency units as recorded)",
                    f"{stats['adr']:.2f}",
                )
                st.metric(
                    "Rate index vs combined two-property market (=100)",
                    f"{stats['index']:.1f}",
                )
                st.write(
                    f"Eligible realised bookings: {stats['eligible_bookings']:,} · "
                    f"room-nights: {stats['room_nights']:,} · "
                    f"did-not-stay rate: {100 * stats['did_not_stay_rate']:.1f}%"
                )
        fig = px.line(
            filtered,
            x="arrival_month",
            y=adr_column,
            color="hotel",
            markers=True,
            labels={adr_column: "ADR (currency units as recorded)"},
            title="Monthly ADR by arrival month",
        )
        st.plotly_chart(fig, width="stretch")
        index_fig = px.line(
            filtered[filtered["hotel"] != "Combined"],
            x="arrival_month",
            y="rate_index_vs_combined",
            color="hotel",
            markers=True,
            title="Rate index vs combined two-property market (=100)",
        )
        index_fig.add_hline(y=100)
        st.plotly_chart(index_fig, width="stretch")
        st.dataframe(filtered, width="stretch")

    with tabs[1]:
        caveat_banner()
        st.subheader("Seasonality profile (at most 3 observations per month)")
        seasonality = load_csv("seasonality_profile.csv")
        st.dataframe(seasonality[seasonality["hotel"].isin(hotels)], width="stretch")
        st.subheader("Year-on-year change, 14 matched months only")
        yoy = monthly[monthly["yoy_pct"].notna() & monthly["hotel"].isin(hotels)]
        st.dataframe(
            yoy[
                [
                    "arrival_month",
                    "hotel",
                    "realised_adr",
                    "realised_room_nights",
                    "yoy_pct",
                ]
            ],
            width="stretch",
        )
        st.subheader("Sep-Dec 2017 scenario — scenario, not promise")
        forecast = load_csv("forecast_monthly.csv")
        headline = forecast[
            forecast["is_headline"] & forecast["hotel"].isin(hotels)
        ].copy()
        headline["display_adr"] = headline["actual_adr"].fillna(
            headline["forecast_adr"]
        )
        fig = px.line(
            headline,
            x="month",
            y="display_adr",
            color="hotel",
            markers=True,
            labels={"display_adr": "Realised ADR / scenario (currency units)"},
            title="History + headline scenario with method named in table below",
        )
        st.plotly_chart(fig, width="stretch")
        st.dataframe(
            headline[headline["is_forecast"]][
                [
                    "month",
                    "hotel",
                    "method",
                    "forecast_adr",
                    "interval_low",
                    "interval_high",
                ]
            ],
            width="stretch",
        )
        st.caption(
            "80% backtest-residual interval (9 origins); indicative, not "
            "validated coverage. Never a pricing recommendation."
        )
        st.subheader("Backtest scores (both methods + plain reference)")
        scores = load_csv("forecast_scores.csv")
        st.dataframe(scores[scores["hotel"].isin(hotels)], width="stretch")

    with tabs[2]:
        caveat_banner()
        st.caption(
            "Anonymised, property-specific codes: within-hotel premiums only, "
            "no product ranking, no cross-hotel same-letter comparison. "
            "Small-n rows (under 100 eligible realised bookings) are flagged "
            "and unranked."
        )
        premiums = load_csv("room_type_premiums.csv")
        shown = premiums[premiums["hotel"].isin(hotels)]
        fig = px.bar(
            shown,
            x="premium_pct_vs_base",
            y="reserved_room_type",
            color="hotel",
            barmode="group",
            orientation="h",
            title="Room-type premium % vs modal base code (base = 0%)",
        )
        st.plotly_chart(fig, width="stretch")
        st.dataframe(shown, width="stretch")

    with tabs[3]:
        caveat_banner()
        st.caption(
            "Channel gaps are gross achieved-rate gaps — no taxes, fees or "
            "commissions, never net revenue. Standardised parity removes "
            "arrival-month mix only."
        )
        parity = load_csv("channel_parity.csv")
        st.subheader("Channel parity vs Direct (=100), crude + standardised")
        st.dataframe(parity[parity["hotel"].isin(hotels)], width="stretch")
        st.subheader("Market segment ADR (separate taxonomy, never merged)")
        segment = load_csv("segment_adr.csv")
        st.dataframe(segment[segment["hotel"].isin(hotels)], width="stretch")
        st.subheader("Lead-time curve (realised ADR is a survivor rate)")
        lead = load_csv("lead_time_curve.csv")
        lead_shown = lead[lead["hotel"].isin(hotels)]
        fig = px.line(
            lead_shown,
            x="lead_time_band",
            y=["realised_adr", "booked_adr"],
            color="hotel",
            markers=True,
            labels={"value": "ADR (currency units as recorded)"},
            title="Realised vs booked ADR by lead-time band",
        )
        st.plotly_chart(fig, width="stretch")
        st.dataframe(lead_shown, width="stretch")
        st.subheader("Deposit / meal / customer / weekend / length of stay")
        st.caption(
            "Realised Non Refund ADR rests on about 1% of its bookings — "
            "flagged small-n, never compared naively. A booking's single adr "
            "is never split into invented nightly prices."
        )
        conditions = load_csv("booking_conditions.csv")
        st.dataframe(conditions[conditions["hotel"].isin(hotels)], width="stretch")

    with tabs[4]:
        caveat_banner()
        st.markdown("""
### Definitions
- **Grain:** arrival-cohort booking grain; each booking's nights and single
  `adr` stay with its arrival month (2015-07 to 2017-08, 26 months). This
  differs from Day 34's night-date-grain monthly ADR.
- **Headline ADR:** room-night-weighted realised ADR,
  `sum(adr x nights) / sum(nights)`, eligible bookings only
  (`nights > 0 AND 0 < adr <= 1000`, `reservation_status = Check-Out`).
- **Rate index:** `100 x hotel ADR / combined ADR` — named exactly
  "rate index vs combined two-property market (=100)", never ARI/MPI/RGI.
- **Channel parity:** `100 x ADR_channel / ADR_Direct` per hotel, crude and
  arrival-month-standardised. **Room-type premium:** vs the hotel's modal
  reserved code among eligible realised bookings.
- **Forecast:** seasonal-naive-with-drift vs damped Holt-Winters on log ADR,
  9-origin rolling backtest, headline by pre-registered pooled-MAPE rule,
  empirical 80% backtest-residual intervals (9 origins).

### Caveats
1. Two properties only, different markets — not a competitor set.
2. `adr` is achieved/booked PMS rate — not published rack/BAR, not scraped
   or live competitor pricing, not a future quote. No scraping was done.
3. Cancelled/no-show rates were never realised; realised ADR is a survivor
   rate and selection differs by slice.
4. No occupancy denominator: no occupancy %, RevPAR, MPI, ARI or RGI.
5. Currency unstated — currency units as recorded.
6. No taxes/fees/commissions/F&B/refunds — channel gaps are gross only.
7. 2015-07 to 2017-08 vintage, partial years, at most 3 observations per
   calendar month; forecast is a scenario, not a promise or pricing advice.
8. Room-type codes anonymised/property-specific — within-hotel only.
9. Filters exclude `adr <= 0` / zero-night / `adr > 1000` bookings with
   audited counts; the upper bound excludes zero realised bookings.
10. Associations only — no causal claims, no individual-guest pricing.
""")
        st.subheader("Population / filter audit")
        audit = load_csv("cleaning_audit.csv")
        st.dataframe(audit, width="stretch")


if __name__ == "__main__":
    main()
