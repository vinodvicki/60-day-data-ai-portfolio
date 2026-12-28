"""Streamlit dashboard: Day 51 Manufacturing Defect Analysis.

Reads committed processed CSVs only. Every row in the source data is
already a fault (no defect-free denominator, no timestamps), so this is
an inspection-triage analysis of recorded faults — not a production QC
system and not live scoring of new plates.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"


def load(name: str) -> pd.DataFrame:
    """Load one processed table."""
    return pd.read_csv(PROCESSED / f"{name}.csv")


def abstention_curve(predictions: pd.DataFrame) -> pd.DataFrame:
    """Coverage vs accuracy as low-confidence cases route to review.

    Descriptive, validation only: sort by max class probability and
    keep the most confident fraction; no threshold is tuned or shipped.
    """
    prob_cols = [c for c in predictions.columns if c.startswith("prob_")]
    frame = predictions.copy()
    frame["max_probability"] = frame[prob_cols].max(axis=1)
    frame["correct"] = (frame["true_label"] == frame["predicted_label"]).astype(float)
    frame = frame.sort_values("max_probability", ascending=False).reset_index(drop=True)
    rows = []
    for coverage in (1.0, 0.95, 0.90, 0.85, 0.80, 0.70, 0.60, 0.50):
        keep = max(1, round(coverage * len(frame)))
        rows.append(
            {
                "coverage": coverage,
                "accuracy_on_kept": float(frame["correct"].iloc[:keep].mean()),
                "routed_to_review": int(len(frame) - keep),
            }
        )
    return pd.DataFrame(rows)


def main() -> None:
    """Render the dashboard."""
    st.set_page_config(
        page_title="Day 51 — Manufacturing Defect Analysis", layout="wide"
    )
    st.title("Manufacturing Defect Analysis — Steel-Plate Faults")
    st.caption(
        "Steel Plates Faults (UCI 198, Buscema, Terzi & Tastle 2010, "
        "DOI 10.24432/C5J88N, CC BY 4.0). Faults only: shares are among "
        "recorded faults, never defect rates. No timestamps — no "
        "control chart over time is possible from this source."
    )
    summary = load("class_summary")
    metrics = load("model_metrics")
    winner_test = metrics[
        (metrics["is_winner"] == 1) & (metrics["split"] == "test")
    ].iloc[0]
    majority_test = metrics[
        (metrics["model"] == "majority_dummy") & (metrics["split"] == "test")
    ].iloc[0]
    named = summary[summary["is_catch_all"] == 0].iloc[0]

    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Recorded faults", f"{int(summary['count'].sum()):,}")
    col2.metric("Fault types", f"{len(summary)}")
    col3.metric(
        "Largest named type",
        str(named["fault_type"]),
        f"{named['share_among_faults_pct']:.1f}% of faults",
        help="Other_Faults is larger but is a heterogeneous catch-all",
    )
    col4.metric(
        "Test macro-F1",
        f"{winner_test['macro_f1']:.3f}",
        help=(
            f"Bootstrap 95% CI [{winner_test['macro_f1_ci_low']:.3f}, "
            f"{winner_test['macro_f1_ci_high']:.3f}]; inspection-signature "
            "triage, not process prediction"
        ),
    )
    col5.metric(
        "Majority baseline macro-F1",
        f"{majority_test['macro_f1']:.3f}",
        help="Always predicting Other_Faults",
    )
    st.warning(
        "Other_Faults is the largest class and a catch-all — the first "
        "QC action is to split/characterise it, not to 'reduce' an "
        "undefined bucket. Features measure the fault at inspection; "
        "only steel type, thickness and conveyor length are upstream "
        "process context. Associations only, no causal claims."
    )

    tab_pareto, tab_process, tab_model, tab_queue, tab_methods = st.tabs(
        ["Pareto", "Process variables", "Model", "Review queue", "Methods & caveats"]
    )

    with tab_pareto:
        fig = px.bar(
            summary,
            x="fault_type",
            y="count",
            text="share_among_faults_pct",
            title="Recorded faults by type (share among faults labelled)",
        )
        fig.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
        fig.add_scatter(
            x=summary["fault_type"],
            y=summary["cumulative_share_pct"],
            yaxis="y2",
            mode="lines+markers",
            name="Cumulative %",
        )
        fig.update_layout(
            yaxis2={"overlaying": "y", "side": "right", "range": [0, 112]},
            yaxis_title="Count",
        )
        st.plotly_chart(fig, width="stretch")
        st.dataframe(summary, width="stretch")
        st.info(
            "Catch-all explainer: Other_Faults aggregates whatever did "
            "not fit the six named types. Its size is a taxonomy "
            "problem first and a process problem second."
        )

    with tab_process:
        assoc = load("process_associations")
        steel = st.selectbox("Steel type", ["A300", "A400"])
        mix = assoc[
            (assoc["analysis"] == "steel_type_mix") & (assoc["category"] == steel)
        ]
        st.plotly_chart(
            px.bar(
                mix,
                x="fault_type",
                y="share_within_category_pct",
                text="n",
                title=f"Fault mix within {steel} (counts labelled)",
            ),
            width="stretch",
        )
        st.dataframe(
            assoc[assoc["analysis"] != "steel_type_mix"],
            width="stretch",
        )
        st.caption(
            "Effect sizes (Cramér's V / epsilon-squared) with BH-adjusted "
            "p-values. Steel type and thickness are confounded — see "
            "thickness_by_steel_type rows before interpreting either."
        )
        st.dataframe(load("feature_associations"), width="stretch")

    with tab_model:
        st.subheader("Selection: 5-fold CV macro-F1 on train only")
        st.dataframe(load("cv_summary"), width="stretch")
        st.subheader("Ablations (winning family; test descriptive only)")
        st.dataframe(load("ablation_summary"), width="stretch")
        st.subheader("Baselines and candidates")
        st.dataframe(metrics, width="stretch")
        st.subheader("Per-class performance (winner, test)")
        st.dataframe(load("per_class_metrics"), width="stretch")
        confusion = load("confusion_matrix")
        pivot = confusion.pivot(
            index="true_label", columns="predicted_label", values="row_share"
        )
        st.plotly_chart(
            px.imshow(pivot, text_auto=".0%", title="Confusion (row shares)"),
            width="stretch",
        )
        st.subheader("Permutation importance (validation, macro-F1 drop)")
        st.dataframe(load("permutation_importance"), width="stretch")
        st.subheader("Confidence / abstention (validation, descriptive)")
        curve = abstention_curve(load("validation_predictions"))
        st.plotly_chart(
            px.line(curve, x="coverage", y="accuracy_on_kept", markers=True),
            width="stretch",
        )
        st.dataframe(curve, width="stretch")

    with tab_queue:
        st.error(
            "No ground truth: flagged cases are atypical faults worth a "
            "human look, not 'defects the model caught'. Every row is "
            "already a fault."
        )
        anomaly = load("anomaly_flags")
        method = st.selectbox(
            "Flag method", ["isolation_forest_flag", "mahalanobis_flag"]
        )
        flagged = anomaly[anomaly[method] == 1]
        st.metric("Flagged test cases", f"{len(flagged)} / {len(anomaly)}")
        st.dataframe(flagged, width="stretch")
        overlap = anomaly[
            (anomaly["isolation_forest_flag"] == 1) & (anomaly["mahalanobis_flag"] == 1)
        ]
        st.caption(
            f"Both methods flag {len(overlap)} cases; "
            f"{int((flagged['correct'] == 0).sum())} flagged cases were "
            "misclassified by the winner (exploratory overlap only)."
        )

    with tab_methods:
        st.markdown("""
            **Provenance.** Steel Plates Faults, UCI 198, Buscema, Terzi
            & Tastle (2010), DOI 10.24432/C5J88N, CC BY 4.0 (data
            licence; code is MIT). Raw files committed verbatim with
            SHA-256 in `data/data_source.json`.

            **Limitations.** Faults only — no defect-free plates, no
            production denominator, so no defect rate or yield claim.
            No timestamps, plate/shift/machine IDs, spec limits,
            severity or cost. Other_Faults is a catch-all. Geometry /
            luminosity / derived indexes measure the fault itself at
            inspection: high accuracy means the inspection signature
            identifies fault type (triage), not that process variables
            predict quality problems. One undocumented source donated
            in 2010; derived-index formulas undocumented. Random split
            (no time/groups exist) may overstate deployment
            performance. Not a production QC system.

            **A real QC deployment would need** a denominator (all
            plates inspected), timestamps and line/shift IDs, spec
            limits and severity/cost, a split taxonomy for
            Other_Faults, and prospective validation on current
            production before any automated disposition.
            """)
        st.dataframe(load("model_meta"), width="stretch")
        st.dataframe(load("data_quality"), width="stretch")


if __name__ == "__main__":
    main()
