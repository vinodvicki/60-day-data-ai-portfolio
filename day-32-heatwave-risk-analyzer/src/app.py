"""Day 32 — Heatwave Risk Analyzer: Streamlit dashboard.

Reads ONLY data/processed/*.csv, data/data_source.json and
outputs/charts/*.png — never a live NOAA/CDC server.

Sections: (1) title + CONUS-only banner + attribution (+ synthetic banner
if the fetch record says so); (2) KPI row; (3) priority map + top-20 table
(HRI with both components — never a single number alone); (4) scatter +
tier explainer (quintile cut points); (5) trend + vulnerability-theme
charts; (6) county explorer; (7) methodology + limitations footer.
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

ATTRIBUTION_HEAT = (
    "NOAA National Centers for Environmental Information (NCEI), " "nClimDiv v1.0.0"
)
ATTRIBUTION_SVI = (
    "Centers for Disease Control and Prevention / Agency for Toxic "
    "Substances and Disease Registry / Geospatial Research, Analysis, "
    "and Services Program. CDC/ATSDR Social Vulnerability Index 2022 "
    "Database U.S."
)
PROXY_WORDING = (
    "Hot-months proxy: count of May–Sep months (1995–2024) whose monthly "
    "mean tmax is ≥ 90 °F. This is a monthly-mean proxy, NOT a count of "
    "days ≥ 90 °F."
)


def load_data() -> tuple[pd.DataFrame, pd.DataFrame, dict[str, object]]:
    """Load the committed processed tables and the fetch record."""
    risk = pd.read_csv(PROCESSED / "county_risk.csv", dtype={"fips": str})
    top20 = pd.read_csv(PROCESSED / "top20_priority.csv", dtype={"fips": str})
    record: dict[str, object] = json.loads(
        (ROOT / "data" / "data_source.json").read_text(encoding="utf-8")
    )
    return risk, top20, record


def main() -> None:
    """Render the dashboard."""
    st.set_page_config(page_title="Heatwave Risk Analyzer — Day 32", layout="wide")
    risk, top20, record = load_data()
    synthetic = bool(record.get("synthetic", False))

    st.title("Heatwave Risk Analyzer")
    st.markdown(
        "Which US counties face the highest combined heat risk — hot summers "
        "*and* socially vulnerable populations? A transparent Heat Risk "
        "Index (HRI) for public-health planners prioritising cooling "
        "interventions. **Contiguous US (CONUS) only.**"
    )
    if synthetic:
        st.warning(
            "SYNTHETIC DATA — live NOAA/CDC feeds were unavailable when this "
            "build ran (seed 42). Do not use these numbers for decisions."
        )
    st.caption(
        f"Heat: {ATTRIBUTION_HEAT} (vintage "
        f"{record.get('procdate', 'unknown')}). Vulnerability: {ATTRIBUTION_SVI}"
    )

    # (2) KPI row.
    top_county = risk.sort_values("hri", ascending=False).iloc[0]
    n_very_high = int((risk["tier"] == "Very high").sum())
    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Counties ranked", f"{len(risk):,}")
    col2.metric(
        "Highest HRI",
        f"{float(top_county['hri']):.4f}",
        f"{top_county['county']}, {top_county['state']}",
    )
    col3.metric(
        "CONUS mean summer tmax (1995–2024)",
        f"{float(risk['summer_mean_tmax'].mean()):.2f} °F",
    )
    col4.metric(
        "Mean warming vs 1961–1990",
        f"{float(risk['anomaly'].mean()):+.2f} °F",
    )
    col5.metric("Counties in “Very high” tier", f"{n_very_high:,}")

    # (3) Priority map + top-20 table.
    st.header("Priority map")
    st.image(
        str(CHARTS / "01_priority_map.png"),
        caption="Heat Risk Index by county — darker red is higher risk.",
        width="stretch",
    )
    st.subheader("Top 20 priority counties")
    st.markdown(
        "Every row shows the index **and** both components, so any ranking "
        "can be audited — never a single unexplained number."
    )
    st.dataframe(
        top20[
            [
                "county",
                "state",
                "fips",
                "hri",
                "exposure_score",
                "rpl_themes",
                "summer_mean_tmax",
                "tier",
            ]
        ],
        width="stretch",
    )

    # (4) Scatter + tier explainer.
    st.header("Where heat and vulnerability overlap")
    st.image(
        str(CHARTS / "02_exposure_vs_vulnerability.png"),
        caption="Exposure score vs SVI rank. The shaded quadrant is hot and vulnerable.",
        width="stretch",
    )
    cuts = cast("dict[str, float]", record.get("hri_quintile_cut_points", {}))
    st.markdown(
        "### Priority tiers (HRI quintiles)\n"
        f"- **Very high:** HRI ≥ {cuts.get('p80', '—')}\n"
        f"- **High:** {cuts.get('p60', '—')} – {cuts.get('p80', '—')}\n"
        f"- **Moderate:** {cuts.get('p40', '—')} – {cuts.get('p60', '—')}\n"
        f"- **Low:** {cuts.get('p20', '—')} – {cuts.get('p40', '—')}\n"
        f"- **Very low:** HRI < {cuts.get('p20', '—')}\n"
        "Cut points are computed from the data, not hard-coded."
    )

    # (5) Trend + vulnerability-theme charts.
    st.header("How summer heat has changed")
    st.image(
        str(CHARTS / "04_summer_trend.png"),
        caption="CONUS summer warming 1995–2024, and the gap between the highest- and lowest-risk tiers.",
        width="stretch",
    )
    st.header("What drives vulnerability in the highest-risk counties")
    st.image(
        str(CHARTS / "05_vulnerability_themes.png"),
        caption="SVI theme ranks and population shares — Very-high tier vs all counties.",
        width="stretch",
    )
    st.image(
        str(CHARTS / "03_top20_priority.png"),
        caption="Top-20 counties split into their two HRI contributions.",
        width="stretch",
    )

    # (6) County explorer.
    st.header("County explorer")
    states = ["All"] + sorted(risk["state"].unique().tolist())
    tiers = ["All", "Very high", "High", "Moderate", "Low", "Very low"]
    col_a, col_b, col_c = st.columns(3)
    state_choice = col_a.selectbox("State", states)
    tier_choice = col_b.selectbox("HRI tier", tiers)
    query = col_c.text_input("Search county name", "")
    explorer = risk.copy()
    if state_choice != "All":
        explorer = explorer[explorer["state"] == state_choice]
    if tier_choice != "All":
        explorer = explorer[explorer["tier"] == tier_choice]
    if query:
        explorer = explorer[
            explorer["county"].str.contains(query, case=False, na=False)
        ]
    explorer = explorer.sort_values("hri", ascending=False)
    st.dataframe(
        explorer[
            [
                "county",
                "state",
                "fips",
                "hri",
                "exposure_score",
                "rpl_themes",
                "summer_mean_tmax",
                "anomaly",
                "hot_months",
                "trend_per_decade",
                "tier",
            ]
        ],
        width="stretch",
    )
    st.caption(f"{len(explorer):,} counties match the filters.")

    # (7) Methodology + limitations footer.
    st.header("Methodology and limitations")
    norm = cast("dict[str, dict[str, float]]", record.get("normalisation_min_max", {}))
    st.markdown(f"""
**Heat Risk Index:** HRI = 0.5 × Exposure Score + 0.5 × RPL_THEMES
(SVI overall rank). Exposure Score is the equal-weight (0.25 each) mean
of four min–max normalised components across the {len(risk):,} joined
counties: summer mean daily max 1995–2024
(min {norm.get('summer_mean_tmax', {}).get('min', '—')} °F, max
{norm.get('summer_mean_tmax', {}).get('max', '—')} °F), warming anomaly
vs 1961–1990 (min {norm.get('anomaly', {}).get('min', '—')} °F, max
{norm.get('anomaly', {}).get('max', '—')} °F), hot-months proxy (min
{norm.get('hot_months', {}).get('min', '—')}, max
{norm.get('hot_months', {}).get('max', '—')} of 150), and summer trend
(min {norm.get('trend_per_decade', {}).get('min', '—')} °F/decade, max
{norm.get('trend_per_decade', {}).get('max', '—')} °F/decade).

**{PROXY_WORDING}** True daily counts would need GHCN-Daily station
data, which this build does not use.

**Coverage:** CONUS only. nClimDiv also ships Alaska and Hawaii, which
are excluded from this analysis; the SVI counties dropped at the join
are listed in `data/data_source.json`. Connecticut's 8 historic counties
have no SVI match (SVI 2022 uses 9 planning regions), the District of
Columbia has no nClimDiv record, and Lexington City, VA, has none either.

**Scope:** descriptive only — a transparent composite index, not a
forecast of deaths, hospitalisations, or future heat. Normalisation is
sample-dependent: the min/max above are the ones actually used.
""")


if __name__ == "__main__":
    main()
