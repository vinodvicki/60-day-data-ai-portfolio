"""Popularity, item-item CF, own-code implicit ALS and TF-IDF neighbours.

No recsys library: everything is original code on numpy/scipy/sklearn.
All artefacts are fitted on a train window only (leakage guards live in
``features.py``); rankings break ties by stock code ascending.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize

TOP_NEIGHBOURS_STORED = 50
SIMILARITY_BLOCK = 256


def rank_from_scores(
    scores: np.ndarray,
    customer_ids: Sequence[int],
    stock_codes: Sequence[str],
    n: int = 10,
    exclude: Mapping[int, set[str]] | None = None,
) -> dict[int, list[str]]:
    """Top-n stock codes per customer; ties by stock code ascending.

    ``stock_codes`` must be sorted ascending so a stable descending
    sort gives the deterministic tie-break.
    """
    exclude = exclude or {}
    order = np.argsort(-scores, axis=1, kind="stable")
    result: dict[int, list[str]] = {}
    for row, customer_id in enumerate(customer_ids):
        banned = exclude.get(int(customer_id), set())
        picked: list[str] = []
        for col in order[row]:
            code = stock_codes[int(col)]
            if code in banned:
                continue
            picked.append(code)
            if len(picked) == n:
                break
        result[int(customer_id)] = picked
    return result


def popularity_ranking(binary: sparse.csr_matrix, stock_codes: list[str]) -> list[str]:
    """Items by distinct train customers desc, stock code asc on ties."""
    counts = np.asarray(binary.sum(axis=0)).ravel()
    order = np.argsort(-counts, kind="stable")
    return [stock_codes[int(i)] for i in order]


def popularity_scores(binary: sparse.csr_matrix, n_customers: int) -> np.ndarray:
    """Same popularity score row for every customer."""
    counts = np.asarray(binary.sum(axis=0)).ravel().astype(np.float64)
    return np.tile(counts, (n_customers, 1))


def item_item_similarity(
    binary: sparse.csr_matrix,
    beta: float,
    top_n: int = TOP_NEIGHBOURS_STORED,
    block: int = SIMILARITY_BLOCK,
) -> sparse.csr_matrix:
    """Cosine item similarity with co-occurrence shrinkage, sparse top-N.

    ``sim' = sim * cooc / (cooc + beta)``; self excluded. Computed in
    item blocks so no dense item-by-item matrix is materialised whole.
    """
    x = binary.tocsr().astype(np.float64)
    norms = np.sqrt(np.asarray(x.multiply(x).sum(axis=0)).ravel())
    norms[norms == 0.0] = 1.0
    n_items = x.shape[1]
    rows: list[np.ndarray] = []
    cols: list[np.ndarray] = []
    vals: list[np.ndarray] = []
    x_csc = x.tocsc()
    for start in range(0, n_items, block):
        end = min(start + block, n_items)
        cooc = (x_csc[:, start:end].T @ x).toarray()  # (block, n_items)
        denom = np.outer(norms[start:end], norms)
        sim = cooc / denom
        if beta > 0:
            sim = sim * (cooc / (cooc + beta))
        for offset in range(end - start):
            sim[offset, start + offset] = 0.0
        keep = min(top_n, n_items)
        # Stable full sort, not argpartition: argpartition picks an
        # arbitrary subset among tied similarities, and that subset
        # varies across numpy builds (CI run #725), breaking the
        # offline byte-identical rebuild. Ties break by item index
        # ascending (= stock code ascending, columns are sorted).
        top = np.argsort(-sim, axis=1, kind="stable")[:, :keep]
        for offset in range(end - start):
            cand = top[offset]
            cand = cand[sim[offset, cand] > 0.0]
            rows.append(np.full(cand.shape, start + offset, dtype=np.int64))
            cols.append(cand.astype(np.int64))
            vals.append(sim[offset, cand].astype(np.float32))
    return sparse.csr_matrix(
        (np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))),
        shape=(n_items, n_items),
    )


def truncate_neighbours(
    similarity: sparse.csr_matrix, n_neighbours: int
) -> sparse.csr_matrix:
    """Keep only the top ``n_neighbours`` stored neighbours per item row."""
    if n_neighbours >= TOP_NEIGHBOURS_STORED:
        return similarity
    lil = similarity.tolil()
    rows: list[int] = []
    cols: list[int] = []
    vals: list[float] = []
    for i in range(similarity.shape[0]):
        row_cols = lil.rows[i]
        row_vals = lil.data[i]
        if len(row_cols) > n_neighbours:
            # Tie-break by column index so the kept set never depends
            # on sparse storage order.
            order = sorted(
                range(len(row_cols)),
                key=lambda j: (-row_vals[j], row_cols[j]),
            )[:n_neighbours]
            row_cols = [row_cols[j] for j in order]
            row_vals = [row_vals[j] for j in order]
        rows.extend([i] * len(row_cols))
        cols.extend(row_cols)
        vals.extend(row_vals)
    return sparse.csr_matrix(
        (np.asarray(vals, dtype=np.float32), (rows, cols)), shape=similarity.shape
    )


def item_item_scores(
    binary: sparse.csr_matrix,
    similarity: sparse.csr_matrix,
    customer_rows: Sequence[int],
) -> np.ndarray:
    """Customer score = sum of similarities from their train items."""
    profiles = binary[customer_rows]
    scores = profiles @ similarity
    return np.asarray(scores.todense(), dtype=np.float64)


def related_items(
    similarity: sparse.csr_matrix, stock_codes: list[str], code: str, n: int = 10
) -> list[tuple[str, float]]:
    """Top neighbours of one item, self excluded, ties by stock code."""
    index = stock_codes.index(code)
    row = similarity.getrow(index)
    pairs = sorted(
        ((stock_codes[int(c)], float(v)) for c, v in zip(row.indices, row.data)),
        key=lambda pair: (-pair[1], pair[0]),
    )
    return pairs[:n]


def _als_solve(
    other_factors: np.ndarray,
    counts: sparse.csr_matrix,
    alpha: float,
    regularisation: float,
) -> np.ndarray:
    """One ALS half-step for all entities (Hu-Koren-Volinsky Gram trick).

    Per-entity ridge solve over observed items only:
    ``(Y^T Y + Y_obs^T (C-I) Y_obs + lambda I) x = Y_obs^T C p``.
    """
    gram = other_factors.T @ other_factors
    eye = np.eye(other_factors.shape[1])
    result = np.empty((counts.shape[0], other_factors.shape[1]), dtype=np.float64)
    indptr, indices, data = counts.indptr, counts.indices, counts.data
    for entity in range(counts.shape[0]):
        start, end = int(indptr[entity]), int(indptr[entity + 1])
        observed = other_factors[indices[start:end]]
        confidence = 1.0 + alpha * np.minimum(data[start:end].astype(np.float64), 5.0)
        system = (
            gram
            + observed.T @ ((confidence - 1.0)[:, None] * observed)
            + regularisation * eye
        )
        result[entity] = np.linalg.solve(system, observed.T @ confidence)
    return result


def fit_als(
    counts: sparse.csr_matrix,
    factors: int = 32,
    alpha: float = 5.0,
    regularisation: float = 0.1,
    iterations: int = 10,
    seed: int = 42,
) -> tuple[np.ndarray, np.ndarray]:
    """Implicit-feedback ALS written from scratch (preference p=1).

    Confidence ``c = 1 + alpha * min(invoice_count, 5)``. Item factors
    initialised N(0, 0.01) with seed 42; user factors solved first.
    Returns (user_factors, item_factors). Raises on non-finite factors.
    """
    rng = np.random.default_rng(seed)
    item_factors = rng.normal(0.0, 0.01, size=(counts.shape[1], factors))
    user_factors = np.zeros((counts.shape[0], factors), dtype=np.float64)
    counts_csr = counts.tocsr()
    counts_t = counts_csr.T.tocsr()
    for _ in range(iterations):
        user_factors = _als_solve(item_factors, counts_csr, alpha, regularisation)
        item_factors = _als_solve(user_factors, counts_t, alpha, regularisation)
    if not (np.isfinite(user_factors).all() and np.isfinite(item_factors).all()):
        raise FloatingPointError("ALS produced non-finite factors")
    return user_factors, item_factors


def als_scores(
    user_factors: np.ndarray, item_factors: np.ndarray, customer_rows: Sequence[int]
) -> np.ndarray:
    return np.asarray(user_factors[list(customer_rows)] @ item_factors.T)


def fit_svd_fallback(
    binary: sparse.csr_matrix, factors: int = 32, seed: int = 42
) -> tuple[np.ndarray, np.ndarray]:
    """Documented fallback if ALS is unstable: SVD on row-normalised X."""
    normalised = normalize(binary.astype(np.float64), norm="l2", axis=1)
    svd = TruncatedSVD(n_components=factors, random_state=seed)
    user_factors = svd.fit_transform(normalised)
    item_factors = svd.components_.T
    return np.asarray(user_factors), np.asarray(item_factors)


class TfidfRelated:
    """Description TF-IDF neighbours, vocabulary fitted on train only."""

    def __init__(self, stock_codes: list[str], descriptions: list[str]) -> None:
        self.stock_codes = stock_codes
        self.vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            min_df=2,
            max_features=5000,
            sublinear_tf=True,
        )
        # Empty descriptions become a placeholder token-free string; the
        # vectorizer needs at least one token per document row overall,
        # and empty rows simply get zero vectors (no neighbours).
        docs = [d if d.strip() else "unknown item" for d in descriptions]
        self.matrix = normalize(self.vectorizer.fit_transform(docs), norm="l2", axis=1)
        self.vocabulary: set[str] = set(self.vectorizer.vocabulary_)

    def neighbours(self, code: str, n: int = 10) -> list[tuple[str, float]]:
        index = self.stock_codes.index(code)
        sims = (self.matrix @ self.matrix[index].T).toarray().ravel()
        sims[index] = 0.0
        order = np.argsort(-sims, kind="stable")
        result: list[tuple[str, float]] = []
        for col in order:
            if sims[int(col)] <= 0.0:
                break
            result.append((self.stock_codes[int(col)], float(sims[int(col)])))
            if len(result) == n:
                break
        return result

    def coverage(self) -> float:
        """Share of catalog items with at least one TF-IDF neighbour."""
        norms = np.asarray(self.matrix.multiply(self.matrix).sum(axis=1)).ravel()
        return float((norms > 0).mean())


def select_best_config(rows: pd.DataFrame) -> int:
    """Index of best validation config: P@10, then NDCG@10, then order.

    Rows must be pre-sorted simplest-first within a family so the final
    tie-break prefers the simpler/smaller config (plan section 4.4).
    """
    best = rows.sort_values(
        ["precision_at_10", "ndcg_at_10"], ascending=[False, False], kind="stable"
    )
    return int(best.index[0])
