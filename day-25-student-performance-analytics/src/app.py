"""Day 25 — Student Performance Analytics: Streamlit dashboard.

Reads the processed CSVs only — never the live API, never the raw
zip. Scope: 1,044 subject-records from 662 students in two
Portuguese secondary schools, 2005–2006 — a case study, not a
general claim about students.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
DATA = ROOT / "data"

ATTRIBUTION = (
    "Data: UCI Machine Learning Repository, Student Performance dataset "
    "(Cortez & Silva, 2008), DOI 10.24432/C5TG7T, downloaded 2026-12-02. "
    "Two secondary schools in Portugal (Gabriel Pereira, Mousinho da "
    "Silveira), 2005–2006 school year."
)

LIMITATIONS = [
    (
        "Two schools in one Portuguese city, 2005–2006 — a case study of 662 "
        "students, not a general claim about students."
    ),
    (
        "53 students (5.1%) scored G3 = 0 — all sat the first period "
        "(G1 > 0), but 20 also scored 0 in the second period — they "
        "did not complete the final assessment for an undocumented reason. "
        "Fail rate is 22.03% with them, 17.86% without them."
    ),
    (
        "Absences barely correlate with G3 linearly (r ≈ −0.05, p = 0.14) — "
        "no smooth-gradient claim; any effect is at the extreme (11+ absences)."
    ),
    (
        "Study time is self-reported in 4 coarse bands (<2 h, 2–5 h, 5–10 h, "
        ">10 h) — the flattening above 5–10 h may be a banding artefact."
    ),
    (
        "Extra support (schoolsup) goes to weaker students — its negative "
        "association is selection, not a treatment effect."
    ),
    (
        "G2 is measured weeks before G3 — the classifier is an early-warning "
        "tool, not an enrolment-time forecast."
    ),
    (
        "366 distinct students appear in both subjects (382 merged rows — "
        "the 13-attribute key is not unique within a file) — combined "
        "figures are subject-records, not independent students."
    ),
    (
        "Grades are on the Portuguese 0–20 scale, pass at 10 — bands and pass "
        "rates are scale-specific."
    ),
    (
        "No causal identification — every finding is an association; the "
        "intervention panel asks questions, it does not prescribe actions."
    ),
]


@st.cache_data
def load_processed() -> dict[str, pd.DataFrame]:
    """Load the frozen processed CSVs (cached for the session)."""
    return {
        "students": pd.read_csv(PROCESSED / "students.csv"),
        "summaries": pd.read_csv(PROCESSED / "summaries.csv"),
        "correlations": pd.read_csv(PROCESSED / "correlations.csv"),
        "inference": pd.read_csv(PROCESSED / "inference.csv"),
        "classifier": pd.read_csv(PROCESSED / "classifier_metrics.csv"),
        "at_risk": pd.read_csv(PROCESSED / "at_risk.csv"),
    }


def main() -> None:
    """Render the student outcome dashboard."""
    data = load_processed()
    students = data["students"]
    source = json.loads((DATA / "data_source.json").read_text())

    st.set_page_config(
        page_title="Student Performance Analytics — Day 25", layout="wide"
    )
    st.title("Student Performance Analytics")
    st.markdown(
        "1,044 subject-records from 662 students in two Portuguese "
        "secondary schools, 2005–2006 — a case study, not a general claim "
        "about students."
    )
    if source.get("synthetic"):
        st.warning("Synthetic fallback data — see data/README.md.")

    subject = st.sidebar.radio(
        "Subject", ["Combined", "Mathematics", "Portuguese"], index=0
    )
    if subject == "Combined":
        frame = students
    else:
        frame = students[students["subject"] == subject]
    show_flagged_only = st.sidebar.checkbox("At-risk students only", value=False)
    if show_flagged_only:
        frame = frame[frame["at_risk"]]

    n = len(frame)
    mean_g3 = float(frame["G3"].mean())
    pass_rate = float((frame["G3"] >= 10).mean() * 100)
    n_fail = int((frame["G3"] < 10).sum())
    n_risk = int(frame["at_risk"].sum())
    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Subject-records", f"{n:,}")
    col2.metric("Mean final grade (G3)", f"{mean_g3:.2f}")
    col3.metric("Pass rate (G3 ≥ 10)", f"{pass_rate:.1f}%")
    col4.metric("Failing (G3 < 10)", f"{n_fail}")
    col5.metric("At-risk (rule)", f"{n_risk}")

    st.header("Grade distribution")
    st.image(str(ROOT / "outputs" / "charts" / "01_grade_distribution.png"))
    st.markdown(
        "Mathematics passes at 67.1%, Portuguese at 84.6% — a 17.5 pp gap. "
        "53 students scored G3 = 0 — all sat the first period "
        "(G1 > 0), but 20 also scored 0 in the second period; they are "
        "kept and flagged, never dropped. Fail rate is 22.03% with them, "
        "17.86% without them."
    )

    st.header("How attendance, past grades and study behaviour relate to G3")
    st.image(str(ROOT / "outputs" / "charts" / "02_relationships.png"))
    corr = data["correlations"]
    corr_show = corr[corr["subject"] == subject][
        ["variable", "n", "r", "ci_low", "ci_high", "p_value"]
    ].rename(
        columns={
            "variable": "Variable",
            "n": "n",
            "r": "r",
            "ci_low": "CI low",
            "ci_high": "CI high",
            "p_value": "p",
        }
    )
    # p-values are stored rounded to 6 decimals, so a true p below
    # 0.0000005 reads as 0.0 — show "<0.001", never "0.00e+00".
    corr_show["p"] = corr_show["p"].map(
        lambda v: "<0.001" if v == 0 else (f"{v:.2e}" if v < 0.001 else f"{v:.3f}")
    )
    st.dataframe(corr_show, width="stretch")
    st.markdown(
        "**Attendance has no linear relationship with the final grade** "
        "(combined r = −0.05, p = 0.14). The effect, if any, is at the "
        "extreme: students with 11+ absences average ≈ 10.4 against 11.9 "
        "for 1–5 absences. Past grades dominate — G2 alone correlates "
        "r = 0.91 with G3."
    )

    st.header("Group means")
    st.image(str(ROOT / "outputs" / "charts" / "03_group_means.png"))
    st.markdown(
        "Past failures are the strongest behavioural signal: 0 failures "
        "averages 12.06, 3 failures 6.80. Study time helps up to 5–10 "
        "hours a week (12.49) and then flattens (12.27 above 10 hours) — "
        "the flattening may be a banding artefact, since study time is "
        "self-reported in 4 coarse bands."
    )

    st.header("Pass/fail classification — early warning, not a forecast")
    st.image(str(ROOT / "outputs" / "charts" / "04_classifier.png"))
    clf = data["classifier"]
    st.dataframe(
        clf[
            [
                "model",
                "variant",
                "n_test",
                "n_fail_test",
                "accuracy",
                "precision_fail",
                "recall_fail",
                "f1_fail",
                "roc_auc",
            ]
        ],
        width="stretch",
    )
    st.markdown(
        "Both models use only pre-final variables. G2 is measured weeks "
        "before the final, so this is an **early-warning** tool, not a "
        "forecast from enrolment data. The G1-only variant shows what is "
        "knowable earlier in the year (AUC ≈ 0.91–0.93 vs ≈ 0.97 with G2). "
        "Fail is the minority class (22%) — precision/recall for the fail "
        "class are the numbers that matter, never accuracy alone."
    )

    st.header("At-risk students and intervention questions")
    at_risk = data["at_risk"]
    if subject != "Combined":
        at_risk = at_risk[at_risk["subject"] == subject]
    st.markdown(
        f"**{len(at_risk)} of 1,044 subject-records (24.7%)** trigger the "
        "at-risk rule: failed (G3 < 10), or G2 < 10 with 10+ absences, or "
        "2+ past failures. 28 flagged students still pass — they are the "
        "early-warning value of the rule, shown here, not hidden."
    )
    factor = st.selectbox(
        "Filter by risk factor",
        ["All", "failed (G3<10)", "G2<10 with 10+ absences", "2+ past failures"],
    )
    shown = at_risk
    if factor != "All":
        shown = at_risk[at_risk["risk_factors"].str.contains(factor, regex=False)]
    st.dataframe(
        shown[
            [
                "subject",
                "school",
                "sex",
                "age",
                "G1",
                "G2",
                "G3",
                "absences",
                "studytime",
                "failures",
                "risk_factors",
            ]
        ],
        width="stretch",
    )
    if len(shown) > 0:
        idx = st.selectbox(
            "Pick a flagged student to see their questions",
            list(shown.index),
            format_func=lambda i: (
                f"{shown.loc[i, 'subject']} — G1 {shown.loc[i, 'G1']}, "
                f"G2 {shown.loc[i, 'G2']}, G3 {shown.loc[i, 'G3']}, "
                f"{shown.loc[i, 'absences']} absences"
            ),
        )
        st.markdown("**Questions to ask for this student:**")
        for question in str(shown.loc[idx, "questions"]).split(" | "):
            st.markdown(f"- {question}")
    st.markdown(
        "These are questions, not prescriptions. No automated action is "
        "recommended — a teacher decides what to do next."
    )

    st.header("Limitations")
    for item in LIMITATIONS:
        st.markdown(f"- {item}")

    st.caption(ATTRIBUTION)


if __name__ == "__main__":
    main()
