"""Popularity, item-item CF, ALS, TF-IDF and tuning selection."""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import sparse

from src import model


def toy_binary() -> sparse.csr_matrix:
    # customers x items: item0 popular, item1 co-bought with item0
    return sparse.csr_matrix(
        np.array(
            [
                [1, 1, 0, 0],
                [1, 1, 0, 0],
                [1, 0, 1, 0],
                [0, 0, 1, 1],
            ],
            dtype=np.float64,
        )
    )


def test_popularity_order_and_tie_break() -> None:
    codes = ["100A", "200B", "300C", "400D"]
    ranking = model.popularity_ranking(toy_binary(), codes)
    assert ranking[0] == "100A"
    assert ranking[-1] == "400D"


def test_item_item_cosine_shrinkage_and_related() -> None:
    codes = ["100A", "200B", "300C", "400D"]
    plain = model.item_item_similarity(toy_binary(), beta=0.0)
    shrunk = model.item_item_similarity(toy_binary(), beta=100.0)
    neighbours = model.related_items(plain, codes, "100A")
    assert neighbours[0][0] == "200B"
    assert all(code != "100A" for code, _ in neighbours)
    assert shrunk[0, 1] < plain[0, 1]
    truncated = model.truncate_neighbours(plain, 1)
    assert truncated.getrow(0).nnz <= 1


def test_rank_from_scores_tie_break_and_exclude() -> None:
    scores = np.array([[1.0, 1.0, 0.5]])
    ranked = model.rank_from_scores(scores, [7], ["100A", "200B", "300C"], n=2)
    assert ranked[7] == ["100A", "200B"]
    excluded = model.rank_from_scores(
        scores, [7], ["100A", "200B", "300C"], n=2, exclude={7: {"100A"}}
    )
    assert excluded[7] == ["200B", "300C"]


def test_als_recovers_planted_structure_and_deterministic() -> None:
    rng = np.random.default_rng(0)
    counts = np.zeros((40, 30))
    counts[:20, :15] = rng.integers(1, 4, size=(20, 15)) * (rng.random((20, 15)) < 0.7)
    counts[20:, 15:] = rng.integers(1, 4, size=(20, 15)) * (rng.random((20, 15)) < 0.7)
    matrix = sparse.csr_matrix(counts)
    user1, item1 = model.fit_als(matrix, factors=8, iterations=10)
    user2, item2 = model.fit_als(matrix, factors=8, iterations=10)
    assert np.allclose(user1, user2)
    assert np.allclose(item1, item2)
    scores = model.als_scores(user1, item1, [0, 39])
    assert scores[0, :15].mean() > scores[0, 15:].mean()
    assert scores[1, 15:].mean() > scores[1, :15].mean()


def test_svd_fallback_shapes() -> None:
    user_factors, item_factors = model.fit_svd_fallback(toy_binary(), factors=2)
    assert user_factors.shape == (4, 2)
    assert item_factors.shape == (4, 2)


def test_tfidf_neighbours_and_vocab() -> None:
    codes = ["100A", "200B", "300C", "400D"]
    descriptions = [
        "RED CERAMIC MUG",
        "BLUE CERAMIC MUG",
        "CERAMIC PLATE RED",
        "WOODEN CHAIR",
    ]
    tfidf = model.TfidfRelated(codes, descriptions)
    neighbours = tfidf.neighbours("100A")
    assert neighbours
    assert all(code != "100A" for code, _ in neighbours)
    assert "futuretoken" not in tfidf.vocabulary
    assert 0.0 < tfidf.coverage() <= 1.0


def test_select_best_config_validation_only() -> None:
    rows = pd.DataFrame(
        {
            "precision_at_10": [0.10, 0.12, 0.12],
            "ndcg_at_10": [0.20, 0.15, 0.18],
        }
    )
    assert model.select_best_config(rows) == 2
