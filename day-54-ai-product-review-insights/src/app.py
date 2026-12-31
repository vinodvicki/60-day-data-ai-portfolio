"""Streamlit theme explorer: committed processed tables only (plan §6).

No raw text, no refit, no live scoring of pasted text, no external
calls. Filters use precomputed tables only, so category and rating
band cannot be cross-filtered beyond what the tables carry — that
scope is stated on the explorer tab. One anonymised women's-clothing
retailer, Kaggle CC0 snapshot uploaded 2018, no review dates: themes
describe these reviews, not current products or the clothing market.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
CHARTS_DIR = PROJECT_ROOT / "outputs" / "charts"
DATA_SOURCE_JSON = PROJECT_ROOT / "data" / "data_source.json"

TABLES = [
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

CAVEAT = (
    "One anonymised women's-clothing retailer, Kaggle CC0 snapshot "
    "uploaded 2018, no review dates, self-selected reviewers. Themes "
    "describe these reviews only — not current products, not the "
    "clothing market, not non-reviewing customers. Not production."
)


def load_tables(processed_dir: Path = PROCESSED_DIR) -> dict[str, pd.DataFrame]:
    """Load committed processed CSVs (headless-testable)."""
    return {name: pd.read_csv(processed_dir / f"{name}.csv") for name in TABLES}


def load_data_source(path: Path = DATA_SOURCE_JSON) -> dict[str, Any]:
    """Load the provenance record."""
    return dict(json.loads(path.read_text(encoding="utf-8")))


def themes_for_category(
    tables: dict[str, pd.DataFrame], category_type: str, category: str
) -> pd.DataFrame:
    """Themes ranked by share within one category (precomputed table)."""
    frame = tables["theme_by_category"]
    subset = frame[
        (frame["category_type"] == category_type) & (frame["category"] == category)
    ].copy()
    labels = tables["theme_summary"][["theme_id", "theme_label"]]
    subset = subset.merge(labels, on="theme_id", how="left")
    return subset.sort_values(
        ["share_within_category", "theme_id"],
        ascending=[False, True],
        kind="mergesort",
    ).reset_index(drop=True)


def theme_examples(tables: dict[str, pd.DataFrame], theme_id: int) -> pd.DataFrame:
    """Capped example reviews for one theme (typical/positive/negative)."""
    frame = tables["example_reviews"]
    subset = frame[
        (frame["theme_id"] == theme_id)
        & (frame["selection_reason"].str.startswith("theme_"))
    ]
    return subset.sort_values("selection_reason", kind="mergesort").reset_index(
        drop=True
    )


def _kpi_row(tables: dict[str, pd.DataFrame], source: dict[str, Any]) -> None:
    quality = tables["data_quality"].set_index("metric")["value"]
    validation = tables["sentiment_validation"].set_index("label_source")
    rating = tables["rating_distribution"]
    cluster = tables["cluster_selection"].set_index("k")
    pct_4_5 = float(rating.loc[rating["rating"].isin([4, 5]), "share"].sum())
    band = validation.loc["rating_band"]
    columns = st.columns(6)
    columns[0].metric("Reviews", f"{int(quality['rows']):,}")
    columns[1].metric("Text corpus", f"{int(quality['text_corpus_n']):,}")
    columns[2].metric("4-5 star share", f"{pct_4_5:.1%}")
    columns[3].metric(
        "Recommended (all rows)", f"{float(quality['recommended_share_all_rows']):.1%}"
    )
    columns[4].metric(
        "Lexicon acc. vs always-positive",
        f"{band['accuracy']:.3f} / {band['majority_baseline_accuracy']:.3f}",
    )
    columns[5].metric(
        "Themes k=10 silhouette", f"{cluster.loc[10, 'silhouette_subsample']:.3f}"
    )
    st.caption(
        f"Source: {source.get('citation', '')} Download route: "
        f"{source.get('download_route', 'not shown')}; raw CSV gitignored, "
        "SHA-256 pinned in data/data_source.json."
    )


def _theme_explorer(tables: dict[str, pd.DataFrame]) -> None:
    st.subheader("Theme explorer")
    st.info(
        "Filter scope: precomputed tables only. Category and theme "
        "filters read theme_by_category.csv / theme_summary.csv; "
        "category x rating-band cross-filtering beyond those tables "
        "is not offered (no fake cross-filtering, no refit)."
    )
    by_category = tables["theme_by_category"]
    category_type = st.selectbox(
        "Category type", ["department", "division", "class"], index=0
    )
    categories = sorted(
        by_category.loc[by_category["category_type"] == category_type, "category"]
        .unique()
        .tolist()
    )
    category = st.selectbox("Category", categories)
    ranked = themes_for_category(tables, category_type, category)
    st.write(f"Themes within {category_type} = {category} (thin cells flagged):")
    st.dataframe(
        ranked[
            [
                "theme_id",
                "theme_label",
                "n",
                "share_within_category",
                "mean_rating",
                "pct_recommended",
                "pct_1_2",
                "thin_cell_flag",
            ]
        ],
        hide_index=True,
    )
    summary = tables["theme_summary"]
    theme_id = int(
        st.selectbox(
            "Theme",
            summary["theme_id"].tolist(),
            format_func=lambda value: (
                f"T{value}: "
                f"{summary.loc[summary['theme_id'] == value, 'theme_label'].iloc[0]}"
            ),
        )
    )
    theme = summary[summary["theme_id"] == theme_id].iloc[0]
    st.write(
        f"**T{theme_id} {theme['theme_label']}** — n={int(theme['n']):,} "
        f"({theme['share']:.1%} of corpus), mean rating "
        f"{theme['mean_rating']:.2f}, {theme['pct_recommended']:.1%} "
        f"recommended, {theme['pct_1_2']:.1%} rated 1-2 star. Theme "
        "labels are interpretive names justified by top terms + "
        "examples, not discovered truths."
    )
    terms = tables["theme_terms"]
    st.write("Top 10 terms:")
    st.dataframe(
        terms[terms["theme_id"] == theme_id][["rank", "term", "centroid_weight"]],
        hide_index=True,
    )
    st.write("Category split (thin cells n<100 flagged):")
    split = by_category[by_category["theme_id"] == theme_id]
    st.dataframe(split, hide_index=True)
    st.write("Example reviews (capped at 240 chars, no Age/Clothing ID):")
    for _, row in theme_examples(tables, theme_id).iterrows():
        st.write(
            f"- [{row['selection_reason']}] {int(row['rating'])} star, "
            f"{row['department']}/{row['class']}: {row['review_text_truncated']}"
        )
    chart = CHARTS_DIR / "03_theme_landscape.png"
    if chart.exists():
        st.image(str(chart), caption="Theme landscape (theme_summary.csv)")


def _sentiment_tab(tables: dict[str, pd.DataFrame]) -> None:
    st.subheader("Sentiment validation")
    st.write(
        "Transparent lexicon baseline, authored before validation and "
        "never tuned against the rating labels. Neutral predictions "
        "count as incorrect; coverage and the majority baseline sit "
        "beside every accuracy. Sentiment is not product quality."
    )
    st.dataframe(tables["sentiment_validation"], hide_index=True)
    st.dataframe(tables["sentiment_confusion"], hide_index=True)
    st.dataframe(tables["sentiment_per_class"], hide_index=True)
    st.write("Rating band x lexicon label x recommended (incl. 3-star mixed):")
    st.dataframe(tables["rating_text_disagreement"], hide_index=True)
    lexicon = tables["lexicon_terms"]
    sizes = lexicon["polarity_or_role"].value_counts().to_dict()
    st.write(
        f"Lexicon sizes: {sizes}. Full word lists in "
        "data/processed/lexicon_terms.csv; no recommend* word is in "
        "the lexicon."
    )
    chart = CHARTS_DIR / "02_sentiment_validation.png"
    if chart.exists():
        st.image(str(chart), caption="Confusion heatmap (sentiment_confusion.csv)")


def _categories_tab(tables: dict[str, pd.DataFrame]) -> None:
    st.subheader("Categories and priority cells")
    st.write(
        "Priority cells are theme x department with n>=100 only; thin "
        "cells (n<100) are flagged and never headline a finding."
    )
    st.dataframe(tables["category_summary"], hide_index=True)
    chart = CHARTS_DIR / "05_department_theme_heatmap.png"
    if chart.exists():
        st.image(str(chart), caption="Department x theme (theme_by_category.csv)")
    st.write("Concern cells (highest 1-2 star share):")
    priority = tables["priority_cells"]
    st.dataframe(priority[priority["direction"] == "concern"], hide_index=True)
    st.write("Strength cells (highest % recommended):")
    st.dataframe(priority[priority["direction"] == "strength"], hide_index=True)


def _action_tab(tables: dict[str, pd.DataFrame]) -> None:
    st.subheader("Action findings")
    st.write(
        "Each authored finding follows evidence -> suggested action -> "
        "caveat, tied to a counted priority cell or term contrast, "
        "with no causal, revenue, returns or churn claim. The authored "
        "findings live in outputs/insights_summary.md (not duplicated "
        "here, so the text cannot drift); the evidence table is below."
    )
    st.dataframe(tables["priority_cells"], hide_index=True)
    st.dataframe(tables["term_contrast"], hide_index=True)


def _methods_tab(tables: dict[str, pd.DataFrame], source: dict[str, Any]) -> None:
    st.subheader("Methods and caveats")
    st.write(CAVEAT)
    st.write(
        "Roadmap deviation: UCI Online Retail has no review text or "
        "ratings, so this day uses Women's E-Commerce Clothing Reviews "
        "(Kaggle nicapotato v1, 2018, CC0: Public Domain). The CC0 "
        "grant is the uploader's over anonymised data from an unnamed "
        "retailer ('Anonymous but real source'); the AWS S3 mirror was "
        "the download route and mirror byte-identity to Kaggle v1 is "
        "unverified beyond row/schema assertions and the pinned hash."
    )
    st.write(
        "Deny-list: text features come from Review Text only. Rating, "
        "Recommended IND, Positive Feedback Count, Title, Age, "
        "Clothing ID and categories are never features. TF-IDF 1-2 "
        "grams (min_df 5, max_df 0.40, 4000 features, sublinear, L2), "
        "joint KMeans k=10 locked a priori, seed 42. Themes are "
        "descriptive constructs; the silhouette is reported as "
        "measured. Full method in docs/methods_and_caveats.md."
    )
    st.dataframe(tables["cluster_selection"], hide_index=True)
    st.dataframe(tables["data_quality"], hide_index=True)
    st.json(source.get("model_meta", {}))


def main() -> None:
    st.set_page_config(page_title="Day 54 — AI Product Review Insights", layout="wide")
    st.title("Day 54 — AI Product Review Insights")
    st.warning(CAVEAT)
    tables = load_tables()
    source = load_data_source()
    _kpi_row(tables, source)
    tabs = st.tabs(
        [
            "Theme explorer",
            "Sentiment validation",
            "Categories & priority cells",
            "Action findings",
            "Methods & caveats",
        ]
    )
    with tabs[0]:
        _theme_explorer(tables)
    with tabs[1]:
        _sentiment_tab(tables)
    with tabs[2]:
        _categories_tab(tables)
    with tabs[3]:
        _action_tab(tables)
    with tabs[4]:
        _methods_tab(tables, source)


if __name__ == "__main__":
    main()
