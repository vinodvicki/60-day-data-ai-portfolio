"""Five charts for Day 44, drawn only from committed processed CSVs."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.metrics import precision_recall_curve, roc_curve

ROOT = Path(__file__).resolve().parent.parent
PROCESSED = ROOT / "data" / "processed"
CHARTS = ROOT / "outputs" / "charts"
ATTACK_COLOR = "#b03a2e"
NORMAL_COLOR = "#1e8449"
WINNER_COLOR = "#1a5276"
BASELINE_COLOR = "#7d6608"


def _save(fig: plt.Figure, name: str) -> Path:
    CHARTS.mkdir(parents=True, exist_ok=True)
    path = CHARTS / name
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def chart_composition(summary: pd.DataFrame) -> Path:
    """01: distinct patterns vs flow rows per category (log scale)."""
    frame = summary.sort_values("total")
    colors = [
        NORMAL_COLOR if kind == "normal" else ATTACK_COLOR for kind in frame["kind"]
    ]
    fig, axes = plt.subplots(1, 2, figsize=(12, 6), sharey=True)
    for ax, column, title in (
        (axes[0], "total", "Distinct patterns (analysis population)"),
        (axes[1], "total_rows", "Flow rows represented (operational volume)"),
    ):
        ax.barh(frame["Attack_type"], frame[column], color=colors)
        ax.set_xscale("log")
        ax.set_xlabel("Count (log scale)")
        ax.set_title(title, fontsize=10)
        ax.set_xlim(1, frame[column].max() * 6)
        for y, total in enumerate(frame[column]):
            ax.text(total * 1.2, y, f"{total:,}", va="center", fontsize=8)
    fig.suptitle(
        "RT-IoT2022: 94,659 DOS flows are only 57 distinct patterns\n"
        "(green = normal device traffic, red = attack)"
    )
    return _save(fig, "01_class_composition.png")


def chart_curves(validation: pd.DataFrame, metrics: pd.DataFrame) -> Path:
    """02: validation PR + ROC, winner vs simple baseline."""
    winner = str(
        metrics[(metrics["split"] == "validation")]
        .query("model != 'prevalence'")
        .sort_values(["pr_auc", "brier"], ascending=[False, True])
        .iloc[0]["model"]
    )
    y = validation["label"].to_numpy()
    prevalence = float(y.mean())
    fig, axes = plt.subplots(1, 2, figsize=(11, 5))
    for column, label, color in (
        ("score_winner", f"winner ({winner})", WINNER_COLOR),
        ("score_simple", "simple logistic (6 features)", BASELINE_COLOR),
    ):
        precision, recall, _ = precision_recall_curve(y, validation[column])
        axes[0].plot(recall, precision, label=label, color=color)
        fpr, tpr, _ = roc_curve(y, validation[column])
        axes[1].plot(fpr, tpr, label=label, color=color)
    axes[0].axhline(
        prevalence, linestyle="--", color="grey", label=f"prevalence {prevalence:.3f}"
    )
    axes[0].set_xlabel("Recall (attack)")
    axes[0].set_ylabel("Precision")
    axes[0].set_title("Precision–recall (validation)")
    axes[0].legend(fontsize=8)
    axes[1].plot([0, 1], [0, 1], linestyle="--", color="grey")
    axes[1].set_xlabel("False-positive rate")
    axes[1].set_ylabel("Recall (attack)")
    axes[1].set_title("ROC (validation)")
    axes[1].legend(fontsize=8)
    fig.suptitle("Winner ranking near ceiling on validation patterns (34.5% attack)")
    return _save(fig, "02_pr_roc_curves.png")


def chart_threshold(sweep: pd.DataFrame, threshold: float) -> Path:
    """03: validation FPR/recall/precision vs threshold."""
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.plot(sweep["threshold"], sweep["recall"], label="recall", color=WINNER_COLOR)
    ax.plot(
        sweep["threshold"], sweep["precision"], label="precision", color=NORMAL_COLOR
    )
    ax.plot(sweep["threshold"], sweep["fpr"], label="FPR", color=ATTACK_COLOR)
    ax.axvline(
        threshold,
        linestyle="--",
        color="black",
        label=f"frozen threshold {threshold:.3f} (validation FPR ≤ 1%)",
    )
    ax.axhline(0.01, linestyle=":", color=ATTACK_COLOR)
    ax.set_xlabel("Score threshold")
    ax.set_ylabel("Rate")
    ax.set_ylim(-0.02, 1.02)
    ax.set_title("Threshold tradeoff on validation (winner model)")
    ax.legend(fontsize=9)
    return _save(fig, "03_threshold_tradeoff.png")


def chart_categories(categories: pd.DataFrame) -> Path:
    """04: per-attack recall and per-device FPR on test."""
    attacks = categories[categories["kind"] == "attack"].sort_values("flagged_rate")
    normals = categories[categories["kind"] == "normal"].sort_values("flagged_rate")
    fig, axes = plt.subplots(
        1, 2, figsize=(12, 6), gridspec_kw={"width_ratios": [2, 1]}
    )
    axes[0].barh(attacks["category"], attacks["flagged_rate"], color=ATTACK_COLOR)
    axes[0].set_xlabel("Recall at frozen threshold (test)")
    axes[0].set_xlim(0, 1.08)
    axes[0].set_title("Per-attack-category recall")
    for y, (_, row) in enumerate(attacks.iterrows()):
        axes[0].text(
            row["flagged_rate"] + 0.02,
            y,
            f"{row['flagged']:,}/{row['n_test']:,}",
            va="center",
            fontsize=8,
        )
    axes[1].barh(normals["category"], normals["flagged_rate"], color=NORMAL_COLOR)
    axes[1].set_xlabel("False-positive rate (test)")
    axes[1].set_xlim(0, max(0.02, normals["flagged_rate"].max() * 1.35))
    axes[1].set_title("Per-normal-device FPR")
    for y, (_, row) in enumerate(normals.iterrows()):
        axes[1].text(
            row["flagged_rate"] + 0.002,
            y,
            f"{row['flagged']:,}/{row['n_test']:,}",
            va="center",
            fontsize=8,
        )
    fig.suptitle("Where the frozen threshold succeeds and fails (test)")
    return _save(fig, "04_category_recall_fpr.png")


def chart_calibration(calibration: pd.DataFrame) -> Path:
    """05: test calibration bins vs diagonal, counts annotated."""
    frame = calibration[calibration["n"] > 0]
    fig, ax = plt.subplots(figsize=(8, 6))
    ax.plot([0, 1], [0, 1], linestyle="--", color="grey", label="perfect")
    ax.plot(
        frame["mean_score"],
        frame["observed_rate"],
        marker="o",
        color=WINNER_COLOR,
        label="winner (test)",
    )
    for _, row in frame.iterrows():
        ax.annotate(
            f"n={int(row['n']):,}",
            (row["mean_score"], row["observed_rate"]),
            textcoords="offset points",
            xytext=(6, 6),
            fontsize=8,
        )
    ax.set_xlabel("Mean predicted score")
    ax.set_ylabel("Observed attack rate")
    ax.set_xlim(-0.02, 1.02)
    ax.set_ylim(-0.02, 1.02)
    ax.set_title("Calibration on test (equal-width bins)")
    ax.legend()
    return _save(fig, "05_calibration.png")


def main() -> None:
    summary = pd.read_csv(PROCESSED / "split_summary.csv")
    validation = pd.read_csv(PROCESSED / "validation_predictions.csv")
    metrics = pd.read_csv(PROCESSED / "model_metrics.csv")
    sweep = pd.read_csv(PROCESSED / "threshold_sweep.csv")
    categories = pd.read_csv(PROCESSED / "category_metrics.csv")
    calibration = pd.read_csv(PROCESSED / "calibration_bins.csv")
    winner_row = (
        metrics[metrics["split"] == "validation"]
        .query("model != 'prevalence'")
        .sort_values(["pr_auc", "brier"], ascending=[False, True])
        .iloc[0]
    )
    paths = [
        chart_composition(summary),
        chart_curves(validation, metrics),
        chart_threshold(sweep, float(winner_row["threshold"])),
        chart_categories(categories),
        chart_calibration(calibration),
    ]
    for path in paths:
        print(path.name, path.stat().st_size)


if __name__ == "__main__":
    main()
