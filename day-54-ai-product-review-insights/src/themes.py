"""TF-IDF themes: joint KMeans k=10, term contrast, theme audit helpers.

Locked design (plan §4.3–4.4): TF-IDF on review bodies only (deny-list
§4.1), own tokeniser/stopwords with negators retained, 1–2 grams,
min_df 5, max_df 0.40, max_features 4000, sublinear TF, L2 norm; one
joint KMeans (k=10 locked a priori, seed 42, n_init 10) over all text
reviews. Theme IDs are relabelled deterministically by size desc with
an alphabetical top-term tie-break. Rankings always use stable sorts
with explicit tie-breaks — never ``argpartition``.
"""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
from scipy import sparse
from sklearn.cluster import KMeans
from sklearn.feature_extraction.text import TfidfVectorizer

try:
    from src.text_features import STOPWORDS, tokenise
except ImportError:  # pragma: no cover - script-mode fallback
    from text_features import STOPWORDS, tokenise  # type: ignore[no-redef]

SEED = 42
N_THEMES = 10
SWEEP_KS = (6, 8, 10, 12)
SILHOUETTE_SUBSAMPLE = 4000
TFIDF_MIN_DF = 5
TFIDF_MAX_DF = 0.40
TFIDF_MAX_FEATURES = 4000
TERM_CONTRAST_MIN_DF = 100
TERM_CONTRAST_TOP_N = 15

# Theme labels are authored in a two-pass step (plan §4.3): the pipeline
# is run once, top terms + examples per theme are inspected, labels are
# written here with justification in the coder checkpoint, and the
# pipeline is re-run. The pipeline fails if any fitted theme is
# unlabelled. Labels are interpretive names, not discovered truths.
THEME_LABELS: dict[int, str] = {
    1: "Tops: fabric and look, mixed-to-negative",
    2: "Dresses: love, fit and fabric",
    3: "Sizing and ordering (runs small/large)",
    4: "Jeans and pants: great fit and comfort",
    5: "T-shirts and casual shirts",
    6: "Sweaters: softness and colour",
    7: "True-to-size fit praise",
    8: "Versatility: dressed up or down",
    9: "Can't wait to wear it",
    10: "Compliments received",
}


@dataclass(frozen=True)
class ThemeFit:
    """A fitted TF-IDF + KMeans theme model over the text corpus."""

    matrix: sparse.csr_matrix
    feature_names: list[str]
    labels: np.ndarray  # theme_id per corpus row, 1..k after relabelling
    centroids: np.ndarray  # centroid per theme_id-1, original feature space
    inertia: float
    k: int


def build_tfidf(
    texts: Sequence[str],
    min_df: int = TFIDF_MIN_DF,
    max_df: float = TFIDF_MAX_DF,
    max_features: int = TFIDF_MAX_FEATURES,
) -> tuple[sparse.csr_matrix, list[str]]:
    """Locked TF-IDF (plan §4.3) over review bodies only.

    ``min_df``/``max_df``/``max_features`` default to the locked values;
    tests pass smaller values for tiny fixtures only.
    """
    vectorizer = TfidfVectorizer(
        tokenizer=tokenise,
        token_pattern=None,
        lowercase=False,
        stop_words=sorted(STOPWORDS),
        ngram_range=(1, 2),
        min_df=min_df,
        max_df=max_df,
        max_features=max_features,
        sublinear_tf=True,
        norm="l2",
    )
    matrix = vectorizer.fit_transform(list(texts))
    return sparse.csr_matrix(matrix), list(vectorizer.get_feature_names_out())


def top_terms(
    centroids: np.ndarray, feature_names: Sequence[str], n_terms: int = 10
) -> list[list[tuple[str, float]]]:
    """Top terms per centroid row: weight desc, term asc tie-break."""
    result: list[list[tuple[str, float]]] = []
    for row in centroids:
        ranked = sorted(
            zip(feature_names, (float(w) for w in row), strict=True),
            key=lambda pair: (-pair[1], pair[0]),
        )
        result.append(ranked[:n_terms])
    return result


def relabel_themes(
    labels: np.ndarray, cluster_top_terms: Sequence[Sequence[tuple[str, float]]]
) -> tuple[np.ndarray, dict[int, int]]:
    """Relabel clusters to theme_id 1..k by size desc, top-term tie-break."""
    sizes = Counter(int(label) for label in labels)
    order = sorted(
        sizes,
        key=lambda cluster: (
            -sizes[cluster],
            cluster_top_terms[cluster][0][0] if cluster_top_terms[cluster] else "",
            cluster,
        ),
    )
    mapping = {cluster: rank + 1 for rank, cluster in enumerate(order)}
    relabelled = np.array([mapping[int(label)] for label in labels], dtype=int)
    return relabelled, mapping


def fit_themes(
    texts: Sequence[str],
    k: int = N_THEMES,
    seed: int = SEED,
    min_df: int = TFIDF_MIN_DF,
    max_df: float = TFIDF_MAX_DF,
    max_features: int = TFIDF_MAX_FEATURES,
) -> ThemeFit:
    """Fit locked TF-IDF + KMeans and relabel themes deterministically."""
    matrix, feature_names = build_tfidf(
        texts, min_df=min_df, max_df=max_df, max_features=max_features
    )
    model = KMeans(
        n_clusters=k,
        init="k-means++",
        n_init=10,
        max_iter=300,
        random_state=seed,
        algorithm="lloyd",
    )
    raw_labels = model.fit_predict(matrix)
    cluster_terms = top_terms(model.cluster_centers_, feature_names, n_terms=10)
    labels, mapping = relabel_themes(raw_labels, cluster_terms)
    centroids = np.zeros_like(model.cluster_centers_)
    for cluster, theme_id in mapping.items():
        centroids[theme_id - 1] = model.cluster_centers_[cluster]
    return ThemeFit(
        matrix=matrix,
        feature_names=feature_names,
        labels=labels,
        centroids=centroids,
        inertia=float(model.inertia_),
        k=k,
    )


def fit_kmeans_on_matrix(
    matrix: sparse.csr_matrix, k: int, seed: int = SEED
) -> tuple[np.ndarray, float]:
    """KMeans with locked settings on an existing TF-IDF matrix (sweep)."""
    model = KMeans(
        n_clusters=k,
        init="k-means++",
        n_init=10,
        max_iter=300,
        random_state=seed,
        algorithm="lloyd",
    )
    labels = model.fit_predict(matrix)
    return np.asarray(labels, dtype=int), float(model.inertia_)


def cosine_distances_to_centroids(fit: ThemeFit) -> np.ndarray:
    """Cosine distance from each corpus row to its own theme centroid."""
    centroid_norms = np.linalg.norm(fit.centroids, axis=1)
    centroid_norms[centroid_norms == 0] = 1.0
    unit_centroids = fit.centroids / centroid_norms[:, None]
    similarities = np.asarray(fit.matrix @ unit_centroids.T)  # rows are L2 unit
    own = similarities[np.arange(len(fit.labels)), fit.labels - 1]
    return np.asarray(1.0 - own, dtype=float)


@dataclass(frozen=True)
class TermContrastRow:
    """One term's document-frequency log-odds between rating bands."""

    term: str
    log_odds: float
    docs_positive_band: int
    docs_negative_band: int
    share_positive_band: float
    share_negative_band: float


def term_contrast(
    positive_texts: Sequence[str],
    negative_texts: Sequence[str],
    min_df: int = TERM_CONTRAST_MIN_DF,
    top_n: int = TERM_CONTRAST_TOP_N,
) -> tuple[list[TermContrastRow], list[TermContrastRow]]:
    """Log-odds term contrast, 4–5★ vs 1–2★ text (plan §4.4).

    Unigrams after tokenisation/stopword removal (negators retained).
    Terms with total document frequency below ``min_df`` are excluded.
    Returns (positive-associated top_n, negative-associated top_n) with
    stable tie-breaks (log-odds, then term asc).
    """

    def document_frequencies(texts: Sequence[str]) -> Counter[str]:
        counts: Counter[str] = Counter()
        for text in texts:
            for token in set(tokenise(text)) - STOPWORDS:
                counts[token] += 1
        return counts

    pos_df = document_frequencies(positive_texts)
    neg_df = document_frequencies(negative_texts)
    n_pos = len(positive_texts)
    n_neg = len(negative_texts)
    rows: list[TermContrastRow] = []
    for term in sorted(set(pos_df) | set(neg_df)):
        a = pos_df.get(term, 0)
        c = neg_df.get(term, 0)
        if a + c < min_df:
            continue
        b = n_pos - a
        d = n_neg - c
        log_odds = math.log(((a + 0.5) * (d + 0.5)) / ((b + 0.5) * (c + 0.5)))
        rows.append(
            TermContrastRow(
                term=term,
                log_odds=log_odds,
                docs_positive_band=a,
                docs_negative_band=c,
                share_positive_band=a / n_pos if n_pos else 0.0,
                share_negative_band=c / n_neg if n_neg else 0.0,
            )
        )
    positive = sorted(rows, key=lambda r: (-r.log_odds, r.term))[:top_n]
    negative = sorted(rows, key=lambda r: (r.log_odds, r.term))[:top_n]
    return positive, negative


def truncate(text: str, max_chars: int) -> tuple[str, bool]:
    """Truncate to ``max_chars`` characters; returns (text, was_truncated)."""
    if len(text) <= max_chars:
        return text, False
    return text[:max_chars], True
