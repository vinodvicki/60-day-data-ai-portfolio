"""Day 35 — Streamlit dashboard: Hotel Reservation Cancellation Predictor.

Reads committed processed CSVs; the what-if scorer refits the logistic
model from the committed slim extract (deterministic, seed 42) so no
pickle is shipped. Aggregate operational planning only — never a basis
for refusing or penalising an individual guest.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

try:
    from src import data_pipeline, features, model
except ImportError:  # pragma: no cover - direct script execution
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from src import data_pipeline, features, model

ROOT: Path = Path(__file__).resolve().parents[1]
PROCESSED: Path = ROOT / "data" / "processed"


@st.cache_data
def load_csv(name: str) -> pd.DataFrame:
    """Load one processed CSV (cached)."""
    return pd.read_csv(PROCESSED / name)


@st.cache_resource
def fitted_logistic() -> model.FittedModel:
    """Refit logistic regression on the training period from slim data."""
    slim = data_pipeline.read_slim(ROOT / "data" / "raw")
    featured = features.add_features(slim)
    train, _ = model.split_temporal(featured)
    numeric, categorical = features.feature_lists()
    estimator = model._fit_one("logistic_regression", train, numeric, categorical)
    return model.FittedModel(
        "logistic_regression", estimator, numeric, categorical, 0.5
    )


def main() -> None:
    """Render the dashboard."""
    st.set_page_config(page_title="Day 35 — Cancellation Predictor", layout="wide")
    st.title("Hotel Reservation Cancellation Predictor")
    st.caption(
        "Day 35 · Antonio, de Almeida & Nunes (2019) hotel bookings "
        "(CC BY 4.0, via TidyTuesday) · target: booking did not result in "
        "a stay (cancellation or no-show) · leakage-free features, "
        "temporal split (train arrivals before 2017, test Jan-Aug 2017)"
    )
    st.warning(
        "Aggregate operational planning only. This score must never be "
        "used to refuse, penalise or surcharge an individual guest. "
        "Associations are not causal effects."
    )

    metrics = load_csv("model_metrics.csv")
    headline_row = (
        metrics[
            metrics["model"].isin(["logistic_regression", "hist_gradient_boosting"])
        ]
        .sort_values("roc_auc", ascending=False)
        .iloc[0]
    )
    baseline = metrics[metrics["model"] == "prevalence_baseline"].iloc[0]
    columns = st.columns(4)
    columns[0].metric("Headline model", str(headline_row["model"]))
    columns[1].metric("Test ROC-AUC", f"{headline_row['roc_auc']:.3f}")
    columns[2].metric(
        "Test PR-AUC",
        f"{headline_row['pr_auc']:.3f}",
        delta=f"baseline {baseline['pr_auc']:.3f}",
    )
    columns[3].metric(
        "Test Brier",
        f"{headline_row['brier']:.3f}",
        delta=f"baseline {baseline['brier']:.3f}",
        delta_color="inverse",
    )

    st.subheader("Model comparison (test arrivals Jan-Aug 2017)")
    st.dataframe(metrics, width="stretch")
    st.caption(
        "Booking-time rows drop the five features not known at booking "
        "creation; the primary score is a day-prior-to-arrival score."
    )

    left, right = st.columns(2)
    with left:
        st.subheader("Risk tiers (headline model)")
        st.dataframe(load_csv("risk_tiers.csv"), width="stretch")
        st.subheader("Calibration deciles")
        st.dataframe(load_csv("calibration_deciles.csv"), width="stretch")
    with right:
        st.subheader("Segment performance (headline model)")
        st.dataframe(load_csv("segment_performance.csv"), width="stretch")
        st.subheader("Top permutation importance (gradient boosting)")
        st.dataframe(load_csv("feature_importance.csv").head(12), width="stretch")

    st.subheader("Observed did-not-stay rates (association only, SQL Q1-Q6)")
    st.dataframe(load_csv("cancellation_rates.csv"), width="stretch")

    st.subheader("What-if scorer (logistic regression, illustrative)")
    st.caption(
        "Illustrates how the score moves with booking features. Not a "
        "guest decision tool."
    )
    form_left, form_right = st.columns(2)
    inputs: dict[str, Any] = {}
    with form_left:
        inputs["hotel"] = st.selectbox("Hotel", ["Resort Hotel", "City Hotel"])
        inputs["lead_time"] = st.slider("Lead time (days)", 0, 500, 60)
        inputs["deposit_type"] = st.selectbox(
            "Deposit type", ["No Deposit", "Non Refund", "Refundable"]
        )
        inputs["distribution_channel"] = st.selectbox(
            "Channel", ["TA/TO", "Direct", "Corporate", "GDS", "Undefined"]
        )
        inputs["market_segment"] = st.selectbox(
            "Market segment",
            [
                "Online TA",
                "Offline TA/TO",
                "Direct",
                "Groups",
                "Corporate",
                "Complementary",
                "Aviation",
                "Undefined",
            ],
        )
    with form_right:
        inputs["previous_cancellations"] = st.slider("Previous cancellations", 0, 10, 0)
        inputs["booking_changes"] = st.slider("Booking changes", 0, 10, 0)
        inputs["total_of_special_requests"] = st.slider("Special requests", 0, 5, 1)
        inputs["adr"] = st.slider("ADR (currency units as recorded)", 0, 400, 100)
        inputs["nights_input"] = st.slider("Nights", 0, 14, 3)

    row: dict[str, Any] = {
        "booking_id": 0,
        "hotel": inputs["hotel"],
        "is_canceled": 0,
        "lead_time": inputs["lead_time"],
        "arrival_date": "2017-06-15",
        "stays_in_weekend_nights": 1,
        "stays_in_week_nights": max(int(inputs["nights_input"]) - 1, 0),
        "adults": 2,
        "children": 0.0,
        "babies": 0,
        "meal": "BB",
        "market_segment": inputs["market_segment"],
        "distribution_channel": inputs["distribution_channel"],
        "is_repeated_guest": 0,
        "previous_cancellations": inputs["previous_cancellations"],
        "previous_bookings_not_canceled": 0,
        "reserved_room_type": "A",
        "booking_changes": inputs["booking_changes"],
        "deposit_type": inputs["deposit_type"],
        "days_in_waiting_list": 0,
        "customer_type": "Transient",
        "adr": float(inputs["adr"]),
        "required_car_parking_spaces": 0,
        "total_of_special_requests": inputs["total_of_special_requests"],
        "reservation_status": "Check-Out",
    }
    featured = features.add_features(pd.DataFrame([row]))
    risk = float(fitted_logistic().predict_risk(featured)[0])
    st.metric("Illustrative predicted did-not-stay risk", f"{risk:.1%}")


if __name__ == "__main__":
    main()
