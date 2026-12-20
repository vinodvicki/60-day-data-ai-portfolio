"""Day 43 Streamlit prototype: paste an e-mail, see score + explanation.

Scoring replicates the trained TF-IDF + logistic model from committed
CSV tables (vocabulary/idf/coefficients, engineered scaler/coefs) —
no pickle, no network. Historical-corpus caveat is shown up front:
this is a prototype, not a production filter.
"""

from __future__ import annotations

import math
from pathlib import Path

import pandas as pd
import streamlit as st

try:
    from src.features import engineered_features, redact
    from src.model import sigmoid, tfidf_contributions
except ImportError:  # pragma: no cover
    from features import engineered_features, redact  # type: ignore[no-redef]
    from model import sigmoid, tfidf_contributions  # type: ignore[no-redef]

ROOT = Path(__file__).resolve().parent.parent
PROCESSED = ROOT / "data" / "processed"


@st.cache_data
def load(name: str) -> pd.DataFrame:
    return pd.read_csv(PROCESSED / name)


def score_email(subject: str, body: str) -> tuple[float, float, pd.DataFrame]:
    vocab = load("model_vocab.csv")
    eng = load("engineered_model.csv")
    threshold = float(eng["threshold"].iloc[0])
    intercept = float(eng["intercept"].iloc[0])
    clean_subject, clean_body = redact(subject), redact(body)
    text = f"{clean_subject} {clean_body}"
    contributions = tfidf_contributions(text, vocab)
    logit = intercept + sum(item[2] for item in contributions)
    feats = engineered_features(clean_subject, clean_body)
    for row in eng.itertuples():
        value = feats[str(row.feature)]
        logit += float(row.coefficient) * (
            (value - float(row.scaler_mean)) / float(row.scaler_scale)
        )
    table = pd.DataFrame(contributions, columns=["term", "tfidf", "contribution"])
    return sigmoid(logit), threshold, table


def main() -> None:
    st.set_page_config(page_title="AI Phishing Email Detector", layout="wide")
    st.title("AI Phishing Email Detector — prototype")
    st.warning(
        "Historical public corpora only (phishing 2023-24 vs legitimate "
        "mail 2002-03): label is confounded with era/source, so scores "
        "are not modern-inbox performance. Not a production filter. "
        "Never paste real credentials or private mail."
    )
    metrics = load("model_metrics.csv")
    eng = load("engineered_model.csv")
    winner = str(eng["winner"].iloc[0])
    test = metrics[(metrics.model == winner) & (metrics.split == "test")].iloc[0]
    cols = st.columns(5)
    cols[0].metric("Test PR-AUC", f"{test.pr_auc:.4f}")
    cols[1].metric("Precision @ threshold", f"{test.precision:.3f}")
    cols[2].metric("Recall @ threshold", f"{test.recall:.3f}")
    cols[3].metric("False-positive rate", f"{100 * test.fpr:.2f}%")
    cols[4].metric("Operating threshold", f"{float(eng['threshold'].iloc[0]):.3f}")
    st.caption(
        f"Winner model: {winner}. Threshold chosen on validation only "
        "(lowest with FPR <= 1%). False positives quarantined legitimate "
        "mail are the binding cost."
    )

    st.subheader("Try the detector")
    subject = st.text_input("Subject", value="Urgent: verify your account now")
    body = st.text_area(
        "Body",
        value=(
            "Dear customer, your account has been suspended. Verify your "
            "password immediately at https://example.invalid/login or it "
            "will be deactivated today."
        ),
        height=140,
    )
    score, threshold, table = score_email(subject, body)
    verdict = "PHISHING" if score >= threshold else "LEGITIMATE"
    left, right = st.columns(2)
    with left:
        st.metric("Phishing score", f"{score:.3f}", verdict)
        st.caption(f"Verdict threshold {threshold:.3f} (validation FPR<=1% rule).")
        st.progress(min(max(score, 0.0), 1.0))
    with right:
        st.markdown("**Why — exact token contributions (coef x TF-IDF)**")
        if table.empty:
            st.info("No vocabulary terms matched; score is prior/features only.")
        else:
            top = pd.concat([table.head(8), table.tail(5)]).drop_duplicates()
            st.dataframe(top.round(4), width="stretch", hide_index=True)
        st.caption(
            "Explanations explain the model, not attacker intent. "
            "URLs/e-mails/numbers are redacted to tokens before scoring."
        )

    st.subheader("Evaluation summary (held-out test)")
    st.dataframe(metrics.round(4), width="stretch", hide_index=True)
    st.subheader("Subgroup error rates at operating threshold")
    st.dataframe(
        load("subgroup_metrics.csv").round(4), width="stretch", hide_index=True
    )
    st.subheader("Strongest terms")
    st.dataframe(load("top_terms.csv").round(4), width="stretch", hide_index=True)
    if not math.isfinite(float(test.pr_auc)):  # pragma: no cover
        st.error("Metrics unavailable")


if __name__ == "__main__":
    main()
