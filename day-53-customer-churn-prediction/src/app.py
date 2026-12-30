"""Streamlit dashboard: committed tables only, no refit, no pickle.

The risk scorer computes the train-fitted logistic model from committed
coefficients (``logistic_coefficients.csv``) plus Platt parameters in
``data/data_source.json``, labelled as the interpretable model. Features
are months 1-9 aggregates, the label is recorded churn by month 12, one
Iranian operator (UCI 563). Not a production churn system.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

try:
    from src import features
except ImportError:  # pragma: no cover - script-mode fallback
    import features  # type: ignore[no-redef]

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
CHARTS_DIR = PROJECT_ROOT / "outputs" / "charts"
DATA_SOURCE_JSON = PROJECT_ROOT / "data" / "data_source.json"

TABLES = [
    "data_quality",
    "feature_summary",
    "segment_churn_rates",
    "split_summary",
    "validation_tuning",
    "model_metrics",
    "threshold_metrics",
    "alert_budget_metrics",
    "calibration_bins",
    "ablation_metrics",
    "permutation_importance",
    "logistic_coefficients",
    "cost_sensitivity",
    "retention_segments",
    "bootstrap_ci",
    "scored_test_customers",
]

DISCLAIMER = (
    "Illustrative score from one operator's 2020-donated data; not a "
    "production churn system; probability = recorded churn by month 12 "
    "given months 1-9 behaviour, per UCI's documented design."
)


def load_tables(
    processed_dir: Path = PROCESSED_DIR,
) -> dict[str, pd.DataFrame]:
    """Load committed processed CSVs (headless-testable)."""
    return {name: pd.read_csv(processed_dir / f"{name}.csv") for name in TABLES}


def load_source(path: Path = DATA_SOURCE_JSON) -> dict[str, Any]:
    """Load data_source.json including the model_meta block."""
    loaded: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return loaded


def score_customer(
    inputs: dict[str, float],
    coefficients: pd.DataFrame,
    intercept: float,
    platt_a: float,
    platt_b: float,
) -> tuple[float, list[tuple[str, float]]]:
    """Logistic + Platt probability and per-feature contributions.

    ``inputs`` holds raw values for the 11 primary features; transforms
    mirror ``features.transform`` exactly.
    """
    row = pd.DataFrame([{f: inputs[f] for f in features.PRIMARY_FEATURES}])
    matrix = features.transform(row, features.PRIMARY_FEATURES)[0]
    coef = coefficients.set_index("feature")
    logit = intercept
    contributions: list[tuple[str, float]] = []
    for i, feature in enumerate(features.PRIMARY_FEATURES):
        mean = float(coef.loc[feature, "scaler_mean"])
        scale = float(coef.loc[feature, "scaler_scale"])
        weight = float(coef.loc[feature, "coefficient"])
        contribution = weight * (float(matrix[i]) - mean) / scale
        contributions.append((feature, contribution))
        logit += contribution
    raw = 1.0 / (1.0 + math.exp(-logit))
    clipped = min(max(raw, 1e-6), 1.0 - 1e-6)
    calibrated_logit = platt_a * math.log(clipped / (1.0 - clipped)) + platt_b
    calibrated = 1.0 / (1.0 + math.exp(-calibrated_logit))
    contributions.sort(key=lambda item: -abs(item[1]))
    return calibrated, contributions


def _bounds(
    tables: dict[str, pd.DataFrame], feature: str
) -> tuple[float, float, float]:
    summary = tables["feature_summary"].set_index("feature")
    return (
        float(summary.loc[feature, "min"]),
        float(summary.loc[feature, "max"]),
        float(summary.loc[feature, "median"]),
    )


def main() -> None:
    """Render the five-tab dashboard from committed tables."""
    st.set_page_config(page_title="Day 53 - Customer Churn Prediction", layout="wide")
    tables = load_tables()
    source = load_source()
    meta = source["model_meta"]
    headline = str(meta["headline_model"])
    metrics = tables["model_metrics"]
    test_metrics = metrics[metrics["split"] == "test"].set_index("model")
    split = tables["split_summary"].set_index("split")
    bootstrap = tables["bootstrap_ci"].set_index("comparison")
    vs_rule = bootstrap.loc[f"{headline}_calibrated_vs_rule"]
    threshold = tables["threshold_metrics"]
    headline_alerts = threshold[
        (threshold["split"] == "test")
        & (threshold["model"] == f"{headline}_calibrated")
        & (threshold["threshold_label"] == "cost_central_0.25")
    ].iloc[0]

    st.title("Customer Churn Prediction")
    st.caption(
        "Features months 1-9, 3-month planning gap, label = recorded "
        "churn by month 12; one Iranian telecom operator (UCI 563, "
        "DOI 10.24432/C5JW3Z, CC BY 4.0). Telecom data, not e-commerce; "
        "no transfer claim. Offline grouped holdout only - not uplift, "
        "not revenue saved, not production readiness."
    )
    cols = st.columns(5)
    cols[0].metric("Customers", f"{int(split.loc['full', 'n']):,}")
    cols[1].metric("Prevalence", f"{float(split.loc['full', 'prevalence']):.2%}")
    cols[2].metric(
        "Locked test (n / churners)",
        f"{int(split.loc['test', 'n'])} / {int(split.loc['test', 'positives'])}",
    )
    cols[3].metric(
        f"Headline ({headline}) test PR-AUC",
        f"{float(test_metrics.loc[f'{headline}_calibrated', 'pr_auc']):.3f}",
        help="Baseline = prevalence 0.157; rule = "
        f"{float(test_metrics.loc['rule', 'pr_auc']):.3f}; paired "
        f"bootstrap difference vs rule {float(vs_rule['estimate']):+.3f} "
        f"[{float(vs_rule['ci_lower']):+.3f}, "
        f"{float(vs_rule['ci_upper']):+.3f}]",
    )
    cols[4].metric(
        "Alerts at p >= 0.25 (test)",
        f"{int(headline_alerts['alert_count'])} of " f"{int(split.loc['test', 'n'])}",
        help="Central labelled cost assumption: offer cost 10, save rate "
        "20%, margin 200. No causal save claim.",
    )

    tab_scorer, tab_performance, tab_factors, tab_retention, tab_methods = st.tabs(
        [
            "Risk scorer",
            "Model performance",
            "Factors & ablations",
            "Retention plan",
            "Methods & caveats",
        ]
    )

    with tab_scorer:
        st.subheader("Logistic risk scorer (interpretable model)")
        st.warning(DISCLAIMER)
        st.caption(
            "Inputs are bounded to the observed ranges in "
            "feature_summary.csv; defaults are observed medians. The "
            "headline model is gradient boosting; this scorer serves the "
            "train-fitted logistic coefficients so every input's "
            "contribution is visible."
        )
        inputs: dict[str, float] = {}
        left, right = st.columns(2)
        with left:
            inputs["complains"] = float(
                st.selectbox("Complains (months 1-9)", [0, 1], index=0)
            )
            tariff = st.selectbox(
                "Tariff plan", ["pay-as-you-go", "contractual"], index=0
            )
            inputs["tariff_plan"] = 1.0 if tariff == "pay-as-you-go" else 2.0
            status = st.selectbox("Status", ["active", "non-active"], index=0)
            inputs["status"] = 1.0 if status == "active" else 2.0
            inputs["age_group"] = float(st.slider("Age group (1-5 ordinal)", 1, 5, 3))
            inputs["charge_amount"] = float(
                st.slider("Charge amount (0-10 ordinal, not currency)", 0, 10, 0)
            )
            lo, hi, median = _bounds(tables, "subscription_length")
            inputs["subscription_length"] = float(
                st.slider(
                    "Subscription length (months)",
                    int(lo),
                    int(hi),
                    int(median),
                )
            )
        with right:
            for feature, label in (
                ("call_failure", "Call failures"),
                ("seconds_of_use", "Seconds of use (9 months)"),
                ("frequency_of_use", "Frequency of use"),
                ("frequency_of_sms", "Frequency of SMS"),
                ("distinct_called_numbers", "Distinct called numbers"),
            ):
                lo, hi, median = _bounds(tables, feature)
                inputs[feature] = float(st.slider(label, int(lo), int(hi), int(median)))
        platt = meta["platt_parameters"]["logistic"]
        probability, contributions = score_customer(
            inputs,
            tables["logistic_coefficients"],
            float(meta["logistic_intercept"]),
            float(platt["a"]),
            float(platt["b"]),
        )
        st.metric("Calibrated churn probability (logistic)", f"{probability:.1%}")
        if probability >= 0.25:
            st.error(
                "Alert at the central 0.25 threshold (labelled cost "
                "assumption, not a proven save)."
            )
        else:
            st.success("No alert at the central 0.25 threshold.")
        st.write("Top contributing features (log-odds contributions):")
        st.dataframe(
            pd.DataFrame(contributions[:5], columns=["feature", "contribution"]),
            hide_index=True,
        )

    with tab_performance:
        st.subheader("Grouped holdout protocol")
        st.write(
            "Duplicate-grouped StratifiedGroupKFold(5, shuffle, seed 42); "
            "fold 0 is the locked test set. Tuning, Platt calibration, "
            "thresholds, importance and ablations use grouped "
            "out-of-fold predictions inside train only; the test set is "
            "evaluated once. PR-AUC baseline = prevalence (0.157)."
        )
        st.dataframe(tables["model_metrics"], hide_index=True)
        st.image(str(CHARTS_DIR / "02_model_comparison_pr_auc.png"))
        st.image(str(CHARTS_DIR / "03_calibration_curve.png"))
        st.image(str(CHARTS_DIR / "04_alert_budget_precision_recall.png"))
        st.write("Threshold metrics (0.25 primary, 0.50 secondary):")
        st.dataframe(tables["threshold_metrics"], hide_index=True)
        st.write("Alert budgets (top 5% / 10% / 20% scored):")
        st.dataframe(tables["alert_budget_metrics"], hide_index=True)
        st.write("Paired bootstrap 95% CIs on the test set (1,000, seed 42):")
        st.dataframe(tables["bootstrap_ci"], hide_index=True)

    with tab_factors:
        st.subheader("Factors, importance and ablations")
        st.image(str(CHARTS_DIR / "01_churn_rate_by_segment.png"))
        st.image(str(CHARTS_DIR / "05_permutation_importance.png"))
        st.write(
            "Importance is predictive contribution in this sample, not a "
            "causal effect: suppressing complaints would not retain "
            "anyone. Segment rates are descriptive; contractual "
            "customers are only 245 with 6 churners (small-cell flag)."
        )
        st.dataframe(tables["segment_churn_rates"], hide_index=True)
        st.dataframe(tables["permutation_importance"], hide_index=True)
        st.write("Logistic coefficients (per standard deviation):")
        st.dataframe(tables["logistic_coefficients"], hide_index=True)
        st.write(
            "Ablations (train OOF only): removing Status measures how "
            "much performance is detecting customers already "
            "disengaging; adding Customer Value (undisclosed formula) "
            "measures whether the derived value adds anything."
        )
        st.dataframe(tables["ablation_metrics"], hide_index=True)

    with tab_retention:
        st.subheader("Retention waterfall (all 3,150 customers)")
        st.write(
            "Mutually exclusive priority segments. Actions are "
            "hypotheses under labelled cost/save/margin assumptions; "
            "this data contains no experiment, so no uplift or "
            "'customers saved' claim is made anywhere."
        )
        st.dataframe(tables["retention_segments"], hide_index=True)
        st.write(
            "Cost sensitivity: alert if p x save_rate x margin > "
            "offer_cost. Expected net value assumes the stated save "
            "rate - no experiment in this data; uplift needs a "
            "randomised holdout."
        )
        st.dataframe(tables["cost_sensitivity"], hide_index=True)
        st.write(
            "Proving experiment: randomised holdout within each segment "
            "(e.g. 80/20 contact/no-contact), pre-registered save "
            "definition and window, before any uplift claim."
        )

    with tab_methods:
        st.subheader("Methods & caveats")
        st.markdown("""
- **Provenance:** Iranian Churn (2020), UCI Machine Learning
  Repository, DOI 10.24432/C5JW3Z, CC BY 4.0 data licence (code is
  MIT). Roadmap suggested Online Retail / e-commerce data; this day
  deliberately uses telecom churn because retail has no churn label
  and Day 52 already used Online Retail II. No transfer claim.
- **Windows:** features aggregate months 1-9, a 3-month planning
  gap follows, label is recorded churn state at end of month 12 (per
  UCI's documented design; the file has no timestamps to audit this).
  0 means "not churned by month 12", not "never churn"
  (right-censoring); everyone already survived at least 3 months to
  be sampled (left truncation).
- **Deny-list:** label, the deterministic `age` duplicate, and any
  ID/reason/save-offer field (absent, asserted) are never features;
  `customer_value` is ablation-only.
- **Duplicates:** 314 exact-duplicate rows in 162 groups (14 with
  conflicting labels) are never deduped; identical vectors are
  grouped in every split and fold.
- **Limits:** one operator, one 12-month window (calendar dates
  unpublished, donated 2020), 9-month aggregates only - no recency,
  trend, churn date, reason or hazard claim. Status/Customer Value
  timing inside months 1-9 is unauditable; the ablations are the
  mitigation.
- **Production would need:** customer IDs, event timestamps,
  point-in-time feature logging, a randomised uplift experiment,
  drift/calibration monitoring and a serving owner. None exists
  here; this is an offline prioritisation study.
""")
        st.dataframe(tables["data_quality"], hide_index=True)
        st.dataframe(tables["split_summary"], hide_index=True)


if __name__ == "__main__":
    main()
