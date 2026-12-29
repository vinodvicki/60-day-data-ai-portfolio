"""Five charts from processed CSVs only (plan section 6)."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
CHARTS_DIR = PROJECT_ROOT / "outputs" / "charts"

MODEL_LABELS = {"popularity": "Popularity", "item_item": "Item-item CF", "als": "ALS"}
MODEL_COLOURS = {"popularity": "#7f7f7f", "item_item": "#1f77b4", "als": "#d62728"}


def _save(fig: plt.Figure, name: str, charts_dir: Path) -> Path:
    charts_dir.mkdir(parents=True, exist_ok=True)
    path = charts_dir / name
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def chart_basket_and_popularity(
    basket: pd.DataFrame, charts_dir: Path = CHARTS_DIR
) -> Path:
    values = dict(zip(basket["metric"], basket["value"]))
    bins = [
        ("1", "basket_size_bin_1_1"),
        ("2-5", "basket_size_bin_2_5"),
        ("6-10", "basket_size_bin_6_10"),
        ("11-15", "basket_size_bin_11_15"),
        ("16-20", "basket_size_bin_16_20"),
        ("21-30", "basket_size_bin_21_30"),
        ("31-50", "basket_size_bin_31_50"),
        ("51+", "basket_size_bin_51_plus"),
    ]
    tops = [1, 5, 10, 20, 50, 100, 200, 500, 1000, 2000]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.2))
    axes[0].bar([b[0] for b in bins], [values[b[1]] for b in bins], color="#1f77b4")
    axes[0].set_xlabel("Distinct items per invoice")
    axes[0].set_ylabel("Invoices")
    axes[0].set_title(
        f"Basket sizes (median {values['basket_distinct_items_median']:.0f} items)"
    )
    axes[1].plot(
        tops,
        [100 * values[f"cumulative_pair_share_top_{t}"] for t in tops],
        marker="o",
        color="#d62728",
    )
    axes[1].set_xscale("log")
    axes[1].set_xlabel("Top items by distinct customers (log scale)")
    axes[1].set_ylabel("Share of customer-item pairs (%)")
    axes[1].set_title("Popularity concentration (test-train)")
    for top in (10, 100):
        axes[1].annotate(
            f"top {top}: {100 * values[f'cumulative_pair_share_top_{top}']:.1f}%",
            (top, 100 * values[f"cumulative_pair_share_top_{top}"]),
            textcoords="offset points",
            xytext=(6, 6),
        )
    fig.suptitle(
        "Wholesale baskets — reorder prediction, not storefront browsing",
        fontsize=11,
    )
    return _save(fig, "01_basket_and_popularity_concentration.png", charts_dir)


def chart_model_comparison(
    metrics: pd.DataFrame, charts_dir: Path = CHARTS_DIR
) -> Path:
    test = metrics[metrics["split"] == "test"]
    models = [
        m
        for m in ("popularity", "item_item", "als", "svd_fallback")
        if m in set(test["model"])
    ]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.4), sharey=True)
    for axis, slice_name, title in (
        (axes[0], "primary", "Primary slice (repeats included)"),
        (axes[1], "new_item", "New-item slice (discovery only)"),
    ):
        part = test[test["slice"] == slice_name]
        x = range(len(models))
        width = 0.36
        for offset, k in ((-width / 2, 5), (width / 2, 10)):
            heights = [
                float(
                    part[(part["model"] == m) & (part["k"] == k)][
                        "precision_at_k"
                    ].iloc[0]
                )
                for m in models
            ]
            bars = axis.bar(
                [i + offset for i in x], heights, width=width, label=f"P@{k}"
            )
            for bar, height in zip(bars, heights):
                axis.text(
                    bar.get_x() + bar.get_width() / 2,
                    height,
                    f"{height:.3f}",
                    ha="center",
                    va="bottom",
                    fontsize=8,
                )
        axis.set_xticks(list(x))
        axis.set_xticklabels([MODEL_LABELS.get(m, m) for m in models])
        axis.set_title(title)
        axis.set_ylim(bottom=0)
        axis.legend()
    axes[0].set_ylabel("Precision@K")
    fig.suptitle(
        "Temporal holdout Oct-Nov 2010 — pre-Christmas seasonality, offline only",
        fontsize=11,
    )
    return _save(fig, "02_model_comparison_precision_at_k.png", charts_dir)


def chart_segments(segments: pd.DataFrame, charts_dir: Path = CHARTS_DIR) -> Path:
    order = ["1", "2-3", "4+"]
    models = [
        m
        for m in ("popularity", "item_item", "als", "svd_fallback")
        if m in set(segments["model"])
    ]
    fig, axis = plt.subplots(figsize=(8.5, 4.4))
    width = 0.8 / max(len(models), 1)
    for i, model_name in enumerate(models):
        heights = []
        labels = []
        for segment in order:
            row = segments[
                (segments["history_segment"] == segment)
                & (segments["model"] == model_name)
            ].iloc[0]
            heights.append(float(row["precision_at_10"]))
            labels.append(int(row["n_customers"]))
        positions = [j + (i - (len(models) - 1) / 2) * width for j in range(len(order))]
        bars = axis.bar(
            positions,
            heights,
            width=width,
            label=MODEL_LABELS.get(model_name, model_name),
            color=MODEL_COLOURS.get(model_name, "#2ca02c"),
        )
        for bar, height, n in zip(bars, heights, labels):
            axis.text(
                bar.get_x() + bar.get_width() / 2,
                height,
                f"{height:.3f}\nn={n}",
                ha="center",
                va="bottom",
                fontsize=7,
            )
    axis.set_xticks(range(len(order)))
    axis.set_xticklabels(["1 train basket", "2-3 baskets", "4+ baskets"])
    axis.set_ylabel("Test P@10 (primary slice)")
    axis.set_ylim(bottom=0)
    axis.set_title("Personalisation by customer history length")
    axis.legend()
    return _save(fig, "03_performance_by_history_segment.png", charts_dir)


def chart_coverage(metrics: pd.DataFrame, charts_dir: Path = CHARTS_DIR) -> Path:
    part = metrics[(metrics["split"] == "test") & (metrics["k"] == 10)]
    fig, axis = plt.subplots(figsize=(8.5, 4.6))
    for _, row in part.iterrows():
        marker = "o" if row["slice"] == "primary" else "s"
        axis.scatter(
            float(row["catalog_coverage_at_k"]) * 100,
            float(row["precision_at_k"]),
            s=110,
            marker=marker,
            color=MODEL_COLOURS.get(str(row["model"]), "#2ca02c"),
        )
        x_value = float(row["catalog_coverage_at_k"]) * 100
        axis.annotate(
            f"{MODEL_LABELS.get(str(row['model']), row['model'])} ({row['slice']})",
            (x_value, float(row["precision_at_k"])),
            textcoords="offset points",
            xytext=(7, 5),
            ha="left",
            fontsize=8,
        )
    axis.set_xlabel("Catalog coverage@10 (% of train items recommended)")
    axis.set_ylabel("Test P@10")
    axis.set_title("Coverage vs precision (circle=primary, square=new-item)")
    axis.set_xlim(0, 31)
    axis.set_ylim(0, 0.185)
    return _save(fig, "04_coverage_vs_precision.png", charts_dir)


def chart_composition(
    split_summary: pd.DataFrame, cold: pd.DataFrame, charts_dir: Path = CHARTS_DIR
) -> Path:
    test_row = split_summary[split_summary["split"] == "test"].iloc[0]
    repeat = float(test_row["repeat_share_of_relevant"]) * 100
    unseen = float(test_row["unseen_item_share_of_relevant"]) * 100
    new_seen = max(0.0, 100.0 - repeat - unseen)
    cold_values = dict(zip(cold["metric"], cold["value"]))
    fig, axis = plt.subplots(figsize=(8.5, 4.2))
    left = 0.0
    for label, value, colour in (
        ("Repeat of train purchase", repeat, "#1f77b4"),
        ("New but seen in train", new_seen, "#2ca02c"),
        ("Unseen in train (unreachable)", unseen, "#d62728"),
    ):
        axis.barh(
            ["Relevant test items"], [value], left=left, label=label, color=colour
        )
        axis.text(
            min(left + value / 2, 96.5),
            0,
            f"{value:.1f}%",
            ha="center",
            va="center",
            color="white",
            fontsize=9,
        )
        left += value
    axis.set_xlim(0, 100)
    axis.set_ylim(-0.6, 0.95)
    axis.set_xlabel("Share of relevant first-basket items (%)")
    axis.set_title(
        "Relevant basket composition; cold customers "
        f"{cold_values['cold_customers_test_window']:.0f} "
        f"({100 * float(cold_values['cold_share_of_window_customers']):.1f}% of window)\n"
        "Unseen items cap achievable recall for every model"
    )
    axis.legend(loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=2)
    return _save(fig, "05_relevant_basket_composition_and_cold_start.png", charts_dir)


def make_all_charts(
    processed_dir: Path = PROCESSED_DIR, charts_dir: Path = CHARTS_DIR
) -> list[Path]:
    basket = pd.read_csv(processed_dir / "basket_summary.csv")
    model_metrics = pd.read_csv(processed_dir / "model_metrics.csv")
    segments = pd.read_csv(
        processed_dir / "segment_metrics.csv", dtype={"history_segment": str}
    )
    split_summary = pd.read_csv(processed_dir / "split_summary.csv")
    cold = pd.read_csv(processed_dir / "cold_start_summary.csv")
    return [
        chart_basket_and_popularity(basket, charts_dir),
        chart_model_comparison(model_metrics, charts_dir),
        chart_segments(segments, charts_dir),
        chart_coverage(model_metrics, charts_dir),
        chart_composition(split_summary, cold, charts_dir),
    ]


def main() -> int:
    paths = make_all_charts()
    for path in paths:
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
