"""Day 23 — issue-category classifier (pure functions, no I/O).

Implements the plan.md §3.1 definitions exactly: the label→category
mapping (priority bug > performance > feature > documentation >
question), the rule-based owning-team suggestion (a transparent label
rule, never a model output), TF-IDF + LogisticRegression training,
prediction with confidence / top-2 / uncertainty flag, evaluation, and
the 10-bin calibration table.

Reused by the pipeline, the notebook, the app, and the tests.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    precision_recall_fscore_support,
)

Model = tuple[TfidfVectorizer, LogisticRegression]

# Final class set is decided ONLY by the >=25-example rule at build time
# (plan §3.1); these are the 5 candidate categories, not a promised
# 5-class model.
CANDIDATE_CATEGORIES: list[str] = [
    "bug",
    "feature",
    "documentation",
    "question",
    "performance",
]

UNCERTAIN_THRESHOLD: float = 0.50

# Area labels that name an owning team, per repo (plan §3.1). For
# next.js / pandas / vscode / tensorflow / nodejs the sets below are the
# area labels actually observed in the fetched issues; see data/README.md.
NEXTJS_AREA_LABELS: frozenset[str] = frozenset(
    {
        "turbopack",
        "app router",
        "pages router",
        "webpack",
        "swc",
        "middleware",
        "image optimization",
        "fonts",
        "telemetry",
        "examples",
        "eslint",
        "css",
        "testing",
        "next.js compiler",
    }
)

PANDAS_AREA_LABELS: frozenset[str] = frozenset(
    {
        "groupby",
        "indexing",
        "datetime",
        "io sql",
        "io",
        "reshape",
        "plotting",
        "window",
        "multiindex",
        "dtypes",
        "internals",
        "timeseries",
        "strings",
        "missing-data",
        "algorithms",
        "categorical",
    }
)

VSCODE_AREA_LABELS: frozenset[str] = frozenset(
    {
        "editor-core",
        "editor",
        "terminal",
        "debug",
        "extensions",
        "workbench",
        "search",
        "scm",
        "testing",
        "notebook",
        "api",
        "languages",
        "tasks",
        "settings",
        "windows",
        "mac",
        "linux",
    }
)

TENSORFLOW_AREA_LABELS: frozenset[str] = frozenset(
    {
        "keras",
        "tfdata",
        "tf.function",
        "xla",
        "lite",
        "gpu",
        "tpu",
        "io",
        "savedmodel",
        "eager",
        "distribution",
        "tfjs",
        "tfhub",
    }
)

NODEJS_AREA_LABELS: frozenset[str] = frozenset(
    {
        "http",
        "fs",
        "stream",
        "crypto",
        "net",
        "child_process",
        "cluster",
        "test_runner",
        "vm",
        "worker",
        "events",
        "buffer",
        "diagnostics",
        "doc",
        "build",
        "libuv",
    }
)

DEFAULT_TEAMS: dict[str, str] = {
    "vercel/next.js": "Next.js Core",
    "rust-lang/rust": "Rust Core",
    "kubernetes/kubernetes": "Kubernetes Core",
    "pandas-dev/pandas": "Pandas Core",
    "react/react": "React Core",
    "microsoft/TypeScript": "TypeScript Core",
    "microsoft/vscode": "VS Code Core",
    "tensorflow/tensorflow": "TensorFlow Core",
    "nodejs/node": "Node.js Core",
}


def _normalize(label: str) -> str:
    """Lowercase + strip a label name for matching."""
    return label.strip().lower()


def label_to_category(labels: list[str]) -> str | None:
    """Map an issue's label names to one category, or None.

    First match wins in priority order: bug > performance > feature >
    documentation > question (plan §3.1). ``None`` means no label
    matched — the issue is excluded from training, never forced into
    a class.
    """
    normalized = [_normalize(label) for label in labels]
    if any(
        "bug" in label
        or label.startswith(("c-bug", "kind/bug", "type:bug"))
        or label == "confirmed-bug"
        for label in normalized
    ):
        return "bug"
    if any("performance" in label or "perf" in label for label in normalized):
        return "performance"
    if any(
        "feature" in label
        or "enhancement" in label
        or "improvement" in label
        or label == "suggestion"
        for label in normalized
    ):
        return "feature"
    if any("doc" in label for label in normalized):
        return "documentation"
    if any(
        "question" in label or "discussion" in label or label == "discuss"
        for label in normalized
    ):
        return "question"
    return None


def suggest_team(repo: str, labels: list[str]) -> str:
    """Suggest an owning team from the issue's area labels.

    A transparent label rule (plan §3.1), not a model output. First
    area-label match wins; otherwise the repo default team.
    """
    default = DEFAULT_TEAMS.get(repo, "Core")
    normalized = [_normalize(label) for label in labels]
    raw = [label.strip() for label in labels]
    if repo == "kubernetes/kubernetes":
        for label in normalized:
            if label.startswith("sig/"):
                area = label[len("sig/") :].replace("-", " ").title()
                return f"{area} SIG"
            if label.startswith("wg/"):
                area = label[len("wg/") :].replace("-", " ").title()
                return f"{area} Working Group"
        return default
    if repo == "microsoft/TypeScript":
        for label in normalized:
            if label.startswith("domain:"):
                return label[len("domain:") :].strip().title()
        return default
    if repo == "rust-lang/rust":
        for label in normalized:
            if label.startswith("a-"):
                return label[2:].replace("-", " ").upper()
            if label.startswith("t-"):
                return f"{label[2:].replace('-', ' ').title()} Team"
        return default
    area_sets: dict[str, frozenset[str]] = {
        "vercel/next.js": NEXTJS_AREA_LABELS,
        "pandas-dev/pandas": PANDAS_AREA_LABELS,
        "microsoft/vscode": VSCODE_AREA_LABELS,
        "tensorflow/tensorflow": TENSORFLOW_AREA_LABELS,
        "nodejs/node": NODEJS_AREA_LABELS,
    }
    area_set = area_sets.get(repo)
    if area_set is not None:
        for label, original in zip(normalized, raw):
            if label in area_set:
                return original
    return default


def build_text(title: str, body: str) -> str:
    """Issue text = title + " " + body (body already truncated at fetch)."""
    return f"{title.strip()} {body.strip()}".strip()


def train_classifier(
    texts: list[str], labels: list[str]
) -> tuple[TfidfVectorizer, LogisticRegression]:
    """Train TF-IDF (1–2 grams, max 5,000, sublinear, English stops) +
    LogisticRegression (multinomial, C=1.0, max_iter=1000, balanced).

    Note: scikit-learn >= 1.7 removed the ``multi_class`` parameter;
    ``lbfgs`` (the default solver) fits a multinomial model for
    multiclass problems, which is the same model the plan specifies.
    """
    vectorizer = TfidfVectorizer(
        ngram_range=(1, 2),
        max_features=5000,
        sublinear_tf=True,
        stop_words="english",
    )
    features = vectorizer.fit_transform(texts)
    model = LogisticRegression(C=1.0, max_iter=1000, class_weight="balanced")
    model.fit(features, labels)
    return vectorizer, model


def predict_issue(
    model: tuple[TfidfVectorizer, LogisticRegression], title: str, body: str
) -> dict:
    """Predict a category for one issue, with confidence and top-2.

    Returns a dict with ``category``, ``confidence`` (0–1),
    ``top_2`` (list of ``{"category": ..., "confidence": ...}``), and
    ``uncertain`` (True when confidence < 0.50). Never raises on a
    single bad row — an empty title/body still returns a prediction.
    """
    vectorizer, clf = model
    text = build_text(title or "", body or "")
    probabilities = clf.predict_proba(vectorizer.transform([text]))[0]
    classes = [str(c) for c in clf.classes_]
    order = np.argsort(probabilities)[::-1]
    top: list[dict[str, Any]] = [
        {
            "category": classes[int(i)],
            "confidence": float(probabilities[int(i)]),
        }
        for i in order[:2]
    ]
    confidence = float(top[0]["confidence"])
    return {
        "category": top[0]["category"],
        "confidence": confidence,
        "top_2": top,
        "uncertain": confidence < UNCERTAIN_THRESHOLD,
    }


def evaluate_model(
    model: tuple[TfidfVectorizer, LogisticRegression],
    texts: list[str],
    labels: list[str],
) -> dict:
    """Evaluate on a held-out set: accuracy, per-class P/R/F1 + support,
    macro-F1, and the confusion matrix (rows = true, columns = predicted)."""
    vectorizer, clf = model
    classes = [str(c) for c in clf.classes_]
    predicted = [str(p) for p in clf.predict(vectorizer.transform(texts))]
    precision, recall, f1, support = precision_recall_fscore_support(
        labels, predicted, labels=classes, zero_division=0
    )
    matrix = confusion_matrix(labels, predicted, labels=classes)
    per_class = {
        cls: {
            "precision": float(precision[i]),
            "recall": float(recall[i]),
            "f1": float(f1[i]),
            "support": int(support[i]),
        }
        for i, cls in enumerate(classes)
    }
    return {
        "accuracy": float(accuracy_score(labels, predicted)),
        "macro_f1": float(np.mean([per_class[c]["f1"] for c in classes])),
        "per_class": per_class,
        "confusion_matrix": matrix.tolist(),
        "classes": classes,
    }


def calibration_table(confidences: list[float], correct: list[bool]) -> pd.DataFrame:
    """10 equal-width confidence bins: mean confidence vs observed
    accuracy per bin, plus the |confidence − accuracy| gap."""
    frame = pd.DataFrame({"confidence": confidences, "correct": correct})
    bins = np.linspace(0.0, 1.0, 11)
    frame["bin"] = pd.cut(
        frame["confidence"], bins=bins, include_lowest=True, right=True
    )
    rows: list[dict[str, float | int]] = []
    for i in range(10):
        subset = frame[frame["bin"] == frame["bin"].cat.categories[i]]
        mean_conf = float(subset["confidence"].mean()) if len(subset) else 0.0
        accuracy = float(subset["correct"].mean()) if len(subset) else 0.0
        rows.append(
            {
                "bin_lower": float(bins[i]),
                "bin_upper": float(bins[i + 1]),
                "n": len(subset),
                "mean_confidence": mean_conf,
                "accuracy": accuracy,
                "gap": abs(mean_conf - accuracy),
            }
        )
    return pd.DataFrame(rows)
