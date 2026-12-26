"""Exactly five charts from processed CSVs only (no fitting, no network).

Every chart carries the synthetic / contemporaneous-classification
subtitle, counts and denominators on-chart, and share axes from zero.
"""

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
SUBTITLE = (
    "Synthetic AI4I 2020 records — contemporaneous classification, "
    "not real-machine prediction"
)
COLORS = {
    "logreg_raw": "#0072B2",
    "logreg_engineered": "#009E73",
    "random_forest_engineered": "#D55E00",
    "rules_strict": "#000000",
    "rules_plus_twf": "#7f7f7f",
}
LABELS = {
    "logreg_raw": "LogReg raw",
    "logreg_engineered": "LogReg engineered (rule recovery)",
    "random_forest_engineered": "Random forest engineered (rule recovery)",
    "rules_strict": "Rules strict (HDF/PWF/OSF)",
    "rules_plus_twf": "Rules + wear>=200",
}
ML = ["logreg_raw", "logreg_engineered", "random_forest_engineered"]


def _finish(fig: plt.Figure, path: Path) -> None:
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def chart01(processed: Path, out: Path) -> None:
    summary = pd.read_csv(processed / "class_and_type_summary.csv")
    overall = summary[summary["Type"] == "ALL"].iloc[0]
    modes = ["TWF", "HDF", "PWF", "OSF", "RNF"]
    counts = [int(overall[m]) for m in modes]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.8))
    axes[0].bar(modes, counts, color="#0072B2")
    for mode, count in zip(modes, counts, strict=True):
        axes[0].annotate(str(count), (mode, count + 14), ha="center", va="bottom")
    axes[0].plot(["TWF"], [51], marker="x", color="#D55E00", markersize=11, mew=2)
    axes[0].plot(["RNF"], [5], marker="x", color="#D55E00", markersize=11, mew=2)
    axes[0].annotate(
        "documented 51",
        ("TWF", 51),
        xytext=(6, 8),
        textcoords="offset points",
        fontsize=8,
    )
    axes[0].annotate(
        "documented 5",
        ("RNF", 5),
        xytext=(6, 8),
        textcoords="offset points",
        fontsize=8,
    )
    axes[0].axhline(339, color="#D55E00", linestyle="--")
    axes[0].annotate("Machine failure = 339", (4, 339), ha="right", va="bottom")
    axes[0].set_ylim(0, 380)
    axes[0].set_ylabel("records (of 10,000)")
    axes[0].set_title("A. Failure-mode positives (sum 373 > 339: overlap)")
    by_type = summary[summary["Type"] != "ALL"]
    rates = by_type["failure_rate"] * 100
    axes[1].bar(by_type["Type"], rates, color="#009E73")
    for _, row in by_type.iterrows():
        axes[1].annotate(
            f"{row['failure_rate'] * 100:.2f}%\n{int(row['failures'])}/{int(row['n']):,}",
            (row["Type"], row["failure_rate"] * 100),
            ha="center",
            va="bottom",
            fontsize=9,
        )
    axes[1].axhline(3.39, color="#D55E00", linestyle="--")
    axes[1].annotate("overall 3.39%", (2, 3.39), ha="right", va="bottom")
    axes[1].set_ylim(0, max(rates) * 1.35)
    axes[1].set_ylabel("failure rate (%)")
    axes[1].set_title("B. Failure rate by Type")
    fig.suptitle(f"Failure modes and prevalence\n{SUBTITLE}", fontsize=11)
    _finish(fig, out / "01_failure_modes_and_prevalence.png")


def chart02(processed: Path, out: Path) -> None:
    preds = pd.read_csv(processed / "test_predictions.csv")
    metrics = pd.read_csv(processed / "model_metrics.csv")
    test_metrics = metrics[metrics["split"] == "test"].set_index("model")
    y = preds["actual_machine_failure_posthoc"]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.8))
    for model_id in ML:
        score = preds[f"score_{model_id}"]
        precision, recall, _ = precision_recall_curve(y, score)
        axes[0].plot(
            recall,
            precision,
            color=COLORS[model_id],
            label=f"{LABELS[model_id]} PR-AUC={test_metrics.loc[model_id, 'pr_auc']:.3f}",
        )
        fpr, tpr, _ = roc_curve(y, score)
        axes[1].plot(
            fpr,
            tpr,
            color=COLORS[model_id],
            label=f"{LABELS[model_id]} ROC-AUC={test_metrics.loc[model_id, 'roc_auc']:.3f}",
        )
    for rule in ("rules_strict", "rules_plus_twf"):
        row = test_metrics.loc[rule]
        axes[0].plot(
            row["recall"],
            row["precision"],
            marker="D",
            color=COLORS[rule],
            markersize=8,
            linestyle="none",
            label=f"{LABELS[rule]} point",
        )
    axes[0].axhline(0.034, color="grey", linestyle="--")
    axes[0].annotate("random baseline = prevalence 0.034", (0.55, 0.06), fontsize=8)
    axes[0].set_xlabel("recall (test: 68 failures / 2,000)")
    axes[0].set_ylabel("precision")
    axes[0].set_xlim(0, 1)
    axes[0].set_ylim(0, 1.02)
    axes[0].set_title("A. Precision-recall (headline)")
    axes[0].legend(fontsize=7.5, loc="lower left")
    axes[1].plot([0, 1], [0, 1], color="grey", linestyle="--")
    axes[1].set_xlabel("false positive rate")
    axes[1].set_ylabel("true positive rate")
    axes[1].set_title("B. ROC (secondary: flatters at low prevalence)")
    axes[1].legend(fontsize=7.5, loc="lower right")
    fig.suptitle(f"ML vs documented rules on held-out test\n{SUBTITLE}", fontsize=11)
    _finish(fig, out / "02_pr_roc_curves.png")


def chart03(processed: Path, out: Path) -> None:
    budget = pd.read_csv(processed / "alert_budget.csv")
    metrics = pd.read_csv(processed / "model_metrics.csv")
    test_metrics = metrics[metrics["split"] == "test"].set_index("model")
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.8), sharex=True)
    for model_id in ML:
        part = budget[budget["model"] == model_id]
        axes[0].plot(
            part["budget_pct"],
            part["precision_at_budget"],
            marker="o",
            color=COLORS[model_id],
            label=LABELS[model_id],
        )
        axes[1].plot(
            part["budget_pct"],
            part["recall_at_budget"],
            marker="o",
            color=COLORS[model_id],
            label=LABELS[model_id],
        )
        for _, row in part.iterrows():
            axes[0].annotate(
                f"{int(row['tp'])}/{int(row['alerts'])}",
                (row["budget_pct"], row["precision_at_budget"]),
                xytext=(0, 6),
                textcoords="offset points",
                ha="center",
                fontsize=7.5,
            )
    for rule in ("rules_strict", "rules_plus_twf"):
        row = test_metrics.loc[rule]
        axes[0].plot(
            row["alert_rate"] * 100,
            row["precision"],
            marker="D",
            color=COLORS[rule],
            markersize=8,
            linestyle="none",
            label=f"{LABELS[rule]} ({int(row['alerts'])} alerts)",
        )
        axes[1].plot(
            row["alert_rate"] * 100,
            row["recall"],
            marker="D",
            color=COLORS[rule],
            markersize=8,
            linestyle="none",
        )
    axes[0].axhline(0.034, color="grey", linestyle="--")
    axes[0].annotate("prevalence 0.034", (5.5, 0.06), fontsize=8)
    for ax, title, ylabel in (
        (axes[0], "A. Precision@budget (TP/alerts labelled)", "precision"),
        (axes[1], "B. Recall@budget (of 68 test failures)", "recall"),
    ):
        ax.set_xscale("log")
        ax.set_xticks([1, 2, 5, 10])
        ax.set_xticklabels(["1%\n20", "2%\n40", "5%\n100", "10%\n200"])
        ax.set_xlabel("alert budget (% of 2,000 test records / alerts)")
        ax.set_ylabel(ylabel)
        ax.set_ylim(0, 1.08)
        ax.set_title(title)
    axes[0].legend(fontsize=7.5)
    fig.suptitle(
        f"Alert budget: precision bought per inspection budget\n{SUBTITLE}", fontsize=11
    )
    _finish(fig, out / "03_alert_budget.png")


def chart04(processed: Path, out: Path) -> None:
    per_mode = pd.read_csv(processed / "per_mode_recall.csv")
    models = list(dict.fromkeys(per_mode["model"]))
    modes = ["TWF", "HDF", "PWF", "OSF", "RNF"]
    fig, ax = plt.subplots(figsize=(11, 4.8))
    width = 0.8 / len(models)
    for i, model_id in enumerate(models):
        part = per_mode[per_mode["model"] == model_id].set_index("mode")
        positions = [j + (i - (len(models) - 1) / 2) * width for j in range(5)]
        values = [
            part.loc[m, "recall"] if pd.notna(part.loc[m, "recall"]) else 0
            for m in modes
        ]
        label = LABELS.get(model_id, model_id)
        if model_id not in ("rules_strict", "rules_plus_twf"):
            label = f"Primary: {label}"
        ax.bar(
            positions,
            values,
            width=width,
            color=COLORS.get(model_id, "#56B4E9"),
            label=label,
        )
        for pos, mode in zip(positions, modes, strict=True):
            denom = int(part.loc[mode, "denominator_mode_and_failure"])
            caught = int(part.loc[mode, "caught"])
            height = part.loc[mode, "recall"]
            ax.annotate(
                f"{caught}/{denom}",
                (pos, height if pd.notna(height) else 0),
                ha="center",
                va="bottom",
                fontsize=8,
                rotation=0,
            )
    ax.set_xticks(range(5))
    ax.set_xticklabels(
        [
            "TWF\npartly random",
            "HDF\nrule",
            "PWF\nrule",
            "OSF\nrule",
            "RNF\nfully random",
        ]
    )
    ax.set_ylabel("recall within mode (test, mode and failure)")
    ax.set_ylim(0, 1.18)
    ax.annotate(
        "TWF/RNF: random by construction — recall ceiling",
        (0.5, 1.1),
        ha="center",
        fontsize=9,
    )
    ax.legend(fontsize=8, loc="center left", bbox_to_anchor=(0.01, 0.55))
    fig.suptitle(
        f"Per-mode recall (denominators labelled caught/total)\n{SUBTITLE}", fontsize=11
    )
    _finish(fig, out / "04_per_mode_recall.png")


def chart05(processed: Path, out: Path) -> None:
    bins = pd.read_csv(processed / "calibration_bins.csv")
    preds = pd.read_csv(processed / "test_predictions.csv")
    metrics = pd.read_csv(processed / "model_metrics.csv")
    primary_row = metrics[(metrics["split"] == "test") & (metrics["is_primary"])].iloc[
        0
    ]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.8))
    for version, color, marker in (
        ("uncalibrated", "#7f7f7f", "s"),
        ("calibrated", "#D55E00", "o"),
    ):
        part = bins[(bins["score_version"] == version) & (bins["n"] > 0)]
        axes[0].plot(
            part["mean_score"],
            part["observed_failure_rate"],
            marker=marker,
            color=color,
            label=version,
        )
        for _, row in part.iterrows():
            if version != "calibrated":
                continue
            axes[0].annotate(
                f"n={int(row['n'])}",
                (row["mean_score"], row["observed_failure_rate"]),
                xytext=(4, 4),
                textcoords="offset points",
                fontsize=7,
            )
    axes[0].plot([0, 1], [0, 1], color="grey", linestyle="--", label="perfect")
    axes[0].set_xlabel("mean score in bin (test)")
    axes[0].set_ylabel("observed failure rate")
    axes[0].set_xlim(0, 1)
    axes[0].set_ylim(0, 1.05)
    axes[0].set_title(
        f"A. Reliability (Brier calibrated {primary_row['brier']:.4f} vs "
        f"uncalibrated {primary_row['brier_uncalibrated']:.4f})"
    )
    axes[0].legend(fontsize=8)
    scores = preds["primary_risk_score_calibrated"]
    outcome = preds["actual_machine_failure_posthoc"]
    axes[1].hist(
        scores[outcome == 0],
        bins=20,
        range=(0, 1),
        color="#0072B2",
        alpha=0.75,
        label=f"no failure (n={int((outcome == 0).sum()):,})",
    )
    axes[1].hist(
        scores[outcome == 1],
        bins=20,
        range=(0, 1),
        color="#D55E00",
        alpha=0.85,
        label=f"failure post-hoc (n={int((outcome == 1).sum())})",
    )
    axes[1].set_yscale("log")
    axes[1].axvline(primary_row["threshold"], color="black", linestyle="--")
    axes[1].annotate(
        f"chosen threshold {primary_row['threshold']:.3f}",
        (primary_row["threshold"] + 0.015, 60),
        rotation=90,
        fontsize=8,
    )
    axes[1].set_xlabel("primary calibrated risk score (test)")
    axes[1].set_ylabel("records (log scale)")
    axes[1].set_title("B. Score distribution by post-hoc outcome")
    axes[1].legend(fontsize=8)
    fig.suptitle(f"Calibration and scores (primary model)\n{SUBTITLE}", fontsize=11)
    _finish(fig, out / "05_calibration_and_scores.png")


def make_all(processed: Path = PROCESSED, out: Path = CHARTS) -> list[Path]:
    """Build exactly the five planned charts."""
    out.mkdir(parents=True, exist_ok=True)
    chart01(processed, out)
    chart02(processed, out)
    chart03(processed, out)
    chart04(processed, out)
    chart05(processed, out)
    return sorted(out.glob("*.png"))


def main() -> None:
    paths = make_all()
    print(f"wrote {len(paths)} charts to {CHARTS}")


if __name__ == "__main__":
    main()
