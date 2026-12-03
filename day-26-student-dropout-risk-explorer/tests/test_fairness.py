"""Day 26 fairness tests: every rate carries its n, no thin level is
reported, gaps are max − min, test-scope omissions are recorded, and
recall is computed on the dropout class only."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src import classify, fairness

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"


@pytest.fixture
def fairness_csv() -> pd.DataFrame:
    """The committed fairness table."""
    return pd.read_csv(PROCESSED / "fairness.csv")


def test_every_fairness_rate_carries_its_n(fairness_csv: pd.DataFrame) -> None:
    """No fairness row is missing its n, observed rate, or recall."""
    assert fairness_csv["n"].notna().all()
    assert (fairness_csv["n"] > 0).all()
    assert fairness_csv["observed_rate"].notna().all()
    assert fairness_csv["recall_dropout"].notna().all()
    assert fairness_csv["predicted_positive_rate"].notna().all()
    assert set(fairness_csv["scope"]) == {"full", "test"}


def test_no_thin_level_in_fairness_csv(fairness_csv: pd.DataFrame) -> None:
    """No level with n < 30 appears in fairness.csv, in either scope."""
    assert int(fairness_csv["n"].min()) >= 30


def test_gender_gaps_match_reference(fairness_csv: pd.DataFrame) -> None:
    """LR full, full scope: gender parity ≈ 0.199, opportunity ≈ 0.071."""
    rows = fairness_csv[
        (fairness_csv["model"] == "logistic_regression")
        & (fairness_csv["variant"] == "full")
        & (fairness_csv["scope"] == "full")
        & (fairness_csv["grouping"] == "gender")
    ]
    assert len(rows) == 2
    assert abs(float(rows.iloc[0]["demographic_parity_diff"]) - 0.199) < 0.01
    assert abs(float(rows.iloc[0]["equal_opportunity_diff"]) - 0.071) < 0.01


def test_age_gaps_match_reference(fairness_csv: pd.DataFrame) -> None:
    """LR full, full scope: age parity ≈ 0.388, opportunity ≈ 0.271."""
    rows = fairness_csv[
        (fairness_csv["model"] == "logistic_regression")
        & (fairness_csv["variant"] == "full")
        & (fairness_csv["scope"] == "full")
        & (fairness_csv["grouping"] == "age_band")
    ]
    assert len(rows) == 4
    assert abs(float(rows.iloc[0]["demographic_parity_diff"]) - 0.388) < 0.01
    assert abs(float(rows.iloc[0]["equal_opportunity_diff"]) - 0.271) < 0.01


def test_test_scope_omissions_are_recorded(fairness_csv: pd.DataFrame) -> None:
    """International-yes (n=26 in test) and special-needs-yes (n=10 in
    test) are absent from test scope — omitted, not silently dropped —
    while present in full scope."""
    test = fairness_csv[fairness_csv["scope"] == "test"]
    assert not ((test["grouping"] == "international") & (test["level"] == "yes")).any()
    assert not ((test["grouping"] == "special_needs") & (test["level"] == "yes")).any()
    full = fairness_csv[fairness_csv["scope"] == "full"]
    assert ((full["grouping"] == "international") & (full["level"] == "yes")).any()
    assert ((full["grouping"] == "special_needs") & (full["level"] == "yes")).any()


def test_gap_metrics_are_max_minus_min() -> None:
    """gap_metrics returns max − min across the levels of one grouping."""
    table = pd.DataFrame(
        {
            "predicted_positive_rate": [0.10, 0.30, 0.25],
            "recall_dropout": [0.50, 0.80, 0.60],
        }
    )
    gaps = fairness.gap_metrics(table)
    assert abs(gaps["demographic_parity_diff"] - 0.20) < 1e-9
    assert abs(gaps["equal_opportunity_diff"] - 0.30) < 1e-9
    with pytest.raises(ValueError):
        fairness.gap_metrics(table.iloc[0:0])


def test_recall_is_dropout_class_only() -> None:
    """Spot-check: the fairness.csv recall for gender/female equals a
    fresh recomputation on the dropout class only."""
    students = pd.read_csv(PROCESSED / "students.csv")
    pipe = classify.fit_primary(students)
    x, y = classify.make_features(students, "full")
    pred, proba = classify.predict_pipeline(pipe, x)
    table = fairness.fairness_table(
        students, y.to_numpy(), pred, proba, "gender", "full"
    )
    female = table[table["level"] == "female"].iloc[0]
    mask = (students["Gender"] == 0) & (students["dropout"] == 1)
    expected = float((pred[mask.to_numpy()] == 1).mean())
    assert abs(float(female["recall_dropout"]) - expected) < 1e-9
    committed = pd.read_csv(PROCESSED / "fairness.csv")
    row = committed[
        (committed["model"] == "logistic_regression")
        & (committed["variant"] == "full")
        & (committed["scope"] == "full")
        & (committed["grouping"] == "gender")
        & (committed["level"] == "female")
    ].iloc[0]
    assert abs(float(row["recall_dropout"]) - expected) < 1e-6


def test_fairness_table_enforces_thin_cell_rule(
    tiny_students: pd.DataFrame,
) -> None:
    """fairness_table omits levels with n < 30 and rejects bad input."""
    rng = np.random.default_rng(7)
    n = len(tiny_students)
    y_true = tiny_students["dropout"].to_numpy()
    y_pred = rng.integers(0, 2, n)
    proba = rng.random(n)
    table = fairness.fairness_table(
        tiny_students, y_true, y_pred, proba, "gender", "test"
    )
    assert (table["n"] >= 30).all()
    with pytest.raises(ValueError):
        fairness.fairness_table(
            tiny_students.iloc[0:0],
            y_true[:0],
            y_pred[:0],
            proba[:0],
            "gender",
            "test",
        )
    with pytest.raises(ValueError):
        fairness.fairness_table(
            tiny_students, y_true, y_pred, proba, "not_a_grouping", "test"
        )
    with pytest.raises(ValueError):
        fairness.fairness_table(
            tiny_students, y_true[:-1], y_pred, proba, "gender", "test"
        )
