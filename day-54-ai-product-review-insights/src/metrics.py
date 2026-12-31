"""Validation metrics for the lexicon scorer (plan §4.2).

Pure functions on label sequences. Neutral predictions count as
incorrect in headline accuracy and as a false negative (never a false
positive) for the true class; coverage and covered accuracy are always
reported beside accuracy, together with majority-class baselines.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

CLASSES = ("negative", "positive")
PREDICTED_LABELS = ("negative", "neutral", "positive")


@dataclass(frozen=True)
class ClassMetrics:
    """Per-class precision/recall/F1 with support."""

    precision: float
    recall: float
    f1: float
    support: int


def _check_same_length(true: Sequence[str], predicted: Sequence[str]) -> None:
    if len(true) != len(predicted):
        raise ValueError("true and predicted must have the same length")
    if len(true) == 0:
        raise ValueError("cannot score an empty label sequence")


def accuracy(true: Sequence[str], predicted: Sequence[str]) -> float:
    """Share of exact matches; neutral predictions are incorrect."""
    _check_same_length(true, predicted)
    correct = sum(1 for t, p in zip(true, predicted, strict=True) if t == p)
    return correct / len(true)


def coverage(predicted: Sequence[str]) -> float:
    """Share of non-neutral predictions."""
    if len(predicted) == 0:
        raise ValueError("cannot score an empty label sequence")
    covered = sum(1 for p in predicted if p != "neutral")
    return covered / len(predicted)


def accuracy_covered(true: Sequence[str], predicted: Sequence[str]) -> float:
    """Accuracy among non-neutral predictions only (0.0 if none covered)."""
    _check_same_length(true, predicted)
    pairs = [(t, p) for t, p in zip(true, predicted, strict=True) if p != "neutral"]
    if not pairs:
        return 0.0
    return sum(1 for t, p in pairs if t == p) / len(pairs)


def baseline_accuracy(true: Sequence[str], constant_label: str) -> float:
    """Accuracy of always predicting ``constant_label`` (majority baseline)."""
    if len(true) == 0:
        raise ValueError("cannot score an empty label sequence")
    return sum(1 for t in true if t == constant_label) / len(true)


def confusion_counts(
    true: Sequence[str], predicted: Sequence[str]
) -> dict[tuple[str, str], int]:
    """Full 2x3 confusion counts keyed by (true_label, predicted_label)."""
    _check_same_length(true, predicted)
    counts: dict[tuple[str, str], int] = {
        (t, p): 0 for t in CLASSES for p in PREDICTED_LABELS
    }
    for t, p in zip(true, predicted, strict=True):
        if (t, p) not in counts:
            raise ValueError(f"unexpected label pair: true={t!r} predicted={p!r}")
        counts[(t, p)] += 1
    return counts


def per_class_metrics(
    true: Sequence[str], predicted: Sequence[str]
) -> dict[str, ClassMetrics]:
    """Precision/recall/F1 per class; neutral = FN for the true class."""
    counts = confusion_counts(true, predicted)
    result: dict[str, ClassMetrics] = {}
    for cls in CLASSES:
        tp = counts[(cls, cls)]
        fp = sum(counts[(other, cls)] for other in CLASSES if other != cls)
        support = sum(counts[(cls, p)] for p in PREDICTED_LABELS)
        fn = support - tp
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = (
            2 * precision * recall / (precision + recall)
            if (precision + recall) > 0
            else 0.0
        )
        result[cls] = ClassMetrics(
            precision=precision, recall=recall, f1=f1, support=support
        )
    return result


def macro_f1(true: Sequence[str], predicted: Sequence[str]) -> float:
    """Mean of the two class F1 scores."""
    per_class = per_class_metrics(true, predicted)
    return sum(per_class[cls].f1 for cls in CLASSES) / len(CLASSES)


def balanced_accuracy(true: Sequence[str], predicted: Sequence[str]) -> float:
    """Mean of the two class recalls."""
    per_class = per_class_metrics(true, predicted)
    return sum(per_class[cls].recall for cls in CLASSES) / len(CLASSES)
