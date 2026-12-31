"""Five charts from processed CSVs only (plan §6).

Bars start at zero, counts are labelled, and every chart that could be
misread carries its caveat in the subtitle.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.colors import Normalize

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
CHARTS_DIR = PROJECT_ROOT / "outputs" / "charts"

CHART_NAMES = [
    "01_rating_distribution.png",
    "02_sentiment_validation.png",
    "03_theme_landscape.png",
    "04_term_contrast.png",
    "05_department_theme_heatmap.png",
]


def _save(fig: plt.Figure, name: str, charts_dir: Path) -> Path:
    charts_dir.mkdir(parents=True, exist_ok=True)
    path = charts_dir / name
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def chart_rating_distribution(
    processed_dir: Path = PROCESSED_DIR, charts_dir: Path = CHARTS_DIR
) -> Path:
    """01: rating bars with n/share and % recommended annotated."""
    frame = pd.read_csv(processed_dir / "rating_distribution.csv")
    fig, ax = plt.subplots(figsize=(9, 5))
    colours = ["#c0392b", "#e67e22", "#b7950b", "#27ae60", "#1e8449"]
    bars = ax.bar(
        [f"{int(r)} star" for r in frame["rating"]],
        frame["n"],
        color=colours,
    )
    for bar, (_, row) in zip(bars, frame.iterrows(), strict=True):
        ax.annotate(
            f"n={int(row['n']):,}\n{row['share']:.1%}\n"
            f"{row['pct_recommended']:.1%} recommend",
            (bar.get_x() + bar.get_width() / 2, bar.get_height()),
            ha="center",
            va="bottom",
            fontsize=9,
        )
    ax.set_ylim(0, frame["n"].max() * 1.22)
    ax.set_ylabel("Text reviews")
    ax.set_title(
        "Rating distribution of text reviews (positivity skew)\n"
        "Majority baseline beside every accuracy figure: 4-5 star is the norm",
        fontsize=11,
    )
    return _save(fig, CHART_NAMES[0], charts_dir)


def chart_sentiment_validation(
    processed_dir: Path = PROCESSED_DIR, charts_dir: Path = CHARTS_DIR
) -> Path:
    """02: confusion heatmap, true rating band x lexicon label."""
    confusion = pd.read_csv(processed_dir / "sentiment_confusion.csv")
    validation = pd.read_csv(processed_dir / "sentiment_validation.csv")
    band = confusion[confusion["label_source"] == "rating_band"]
    pivot = band.pivot(
        index="true_label", columns="predicted_label", values="n"
    ).reindex(
        index=["negative", "positive"], columns=["negative", "neutral", "positive"]
    )
    shares = band.pivot(
        index="true_label", columns="predicted_label", values="share_of_true"
    ).reindex(index=pivot.index, columns=pivot.columns)
    row = validation[validation["label_source"] == "rating_band"].iloc[0]
    fig, ax = plt.subplots(figsize=(9, 5))
    image = ax.imshow(shares.values, cmap="Blues", vmin=0, vmax=1)
    ax.set_xticks(range(3), ["lexicon negative", "lexicon neutral", "lexicon positive"])
    ax.set_yticks(range(2), ["true 1-2 star", "true 4-5 star"])
    for i in range(2):
        for j in range(3):
            ax.text(
                j,
                i,
                f"{int(pivot.iloc[i, j]):,}\n{shares.iloc[i, j]:.1%}",
                ha="center",
                va="center",
                fontsize=11,
                color="white" if shares.iloc[i, j] > 0.55 else "black",
            )
    fig.colorbar(image, ax=ax, label="Share of true band")
    ax.set_title(
        f"Lexicon vs rating band: accuracy {row['accuracy']:.3f} vs "
        f"always-positive {row['majority_baseline_accuracy']:.3f}\n"
        "Neutral predictions count as incorrect; 3-star mixed excluded",
        fontsize=11,
    )
    return _save(fig, CHART_NAMES[1], charts_dir)


def chart_theme_landscape(
    processed_dir: Path = PROCESSED_DIR, charts_dir: Path = CHARTS_DIR
) -> Path:
    """03: theme sizes coloured by mean rating, % recommended labelled."""
    frame = pd.read_csv(processed_dir / "theme_summary.csv").sort_values(
        "n", ascending=True, kind="mergesort"
    )
    fig, ax = plt.subplots(figsize=(11.5, 6))
    norm = Normalize(vmin=3.7, vmax=4.9)
    colours = plt.get_cmap("RdYlGn")(norm(frame["mean_rating"]))
    labels = [f"T{int(r.theme_id)} {r.theme_label}" for r in frame.itertuples()]
    bars = ax.barh(labels, frame["n"], color=colours)
    for bar, row in zip(bars, frame.itertuples(), strict=True):
        ax.annotate(
            f"n={int(row.n):,}  mean {row.mean_rating:.2f}  "
            f"{row.pct_recommended:.1%} rec.  [{row.top_terms}]",
            (bar.get_width(), bar.get_y() + bar.get_height() / 2),
            va="center",
            fontsize=8,
        )
    ax.set_xlim(0, frame["n"].max() * 2.05)
    ax.set_xlabel("Text reviews in theme")
    scalar = plt.cm.ScalarMappable(norm=norm, cmap="RdYlGn")
    fig.colorbar(scalar, ax=ax, label="Mean rating")
    ax.set_title(
        "Ten review themes by size (colour = mean rating)\n"
        "Themes are TF-IDF/KMeans constructs; clusters overlap",
        fontsize=11,
    )
    return _save(fig, CHART_NAMES[2], charts_dir)


def chart_term_contrast(
    processed_dir: Path = PROCESSED_DIR, charts_dir: Path = CHARTS_DIR
) -> Path:
    """04: diverging log-odds bars with document counts."""
    frame = pd.read_csv(processed_dir / "term_contrast.csv")
    positive = frame[frame["direction"] == "positive_associated"].iloc[::-1]
    negative = frame[frame["direction"] == "negative_associated"]
    fig, axes = plt.subplots(1, 2, figsize=(11, 6), sharey=False)
    axes[0].barh(negative["term"], negative["log_odds"], color="#c0392b")
    for row in negative.itertuples():
        axes[0].annotate(
            f"{int(row.docs_negative_band):,} neg-band docs",
            (row.log_odds, row.term),
            va="center",
            ha="right",
            fontsize=8,
        )
    axes[0].set_title("Negative-associated (1-2 star text)")
    axes[0].set_xlabel("Log-odds")
    axes[1].barh(positive["term"], positive["log_odds"], color="#1e8449")
    for row in positive.itertuples():
        axes[1].annotate(
            f"{int(row.docs_positive_band):,} pos-band docs",
            (row.log_odds, row.term),
            va="center",
            ha="left",
            fontsize=8,
        )
    axes[1].set_title("Positive-associated (4-5 star text)")
    axes[1].set_xlabel("Log-odds")
    axes[0].set_xlim(negative["log_odds"].min() * 1.45, 0)
    axes[1].set_xlim(0, positive["log_odds"].max() * 1.45)
    fig.suptitle(
        "Terms distinguishing 4-5 star from 1-2 star text\n"
        "Document-frequency log-odds, min df 100; counts beside every term",
        fontsize=11,
    )
    return _save(fig, CHART_NAMES[3], charts_dir)


def chart_department_theme_heatmap(
    processed_dir: Path = PROCESSED_DIR, charts_dir: Path = CHARTS_DIR
) -> Path:
    """05: department x theme share-within-department heatmap."""
    frame = pd.read_csv(processed_dir / "theme_by_category.csv")
    departments = frame[frame["category_type"] == "department"]
    pivot = departments.pivot(
        index="category", columns="theme_id", values="share_within_category"
    ).fillna(0.0)
    order = ["Tops", "Dresses", "Bottoms", "Intimate", "Jackets", "Trend", "Unknown"]
    pivot = pivot.reindex([d for d in order if d in pivot.index])
    fig, ax = plt.subplots(figsize=(10, 5.5))
    image = ax.imshow(pivot.values, cmap="YlGnBu", vmin=0, vmax=0.6)
    ax.set_xticks(range(len(pivot.columns)), [f"T{int(c)}" for c in pivot.columns])
    ax.set_yticks(
        range(len(pivot.index)),
        [
            (
                f"{name} (small)"
                if name == "Trend"
                else f"{name} (thin)" if name == "Unknown" else name
            )
            for name in pivot.index
        ],
    )
    for i in range(len(pivot.index)):
        for j in range(len(pivot.columns)):
            value = float(pivot.iloc[i, j])
            ax.text(
                j,
                i,
                f"{value:.0%}",
                ha="center",
                va="center",
                fontsize=9,
                color="white" if value > 0.35 else "black",
            )
    fig.colorbar(image, ax=ax, label="Share within department")
    ax.set_xlabel("Theme (see theme_summary.csv for labels)")
    ax.set_title(
        "Theme mix within each department\n"
        "Share of each department's text reviews; Unknown thin (n=13), Trend small (n=118)",
        fontsize=11,
    )
    return _save(fig, CHART_NAMES[4], charts_dir)


def make_all_charts(
    processed_dir: Path = PROCESSED_DIR, charts_dir: Path = CHARTS_DIR
) -> list[Path]:
    """Build all five charts from processed CSVs."""
    return [
        chart_rating_distribution(processed_dir, charts_dir),
        chart_sentiment_validation(processed_dir, charts_dir),
        chart_theme_landscape(processed_dir, charts_dir),
        chart_term_contrast(processed_dir, charts_dir),
        chart_department_theme_heatmap(processed_dir, charts_dir),
    ]


def main() -> int:
    for path in make_all_charts():
        print(path.name, path.stat().st_size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
