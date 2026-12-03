"""Day 26 classification tests: stratified split, both models, both
variants, no leakage, deterministic re-training, the 1,221 flag, and
the three-class confusion matrix."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src import classify

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"


@pytest.fixture
def students() -> pd.DataFrame:
    """The committed processed students frame."""
    return pd.read_csv(PROCESSED / "students.csv")


def test_split_is_stratified_80_20(students: pd.DataFrame) -> None:
    """Stratified 80/20 split: test n=885 with 284 dropouts."""
    x, y = classify.make_features(students, "full")
    x_train, x_test, y_train, y_test = classify.split_data(x, y)
    assert len(x_test) == 885
    assert int(y_test.sum()) == 284
    assert len(x_train) == 3539
    assert int(y_train.sum()) == 1137


def test_both_models_train_and_metrics_in_range(students: pd.DataFrame) -> None:
    """Both models train on both variants; every metric lies in [0, 1]."""
    for variant in ["enrolment-only", "full"]:
        x, y = classify.make_features(students, variant)
        x_train, x_test, y_train, y_test = classify.split_data(x, y)
        for model in classify.MODELS:
            res = classify.train_evaluate(x_train, y_train, x_test, y_test, model)
            for key in [
                "accuracy",
                "precision_dropout",
                "recall_dropout",
                "f1_dropout",
                "roc_auc",
            ]:
                assert 0.0 <= res[key] <= 1.0, (model, variant, key)
            assert int(res["tn"] + res["fp"] + res["fn"] + res["tp"]) == 885


def test_lr_full_metrics_match_reference(students: pd.DataFrame) -> None:
    """LR full matches the planner's reference values within 0.01."""
    x, y = classify.make_features(students, "full")
    x_train, x_test, y_train, y_test = classify.split_data(x, y)
    res = classify.train_evaluate(
        x_train, y_train, x_test, y_test, "logistic_regression"
    )
    assert abs(res["accuracy"] - 0.893) < 0.01
    assert abs(res["precision_dropout"] - 0.883) < 0.01
    assert abs(res["recall_dropout"] - 0.768) < 0.01
    assert abs(res["f1_dropout"] - 0.821) < 0.01
    assert abs(res["roc_auc"] - 0.929) < 0.01
    assert (int(res["tn"]), int(res["fp"]), int(res["fn"]), int(res["tp"])) == (
        572,
        29,
        66,
        218,
    )


def test_full_variant_beats_enrolment_only_on_auc(students: pd.DataFrame) -> None:
    """Semester data adds signal: full-variant AUC exceeds the
    enrolment-only AUC for both models."""
    aucs: dict[str, dict[str, float]] = {}
    for variant in ["enrolment-only", "full"]:
        x, y = classify.make_features(students, variant)
        x_train, x_test, y_train, y_test = classify.split_data(x, y)
        for model in classify.MODELS:
            res = classify.train_evaluate(x_train, y_train, x_test, y_test, model)
            aucs.setdefault(model, {})[variant] = res["roc_auc"]
    for model in classify.MODELS:
        assert aucs[model]["full"] > aucs[model]["enrolment-only"]


def test_no_target_or_macro_leakage(students: pd.DataFrame) -> None:
    """Feature lists exclude Target and the three macro variables."""
    for variant in ["enrolment-only", "full"]:
        cols = classify.VARIANTS[variant]
        assert "Target" not in cols
        assert not any(col in classify.MACRO_FEATURES for col in cols)
        x, _ = classify.make_features(students, variant)
        assert "Target" not in x.columns
        assert not any(col in classify.MACRO_FEATURES for col in x.columns)
    assert len(classify.VARIANTS["enrolment-only"]) == 21
    assert len(classify.VARIANTS["full"]) == 33
    with pytest.raises(ValueError):
        classify.make_features(students, "bogus-variant")
    x, y = classify.make_features(students, "full")
    x_train, x_test, y_train, y_test = classify.split_data(x, y)
    with pytest.raises(ValueError):
        classify.train_evaluate(x_train, y_train, x_test, y_test, "bogus-model")


def test_deterministic_retrain(students: pd.DataFrame) -> None:
    """Training twice gives identical metrics (no hidden randomness)."""
    x, y = classify.make_features(students, "full")
    x_train, x_test, y_train, y_test = classify.split_data(x, y)
    first = classify.train_evaluate(
        x_train, y_train, x_test, y_test, "logistic_regression"
    )
    second = classify.train_evaluate(
        x_train, y_train, x_test, y_test, "logistic_regression"
    )
    assert first == second


def test_primary_model_flags_1221(students: pd.DataFrame) -> None:
    """The shipped indicator (LR full re-trained on all data) flags
    1,221 students as high-risk (predicted probability > 0.50)."""
    pipe = classify.fit_primary(students)
    x, _ = classify.make_features(students, "full")
    _, proba = classify.predict_pipeline(pipe, x)
    assert int((proba > 0.50).sum()) == 1221


def test_three_class_confusion_matches_reference(students: pd.DataFrame) -> None:
    """Three-class confusion (LR full) matches the planner's reference
    exactly — Enrolled is the hardest class to separate."""
    x, _ = classify.make_features(students, "full")
    cm = classify.three_class_confusion(x, students["Target"])
    expected = np.array([[214, 31, 39], [43, 61, 55], [17, 20, 405]])
    assert np.array_equal(cm, expected)
    assert int(cm.sum()) == 885


def test_classifier_metrics_csv_matches_recomputation(
    students: pd.DataFrame,
) -> None:
    """classifier_metrics.csv matches a fresh recomputation exactly."""
    metrics = pd.read_csv(PROCESSED / "classifier_metrics.csv")
    assert len(metrics) == 4
    assert set(metrics["model"]) == {"logistic_regression", "decision_tree"}
    assert set(metrics["variant"]) == {"enrolment-only", "full"}
    for _, row in metrics.iterrows():
        x, y = classify.make_features(students, str(row["variant"]))
        x_train, x_test, y_train, y_test = classify.split_data(x, y)
        res = classify.train_evaluate(
            x_train, y_train, x_test, y_test, str(row["model"])
        )
        assert abs(float(row["roc_auc"]) - res["roc_auc"]) < 1e-6
        assert int(row["tp"]) == int(res["tp"])
