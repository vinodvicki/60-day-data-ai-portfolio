"""Day 22 — Streamlit developer ecosystem trends dashboard.

Reads the processed CSVs and chart PNGs only; no network, no live fetch.
Run: ``streamlit run src/app.py`` from the day folder.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import streamlit as st

ATTRIBUTION = (
    "Data: GitHub REST API (https://api.github.com), fetched 2026-11-29. "
    "Repository data © the respective project owners; GitHub and the GitHub "
    "logo are trademarks of GitHub, Inc."
)


def project_root() -> Path:
    """Day folder root (parent of ``src/``)."""
    return Path(__file__).resolve().parent.parent


def _num(value: object, digits: int = 1) -> str:
    """Format a number, or 'n/a' when missing."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return "n/a"
    return f"{float(str(value)):.{digits}f}"


def _int(value: object) -> str:
    """Format an integer with thousands separators, or 'n/a' when missing."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return "n/a"
    return f"{int(float(str(value))):,}"


def _pct(value: object, digits: int = 1) -> str:
    """Format a 0–1 ratio as a percentage."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return "n/a"
    return f"{float(str(value)) * 100:.{digits}f}%"


def main() -> None:
    """Render the dashboard."""
    root = project_root()
    processed = root / "data" / "processed"
    summary = pd.read_csv(processed / "repo_summary.csv")
    activity = pd.read_csv(processed / "issue_activity.csv")
    releases = pd.read_csv(processed / "releases.csv")
    momentum = pd.read_csv(processed / "momentum.csv")
    data_source = json.loads(
        (processed / "data_source.json").read_text(encoding="utf-8")
    )

    st.set_page_config(page_title="GitHub Open-Source Trends Analyzer", layout="wide")
    st.title("GitHub Open-Source Trends Analyzer")
    st.markdown(
        "Which major open-source projects are the healthiest and most actively "
        "maintained right now — and where is developer-ecosystem momentum "
        "concentrating? Ten flagship projects, read from the GitHub REST API "
        "on 2026-11-29. The maintenance-momentum score is a **fixed-weight "
        "formula** (0.30 push recency + 0.25 release cadence + 0.25 issue "
        "responsiveness + 0.20 contributor breadth), **not a prediction and "
        "not a machine-learning model**. This is an educational analytics "
        "prototype, not a recommendation to use or avoid any project."
    )
    if data_source.get("synthetic"):
        st.warning(
            "Synthetic fallback data — the GitHub API was unreachable at build time."
        )
    if data_source.get("date_qualifier_fallback"):
        st.warning(
            "The search date qualifiers (created:/closed:>=2026-08-31) were not "
            "accepted by the API, so 90-day closure ratios fall back to the "
            "lifetime closure rate."
        )

    repos = sorted(summary["repo"].tolist())
    repo = st.selectbox("Repository", repos)
    row = summary[summary["repo"] == repo].iloc[0]
    act = activity[activity["repo"] == repo].iloc[0]
    rel = releases[releases["repo"] == repo].iloc[0]
    mom = momentum[momentum["repo"] == repo].iloc[0]

    st.subheader(f"{repo} — fetched 2026-11-29")
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Momentum score (0–100)", _num(mom["momentum"]))
    col2.metric("Stars", _int(row["stars"]))
    col3.metric("Median days to close", _num(act["median_days_to_close"]))
    col4.metric("Releases, last 12 months", _int(rel["release_count_12mo"]))
    st.caption(
        "Median days to close is from the newest 100 issues "
        f"(n={int(act['median_close_n'])} closed non-PR issues for this repo; "
        "thin where n<5 — react and tensorflow have n=0, so no median)."
    )

    st.subheader("Momentum ranking — composite with all four sub-scores")
    st.dataframe(
        momentum.rename(
            columns={
                "push_recency": "Push recency",
                "release_cadence_score": "Release cadence",
                "issue_responsiveness": "Issue responsiveness",
                "contributor_breadth": "Contributor breadth",
            }
        ),
        width="stretch",
    )

    st.subheader("Issue activity")
    st.dataframe(activity, width="stretch")
    st.caption(
        "Median days to close is labelled 'median days to close, most recent 100 issues'."
    )

    st.subheader("Releases")
    st.dataframe(releases, width="stretch")

    st.subheader("Top-10 contributors (share of top-100 contributions)")
    st.markdown(
        "Contributor counts include bots (e.g. merge bots appear among top "
        "contributors); they are shown as returned, not stripped. "
        f"Top-10 share for {repo}: "
        f"{_pct(row['top_10_share'])} of top-100 contributions; "
        f"{_int(row['contributors_total'])} contributors in total."
    )

    st.subheader("Charts")
    charts_dir = root / "outputs" / "charts"
    for name in [
        "01_stars_and_growth.png",
        "02_issue_activity.png",
        "03_release_cadence.png",
        "04_maintenance_momentum.png",
    ]:
        st.image(str(charts_dir / name))

    st.subheader("API limitations — read before interpreting")
    st.markdown(
        "- **No star-history endpoint exists.** Stars are a point-in-time count; "
        "growth is proxied by stars per year of repo age.\n"
        "- **Open-issue counts from repo metadata include open pull requests.** "
        "True open/closed counts come only from the search API "
        "(`type:issue`).\n"
        "- **The issues list mixes PRs and issues.** Items with a "
        "`pull_request` key are dropped before any metric.\n"
        "- **Median time-to-close is a recent-window estimate** from the "
        "newest 100 issues, labelled as such.\n"
        "- **Release cadence counts stable releases only** "
        "(`prerelease=false`, `draft=false`).\n"
        "- **Contributor counts include bots** — noted, not stripped.\n"
        '- The API returns `"language": "Go"` for microsoft/typescript; '
        "it is displayed as returned, not overridden."
    )
    st.caption(ATTRIBUTION)


if __name__ == "__main__":
    main()
