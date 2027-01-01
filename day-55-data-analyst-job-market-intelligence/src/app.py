"""Streamlit dashboard over the processed CSVs only (plan section 6.4).

Job listings data: Jobicy (https://jobicy.com) via its public Jobs API
(https://jobicy.com/jobs-rss-feed). Listings are a dated historical
snapshot and may be expired — check Jobicy for current status.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd
import plotly.express as px
import streamlit as st

ATTRIBUTION = (
    "Job listings data: Jobicy (https://jobicy.com) via its public "
    "Jobs API (https://jobicy.com/jobs-rss-feed). Listings are a dated "
    "historical snapshot and may be expired — check Jobicy for "
    "current status."
)
ROOT = Path(__file__).resolve().parent.parent


def load_data(root: Path = ROOT) -> dict[str, Any]:
    """Load processed tables, inputs, and the snapshot pin."""
    processed = root / "data" / "processed"
    data: dict[str, Any] = {
        name: pd.read_csv(processed / f"{name}.csv")
        for name in (
            "postings",
            "posting_skills",
            "role_summary",
            "skill_summary",
            "skill_cooccurrence",
            "geo_summary",
            "salary_summary",
            "gap_briefing",
            "data_quality",
        )
    }
    data["lexicon"] = pd.read_csv(root / "data" / "lexicon.csv")
    data["reference_profile"] = pd.read_csv(root / "data" / "reference_profile.csv")
    data["source"] = json.loads(
        (root / "data" / "data_source.json").read_text(encoding="utf-8")
    )
    return data


def _pct(value: float) -> str:
    return "not shown" if pd.isna(value) else f"{value * 100:.0f}%"


def _ci(row: pd.Series, share: str, low: str, high: str) -> str:
    if pd.isna(row[share]):
        return "not shown"
    return f"{_pct(row[share])} (95% CI {_pct(row[low])}–{_pct(row[high])})"


def overview_role_table(roles: pd.DataFrame) -> pd.DataFrame:
    """Formatted Overview role table (no raw decimals or bare thin rates).

    Thin scopes (n<10) show salary disclosure as counts + Wilson CI
    only, never a bare percentage, per the thin-cell rule.
    """
    universe_n = int(roles[roles["scope"] == "universe"].iloc[0]["n_postings"])
    status_labels = {
        "thin": "Thin (n<10)",
        "small": "Small (n=10–19)",
        "ok": "OK",
        "no_postings": "No postings",
    }
    rows = []
    for _i, row in roles.iterrows():
        n = int(row["n_postings"])
        disclosed = int(row["n_salary_disclosed"])
        if n == 0:
            disclosure = "not shown (n=0)"
        elif n < 10:
            disclosure = (
                f"{disclosed} of {n} (95% CI "
                f"{_pct(row['disclosure_ci_low'])}–"
                f"{_pct(row['disclosure_ci_high'])}; thin)"
            )
        else:
            disclosure = (
                f"{disclosed}/{n}, "
                f"{_ci(row, 'salary_disclosure_rate', 'disclosure_ci_low', 'disclosure_ci_high')}"
            )
        rows.append(
            {
                "Role / scope": str(row["scope_label"]),
                "Postings": n,
                "Share of universe": (
                    f"{n}/{universe_n}, "
                    f"{_ci(row, 'share_of_universe', 'share_ci_low', 'share_ci_high')}"
                ),
                "Skill denominator (S3)": int(row["n_skill_denominator"]),
                "Salary disclosed": disclosure,
                "Senior / Director": f"{int(row['n_senior_or_director'])} of {n}",
                "Status": status_labels.get(str(row["status"]), str(row["status"])),
            }
        )
    return pd.DataFrame(rows)


def main() -> None:
    st.set_page_config(page_title="Day 55 — Job Market Intelligence", layout="wide")
    data = load_data()
    source: dict[str, Any] = data["source"]
    roles: pd.DataFrame = data["role_summary"]
    family = roles[roles["scope"] == "analyst_family"].iloc[0]
    composition = ", ".join(
        f"{row['scope_label']} {int(row['n_postings'])}"
        for _i, row in roles[
            roles["scope"].isin(["data_analyst", "bi_analyst", "other_analyst"])
        ].iterrows()
    )
    st.title("Data Analyst Job Market Intelligence")
    st.info(
        f"Historical snapshot — listings may be expired. "
        f"{source['analysis_n_s2']} postings published "
        f"{str(source['pub_date_min_utc'])[:10]} to "
        f"{str(source['pub_date_max_utc'])[:10]}, retrieved "
        f"{source['snapshot_date_utc']} (UTC). Analyst family "
        f"n={int(family['n_postings'])} ({composition}). {ATTRIBUTION}"
    )
    tabs = st.tabs(
        [
            "Overview",
            "Skills",
            "Roles",
            "Geography & salary",
            "Gap briefing",
            "Postings",
            "Methods & caveats",
        ]
    )
    postings: pd.DataFrame = data["postings"]
    skills: pd.DataFrame = data["skill_summary"]

    with tabs[0]:
        st.subheader("Role composition (headline denominator: all postings)")
        chart = roles[~roles["scope"].isin(["analyst_family", "universe"])]
        st.plotly_chart(
            px.bar(
                chart.sort_values("n_postings"),
                x="n_postings",
                y="scope_label",
                orientation="h",
                labels={"n_postings": "Postings", "scope_label": "Role"},
            ),
            use_container_width=True,
        )
        st.dataframe(
            overview_role_table(roles), use_container_width=True, hide_index=True
        )
        st.caption(
            "Shares carry Wilson 95% intervals. Thin scopes (n<10) show "
            "salary disclosure as counts + interval only, never a bare "
            "percentage."
        )
        left, right = st.columns(2)
        with left:
            st.write("Level mix (S2 postings)")
            st.dataframe(
                postings["level_group"].value_counts().rename_axis("level_group"),
                use_container_width=True,
            )
        with right:
            st.write("Job-type mix (first listed type, S2 postings)")
            st.dataframe(
                postings["type_group"].value_counts().rename_axis("type_group"),
                use_container_width=True,
            )
        st.write("Filter funnel")
        st.dataframe(data["data_quality"].head(7), use_container_width=True)

    with tabs[1]:
        st.subheader("Skill mentions (description only; mention ≠ requirement)")
        scope = st.selectbox(
            "Scope (denominator shown in table; filter does not change "
            "headline denominators elsewhere)",
            skills["scope"].unique().tolist(),
        )
        category = st.selectbox(
            "Category filter",
            ["All categories"] + sorted(skills["category"].unique().tolist()),
        )
        scoped = skills[skills["scope"] == scope]
        if category != "All categories":
            scoped = scoped[scoped["category"] == category]
        top = scoped.head(15).copy()
        top["share_pct"] = top["share"] * 100
        st.plotly_chart(
            px.bar(
                top.sort_values("share_pct"),
                x="share_pct",
                y="skill",
                orientation="h",
                color="category",
                labels={"share_pct": "% mentioning (Wilson CI in table)"},
            ),
            use_container_width=True,
        )
        st.dataframe(scoped, use_container_width=True)
        st.write("Top co-occurrence pairs (universe, descriptive only)")
        st.dataframe(data["skill_cooccurrence"].head(15), use_container_width=True)

    with tabs[2]:
        st.subheader("Analyst family vs Data Scientist")
        st.caption(
            "A difference is claimed only where both scopes have S3 n≥10 "
            "and Wilson 95% intervals do not overlap; otherwise the skills "
            "are indistinguishable at this n. Thin scopes are counts only."
        )
        fam = skills[skills["scope"] == "analyst_family"].set_index("skill")
        sci = skills[skills["scope"] == "data_scientist"].set_index("skill")
        rows = []
        for skill in fam.index:
            f_row, s_row = fam.loc[skill], sci.loc[skill]
            both_big = (
                int(f_row["denominator"]) >= 10 and int(s_row["denominator"]) >= 10
            )
            if both_big and float(f_row["ci_low"]) > float(s_row["ci_high"]):
                verdict = "higher in Analyst family in this snapshot"
            elif both_big and float(s_row["ci_low"]) > float(f_row["ci_high"]):
                verdict = "higher in Data Scientist in this snapshot"
            else:
                verdict = "indistinguishable at this n"
            rows.append(
                {
                    "skill": skill,
                    "analyst_family": (
                        f"{int(f_row['mentions'])}/{int(f_row['denominator'])} "
                        f"{_ci(f_row, 'share', 'ci_low', 'ci_high')}"
                    ),
                    "data_scientist": (
                        f"{int(s_row['mentions'])}/{int(s_row['denominator'])} "
                        f"{_ci(s_row, 'share', 'ci_low', 'ci_high')}"
                    ),
                    "verdict": verdict,
                }
            )
        st.dataframe(pd.DataFrame(rows), use_container_width=True)
        st.write("All scopes (thin = S3 n<10, counts + intervals only)")
        st.dataframe(
            skills[
                [
                    "scope",
                    "skill",
                    "mentions",
                    "denominator",
                    "share",
                    "ci_low",
                    "ci_high",
                    "thin",
                    "small",
                    "status",
                ]
            ],
            use_container_width=True,
        )

    with tabs[3]:
        st.subheader("Geographic eligibility (multi-label; can sum >100%)")
        geo: pd.DataFrame = data["geo_summary"]
        geo_chart = geo.head(12).copy()
        geo_chart["share_pct"] = geo_chart["share"] * 100
        st.plotly_chart(
            px.bar(
                geo_chart.sort_values("share_pct"),
                x="share_pct",
                y="geo_token",
                orientation="h",
                labels={"share_pct": "% eligible in token"},
            ),
            use_container_width=True,
        )
        st.dataframe(geo, use_container_width=True)
        st.subheader("Salary disclosure and USD-yearly subset")
        universe = roles[roles["scope"] == "universe"].iloc[0]
        st.write(
            f"Disclosed: {int(universe['n_salary_disclosed'])}/"
            f"{int(universe['n_postings'])} "
            f"{_ci(universe, 'salary_disclosure_rate', 'disclosure_ci_low', 'disclosure_ci_high')}. "
            "Headline stats use complete USD-yearly postings only; no "
            "currency conversion, no annualising hourly pay."
        )
        st.dataframe(data["salary_summary"], use_container_width=True)

    with tabs[4]:
        st.subheader("Skills-gap briefing")
        st.caption(
            "Illustrative early-career analyst reference profile — not "
            "Victor's CV, not any real person's skills. Ranked by "
            "Analyst-family Wilson lower bound; this senior, remote, "
            "tech-leaning feed over-weights senior/stack skills, so do "
            "not over-read the advice."
        )
        gap: pd.DataFrame = data["gap_briefing"]
        ranked = gap[gap["gap_rank"].notna()].copy()
        ranked["ci_low_pct"] = ranked["analyst_family_ci_low"] * 100
        st.plotly_chart(
            px.bar(
                ranked.sort_values("ci_low_pct"),
                x="ci_low_pct",
                y="skill",
                orientation="h",
                color="profile_level",
                labels={"ci_low_pct": "Analyst-family Wilson lower bound (%)"},
            ),
            use_container_width=True,
        )
        st.write("Finish learning (profile: learning)")
        st.dataframe(
            ranked[ranked["profile_level"] == "learning"],
            use_container_width=True,
        )
        st.write("Start (profile: none)")
        st.dataframe(
            ranked[ranked["profile_level"] == "none"], use_container_width=True
        )
        st.write("Maintain (profile: have, unranked)")
        st.dataframe(gap[gap["profile_level"] == "have"], use_container_width=True)

    with tabs[5]:
        st.subheader("Snapshot postings (minimal extract; no description text)")
        role_filter = st.multiselect(
            "Role filter", sorted(postings["role"].unique().tolist())
        )
        level_filter = st.multiselect(
            "Level filter", sorted(postings["level_group"].unique().tolist())
        )
        geo_tokens = sorted(
            {
                token
                for value in postings["geo_tokens"]
                for token in str(value).split(";")
            }
        )
        geo_filter = st.multiselect("Eligible-in filter", geo_tokens)
        skill_filter = st.selectbox(
            "Mentioned-skill filter",
            ["Any skill"] + sorted(data["posting_skills"]["skill"].unique().tolist()),
        )
        filtered = postings.copy()
        if role_filter:
            filtered = filtered[filtered["role"].isin(role_filter)]
        if level_filter:
            filtered = filtered[filtered["level_group"].isin(level_filter)]
        if geo_filter:
            filtered = filtered[
                filtered["geo_tokens"].apply(
                    lambda value: bool(set(str(value).split(";")) & set(geo_filter))
                )
            ]
        if skill_filter != "Any skill":
            ids = data["posting_skills"][
                (data["posting_skills"]["skill"] == skill_filter)
                & (data["posting_skills"]["mentioned"] == 1)
            ]["posting_id"]
            filtered = filtered[filtered["posting_id"].isin(ids)]
        st.caption(
            f"Showing {len(filtered)} of {len(postings)} snapshot postings "
            "(filtered scope; headline denominators are unchanged)."
        )
        display = filtered[
            [
                "posting_id",
                "title",
                "company",
                "role",
                "geo_tokens",
                "level_group",
                "type_group",
                "pub_date_utc",
                "expiry_date_utc",
                "url",
            ]
        ].copy()
        st.dataframe(
            display,
            use_container_width=True,
            column_config={
                "url": st.column_config.LinkColumn(
                    "View on Jobicy (snapshot listing, may be expired)"
                )
            },
        )

    with tabs[6]:
        st.subheader("Methods & caveats")
        st.markdown(f"""
- **One board, one week, remote only.** {source['analysis_n_s2']} postings
  published {str(source['pub_date_min_utc'])[:10]}–{str(source['pub_date_max_utc'])[:10]}
  in Jobicy's "Data Science & Analytics" category, retrieved
  {source['snapshot_date_utc']}. This is a census of that category-window,
  not a sample of the job market.
- **Senior-heavy mix.** Entry-level inference is not supported; see the
  Overview level mix.
- **Analyst titles are thin.** Headline skill demand is reported for the
  Analyst family (n={int(family['n_postings'])}, {composition}) with
  DA-only figures as counts + intervals. Role differences are claimed
  only where both roles have n ≥ 10 and Wilson 95% intervals do not overlap.
- **Mention ≠ requirement.** A skill counts if the frozen 30-skill lexicon
  (v1, frozen 2027-01-01 before the fetch) matches the description text.
  Required vs preferred vs boilerplate cannot be distinguished.
- **Geo is eligibility, not location.** Multi-label shares can sum to
  more than 100%.
- **Salary is disclosed-only.** Headline stats use the complete
  USD-yearly subset with n shown; no conversion, no annualising, no
  external benchmark pooled.
- **Small n, wide intervals.** Every share carries a Wilson 95% interval
  and its denominator. Thin cells (scope n < 10) are counts + intervals
  only, never bare percentages or rankings.
- **Historical snapshot.** Listings may be expired; links go to the
  original Jobicy pages. The gap briefing uses a labelled illustrative
  profile, not a CV.
- **SQL cross-check.** Three documented queries in `docs/sql_queries.md`
  reproduce headline tables from the committed CSVs via stdlib sqlite3.
""")
        st.write("Frozen lexicon (30 skills)")
        st.dataframe(data["lexicon"], use_container_width=True)
        st.write("Data quality / funnel")
        st.dataframe(data["data_quality"], use_container_width=True)

    st.caption(ATTRIBUTION)


if __name__ == "__main__":
    main()
