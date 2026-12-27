"""Streamlit dashboard: Cargo 2000 delivery-delay analysis (Day 50).

Reads committed processed CSVs only. This is an analysis dashboard for
one historical anonymised dataset — not a production scoring system.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
CHARTS = ROOT / "outputs" / "charts"


def load(name: str) -> pd.DataFrame:
    """Load one processed table."""
    return pd.read_csv(PROCESSED / f"{name}.csv")


def main() -> None:
    """Render the dashboard."""
    st.set_page_config(page_title="Day 50 — Delivery Delay Predictor", layout="wide")
    st.title("Supply Chain Delivery Delay Predictor")
    st.caption(
        "Cargo 2000 airfreight (UCI 382, CC BY 4.0): 3,942 shipments, "
        "booking-time planned features only — every actual duration is "
        "excluded from the model to prevent label leakage."
    )
    quality = load("data_quality").set_index("check")["value"]
    metrics = load("model_metrics")
    primary = metrics[(metrics["split"] == "test") & (metrics["is_primary"] == 1)].iloc[
        0
    ]
    budget = load("alert_budget")
    budget = budget[budget["scenario_prevalence"].isna()]

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Shipments", f"{int(quality['rows']):,}")
    col2.metric(
        "Late rate",
        f"{quality['late_prevalence']:.1%}",
        help="Outgoing leg effective total > planned total",
    )
    col3.metric(
        "Test PR-AUC",
        f"{primary['pr_auc']:.3f}",
        help=f"Prevalence baseline {primary['prevalence']:.3f}",
    )
    col4.metric(
        "Precision@10%",
        f"{budget.loc[budget['budget_fraction'] == 0.10, 'precision_at_k'].iloc[0]:.2f}",
        help="Share of top-10% alerts that were truly late (test)",
    )

    st.warning(
        "Caveat: 'late' means overrunning the route-map plan in one "
        "forwarder's five-month anonymised airfreight data — not "
        "missing a customer promise. Not a production system."
    )

    st.header("Late rate by route structure")
    st.image(str(CHARTS / "01_late_rate_by_route_structure.png"))
    st.dataframe(load("class_and_route_summary"), width="stretch")

    st.header("Model performance (held-out test)")
    st.image(str(CHARTS / "02_pr_roc_curves.png"))
    st.dataframe(metrics, width="stretch")
    st.caption(
        f"Primary model: {primary['model']}; threshold "
        f"{primary['threshold']:.3f} chosen on validation only "
        "(5:1 missed-late:false-alert cost assumption)."
    )

    st.header("Alert budget explorer")
    choice = st.select_slider(
        "Alert budget (% of shipments flagged)",
        options=[5, 10, 20],
        value=10,
    )
    row = budget[budget["budget_fraction"] == choice / 100].iloc[0]
    st.write(
        f"Flagging the top {choice}% ({int(row['k'])} shipments) catches "
        f"{int(row['hits'])} late shipments: precision "
        f"{row['precision_at_k']:.2f}, recall {row['recall_at_k']:.2f}, "
        f"lift {row['lift_vs_prevalence']:.2f}× prevalence."
    )
    st.image(str(CHARTS / "03_alert_budget.png"))

    st.header("Per-segment performance and calibration")
    st.image(str(CHARTS / "04_per_segment_performance.png"))
    st.image(str(CHARTS / "05_calibration_and_scores.png"))

    st.header("What drives the score")
    st.dataframe(load("permutation_importance").head(12), width="stretch")

    st.header("Mitigation ideas (hypotheses to test, not proven fixes)")
    st.markdown(
        "- **Triage by score, not by hops alone:** the hops≥2 rule is "
        "barely better than prevalence; ranked alerts concentrate "
        "late shipments far better (see alert budget).\n"
        "- **Re-plan tight outgoing legs:** planned stage mix "
        "(especially delivery/arrival shares) carries signal — audit "
        "routes whose planned buffers are thin relative to history.\n"
        "- **Simplify multi-hop outgoing routes** where commercial "
        "terms allow, and monitor them first when they cannot change.\n"
        "- **Set buffers from observed overrun quantiles** per route "
        "structure instead of uniform padding, then A/B test the "
        "change — this dataset alone cannot prove causality."
    )
    st.caption(
        "Priority list (top-50 test scores) is a demonstration "
        "artefact in data/processed/priority_list.csv, not work orders."
    )


if __name__ == "__main__":
    main()
