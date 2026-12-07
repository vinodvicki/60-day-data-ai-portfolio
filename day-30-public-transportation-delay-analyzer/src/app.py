"""Day 30 — Public Transportation Delay Analyzer: Streamlit dashboard.

Reads ONLY ``data/processed/*.csv`` (+ ``delays.sqlite`` for the SQL-backed
scorecard view) and ``outputs/charts/*.png``; never calls the live API.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
CHARTS = ROOT / "outputs" / "charts"

ATTRIBUTION = (
    "Data: MBTA V3 API (api-v3.mbta.com), © Massachusetts Bay Transportation "
    "Authority / MassDOT, used under the MassDOT Developers License Agreement. "
    "Real-time snapshot taken 2026-12-07 (morning, America/New_York); not an "
    "MBTA publication and not a full-day sample."
)
MORNING_LABEL = "Morning point-in-time sample — 2026-12-07, ~09:00–12:00 EST"


def _load_csv(name: str) -> pd.DataFrame:
    path = PROCESSED / name
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path)


def _is_synthetic() -> bool:
    path = ROOT / "data" / "data_source.json"
    if not path.exists():
        return False
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return False
    return bool(record.get("synthetic", False))


def main() -> None:
    """Render the dashboard."""
    st.set_page_config(page_title="MBTA Delay Analyzer — Day 30", layout="wide")
    st.title("Public Transportation Delay Analyzer")
    st.caption("Boston MBTA subway — reliability scorecard and route comparison")
    st.info(MORNING_LABEL)
    if _is_synthetic():
        st.warning(
            "SYNTHETIC — live MBTA feed unavailable. "
            "Figures below are from a labelled-synthetic dataset (seed 42), "
            "not real MBTA data."
        )

    predictions = _load_csv("predictions.csv")
    scorecard = _load_csv("route_scorecard.csv")
    stop_summary = _load_csv("stop_summary.csv")
    hourly = _load_csv("hourly_summary.csv")
    baseline = _load_csv("naive_baseline.csv")

    # (2) KPI row
    usable = (
        predictions.dropna(subset=["delay_minutes"])
        if not predictions.empty
        else predictions
    )
    n_routes = int(scorecard["route"].nunique()) if not scorecard.empty else 0
    n_delay = len(usable)
    if n_delay > 0:
        on_time_pct = float(
            ((usable["delay_minutes"] >= -1) & (usable["delay_minutes"] <= 5)).mean()
            * 100.0
        )
        mean_delay = float(usable["delay_minutes"].mean())
    else:
        on_time_pct = 0.0
        mean_delay = 0.0
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Routes scored", n_routes)
    col2.metric("Predictions with a delay", f"{n_delay:,}")
    col3.metric("Overall on-time %", f"{on_time_pct:.1f}%")
    col4.metric("Overall mean delay", f"{mean_delay:+.2f} min")
    st.caption(
        "Only 4 of the 8 routes can be scored: every Green Line prediction "
        "this morning is an ADDED trip with no joined schedule, so no delay "
        "is computable for Green-B/C/D/E (249 predictions, 0 with a delay)."
    )

    # Filters
    routes = sorted(scorecard["route"].dropna().unique()) if not scorecard.empty else []
    selected = st.multiselect("Routes", routes, default=routes)
    hours = (
        sorted(hourly["scheduled_hour"].dropna().unique()) if not hourly.empty else []
    )
    selected_hours = st.multiselect(
        "Scheduled hours", [int(h) for h in hours], default=[int(h) for h in hours]
    )

    # (3) Reliability scorecard
    st.header("Reliability scorecard")
    if not scorecard.empty:
        view = scorecard[scorecard["route"].isin(selected)] if selected else scorecard
        st.dataframe(view, width="stretch")
        if len(view) >= 2:
            best = view.iloc[0]
            worst = view.iloc[-1]
            st.success(
                f"Most reliable: **{best['route']}** "
                f"(score {best['reliability_score']:.1f}, "
                f"on-time {best['on_time_pct']:.1f}%). "
                f"Least reliable: **{worst['route']}** "
                f"(score {worst['reliability_score']:.1f}, "
                f"on-time {worst['on_time_pct']:.1f}%). "
                f"Gap: {best['reliability_score'] - worst['reliability_score']:.1f} "
                f"score points, {best['on_time_pct'] - worst['on_time_pct']:.1f} "
                f"percentage points on-time, "
                f"{worst['mean_delay_min'] - best['mean_delay_min']:.2f} min mean delay."
            )
        db_path = PROCESSED / "delays.sqlite"
        if db_path.exists():
            with sqlite3.connect(db_path) as conn:
                sql_card = pd.read_sql_query(
                    "SELECT route, n, on_time_pct, mean_delay_min, "
                    "reliability_score FROM route_scorecard "
                    "ORDER BY reliability_score DESC",
                    conn,
                )
            with st.expander("SQL-backed scorecard (SQLite)"):
                st.dataframe(sql_card, width="stretch")
    else:
        st.warning("No scorecard data available.")

    # (4) Charts: scorecard + distribution
    st.header("Route comparison")
    chart1 = CHARTS / "01_route_scorecard.png"
    chart2 = CHARTS / "02_delay_distribution.png"
    if chart1.exists():
        st.image(str(chart1), caption="Reliability score by route")
    if chart2.exists():
        st.image(str(chart2), caption="Delay distribution by route")

    # (5) Stops
    st.header("Stops — worst and best")
    if not stop_summary.empty:
        view = (
            stop_summary[stop_summary["route"].isin(selected)]
            if selected
            else stop_summary
        )
        worst10 = view.head(10)
        best10 = view.tail(10).iloc[::-1]
        st.subheader("Worst 10 stops by mean delay")
        st.dataframe(worst10, width="stretch")
        st.subheader("Best 10 stops by mean delay")
        st.dataframe(best10, width="stretch")
        st.caption("Stops with fewer than 5 observations are flagged low-n.")
    chart4 = CHARTS / "04_stop_map.png"
    if chart4.exists():
        st.image(str(chart4), caption="Mean delay by stop (GIS map)")

    # (6) Time of day
    st.header("Time of day")
    st.caption(f"Coverage window: {MORNING_LABEL}")
    if not hourly.empty:
        view = (
            hourly[hourly["scheduled_hour"].isin(selected_hours)]
            if selected_hours
            else hourly
        )
        st.dataframe(view, width="stretch")
    chart3 = CHARTS / "03_hourly_profile.png"
    if chart3.exists():
        st.image(str(chart3), caption="Delay by scheduled hour")

    # (7) Naive baseline — labelled, not a forecast
    st.header("Naive baseline — expected delay by route and hour")
    st.warning(
        "Same-sample baseline, NOT a forecast — no accuracy claim. "
        "Expected delay for route R in hour H = this snapshot's mean delay "
        "for R in H. Cells with n < 3 are flagged low-n — do not use."
    )
    if not baseline.empty:
        view = baseline[baseline["route"].isin(selected)] if selected else baseline
        if selected_hours:
            view = view[view["scheduled_hour"].isin(selected_hours)]
        st.dataframe(view, width="stretch")

    # (8) Methodology + limitations
    st.header("Methodology and limitations")
    st.markdown(
        "- **Delay** = predicted time − scheduled time per prediction, "
        "arrival preferred, else departure.\n"
        "- **On time** iff −1 ≤ delay ≤ +5 minutes; the stricter ±3 min "
        "window is shown as a sensitivity column.\n"
        "- **Reliability score** = 0.5 × on-time % + 0.3 × max(0, 100 − "
        "10 × mean |delay|) + 0.2 × max(0, 100 − 5 × p90 delay).\n"
        "- This is a **morning point-in-time sample** (2026-12-07, "
        "~09:00–12:00 EST), not a full-day picture. No trained delay "
        "forecast is supportable from a single snapshot, so none is "
        "offered — only the labelled naive baseline above.\n"
        f"- {ATTRIBUTION}"
    )


if __name__ == "__main__":
    main()
