"""Day 45 Streamlit dashboard: login anomaly alerts explorer.

Reads only committed processed CSVs; no live scoring of user-entered
credentials or IPs. Caveat first: synthetic data only (seed 42,
TEST-NET IPs, fictional regions) -- no number here estimates
performance on a real identity provider and no threshold should be
deployed anywhere. Reason codes are deterministic explainability,
not NLP (login logs have no free text).
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

try:
    from src.features import KEY_FEATURES, REASON_CODES
    from src.model import confusion_at, rates, scenario_metrics
except ImportError:  # pragma: no cover - Streamlit script execution
    from features import KEY_FEATURES, REASON_CODES  # type: ignore[no-redef]
    from model import confusion_at, rates, scenario_metrics  # type: ignore[no-redef]

ROOT = Path(__file__).resolve().parent.parent
PROCESSED = ROOT / "data" / "processed"


@st.cache_data
def load(name: str) -> pd.DataFrame:
    return pd.read_csv(PROCESSED / name)


def winner_name(metrics: pd.DataFrame) -> str:
    """Winner model recorded in model_metrics.csv."""
    return str(metrics.loc[metrics["is_winner"] == 1, "model"].iloc[0])


def threshold_metrics(frame: pd.DataFrame, threshold: float) -> dict[str, float]:
    """Confusion rates for winner scores at an explorer threshold."""
    conf = confusion_at(
        frame["is_anomaly"].to_numpy(dtype=int),
        frame["score_winner"].to_numpy(dtype=float),
        threshold,
    )
    return {**{k: float(v) for k, v in conf.items()}, **rates(conf)}


def filter_alerts(
    predictions: pd.DataFrame, anomaly_type: str, reason_code: str
) -> pd.DataFrame:
    """Test alerts filtered by anomaly type and/or reason code."""
    alerts = predictions[predictions["winner_alert"] == 1]
    if anomaly_type != "all":
        alerts = alerts[alerts["anomaly_type"] == anomaly_type]
    if reason_code != "all":
        alerts = alerts[
            alerts["reason_codes"]
            .fillna("")
            .str.split(";")
            .apply(lambda codes: reason_code in codes)
        ]
    return alerts


def main() -> None:
    st.set_page_config(page_title="Login Activity Anomaly Detector", layout="wide")
    st.title("Login Activity Anomaly Detector — synthetic alerts explorer")
    st.warning(
        "Synthetic data only: 400 pseudonymous users, RFC 5737 TEST-NET "
        "IPs, fictional regions, injected anomalies at ~2.5% prevalence "
        "(seed 42). Circularity caveat: the detector is evaluated on "
        "the same generator family that produced its training data. "
        "Nothing here estimates performance on a real identity "
        "provider, and no threshold on this page should be deployed. "
        "Reason codes are deterministic explainability, not NLP."
    )
    metrics = load("model_metrics.csv")
    winner = winner_name(metrics)
    test_row = metrics[(metrics.model == winner) & (metrics.split == "test")].iloc[0]
    rules_row = metrics[(metrics.model == "rules") & (metrics.split == "test")].iloc[0]
    cols = st.columns(5)
    cols[0].metric("Winner model", winner)
    cols[1].metric("Test PR-AUC (synthetic)", f"{test_row.pr_auc:.4f}")
    cols[2].metric("Test recall @ threshold", f"{test_row.recall:.3f}")
    cols[3].metric("Test FPR @ threshold", f"{100 * test_row.fpr:.2f}%")
    cols[4].metric("Frozen threshold", f"{test_row.threshold:.4f}")
    st.caption(
        "Threshold chosen on val-B only (lowest with FPR <= 1%; Platt "
        "calibration fit on val-A). Rules baseline on test: "
        f"precision {rules_row.precision:.3f}, recall {rules_row.recall:.3f}, "
        f"FPR {100 * rules_row.fpr:.2f}%, PR-AUC {rules_row.pr_auc:.4f}. "
        "1% FPR means ~100 false alerts per 10,000 logins at any prevalence."
    )
    st.subheader("Model comparison (validation selection, test scored once)")
    st.dataframe(metrics, width="stretch")

    st.subheader("Alert explorer (test alerts, causal features + reason codes)")
    test_predictions = load("test_predictions.csv.gz")
    filter_cols = st.columns(2)
    anomaly_type = filter_cols[0].selectbox(
        "Anomaly type",
        ["all", *sorted(test_predictions["anomaly_type"].unique())],
    )
    reason_code = filter_cols[1].selectbox("Reason code", ["all", *REASON_CODES])
    alerts = filter_alerts(test_predictions, str(anomaly_type), str(reason_code))
    st.caption(
        f"{len(alerts):,} alerts match. Feature values are causal "
        "(prior history only; current auth_result is never a feature)."
    )
    st.dataframe(
        alerts[
            [
                "timestamp",
                "user_id",
                "archetype",
                "anomaly_type",
                "score_winner",
                "reason_codes",
                *KEY_FEATURES,
            ]
        ].head(200),
        width="stretch",
    )
    st.dataframe(load("reason_code_summary.csv"), width="stretch")

    st.subheader("Threshold explorer (val-B predictions, frozen point marked)")
    validation = load("validation_predictions.csv.gz")
    val_b = validation[pd.to_datetime(validation["timestamp"]) >= "2025-12-08"]
    score_min = float(val_b["score_winner"].min())
    score_max = float(val_b["score_winner"].max())
    threshold = st.slider(
        "Threshold",
        score_min,
        score_max,
        float(test_row.threshold),
        step=max((score_max - score_min) / 200.0, 1e-6),
    )
    explored = threshold_metrics(val_b, float(threshold))
    cols4 = st.columns(4)
    cols4[0].metric("Val-B precision", f"{explored['precision']:.3f}")
    cols4[1].metric("Val-B recall", f"{explored['recall']:.3f}")
    cols4[2].metric("Val-B FPR", f"{100 * explored['fpr']:.2f}%")
    cols4[3].metric("Alerts / 10,000 logins", f"{explored['alerts_per_10000']:.0f}")
    st.caption(f"Frozen threshold: {float(test_row.threshold):.6f} (val-B FPR <= 1%).")
    st.dataframe(load("threshold_sweep.csv"), width="stretch")

    st.subheader("What if anomalies were rarer? (prevalence calculator)")
    st.caption(
        "Applies measured test sensitivity/FPR at a chosen prevalence. "
        "A scenario, not a forecast: sensitivity/FPR may not transport "
        "to a real identity provider."
    )
    prevalence_pct = st.slider("Anomaly prevalence (%)", 0.01, 2.5, 0.1, step=0.01)
    scenario = scenario_metrics(
        float(test_row.recall), float(test_row.fpr), prevalence_pct / 100.0
    )
    cols3 = st.columns(3)
    cols3[0].metric("Scenario precision", f"{scenario['precision']:.3f}")
    cols3[1].metric("Alerts / 10,000 logins", f"{scenario['alerts_per_10000']:.1f}")
    cols3[2].metric(
        "False alerts / 10,000", f"{scenario['false_alerts_per_10000']:.1f}"
    )
    st.dataframe(load("prevalence_scenarios.csv"), width="stretch")

    st.subheader("Per-type recall and archetype FPR (test, counts + Wilson)")
    st.dataframe(load("type_metrics.csv"), width="stretch")
    st.dataframe(load("slice_metrics.csv"), width="stretch")
    st.dataframe(load("episode_metrics.csv"), width="stretch")

    st.subheader("Sensitivities S1-S3 (held-out type, parameter shift, unseen users)")
    st.dataframe(load("sensitivity_metrics.csv"), width="stretch")


if __name__ == "__main__":
    main()
