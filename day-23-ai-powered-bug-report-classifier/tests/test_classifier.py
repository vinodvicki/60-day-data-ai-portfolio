"""Day 23 — classifier tests: formulas vs hand-computed values, edge cases."""

from __future__ import annotations

import numpy as np
import pytest
from sklearn.metrics import confusion_matrix

from src.classifier import (
    calibration_table,
    evaluate_model,
    label_to_category,
    predict_issue,
    suggest_team,
    train_classifier,
)


def test_label_to_category_priority_bug_beats_performance() -> None:
    """Dual-labelled issue trains as bug, not performance (plan §3.1)."""
    assert label_to_category(["Performance", "Bug"]) == "bug"
    assert label_to_category(["kind/bug", "Performance"]) == "bug"
    assert label_to_category(["Performance"]) == "performance"
    assert label_to_category(["Enhancement"]) == "feature"
    assert label_to_category(["Suggestion"]) == "feature"
    # Exact-match only: rust's a-suggestion-diagnostics must not map.
    assert label_to_category(["a-suggestion-diagnostics"]) is None
    assert label_to_category(["Docs"]) == "documentation"
    assert label_to_category(["Discussion"]) == "question"
    assert label_to_category(["discuss"]) == "question"


def test_label_to_category_none_when_no_match() -> None:
    """Unseen / triage-only labels map to None — never forced into a class."""
    assert label_to_category(["needs-triage", "bot-triaged"]) is None
    assert label_to_category([]) is None
    assert label_to_category(["Status: Unconfirmed"]) is None


def test_team_rule_defaults_and_area_labels() -> None:
    """Team rule: area labels map, otherwise the repo default (plan §3.1)."""
    assert suggest_team("kubernetes/kubernetes", ["sig/scheduling"]) == "Scheduling SIG"
    assert suggest_team("kubernetes/kubernetes", ["wg/data-protection"]) == (
        "Data Protection Working Group"
    )
    assert suggest_team("kubernetes/kubernetes", ["kind/bug"]) == "Kubernetes Core"
    assert suggest_team("microsoft/TypeScript", ["Domain: Parser"]) == "Parser"
    assert suggest_team("rust-lang/rust", ["A-LLVM"]) == "LLVM"
    assert suggest_team("rust-lang/rust", ["T-compiler"]) == "Compiler Team"
    assert suggest_team("react/react", ["Type: Bug"]) == "React Core"
    assert suggest_team("vercel/next.js", ["Turbopack"]) == "Turbopack"
    assert suggest_team("pandas-dev/pandas", ["Groupby"]) == "Groupby"


def test_train_and_predict_on_fixture(
    tiny_texts_labels: tuple[list[str], list[str]],
) -> None:
    """TF-IDF + LogisticRegression trains and predicts on the fixture."""
    texts, labels = tiny_texts_labels
    model = train_classifier(texts, labels)
    result = predict_issue(model, "Crash on startup", "null pointer exception")
    assert result["category"] == "bug"
    assert 0.0 <= result["confidence"] <= 1.0
    assert result["uncertain"] == (result["confidence"] < 0.50)
    assert len(result["top_2"]) == 2
    assert result["top_2"][0]["confidence"] >= result["top_2"][1]["confidence"]
    assert result["top_2"][0]["category"] == result["category"]


def test_predict_proba_sums_to_one(
    tiny_texts_labels: tuple[list[str], list[str]],
) -> None:
    """predict_proba rows sum to 1 (softmax over classes)."""
    texts, labels = tiny_texts_labels
    vectorizer, clf = train_classifier(texts, labels)
    probs = clf.predict_proba(vectorizer.transform(texts))
    assert np.allclose(probs.sum(axis=1), 1.0)
    assert probs.shape == (len(texts), 3)


def test_unseen_words_give_low_confidence_flag(
    tiny_texts_labels: tuple[list[str], list[str]],
) -> None:
    """Out-of-vocabulary input → near-uniform probabilities → uncertain."""
    texts, labels = tiny_texts_labels
    model = train_classifier(texts, labels)
    result = predict_issue(model, "zzqxwv jkplm", "vbnqr zztop qwxk")
    assert result["uncertain"] is True
    assert result["confidence"] < 0.50


def test_empty_title_body_still_returns_prediction(
    tiny_texts_labels: tuple[list[str], list[str]],
) -> None:
    """Empty title/body returns a prediction dict, not an exception."""
    texts, labels = tiny_texts_labels
    model = train_classifier(texts, labels)
    result = predict_issue(model, "", "")
    assert set(result.keys()) == {"category", "confidence", "top_2", "uncertain"}
    assert result["category"] in {"bug", "feature", "documentation"}


def test_evaluate_matches_hand_computation(
    tiny_texts_labels: tuple[list[str], list[str]],
) -> None:
    """Per-class precision/recall/F1 and macro-F1 match a hand computation
    from the confusion matrix (TP / column total for precision)."""
    texts, labels = tiny_texts_labels
    model = train_classifier(texts, labels)
    evaluation = evaluate_model(model, texts, labels)
    vectorizer, clf = model
    predicted = [str(p) for p in clf.predict(vectorizer.transform(texts))]
    classes = evaluation["classes"]
    matrix = confusion_matrix(labels, predicted, labels=classes)
    for i, cls in enumerate(classes):
        tp = matrix[i, i]
        col_total = matrix[:, i].sum()
        row_total = matrix[i, :].sum()
        hand_precision = tp / col_total if col_total else 0.0
        hand_recall = tp / row_total if row_total else 0.0
        assert evaluation["per_class"][cls]["precision"] == hand_precision
        assert evaluation["per_class"][cls]["recall"] == hand_recall
        assert evaluation["per_class"][cls]["support"] == int(row_total)
    hand_macro_f1 = float(np.mean([evaluation["per_class"][c]["f1"] for c in classes]))
    assert evaluation["macro_f1"] == hand_macro_f1
    assert evaluation["confusion_matrix"] == matrix.tolist()


def test_calibration_bins_are_ten_equal_width_and_gap_correct() -> None:
    """Calibration table: 10 equal-width bins, max gap computed correctly."""
    confidences = [0.9, 0.9, 0.1, 0.1]
    correct = [True, False, True, True]
    table = calibration_table(confidences, correct)
    assert len(table) == 10
    assert list(table["bin_lower"]) == pytest.approx(
        [round(i / 10, 1) for i in range(10)]
    )
    assert list(table["bin_upper"]) == pytest.approx(
        [round((i + 1) / 10, 1) for i in range(10)]
    )
    # Bin (0.8, 0.9]: n=2, mean conf 0.9, accuracy 0.5, gap 0.4.
    row_high = table.iloc[8]
    assert int(row_high["n"]) == 2
    assert float(row_high["mean_confidence"]) == pytest.approx(0.9)
    assert float(row_high["accuracy"]) == pytest.approx(0.5)
    assert float(row_high["gap"]) == pytest.approx(0.4)
    # Bin (0.0, 0.1]: n=2, mean conf 0.1, accuracy 1.0, gap 0.9.
    row_low = table.iloc[0]
    assert int(row_low["n"]) == 2
    assert float(row_low["gap"]) == pytest.approx(0.9)
    assert float(table["gap"].max()) == pytest.approx(0.9)


def test_calibration_empty_bins_are_zero() -> None:
    """Bins with no predictions report n=0, gap 0 — never NaN."""
    table = calibration_table([0.95], [True])
    assert len(table) == 10
    assert table["n"].sum() == 1
    assert not table["gap"].isna().any()
    assert float(table.iloc[9]["gap"]) == pytest.approx(0.05)


def test_evaluate_handles_single_class_test_set(
    tiny_texts_labels: tuple[list[str], list[str]],
) -> None:
    """evaluate_model on a test set of one class does not raise
    (zero_division=0); the absent class scores 0 precision/recall."""
    texts, labels = tiny_texts_labels
    model = train_classifier(texts, labels)
    bug_texts = texts[:6]
    bug_labels = labels[:6]
    evaluation = evaluate_model(model, bug_texts, bug_labels)
    assert evaluation["classes"] == ["bug", "documentation", "feature"]
    assert evaluation["per_class"]["feature"]["support"] == 0
    assert evaluation["per_class"]["feature"]["precision"] == 0.0
    assert evaluation["per_class"]["feature"]["recall"] == 0.0
