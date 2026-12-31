"""Hand-computed validation metrics incl. neutral handling (plan §4.2)."""

from __future__ import annotations

import pytest

from src import metrics

TRUE = ["positive", "positive", "positive", "negative", "negative"]
PREDICTED = ["positive", "neutral", "negative", "negative", "positive"]


def test_accuracy_coverage_and_baselines() -> None:
    # 2 correct of 5; neutral counts as incorrect.
    assert metrics.accuracy(TRUE, PREDICTED) == pytest.approx(0.4)
    assert metrics.coverage(PREDICTED) == pytest.approx(0.8)
    assert metrics.accuracy_covered(TRUE, PREDICTED) == pytest.approx(0.5)
    assert metrics.baseline_accuracy(TRUE, "positive") == pytest.approx(0.6)
    assert metrics.baseline_accuracy(TRUE, "negative") == pytest.approx(0.4)


def test_confusion_counts_full_2x3() -> None:
    counts = metrics.confusion_counts(TRUE, PREDICTED)
    assert counts[("positive", "positive")] == 1
    assert counts[("positive", "neutral")] == 1
    assert counts[("positive", "negative")] == 1
    assert counts[("negative", "negative")] == 1
    assert counts[("negative", "positive")] == 1
    assert counts[("negative", "neutral")] == 0


def test_per_class_neutral_is_fn_not_fp() -> None:
    per_class = metrics.per_class_metrics(TRUE, PREDICTED)
    positive = per_class["positive"]
    # TP=1, FP=1 (negative predicted positive), FN=2 (neutral + negative).
    assert positive.precision == pytest.approx(0.5)
    assert positive.recall == pytest.approx(1 / 3)
    assert positive.support == 3
    negative = per_class["negative"]
    assert negative.precision == pytest.approx(0.5)
    assert negative.recall == pytest.approx(0.5)
    assert metrics.balanced_accuracy(TRUE, PREDICTED) == pytest.approx(
        (1 / 3 + 0.5) / 2
    )
    expected_f1_pos = 2 * 0.5 * (1 / 3) / (0.5 + 1 / 3)
    assert metrics.macro_f1(TRUE, PREDICTED) == pytest.approx(
        (expected_f1_pos + 0.5) / 2
    )


def test_empty_class_edge() -> None:
    true = ["positive", "positive"]
    predicted = ["neutral", "neutral"]
    per_class = metrics.per_class_metrics(true, predicted)
    assert per_class["negative"].support == 0
    assert per_class["negative"].precision == 0.0
    assert per_class["positive"].recall == 0.0
    assert metrics.accuracy_covered(true, predicted) == 0.0


def test_length_mismatch_raises() -> None:
    with pytest.raises(ValueError):
        metrics.accuracy(["positive"], ["positive", "negative"])
    with pytest.raises(ValueError):
        metrics.confusion_counts(["mixed"], ["positive"])
