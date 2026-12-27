"""Five publication charts from committed processed tables."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import precision_recall_curve, roc_curve

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
CHARTS = ROOT / "outputs" / "charts"


def _read(name: str) -> pd.DataFrame:
    return pd.read_csv(PROCESSED / f"{name}.csv")


def chart_route_structure() -> Path:
    """01: late rate by outgoing hops and incoming legs."""
    route = _read("class_and_route_summary")
    quality = _read("data_quality").set_index("check")["value"]
    prevalence = float(quality["late_prevalence"])
    fig, ax = plt.subplots(figsize=(9, 5))
    hops_values = sorted(route["o_hops"].unique())
    legs_values = sorted(route["legs"].unique())
    width = 0.8 / len(legs_values)
    for i, legs in enumerate(legs_values):
        subset = route[route["legs"] == legs].set_index("o_hops")
        rates = [
            subset.loc[h, "late_rate"] if h in subset.index else 0 for h in hops_values
        ]
        counts = [subset.loc[h, "n"] if h in subset.index else 0 for h in hops_values]
        positions = np.arange(len(hops_values)) + (i - 1) * width
        bars = ax.bar(
            positions, rates, width=width, label=f"{int(legs)} incoming leg(s)"
        )
        for bar, rate, count in zip(bars, rates, counts):
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                rate + 0.008,
                f"{rate:.0%}\nn={int(count)}",
                ha="center",
                fontsize=8,
            )
    ax.axhline(
        prevalence,
        color="black",
        linestyle="--",
        linewidth=1,
        label=f"overall {prevalence:.1%}",
    )
    ax.set_xticks(np.arange(len(hops_values)))
    ax.set_xticklabels([f"{int(h)} hop(s)" for h in hops_values])
    ax.set_xlabel("Outgoing (final delivery) leg hops")
    ax.set_ylabel("Late rate (effective > planned)")
    ax.set_title("Late rate by route structure (Cargo 2000, n=3,942)")
    ax.set_ylim(0, max(0.45, route["late_rate"].max() * 1.25))
    ax.legend(fontsize=9)
    fig.tight_layout()
    path = CHARTS / "01_late_rate_by_route_structure.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def chart_pr_roc() -> Path:
    """02: PR and ROC curves on the held-out test split."""
    test = _read("test_predictions")
    metrics = _read("model_metrics")
    primary = metrics[(metrics["split"] == "test") & (metrics["is_primary"] == 1)].iloc[
        0
    ]
    y = test["y_true"].to_numpy()
    scores = test["score"].to_numpy()
    precision, recall, _ = precision_recall_curve(y, scores)
    fpr, tpr, _ = roc_curve(y, scores)
    fig, axes = plt.subplots(1, 2, figsize=(11, 5))
    axes[0].plot(recall, precision, label=f"primary PR-AUC {primary['pr_auc']:.3f}")
    axes[0].axhline(
        float(y.mean()),
        color="grey",
        linestyle="--",
        label=f"prevalence {y.mean():.3f}",
    )
    axes[0].set_xlabel("Recall")
    axes[0].set_ylabel("Precision")
    axes[0].set_title("Precision–recall (test)")
    axes[0].legend()
    axes[1].plot(fpr, tpr, label=f"primary ROC-AUC {primary['roc_auc']:.3f}")
    axes[1].plot([0, 1], [0, 1], color="grey", linestyle="--", label="chance")
    axes[1].set_xlabel("False positive rate")
    axes[1].set_ylabel("True positive rate")
    axes[1].set_title("ROC (test)")
    axes[1].legend()
    fig.suptitle("Held-out test ranking performance (booking-time features only)")
    fig.tight_layout()
    path = CHARTS / "02_pr_roc_curves.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def chart_alert_budget() -> Path:
    """03: precision/recall at alert budgets."""
    budget = _read("alert_budget")
    budget = budget[budget["scenario_prevalence"].isna()]
    fig, ax = plt.subplots(figsize=(9, 5))
    x = budget["budget_fraction"] * 100
    ax.plot(x, budget["precision_at_k"], marker="o", label="precision@k")
    ax.plot(x, budget["recall_at_k"], marker="s", label="recall@k")
    for _, row in budget.iterrows():
        ax.annotate(
            f"{row['precision_at_k']:.2f} ({int(row['hits'])}/{int(row['k'])})",
            (row["budget_fraction"] * 100, row["precision_at_k"]),
            textcoords="offset points",
            xytext=(0, 8),
            ha="center",
            fontsize=9,
        )
    ax.set_xlabel("Alert budget (% of shipments flagged, test split)")
    ax.set_ylabel("Precision / recall")
    ax.set_title("Alert-budget triage: precision and recall vs budget")
    ax.set_ylim(0, 1.05)
    ax.legend()
    fig.tight_layout()
    path = CHARTS / "03_alert_budget.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def chart_segments() -> Path:
    """04: per-segment precision/recall at the chosen threshold."""
    segments = _read("per_segment_performance")
    segments["label"] = segments["segment"] + "=" + segments["value"].astype(str)
    fig, ax = plt.subplots(figsize=(11, 5.5))
    positions = np.arange(len(segments))
    ax.bar(
        positions - 0.2,
        segments["precision_at_threshold"],
        width=0.4,
        label="precision",
    )
    ax.bar(positions + 0.2, segments["recall_at_threshold"], width=0.4, label="recall")
    for pos, (_, row) in zip(positions, segments.iterrows()):
        ax.text(
            float(pos),
            max(row["precision_at_threshold"], row["recall_at_threshold"]) + 0.02,
            f"n={int(row['n'])}",
            ha="center",
            fontsize=8,
        )
    ax.set_xticks(positions)
    ax.set_xticklabels(segments["label"], rotation=30, ha="right", fontsize=9)
    ax.set_ylabel("Precision / recall at validation-chosen threshold")
    ax.set_title("Per-segment test performance by route structure")
    ax.set_ylim(0, 1.1)
    ax.legend()
    fig.tight_layout()
    path = CHARTS / "04_per_segment_performance.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def chart_calibration_scores() -> Path:
    """05: calibration bins + score distribution by outcome."""
    calibration = _read("calibration_bins")
    primary_name = calibration["model"].iloc[0]
    primary = calibration[calibration["model"] == primary_name]
    primary = primary[primary["count"] > 0]
    test = _read("test_predictions")
    fig, axes = plt.subplots(1, 2, figsize=(11, 5))
    axes[0].plot(primary["mean_score"], primary["observed_rate"], marker="o")
    axes[0].plot([0, 1], [0, 1], color="grey", linestyle="--", label="perfect")
    for _, row in primary.iterrows():
        axes[0].annotate(
            f"n={int(row['count'])}",
            (row["mean_score"], row["observed_rate"]),
            textcoords="offset points",
            xytext=(4, 4),
            fontsize=8,
        )
    axes[0].set_xlabel("Mean predicted score")
    axes[0].set_ylabel("Observed late rate")
    axes[0].set_title("Calibration (test, primary model)")
    axes[0].legend()
    bins = np.linspace(0, 1, 21)
    axes[1].hist(
        test.loc[test["y_true"] == 0, "score"], bins=bins, alpha=0.6, label="on time"
    )
    axes[1].hist(
        test.loc[test["y_true"] == 1, "score"], bins=bins, alpha=0.6, label="late"
    )
    axes[1].set_xlabel("Predicted late-delivery score")
    axes[1].set_ylabel("Shipments (test)")
    axes[1].set_title("Score distribution by outcome")
    axes[1].legend()
    fig.tight_layout()
    path = CHARTS / "05_calibration_and_scores.png"
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def main() -> None:
    """Build all five charts."""
    CHARTS.mkdir(parents=True, exist_ok=True)
    for builder in (
        chart_route_structure,
        chart_pr_roc,
        chart_alert_budget,
        chart_segments,
        chart_calibration_scores,
    ):
        print(builder())


if __name__ == "__main__":
    main()
