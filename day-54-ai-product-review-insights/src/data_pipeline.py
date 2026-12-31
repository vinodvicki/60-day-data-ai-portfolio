"""Fetch, assert, clean and build the 15 processed tables (plan §2, §5, §6).

Download route order is locked: AWS S3 mirror first (up to 3 attempts),
Kaggle public endpoint once and only on route-1 transport failure, then
stop-and-report. Assertion failures never trigger a dataset switch.
The raw CSV is gitignored by exact path; its SHA-256 pin in
``data/data_source.json`` is the provenance record. ``--offline`` never
writes ``data_source.json``. Offline rebuilds are byte-identical: seed
42, stable sorts with explicit tie-breaks, floats at 6 dp, and no
version/runtime/timestamp rows in any processed table.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import sys
import time
import urllib.error
import urllib.request
import zipfile
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.metrics import silhouette_score

try:
    from src import metrics, themes
    from src.text_features import (
        DIMINISHER_WEIGHT,
        DIMINISHERS,
        INTENSIFIER_WEIGHT,
        INTENSIFIERS,
        NEGATIVE_WORDS,
        NEGATORS,
        POSITIVE_WORDS,
        rating_band,
        score_text,
    )
except ImportError:  # pragma: no cover - script-mode fallback
    import metrics  # type: ignore[no-redef]
    import themes  # type: ignore[no-redef]
    from text_features import (  # type: ignore[no-redef]
        DIMINISHER_WEIGHT,
        DIMINISHERS,
        INTENSIFIER_WEIGHT,
        INTENSIFIERS,
        NEGATIVE_WORDS,
        NEGATORS,
        POSITIVE_WORDS,
        rating_band,
        score_text,
    )

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_PATH = PROJECT_ROOT / "data" / "raw" / "womens_clothing_reviews.csv"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
DATA_SOURCE_JSON = PROJECT_ROOT / "data" / "data_source.json"

S3_URL = (
    "https://sagemaker-sample-files.s3.amazonaws.com/datasets/tabular/"
    "womens_clothing_ecommerce/Womens_Clothing_E-Commerce_Reviews.csv"
)
KAGGLE_URL = (
    "https://www.kaggle.com/api/v1/datasets/download/"
    "nicapotato/womens-ecommerce-clothing-reviews"
)
RECORD_URL = (
    "https://www.kaggle.com/datasets/nicapotato/" "womens-ecommerce-clothing-reviews"
)
EXPECTED_ROWS = 23486
EXPECTED_COLUMNS = [
    "Clothing ID",
    "Age",
    "Title",
    "Review Text",
    "Rating",
    "Recommended IND",
    "Positive Feedback Count",
    "Division Name",
    "Department Name",
    "Class Name",
]
TABLE_NAMES = [
    "data_quality",
    "rating_distribution",
    "category_summary",
    "sentiment_validation",
    "sentiment_confusion",
    "sentiment_per_class",
    "rating_text_disagreement",
    "lexicon_terms",
    "term_contrast",
    "cluster_selection",
    "theme_summary",
    "theme_terms",
    "theme_by_category",
    "priority_cells",
    "example_reviews",
]

Transport = Callable[[str], bytes]


@dataclass(frozen=True)
class PipelineConfig:
    """Locked analysis parameters; tests shrink them for tiny fixtures."""

    k: int = themes.N_THEMES
    sweep_ks: tuple[int, ...] = themes.SWEEP_KS
    seed: int = themes.SEED
    tfidf_min_df: int = themes.TFIDF_MIN_DF
    tfidf_max_df: float = themes.TFIDF_MAX_DF
    tfidf_max_features: int = themes.TFIDF_MAX_FEATURES
    contrast_min_df: int = themes.TERM_CONTRAST_MIN_DF
    contrast_top_n: int = themes.TERM_CONTRAST_TOP_N
    silhouette_subsample: int = themes.SILHOUETTE_SUBSAMPLE
    expected_rows: int | None = EXPECTED_ROWS
    priority_min_n: int = 100
    thin_cell_n: int = 100
    allow_unlabelled_themes: bool = False


@dataclass(frozen=True)
class DownloadRecord:
    """What was actually fetched, for the provenance record."""

    route: str
    url: str
    raw_bytes: bytes = field(repr=False)
    zip_member: str | None = None

    @property
    def sha256(self) -> str:
        return hashlib.sha256(self.raw_bytes).hexdigest()


def _urllib_transport(url: str) -> bytes:
    request = urllib.request.Request(
        url, headers={"User-Agent": "day54-portfolio-pipeline/1.0"}
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        return bytes(response.read())


def download_raw(
    transport: Transport | None = None,
    sleep: Callable[[float], None] = time.sleep,
) -> DownloadRecord:
    """Locked route order: S3 (<=3 attempts), then Kaggle once.

    The Kaggle fallback fires only on route-1 transport failure, never
    on an assertion failure (assertions run after this returns).
    """
    fetch = transport or _urllib_transport
    last_error: OSError | None = None
    for attempt in range(3):
        try:
            return DownloadRecord(
                route="aws_s3_mirror", url=S3_URL, raw_bytes=fetch(S3_URL)
            )
        except OSError as error:  # transport failure: retry, then fallback
            last_error = error
            if attempt < 2:
                sleep(2.0 * (attempt + 1))
    try:
        payload = fetch(KAGGLE_URL)
    except OSError as error:
        raise RuntimeError(
            f"both download routes failed; S3 error: {last_error!r}; "
            f"Kaggle error: {error!r}. Stop and report (plan section 2.1)."
        ) from error
    if payload[:2] == b"PK":  # zip archive: extract the single CSV member
        with zipfile.ZipFile(io.BytesIO(payload)) as archive:
            members = [n for n in archive.namelist() if n.lower().endswith(".csv")]
            if len(members) != 1:
                raise RuntimeError(
                    f"Kaggle zip has {len(members)} CSV members, expected 1; "
                    "stop and report."
                )
            return DownloadRecord(
                route="kaggle_endpoint",
                url=KAGGLE_URL,
                raw_bytes=archive.read(members[0]),
                zip_member=members[0],
            )
    return DownloadRecord(route="kaggle_endpoint", url=KAGGLE_URL, raw_bytes=payload)


def assert_schema(df: pd.DataFrame, expected_rows: int | None = EXPECTED_ROWS) -> None:
    """Stop-and-report assertions (plan §2.1–2.2). Raises ValueError."""
    missing = [c for c in EXPECTED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"column mismatch, missing columns: {missing}")
    if expected_rows is not None and len(df) != expected_rows:
        raise ValueError(f"row count {len(df)} != expected {expected_rows}")
    ratings = pd.to_numeric(df["Rating"], errors="coerce")
    if ratings.isna().any() or not set(ratings.unique()) <= {1, 2, 3, 4, 5}:
        raise ValueError(f"invalid Rating values: {sorted(ratings.unique())}")
    recommended = pd.to_numeric(df["Recommended IND"], errors="coerce")
    if recommended.isna().any() or not set(recommended.unique()) <= {0, 1}:
        raise ValueError(
            f"invalid Recommended IND values: {sorted(recommended.unique())}"
        )
    empty_share = float(
        df["Review Text"].fillna("").astype(str).str.strip().eq("").mean()
    )
    if empty_share > 0.20:
        raise ValueError(f"empty review text share {empty_share:.3f} > 0.20")
    for column, limit in (
        ("Division Name", 5),
        ("Department Name", 10),
        ("Class Name", 30),
    ):
        distinct = int(df[column].dropna().nunique())
        if distinct > limit:
            raise ValueError(f"{column} has {distinct} distinct values > {limit}")


def _clean_category(series: pd.Series) -> pd.Series:
    cleaned = series.fillna("").astype(str).str.strip()
    cleaned = cleaned.replace({"": "Unknown", "Initmates": "Intimates"})
    return cleaned


def prepare_corpus(df: pd.DataFrame) -> pd.DataFrame:
    """Text corpus with lexicon scores; exclusions counted, never hidden."""
    work = df.copy()
    work["row_index"] = range(len(work))
    work["text"] = work["Review Text"].fillna("").astype(str).str.strip()
    corpus = work[work["text"] != ""].copy()
    corpus["rating"] = pd.to_numeric(corpus["Rating"], errors="coerce").astype(int)
    corpus["recommended"] = pd.to_numeric(
        corpus["Recommended IND"], errors="coerce"
    ).astype(int)
    corpus["age"] = pd.to_numeric(corpus["Age"], errors="coerce")
    corpus["title"] = corpus["Title"].fillna("").astype(str).str.strip()
    corpus["division"] = _clean_category(corpus["Division Name"])
    corpus["department"] = _clean_category(corpus["Department Name"])
    corpus["class_name"] = _clean_category(corpus["Class Name"])
    corpus["band"] = corpus["rating"].map(rating_band)
    results = [score_text(text) for text in corpus["text"]]
    corpus["lexicon_label"] = [r.label for r in results]
    corpus["lexicon_score"] = [r.score for r in results]
    corpus["normalised_score"] = [r.normalised_score for r in results]
    corpus["positive_hits"] = [r.positive_hits for r in results]
    corpus["negative_hits"] = [r.negative_hits for r in results]
    return corpus.reset_index(drop=True)


def _age_band(age: float) -> str:
    if pd.isna(age):
        return "Unknown"
    if 18 <= age <= 29:
        return "18-29"
    if 30 <= age <= 39:
        return "30-39"
    if 40 <= age <= 49:
        return "40-49"
    if 50 <= age <= 59:
        return "50-59"
    if age >= 60:
        return "60+"
    return "Unknown"


def _data_quality_table(df: pd.DataFrame, corpus: pd.DataFrame) -> pd.DataFrame:
    text = df["Review Text"].fillna("").astype(str).str.strip()
    title = df["Title"].fillna("").astype(str).str.strip()
    normalised = corpus["text"].str.lower().str.replace(r"\s+", " ", regex=True)
    dup_frame = pd.DataFrame({"text": normalised, "band": corpus["band"].values})
    group_sizes = dup_frame.groupby("text").size()
    dup_groups = group_sizes[group_sizes > 1]
    conflicting = 0
    if len(dup_groups):
        bands_per_text = dup_frame.groupby("text")["band"].nunique()
        conflicting = int((bands_per_text.loc[dup_groups.index] > 1).sum())
    index_ok = 0
    index_note = "no index column present"
    if "Unnamed: 0" in df.columns:
        index_values = pd.to_numeric(df["Unnamed: 0"], errors="coerce")
        index_ok = int(bool((index_values.values == np.arange(len(df))).all()))
        index_note = (
            "leading index column is a 0-based sequence"
            if index_ok
            else ("leading index column is NOT a 0-based sequence")
        )
    age = pd.to_numeric(df["Age"], errors="coerce")
    feedback = pd.to_numeric(df["Positive Feedback Count"], errors="coerce")
    ratings = pd.to_numeric(df["Rating"], errors="coerce")
    recommended = pd.to_numeric(df["Recommended IND"], errors="coerce")

    def share(mask: pd.Series) -> str:
        return f"{float(mask.mean()):.6f}"

    rows: list[tuple[str, str, str, str]] = [
        ("rows", str(len(df)), str(EXPECTED_ROWS), "all rows in raw CSV"),
        ("columns_named", str(len(EXPECTED_COLUMNS)), "10", "plus index column"),
        ("index_column_is_sequence", str(index_ok), "1", index_note),
        (
            "empty_review_text",
            str(int((text == "").sum())),
            "",
            "excluded from text corpus",
        ),
        (
            "title_only_rows",
            str(int(((text == "") & (title != "")).sum())),
            "",
            "empty body with a title; still excluded from text analysis",
        ),
        ("title_missing", str(int((title == "").sum())), "", "all rows"),
        ("text_corpus_n", str(len(corpus)), "", "non-empty Review Text"),
    ]
    for label, column in (
        ("division", "Division Name"),
        ("department", "Department Name"),
        ("class", "Class Name"),
    ):
        # Count each missing row once: NaN and blank/whitespace are the
        # same rows after fillna, so a single stripped-empty test.
        missing = int((df[column].fillna("").astype(str).str.strip() == "").sum())
        rows.append(
            (f"missing_{label}", str(missing), "", "shown as Unknown in breakdowns")
        )
        rows.append(
            (
                f"{label}_distinct_values",
                str(int(df[column].dropna().nunique())),
                "",
                "raw values before normalisation",
            )
        )
    # The Initmates -> Intimates remap applies to all three category
    # fields (_clean_category); in this file it occurs in Division
    # Name only. Count rows with the value in any field, raw and
    # text-corpus, so the published figure matches the remap.
    category_columns = ["Division Name", "Department Name", "Class Name"]

    def initmates_rows(frame: pd.DataFrame) -> int:
        mask = pd.Series(False, index=frame.index)
        for column in category_columns:
            mask |= frame[column].fillna("").astype(str).str.strip() == "Initmates"
        return int(mask.sum())

    rows += [
        (
            "initmates_rows_remapped",
            str(initmates_rows(df)),
            "",
            (
                "raw rows with Initmates in Division/Department/Class; "
                "-> Intimates in processed/display only"
            ),
        ),
        (
            "initmates_rows_remapped_corpus",
            str(initmates_rows(corpus)),
            "",
            (
                "text-corpus rows with Initmates in Division/Department/Class; "
                "-> Intimates in processed/display only"
            ),
        ),
        (
            "duplicate_text_rows_beyond_first",
            str(int((dup_groups - 1).sum()) if len(dup_groups) else 0),
            "",
            "normalised text; kept, never deduped",
        ),
        ("duplicate_text_groups", str(len(dup_groups)), "", "groups with >1 row"),
        (
            "duplicate_conflicting_band_groups",
            str(conflicting),
            "",
            "duplicate groups spanning rating bands",
        ),
        (
            "rating_4_5_share_all_rows",
            share(ratings.isin([4, 5])),
            "",
            "positivity skew",
        ),
        ("recommended_share_all_rows", share(recommended == 1), "", "positivity skew"),
        ("age_min", f"{float(age.min()):.6f}", "", "self-reported, descriptive only"),
        ("age_max", f"{float(age.max()):.6f}", "", "self-reported, descriptive only"),
        (
            "positive_feedback_max",
            f"{float(feedback.max()):.6f}",
            "",
            "descriptive only, never a feature",
        ),
        (
            "positive_feedback_median",
            f"{float(feedback.median()):.6f}",
            "",
            "descriptive only, never a feature",
        ),
        (
            "distinct_clothing_ids",
            str(int(df["Clothing ID"].nunique())),
            "",
            "never a feature; not in example rows",
        ),
    ]
    table = pd.DataFrame(rows, columns=["metric", "value", "expected", "note"])
    return table.sort_values("metric", kind="mergesort").reset_index(drop=True)


def _rating_distribution(corpus: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for rating in (1, 2, 3, 4, 5):
        subset = corpus[corpus["rating"] == rating]
        rows.append(
            {
                "rating": rating,
                "band": rating_band(rating),
                "n": len(subset),
                "share": len(subset) / len(corpus),
                "pct_recommended": (
                    float(subset["recommended"].mean()) if len(subset) else 0.0
                ),
                "mean_lexicon_score": (
                    float(subset["normalised_score"].mean()) if len(subset) else 0.0
                ),
            }
        )
    return pd.DataFrame(rows)


def _category_summary(corpus: pd.DataFrame, config: PipelineConfig) -> pd.DataFrame:
    frame = corpus.copy()
    frame["age_band"] = frame["age"].map(_age_band)
    rows = []
    for category_type, column in (
        ("division", "division"),
        ("department", "department"),
        ("class", "class_name"),
        ("age_band", "age_band"),
    ):
        for category in sorted(frame[column].unique()):
            subset = frame[frame[column] == category]
            rows.append(
                {
                    "category_type": category_type,
                    "category": category,
                    "n": len(subset),
                    "share": len(subset) / len(corpus),
                    "mean_rating": float(subset["rating"].mean()),
                    "pct_4_5": float(subset["rating"].isin([4, 5]).mean()),
                    "pct_1_2": float(subset["rating"].isin([1, 2]).mean()),
                    "pct_recommended": float(subset["recommended"].mean()),
                    "mean_lexicon_score": float(subset["normalised_score"].mean()),
                    "pct_lexicon_positive": float(
                        (subset["lexicon_label"] == "positive").mean()
                    ),
                    "pct_lexicon_negative": float(
                        (subset["lexicon_label"] == "negative").mean()
                    ),
                    "thin_cell_flag": bool(len(subset) < config.thin_cell_n),
                }
            )
    table = pd.DataFrame(rows)
    return table.sort_values(
        ["category_type", "category"], kind="mergesort"
    ).reset_index(drop=True)


def _validation_tables(
    corpus: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    band_rows = corpus[corpus["band"].isin(["negative", "positive"])]
    sources: dict[str, tuple[list[str], list[str]]] = {
        "rating_band": (
            band_rows["band"].tolist(),
            band_rows["lexicon_label"].tolist(),
        ),
        "recommended": (
            ["positive" if r == 1 else "negative" for r in corpus["recommended"]],
            corpus["lexicon_label"].tolist(),
        ),
    }
    validation_rows, confusion_rows, per_class_rows = [], [], []
    for source in sorted(sources):
        true, predicted = sources[source]
        counts = metrics.confusion_counts(true, predicted)
        validation_rows.append(
            {
                "label_source": source,
                "n": len(true),
                "accuracy": metrics.accuracy(true, predicted),
                "coverage": metrics.coverage(predicted),
                "accuracy_covered": metrics.accuracy_covered(true, predicted),
                "majority_baseline_accuracy": max(
                    metrics.baseline_accuracy(true, "positive"),
                    metrics.baseline_accuracy(true, "negative"),
                ),
                "always_negative_accuracy": metrics.baseline_accuracy(true, "negative"),
                "macro_f1": metrics.macro_f1(true, predicted),
                "balanced_accuracy": metrics.balanced_accuracy(true, predicted),
            }
        )
        for true_label in metrics.CLASSES:
            true_total = sum(counts[(true_label, p)] for p in metrics.PREDICTED_LABELS)
            for predicted_label in metrics.PREDICTED_LABELS:
                n = counts[(true_label, predicted_label)]
                confusion_rows.append(
                    {
                        "label_source": source,
                        "true_label": true_label,
                        "predicted_label": predicted_label,
                        "n": n,
                        "share_of_true": n / true_total if true_total else 0.0,
                    }
                )
        for cls, class_metrics in metrics.per_class_metrics(true, predicted).items():
            per_class_rows.append(
                {
                    "label_source": source,
                    "class": cls,
                    "precision": class_metrics.precision,
                    "recall": class_metrics.recall,
                    "f1": class_metrics.f1,
                    "support": class_metrics.support,
                }
            )
    confusion = pd.DataFrame(confusion_rows).sort_values(
        ["label_source", "true_label", "predicted_label"], kind="mergesort"
    )
    per_class = pd.DataFrame(per_class_rows).sort_values(
        ["label_source", "class"], kind="mergesort"
    )
    return (
        pd.DataFrame(validation_rows).reset_index(drop=True),
        confusion.reset_index(drop=True),
        per_class.reset_index(drop=True),
    )


def _disagreement_table(corpus: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for band in ("mixed", "negative", "positive"):
        for label in ("negative", "neutral", "positive"):
            for recommended in (0, 1):
                subset = corpus[
                    (corpus["band"] == band)
                    & (corpus["lexicon_label"] == label)
                    & (corpus["recommended"] == recommended)
                ]
                rows.append(
                    {
                        "rating_band": band,
                        "lexicon_label": label,
                        "recommended": recommended,
                        "n": len(subset),
                        "share_of_corpus": len(subset) / len(corpus),
                        "mean_normalised_score": (
                            float(subset["normalised_score"].mean())
                            if len(subset)
                            else 0.0
                        ),
                    }
                )
    table = pd.DataFrame(rows)
    return table.sort_values(
        ["rating_band", "lexicon_label", "recommended"], kind="mergesort"
    ).reset_index(drop=True)


def _lexicon_terms_table() -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    for term in sorted(POSITIVE_WORDS):
        rows.append({"term": term, "polarity_or_role": "positive", "weight": 1.0})
    for term in sorted(NEGATIVE_WORDS):
        rows.append({"term": term, "polarity_or_role": "negative", "weight": 1.0})
    for term in sorted(NEGATORS):
        rows.append({"term": term, "polarity_or_role": "negator", "weight": -1.0})
    for term in sorted(INTENSIFIERS):
        rows.append(
            {
                "term": term,
                "polarity_or_role": "intensifier",
                "weight": INTENSIFIER_WEIGHT,
            }
        )
    for term in sorted(DIMINISHERS):
        rows.append(
            {
                "term": term,
                "polarity_or_role": "diminisher",
                "weight": DIMINISHER_WEIGHT,
            }
        )
    table = pd.DataFrame(rows)
    return table.sort_values(
        ["polarity_or_role", "term"], kind="mergesort"
    ).reset_index(drop=True)


def _term_contrast_table(corpus: pd.DataFrame, config: PipelineConfig) -> pd.DataFrame:
    positive_texts = corpus.loc[corpus["band"] == "positive", "text"].tolist()
    negative_texts = corpus.loc[corpus["band"] == "negative", "text"].tolist()
    positive, negative = themes.term_contrast(
        positive_texts,
        negative_texts,
        min_df=config.contrast_min_df,
        top_n=config.contrast_top_n,
    )
    rows = []
    for direction, contrast_rows in (
        ("positive_associated", positive),
        ("negative_associated", negative),
    ):
        for rank, row in enumerate(contrast_rows, start=1):
            rows.append(
                {
                    "direction": direction,
                    "rank": rank,
                    "term": row.term,
                    "log_odds": row.log_odds,
                    "docs_positive_band": row.docs_positive_band,
                    "docs_negative_band": row.docs_negative_band,
                    "share_positive_band": row.share_positive_band,
                    "share_negative_band": row.share_negative_band,
                }
            )
    columns = [
        "direction",
        "rank",
        "term",
        "log_odds",
        "docs_positive_band",
        "docs_negative_band",
        "share_positive_band",
        "share_negative_band",
    ]
    table = pd.DataFrame(rows, columns=columns)
    return table.sort_values(["direction", "rank"], kind="mergesort").reset_index(
        drop=True
    )


def _cluster_selection_table(
    fit: themes.ThemeFit, config: PipelineConfig
) -> pd.DataFrame:
    n = fit.matrix.shape[0]
    subsample_n = min(config.silhouette_subsample, n)
    rng = np.random.default_rng(config.seed)
    indices = np.sort(rng.choice(n, size=subsample_n, replace=False))
    rows = []
    for k in config.sweep_ks:
        if k == config.k:
            labels, inertia = fit.labels, fit.inertia
        else:
            labels, inertia = themes.fit_kmeans_on_matrix(fit.matrix, k, config.seed)
        shares = np.bincount(labels, minlength=int(labels.max()) + 1) / n
        shares = shares[shares > 0]
        subsample_labels = labels[indices]
        if 1 < len(np.unique(subsample_labels)) < subsample_n:
            silhouette = float(
                silhouette_score(fit.matrix[indices], subsample_labels, metric="cosine")
            )
        else:
            silhouette = 0.0
        rows.append(
            {
                "k": k,
                "inertia": inertia,
                "silhouette_subsample": silhouette,
                "silhouette_n": subsample_n,
                "min_cluster_share": float(shares.min()),
                "max_cluster_share": float(shares.max()),
                "selected": bool(k == config.k),
            }
        )
    return pd.DataFrame(rows).sort_values("k", kind="mergesort").reset_index(drop=True)


def _theme_label(theme_id: int, config: PipelineConfig) -> str:
    if theme_id in themes.THEME_LABELS:
        return themes.THEME_LABELS[theme_id]
    if config.allow_unlabelled_themes:
        return f"Theme {theme_id} (unlabelled)"
    raise ValueError(
        f"theme {theme_id} has no THEME_LABELS entry; author labels in "
        "src/themes.py (two-pass step, plan section 4.3) and re-run"
    )


def _theme_tables(
    corpus: pd.DataFrame, fit: themes.ThemeFit, config: PipelineConfig
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    frame = corpus.copy()
    frame["theme_id"] = fit.labels
    terms_per_theme = themes.top_terms(fit.centroids, fit.feature_names, n_terms=10)
    summary_rows, term_rows = [], []
    for theme_id in range(1, config.k + 1):
        subset = frame[frame["theme_id"] == theme_id]
        summary_rows.append(
            {
                "theme_id": theme_id,
                "theme_label": _theme_label(theme_id, config),
                "n": len(subset),
                "share": len(subset) / len(frame),
                "mean_rating": float(subset["rating"].mean()),
                "pct_4_5": float(subset["rating"].isin([4, 5]).mean()),
                "pct_3": float((subset["rating"] == 3).mean()),
                "pct_1_2": float(subset["rating"].isin([1, 2]).mean()),
                "pct_recommended": float(subset["recommended"].mean()),
                "pct_lexicon_positive": float(
                    (subset["lexicon_label"] == "positive").mean()
                ),
                "pct_lexicon_negative": float(
                    (subset["lexicon_label"] == "negative").mean()
                ),
                "pct_lexicon_neutral": float(
                    (subset["lexicon_label"] == "neutral").mean()
                ),
                "mean_normalised_score": float(subset["normalised_score"].mean()),
                "top_terms": "; ".join(
                    term for term, _ in terms_per_theme[theme_id - 1][:5]
                ),
            }
        )
        for rank, (term, weight) in enumerate(terms_per_theme[theme_id - 1], start=1):
            term_rows.append(
                {
                    "theme_id": theme_id,
                    "rank": rank,
                    "term": term,
                    "centroid_weight": weight,
                }
            )
    by_category_rows = []
    for category_type, column in (
        ("division", "division"),
        ("department", "department"),
        ("class", "class_name"),
    ):
        category_totals = frame[column].value_counts()
        for (theme_id, category), subset in frame.groupby(
            ["theme_id", column], sort=True
        ):
            theme_n = int((frame["theme_id"] == theme_id).sum())
            by_category_rows.append(
                {
                    "theme_id": int(theme_id),
                    "category_type": category_type,
                    "category": category,
                    "n": len(subset),
                    "share_within_category": len(subset)
                    / int(category_totals[category]),
                    "share_within_theme": len(subset) / theme_n,
                    "mean_rating": float(subset["rating"].mean()),
                    "pct_recommended": float(subset["recommended"].mean()),
                    "pct_1_2": float(subset["rating"].isin([1, 2]).mean()),
                    "thin_cell_flag": bool(len(subset) < config.thin_cell_n),
                }
            )
    by_category = pd.DataFrame(by_category_rows).sort_values(
        ["theme_id", "category_type", "category"], kind="mergesort"
    )
    priority_rows = []
    cells = []
    for (theme_id, department), subset in frame.groupby(
        ["theme_id", "department"], sort=True
    ):
        if len(subset) < config.priority_min_n:
            continue
        cells.append(
            {
                "theme_id": int(theme_id),
                "theme_label": _theme_label(int(theme_id), config),
                "department": department,
                "n": len(subset),
                "mean_rating": float(subset["rating"].mean()),
                "pct_1_2": float(subset["rating"].isin([1, 2]).mean()),
                "pct_recommended": float(subset["recommended"].mean()),
                "pct_lexicon_negative": float(
                    (subset["lexicon_label"] == "negative").mean()
                ),
            }
        )
    concern = sorted(
        cells,
        key=lambda c: (
            -c["pct_1_2"],
            c["mean_rating"],
            -c["n"],
            c["theme_id"],
            c["department"],
        ),
    )[:10]
    strength = sorted(
        cells,
        key=lambda c: (
            -c["pct_recommended"],
            -c["mean_rating"],
            -c["n"],
            c["theme_id"],
            c["department"],
        ),
    )[:10]
    for direction, selected in (("concern", concern), ("strength", strength)):
        for rank, cell in enumerate(selected, start=1):
            priority_rows.append({"direction": direction, "rank": rank, **cell})
    priority_columns = [
        "direction",
        "rank",
        "theme_id",
        "theme_label",
        "department",
        "n",
        "mean_rating",
        "pct_1_2",
        "pct_recommended",
        "pct_lexicon_negative",
    ]
    priority = pd.DataFrame(priority_rows, columns=priority_columns).sort_values(
        ["direction", "rank"], kind="mergesort"
    )
    return (
        pd.DataFrame(summary_rows),
        pd.DataFrame(term_rows),
        by_category.reset_index(drop=True),
        priority.reset_index(drop=True),
    )


def _example_reviews_table(
    corpus: pd.DataFrame, fit: themes.ThemeFit, config: PipelineConfig
) -> pd.DataFrame:
    frame = corpus.copy()
    frame["theme_id"] = fit.labels
    frame["centroid_distance"] = themes.cosine_distances_to_centroids(fit)
    chosen: list[tuple[str, pd.Series]] = []

    def closest(subset: pd.DataFrame, excluded: set[int]) -> pd.Series | None:
        candidates = subset[~subset["row_index"].isin(excluded)].sort_values(
            ["centroid_distance", "row_index"], kind="mergesort"
        )
        return None if candidates.empty else candidates.iloc[0]

    for theme_id in range(1, config.k + 1):
        subset = frame[frame["theme_id"] == theme_id]
        excluded: set[int] = set()
        for reason, pool in (
            ("theme_typical", subset),
            ("theme_positive_example", subset[subset["rating"].isin([4, 5])]),
            ("theme_negative_example", subset[subset["rating"].isin([1, 2])]),
        ):
            row = closest(pool, excluded)
            if row is not None:
                chosen.append((reason, row))
                excluded.add(int(row["row_index"]))
    high = frame[frame["rating"] == 5].sort_values(
        ["normalised_score", "row_index"], kind="mergesort"
    )
    for _, row in high.head(3).iterrows():
        chosen.append(("disagreement_high_rating_negative_text", row))
    low = frame[frame["rating"] == 1].sort_values(
        ["normalised_score", "row_index"],
        ascending=[False, True],
        kind="mergesort",
    )
    for _, row in low.head(3).iterrows():
        chosen.append(("disagreement_low_rating_positive_text", row))
    rows = []
    for reason, row in chosen:
        text, truncated = themes.truncate(str(row["text"]), 240)
        title, _ = themes.truncate(str(row["title"]), 80)
        rows.append(
            {
                "selection_reason": reason,
                "theme_id": int(row["theme_id"]),
                "row_index": int(row["row_index"]),
                "rating": int(row["rating"]),
                "recommended": int(row["recommended"]),
                "department": row["department"],
                "class": row["class_name"],
                "lexicon_label": row["lexicon_label"],
                "normalised_score": float(row["normalised_score"]),
                "title_truncated": title,
                "review_text_truncated": text,
                "text_truncated_flag": bool(truncated),
            }
        )
    table = pd.DataFrame(rows)
    return table.sort_values(
        ["selection_reason", "theme_id", "row_index"], kind="mergesort"
    ).reset_index(drop=True)


def build_tables(
    df: pd.DataFrame, config: PipelineConfig | None = None
) -> tuple[dict[str, pd.DataFrame], dict[str, Any]]:
    """Build all 15 processed tables from a raw frame (assertions first)."""
    cfg = config or PipelineConfig()
    assert_schema(df, expected_rows=cfg.expected_rows)
    corpus = prepare_corpus(df)
    fit = themes.fit_themes(
        corpus["text"].tolist(),
        k=cfg.k,
        seed=cfg.seed,
        min_df=cfg.tfidf_min_df,
        max_df=cfg.tfidf_max_df,
        max_features=cfg.tfidf_max_features,
    )
    validation, confusion, per_class = _validation_tables(corpus)
    theme_summary, theme_terms, theme_by_category, priority = _theme_tables(
        corpus, fit, cfg
    )
    tables = {
        "data_quality": _data_quality_table(df, corpus),
        "rating_distribution": _rating_distribution(corpus),
        "category_summary": _category_summary(corpus, cfg),
        "sentiment_validation": validation,
        "sentiment_confusion": confusion,
        "sentiment_per_class": per_class,
        "rating_text_disagreement": _disagreement_table(corpus),
        "lexicon_terms": _lexicon_terms_table(),
        "term_contrast": _term_contrast_table(corpus, cfg),
        "cluster_selection": _cluster_selection_table(fit, cfg),
        "theme_summary": theme_summary,
        "theme_terms": theme_terms,
        "theme_by_category": theme_by_category,
        "priority_cells": priority,
        "example_reviews": _example_reviews_table(corpus, fit, cfg),
    }
    meta: dict[str, Any] = {
        "seed": cfg.seed,
        "corpus_n": len(corpus),
        "tfidf": {
            "ngram_range": [1, 2],
            "min_df": cfg.tfidf_min_df,
            "max_df": cfg.tfidf_max_df,
            "max_features": cfg.tfidf_max_features,
            "sublinear_tf": True,
            "norm": "l2",
            "vocabulary_size": len(fit.feature_names),
        },
        "kmeans": {"k": cfg.k, "n_init": 10, "max_iter": 300, "init": "k-means++"},
        "lexicon_sizes": {
            "positive": len(POSITIVE_WORDS),
            "negative": len(NEGATIVE_WORDS),
            "negators": len(NEGATORS),
            "intensifiers": len(INTENSIFIERS),
            "diminishers": len(DIMINISHERS),
        },
        "rating_bands": "1-2 negative, 3 mixed, 4-5 positive",
        "theme_labels": {
            str(theme_id): _theme_label(theme_id, cfg)
            for theme_id in range(1, cfg.k + 1)
        },
    }
    return tables, meta


def write_tables(tables: dict[str, pd.DataFrame], processed_dir: Path) -> list[Path]:
    """Write the 15 CSVs deterministically (floats 6 dp, LF endings)."""
    processed_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for name in TABLE_NAMES:
        path = processed_dir / f"{name}.csv"
        tables[name].to_csv(path, index=False, float_format="%.6f", lineterminator="\n")
        written.append(path)
    return written


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _read_pin(data_source_path: Path) -> dict[str, Any] | None:
    if not data_source_path.exists():
        return None
    return dict(json.loads(data_source_path.read_text(encoding="utf-8")))


def _write_data_source(
    data_source_path: Path,
    record: DownloadRecord | None,
    df: pd.DataFrame,
    meta: dict[str, Any] | None,
) -> None:
    existing = _read_pin(data_source_path) or {}
    payload: dict[str, Any] = {
        "dataset": "Women's E-Commerce Clothing Reviews",
        "citation": (
            "Women's E-Commerce Clothing Reviews (Kaggle, nicapotato, v1, "
            "2018), CC0: Public Domain, " + RECORD_URL
        ),
        "licence": "CC0: Public Domain",
        "record_url": RECORD_URL,
        "synthetic": False,
    }
    if record is not None:
        payload.update(
            {
                "download_route": record.route,
                "download_url": record.url,
                "download_date": date.today().isoformat(),
                "zip_member": record.zip_member,
                "raw_csv": "data/raw/womens_clothing_reviews.csv",
                "raw_csv_bytes": len(record.raw_bytes),
                "raw_csv_sha256": record.sha256,
            }
        )
    else:  # preserve the live-fetched download record exactly
        for key in (
            "download_route",
            "download_url",
            "download_date",
            "zip_member",
            "raw_csv",
            "raw_csv_bytes",
            "raw_csv_sha256",
        ):
            if key in existing:
                payload[key] = existing[key]
    payload["rows"] = len(df)
    payload["columns"] = len(EXPECTED_COLUMNS)
    if meta is not None:
        payload["model_meta"] = meta
    elif "model_meta" in existing:
        payload["model_meta"] = existing["model_meta"]
    data_source_path.parent.mkdir(parents=True, exist_ok=True)
    data_source_path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def run(
    mode: str = "default",
    raw_path: Path = RAW_PATH,
    processed_dir: Path = PROCESSED_DIR,
    data_source_path: Path = DATA_SOURCE_JSON,
    config: PipelineConfig | None = None,
    transport: Transport | None = None,
) -> dict[str, pd.DataFrame]:
    """Pipeline modes (plan §5): default cache-or-fetch, offline, fetch."""
    pin = _read_pin(data_source_path)
    pinned_sha = pin.get("raw_csv_sha256") if pin else None
    record: DownloadRecord | None = None
    if mode == "offline":
        if not raw_path.exists():
            raise FileNotFoundError(
                f"--offline requires cached raw CSV at {raw_path}; "
                "run without --offline to fetch"
            )
        if pinned_sha and _sha256_file(raw_path) != pinned_sha:
            raise ValueError("cached raw CSV hash differs from the pinned SHA-256")
    elif mode == "fetch" or not raw_path.exists():
        record = download_raw(transport=transport)
        if pinned_sha and record.sha256 != pinned_sha:
            raise ValueError(
                "fresh download hash differs from the pinned SHA-256 "
                f"({record.sha256} != {pinned_sha}); stop and report, "
                "pin not overwritten"
            )
        raw_path.parent.mkdir(parents=True, exist_ok=True)
        raw_path.write_bytes(record.raw_bytes)
    else:  # default with cache present
        if pinned_sha and _sha256_file(raw_path) != pinned_sha:
            raise ValueError("cached raw CSV hash differs from the pinned SHA-256")
    df = pd.read_csv(raw_path, low_memory=False)
    if record is not None:
        # Pin provenance immediately after fetch, before any later failure.
        assert_schema(df, expected_rows=(config or PipelineConfig()).expected_rows)
        _write_data_source(data_source_path, record, df, meta=None)
    tables, meta = build_tables(df, config)
    write_tables(tables, processed_dir)
    if mode != "offline":
        # Update model_meta; download fields preserved unless just fetched.
        _write_data_source(data_source_path, record, df, meta=meta)
    return tables


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", "--use-cache", action="store_true", dest="offline")
    parser.add_argument("--fetch", action="store_true")
    args = parser.parse_args(argv)
    mode = "offline" if args.offline else "fetch" if args.fetch else "default"
    try:
        tables = run(mode=mode)
    except (FileNotFoundError, ValueError, RuntimeError) as error:
        print(f"STOP: {error}", file=sys.stderr)
        return 1
    quality = tables["data_quality"].set_index("metric")["value"]
    print(
        f"rows={quality['rows']} corpus_n={quality['text_corpus_n']} "
        f"tables={len(tables)} mode={mode}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
