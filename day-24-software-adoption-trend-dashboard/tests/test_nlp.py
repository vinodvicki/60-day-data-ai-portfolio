"""Day 24 — NLP tests (plan §3.1: descriptive word frequencies only)."""

from __future__ import annotations

from src.nlp import (
    PROJECT_STOPWORDS,
    build_corpus,
    corpus_size,
    term_type,
    tokenize,
    top_terms,
)


def test_tokenize_lowercase_and_non_letter_split() -> None:
    """Tokenisation lowercases, splits on non-letters, drops <3-char tokens."""
    tokens = tokenize("Performance! Security-Fix: new API (v2.0) is FAST")
    assert tokens == ["performance", "security", "new", "api", "fast"]
    assert "v2" not in tokens  # digits are non-letters; "v" is < 3 chars


def test_tokenize_removes_english_stopwords() -> None:
    """Scikit-learn English stopwords are removed."""
    tokens = tokenize("the quick brown fox and the lazy dog")
    assert tokens == ["quick", "brown", "fox", "lazy", "dog"]


def test_tokenize_removes_project_stopwords() -> None:
    """Changelog boilerplate stopwords are removed (release/fix/bump...)."""
    for word in ("release", "fix", "bump", "chore", "dependency", "ci"):
        assert word in PROJECT_STOPWORDS
        assert tokenize(f"{word} performance") == ["performance"]


def test_top_terms_unigram_and_bigram_counts() -> None:
    """Unigram and bigram frequencies are counted and ranked by count."""
    documents = [
        "performance improvements for faster startup",
        "performance improvements and security fixes",
    ]
    terms = dict(top_terms(documents, n=10))
    assert terms["performance improvements"] == 2
    assert terms["performance"] == 2
    assert terms["improvements"] == 2
    assert terms["security"] == 1


def test_top_terms_sorted_by_count_then_term() -> None:
    """Ties are broken alphabetically so the ranking is deterministic."""
    documents = ["apple banana cherry", "apple banana", "apple"]
    terms = top_terms(documents, n=3)
    assert terms[0] == ("apple", 3)
    assert terms[1] == ("apple banana", 2)
    assert terms[2] == ("banana", 2)


def test_top_terms_near_empty_corpus_returns_empty() -> None:
    """A near-empty corpus (React-style 144-char boilerplate) returns an
    empty term list, not an exception."""
    assert top_terms([], n=10) == []
    assert top_terms(["fix release"], n=10) == []


def test_term_type() -> None:
    """A term with a space is a bigram, otherwise a unigram."""
    assert term_type("performance") == "unigram"
    assert term_type("performance improvements") == "bigram"


def test_corpus_size() -> None:
    """Corpus size reports documents and tokens after tokenisation."""
    documents = ["performance improvements", "security hardening"]
    assert corpus_size(documents) == (2, 4)


def test_build_corpus_excludes_draft_and_prerelease() -> None:
    """Draft/prerelease releases are excluded from the corpus."""
    releases = [
        {
            "tag_name": "v1.0",
            "name": "Stable release",
            "published_at": "2026-06-01T00:00:00Z",
            "body": "performance improvements here",
            "draft": False,
            "prerelease": False,
        },
        {
            "tag_name": "v2.0-rc1",
            "name": "Draft notes",
            "published_at": "2026-06-02T00:00:00Z",
            "body": "draftonlyword",
            "draft": True,
            "prerelease": False,
        },
        {
            "tag_name": "v2.0-beta",
            "name": "Beta notes",
            "published_at": "2026-06-03T00:00:00Z",
            "body": "prereleaseonlyword",
            "draft": False,
            "prerelease": True,
        },
    ]
    documents = build_corpus("A fast tool", ["fast", "tool"], releases)
    joined = " ".join(documents)
    assert "performance improvements" in joined
    assert "draftonlyword" not in joined
    assert "prereleaseonlyword" not in joined
    assert "fast tool" in joined  # description + topics are included


def test_build_corpus_empty_inputs() -> None:
    """Empty description/topics/releases give an empty corpus."""
    assert build_corpus(None, None, None) == []
    assert build_corpus("", [], []) == []
