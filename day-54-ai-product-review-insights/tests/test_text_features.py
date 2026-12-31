"""Tokeniser, lexicon lists and scorer rules (plan §4.2-4.3)."""

from __future__ import annotations

import pytest

from src.text_features import (
    NEGATIVE_WORDS,
    NEGATORS,
    POSITIVE_WORDS,
    STOPWORDS,
    rating_band,
    score_text,
    tokenise,
)


def test_tokenise_contractions_and_punctuation() -> None:
    assert tokenise("Don't buy it, it's LOVELY!") == [
        "do",
        "n't",
        "buy",
        "it",
        "it",
        "lovely",
    ]
    assert tokenise("We\u2019re thrilled") == ["we", "thrilled"]
    assert tokenise("Size 10, 100% cotton.") == ["size", "cotton"]


def test_stopwords_retain_negators() -> None:
    assert STOPWORDS.isdisjoint(NEGATORS)
    assert "not" not in STOPWORDS and "n't" not in STOPWORDS
    assert "very" in STOPWORDS  # intensifiers are TF-IDF stopwords


def test_lexicon_lists_disjoint_and_no_recommend() -> None:
    assert len(POSITIVE_WORDS) >= 80
    assert len(NEGATIVE_WORDS) >= 80
    assert POSITIVE_WORDS.isdisjoint(NEGATIVE_WORDS)
    assert not any(
        word.startswith("recommend") for word in POSITIVE_WORDS | NEGATIVE_WORDS
    )


def test_scorer_plain_positive_and_negative() -> None:
    positive = score_text("beautiful lovely dress")
    assert positive.label == "positive" and positive.score == 2.0
    negative = score_text("cheap flimsy fabric")
    assert negative.label == "negative" and negative.score == -2.0
    assert negative.normalised_score == -1.0


def test_scorer_negation_window() -> None:
    # Negator flips the next hit within 3 tokens.
    assert score_text("not flattering").label == "negative"
    assert score_text("not at all flattering").label == "negative"
    # Outside the 3-token window the hit keeps its polarity.
    assert score_text("not one two three flattering").label == "positive"
    # n't from a contraction negates too.
    assert score_text("don't love it").label == "negative"


def test_scorer_intensifier_and_diminisher_weights() -> None:
    assert score_text("very beautiful").score == pytest.approx(1.5)
    assert score_text("slightly beautiful").score == pytest.approx(0.5)
    # Modifier outside its 2-token window does not apply.
    assert score_text("very one two beautiful").score == pytest.approx(1.0)


def test_scorer_tie_and_no_hit_are_neutral() -> None:
    tie = score_text("beautiful but cheap")
    assert tie.label == "neutral" and tie.score == 0.0
    no_hit = score_text("the dress is blue")
    assert no_hit.label == "neutral" and no_hit.normalised_score == 0.0
    assert no_hit.positive_hits == 0 and no_hit.negative_hits == 0


def test_rating_band_mapping() -> None:
    assert rating_band(1) == "negative"
    assert rating_band(2) == "negative"
    assert rating_band(3) == "mixed"
    assert rating_band(4) == "positive"
    assert rating_band(5) == "positive"
    with pytest.raises(ValueError):
        rating_band(6)
