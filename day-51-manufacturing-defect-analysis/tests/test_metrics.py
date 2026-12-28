"""Hand-computed metric and effect-size checks."""

from __future__ import annotations

import numpy as np
import pytest

from src.metrics import (
    bh_fdr,
    bootstrap_macro_f1_ci,
    confusion_long,
    cramers_v,
    kruskal_epsilon_squared,
    macro_f1,
    macro_pr_auc,
    per_class_table,
    standardised_residuals,
)

CLASSES = ["A", "B", "C"]


def test_macro_f1_hand_computed() -> None:
    y_true = np.array(["A", "A", "B", "B", "C", "C"])
    y_pred = np.array(["A", "B", "B", "B", "C", "A"])
    # A: P=1/2 R=1/2 F1=1/2; B: P=2/3 R=1 F1=4/5; C: P=1 R=1/2 F1=2/3
    expected = (0.5 + 0.8 + 2 / 3) / 3
    assert macro_f1(y_true, y_pred) == pytest.approx(expected)


def test_per_class_and_confusion() -> None:
    y_true = np.array(["A", "A", "B", "C"])
    y_pred = np.array(["A", "B", "B", "C"])
    proba = np.array(
        [[0.9, 0.1, 0.0], [0.4, 0.6, 0.0], [0.1, 0.8, 0.1], [0.0, 0.1, 0.9]]
    )
    table = per_class_table(y_true, y_pred, proba, CLASSES).set_index("fault_type")
    assert table.loc["A", "precision"] == pytest.approx(1.0)
    assert table.loc["A", "recall"] == pytest.approx(0.5)
    assert table.loc["B", "support"] == 1
    assert table.loc["C", "prevalence"] == pytest.approx(0.25)
    assert macro_pr_auc(y_true, proba, CLASSES) == pytest.approx(
        float(table["pr_auc"].mean())
    )
    long = confusion_long(y_true, y_pred, CLASSES)
    cell = long[(long["true_label"] == "A") & (long["predicted_label"] == "B")]
    assert int(cell["count"].iloc[0]) == 1
    assert float(cell["row_share"].iloc[0]) == pytest.approx(0.5)


def test_bootstrap_deterministic() -> None:
    y_true = np.array(["A", "B"] * 25)
    y_pred = np.array(["A", "B"] * 24 + ["B", "A"])
    first = bootstrap_macro_f1_ci(y_true, y_pred, n_resamples=200)
    second = bootstrap_macro_f1_ci(y_true, y_pred, n_resamples=200)
    assert first == second
    assert first[0] <= macro_f1(y_true, y_pred) <= first[1] + 0.05


def test_cramers_v_perfect_and_independent() -> None:
    _, _, v_perfect = cramers_v(np.array([[10, 0], [0, 10]]))
    assert v_perfect == pytest.approx(1.0)
    _, p_indep, v_indep = cramers_v(np.array([[10, 10], [10, 10]]))
    assert v_indep == pytest.approx(0.0)
    assert p_indep == pytest.approx(1.0)
    residuals = standardised_residuals(np.array([[10, 0], [0, 10]]))
    assert residuals[0, 0] > 0 > residuals[0, 1]


def test_kruskal_epsilon_squared() -> None:
    separated = [np.arange(10.0), np.arange(10.0) + 100]
    _, p_value, epsilon2 = kruskal_epsilon_squared(separated)
    assert p_value < 0.001
    assert epsilon2 > 0.7  # (H-1)/(n-2) for n=20, k=2
    identical = [np.arange(10.0), np.arange(10.0)]
    _, _, epsilon2_same = kruskal_epsilon_squared(identical)
    assert epsilon2_same == pytest.approx(0.0)


def test_bh_fdr_hand_computed() -> None:
    # m=3: ranked p .01,.03,.04 -> adj .03,.045,.04 -> monotone .03,.04,.04
    assert bh_fdr([0.01, 0.04, 0.03]) == pytest.approx([0.03, 0.04, 0.04])
    assert bh_fdr([]) == []
    assert bh_fdr([0.5]) == pytest.approx([0.5])
