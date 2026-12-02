"""Day 25 — Student Performance Analytics: pass/fail classification.

Exactly two models (plan §3.1): logistic regression and a decision
tree (max_depth=3, for interpretability). The target is fail
(G3 < 10); G3 itself is never a feature. The classifier is an
early-warning tool — G2 is measured weeks before the final — not an
enrolment-time forecast. Models are trained in-memory only; no model
file is committed.
"""

from __future__ import annotations

from typing import cast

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
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier

from src.stats import PASS_MARK

# Pre-final features only. G3 is the target and never appears here.
ALL_FEATURES: list[str] = [
    "G1",
    "G2",
    "studytime",
    "absences",
    "failures",
    "schoolsup",
    "higher",
]
G1_ONLY_FEATURES: list[str] = [
    "G1",
    "studytime",
    "absences",
    "failures",
    "schoolsup",
    "higher",
]
VARIANTS: dict[str, list[str]] = {
    "G1+G2": ALL_FEATURES,
    "G1-only": G1_ONLY_FEATURES,
}
RANDOM_STATE = 42
TEST_SIZE = 0.2


def make_features(df: pd.DataFrame, variant: str) -> tuple[pd.DataFrame, pd.Series]:
    """Feature matrix + fail target for one variant.

    Binary columns are encoded 0/1 (yes → 1). The target is 1 = fail.
    Raises ValueError on an unknown variant or on a G3 leak.
    """
    if variant not in VARIANTS:
        raise ValueError(f"unknown variant {variant!r}; expected {sorted(VARIANTS)}")
    cols = VARIANTS[variant]
    if "G3" in cols:
        raise ValueError("G3 must never be a feature")
    frame = df.copy()
    frame["schoolsup"] = (frame["schoolsup"] == "yes").astype(int)
    frame["higher"] = (frame["higher"] == "yes").astype(int)
    x = frame[cols].astype(float)
    y = (frame["G3"] < PASS_MARK).astype(int)
    return x, y


def split_data(
    x: pd.DataFrame, y: pd.Series
) -> tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series]:
    """Stratified 80/20 train/test split, random_state=42."""
    return cast(
        tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series],
        train_test_split(
            x, y, test_size=TEST_SIZE, random_state=RANDOM_STATE, stratify=y
        ),
    )


def train_evaluate(
    x_train: pd.DataFrame,
    y_train: pd.Series,
    x_test: pd.DataFrame,
    y_test: pd.Series,
    model: str,
) -> dict[str, float]:
    """Train one model and report fail-class metrics on the test set."""
    if model == "logistic_regression":
        clf = LogisticRegression(max_iter=1000)
    elif model == "decision_tree":
        clf = DecisionTreeClassifier(max_depth=3, random_state=RANDOM_STATE)
    else:
        raise ValueError(f"unknown model {model!r}")
    clf.fit(x_train, y_train)
    pred = clf.predict(x_test)
    proba = clf.predict_proba(x_test)[:, 1]
    tn, fp, fn, tp = confusion_matrix(y_test, pred, labels=[0, 1]).ravel()
    return {
        "accuracy": float(accuracy_score(y_test, pred)),
        "precision_fail": float(precision_score(y_test, pred, zero_division=0)),
        "recall_fail": float(recall_score(y_test, pred, zero_division=0)),
        "f1_fail": float(f1_score(y_test, pred, zero_division=0)),
        "roc_auc": float(roc_auc_score(y_test, proba)),
        "tn": float(tn),
        "fp": float(fp),
        "fn": float(fn),
        "tp": float(tp),
        "n_test": float(len(y_test)),
        "n_fail_test": float(int(np.sum(y_test.to_numpy()))),
    }
