"""Day 27 — Education Inequality Dashboard: classification.

Predict high_grad = 1 if a district-year's graduation rate is at or
above the median graduation rate of its own state-year, else 0.
Exactly two models (logistic regression, depth-3 decision tree) and
two variants (full, funding_only). Split by year: train 2015-2018,
test 2019. No model file is written; training is in-memory only.
The state-year median is never a feature and grad_rate_pct itself is
never a feature — no leakage.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeClassifier

RANDOM_STATE = 42
TRAIN_YEARS = (2015, 2016, 2017, 2018)
TEST_YEAR = 2019

FULL_FEATURES: list[str] = [
    "funding_per_pupil",
    "poverty_rate_pct",
    "log_enrollment",
    "local_share_pct",
    "state_share_pct",
    "federal_share_pct",
]

FUNDING_ONLY_FEATURES: list[str] = ["funding_per_pupil"]

MODELS: list[str] = ["logistic_regression", "decision_tree"]
VARIANTS: list[str] = ["full", "funding_only"]


def make_label(df: pd.DataFrame) -> pd.Series:
    """high_grad = grad rate >= median graduation rate of its own state-year."""
    if df.empty:
        raise ValueError("make_label needs a non-empty frame")
    medians = df.groupby(["state", "year"])["grad_rate_pct"].transform("median")
    label = (df["grad_rate_pct"] >= medians).astype(int)
    label.index = df.index
    return label


def make_features(df: pd.DataFrame, variant: str) -> tuple[pd.DataFrame, pd.Series]:
    """Feature matrix + label for one variant (``full`` or ``funding_only``)."""
    if variant not in VARIANTS:
        raise ValueError(f"unknown variant {variant!r}")
    frame = df.copy()
    frame["log_enrollment"] = np.log(frame["enrollment"].astype(float))
    cols = FULL_FEATURES if variant == "full" else FUNDING_ONLY_FEATURES
    X = frame[cols].astype(float)
    y = make_label(frame)
    return X, y


def split_by_year(
    X: pd.DataFrame, y: pd.Series, years: pd.Series
) -> tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
    """Train 2015-2018, test 2019 only (the held-out year)."""
    train_mask = years.isin(list(TRAIN_YEARS))
    test_mask = years == TEST_YEAR
    if not train_mask.any() or not test_mask.any():
        raise ValueError("split_by_year needs train years 2015-2018 and test year 2019")
    return (
        X[train_mask],
        X[test_mask],
        y[train_mask],
        y[test_mask],
    )


def _model(model: str) -> Pipeline:
    if model == "logistic_regression":
        estimator = LogisticRegression(max_iter=1000, random_state=RANDOM_STATE)
    elif model == "decision_tree":
        estimator = DecisionTreeClassifier(max_depth=3, random_state=RANDOM_STATE)
    else:
        raise ValueError(f"unknown model {model!r}")
    return Pipeline([("scaler", StandardScaler()), ("model", estimator)])


def train_evaluate(
    X_train: pd.DataFrame,
    y_train: pd.Series,
    X_test: pd.DataFrame,
    y_test: pd.Series,
    model: str,
) -> dict[str, float]:
    """Train one model and evaluate on the test year (high-class metrics)."""
    pipe = _model(model)
    pipe.fit(X_train, y_train)
    y_pred = pipe.predict(X_test)
    proba = pipe.predict_proba(X_test)[:, 1]
    tn, fp, fn, tp = confusion_matrix(y_test, y_pred, labels=[0, 1]).ravel()
    return {
        "accuracy": float(accuracy_score(y_test, y_pred)),
        "precision_high": float(
            precision_score(y_test, y_pred, pos_label=1, zero_division=0)
        ),
        "recall_high": float(
            recall_score(y_test, y_pred, pos_label=1, zero_division=0)
        ),
        "f1_high": float(f1_score(y_test, y_pred, pos_label=1, zero_division=0)),
        "roc_auc": float(roc_auc_score(y_test, proba)),
        "tn": float(tn),
        "fp": float(fp),
        "fn": float(fn),
        "tp": float(tp),
    }


def predict_test(
    df: pd.DataFrame, variant: str, model: str
) -> tuple[pd.DataFrame, pd.Series, np.ndarray]:
    """Re-train one model x variant and predict the 2019 test year.

    Returns the test slice of the panel (with state/year/poverty_band
    intact, for fairness slicing), the true labels and the predicted
    labels.
    """
    X, y = make_features(df, variant)
    X_train, X_test, y_train, y_test = split_by_year(X, y, df["year"])
    pipe = _model(model)
    pipe.fit(X_train, y_train)
    y_pred = np.asarray(pipe.predict(X_test), dtype=int)
    test_frame = df.loc[X_test.index].copy()
    return test_frame, y_test, y_pred


def fit_all(df: pd.DataFrame) -> pd.DataFrame:
    """Train both models x both variants; return the metrics table."""
    if df.empty:
        raise ValueError("fit_all needs a non-empty frame")
    rows: list[dict[str, object]] = []
    for variant in VARIANTS:
        X, y = make_features(df, variant)
        X_train, X_test, y_train, y_test = split_by_year(X, y, df["year"])
        for model in MODELS:
            metrics = train_evaluate(X_train, y_train, X_test, y_test, model)
            rows.append(
                {
                    "model": model,
                    "variant": variant,
                    "n_train": len(X_train),
                    "n_test": len(X_test),
                    "accuracy": metrics["accuracy"],
                    "precision_high": metrics["precision_high"],
                    "recall_high": metrics["recall_high"],
                    "f1_high": metrics["f1_high"],
                    "roc_auc": metrics["roc_auc"],
                    "tn": int(metrics["tn"]),
                    "fp": int(metrics["fp"]),
                    "fn": int(metrics["fn"]),
                    "tp": int(metrics["tp"]),
                }
            )
    table = pd.DataFrame(rows)
    return table.sort_values(["model", "variant"], kind="stable", ignore_index=True)
