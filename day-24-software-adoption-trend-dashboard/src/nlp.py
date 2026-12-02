"""Day 24 — NLP over flagship release notes (plan §3.1, descriptive only).

Corpus per item: the flagship repo's ``description`` + ``topics`` + the
``name`` and ``body`` of every non-draft, non-prerelease release in the
last 365 days (from the already-fetched releases call). Method: lowercase
→ tokenise on non-letters → drop tokens < 3 chars → remove English
stopwords (scikit-learn ``ENGLISH_STOP_WORDS``) plus the project
stopword list for changelog boilerplate → count unigrams and bigrams.

This is descriptive word-frequency counting only: it is NOT a topic
model and NOT sentiment analysis, and must never be presented as either.
Near-empty corpora (e.g. React's 144-char release bodies) return empty
term lists, not exceptions — corpus sizes are reported alongside the
terms so thin results stay visible.
"""

from __future__ import annotations

import re
from collections import Counter
from itertools import pairwise
from typing import Any

from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

# Changelog-boilerplate stopwords (plan §3.1). Reproduced in
# data/README.md. Combined with scikit-learn's ENGLISH_STOP_WORDS.
PROJECT_STOPWORDS: frozenset[str] = frozenset(
    {
        "release",
        "version",
        "fix",
        "fixed",
        "fixes",
        "update",
        "updated",
        "change",
        "changes",
        "add",
        "added",
        "remove",
        "removed",
        "support",
        "improve",
        "improved",
        "patch",
        "minor",
        "major",
        "breaking",
        "deps",
        "dependency",
        "dependencies",
        "bump",
        "chore",
        "merge",
        "pull",
        "request",
        "commit",
        "github",
        "readme",
        "docs",
        "test",
        "tests",
        "ci",
    }
)

_STOPWORDS: frozenset[str] = frozenset(ENGLISH_STOP_WORDS) | PROJECT_STOPWORDS

_TOKEN_RE = re.compile(r"[a-z]+")


def tokenize(text: str) -> list[str]:
    """Lowercase, split on non-letters, drop <3-char tokens and stopwords."""
    if not text:
        return []
    tokens = _TOKEN_RE.findall(text.lower())
    return [token for token in tokens if len(token) >= 3 and token not in _STOPWORDS]


def _count_terms(documents: list[str]) -> Counter[str]:
    """Count unigrams and bigrams across tokenised documents."""
    counts: Counter[str] = Counter()
    for document in documents:
        tokens = tokenize(document)
        counts.update(tokens)
        counts.update(f"{first} {second}" for first, second in pairwise(tokens))
    return counts


def top_terms(documents: list[str], n: int = 10) -> list[tuple[str, int]]:
    """Top ``n`` terms (unigrams + bigrams pooled) as (term, count).

    Sorted by count descending, then term ascending, so ties are
    deterministic. Returns an empty list for a near-empty corpus.
    """
    counts = _count_terms(documents)
    ranked = sorted(counts.items(), key=lambda item: (-item[1], item[0]))
    return ranked[:n]


def term_type(term: str) -> str:
    """'bigram' when the term contains a space, else 'unigram'."""
    return "bigram" if " " in term else "unigram"


def corpus_size(documents: list[str]) -> tuple[int, int]:
    """(number of documents, total tokens after tokenisation)."""
    return len(documents), sum(len(tokenize(document)) for document in documents)


def build_corpus(
    description: str | None,
    topics: list[str] | None,
    releases: list[dict[str, Any]] | None,
) -> list[str]:
    """Build the per-item NLP corpus from already-fetched raw data.

    Documents: the repo description, one document per topic, and one
    document per release (``name`` + ``body``). Draft and prerelease
    releases are excluded, as they are from the cadence count.
    """
    documents: list[str] = []
    if description:
        documents.append(description)
    for topic in topics or []:
        if topic:
            documents.append(str(topic))
    for release in releases or []:
        if release.get("draft") or release.get("prerelease"):
            continue
        name = str(release.get("name") or "")
        body = str(release.get("body") or "")
        text = f"{name} {body}".strip()
        if text:
            documents.append(text)
    return documents
