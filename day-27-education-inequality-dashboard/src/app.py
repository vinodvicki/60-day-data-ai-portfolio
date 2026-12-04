"""Day 27 — Education Inequality Dashboard: Streamlit dashboard.

Reads the processed CSVs only — never the live API, never a raw file.
Scope: 6 states, 2015-2019, district-year panel — a regional case
study, not a national claim and not an evaluation of any individual
district, school, or student.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

# Streamlit runs src/app.py with src/ on sys.path, not the day folder —
# add the day folder first so `src.*` imports resolve (same bootstrap
# as tests/conftest.py).
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
DATA = ROOT / "data"
CHARTS = ROOT / "outputs" / "charts"

ATTRIBUTION = (
    "Source: National Center for Education Statistics (Common Core of "
    "Data; EDFacts) and U.S. Census Bureau (SAIPE), via the Urban "
    "Institute Education Data Portal (educationdata.urban.org). "
    "Accessed 2026-12-04."
)

STATE_NAMES = {
    "CA": "California",
    "TX": "Texas",
    "NY": "New York",
    "FL": "Florida",
    "MA": "Massachusetts",
    "WY": "Wyoming",
}


@st.cache_data
def load_panel() -> pd.DataFrame:
    """Combined panel from the 6 per-state CSVs."""
    frames = [
        pd.read_csv(PROCESSED / f"panel_{code.lower()}.csv", dtype={"leaid": str})
        for code in STATE_NAMES
    ]
    return pd.concat(frames, ignore_index=True)


@st.cache_data
def load_csv(name: str) -> pd.DataFrame:
    """One processed CSV by file name."""
    return pd.read_csv(PROCESSED / name)


def main() -> None:
    """Render the education-equity dashboard."""
    st.set_page_config(page_title="Education Inequality Dashboard", layout="wide")
    panel = load_panel()
    inference = load_csv("inference.csv")
    metrics = load_csv("classifier_metrics.csv")
    fairness = load_csv("fairness.csv")
    equity = load_csv("equity_gaps.csv")
    with open(DATA / "data_source.json", encoding="utf-8") as handle:
        source = json.load(handle)
    synthetic = bool(source.get("synthetic", False))

    st.title("Education Inequality Dashboard")
    st.write(
        "Do school districts that spend more per pupil graduate more of "
        "their students — and how large are the funding and graduation "
        "gaps between rich and poor places? "
        f"District-year panel: {len(panel):,} district-years, "
        f"{panel['leaid'].nunique():,} districts, 6 states, 2015-2019 — "
        "a regional case study, not a national claim and not an "
        "evaluation of any individual district."
    )
    st.write(ATTRIBUTION)
    if synthetic:
        st.warning(
            "Synthetic fallback data — the live source was unreachable at build time."
        )

    st.sidebar.header("Filters")
    states = st.sidebar.multiselect(
        "States",
        sorted(STATE_NAMES),
        default=sorted(STATE_NAMES),
        format_func=lambda code: STATE_NAMES[code],
    )
    band = st.sidebar.selectbox(
        "Poverty band", ["All", "Low", "Medium", "High"], index=0
    )
    years = st.sidebar.slider("Years", 2015, 2019, (2015, 2019))
    variant = st.sidebar.selectbox(
        "Classifier variant", ["full", "funding_only"], index=0
    )
    filtered = panel[
        panel["state"].isin(states)
        & (panel["year"] >= years[0])
        & (panel["year"] <= years[1])
    ]
    if band != "All":
        filtered = filtered[filtered["poverty_band"] == band]

    st.subheader("Key figures")
    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("District-years", f"{len(filtered):,}")
    col2.metric("Districts", f"{filtered['leaid'].nunique():,}")
    col3.metric(
        "Median funding / pupil", f"${filtered['funding_per_pupil'].median():,.0f}"
    )
    col4.metric("Median graduation rate", f"{filtered['grad_rate_pct'].median():.1f}%")
    econ_mean = filtered["econ_gap_pct"].mean()
    col5.metric(
        "Mean econ gap",
        f"{econ_mean:.1f} pp" if pd.notna(econ_mean) else "n/a",
    )

    st.subheader("Funding vs graduation")
    st.image(str(CHARTS / "01_funding_vs_graduation.png"))
    demeaned = inference[inference["test"] == "pearson_r_demeaned"].iloc[0]
    ols_row = inference[inference["test"] == "ols_funding_per_1000"].iloc[0]
    st.write(
        f"Within-state-year demeaned Pearson r = {float(demeaned['effect_size']):.3f} "
        f"(p = {float(demeaned['p_value']):.2g}, n = {int(demeaned['n']):,}). "
        f"OLS funding coefficient: {float(ols_row['effect_size']):.3f} percentage points "
        f"per $1,000 (95% CI {float(ols_row['ci_low']):.3f} to "
        f"{float(ols_row['ci_high']):.3f}, p = {float(ols_row['p_value']):.2g})."
    )
    st.caption(
        "Observational, not causal: funding and poverty move together, and "
        "the model holds poverty, enrolment, state and year fixed — it "
        "cannot prove that spending more causes higher graduation rates."
    )

    st.subheader("Equity gaps")
    st.image(str(CHARTS / "02_quintile_gap.png"))
    st.write(
        "Mean econ-disadvantaged gap by state (percentage points, n = district-years with a gap):"
    )
    econ_by_state = (
        equity.groupby("state")["econ_gap_pct"]
        .agg(["mean", "count"])
        .sort_values("mean", ascending=False)
    )
    st.dataframe(
        econ_by_state.rename(
            columns={"mean": "mean econ gap (pp)", "count": "n"}
        ).round(2)
    )
    race_mean = float(panel["race_gap_pct"].mean())
    st.write(
        f"Mean race gap (max-min across published race slices): {race_mean:.1f} pp "
        f"(n = {int(panel['race_gap_pct'].notna().sum()):,} district-years with a gap). "
        "Gaps are computed only where both slices have cohort >= 30 (rule D3)."
    )
    st.write(
        "Gap coverage: "
        f"{int(panel['econ_gap_pct'].notna().sum()):,} of {len(panel):,} district-years "
        f"({100 * panel['econ_gap_pct'].notna().mean():.1f}%) carry an econ gap; "
        f"{int(panel['race_gap_pct'].notna().sum()):,} "
        f"({100 * panel['race_gap_pct'].notna().mean():.1f}%) carry a race gap."
    )

    st.subheader("Trends, 2015-2019")
    st.image(str(CHARTS / "03_poverty_trends.png"))
    st.write(
        "Cohort-weighted graduation rate and median funding per pupil by "
        "child-poverty band. Each line is labelled with its band n per year."
    )

    st.subheader("Classifier: high-graduation district-years (test year 2019)")
    st.image(str(CHARTS / "04_classifier.png"))
    st.write(
        "Label: graduation rate at or above the median of the district's "
        "own state-year. Train 2015-2018, test 2019. The label is a "
        "median split, not a real-world outcome."
    )
    st.dataframe(metrics[metrics["variant"] == variant].round(3))
    st.write(f"Fairness across poverty bands (test year 2019, {variant} variant):")
    st.dataframe(fairness[fairness["variant"] == variant].round(3))
    st.caption(
        "Fairness results are descriptive disparities in the data and in "
        "the model — they show where the classifier performs differently "
        "across poverty bands, not why. A gap is never proof of bias in a "
        "district or a state."
    )

    st.subheader("Methodology and limitations")
    st.write(
        "- Unit: district-year. Funding per pupil = current expenditure / "
        "fall enrolment (finance record; grade-99 enrolment only as a "
        "fallback). Graduation rate = EDFacts 4-year adjusted cohort rate, "
        "all-student slice. Poverty = SAIPE ages 5-17 poverty rate. "
        "District means are cohort-weighted, never unweighted means of rates."
    )
    st.write(
        "- NCES sentinels (-1/-2/-9) are treated as missing; suppressed "
        "graduation rates (null grad_rate_midpt) are dropped and counted, "
        "never imputed. Districts with enrolment < 100 are excluded (rule D1)."
    )
    st.write(
        "- Funding quintiles are computed within state-year (Q1 lowest to "
        "Q5 highest); poverty bands are Low <10%, Medium 10-20%, High >20%."
    )
    st.write(
        "- Wyoming is the thin margin: its post-filter state-year counts "
        "are close to the rule-D2 threshold of 30 complete district-years; "
        "any state-year below 30 would be excluded from the quintile charts "
        "only, with its n stated, and kept in the panel and the models."
    )
    st.write(
        "- Six states only (CA, TX, NY, FL, MA, WY), 2015-2019 only. "
        "Elementary-only districts have no graduation rate and are absent "
        "from the panel. Observational data: no causal identification. "
        "The classifier predicts a median-split label, not a real outcome."
    )
    st.write(ATTRIBUTION)
    if synthetic:
        st.warning(
            "Synthetic fallback data — the live source was unreachable at build time."
        )


if __name__ == "__main__":
    main()
