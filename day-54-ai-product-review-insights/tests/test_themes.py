"""TF-IDF/KMeans determinism, relabelling, log-odds, leakage (plan §4)."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

from src import themes
from src.data_pipeline import PipelineConfig, prepare_corpus
from src.text_features import tokenise

TEXTS = [
    "beautiful dress lovely fabric soft elegant dress",
    "gorgeous dress flattering beautiful soft dress",
    "lovely dress elegant fabric beautiful dress",
    "beautiful elegant dress soft lovely fabric",
    "great jeans comfortable fit perfect jeans",
    "comfortable jeans great fit soft denim jeans",
    "perfect fit jeans comfortable great pants",
    "jeans comfortable perfect great fit denim",
    "cheap flimsy top poor quality stiff top",
    "poor top cheap fabric flimsy disappointing",
    "stiff cheap top poor flimsy quality",
    "flimsy poor top cheap disappointing fabric",
] * 3


def test_locked_tfidf_and_kmeans_parameters() -> None:
    config = PipelineConfig()
    assert config.k == 10 and config.seed == 42
    assert config.tfidf_min_df == 5
    assert config.tfidf_max_df == 0.40
    assert config.tfidf_max_features == 4000
    assert config.sweep_ks == (6, 8, 10, 12)
    assert set(themes.THEME_LABELS) == set(range(1, 11))


def test_kmeans_determinism_and_relabelling() -> None:
    first = themes.fit_themes(TEXTS, k=3, min_df=2, max_df=0.9, max_features=200)
    second = themes.fit_themes(TEXTS, k=3, min_df=2, max_df=0.9, max_features=200)
    assert np.array_equal(first.labels, second.labels)
    assert first.inertia == pytest.approx(second.inertia)
    # Theme 1 is the largest cluster (ties broken by top term).
    sizes = pd.Series(first.labels).value_counts()
    assert sizes.loc[1] == sizes.max()
    assert set(first.labels) == {1, 2, 3}
    for theme_id in (1, 2, 3):
        assert theme_id in themes.THEME_LABELS


def test_top_term_tie_break_weight_desc_term_asc() -> None:
    centroids = np.array([[0.5, 0.5, 0.9]])
    ranked = themes.top_terms(centroids, ["zebra", "apple", "mango"], n_terms=3)
    assert [term for term, _ in ranked[0]] == ["mango", "apple", "zebra"]


def test_log_odds_hand_computed() -> None:
    positive = ["keeper dress", "keeper soft", "keeper lovely", "plain dress"]
    negative = ["cheap dress", "cheap flimsy", "plain top", "stiff top"]
    pos_rows, neg_rows = themes.term_contrast(positive, negative, min_df=2, top_n=5)
    keeper = next(row for row in pos_rows if row.term == "keeper")
    # a=3, b=1, c=0, d=4 -> log((3.5*4.5)/(1.5*0.5))
    assert keeper.log_odds == pytest.approx(math.log((3.5 * 4.5) / (1.5 * 0.5)))
    assert keeper.docs_positive_band == 3 and keeper.docs_negative_band == 0
    cheap = next(row for row in neg_rows if row.term == "cheap")
    assert cheap.log_odds < 0
    # Terms below min_df are excluded.
    assert all(
        row.docs_positive_band + row.docs_negative_band >= 2
        for row in pos_rows + neg_rows
    )


def test_truncate_caps() -> None:
    assert themes.truncate("short", 240) == ("short", False)
    text, truncated = themes.truncate("x" * 300, 240)
    assert len(text) == 240 and truncated is True


def test_leakage_deny_list_text_only(synthetic_df: pd.DataFrame) -> None:
    """TF-IDF/lexicon inputs are Review Text only (plan §4.1)."""
    corpus = prepare_corpus(synthetic_df)
    fit = themes.fit_themes(
        corpus["text"].tolist(), k=3, min_df=2, max_df=0.9, max_features=200
    )
    # Vocabulary comes only from review-body tokens: no rating/recommend
    # values, clothing IDs, ages or category names as features.
    body_tokens = set()
    for text in corpus["text"]:
        body_tokens.update(tokenise(text))
    for term in fit.feature_names:
        for token in term.split():
            assert token in body_tokens
    forbidden = {"rating", "recommended", "clothing", "age", "title"}
    assert not any(
        token in forbidden for term in fit.feature_names for token in term.split()
    )
