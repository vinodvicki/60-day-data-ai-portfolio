"""Five Day 43 charts from committed processed CSVs (matplotlib only)."""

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
NAVY, TEAL, AMBER, GREY = "#1f3a5f", "#1b9e8f", "#e8a33d", "#8a8d93"


def _save(fig: plt.Figure, name: str) -> Path:
    CHARTS.mkdir(parents=True, exist_ok=True)
    path = CHARTS / name
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def chart_curves() -> Path:
    pred = pd.read_csv(PROCESSED / "test_predictions.csv")
    metrics = pd.read_csv(PROCESSED / "model_metrics.csv")
    eng = pd.read_csv(PROCESSED / "engineered_model.csv")
    winner = str(eng["winner"].iloc[0])
    row = metrics[(metrics.model == winner) & (metrics.split == "test")].iloc[0]
    precision, recall, _ = precision_recall_curve(pred.label, pred.score)
    fpr, tpr, _ = roc_curve(pred.label, pred.score)
    prevalence = float(pred.label.mean())
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2))
    axes[0].plot(recall, precision, color=NAVY, lw=2)
    axes[0].axhline(
        prevalence, color=GREY, ls="--", lw=1, label=f"prevalence {prevalence:.3f}"
    )
    axes[0].plot(
        row.recall, row.precision, "o", color=AMBER, ms=9, label="operating point"
    )
    axes[0].set_xlabel("Recall (phishing caught)")
    axes[0].set_ylabel("Precision")
    axes[0].set_title(f"Precision-recall, test (PR-AUC {row.pr_auc:.4f})")
    axes[0].set_xlim(0, 1.02)
    axes[0].set_ylim(0, 1.02)
    axes[0].legend(loc="lower left", fontsize=8)
    axes[0].grid(alpha=0.25)
    axes[1].plot(fpr, tpr, color=TEAL, lw=2)
    axes[1].plot([0, 1], [0, 1], color=GREY, ls="--", lw=1)
    axes[1].plot(row.fpr, row.recall, "o", color=AMBER, ms=9, label="operating point")
    axes[1].set_xlabel("False-positive rate")
    axes[1].set_ylabel("True-positive rate")
    axes[1].set_title(f"ROC, test (ROC-AUC {row.roc_auc:.4f})")
    axes[1].set_xlim(0, 1.02)
    axes[1].set_ylim(0, 1.02)
    axes[1].legend(loc="lower right", fontsize=8)
    axes[1].grid(alpha=0.25)
    fig.suptitle(
        "Held-out test ranking — historical corpora, not a modern inbox", fontsize=10
    )
    return _save(fig, "01_pr_roc_curves.png")


def chart_threshold() -> Path:
    sweep = pd.read_csv(PROCESSED / "threshold_sweep.csv")
    eng = pd.read_csv(PROCESSED / "engineered_model.csv")
    threshold = float(eng["threshold"].iloc[0])
    fig, ax = plt.subplots(figsize=(9, 4.4))
    for split, style in (("validation", "-"), ("test", "--")):
        part = sweep[sweep.split == split]
        ax.plot(
            part.threshold,
            part.precision,
            style,
            color=NAVY,
            label=f"precision ({split})",
        )
        ax.plot(
            part.threshold, part.recall, style, color=TEAL, label=f"recall ({split})"
        )
        ax.plot(part.threshold, part.fpr, style, color=AMBER, label=f"FPR ({split})")
    ax.axvline(threshold, color=GREY, ls=":", lw=1.5)
    ax.annotate(
        f"operating threshold {threshold:.3f}\n(validation FPR<=1% rule)",
        xy=(threshold, 0.55),
        fontsize=8,
        xytext=(min(threshold + 0.08, 0.72), 0.45),
        arrowprops={"arrowstyle": "->", "color": GREY},
    )
    ax.set_xlabel("Score threshold")
    ax.set_ylabel("Rate")
    ax.set_ylim(0, 1.02)
    ax.set_title("Threshold tradeoff: false positives are the binding constraint")
    ax.legend(fontsize=8, ncol=3, loc="lower left")
    ax.grid(alpha=0.25)
    return _save(fig, "02_threshold_tradeoff.png")


def chart_calibration() -> Path:
    bins = pd.read_csv(PROCESSED / "calibration_bins.csv")
    valid = bins[bins.n > 0]
    fig, ax = plt.subplots(figsize=(7.5, 4.6))
    ax.plot([0, 1], [0, 1], color=GREY, ls="--", label="perfect calibration")
    sizes = 40 + 4 * valid.n
    ax.scatter(valid.mean_score, valid.observed_rate, s=sizes, color=NAVY, alpha=0.8)
    for row in valid.itertuples():
        ax.annotate(
            f"n={int(row.n)}",
            (row.mean_score, row.observed_rate),
            fontsize=7,
            xytext=(4, 4),
            textcoords="offset points",
        )
    ax.set_xlabel("Mean predicted score in bin")
    ax.set_ylabel("Observed phishing rate")
    ax.set_xlim(0, 1.02)
    ax.set_ylim(0, 1.02)
    ax.set_title("Calibration on held-out test (bubble size ~ bin count)")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.25)
    return _save(fig, "03_calibration.png")


def chart_coefficients() -> Path:
    top = pd.read_csv(PROCESSED / "top_terms.csv")
    pos = top[top.direction == "phishing"].nlargest(15, "coefficient")
    neg = top[top.direction == "legitimate"].nsmallest(15, "coefficient")
    both = pd.concat([neg, pos]).sort_values("coefficient")
    colors = [TEAL if v < 0 else NAVY for v in both.coefficient]
    fig, ax = plt.subplots(figsize=(9, 6.4))
    ax.barh(both.term, both.coefficient, color=colors)
    ax.axvline(0, color=GREY, lw=1)
    ax.set_xlabel("Logistic coefficient (TF-IDF term)")
    ax.set_title(
        "Strongest terms: phishing (navy) vs legitimate (teal)\n"
        "Era/source artefacts are visible — read with caveats",
        fontsize=10,
    )
    ax.grid(axis="x", alpha=0.25)
    return _save(fig, "04_top_coefficients.png")


def chart_subgroups() -> Path:
    sub = pd.read_csv(PROCESSED / "subgroup_metrics.csv")
    labels = {
        "spamassassin_easy_ham": "Easy ham\n(FPR)",
        "spamassassin_hard_ham": "Hard ham\n(FPR)",
        "nazario_phishing_2023": "Phishing 2023\n(miss rate)",
        "nazario_phishing_2024": "Phishing 2024\n(miss rate)",
    }
    sub = sub[sub.slice.isin(labels)].copy()
    sub["label"] = sub.slice.map(labels)
    order = list(labels.values())
    sub["label"] = pd.Categorical(sub["label"], order, ordered=True)
    sub = sub.sort_values("label")
    fig, ax = plt.subplots(figsize=(8.5, 4.4))
    bars = ax.bar(sub.label, 100 * sub.error_rate, color=[TEAL, AMBER, NAVY, NAVY])
    for bar, row in zip(bars, sub.itertuples(), strict=True):
        ax.annotate(
            f"{100 * row.error_rate:.2f}%\n(n={int(row.n)})",
            (bar.get_x() + bar.get_width() / 2, bar.get_height()),
            ha="center",
            va="bottom",
            fontsize=8,
        )
    ax.set_ylabel("Error rate at operating threshold (%)")
    ax.set_title("Where errors concentrate: hard ham is the FP stress test")
    ax.set_ylim(0, max(100 * sub.error_rate.max() * 1.35, 2))
    ax.grid(axis="y", alpha=0.25)
    return _save(fig, "05_subgroup_error_rates.png")


def main() -> None:
    for fn in (
        chart_curves,
        chart_threshold,
        chart_calibration,
        chart_coefficients,
        chart_subgroups,
    ):
        print(fn())


if __name__ == "__main__":
    main()
