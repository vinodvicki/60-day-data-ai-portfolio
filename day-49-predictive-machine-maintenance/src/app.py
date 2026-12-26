"""Day 49 Streamlit dashboard: predictive machine maintenance.

Reads processed CSVs only; no network, no model fitting at render time.
The synthetic / rule-recovery / not-forecasting banner renders before
any number. Headline KPIs always show the primary model beside the
documented-rule baseline, unfiltered.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from sklearn.metrics import precision_recall_curve, roc_curve

ROOT = Path(__file__).resolve().parent.parent
PROCESSED = ROOT / "data" / "processed"

HEADLINE_CAVEAT = (
    "This project uses the AI4I 2020 dataset: synthetic, simulated "
    "milling-process records, not measurements from real machines. No "
    "result here describes any real machine, factory, or failure rate, "
    "and nothing here is a deployable maintenance system. The data have "
    "no timestamp and no machine identity: this is contemporaneous "
    "classification, not forecasting, remaining-useful-life estimation, "
    "or early warning. Three of five failure modes are deterministic "
    "published rules on the inputs, so high scores largely mean the "
    "model recovered the simulator's rules."
)
LABELS = {
    "never_alert": "Never alert",
    "rules_strict": "Rules strict (HDF/PWF/OSF)",
    "rules_plus_twf": "Rules + wear>=200",
    "logreg_raw": "LogReg raw",
    "logreg_engineered": "LogReg engineered (rule recovery)",
    "random_forest_engineered": "Random forest engineered (rule recovery)",
}
ML = ["logreg_raw", "logreg_engineered", "random_forest_engineered"]


@st.cache_data
def load(name: str) -> pd.DataFrame:
    return pd.read_csv(PROCESSED / name)


@st.cache_data
def load_source() -> dict[str, Any]:
    result: dict[str, Any] = json.loads(
        (ROOT / "data" / "data_source.json").read_text()
    )
    return result


def main() -> None:
    st.set_page_config(
        page_title="Day 49 — Predictive Machine Maintenance", layout="wide"
    )
    metrics = load("model_metrics.csv")
    budget = load("alert_budget.csv")
    per_mode = load("per_mode_recall.csv")
    calib = load("calibration_bins.csv")
    priority = load("priority_list.csv")
    preds = load("test_predictions.csv")
    source = load_source()
    test = metrics[metrics["split"] == "test"].set_index("model")
    primary = str(metrics.loc[metrics["is_primary"], "model"].iloc[0])
    prow = test.loc[primary]
    rrow = test.loc["rules_strict"]

    st.title("Predictive Machine Maintenance — alert precision at 3.39% prevalence")
    st.warning(HEADLINE_CAVEAT)
    st.caption(
        "AI4I 2020 (UCI 601, S. Matzka 2020, DOI 10.24432/C5HS5C, CC BY 4.0) · "
        f"fetched {source['fetched_at_utc']} · 10,000 records, 339 failures "
        "(3.39%) · split train 6,000 / validation 2,000 / test 2,000 "
        "(68 test failures) · never-alert accuracy 96.61% catches nothing, "
        "so accuracy is never the headline."
    )

    cols = st.columns(4)
    cols[0].metric("Records / failures", "10,000 / 339", help="3.39% prevalence")
    cols[1].metric(
        "Primary model",
        "RF (eng.)",
        help=LABELS[primary] + " — rule recovery",
    )
    cols[2].metric(
        "Primary test PR-AUC",
        f"{prow['pr_auc']:.3f}",
        help="Random baseline = prevalence 0.034",
    )
    cols[3].metric("Test failures", "68 of 2,000")
    cols2 = st.columns(2)
    cols2[0].metric(
        "Primary at chosen threshold (test)",
        f"P {prow['precision']:.3f} · R {prow['recall']:.3f}",
        help=f"TP {int(prow['tp'])} FP {int(prow['fp'])} FN {int(prow['fn'])}",
    )
    cols2[1].metric(
        "Documented rules strict (test)",
        f"P {rrow['precision']:.3f} · R {rrow['recall']:.3f}",
        help=f"TP {int(rrow['tp'])} FP {int(rrow['fp'])} FN {int(rrow['fn'])}",
    )
    st.write(
        f"Primary counts: TP {int(prow['tp'])}, FP {int(prow['fp'])}, "
        f"FN {int(prow['fn'])} of 68 test failures. Rules strict: "
        f"TP {int(rrow['tp'])}, FP {int(rrow['fp'])}, FN {int(rrow['fn'])}. "
        "The published rules are the comparator every ML number is judged "
        "against; if ML does not beat them, that is the finding."
    )

    st.sidebar.header("Views")
    selected = st.sidebar.selectbox(
        "Model for alert-budget / PR views",
        ML,
        index=ML.index(primary),
        format_func=lambda m: LABELS[m],
    )
    show_posthoc = st.sidebar.toggle(
        "Show post-hoc outcomes (not available at scoring time)", value=False
    )

    st.header("Alert budget — precision bought per inspection budget")
    st.caption(
        "Top 1/2/5/10% of 2,000 held-out test records (20/40/100/200 "
        "alerts). Operating threshold uses a labelled illustrative 10:1 "
        "missed-failure:false-inspection cost assumption, not measured "
        "cost data. Rule baselines are single operating points: rules "
        f"strict {int(rrow['alerts'])} alerts, P {rrow['precision']:.3f}, "
        f"R {rrow['recall']:.3f}."
    )
    fig = go.Figure()
    for model_id in ML:
        part = budget[budget["model"] == model_id]
        width = 4 if model_id == selected else 2
        fig.add_trace(
            go.Scatter(
                x=part["budget_pct"],
                y=part["precision_at_budget"],
                mode="lines+markers",
                name=f"{LABELS[model_id]} precision",
                line={"width": width},
            )
        )
        fig.add_trace(
            go.Scatter(
                x=part["budget_pct"],
                y=part["recall_at_budget"],
                mode="lines+markers",
                name=f"{LABELS[model_id]} recall",
                line={"width": width, "dash": "dot"},
            )
        )
    fig.add_hline(y=0.034, line_dash="dash")
    fig.update_layout(
        xaxis_title="alert budget (% of test)",
        yaxis_title="precision / recall",
        yaxis_range=[0, 1.05],
    )
    st.plotly_chart(fig, width="stretch")
    st.dataframe(budget, width="stretch")

    st.header("Model comparison (validation + test)")
    st.dataframe(metrics, width="stretch")
    y = preds["actual_machine_failure_posthoc"]
    fig = go.Figure()
    for model_id in ML:
        precision, recall, _ = precision_recall_curve(y, preds[f"score_{model_id}"])
        fig.add_trace(
            go.Scatter(
                x=recall, y=precision, mode="lines", name=f"{LABELS[model_id]} PR"
            )
        )
    fig.add_hline(y=0.034, line_dash="dash")
    fig.update_layout(
        title="Precision-recall on test (baseline 0.034)",
        xaxis_title="recall",
        yaxis_title="precision",
    )
    st.plotly_chart(fig, width="stretch")
    fig = go.Figure()
    for model_id in ML:
        fpr, tpr, _ = roc_curve(y, preds[f"score_{model_id}"])
        fig.add_trace(
            go.Scatter(x=fpr, y=tpr, mode="lines", name=f"{LABELS[model_id]} ROC")
        )
    fig.update_layout(
        title="ROC on test (secondary: flatters at low prevalence)",
        xaxis_title="false positive rate",
        yaxis_title="true positive rate",
    )
    st.plotly_chart(fig, width="stretch")
    raw_auc = test.loc["logreg_raw", "pr_auc"]
    eng_auc = test.loc["logreg_engineered", "pr_auc"]
    st.write(
        f"Engineered vs raw (identical logistic config): test PR-AUC "
        f"{eng_auc:.3f} engineered vs {raw_auc:.3f} raw — the engineered "
        "quantities are the simulator's rule quantities, so any gain is "
        "rule recovery, labelled as such."
    )
    st.subheader("Permutation importance (validation, PR-AUC drop) — rule recovery")
    st.dataframe(load("permutation_importance.csv"), width="stretch")

    st.header("Per-mode recall (test)")
    st.caption(
        "Denominator: mode=1 and Machine failure=1. TWF is partly random "
        "and RNF fully random by construction — a recall ceiling, not a "
        "modelling failure. Mode columns are post-hoc labels, never features."
    )
    fig = go.Figure()
    for model_id in dict.fromkeys(per_mode["model"]):
        part = per_mode[per_mode["model"] == model_id]
        fig.add_trace(
            go.Bar(
                x=part["mode"], y=part["recall"], name=LABELS.get(model_id, model_id)
            )
        )
    fig.update_layout(
        barmode="group", yaxis_range=[0, 1.1], yaxis_title="recall within mode"
    )
    st.plotly_chart(fig, width="stretch")
    st.dataframe(per_mode, width="stretch")

    st.header("Calibration (primary model, test)")
    st.write(
        f"Brier calibrated {prow['brier']:.6f} vs uncalibrated "
        f"{prow['brier_uncalibrated']:.6f}. Scores are called probabilities "
        "only after Platt calibration on validation; uncalibrated scores "
        "are ranking scores. Platt scaling is monotonic, so rankings, "
        "alert budgets and PR-AUC are unchanged by calibration."
    )
    fig = go.Figure()
    for version in ("uncalibrated", "calibrated"):
        part = calib[(calib["score_version"] == version) & (calib["n"] > 0)]
        fig.add_trace(
            go.Scatter(
                x=part["mean_score"],
                y=part["observed_failure_rate"],
                mode="lines+markers",
                name=version,
            )
        )
    fig.add_trace(go.Scatter(x=[0, 1], y=[0, 1], mode="lines", name="perfect"))
    fig.update_layout(xaxis_title="mean score", yaxis_title="observed failure rate")
    st.plotly_chart(fig, width="stretch")
    st.dataframe(calib, width="stretch")

    st.header("Maintenance priority list (demonstration)")
    st.warning(
        "Demonstration list over simulated held-out records — not a work "
        "order. Top 50 of 2,000 test records by calibrated risk score; "
        "UDI/Product ID are for traceability only, never features."
    )
    shown = (
        priority
        if show_posthoc
        else priority.drop(
            columns=[c for c in priority.columns if c.endswith("_posthoc")]
        )
    )
    st.dataframe(shown, width="stretch")

    st.header("Data quality and discrepancies")
    st.dataframe(load("data_quality.csv"), width="stretch")
    st.dataframe(load("class_and_type_summary.csv"), width="stretch")

    with st.expander("Methods and caveats"):
        st.markdown(
            "Stratified 60/20/20 split (seed 42); preprocessing fitted on "
            "train only; no resampling; validation used for primary "
            "selection, Platt calibration and threshold choice (reuse "
            "disclosed); test touched once. Leakage: UDI, Product ID and "
            "mode columns are never features. Full detail: "
            "`docs/methods_and_caveats.md` in the repository."
        )


if __name__ == "__main__":
    main()
