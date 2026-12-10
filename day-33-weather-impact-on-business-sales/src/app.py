"""Day 33 — Weather Impact On Business Sales: Streamlit dashboard.

Reads ONLY data/processed/*.csv, data/data_source.json and
outputs/charts/*.png — never a live NOAA/FRED server.

Sections: (1) title + attribution (+ synthetic banner if the fetch
record says so); (2) KPI row; (3) decision chart + signal bar; (4)
anomaly-vs-sales scatter + lag chart, pairs in separate panels, placebo
direction labelled; (5) time-series chart with the pandemic window
shaded + subsector contrast with the MSRS caveat; (6) pair explorer
(pair / weather variable / lag selectors, r + 95% CI + n + Spearman,
plus the extreme-months table); (7) methodology + limitations footer.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import cast

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
CHARTS = ROOT / "outputs" / "charts"

ATTRIBUTION_WEATHER = (
    "NOAA National Centers for Environmental Information (NCEI), " "nClimDiv v1.0.0"
)
ATTRIBUTION_NATIONAL = (
    "U.S. Census Bureau, Advance Monthly Retail Trade Survey, "
    "via FRED (Federal Reserve Bank of St. Louis), series RSXFS"
)
ATTRIBUTION_CALIFORNIA = (
    "U.S. Census Bureau, Monthly State Retail Sales (experimental "
    "product), via FRED, series MSRSCATOTAL / MSRSCA445 / MSRSCA448"
)
MSRS_CAVEAT = (
    "California sales come from MSRS, an experimental blended Census "
    "product: YoY % only, not seasonally adjusted, published ~3 months "
    "after month's end."
)
ASSOCIATION_WORDING = (
    "Association, not causation: every number here is an observed "
    "co-movement between two published series. "
    "This does not show that weather caused sales to move."
)
SIGNAL_BAR = "|r| >= 0.3 and 95% CI excludes 0 (ex-pandemic window)"


def load_data() -> tuple[
    pd.DataFrame,
    pd.DataFrame,
    pd.DataFrame,
    pd.DataFrame,
    pd.DataFrame,
    pd.DataFrame,
    dict[str, object],
]:
    """Load the committed processed tables and the fetch record."""
    summary = pd.read_csv(PROCESSED / "association_summary.csv")
    national = pd.read_csv(PROCESSED / "national_pair.csv")
    california = pd.read_csv(PROCESSED / "california_pair.csv")
    extreme = pd.read_csv(PROCESSED / "extreme_months.csv")
    subsector = pd.read_csv(PROCESSED / "subsector_correlations.csv")
    baseline = pd.read_csv(PROCESSED / "baseline_benchmark.csv")
    record: dict[str, object] = json.loads(
        (ROOT / "data" / "data_source.json").read_text(encoding="utf-8")
    )
    return summary, national, california, extreme, subsector, baseline, record


def _lag0_row(summary: pd.DataFrame, pair: str, weather_var: str) -> pd.Series:
    """Same-month ex-pandemic correlation row for one pair + variable."""
    rows = summary[
        (summary["pair"] == pair)
        & (summary["kind"] == "correlation")
        & (summary["weather_var"] == weather_var)
        & (summary["window"] == "ex_pandemic")
        & (summary["lag"] == 0)
    ]
    return cast(pd.Series, rows.iloc[0])


def _verdict(summary: pd.DataFrame, pair: str) -> str:
    rows = summary[(summary["pair"] == pair) & (summary["kind"] == "decision")]
    if rows.empty:
        return "no weather signal strong enough to plan on"
    return str(rows.iloc[0]["verdict"])


def main() -> None:
    """Render the dashboard."""
    st.set_page_config(
        page_title="Weather Impact On Business Sales — Day 33",
        layout="wide",
    )
    summary, national, california, extreme, _subsector, baseline, record = load_data()
    synthetic = bool(record.get("synthetic", False))

    # (1) Title + attribution.
    st.title("Weather Impact On Business Sales")
    st.markdown(
        "How do monthly temperature and rainfall track with retail sales — "
        "nationally and in California — so a retailer can plan stock, "
        "staffing and promotions around the weather it can already see "
        "coming? Two geography-matched pairs, reported separately and "
        "never pooled."
    )
    if synthetic:
        st.warning(
            "SYNTHETIC DATA — live NOAA/FRED feeds were unavailable when "
            "this build ran (seed 42). California pair only; the national "
            "pair is absent in synthetic mode. Do not use these numbers "
            "for decisions."
        )
    st.caption(
        f"Weather: {ATTRIBUTION_WEATHER} "
        f"(vintage {record.get('procdate', 'unknown')}). "
        f"National sales: {ATTRIBUTION_NATIONAL}. "
        f"California sales: {ATTRIBUTION_CALIFORNIA}."
    )
    st.info(ASSOCIATION_WORDING)

    # (2) KPI row.
    nat_tmax = _lag0_row(summary, "national", "tmax_anomaly")
    ca_tmax = _lag0_row(summary, "california", "tmax_yoy")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric(
        "National r (tmax anomaly vs RSXFS MoM %)",
        f"{float(nat_tmax['r']):.2f}",
        f"95% CI [{float(nat_tmax['ci_low']):.2f}, "
        f"{float(nat_tmax['ci_high']):.2f}], n = {int(nat_tmax['n'])}",
    )
    col2.metric(
        "California r (tmax YoY change vs MSRS YoY %)",
        f"{float(ca_tmax['r']):.2f}",
        f"95% CI [{float(ca_tmax['ci_low']):.2f}, "
        f"{float(ca_tmax['ci_high']):.2f}], n = {int(ca_tmax['n'])}",
    )
    col3.metric("National months analysed", f"{len(national)}")
    col4.metric("California months analysed", f"{len(california)}")
    st.markdown(
        f"**Decision-chart verdict — national:** {_verdict(summary, 'national')}. "
        f"**California:** {_verdict(summary, 'california')}."
    )

    # (3) Decision chart + signal bar.
    st.header("Decision chart")
    st.markdown(f"Signal bar: {SIGNAL_BAR}.")
    st.image(
        str(CHARTS / "01_decision_chart.png"),
        caption="Decision chart — flag differences, same-month r, and the "
        "verdict per pair (ex-pandemic window).",
        use_container_width=True,
    )

    # (4) Scatter + lag chart.
    st.header("How sales tracked the weather")
    st.image(
        str(CHARTS / "02_anomaly_vs_sales.png"),
        caption="Monthly sales against weather anomalies; pandemic months " "in red.",
        use_container_width=True,
    )
    st.image(
        str(CHARTS / "03_lag_correlations.png"),
        caption="Lagged correlations, ex-pandemic window. Lags +1/+2 are "
        "the placebo direction (sales leading weather) — a nonzero value "
        "there flags a seasonal artefact.",
        use_container_width=True,
    )

    # (5) Time series + subsector contrast.
    st.header("Time series and subsectors")
    st.image(
        str(CHARTS / "04_time_series.png"),
        caption="Monthly sales and weather, with the pandemic window "
        "(2020-01 – 2021-12) shaded.",
        use_container_width=True,
    )
    st.image(
        str(CHARTS / "05_subsector_contrast.png"),
        caption="California subsector contrast, ex-pandemic window. " + MSRS_CAVEAT,
        use_container_width=True,
    )

    # (6) Pair explorer.
    st.header("Pair explorer")
    pair_choice = st.selectbox("Pair", ["national", "california"], index=0)
    pair_label = (
        "National (CONUS) — RSXFS MoM % vs weather anomaly"
        if pair_choice == "national"
        else "California — MSRS YoY % vs YoY weather change"
    )
    st.markdown(f"**{pair_label}**")
    weather_options = (
        ["tmax_anomaly", "pcpn_anomaly", "tmax_yoy", "pcpn_yoy"]
        if pair_choice == "national"
        else ["tmax_yoy", "pcpn_yoy", "tmax_anomaly", "pcpn_anomaly"]
    )
    weather_choice = st.selectbox("Weather variable", weather_options)
    lag_choice = st.selectbox("Lag (months)", [-2, -1, 0, 1, 2], index=2)
    window_choice = st.selectbox("Window", ["ex_pandemic", "full"], index=0)
    rows = summary[
        (summary["pair"] == pair_choice)
        & (summary["kind"] == "correlation")
        & (summary["weather_var"] == weather_choice)
        & (summary["window"] == window_choice)
        & (summary["lag"] == lag_choice)
    ]
    if not rows.empty:
        row = rows.iloc[0]
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Pearson r", f"{float(row['r']):.3f}")
        c2.metric(
            "95% CI",
            f"[{float(row['ci_low']):.3f}, {float(row['ci_high']):.3f}]",
        )
        c3.metric("n (months)", f"{int(row['n'])}")
        c4.metric("Spearman ρ", f"{float(row['spearman_rho']):.3f}")
    st.subheader("Extreme months")
    st.dataframe(
        extreme[extreme["pair"] == pair_choice],
        use_container_width=True,
        hide_index=True,
    )

    # Baseline benchmark.
    st.subheader("Seasonal-naive baseline benchmark (labelled, not a model)")
    st.dataframe(baseline, use_container_width=True, hide_index=True)
    st.caption(
        "Naive benchmark: forecast = the same month last year (for YoY %: "
        "forecast = 0% change). Ex-pandemic months only. A weather-informed "
        "rule would have to beat this — and the no-change reference — to "
        "be worth planning on."
    )

    # (7) Methodology + limitations footer.
    st.header("Methodology and limitations")
    st.markdown("""
- **Anomaly:** monthly value minus the 1991–2020 normal for that calendar
  month (NOAA nClimDiv normals, period code 0010), area-matched
  (CONUS code 110, California code 004).
- **Seasonality:** national sales are seasonally adjusted, so the primary
  measure is RSXFS month-on-month % change against the weather anomaly.
  California sales (MSRS) are YoY % and not seasonally adjusted, so the
  matching weather variable is the year-over-year change in the same
  weather variable; the anomaly is the robustness check.
- **No pooling:** the national and California pairs answer different
  questions and are never combined into one number.
- **Pandemic:** 2020-01 – 2021-12 is flagged in both pairs; headline
  figures are reported full-window and ex-pandemic, and the decision
  chart uses the ex-pandemic numbers.
- **Confidence intervals:** Fisher-z for Pearson r; Welch two-sample for
  differences of means. Computed with numpy only.
- **Limitations:** association, not causation. MSRS is experimental and
  blended, with a ~3-month publication lag. RSXFS advance estimates get
  revised in following months. The California window is short
  (92 months). Two pairs, two different questions — do not pool them.
""")
    st.caption(
        f"Weather: {ATTRIBUTION_WEATHER}. "
        f"National sales: {ATTRIBUTION_NATIONAL}. "
        f"California sales: {ATTRIBUTION_CALIFORNIA}."
    )


if __name__ == "__main__":
    main()
