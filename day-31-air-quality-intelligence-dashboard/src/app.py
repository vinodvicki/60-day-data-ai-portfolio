"""Day 31 — Air Quality Intelligence Dashboard: Streamlit dashboard.

Reads ONLY ``data/processed/*.csv`` (+ ``pm25.sqlite`` for the SQL-backed
scorecard view) and ``outputs/charts/*.png``; never calls the live EPA
server.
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
    "US Environmental Protection Agency. Air Quality System Data Mart "
    "[internet database] available via "
    "https://www.epa.gov/outdoor-air-quality-data. Accessed December 8, 2026."
)
TWO_YEAR_LABEL = (
    "Two-year seasonal comparison — 2023–2024 only. Two observations of "
    "each season: enough to show seasonal patterns, not enough to claim a "
    "climatology or a multi-decade trend."
)
EXPECTED_DAYS_TOTAL = 12 * 731  # 12 sites × 731 days


def _load_csv(name: str) -> pd.DataFrame:
    path = PROCESSED / name
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path)


def _data_source() -> dict:
    path = ROOT / "data" / "data_source.json"
    if not path.exists():
        return {}
    try:
        parsed = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}
    return parsed if isinstance(parsed, dict) else {}


def _is_synthetic() -> bool:
    return bool(_data_source().get("synthetic", False))


def _winter_summer_gap(daily: pd.DataFrame) -> tuple[float, float, float, float]:
    """Pooled winter (Dec–Feb) vs summer (Jun–Aug) means, PM2.5 and AQI."""
    if daily.empty:
        return 0.0, 0.0, 0.0, 0.0
    months = pd.to_datetime(daily["date_local"]).dt.month
    winter = daily[months.isin([12, 1, 2])]
    summer = daily[months.isin([6, 7, 8])]
    winter_pm25 = float(winter["pm25_mean"].mean())
    summer_pm25 = float(summer["pm25_mean"].mean())
    winter_aqi = float(winter["aqi"].mean())
    summer_aqi = float(summer["aqi"].mean())
    return winter_pm25, summer_pm25, winter_aqi, summer_aqi


def main() -> None:
    """Render the dashboard."""
    st.set_page_config(page_title="Air Quality Intelligence — Day 31", layout="wide")
    st.title("Air Quality Intelligence Dashboard")
    st.caption("PM2.5 and AQI across 12 California monitoring sites — EPA AirData")
    st.info(TWO_YEAR_LABEL)
    if _is_synthetic():
        st.warning(
            "SYNTHETIC — live EPA AirData feed unavailable. "
            "Figures below are from a labelled-synthetic dataset (seed 42), "
            "not real EPA data."
        )

    daily = _load_csv("pm25_daily.csv")
    scorecard = _load_csv("site_scorecard.csv")
    monthly = _load_csv("monthly_summary.csv")
    baseline = _load_csv("naive_baseline.csv")

    # (2) KPI row
    n_sites = int(scorecard["city"].nunique()) if not scorecard.empty else 0
    n_observed = len(daily)
    pooled_pm25 = float(daily["pm25_mean"].mean()) if not daily.empty else 0.0
    pooled_aqi = float(daily["aqi"].mean()) if not daily.empty else 0.0
    worst = scorecard.iloc[0] if not scorecard.empty else None
    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Sites", n_sites)
    col2.metric("Observed days", f"{n_observed:,} / {EXPECTED_DAYS_TOTAL:,}")
    col3.metric("Pooled mean PM2.5", f"{pooled_pm25:.2f} µg/m³")
    col4.metric("Pooled mean AQI", f"{pooled_aqi:.1f}")
    col5.metric(
        "Dirtiest site",
        str(worst["city"]) if worst is not None else "—",
        f"{float(worst['mean_pm25']):.2f} µg/m³" if worst is not None else "",
    )

    # Site filter
    cities = sorted(scorecard["city"].dropna().unique()) if not scorecard.empty else []
    selected = st.multiselect("Sites", cities, default=cities)

    # (3) Site scorecard
    st.header("Site scorecard")
    if not scorecard.empty:
        view = scorecard[scorecard["city"].isin(selected)] if selected else scorecard
        st.dataframe(view, width="stretch")
        if len(view) >= 2:
            best = view.iloc[-1]
            worst_view = view.iloc[0]
            st.success(
                f"Dirtiest: **{worst_view['city']}** "
                f"(mean PM2.5 {worst_view['mean_pm25']:.2f} µg/m³, "
                f"mean AQI {worst_view['mean_aqi']:.1f}, "
                f"n={int(worst_view['observed_days'])}). "
                f"Cleanest: **{best['city']}** "
                f"(mean PM2.5 {best['mean_pm25']:.2f} µg/m³, "
                f"mean AQI {best['mean_aqi']:.1f}, "
                f"n={int(best['observed_days'])}). "
                f"Gap: {worst_view['mean_pm25'] - best['mean_pm25']:.2f} µg/m³, "
                f"{worst_view['mean_aqi'] - best['mean_aqi']:.1f} AQI points. "
                "Every ranking carries its n (observed days)."
            )
        db_path = PROCESSED / "pm25.sqlite"
        if db_path.exists():
            with sqlite3.connect(db_path) as conn:
                sql_card = pd.read_sql_query(
                    "SELECT city, observed_days AS n, mean_pm25, mean_aqi, "
                    "exceed_gt12_days, "
                    "exceed_gt35_days, coverage_pct FROM site_scorecard "
                    "ORDER BY mean_pm25 DESC",
                    conn,
                )
            with st.expander("SQL-backed scorecard (SQLite)"):
                st.dataframe(sql_card, width="stretch")
    else:
        st.warning("No scorecard data available.")

    # (4) Charts: ranking + AQI-category share
    st.header("Site comparison")
    chart1 = CHARTS / "01_site_ranking.png"
    chart3 = CHARTS / "03_aqi_category_share.png"
    if chart1.exists():
        st.image(str(chart1), caption="Annual mean PM2.5 by site")
    if chart3.exists():
        st.image(str(chart3), caption="Share of observed days by AQI category")

    # (5) Seasonal profile
    st.header("Seasonal profile")
    winter_pm25, summer_pm25, winter_aqi, summer_aqi = _winter_summer_gap(daily)
    st.success(
        f"Winter (Dec–Feb) pooled mean PM2.5 **{winter_pm25:.2f} µg/m³** "
        f"(mean AQI {winter_aqi:.1f}) vs summer (Jun–Aug) "
        f"**{summer_pm25:.2f} µg/m³** (mean AQI {summer_aqi:.1f}): "
        f"a winter-minus-summer gap of **{winter_pm25 - summer_pm25:.2f} µg/m³** "
        f"and **{winter_aqi - summer_aqi:.1f} AQI points**. "
        "Both years are shown separately in the chart — a two-year "
        "comparison, not a trend line."
    )
    chart2 = CHARTS / "02_monthly_seasonal.png"
    if chart2.exists():
        st.image(str(chart2), caption="Monthly mean PM2.5, 2023 vs 2024")
    if not monthly.empty:
        view = monthly[monthly["city"].isin(selected)] if selected else monthly
        st.dataframe(view, width="stretch")

    # (6) Map + missingness
    st.header("Where the monitors are — and how complete the record is")
    chart4 = CHARTS / "04_site_map.png"
    if chart4.exists():
        st.image(str(chart4), caption="Monitoring sites coloured by annual mean PM2.5")
    if not scorecard.empty:
        by_coverage = scorecard.sort_values("coverage_pct")
        st.subheader("Worst 5 sites by coverage")
        st.dataframe(
            by_coverage.head(5)[
                [
                    "city",
                    "observed_days",
                    "coverage_pct",
                    "full_days_pct",
                    "mean_observation_percent",
                ]
            ],
            width="stretch",
        )
        st.subheader("Best 5 sites by coverage")
        st.dataframe(
            by_coverage.tail(5).iloc[::-1][
                [
                    "city",
                    "observed_days",
                    "coverage_pct",
                    "full_days_pct",
                    "mean_observation_percent",
                ]
            ],
            width="stretch",
        )
        st.caption(
            "A missing day is a site-day with no row; a partial day is a row "
            "with Observation Percent < 100. The two are reported separately, "
            "never conflated. Expected days per site: 731."
        )

    # (7) Naive baseline — labelled, not a forecast
    st.header("Naive seasonal baseline — expected PM2.5 by site and month")
    st.warning(
        "Same-sample seasonal baseline, NOT a forecast — no accuracy claim. "
        "Expected PM2.5 for site S in month M = the 2023–2024 mean PM2.5 for "
        "S in M. Cells with n < 10 are flagged low-n — do not use."
    )
    if not baseline.empty:
        view = baseline[baseline["city"].isin(selected)] if selected else baseline
        st.dataframe(view, width="stretch")

    # (8) Methodology + limitations
    st.header("Methodology and limitations")
    record = _data_source()
    match_rate = record.get("aqi_cross_check_match_rate_pct", "not recorded")
    st.markdown(
        "- **Daily mean PM2.5** = the EPA file's Arithmetic Mean per site-day. "
        "The daily mean comes from the 24-hour-standard row; the daily max "
        "and observation completeness come from the hourly row for the same "
        "site-day (see data/README.md).\n"
        "- **AQI** = the file AQI where populated; otherwise computed from "
        "the daily mean using the EPA's 2024 revised PM2.5 breakpoints "
        f"(Good 0–9.0 µg/m³). Cross-check match rate: {match_rate}%.\n"
        "- **Exceedance days** count days with daily mean PM2.5 > 12.0 µg/m³ "
        "(EPA NAAQS annual-standard level) and > 35.0 µg/m³ (EPA NAAQS "
        "24-hour standard level) separately; the two counts are never merged.\n"
        "- **Coverage** = observed days / 731 expected days per site. "
        "Annual means are observed-day means — missing days are never imputed.\n"
        "- **Coordinates** use the NAD83 datum (effectively WGS84 at this scale).\n"
        "- This is a **two-year seasonal comparison (2023–2024)**, not a "
        "climatology and not a forecast. No trained PM2.5 forecast is "
        "offered — only the labelled naive seasonal baseline above.\n"
        f"- {ATTRIBUTION}"
    )


if __name__ == "__main__":
    main()
