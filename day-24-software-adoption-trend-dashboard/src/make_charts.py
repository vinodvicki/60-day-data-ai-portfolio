"""Day 24 — draw the 4 frozen charts from the processed CSVs only.

Charts (plan §6), all 1280 px wide, to scale and legible:

1. ``01_trend_new_repos.png`` — new repos created per year, 2023–2025,
   one line per item, two panels (languages / frameworks — never one
   shared axis or share); 2025 value annotated per item; log y-scale
   (labelled) because counts span orders of magnitude within a panel.
2. ``02_momentum_ranking.png`` — horizontal bars of the momentum score
   (0–100), ranked within group, two panels; weights in the caption;
   items with momentum not computed are named in the caption with the
   reason, not silently omitted.
3. ``03_cluster_scatter.png`` — 2-D PCA scatter of the 17 items coloured
   by cluster, item names labelled, cluster labels from the centroids,
   silhouette score annotated; small-n caveat in the caption.
4. ``04_nlp_top_terms.png`` — top 15 terms across all items (horizontal
   bars, counts annotated), footnote with per-item corpus sizes and the
   descriptive-only framing.

Run: ``python -m src.make_charts`` from the day folder.
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

if __package__ in (None, ""):
    # Allow running as a script: ``python3 src/make_charts.py``.
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.clustering import build_features, pca_2d

plt.rcParams.update({"font.size": 10})

CHART_WIDTH_IN = 12.8
CHART_HEIGHT_IN = 7.2
DPI = 100

LANGUAGE_ORDER: list[str] = [
    "JavaScript",
    "Python",
    "TypeScript",
    "Java",
    "C#",
    "Go",
    "Kotlin",
    "Rust",
    "Swift",
]

FRAMEWORK_ORDER: list[str] = [
    "React",
    "Next.js",
    "Spring Boot",
    "Flask",
    "Django",
    "Laravel",
    "Angular",
    "Vue",
]

CLUSTER_COLORS: dict[int, str] = {0: "#1f77b4", 1: "#d62728", 2: "#2ca02c"}


def project_root() -> Path:
    """Day folder root (parent of ``src/``)."""
    return Path(__file__).resolve().parent.parent


def _save(fig: plt.Figure, path: Path) -> None:
    """Save a figure at 1280 px wide, then close it."""
    fig.savefig(path, dpi=DPI, bbox_inches="tight")
    plt.close(fig)
    print(f"wrote {path} ({path.stat().st_size:,} bytes)")


def _panel_axes(fig: plt.Figure) -> tuple[plt.Axes, plt.Axes]:
    """Two side-by-side panels sharing the figure."""
    left = fig.add_subplot(1, 2, 1)
    right = fig.add_subplot(1, 2, 2)
    return left, right


def chart_01_trend(counts: pd.DataFrame, out_dir: Path) -> Path:
    """New repos created per year, 2023–2025, two panels (log scale)."""
    fig = plt.figure(figsize=(CHART_WIDTH_IN, CHART_HEIGHT_IN))
    axes = _panel_axes(fig)
    years = [2023, 2024, 2025]
    for ax, items, title in (
        (axes[0], LANGUAGE_ORDER, "Languages"),
        (axes[1], FRAMEWORK_ORDER, "Frameworks"),
    ):
        previous_value = None
        for item in items:
            series = counts[counts["item"] == item].sort_values("year")
            if series.empty:
                continue
            ax.plot(
                years,
                series["new_repos"].tolist(),
                marker="o",
                linewidth=2,
                label=item,
            )
            value_2025 = int(series.loc[series["year"] == 2025, "new_repos"].iloc[0])
            # Stagger the 2025 annotation below the point when the value
            # is close to the previous item's (log scale crowds neighbours).
            y_offset = 2
            if previous_value is not None and value_2025 > previous_value / 1.25:
                y_offset = -14
            ax.annotate(
                f"{value_2025:,}",
                (2025, value_2025),
                textcoords="offset points",
                xytext=(4, y_offset),
                fontsize=8,
            )
            previous_value = value_2025
        ax.set_title(title)
        ax.set_xticks(years)
        ax.set_yscale("log")
        ax.set_ylabel("New repos created (log scale)")
        ax.set_xlabel("Year")
        ax.grid(True, which="major", alpha=0.3)
        ax.legend(fontsize=8, loc="upper left")
    fig.suptitle("New public repositories created per year on GitHub, 2023–2025")
    fig.text(
        0.5,
        0.01,
        "Flow indicator (new repos created per year), not total repos or market "
        "share. Y-axis is log scale. Vue's topic count is a lower bound "
        "(many Vue repos tag vuejs/vue3 or no topic). Data: GitHub REST API, "
        "fetched 2026-12-01.",
        ha="center",
        fontsize=8,
        wrap=True,
    )
    fig.tight_layout(rect=(0, 0.05, 1, 0.95))
    path = out_dir / "01_trend_new_repos.png"
    _save(fig, path)
    return path


def chart_02_momentum(indicators: pd.DataFrame, out_dir: Path) -> Path:
    """Momentum ranking (0–100) within group, two panels."""
    fig = plt.figure(figsize=(CHART_WIDTH_IN, CHART_HEIGHT_IN))
    axes = _panel_axes(fig)
    not_computed: list[str] = []
    for ax, items, title in (
        (axes[0], LANGUAGE_ORDER, "Languages"),
        (axes[1], FRAMEWORK_ORDER, "Frameworks"),
    ):
        group = indicators[indicators["item"].isin(items)].copy()
        group["momentum"] = pd.to_numeric(group["momentum"], errors="coerce")
        scored = group.dropna(subset=["momentum"]).sort_values(
            "momentum", ascending=True
        )
        missing = group[group["momentum"].isna()]["item"].tolist()
        not_computed.extend(missing)
        ax.barh(
            scored["item"].tolist(),
            scored["momentum"].tolist(),
            color="#1f77b4",
        )
        for value, item in zip(scored["momentum"].tolist(), scored["item"]):
            ax.text(float(value) + 1, item, f"{float(value):.1f}", va="center")
        ax.set_xlim(0, 105)
        ax.set_title(title)
        ax.set_xlabel("Adoption-momentum score (0–100)")
        ax.grid(True, axis="x", alpha=0.3)
    if not_computed:
        caption_extra = (
            " Not computed: " + ", ".join(not_computed) + " (flagship unresolved)."
        )
    else:
        caption_extra = " All 17 items have a momentum score."
    fig.suptitle("Adoption-momentum score, ranked within group")
    fig.text(
        0.5,
        0.01,
        "Weights: growth 0.40, scale 0.25, release cadence 0.20, recency 0.15 — "
        "each min–max normalised within its group. A relative ranking inside "
        "this dashboard, not an absolute measure of adoption." + caption_extra,
        ha="center",
        fontsize=8,
        wrap=True,
    )
    fig.tight_layout(rect=(0, 0.05, 1, 0.95))
    path = out_dir / "02_momentum_ranking.png"
    _save(fig, path)
    return path


def chart_03_clusters(
    indicators: pd.DataFrame,
    health: pd.DataFrame,
    clusters: pd.DataFrame,
    out_dir: Path,
) -> Path:
    """2-D PCA scatter of the 17 items coloured by cluster."""
    features = build_features(indicators, health)
    projected = pca_2d(features)
    clustered = clusters.set_index("item")
    silhouette = float(clusters["silhouette_score"].iloc[0])
    fig, ax = plt.subplots(figsize=(CHART_WIDTH_IN, CHART_HEIGHT_IN))
    # Manual offsets (points) for crowded points; default is (5, 5).
    # Labels carry the item name only — the cluster label lives in the
    # legend, so long "(Cluster …)" texts cannot overlap each other.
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
    ax.set_title(
        "Clusters of the 17 items on their indicator profiles "
        f"(k-means k=3, silhouette {silhouette:.3f})"
    )
    ax.grid(True, alpha=0.3)
    fig.text(
        0.5,
        0.01,
        "Clustering runs on the 7 standardised features; PCA is display only. "
        "17 items is a small clustering sample — the clusters describe this "
        "set, not a general taxonomy of languages/frameworks. Cluster labels "
        "were assigned after inspecting the centroids.",
        ha="center",
        fontsize=8,
        wrap=True,
    )
    fig.tight_layout(rect=(0, 0.05, 1, 0.95))
    path = out_dir / "03_cluster_scatter.png"
    _save(fig, path)
    return path


def chart_04_nlp(nlp_terms: pd.DataFrame, out_dir: Path) -> Path:
    """Top 15 terms across all items, with corpus-size footnote."""
    overall = nlp_terms[nlp_terms["item"] == "ALL"].copy()
    overall = overall.sort_values("count", ascending=True)
    corpus = nlp_terms[nlp_terms["item"] != "ALL"]
    corpus_sizes = (
        corpus.groupby("item")[["corpus_documents", "corpus_tokens"]]
        .first()
        .sort_values("corpus_tokens", ascending=False)
    )
    footnote_items = ", ".join(
        f"{item}: {int(row['corpus_documents'])} docs / "
        f"{int(row['corpus_tokens']):,} tokens"
        for item, row in corpus_sizes.iterrows()
    )
    fig, ax = plt.subplots(figsize=(CHART_WIDTH_IN, CHART_HEIGHT_IN))
    ax.barh(
        overall["term"].tolist(),
        overall["count"].tolist(),
        color="#2ca02c",
    )
    for value, term in zip(overall["count"].tolist(), overall["term"]):
        ax.text(int(value) + 1, term, str(int(value)), va="center")
    ax.set_xlabel("Occurrences across all 17 flagship release-note corpora")
    ax.set_title("Top 15 terms in flagship release notes (all items pooled)")
    ax.grid(True, axis="x", alpha=0.3)
    fig.text(
        0.5,
        0.01,
        "Descriptive word frequencies from release notes — not a topic model, "
        "not sentiment analysis. Corpus sizes per item: " + footnote_items + ".",
        ha="center",
        fontsize=8,
        wrap=True,
    )
    fig.tight_layout(rect=(0, 0.08, 1, 0.95))
    path = out_dir / "04_nlp_top_terms.png"
    _save(fig, path)
    return path


def main() -> None:
    """Draw all 4 charts from the processed CSVs."""
    root = project_root()
    processed = root / "data" / "processed"
    out_dir = root / "outputs" / "charts"
    out_dir.mkdir(parents=True, exist_ok=True)
    counts = pd.read_csv(processed / "new_repo_counts.csv")
    indicators = pd.read_csv(processed / "indicators.csv")
    health = pd.read_csv(processed / "flagship_health.csv")
    clusters = pd.read_csv(processed / "clusters.csv")
    nlp_terms = pd.read_csv(processed / "nlp_terms.csv")
    chart_01_trend(counts, out_dir)
    chart_02_momentum(indicators, out_dir)
    chart_03_clusters(indicators, health, clusters, out_dir)
    chart_04_nlp(nlp_terms, out_dir)


if __name__ == "__main__":
    main()
