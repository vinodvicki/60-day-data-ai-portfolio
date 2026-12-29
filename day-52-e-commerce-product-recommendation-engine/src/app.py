"""Streamlit demo: committed tables only, test-train-fitted models.

Models were fitted on data before 2010-10-01 (the test-train window
that produced the holdout metrics). No live scoring is claimed.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
CHARTS_DIR = PROJECT_ROOT / "outputs" / "charts"

TABLES = [
    "data_quality",
    "basket_summary",
    "split_summary",
    "item_catalogue",
    "validation_tuning",
    "model_metrics",
    "segment_metrics",
    "bootstrap_ci",
    "cold_start_summary",
    "demo_recommendations",
    "related_items",
    "model_meta",
]


def load_tables(processed_dir: Path = PROCESSED_DIR) -> dict[str, pd.DataFrame]:
    """Load committed processed CSVs (headless-testable)."""
    return {
        name: pd.read_csv(processed_dir / f"{name}.csv", dtype={"customer_id": str})
        for name in TABLES
    }


def headline(tables: dict[str, pd.DataFrame]) -> dict[str, float]:
    """Headline test P@10 per model, primary slice."""
    metrics = tables["model_metrics"]
    part = metrics[
        (metrics["split"] == "test")
        & (metrics["slice"] == "primary")
        & (metrics["k"] == 10)
    ]
    return {
        str(row["model"]): float(row["precision_at_k"]) for _, row in part.iterrows()
    }


def main() -> None:
    st.set_page_config(page_title="Day 52 — Recommendation Engine", layout="wide")
    tables = load_tables()
    st.title("E-commerce Product Recommendation Engine")
    st.caption(
        "Models fitted on data before 2010-10-01. Cohort: Online Retail II "
        "(UCI 502) sheet Year 2009-2010 before 2010-12-01 only — zero "
        "overlap with Days 10-12. Wholesale reorder prediction, offline "
        "validation only; not online uplift and not a production system."
    )
    scores = headline(tables)
    split = tables["split_summary"]
    test_row = split[split["split"] == "test"].iloc[0]
    cols = st.columns(4)
    cols[0].metric(
        "Eligible test customers", f"{int(test_row['eligible_customers']):,}"
    )
    cols[1].metric("Train items", f"{int(test_row['train_items']):,}")
    cols[2].metric("Popularity P@10", f"{scores.get('popularity', 0):.4f}")
    best_model = max(scores, key=lambda name: scores[name])
    cols[3].metric(f"Best P@10 ({best_model})", f"{scores[best_model]:.4f}")

    tab_demo, tab_related, tab_validation, tab_data, tab_methods = st.tabs(
        [
            "Recommendations demo",
            "Related items",
            "Offline validation",
            "Data & cold start",
            "Methods & caveats",
        ]
    )

    with tab_demo:
        demo = tables["demo_recommendations"]
        customers = sorted(c for c in demo["customer_id"].unique() if c != "cold_start")
        choice = st.selectbox("Sampled eligible customer", customers)
        part = demo[demo["customer_id"] == choice]
        model_cols = st.columns(3)
        for column, model_name in zip(
            model_cols, ["popularity", "item_item", "als"], strict=False
        ):
            with column:
                st.subheader(model_name)
                st.dataframe(
                    part[part["model"] == model_name][
                        ["rank", "stock_code", "description", "score"]
                    ],
                    hide_index=True,
                )
        st.subheader("Cold-start fallback (new customer)")
        st.caption("Train-popularity top-10, labelled as fallback.")
        st.dataframe(
            demo[demo["customer_id"] == "cold_start"][
                ["rank", "stock_code", "description", "score"]
            ],
            hide_index=True,
        )

    with tab_related:
        related = tables["related_items"]
        sources = sorted(related["source_stock_code"].unique())
        source = st.selectbox("Top-50 popular item", sources)
        part = related[related["source_stock_code"] == source]
        jaccard = float(part["jaccard_at_10"].iloc[0])
        st.metric("CF vs TF-IDF Jaccard@10", f"{jaccard:.3f}")
        left, right = st.columns(2)
        with left:
            st.subheader("Item-item CF neighbours")
            st.dataframe(
                part[part["method"] == "item_item_cf"][
                    ["rank", "stock_code", "description", "similarity"]
                ],
                hide_index=True,
            )
        with right:
            st.subheader("Description TF-IDF neighbours (new-item path)")
            st.dataframe(
                part[part["method"] == "tfidf_content"][
                    ["rank", "stock_code", "description", "similarity"]
                ],
                hide_index=True,
            )

    with tab_validation:
        st.write(
            "Validation: train before 2010-08-01, first basket in "
            "[2010-08-01, 2010-10-01). Test: train before 2010-10-01, "
            "first basket in [2010-10-01, 2010-12-01). Tuning used "
            "validation P@10 only; test was evaluated once. Primary "
            "slice includes repeats; new-item slice is discovery only. "
            "Oct-Nov is pre-Christmas gift-ware seasonality."
        )
        st.dataframe(tables["model_metrics"], hide_index=True)
        st.dataframe(tables["segment_metrics"], hide_index=True)
        st.dataframe(tables["bootstrap_ci"], hide_index=True)
        st.dataframe(tables["validation_tuning"], hide_index=True)
        for chart in (
            "02_model_comparison_precision_at_k.png",
            "03_performance_by_history_segment.png",
            "04_coverage_vs_precision.png",
        ):
            st.image(str(CHARTS_DIR / chart))

    with tab_data:
        st.dataframe(tables["data_quality"], hide_index=True)
        st.dataframe(tables["basket_summary"], hide_index=True)
        st.dataframe(tables["split_summary"], hide_index=True)
        st.dataframe(tables["cold_start_summary"], hide_index=True)
        st.image(str(CHARTS_DIR / "01_basket_and_popularity_concentration.png"))
        st.image(str(CHARTS_DIR / "05_relevant_basket_composition_and_cold_start.png"))

    with tab_methods:
        st.markdown("""
**Source.** Chen, D. (2012). Online Retail II [Dataset]. UCI Machine
Learning Repository. https://doi.org/10.24432/C5CG6D — CC BY 4.0
(data licence; code is MIT).

**Cohort restriction.** Only sheet `Year 2009-2010` with
`InvoiceDate < 2010-12-01`, so no transaction overlaps Days 10-12.
The full 502 second sheet is essentially the Days 10-12 year.

**Caveats.** One UK gift-ware retailer, mostly wholesalers with large
baskets: this is next-basket reorder prediction, not storefront
browsing. Purchase is not preference — no ratings, clicks, views,
exposure or stock-out data; unpurchased does not mean disliked.
Anonymous lines are excluded, so results cover identified customers
only. Offline precision@k is not online uplift: no A/B test, no
position bias, no revenue claim. 2009-2010 data is not current.

**Models.** Popularity (distinct train customers), item-item CF
(cosine + co-occurrence shrinkage), own-code implicit ALS
(confidence-weighted), description TF-IDF for new items. A real
deployment would need exposure logging, online A/B testing, stock
awareness and freshness handling.
""")
        st.dataframe(tables["model_meta"], hide_index=True)


if __name__ == "__main__":
    main()
