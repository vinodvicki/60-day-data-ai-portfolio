"""Day 26 — Student Dropout Risk Explorer: Streamlit dashboard.

Reads the processed CSVs only — never the live API, never the raw
file. Scope: 4,424 students at one Portuguese higher-education
institution, 2021 data — a case study, not a general claim about
why students drop out.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

# Streamlit runs src/app.py with src/ on sys.path, not the day folder —
# add the day folder first so `src.*` imports resolve (same bootstrap
# as tests/conftest.py).
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src import classify

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
DATA = ROOT / "data"

ATTRIBUTION = (
    "Data: UCI Machine Learning Repository, Predict Students' Dropout "
    "and Academic Success dataset (Realinho, Martins, Machado & "
    "Baptista, 2021), DOI 10.24432/C5MC89, downloaded 2026-12-03. "
    "Students enrolled in undergraduate degrees at one higher-education "
    "institution in Portugal."
)

ETHICS_SHORT = [
    (
        "One Portuguese higher-education institution, one dataset (created "
        "2021) — nothing here generalises to other countries, institutions, "
        "or years."
    ),
    (
        "Enrolled (17.95%) is a censored outcome — the binary indicator folds "
        "it in with Graduate as 'not dropout'; the three-class view is shown "
        "alongside so the folding is visible."
    ),
    (
        "Semester performance is measured after enrolment — the full model is "
        "an early-warning tool, not an enrolment-time forecast."
    ),
    (
        "Macro variables (unemployment, inflation, GDP) have only 9–10 "
        "distinct values — cohort-level context, never personal risk factors, "
        "and excluded from both model variants."
    ),
    (
        "Group gaps are descriptive, not causal — they describe who drops out "
        "more often in this data; they must never be used to penalise, "
        "screen, or stereotype a student. The risk indicator is a prompt for "
        "support, not a judgement."
    ),
    (
        "Thin groups carry no rate: marital levels with n < 30 pool into "
        "'other' (n=35); non-Portuguese nationalities pool into "
        "'non-Portuguese' (n=110); course 33 (n=12) is omitted."
    ),
    (
        "The data contains no names, no student identifiers, and no contact "
        "details — a risk score must never be attached to an identifiable "
        "student from this project."
    ),
    "No causal identification — every finding is an association.",
    (
        "The flag is the shipped indicator's output on the full cohort "
        "(in-sample for the re-trained model) — the test-set metrics are the "
        "generalisation evidence."
    ),
    (
        "Fairness gaps are descriptive disparities in the data and the model, "
        "not proof of bias and not a reason to act against any group."
    ),
]

FAIRNESS_GROUPINGS = [
    "gender",
    "age_band",
    "scholarship",
    "debtor",
    "tuition",
    "displaced",
    "daytime_evening",
    "international",
    "special_needs",
]

RISK_FACTOR_LABELS = {
    "no_sem1_approved": "approved no units in semester 1",
    "no_sem2_grade": "no grade recorded in semester 2",
    "tuition_not_up_to_date": "tuition fees not up to date",
    "debtor": "is a debtor",
    "age_25_plus": "aged 25+ at enrolment",
    "no_scholarship": "holds no scholarship",
    "evening_attendance": "evening attendance",
}

SUPPORT_QUESTIONS = {
    "no_sem1_approved": "Has the student met with an academic advisor about "
    "semester 1 — what blocked them from completing units?",
    "no_sem2_grade": "Is the student still attending in semester 2, or has "
    "contact been lost — what would re-engage them?",
    "tuition_not_up_to_date": "Is there a payment plan, fee waiver, or "
    "hardship fund the student has not been offered?",
    "debtor": "Has the student been offered financial counselling or a "
    "repayment plan before any academic consequence?",
    "age_25_plus": "Does the student juggle work or family commitments — "
    "would flexible scheduling or part-time options help?",
    "no_scholarship": "Has the student been checked for scholarship or "
    "bursary eligibility they may not know about?",
    "evening_attendance": "Do evening timetables or transport limit the "
    "student — is daytime or blended support available?",
}


@st.cache_data
def load_processed() -> dict[str, pd.DataFrame]:
    """Load the frozen processed CSVs (cached for the session)."""
    return {
        "students": pd.read_csv(PROCESSED / "students.csv"),
        "summaries": pd.read_csv(PROCESSED / "summaries.csv"),
        "inference": pd.read_csv(PROCESSED / "inference.csv"),
        "classifier": pd.read_csv(PROCESSED / "classifier_metrics.csv"),
        "fairness": pd.read_csv(PROCESSED / "fairness.csv"),
        "risk_bands": pd.read_csv(PROCESSED / "risk_bands.csv"),
        "at_risk": pd.read_csv(PROCESSED / "at_risk.csv"),
    }


@st.cache_resource
def three_class_matrix(students: pd.DataFrame) -> np.ndarray:
    """Three-class confusion matrix for LR full, re-trained in-memory
    from the processed students.csv (no model file is committed)."""
    x, _ = classify.make_features(students, "full")
    return classify.three_class_confusion(x, students["Target"])


def main() -> None:
    """Render the dropout-risk dashboard."""
    data = load_processed()
    students = data["students"]
    source = json.loads((DATA / "data_source.json").read_text())

    st.set_page_config(
        page_title="Student Dropout Risk Explorer — Day 26", layout="wide"
    )
    st.title("Student Dropout Risk Explorer")
    st.markdown(
        "4,424 students at one Portuguese higher-education institution, "
        "2021 data — a case study, not a general claim about why students "
        "drop out."
    )
    if source.get("synthetic"):
        st.warning("Synthetic fallback data — see data/README.md.")

    band_filter = st.sidebar.selectbox(
        "Risk band", ["all", "low", "medium", "high"], index=0
    )
    grouping = st.sidebar.selectbox("Fairness grouping", FAIRNESS_GROUPINGS, index=0)
    variant = st.sidebar.selectbox(
        "Classifier variant", ["full", "enrolment-only"], index=0
    )

    n = len(students)
    dropout_rate = float((students["Target"] == "Dropout").mean() * 100)
    enrolled_share = float((students["Target"] == "Enrolled").mean() * 100)
    graduate_share = float((students["Target"] == "Graduate").mean() * 100)
    flagged = int(data["risk_bands"].set_index("band").loc["high", "n"])
    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Students", f"{n:,}")
    col2.metric("Dropout rate", f"{dropout_rate:.2f}%")
    col3.metric("Enrolled share", f"{enrolled_share:.2f}%")
    col4.metric("Graduate share", f"{graduate_share:.2f}%")
    col5.metric("High-risk flagged", f"{flagged:,}")

    st.header("Target distribution")
    st.image(str(ROOT / "outputs" / "charts" / "01_target_distribution.png"))
    st.markdown(
        "Graduate 2,209 (49.93%), Dropout 1,421 (32.12%), Enrolled 794 "
        "(17.95%). The binary dropout indicator folds Enrolled in with "
        "Graduate as 'not dropout' — Enrolled is a censored outcome "
        "(still enrolled at the end of the normal course duration), so "
        "the three-class view is shown alongside every binary number."
    )

    st.header("Dropout signals")
    st.image(str(ROOT / "outputs" / "charts" / "02_signals.png"))
    signals = data["summaries"][
        data["summaries"]["grouping"].isin(
            [
                "sem1_approved_zero",
                "sem2_grade_zero",
                "tuition",
                "debtor",
                "scholarship",
                "age_band",
                "gender",
            ]
        )
    ][["grouping", "level", "n", "dropout_rate", "ci_low", "ci_high"]]
    st.dataframe(signals, width="stretch")
    st.markdown(
        "Approving zero units in semester 1 is the strongest early "
        "signal (79.4% dropout, n=718); a zero second-semester grade is "
        "nearly as strong (83.6%, n=870). Tuition not up to date is the "
        "strongest socio-economic signal (86.6%, n=528). The macro "
        "variables (unemployment, inflation, GDP) are cohort-level "
        "context with only 9–10 distinct values — never per-student "
        "factors, and excluded from both model variants."
    )

    st.header("Fairness — does the indicator treat groups equally?")
    st.image(str(ROOT / "outputs" / "charts" / "03_fairness.png"))
    fair = data["fairness"]
    full = fair[
        (fair["model"] == "logistic_regression")
        & (fair["variant"] == "full")
        & (fair["scope"] == "full")
        & (fair["grouping"] == grouping)
    ]
    st.subheader(f"Logistic regression (full), full scope — {grouping}")
    st.dataframe(
        full[
            [
                "level",
                "n",
                "observed_rate",
                "ci_low",
                "ci_high",
                "predicted_positive_rate",
                "recall_dropout",
            ]
        ],
        width="stretch",
    )
    if len(full) > 0:
        st.markdown(
            f"Demographic-parity difference: "
            f"**{float(full.iloc[0]['demographic_parity_diff']):.3f}**; "
            f"equal-opportunity difference: "
            f"**{float(full.iloc[0]['equal_opportunity_diff']):.3f}**."
        )
    test = fair[
        (fair["model"] == "logistic_regression")
        & (fair["variant"] == "full")
        & (fair["scope"] == "test")
        & (fair["grouping"] == grouping)
    ]
    if len(test) > 0:
        st.subheader(f"Test-scope cross-check (n=885) — {grouping}")
        st.dataframe(
            test[
                [
                    "level",
                    "n",
                    "observed_rate",
                    "predicted_positive_rate",
                    "recall_dropout",
                ]
            ],
            width="stretch",
        )
        st.markdown(
            f"Test-scope gaps — parity "
            f"{float(test.iloc[0]['demographic_parity_diff']):.3f}, "
            f"opportunity {float(test.iloc[0]['equal_opportunity_diff']):.3f}."
        )
    else:
        st.markdown(
            "No test-scope rows for this grouping — every test-set level "
            "fell below n=30 and was omitted with its n stated (see "
            "data/README.md)."
        )
    st.markdown(
        "These are **descriptive disparities** in the data and in the "
        "model — they show where the indicator performs differently, not "
        "why. No causal claim about any group, and never a reason to "
        "penalise, screen, or stereotype a student."
    )

    st.header("Classification — early warning, not an enrolment forecast")
    st.image(str(ROOT / "outputs" / "charts" / "04_classifier.png"))
    clf = data["classifier"]
    st.dataframe(
        clf[clf["variant"] == variant][
            [
                "model",
                "variant",
                "n_test",
                "n_dropout_test",
                "accuracy",
                "precision_dropout",
                "recall_dropout",
                "f1_dropout",
                "roc_auc",
                "tn",
                "fp",
                "fn",
                "tp",
            ]
        ],
        width="stretch",
    )
    st.markdown(
        "Semester performance is measured **after enrolment**, so the "
        "full variant is an early-warning tool, not an enrolment-time "
        "forecast. The enrolment-only variant shows what is knowable at "
        "enrolment (LR AUC 0.834 vs 0.929 with semester data). Dropout is "
        "the minority class (32.12%) — precision/recall for the dropout "
        "class are the numbers that matter, never accuracy alone."
    )
    st.subheader("Three-class confusion matrix — logistic regression, full variant")
    cm = three_class_matrix(students)
    cm_frame = pd.DataFrame(
        cm,
        index=["True Dropout", "True Enrolled", "True Graduate"],
        columns=["Pred Dropout", "Pred Enrolled", "Pred Graduate"],
    )
    st.dataframe(cm_frame, width="stretch")
    st.markdown(
        "Test set: 284 Dropout / 159 Enrolled / 442 Graduate. Enrolled is "
        "the hardest class to separate (61 of 159 correct) — expected for "
        "a censored outcome."
    )

    st.header("Risk bands and flagged students")
    st.dataframe(data["risk_bands"], width="stretch")
    st.markdown(
        "Bands are descriptive labels on a predicted probability from the "
        "primary model (logistic regression, full variant, re-trained on "
        "all 4,424 students): low < 20%, medium 20–50%, high > 50%. The "
        "high band is the at-risk flag — 1,221 students (27.60%), of whom "
        "88.12% actually dropped out. The flag is in-sample for the "
        "re-trained model; the test-set metrics above are the "
        "generalisation evidence."
    )
    at_risk = data["at_risk"]
    factor = st.selectbox(
        "Filter by risk factor", ["All"] + sorted(RISK_FACTOR_LABELS), index=0
    )
    shown = at_risk
    if band_filter != "all":
        shown = shown[shown["risk_band"] == band_filter]
    if factor != "All":
        shown = shown[shown["risk_factors"].str.contains(factor, regex=False, na=False)]
    st.markdown(f"**{len(shown):,} flagged students shown.**")
    st.dataframe(
        shown[
            [
                "predicted_probability",
                "risk_band",
                "risk_factors",
                "age_band",
                "gender",
                "scholarship",
                "debtor",
                "tuition",
                "sem1_approved",
                "sem2_grade",
                "dropout",
            ]
        ],
        width="stretch",
    )
    if len(shown) > 0:
        idx = st.selectbox(
            "Pick a flagged student to see their support questions",
            list(shown.index),
            format_func=lambda i: (
                f"p={float(shown.loc[i, 'predicted_probability']):.3f} — "
                f"{shown.loc[i, 'risk_factors'] or 'no listed factor'}"
            ),
        )
        st.markdown("**What support might this student need?**")
        factors = str(shown.loc[idx, "risk_factors"])
        if factors == "none_listed":
            st.markdown(
                "- No single listed factor explains this flag — check in "
                "with the student and ask what is going on."
            )
        else:
            for factor_name in factors.split("; "):
                if factor_name in SUPPORT_QUESTIONS:
                    st.markdown(f"- {SUPPORT_QUESTIONS[factor_name]}")
    st.markdown(
        "The flag asks what support a flagged student may need — it never "
        "prescribes action against a student."
    )

    st.header("Ethics and limitations")
    st.markdown(
        "Short form — the full sheet is "
        "[ETHICS_AND_LIMITATIONS.md](ETHICS_AND_LIMITATIONS.md)."
    )
    for item in ETHICS_SHORT:
        st.markdown(f"- {item}")

    st.caption(ATTRIBUTION)


if __name__ == "__main__":
    main()
