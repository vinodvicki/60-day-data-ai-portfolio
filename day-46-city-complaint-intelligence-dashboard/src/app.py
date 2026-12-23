"""Day 46 Streamlit dashboard: NYC 311 November 2026 cohort.

Exact headline sections read processed CSVs and stay unfiltered.
Sidebar filters apply only to the clearly labelled 5% sample explorer
(aggregates only, never raw rows), so a filter can never silently turn
an exact figure into a sample figure. No network access.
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
RAW = ROOT / "data" / "raw"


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
def load_sample() -> pd.DataFrame:
    """Committed 5% sample, used only for aggregate explorer/filter maths."""
    frame = pd.read_csv(
        RAW / "nyc311_nov2026_sample.csv.gz",
        dtype={"incident_zip": str},
        keep_default_na=False,
        na_values={"closed_date": [""], "incident_zip": [""]},
    )
    frame["created_dt"] = pd.to_datetime(frame["created_date"])
    frame["closed_dt"] = pd.to_datetime(frame["closed_date"])
    frame["complaint_key"] = frame["complaint_type"].astype(str).str.strip().str.upper()
    return frame


def valid_durations(sample: pd.DataFrame, fetch_local: pd.Timestamp) -> pd.Series:
    """Valid-closed durations in days (plan S4 rule), NaN elsewhere."""
    valid = (
        (sample["status"] == "Closed")
        & sample["closed_dt"].notna()
        & (sample["closed_dt"] >= sample["created_dt"])
        & (sample["closed_dt"] <= fetch_local)
    )
    durations = (sample["closed_dt"] - sample["created_dt"]).dt.total_seconds()
    return (durations / 86400.0).where(valid)


def filter_sample(
    sample: pd.DataFrame,
    agency: str,
    borough: str,
    complaint_key: str,
    status: str,
    channel: str,
    top_keys: list[str],
) -> pd.DataFrame:
    """Apply sidebar filters to the sample explorer (aggregates only)."""
    frame = sample
    if agency != "All":
        frame = frame[frame["agency"] == agency]
    if borough != "All":
        frame = frame[frame["borough"] == borough]
    if complaint_key == "OTHER":
        frame = frame[~frame["complaint_key"].isin(top_keys)]
    elif complaint_key != "All":
        frame = frame[frame["complaint_key"] == complaint_key]
    if status != "All":
        frame = frame[frame["status"] == status]
    if channel != "All":
        frame = frame[frame["open_data_channel_type"] == channel]
    return frame


def main() -> None:
    st.set_page_config(
        page_title="City Complaint Intelligence Dashboard", layout="wide"
    )
    source = load_source()
    fetch_date = str(source["fetched_at_america_new_york"])[:10]
    fetch_local = pd.Timestamp(source["fetched_at_america_new_york"])
    cohort_n = int(source["cohort_rows"])
    sample_n = int(source["sample_rows"])

    agency = load("agency_summary.csv")
    agency_sample = load("agency_sample_metrics.csv")
    complaints = load("complaint_summary.csv")
    agency_top = load("agency_top_complaints.csv")
    borough = load("borough_summary.csv")
    borough_top = load("borough_top_complaints.csv")
    zip_summary = load("zip_summary.csv")
    daily = load("daily_trend.csv")
    channel = load("channel_summary.csv")
    closure = load("closure_thresholds.csv")
    backlog_age = load("backlog_age_by_agency.csv")
    grid = load("grid_cells.csv")
    validation = load("sample_validation.csv")
    quality = load("data_quality.csv")
    sample = load_sample()
    durations = valid_durations(sample, fetch_local)
    max_diff = float(validation["abs_diff_pp"].max())
    backlog_n = int(agency["backlog_n"].sum())
    closed_n = int(agency["closed_n"].sum())

    st.title("City Complaint Intelligence Dashboard — NYC 311")
    st.warning(
        f"November 2026 cohort, status as of {fetch_date}. Volume, mix "
        f"and backlog-share figures are exact full-cohort counts "
        f"(N={cohort_n:,}). Distributions (response percentiles, "
        f"backlog age, grid cells) come from a deterministic 5% sample "
        f"(unique_key % 20 = 0, n={sample_n:,}), validated against "
        f"exact cohort shares (max difference {max_diff:.2f} pp). "
        "Response times cover only requests already Closed at "
        f"{fetch_date}; still-open requests — disproportionately the "
        "slow ones — have no response time yet, so median-among-closed "
        "flatters slow agencies. November is heating-season onset "
        "(HEAT/HOT WATER is the #2 complaint type); this cohort "
        "describes November, not a typical month or a year. No "
        "population denominator is used: a high-count borough/ZIP/grid "
        "cell is not necessarily a high-rate one."
    )
    st.caption(str(source["attribution"]))

    cols = st.columns(5)
    cols[0].metric("Cohort requests (exact)", f"{cohort_n:,}")
    cols[1].metric("Closed at fetch (exact)", f"{closed_n / cohort_n:.1%}")
    cols[2].metric(
        "Still open / backlog (exact)",
        f"{backlog_n:,}",
        f"{backlog_n / cohort_n:.1%} of cohort",
    )
    cols[3].metric("5% sample (n)", f"{sample_n:,}")
    cols[4].metric(
        "Median response, valid closed (sample)",
        f"{durations.median():.2f} days",
        f"n={int(durations.notna().sum()):,} valid closed",
    )

    # Sidebar: sample explorer filters only.
    st.sidebar.header("5% sample explorer filters")
    st.sidebar.caption(
        "These filters apply ONLY to the sample explorer at the bottom. "
        "Exact headline sections above/below stay unfiltered."
    )
    top20 = complaints.head(20)
    complaint_options = ["All"] + list(top20["complaint_key"]) + ["OTHER"]
    complaint_labels = {
        row.complaint_key: row.complaint_type for row in top20.itertuples()
    }
    f_agency = st.sidebar.selectbox(
        "Agency", ["All"] + sorted(sample["agency"].unique())
    )
    f_borough = st.sidebar.selectbox(
        "Borough", ["All"] + sorted(sample["borough"].unique())
    )
    f_complaint = st.sidebar.selectbox(
        "Complaint type (top 20 + Other)",
        complaint_options,
        format_func=lambda key: complaint_labels.get(key, key),
    )
    f_status = st.sidebar.selectbox(
        "Status", ["All"] + sorted(sample["status"].unique())
    )
    f_channel = st.sidebar.selectbox(
        "Channel", ["All"] + sorted(sample["open_data_channel_type"].unique())
    )

    st.header("Agency explorer (exact volume/backlog, sample response)")
    st.caption(
        "Agencies handle different work. Compare mix, closure share, "
        "response and backlog age together — this is not a best/worst "
        "league table."
    )
    top1 = agency_top[agency_top["rank"] == 1][
        ["agency", "complaint_type", "share_of_agency"]
    ].rename(
        columns={
            "complaint_type": "top_complaint_exact",
            "share_of_agency": "top_complaint_share_of_agency",
        }
    )
    explorer = agency.merge(agency_sample, on="agency", how="left").merge(
        top1, on="agency", how="left"
    )
    st.dataframe(
        explorer[
            [
                "agency",
                "agency_name",
                "cohort_n",
                "share",
                "pct_still_open",
                "top_complaint_exact",
                "top_complaint_share_of_agency",
                "sampled_n",
                "valid_closed_n",
                "median_response_days",
                "p90_response_days",
                "median_backlog_age_days",
                "response_suppressed_n_lt_30",
            ]
        ],
        width="stretch",
    )
    fig = px.bar(
        agency.sort_values("cohort_n"),
        x="cohort_n",
        y="agency",
        orientation="h",
        log_x=True,
        labels={"cohort_n": "Requests (exact, log scale)", "agency": "Agency"},
        title="Agency volume, November 2026 cohort (exact, log scale)",
        text="cohort_n",
    )
    st.plotly_chart(fig, width="stretch")
    response = agency_sample[agency_sample["response_suppressed_n_lt_30"] == 0]
    fig = px.scatter(
        response,
        x="median_response_days",
        y="agency",
        log_x=True,
        error_x=(response["p90_response_days"] - response["median_response_days"]),
        labels={
            "median_response_days": "Median days to close (sample, log scale)",
            "agency": "Agency",
        },
        title="Median response with p90 whisker (5% sample, valid closed)",
    )
    st.plotly_chart(fig, width="stretch")

    st.header("Issue mix (exact, case-normalised)")
    fig = px.bar(
        complaints.head(12).sort_values("cohort_n"),
        x="cohort_n",
        y="complaint_type",
        orientation="h",
        labels={"cohort_n": "Requests (exact)", "complaint_type": "Complaint"},
        title="Top 12 complaint types (exact; case variants merged)",
        text="cohort_n",
    )
    st.plotly_chart(fig, width="stretch")
    pick_agency = st.selectbox(
        "Top complaints within agency (exact)", sorted(agency["agency"])
    )
    st.dataframe(
        agency_top[agency_top["agency"] == pick_agency],
        width="stretch",
    )
    pick_borough = st.selectbox(
        "Top complaints within borough (exact)", sorted(borough["borough"])
    )
    st.dataframe(
        borough_top[borough_top["borough"] == pick_borough],
        width="stretch",
    )

    st.header("Response and backlog")
    st.caption(
        "1/3/7/14-day closure shares are descriptive benchmarks chosen "
        "for this dashboard, not NYC SLA targets. No official SLA was "
        "verified; due_date is populated for 0.29% of the cohort. "
        "The 30-day share uses only the subset created at or before "
        f"{str(closure.iloc[0]['subset_created_le'])[:10]} "
        f"(n={int(closure.iloc[0]['subset_30d_n']):,} sampled), because "
        "late November is not fully observed for 30 days until "
        "2026-12-30."
    )
    st.dataframe(closure, width="stretch")
    shown_backlog = backlog_age[backlog_age["suppressed_n_lt_30"] == 0]
    melted = shown_backlog.melt(
        id_vars=["agency"],
        value_vars=["bucket_le30_share", "bucket_31_45_share", "bucket_gt45_share"],
        var_name="age_bucket",
        value_name="share",
    )
    fig = px.bar(
        melted,
        x="share",
        y="agency",
        color="age_bucket",
        orientation="h",
        labels={"share": "Share of sampled backlog", "agency": "Agency"},
        title="Backlog age buckets (sample age; exact counts in table)",
    )
    st.plotly_chart(fig, width="stretch")
    st.dataframe(backlog_age, width="stretch")

    st.header("Space (counts, not rates)")
    st.caption(
        "No population denominator is used. A high-count borough/ZIP/"
        "grid cell is not necessarily a high-rate one, and who reports "
        "to 311 (channel mix, reporting propensity) shapes the map. "
        "Grid cells are 0.01 degrees, sampled count <5 suppressed, "
        "no basemap tiles (offline-reproducible)."
    )
    fig = px.scatter(
        grid,
        x="lon_cell",
        y="lat_cell",
        color="sampled_n",
        size="sampled_n",
        labels={
            "lon_cell": "Longitude (cell corner)",
            "lat_cell": "Latitude (cell corner)",
            "sampled_n": "Sampled requests",
        },
        title="Grid-cell hotspots (5% sample counts)",
    )
    fig.update_yaxes(scaleanchor="x", scaleratio=1.32)
    st.plotly_chart(fig, width="stretch")
    left, right = st.columns(2)
    with left:
        st.subheader("Borough (exact)")
        st.dataframe(borough, width="stretch")
    with right:
        st.subheader("Top ZIPs (exact counts)")
        st.dataframe(zip_summary.head(15), width="stretch")

    st.header("Daily trend and channels (exact)")
    fig = px.line(
        daily,
        x="date",
        y=["cohort_n", "trailing_7d_mean"],
        labels={"value": "Requests created", "date": "November 2026"},
        title="Daily created counts with 7-day trailing mean (exact)",
    )
    st.plotly_chart(fig, width="stretch")
    st.dataframe(channel, width="stretch")

    st.header("Sample validation and data quality")
    st.caption(
        f"Maximum absolute sample-vs-exact share difference: "
        f"{max_diff:.3f} percentage points (gate: escalate above 1.0 pp)."
    )
    st.dataframe(validation, width="stretch")
    st.dataframe(quality, width="stretch")

    st.header("5% sample explorer (filtered aggregates only)")
    filtered = filter_sample(
        sample,
        str(f_agency),
        str(f_borough),
        str(f_complaint),
        str(f_status),
        str(f_channel),
        list(top20["complaint_key"]),
    )
    filtered_durations = valid_durations(filtered, fetch_local)
    st.metric("Filtered sampled n", f"{len(filtered):,}")
    if len(filtered):
        metric_cols = st.columns(3)
        metric_cols[0].metric(
            "Closed share in filter (sample)",
            f"{(filtered['status'] == 'Closed').mean():.1%}",
        )
        valid_n = int(filtered_durations.notna().sum())
        metric_cols[1].metric(
            "Median response (sample)",
            (
                f"{filtered_durations.median():.2f} days"
                if valid_n >= 30
                else "suppressed (n<30)"
            ),
            f"valid closed n={valid_n:,}",
        )
        metric_cols[2].metric(
            "Still open in filter (sample)",
            f"{int((filtered['status'] != 'Closed').sum()):,}",
        )
        st.dataframe(
            filtered["complaint_type"]
            .value_counts()
            .head(10)
            .rename_axis("complaint_type_raw")
            .reset_index(name="sampled_n"),
            width="stretch",
        )
    else:
        st.info("No sampled requests match these filters.")

    with st.expander("Methods and caveats"):
        st.markdown(
            "- Exact vs sample: volume/mix/backlog shares are exact "
            "full-cohort SoQL aggregates; response percentiles, backlog "
            "age and grid cells are the deterministic 5% sample "
            "(unique_key % 20 = 0), labelled wherever they appear.\n"
            "- Censoring: response times cover only requests already "
            f"Closed at {fetch_date}; still-open requests have no "
            "response time yet, so median-among-closed flatters slow "
            "agencies. Read it beside % still open and backlog age.\n"
            "- Seasonality: November is heating-season onset; this "
            "cohort describes November, not a typical month or a year.\n"
            "- Counts are not rates: no population denominator; "
            "reporting propensity and channel mix shape the map.\n"
            "- Benchmarks: 1/3/7/14-day closure shares are descriptive "
            "benchmarks, not NYC SLA targets.\n"
            "- Privacy: no exact addresses were fetched; coordinates "
            "are rounded to 3 decimal places and mapped only as "
            "0.01-degree grid cells with small cells suppressed.\n"
            "- Full detail: docs/methods_and_caveats.md and "
            "data/README.md in the project folder.\n"
            f"- {source['attribution']}"
        )


if __name__ == "__main__":
    main()
