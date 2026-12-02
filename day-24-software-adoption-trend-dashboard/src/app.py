"""Day 24 — Streamlit language/framework trend explorer.

Reads the processed CSVs and chart PNGs only — never the live API.
Run: ``streamlit run src/app.py`` from the day folder.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

if __package__ in (None, ""):
    # Allow running as a script: ``streamlit run src/app.py`` from the
    # day folder (the script's own directory is on sys.path, not the
    # day folder, so ``src.*`` would otherwise fail to import).
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.clustering import build_features, pca_2d

ATTRIBUTION = (
    "Data: GitHub REST API (https://api.github.com), fetched 2026-12-01. "
    "Repository metadata © the respective project owners; GitHub and the "
    "GitHub logo are trademarks of GitHub, Inc."
)

LIMITATIONS: list[str] = [
    (
        "Search caps pagination at 1,000 per query; total_count is an estimate — "
        "counts are a black-box total, never a sampled list."
    ),
    (
        "Unauthenticated rate limits (60 core/hr, 10 search/min) and a shared "
        "egress IP — the committed CSVs are the frozen record."
    ),
    (
        "Language is GitHub's Linguist heuristic — primary-language counts, "
        "not uses-language counts."
    ),
    (
        "Framework identity via self-reported topics is inconsistent — framework "
        "counts are lower bounds with uneven coverage (Vue) and are NOT "
        "comparable in level to language counts."
    ),
    (
        "Survivorship bias — deleted repos are invisible, so historical windows "
        "undercount and YoY growth rates are upper bounds on true creation growth."
    ),
    "Stars are a popularity proxy, not adoption.",
    (
        "2023–2025 windows describe recent creation flow, not the installed "
        "base — charts are labelled 'new repos created per year', never "
        "'total repos' or 'market share'."
    ),
    (
        "Per-item top-10-repo medians are out of scope — flagship health is a "
        "single-repo view per item."
    ),
    (
        "The NLP corpus is release notes, not code or discussion — top terms "
        "describe what maintainers announce, and corpus sizes are shown "
        "beside the terms."
    ),
]

CLUSTER_COLORS: dict[int, str] = {0: "#1f77b4", 1: "#d62728", 2: "#2ca02c"}


def project_root() -> Path:
    """Day folder root (parent of ``src/``)."""
    return Path(__file__).resolve().parent.parent


def _fmt_int(value: object) -> str:
    """Format an integer with thousands separators, or 'n/a' when missing."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return "n/a"
    return f"{int(float(str(value))):,}"


def _fmt_pct(value: object, digits: int = 1) -> str:
    """Format a 0–1 fraction as a percentage, or 'n/a' when missing."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return "n/a"
    return f"{float(str(value)) * 100:.{digits}f}%"


def _fmt_score(value: object) -> str:
    """Format a momentum score with 1 decimal, or 'not computed'."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return "not computed"
    return f"{float(str(value)):.1f}"


@st.cache_data
def _load_data(root: Path) -> dict[str, pd.DataFrame]:
    """Load the 5 processed CSVs (cached per session)."""
    processed = root / "data" / "processed"
    return {
        "counts": pd.read_csv(processed / "new_repo_counts.csv"),
        "indicators": pd.read_csv(processed / "indicators.csv"),
        "health": pd.read_csv(processed / "flagship_health.csv"),
        "clusters": pd.read_csv(processed / "clusters.csv"),
        "nlp": pd.read_csv(processed / "nlp_terms.csv"),
    }


def _trend_frame(
    counts: pd.DataFrame,
    indicators: pd.DataFrame,
    items: list[str],
    metric: str,
) -> pd.DataFrame:
    """Wide year-indexed frame of the selected metric for the trend panel."""
    years = [2023, 2024, 2025]
    if metric == "new repos":
        pivot = counts.pivot(index="year", columns="item", values="new_repos")
        return pivot.reindex(years)[items]
    if metric == "YoY growth":
        rows: dict[str, list[float | None]] = {}
        indexed = indicators.set_index("item")
        for item in items:
            rows[item] = [
                None,
                float(indexed.loc[item, "yoy_2024"]),
                float(indexed.loc[item, "yoy_2025"]),
            ]
        return pd.DataFrame(rows, index=years)
    # Cohort share.
    rows_share: dict[str, list[float]] = {}
    indexed_share = indicators.set_index("item")
    for item in items:
        rows_share[item] = [
            float(indexed_share.loc[item, "share_2023"]),
            float(indexed_share.loc[item, "share_2024"]),
            float(indexed_share.loc[item, "share_2025"]),
        ]
    return pd.DataFrame(rows_share, index=years)


def main() -> None:
    """Render the dashboard."""
    root = project_root()
    data = _load_data(root)
    counts = data["counts"]
    indicators = data["indicators"]
    health = data["health"]
    clusters = data["clusters"]
    nlp_terms = data["nlp"]

    data_source = json.loads(
        (root / "data" / "data_source.json").read_text(encoding="utf-8")
    )
    synthetic = bool(data_source.get("synthetic", False))

    st.set_page_config(
        page_title="Software Adoption Trend Dashboard",
        layout="wide",
    )
    st.title("Software Adoption Trend Dashboard")
    st.write(
        "New public repositories created per year on GitHub, 2023–2025 — "
        "a flow indicator, not total repos or market share. "
        "Reference date: 2026-12-01."
    )
    if synthetic:
        st.warning("Synthetic fallback data — not live GitHub counts.")

    group_label = st.sidebar.radio("Group", ["Languages", "Frameworks"], index=0)
    group = "language" if group_label == "Languages" else "framework"
    group_items = indicators[indicators["group"] == group]["item"].tolist()
    selected = st.sidebar.multiselect("Items", group_items, default=group_items)
    if not selected:
        selected = group_items
    metric = st.sidebar.selectbox(
        "Metric",
        ["new repos", "YoY growth", "cohort share", "momentum"],
    )
    view = st.sidebar.radio("Trend view", ["absolute counts", "cohort share"], index=0)

    group_indicators = indicators[indicators["group"] == group]
    total_2025 = int(group_indicators["n_2025"].sum())
    fastest_idx = group_indicators["yoy_2025"].idxmax()
    fastest = group_indicators.loc[fastest_idx]
    momentum_sorted = group_indicators.dropna(subset=["momentum"]).sort_values(
        "momentum", ascending=False
    )
    top_momentum = momentum_sorted.iloc[0] if not momentum_sorted.empty else None
    median_stars = float(health[health["group"] == group]["stars"].median())

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total new repos, 2025", f"{total_2025:,}")
    col2.metric(
        "Fastest YoY growth",
        str(fastest["item"]),
        delta=f"{_fmt_pct(fastest['yoy_2025'])} YoY",
    )
    if top_momentum is None:
        col3.metric("Top momentum", "not computed")
    else:
        col3.metric(
            "Top momentum",
            str(top_momentum["item"]),
            delta=f"score {_fmt_score(top_momentum['momentum'])}",
        )
    col4.metric("Median flagship stars", f"{median_stars:,.0f}")

    st.header("Trend")
    if metric == "momentum":
        momentum_frame = group_indicators[group_indicators["item"].isin(selected)][
            ["item", "momentum"]
        ].set_index("item")
        st.bar_chart(momentum_frame)
        st.caption(
            "Momentum is a single score per item (0–100), not a time series. "
            "Weights: growth 0.40, scale 0.25, release cadence 0.20, "
            "recency 0.15."
        )
    else:
        shown_metric = metric
        if view == "cohort share" and metric == "new repos":
            shown_metric = "cohort share"
        frame = _trend_frame(counts, indicators, selected, shown_metric)
        st.line_chart(frame)
        st.caption(
            "Languages and frameworks are never plotted on one shared axis "
            "or one shared share — separate panels per group. Vue's topic "
            "count is a lower bound."
        )

    st.header("Momentum ranking (within group)")
    st.caption(
        "A relative ranking inside this dashboard, not an absolute measure "
        "of adoption. Weights: growth 0.40, scale 0.25, release cadence "
        "0.20, recency 0.15 — each min–max normalised within its group."
    )
    ranking = group_indicators.sort_values("momentum_rank_within_group")[
        [
            "item",
            "momentum",
            "momentum_rank_within_group",
            "yoy_2025",
            "n_2025",
            "share_2025",
        ]
    ].copy()
    ranking["yoy_2025"] = ranking["yoy_2025"].apply(_fmt_pct)
    ranking["share_2025"] = ranking["share_2025"].apply(_fmt_pct)
    ranking["momentum"] = ranking["momentum"].apply(_fmt_score)
    ranking.columns = [
        "Item",
        "Momentum (0–100)",
        "Rank in group",
        "YoY growth 2024→2025",
        "New repos 2025",
        "Cohort share 2025",
    ]
    st.dataframe(ranking, use_container_width=True, hide_index=True)

    st.header("Clusters")
    features = build_features(indicators, health)
    projected = pca_2d(features)
    clustered = clusters.set_index("item")
    silhouette = float(clusters["silhouette_score"].iloc[0])
    fig, ax = plt.subplots(figsize=(10, 6))
    label_offsets: dict[str, tuple[int, int]] = {
        "TypeScript": (5, 8),
        "Python": (5, -14),
        "Go": (-40, 12),
        "Rust": (10, -18),
        "Flask": (10, 12),
        "Django": (6, -14),
        "Angular": (6, 8),
    }
    legend_handles: dict[int, plt.Line2D] = {}
    for item, row in projected.iterrows():
        cluster_value = clustered.loc[item, "cluster"]
        if pd.isna(cluster_value) or str(cluster_value).strip() == "":
            color = "#7f7f7f"
            label = "not clustered"
            cluster_id = -1
        else:
            cluster_id = int(cluster_value)
            color = CLUSTER_COLORS.get(cluster_id, "#7f7f7f")
            label = str(clustered.loc[item, "cluster_label"])
        ax.scatter(
            [float(row["pc1"])],
            [float(row["pc2"])],
            c=color,
            s=120,
            edgecolors="black",
            linewidths=0.5,
        )
        offset = label_offsets.get(str(item), (5, 5))
        ax.annotate(
            str(item),
            (float(row["pc1"]), float(row["pc2"])),
            textcoords="offset points",
            xytext=offset,
            fontsize=9,
        )
        if cluster_id >= 0 and cluster_id not in legend_handles:
            legend_handles[cluster_id] = plt.Line2D(
                [0],
                [0],
                marker="o",
                color="w",
                markerfacecolor=color,
                markeredgecolor="black",
                markersize=10,
                label=f"Cluster {cluster_id} — {label}",
            )
    ax.legend(handles=list(legend_handles.values()), fontsize=9, loc="lower left")
    ax.set_xlabel("PC1 (display only)")
    ax.set_ylabel("PC2 (display only)")
    ax.grid(True, alpha=0.3)
    st.pyplot(fig)
    st.caption(
        f"Silhouette score: {silhouette:.3f}. 17 items — the clusters "
        "describe this set, not a general taxonomy of "
        "languages/frameworks. Cluster labels were assigned after "
        "inspecting the centroids."
    )

    st.header("Flagship health")
    group_health = health[health["group"] == group].copy()
    group_health["issues_per_1k_stars"] = group_health["issues_per_1k_stars"].apply(
        lambda v: f"{float(v):.1f}" if pd.notna(v) else "n/a"
    )
    group_health["days_since_push"] = group_health["days_since_push"].apply(
        lambda v: f"{int(v)}" if pd.notna(v) and str(v) != "" else "n/a"
    )
    st.dataframe(
        group_health[
            [
                "item",
                "flagship_repo",
                "stars",
                "forks",
                "open_issues",
                "issues_per_1k_stars",
                "days_since_push",
                "recency_band",
                "releases_365",
                "flagship_status",
            ]
        ],
        use_container_width=True,
        hide_index=True,
    )
    st.caption(
        "Open issues counts open pull requests too. Group medians: "
        f"stars {float(health[health['group'] == group]['stars'].median()):,.0f}, "
        f"forks {float(health[health['group'] == group]['forks'].median()):,.0f}. "
        "Vue's flagship (vuejs/vue) is read alongside its topic count, "
        "which is a lower bound. Vue's flagship is the legacy Vue 2 repo, "
        "last pushed 2024-10-10 — 782 days before the reference date. "
        "Python, Java, Go, and Django publish no GitHub Releases, so "
        "their release cadence is 0 and their NLP corpora are "
        "description + topics only."
    )

    st.header("Release-note language (descriptive word frequencies)")
    st.caption(
        "Descriptive word frequencies from release notes — not a topic "
        "model, not sentiment analysis."
    )
    overall = nlp_terms[nlp_terms["item"] == "ALL"].sort_values(
        "count", ascending=False
    )
    st.subheader("Top 15 terms across all items")
    st.dataframe(
        overall[["term", "term_type", "count"]],
        use_container_width=True,
        hide_index=True,
    )
    for item in selected:
        item_terms = nlp_terms[nlp_terms["item"] == item].sort_values(
            "count", ascending=False
        )
        if item_terms.empty:
            st.subheader(f"{item} — no terms (near-empty corpus)")
            continue
        docs = int(item_terms["corpus_documents"].iloc[0])
        tokens = int(item_terms["corpus_tokens"].iloc[0])
        st.subheader(f"{item} — top 10 terms ({docs} docs, {tokens:,} tokens)")
        st.dataframe(
            item_terms[["term", "term_type", "count"]],
            use_container_width=True,
            hide_index=True,
        )

    st.header("Sampling limitations")
    for limitation in LIMITATIONS:
        st.write(f"- {limitation}")

    st.caption(ATTRIBUTION)
    if synthetic:
        st.caption("Synthetic fallback data — not live GitHub counts.")


if __name__ == "__main__":
    main()
