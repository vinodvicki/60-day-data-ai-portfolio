"""Day 25 classification tests: split, metrics, variants, no leakage,
determinism.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from src import classify

PROCESSED = Path(__file__).resolve().parents[1] / "data" / "processed"


@pytest.fixture(scope="module")
def students() -> pd.DataFrame:
    """Committed processed students (1,044 subject-records)."""
    return pd.read_csv(PROCESSED / "students.csv")


def test_split_is_stratified_80_20(students: pd.DataFrame) -> None:
    """80/20 stratified split: test n=209 with 46 fail (22.03% fail rate kept)."""
    x, y = classify.make_features(students, "G1+G2")
    _, _, _, y_test = classify.split_data(x, y)
    assert len(y_test) == 209
    assert int(y_test.sum()) == 46
    assert abs(float(y_test.mean()) - 0.2203) < 0.005


def test_make_features_rejects_g3_leakage(students: pd.DataFrame) -> None:
    """G3 must never be a feature — the variants list is the guard."""
    assert "G3" not in classify.ALL_FEATURES
    assert "G3" not in classify.G1_ONLY_FEATURES
    x, y = classify.make_features(students, "G1+G2")
    assert "G3" not in x.columns
    assert set(y.unique()) == {0, 1}
    with pytest.raises(ValueError, match="unknown variant"):
        classify.make_features(students, "G3-only")


def test_metrics_match_committed_csv(students: pd.DataFrame) -> None:
    """Re-trained metrics reproduce classifier_metrics.csv exactly."""
    committed = pd.read_csv(PROCESSED / "classifier_metrics.csv")
    for variant in ["G1+G2", "G1-only"]:
        x, y = classify.make_features(students, variant)
        x_train, x_test, y_train, y_test = classify.split_data(x, y)
        for model in ["logistic_regression", "decision_tree"]:
            res = classify.train_evaluate(x_train, y_train, x_test, y_test, model)
            row = committed[
                (committed["model"] == model) & (committed["variant"] == variant)
            ].iloc[0]
            assert abs(res["accuracy"] - float(row["accuracy"])) < 1e-6
            assert abs(res["roc_auc"] - float(row["roc_auc"])) < 1e-6
            assert abs(res["f1_fail"] - float(row["f1_fail"])) < 1e-6
            assert int(res["tp"]) == int(row["tp"])
            assert int(res["tn"]) == int(row["tn"])


def test_headline_metrics(students: pd.DataFrame) -> None:
    """Planner's reference values: LR acc 0.928 / AUC 0.972; DT acc 0.943."""
    x, y = classify.make_features(students, "G1+G2")
    x_train, x_test, y_train, y_test = classify.split_data(x, y)
    lr = classify.train_evaluate(
        x_train, y_train, x_test, y_test, "logistic_regression"
    )
    assert abs(lr["accuracy"] - 0.9282) < 0.001
    assert abs(lr["roc_auc"] - 0.9717) < 0.001
    assert abs(lr["recall_fail"] - 0.8261) < 0.001
    assert abs(lr["f1_fail"] - 0.8352) < 0.001
    dt = classify.train_evaluate(x_train, y_train, x_test, y_test, "decision_tree")
    assert abs(dt["accuracy"] - 0.9426) < 0.001
    assert abs(dt["roc_auc"] - 0.9697) < 0.001
    # Confusion counts sum to the test size.
    assert int(lr["tn"] + lr["fp"] + lr["fn"] + lr["tp"]) == 209
    assert int(dt["tn"] + dt["fp"] + dt["fn"] + dt["tp"]) == 209


def test_g1_only_is_weaker_than_g1_g2(students: pd.DataFrame) -> None:
    """Earlier signal is weaker: G1-only AUC < G1+G2 AUC for both models."""
    for model in ["logistic_regression", "decision_tree"]:
        aucs = {}
        for variant in ["G1+G2", "G1-only"]:
            x, y = classify.make_features(students, variant)
            x_train, x_test, y_train, y_test = classify.split_data(x, y)
            res = classify.train_evaluate(x_train, y_train, x_test, y_test, model)
            aucs[variant] = res["roc_auc"]
        assert aucs["G1-only"] < aucs["G1+G2"]
        assert aucs["G1-only"] > 0.85  # still informative, not noise


def test_train_evaluate_rejects_unknown_model(students: pd.DataFrame) -> None:
    """Only the two plan-specified models exist."""
    x, y = classify.make_features(students, "G1+G2")
    x_train, x_test, y_train, y_test = classify.split_data(x, y)
    with pytest.raises(ValueError, match="unknown model"):
        classify.train_evaluate(x_train, y_train, x_test, y_test, "random_forest")


def test_metrics_in_valid_ranges(students: pd.DataFrame) -> None:
    """Every reported metric lies in [0, 1]; fail recall is reported, not hidden."""
    committed = pd.read_csv(PROCESSED / "classifier_metrics.csv")
    for col in ["accuracy", "precision_fail", "recall_fail", "f1_fail", "roc_auc"]:
        assert ((committed[col] >= 0) & (committed[col] <= 1)).all()
    # Fail recall is the intervention-relevant metric: both G1+G2 models catch
    # over 80% of failing students.
    g1g2 = committed[committed["variant"] == "G1+G2"]
    assert (g1g2["recall_fail"] > 0.80).all()
