"""Day 44 Streamlit dashboard: intrusion-detection metrics explorer.

Reads only committed processed CSVs. Caveat first: RT-IoT2022 is a
lab benchmark with ~90% attack prevalence — not a production IDS
and not an estimate of performance on a real network.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

try:
    from src.model import confusion_at, rates, scenario_metrics
except ImportError:  # pragma: no cover - Streamlit script execution
    from model import confusion_at, rates, scenario_metrics  # type: ignore[no-redef]

ROOT = Path(__file__).resolve().parent.parent
PROCESSED = ROOT / "data" / "processed"


@st.cache_data
def load(name: str) -> pd.DataFrame:
    return pd.read_csv(PROCESSED / name)


def winner_name(metrics: pd.DataFrame) -> str:
    """Winner by validation PR-AUC (tie-break lower Brier)."""
    candidates = metrics[
        (metrics["split"] == "validation") & (metrics["model"] != "prevalence")
    ].sort_values(["pr_auc", "brier"], ascending=[False, True])
    return str(candidates.iloc[0]["model"])


def threshold_metrics(validation: pd.DataFrame, threshold: float) -> dict[str, float]:
    """Validation confusion rates at an explorer threshold."""
    conf = confusion_at(
        validation["label"].to_numpy(),
        validation["score_winner"].to_numpy(),
        threshold,
    )
    return {**{k: float(v) for k, v in conf.items()}, **rates(conf)}


def main() -> None:
    st.set_page_config(page_title="Network Intrusion Detection", layout="wide")
    st.title("Network Intrusion Detection — benchmark explorer")
    st.warning(
        "RT-IoT2022 lab benchmark only: attacks are ~90% of flows "
        "(inverted vs any real network), normal traffic is three IoT "
        "device patterns, and attacks are staged tool runs. Headline "
        "scores are not production IDS performance."
    )
    metrics = load("model_metrics.csv")
    winner = winner_name(metrics)
    test = metrics[(metrics.model == winner) & (metrics.split == "test")].iloc[0]
    cols = st.columns(5)
    cols[0].metric("Winner model", winner)
    cols[1].metric("Test PR-AUC", f"{test.pr_auc:.4f}")
    cols[2].metric("Test recall @ threshold", f"{test.recall:.3f}")
    cols[3].metric("Test FPR @ threshold", f"{100 * test.fpr:.2f}%")
    cols[4].metric("Frozen threshold", f"{test.threshold:.3f}")
    st.caption(
        "Threshold chosen on validation only (lowest with FPR ≤ 1%). "
        "Prevalence baseline PR-AUC is 0.345 (pattern attack share) — "
        "judge the model on FPR, per-category recall and the "
        "prevalence scenarios below, not on PR-AUC alone."
    )

    st.subheader("Per-category results on test (frozen threshold)")
    st.dataframe(load("category_metrics.csv"), width="stretch")

    st.subheader("Threshold explorer (validation predictions)")
    validation = load("validation_predictions.csv")
    threshold = st.slider("Threshold", 0.0, 1.0, float(test.threshold), step=0.005)
    explored = threshold_metrics(validation, threshold)
    cols4 = st.columns(4)
    cols4[0].metric("Validation precision", f"{explored['precision']:.3f}")
    cols4[1].metric("Validation recall", f"{explored['recall']:.3f}")
    cols4[2].metric("Validation FPR", f"{100 * explored['fpr']:.2f}%")
    cols4[3].metric("Alerts / 10,000 flows", f"{explored['alerts_per_10000']:.0f}")

    st.subheader("What if attacks were rare? (scenario calculator)")
    st.caption(
        "Applies test sensitivity/FPR at a chosen attack prevalence. "
        "A scenario, not a forecast: sensitivity/FPR may not "
        "transport to a real network."
    )
    prevalence_pct = st.slider("Attack prevalence (%)", 0.01, 50.0, 1.0, step=0.01)
    scenario = scenario_metrics(
        float(test.recall), float(test.fpr), prevalence_pct / 100.0
    )
    cols3 = st.columns(3)
    cols3[0].metric("Scenario precision", f"{scenario['precision']:.3f}")
    cols3[1].metric("Alerts / 10,000 flows", f"{scenario['alerts_per_10000']:.1f}")
    cols3[2].metric(
        "False alerts / 10,000", f"{scenario['false_alerts_per_10000']:.1f}"
    )
    st.dataframe(load("prevalence_scenarios.csv"), width="stretch")

    st.subheader("Sensitivities (fingerprints and unseen categories)")
    st.dataframe(load("sensitivity_metrics.csv"), width="stretch")


if __name__ == "__main__":
    main()
