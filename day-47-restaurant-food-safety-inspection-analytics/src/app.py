"""Day 47 Streamlit dashboard: NYC restaurant inspection analytics.

Exact headline sections read processed CSVs and stay unfiltered.
Sidebar filters apply only to the clearly labelled sample explorer
(aggregates from inspections_sample.csv.gz, never CAMIS-level rows),
so a filter can never silently turn an exact figure into a sample
figure. No network access. This dashboard does not rank individual
restaurants by safety.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
PROCESSED = ROOT / "data" / "processed"


@st.cache_data
def load(name: str) -> pd.DataFrame:
    return pd.read_csv(PROCESSED / name, keep_default_na=False, na_values=[""])


@st.cache_data
def load_source() -> dict[str, Any]:
    result: dict[str, Any] = json.loads(
        (ROOT / "data" / "data_source.json").read_text()
    )
    return result


@st.cache_data
def load_inspections() -> pd.DataFrame:
    """Inspection-grain sample; aggregates only, never displayed as rows."""
    frame = pd.read_csv(
        PROCESSED / "inspections_sample.csv.gz",
        dtype={"camis": str, "zipcode": str, "boro": str},
        keep_default_na=False,
        na_values={
            "boro": [""],
            "cuisine_description": [""],
            "zipcode": [""],
            "inspection_type": [""],
            "grade": [""],
            "grade_date": [""],
            "score": [""],
        },
    )
    frame["month"] = frame["inspection_date"].astype(str).str.slice(0, 7)
    frame["boro_label"] = [
        (
            "Unknown (null)"
            if pd.isna(v)
            else ("Unknown (coded 0)" if str(v) == "0" else str(v))
        )
        for v in frame["boro"]
    ]
    frame["cuisine_label"] = [
        "Unknown (null)" if pd.isna(v) else str(v) for v in frame["cuisine_description"]
    ]
    return frame


def pct(value: float, digits: int = 1) -> str:
    if pd.isna(value):
        return "n<30 (suppressed)"
    return f"{value * 100:.{digits}f}%"


def filter_inspections(
    frame: pd.DataFrame,
    borough: str,
    cuisine_group: str,
    type_group: str,
    month_range: tuple[str, str],
    cuisine_to_group: dict[str, str],
) -> pd.DataFrame:
    """Apply sidebar filters to the sample explorer (aggregates only)."""
    result = frame
    if borough != "All":
        result = result[result["boro_label"] == borough]
    if cuisine_group != "All":
        groups = [
            cuisine_to_group.get(c, "Other cuisines") for c in result["cuisine_label"]
        ]
        result = result[pd.Series(groups, index=result.index) == cuisine_group]
    if type_group != "All":
        result = result[result["inspection_type_group"] == type_group]
    result = result[
        (result["month"] >= month_range[0]) & (result["month"] <= month_range[1])
    ]
    return result


def explorer_aggregates(frame: pd.DataFrame) -> dict[str, Any]:
    """Aggregate-only explorer metrics with n<30 suppression."""
    total = len(frame)
    graded = frame[frame["grade"].isin(["A", "B", "C"])]
    scored = frame[pd.to_numeric(frame["score"], errors="coerce") >= 0]
    coded = frame[frame["n_citation_rows"] >= 1]
    return {
        "inspections": total,
        "establishments": int(frame["camis"].nunique()),
        "median_score": (
            float(pd.to_numeric(scored["score"], errors="coerce").median())
            if len(scored) >= 30
            else float("nan")
        ),
        "scored_n": len(scored),
        "a_share_of_graded": (
            float((graded["grade"] == "A").mean())
            if len(graded) >= 30
            else float("nan")
        ),
        "graded_n": len(graded),
        "pending_share": (
            float(1 - len(graded) / total) if total >= 30 else float("nan")
        ),
        "has_critical_share": (
            float(coded["has_critical"].astype(str).isin(["True", "true"]).mean())
            if len(coded) >= 30
            else float("nan")
        ),
        "coded_n": len(coded),
    }


def main() -> None:
    st.set_page_config(
        page_title="Restaurant Food Safety Inspection Analytics",
        layout="wide",
    )
    source = load_source()
    fetch_date = str(source["fetched_at_utc"])[:10]
    window_rows = int(source["window_rows"])
    window_distinct = int(source["window_distinct_camis"])
    sample_rows = int(source["sample_rows"])
    sample_distinct = int(source["sample_distinct_camis"])

    trend = load("monthly_trend.csv")
    type_summary = load("inspection_type_summary.csv")
    grades = load("grade_distribution.csv")
    scores = load("score_distribution.csv")
    monthly_mix = load("monthly_grade_mix.csv")
    critical = load("critical_summary.csv")
    violations = load("violation_summary.csv")
    repeat_summary = load("repeat_summary.csv")
    repeat_by_code = load("repeat_by_code.csv")
    intervals = load("reinspection_intervals.csv")
    borough = load("borough_summary.csv")
    cuisine = load("cuisine_summary.csv")
    zip_summary = load("zip_summary.csv")
    closures = load("closures_summary.csv")
    validation = load("sample_validation.csv")
    quality = load("data_quality.csv")
    inspections = load_inspections()
    max_diff = float(validation["abs_diff_pp"].max())
    sample_inspections = len(inspections)

    st.title("Restaurant Food Safety Inspection Analytics — NYC DOHMH")
    st.warning(
        f"Inspections dated Jan 2025-Nov 2026, extract as of {fetch_date}, "
        "active establishments only. This dashboard describes "
        "inspection-system patterns in aggregate. It does not rank "
        "individual restaurants by safety, does not estimate "
        "foodborne-illness risk, and publishes no 'worst restaurants' "
        "list. A score/grade is a point-in-time result for one visit. "
        "Inspection frequency is outcome-dependent (better scores "
        "return in ~11-13 months, worse scores sooner), B/C grades can "
        "only come from re-inspections (two chances at an A), and "
        "Z/P/N are Grade Pending / Not Yet Graded pending states, not "
        "grades — recent months are disproportionately pending. "
        "Volume/mix/citation figures are exact full-window counts; "
        "inspection-grain figures (grades, scores, repeats, "
        "re-inspection timing, closures) come from a deterministic 10% "
        f"CAMIS-cluster sample (camis::number % 10 = 0, "
        f"n={sample_distinct:,} establishments / "
        f"{sample_inspections:,} inspections), validated against exact "
        f"window shares (max difference {max_diff:.2f} pp — above the "
        "plan's 1.0 pp gate, driven by Queens citation share; read "
        "sample borough/cuisine comparisons with that bias in mind). "
        "Counts are not rates: no population denominator is used."
    )
    st.caption(str(source["attribution"]))

    crit_exact = critical[
        (critical["grain"] == "citation_exact") & (critical["slice_type"] == "overall")
    ].iloc[0]
    repeat_pooled = repeat_summary[
        (repeat_summary["scope"] == "all_types")
        & (repeat_summary["stratum"] == "all_ge2")
    ].iloc[0]
    poor = intervals[
        (intervals["cohort"] == "poor_initial_ge14")
        & (intervals["subset"] == "initial_le_2026_10_01")
    ].iloc[0]
    cols = st.columns(3)
    cols[0].metric("Citation rows (exact)", f"{window_rows:,}")
    cols[1].metric("Distinct CAMIS (exact)", f"{window_distinct:,}")
    cols[2].metric(
        "Sample establishments / inspections",
        f"{sample_distinct:,} / {sample_inspections:,}",
    )
    cols = st.columns(3)
    cols[0].metric(
        "Critical share of applicable citations (exact)",
        pct(float(crit_exact["critical_share"])),
        help=(
            f"{int(crit_exact['critical_n']):,} / "
            f"{int(crit_exact['denominator']):,} Critical + Not Critical "
            f"citations; {int(crit_exact['not_applicable_n']):,} Not "
            "Applicable excluded."
        ),
    )
    cols[1].metric(
        "Repeat share, >=2 inspections (sample)",
        pct(float(repeat_pooled["repeat_share"])),
        help=(
            f"{int(repeat_pooled['establishments_with_repeat']):,} / "
            f"{int(repeat_pooled['establishments_denominator']):,} sampled "
            "establishments with >=2 inspections (all types)."
        ),
    )
    cols[2].metric(
        "Median days to re-inspection (sample)",
        f"{float(poor['median_days']):.0f}",
        help=(
            "Cycle Initial score >=14, initials <=2026-10-01, "
            f"{int(poor['observed_pairs']):,} observed pairs of "
            f"{int(poor['index_inspections']):,} initials; "
            f"{int(poor['censored_n']):,} censored."
        ),
    )

    # Sidebar: sample explorer only.
    st.sidebar.header("Sample explorer filters")
    st.sidebar.caption(
        "Filters apply ONLY to the sample explorer at the bottom. Exact "
        "headline sections above/below stay unfiltered and labelled exact."
    )
    borough_options = ["All"] + sorted(inspections["boro_label"].unique())
    cuisine_groups = ["All"] + list(dict.fromkeys(cuisine["display_group"].astype(str)))
    type_groups = ["All"] + sorted(inspections["inspection_type_group"].unique())
    months = sorted(inspections["month"].unique())
    borough_filter = str(st.sidebar.selectbox("Borough (sample)", borough_options))
    cuisine_filter = str(
        st.sidebar.selectbox("Cuisine display group (sample)", cuisine_groups)
    )
    type_filter = str(
        st.sidebar.selectbox("Inspection type group (sample)", type_groups)
    )
    month_filter = st.sidebar.select_slider(
        "Month range (sample)",
        options=months,
        value=(months[0], months[-1]),
    )

    st.header("Trend and inspection-type mix (exact)")
    st.caption(
        "Citation rows and distinct CAMIS are exact; rising counts "
        "partly reflect rolling active-only coverage and "
        "outcome-dependent re-inspection. Sample monthly inspections "
        "are labelled sample."
    )
    fig = px.bar(
        trend,
        x="month",
        y="citation_rows",
        title="Citation rows per month (exact; one row = one citation)",
    )
    fig.add_scatter(
        x=trend["month"],
        y=trend["trailing_3m_mean_rows"],
        mode="lines",
        name="3-month trailing mean",
    )
    st.plotly_chart(fig, width="stretch")
    st.dataframe(trend, width="stretch", hide_index=True)
    st.dataframe(type_summary.head(12), width="stretch", hide_index=True)
    st.caption(
        "Inspection-type mix (exact citation rows, top 12 of "
        f"{len(type_summary)} types). Score/grade presence shares use "
        "rows of that type as denominator; score nulls are structural "
        "(0% present for Administrative Miscellaneous), never "
        "missing-at-random."
    )

    st.header("Grades and scores (sample, inspection grain)")
    st.caption(
        "A/B/C shares use graded inspections as denominator; Z/P/N/null "
        "pending shares of all inspections sit beside them. Pooled "
        "grade mix is a mix artefact — read Initial and Re-inspection "
        "separately."
    )
    grade_chart = grades[grades["inspection_type_group"] != "overall"].copy()
    grade_chart["share_pct"] = grade_chart["share_of_all"] * 100
    fig = px.bar(
        grade_chart,
        x="inspection_type_group",
        y="share_pct",
        color="grade",
        title=(
            "Grade mix by type group (% of all sample inspections "
            "in group; n in grade_distribution.csv)"
        ),
        labels={"share_pct": "% of sample inspections in group"},
    )
    fig.update_yaxes(range=[0, 100])
    st.plotly_chart(fig, width="stretch")
    st.dataframe(grades, width="stretch", hide_index=True)
    st.dataframe(scores, width="stretch", hide_index=True)
    st.caption(
        "Score bands use scored inspections with score >=0 as "
        "denominator; median/IQR (linear interpolation) headline, no "
        "mean-score headline."
    )
    mix = monthly_mix.copy()
    for column in (
        "grade_a_share_of_graded",
        "grade_b_share_of_graded",
        "grade_c_share_of_graded",
        "pending_ungraded_share",
    ):
        mix[column + "_pct"] = mix[column] * 100
    fig = px.line(
        mix,
        x="month",
        y=[
            "grade_a_share_of_graded_pct",
            "grade_b_share_of_graded_pct",
            "grade_c_share_of_graded_pct",
            "pending_ungraded_share_pct",
        ],
        title=(
            "Monthly grade mix (sample): A/B/C % of graded, pending % "
            "of all — recent months are right-censored"
        ),
        labels={"value": "%", "variable": "series"},
    )
    fig.update_yaxes(range=[0, 100])
    st.plotly_chart(fig, width="stretch")
    st.dataframe(monthly_mix, width="stretch", hide_index=True)

    st.header("Violations and repeats")
    st.caption(
        "Critical share at citation grain (exact) and inspection grain "
        "(sample) are different quantities, labelled by the grain "
        "column and never averaged."
    )
    st.dataframe(critical, width="stretch", hide_index=True)
    top_codes = violations.head(15).copy()
    top_codes["label"] = (
        top_codes["violation_code"].astype(str)
        + ": "
        + top_codes["violation_description"].astype(str).str.slice(0, 60)
    )
    fig = px.bar(
        top_codes.sort_values("citation_rows"),
        x="citation_rows",
        y="label",
        color="modal_critical_flag",
        orientation="h",
        title="Top 15 violation codes by citation rows (exact)",
    )
    st.plotly_chart(fig, width="stretch")
    st.dataframe(violations.head(20), width="stretch", hide_index=True)
    st.subheader("Repeat-issue summary (sample)")
    st.caption(
        "Repeat = same establishment + same code in >=2 distinct "
        "inspections. Window-truncated; more inspections = more "
        "chances to repeat, so strata accompany the pooled share. "
        "SE floor ignores the cluster/modulo design; no p-values."
    )
    st.dataframe(repeat_summary, width="stretch", hide_index=True)
    eligible = repeat_by_code[
        repeat_by_code["sample_establishments_with_code"] >= 30
    ].nlargest(15, "repeat_rate")
    st.dataframe(eligible, width="stretch", hide_index=True)
    st.caption(
        "Per-code repeat rates only where denominator >=30 sampled "
        "establishments; codes below threshold keep their denominator "
        "and n<30 flag in repeat_by_code.csv."
    )

    st.header("Follow-up and closures (sample)")
    st.caption(
        "Within-30/60-day shares use full-follow-up subsets as "
        "denominators; initials with no paired re-inspection are "
        "censored/closed/left-window, never assumed compliant. A "
        "closure is an enforcement event at a visit, not a permanent "
        "shutdown."
    )
    st.dataframe(intervals, width="stretch", hide_index=True)
    monthly_closures = closures[closures["slice_type"] == "month"]
    fig = px.bar(
        monthly_closures,
        x="month",
        y=["closed_by_dohmh_n", "reclosed_n", "reopened_n"],
        title=(
            "Monthly closure-action inspections (sample; denominator "
            "= sample inspections that month, closures_summary.csv)"
        ),
        labels={"value": "sample inspections", "variable": "action"},
    )
    st.plotly_chart(fig, width="stretch")
    st.dataframe(closures, width="stretch", hide_index=True)

    st.header("Borough, cuisine and ZIP (exact counts + sample rates)")
    st.caption(
        "Sorted by volume, never best/worst on score or grade. Counts "
        "beside every rate; citations per distinct CAMIS uses group "
        "CAMIS (groups overlap). Cuisine is owner-provided. Sample "
        "medians/A share/pending share are n<30-suppressed on their "
        "own denominators. No per-capita rates."
    )
    st.dataframe(borough, width="stretch", hide_index=True)
    st.dataframe(cuisine.head(15), width="stretch", hide_index=True)
    st.caption(
        f"Cuisine table shows the top 15 of {len(cuisine)} cuisines by "
        "exact citation rows; the full table with display_group is in "
        "cuisine_summary.csv."
    )
    st.dataframe(zip_summary.head(20), width="stretch", hide_index=True)
    st.caption(
        "Top 20 ZIPs by exact citation rows (counts and citations per "
        "distinct CAMIS only; null ZIP excluded from ranking, counted "
        "in data_quality.csv)."
    )

    st.header("Sample validation and data quality")
    st.caption(
        f"Maximum absolute sample-vs-exact citation-share difference: "
        f"{max_diff:.3f} pp (borough Queens). This exceeds the plan's "
        "1.0 pp gate: sample findings are labelled throughout and "
        "borough/cuisine sample comparisons (especially Queens and "
        "Caribbean cuisine) should be read with that bias in mind. "
        "Exact figures are unaffected."
    )
    st.dataframe(
        validation.sort_values("abs_diff_pp", ascending=False),
        width="stretch",
        hide_index=True,
    )
    st.dataframe(quality, width="stretch", hide_index=True)

    st.header("Sample explorer (filtered aggregates only)")
    cuisine_to_group = {
        str(row.cuisine_description): str(row.display_group)
        for row in cuisine.itertuples()
    }
    filtered = filter_inspections(
        inspections,
        borough_filter,
        cuisine_filter,
        type_filter,
        (str(month_filter[0]), str(month_filter[1])),
        cuisine_to_group,
    )
    aggregates = explorer_aggregates(filtered)
    st.caption(
        "10% CAMIS-cluster sample, aggregates only — no CAMIS-level "
        "rows are ever displayed. Exact sections above are unfiltered."
    )
    cols2 = st.columns(4)
    cols2[0].metric("Filtered sample inspections", f"{aggregates['inspections']:,}")
    cols2[1].metric(
        "Filtered sample establishments", f"{aggregates['establishments']:,}"
    )
    cols2[2].metric(
        "Median score (scored inspections)",
        (
            "n<30 (suppressed)"
            if pd.isna(aggregates["median_score"])
            else f"{aggregates['median_score']:.0f}"
        ),
        help=f"Denominator: {aggregates['scored_n']:,} scored inspections.",
    )
    cols2[3].metric(
        "A share of graded inspections",
        pct(float(aggregates["a_share_of_graded"])),
        help=f"Denominator: {aggregates['graded_n']:,} graded inspections.",
    )
    cols3 = st.columns(2)
    cols3[0].metric(
        "Pending/ungraded share of all filtered inspections",
        pct(float(aggregates["pending_share"])),
        help=f"Denominator: {aggregates['inspections']:,} inspections.",
    )
    cols3[1].metric(
        "Share with >=1 Critical citation (coded inspections)",
        pct(float(aggregates["has_critical_share"])),
        help=f"Denominator: {aggregates['coded_n']:,} coded inspections.",
    )
    if aggregates["inspections"] < 30:
        st.info(
            "Filtered sample n<30: shares and medians are suppressed; "
            "counts above are still shown."
        )

    with st.expander("Methods and caveats"):
        st.markdown(
            "- One source row = one violation citation; score/grade "
            "repeat on every citation row of an inspection. Citation "
            "counts and inspection counts are labelled separately.\n"
            "- One inspection = distinct (camis, inspection_date, "
            "inspection_type). Duplicates are kept as published; "
            "repeat logic uses distinct inspections.\n"
            "- The source is a rolling, active-establishments-only "
            "extract; closed/inactive restaurants drop out entirely. "
            "Long-run and COVID-era trends are not supported.\n"
            "- Scores are updated after adjudication and the extract "
            "updates daily; a re-fetch will not byte-match the "
            "committed cache. Provenance: data/data_source.json; "
            "`--offline` reproduces every processed figure.\n"
            "- Full definitions: docs/methods_and_caveats.md; "
            "provenance and field allowlist: data/README.md.\n"
            f"- Sample: {sample_rows:,} citation rows / "
            f"{sample_distinct:,} establishments of {window_rows:,} / "
            f"{window_distinct:,} in the window."
        )


if __name__ == "__main__":
    main()
