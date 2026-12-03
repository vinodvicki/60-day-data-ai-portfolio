"""Day 26 — Student Dropout Risk Explorer: dropout classification.

Exactly two models (plan §3.1): logistic regression and a decision
tree (max_depth=3, for interpretability). The target is dropout
(1 = Target == "Dropout"). The three macro variables (Unemployment
rate, Inflation rate, GDP) are excluded from both variants, and
``Target`` itself is never a feature. Models are trained in-memory
only; no model file is committed.
"""

from __future__ import annotations

from typing import cast

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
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
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier

# The 9 nominal categoricals, one-hot encoded (plan §3.1).
CATEGORICAL_FEATURES: list[str] = [
    "marital_pooled",
    "Application mode",
    "Course",
    "Previous qualification",
    "nationality_pooled",
    "Mother's qualification",
    "Father's qualification",
    "Mother's occupation",
    "Father's occupation",
]

# Enrolment-only (21 features): everything knowable at enrolment.
ENROLMENT_FEATURES: list[str] = [
    "marital_pooled",
    "Application mode",
    "Application order",
    "Course",
    "Daytime/evening attendance",
    "Previous qualification",
    "Previous qualification (grade)",
    "nationality_pooled",
    "Mother's qualification",
    "Father's qualification",
    "Mother's occupation",
    "Father's occupation",
    "Admission grade",
    "Displaced",
    "Educational special needs",
    "Debtor",
    "Tuition fees up to date",
    "Gender",
    "Scholarship holder",
    "Age at enrollment",
    "International",
]

# Semester features (12): 1st/2nd-semester performance.
SEMESTER_FEATURES: list[str] = [
    "Curricular units 1st sem (credited)",
    "Curricular units 1st sem (enrolled)",
    "Curricular units 1st sem (evaluations)",
    "Curricular units 1st sem (approved)",
    "Curricular units 1st sem (grade)",
    "Curricular units 1st sem (without evaluations)",
    "Curricular units 2nd sem (credited)",
    "Curricular units 2nd sem (enrolled)",
    "Curricular units 2nd sem (evaluations)",
    "Curricular units 2nd sem (approved)",
    "Curricular units 2nd sem (grade)",
    "Curricular units 2nd sem (without evaluations)",
]

# Full variant (33 features): enrolment-only + semester performance.
FULL_FEATURES: list[str] = ENROLMENT_FEATURES + SEMESTER_FEATURES

VARIANTS: dict[str, list[str]] = {
    "enrolment-only": ENROLMENT_FEATURES,
    "full": FULL_FEATURES,
}

# Excluded from both variants: cohort-level macro context, never
# per-student measurements (plan §3.1).
MACRO_FEATURES: list[str] = ["Unemployment rate", "Inflation rate", "GDP"]

RANDOM_STATE = 42
TEST_SIZE = 0.2
MODELS: list[str] = ["logistic_regression", "decision_tree"]


def make_features(df: pd.DataFrame, variant: str) -> tuple[pd.DataFrame, pd.Series]:
    """Feature matrix + dropout target for one variant.

    Categorical columns are cast to str (so the preprocessor treats
    them as nominal); numeric columns are cast to float. Columns are
    returned categorical-first so ``make_preprocessor`` can address
    them by position. The index is preserved, so a train/test split
    can be traced back to the source rows. Raises ValueError on an
    unknown variant or on a Target / macro-variable leak.
    """
    if variant not in VARIANTS:
        raise ValueError(f"unknown variant {variant!r}; expected {sorted(VARIANTS)}")
    cols = VARIANTS[variant]
    if "Target" in cols:
        raise ValueError("Target must never be a feature")
    if any(col in MACRO_FEATURES for col in cols):
        raise ValueError("macro variables must never be features")
    frame = df.copy()
    for col in CATEGORICAL_FEATURES:
        frame[col] = frame[col].astype(str)
    # Categorical columns first, numerics after: make_preprocessor
    # addresses them by position, so the matrix is reordered here.
    ordered = [c for c in cols if c in CATEGORICAL_FEATURES] + [
        c for c in cols if c not in CATEGORICAL_FEATURES
    ]
    x = frame[ordered].copy()
    for col in ordered:
        if col not in CATEGORICAL_FEATURES:
            x[col] = x[col].astype(float)
    y = (frame["Target"] == "Dropout").astype(int)
    return x, y


def make_preprocessor(n_categorical: int, n_numeric: int) -> ColumnTransformer:
    """One-hot encode the categorical columns, standardise numerics.

    Expects the feature matrix ordered categorical-first, numeric
    after (the order ``make_features`` produces): the first
    ``n_categorical`` columns are one-hot encoded, the rest are
    standardised. Used by ``fit_pipeline``; kept separate so tests
    can build the transformer directly.
    """
    return ColumnTransformer(
        [
            (
                "cat",
                OneHotEncoder(handle_unknown="ignore"),
                list(range(n_categorical)),
            ),
            (
                "num",
                StandardScaler(),
                list(range(n_categorical, n_categorical + n_numeric)),
            ),
        ]
    )


def _categorical_count(x: pd.DataFrame) -> int:
    """Number of leading categorical (string) columns in the matrix.

    pandas 3 casts ``astype(str)`` to the ``str`` dtype, not
    ``object``, so the check must accept any string dtype.
    """
    count = 0
    for col in x.columns:
        if pd.api.types.is_string_dtype(x[col]):
            count += 1
        else:
            break
    return count


def fit_pipeline(x_train: pd.DataFrame, y_train: pd.Series, model: str) -> Pipeline:
    """Fit one model pipeline (preprocessor + classifier) on train data."""
    if model == "logistic_regression":
        clf: object = LogisticRegression(max_iter=1000)
    elif model == "decision_tree":
        clf = DecisionTreeClassifier(max_depth=3, random_state=RANDOM_STATE)
    else:
        raise ValueError(f"unknown model {model!r}")
    n_cat = _categorical_count(x_train)
    preprocessor = make_preprocessor(n_cat, x_train.shape[1] - n_cat)
    pipe = Pipeline([("preprocessor", preprocessor), ("classifier", clf)])
    pipe.fit(x_train, y_train)
    return pipe


def predict_pipeline(pipe: Pipeline, x: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    """Predicted labels and dropout-class probabilities for a matrix."""
    pred = np.asarray(pipe.predict(x))
    proba = np.asarray(pipe.predict_proba(x)[:, 1])
    return pred, proba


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
    """Train one model and report dropout-class metrics on the test set."""
    pipe = fit_pipeline(x_train, y_train, model)
    pred, proba = predict_pipeline(pipe, x_test)
    tn, fp, fn, tp = confusion_matrix(y_test, pred, labels=[0, 1]).ravel()
    return {
        "accuracy": float(accuracy_score(y_test, pred)),
        "precision_dropout": float(precision_score(y_test, pred, zero_division=0)),
        "recall_dropout": float(recall_score(y_test, pred, zero_division=0)),
        "f1_dropout": float(f1_score(y_test, pred, zero_division=0)),
        "roc_auc": float(roc_auc_score(y_test, proba)),
        "tn": float(tn),
        "fp": float(fp),
        "fn": float(fn),
        "tp": float(tp),
        "n_test": float(len(y_test)),
        "n_dropout_test": float(int(np.sum(y_test.to_numpy()))),
    }


def three_class_confusion(
    x: pd.DataFrame,
    y_three_class: pd.Series,
) -> np.ndarray:
    """Three-class confusion matrix for logistic regression (full variant).

    Rows are the true Target (Dropout / Enrolled / Graduate), columns
    the predicted Target. The split is stratified on the three-class
    Target itself (same 80/20, random_state=42), so the test set holds
    284 Dropout / 159 Enrolled / 442 Graduate — the censored
    ``Enrolled`` class is never silently folded into "success".
    Trained with the same preprocessor and seed as the binary models.
    """
    x_train, x_test, y_train, y_test = split_data(x, y_three_class)
    pipe = fit_pipeline(x_train, y_train, "logistic_regression")
    pred = np.asarray(pipe.predict(x_test))
    labels = ["Dropout", "Enrolled", "Graduate"]
    return np.asarray(confusion_matrix(y_test, pred, labels=labels), dtype=int)


def fit_primary(df: pd.DataFrame) -> Pipeline:
    """The shipped indicator: logistic regression, full variant,
    fitted on all 4,424 students (plan §3.1)."""
    x, y = make_features(df, "full")
    return fit_pipeline(x, y, "logistic_regression")
