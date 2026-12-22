"""Five charts for Day 45, drawn only from committed processed CSVs.

Synthetic data only: every title says so, and no chart estimates
performance on a real identity provider.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import precision_recall_curve

ROOT = Path(__file__).resolve().parent.parent
PROCESSED = ROOT / "data" / "processed"
CHARTS = ROOT / "outputs" / "charts"
NORMAL_COLOR = "#1e8449"
WINNER_COLOR = "#1a5276"
TYPE_COLORS = {
    "brute_force_burst": "#b03a2e",
    "impossible_travel": "#ca6f1e",
    "unusual_hour": "#7d3c98",
    "new_device_new_ip": "#2874a6",
    "success_after_failures": "#117a65",
}
TYPE_LABELS = {
    "brute_force_burst": "T1 brute force",
    "impossible_travel": "T2 impossible travel",
    "unusual_hour": "T3 unusual hour",
    "new_device_new_ip": "T4 new device+IP",
    "success_after_failures": "T5 success after failures",
}


def _save(fig: plt.Figure, name: str) -> Path:
    CHARTS.mkdir(parents=True, exist_ok=True)
    path = CHARTS / name
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def winner_name(metrics: pd.DataFrame) -> str:
    """Winner model name recorded in model_metrics.csv."""
    return str(metrics.loc[metrics["is_winner"] == 1, "model"].iloc[0])


def chart_composition(summary: pd.DataFrame) -> Path:
    """01: event composition by split/type (prevalence honesty)."""
    order = ["burn_in", "train", "validation", "test"]
    frame = summary.set_index("split").loc[order].reset_index()
    fig, axes = plt.subplots(
        1, 2, figsize=(13, 6), gridspec_kw={"width_ratios": [1, 1.4]}
    )
    bottom: np.ndarray = np.zeros(len(frame))
    axes[0].bar(frame["split"], frame["normal"], color=NORMAL_COLOR, label="normal")
    bottom = frame["normal"].to_numpy(dtype=float)
    for anomaly_type, color in TYPE_COLORS.items():
        values = frame[anomaly_type].to_numpy(dtype=float)
        axes[0].bar(
            frame["split"],
            values,
            bottom=bottom,
            color=color,
            label=TYPE_LABELS[anomaly_type],
        )
        bottom = bottom + values
    for x, row in enumerate(frame.itertuples()):
        axes[0].text(
            x,
            row.n * 1.01,
            f"n={row.n:,}\n{100 * row.prevalence:.2f}% anom.",
            ha="center",
            fontsize=8,
        )
    axes[0].set_ylabel("Events")
    axes[0].set_title("All events by split (normal bar to scale)")
    axes[0].legend(fontsize=7, loc="upper right")
    axes[0].set_ylim(0, frame["n"].max() * 1.18)

    scored = frame[frame["split"] != "burn_in"]
    x_positions = np.arange(len(TYPE_COLORS))
    width = 0.25
    for offset, split_name in enumerate(("train", "validation", "test")):
        row = scored[scored["split"] == split_name].iloc[0]
        values = [row[t] for t in TYPE_COLORS]
        bars = axes[1].bar(
            x_positions + (offset - 1) * width, values, width, label=split_name
        )
        for bar, value in zip(bars, values):
            axes[1].text(
                bar.get_x() + bar.get_width() / 2,
                value * 1.02,
                f"{int(value)}",
                ha="center",
                fontsize=7,
            )
    axes[1].set_xticks(x_positions)
    axes[1].set_xticklabels(
        [TYPE_LABELS[t] for t in TYPE_COLORS], rotation=18, ha="right", fontsize=8
    )
    axes[1].set_ylabel("Anomaly events")
    axes[1].set_title("Injected anomalies by type and split")
    axes[1].legend(fontsize=8)
    axes[1].set_ylim(0, max(scored[list(TYPE_COLORS)].max()) * 1.18)
    fig.suptitle("Synthetic login log composition (seed 42, burn-in has no anomalies)")
    return _save(fig, "01_event_composition.png")


def chart_pr_curves(validation: pd.DataFrame, metrics: pd.DataFrame) -> Path:
    """02: validation PR curves, rules vs ML vs prevalence floor."""
    y = validation["is_anomaly"].to_numpy(dtype=int)
    prevalence = float(y.mean())
    fig, ax = plt.subplots(figsize=(10, 6))
    series = (
        ("score_rules", "rules R1-R7 (weighted score)", "#7d6608"),
        ("score_isolation_forest", "IsolationForest (normal-only)", "#ca6f1e"),
        ("score_logistic", "logistic regression", "#117a65"),
        ("score_histgb", "HistGradientBoosting", WINNER_COLOR),
    )
    pr_by_model = {
        str(row.model): float(row.pr_auc)
        for row in metrics[metrics["split"] == "validation"].itertuples()
    }
    model_of_column = {
        "score_rules": "rules",
        "score_isolation_forest": "isolation_forest",
        "score_logistic": "logistic",
        "score_histgb": "histgb",
    }
    for column, label, color in series:
        precision, recall, _ = precision_recall_curve(y, validation[column])
        pr_auc = pr_by_model[model_of_column[column]]
        ax.plot(recall, precision, label=f"{label} (PR-AUC {pr_auc:.4f})", color=color)
    ax.axhline(
        prevalence,
        linestyle="--",
        color="grey",
        label=f"prevalence floor {prevalence:.4f}",
    )
    ax.set_xlabel("Recall (injected anomalies)")
    ax.set_ylabel("Precision")
    ax.set_xlim(0, 1.01)
    ax.set_ylim(0, 1.02)
    ax.set_title(
        "Precision-recall on full validation (synthetic)\n"
        f"winner by validation PR-AUC: {winner_name(metrics)}"
    )
    ax.legend(fontsize=8, loc="lower left")
    return _save(fig, "02_pr_curves.png")


def chart_threshold(
    validation: pd.DataFrame, sweep: pd.DataFrame, threshold: float
) -> Path:
    """03: val-B FPR/recall/precision vs threshold, budgets marked."""
    val_b = validation[pd.to_datetime(validation["timestamp"]) >= "2025-12-08"]
    y = val_b["is_anomaly"].to_numpy(dtype=int)
    scores = val_b["score_winner"].to_numpy(dtype=float)
    thresholds = np.unique(np.quantile(scores, np.linspace(0, 1, 201)))
    fprs, recalls, precisions = [], [], []
    for candidate in thresholds:
        pred = scores >= candidate
        tp = int((pred & (y == 1)).sum())
        fp = int((pred & (y == 0)).sum())
        fn = int((~pred & (y == 1)).sum())
        tn = int((~pred & (y == 0)).sum())
        fprs.append(fp / (fp + tn) if fp + tn else 0.0)
        recalls.append(tp / (tp + fn) if tp + fn else 0.0)
        precisions.append(tp / (tp + fp) if tp + fp else 0.0)
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.plot(thresholds, recalls, label="recall", color=WINNER_COLOR)
    ax.plot(thresholds, precisions, label="precision", color=NORMAL_COLOR)
    ax.plot(thresholds, fprs, label="FPR", color="#b03a2e")
    ax.axhline(0.01, linestyle=":", color="#b03a2e")
    ax.axvline(
        threshold,
        linestyle="--",
        color="black",
        label=f"frozen threshold {threshold:.4f} (val-B FPR <= 1%)",
    )
    winner_sweep = sweep[sweep["model"] != "rules"]
    for offset, row in enumerate(winner_sweep.itertuples()):
        ax.axvline(float(row.threshold), linestyle=":", color="grey", alpha=0.6)
        # Stagger label heights: the 1%/2% budget lines sit close
        # together (thresholds 0.0406/0.0171) and their labels collide
        # at a single height.
        ax.text(
            float(row.threshold),
            1.01 if offset % 2 == 0 else 0.90,
            f"{100 * float(row.fpr_budget):.1f}%",
            rotation=90,
            fontsize=8,
            ha="center",
            va="top",
            bbox={
                "boxstyle": "round,pad=0.15",
                "facecolor": "white",
                "edgecolor": "none",
                "alpha": 0.75,
            },
        )
    ax.set_xlabel("Winner score threshold")
    ax.set_ylabel("Rate on val-B")
    ax.set(xlim=(-0.03, 1.02), ylim=(-0.02, 1.05))
    ax.set_title(
        "Threshold tradeoff on val-B (synthetic; dotted lines = "
        "0.1/0.5/1/2% FPR budgets)"
    )
    ax.legend(fontsize=9, loc="center right")
    return _save(fig, "03_threshold_tradeoff.png")


def chart_type_recall(types: pd.DataFrame, slices: pd.DataFrame) -> Path:
    """04: per-type recall (Wilson) beside FPR by archetype (test)."""
    frame = types[types["anomaly_type"] != "all_anomalies"].copy()
    frame["label"] = frame["anomaly_type"].map(TYPE_LABELS)
    frame = frame.sort_values("recall")
    fig, axes = plt.subplots(
        1, 2, figsize=(13, 6), gridspec_kw={"width_ratios": [1.5, 1]}
    )
    colors = [TYPE_COLORS[t] for t in frame["anomaly_type"]]
    axes[0].barh(frame["label"], frame["recall"], color=colors)
    axes[0].errorbar(
        frame["recall"],
        frame["label"],
        xerr=[
            frame["recall"] - frame["wilson_low"],
            frame["wilson_high"] - frame["recall"],
        ],
        fmt="none",
        ecolor="black",
        capsize=4,
    )
    for y_pos, row in enumerate(frame.itertuples()):
        axes[0].text(
            min(row.wilson_high + 0.02, 1.02),
            y_pos,
            f"{int(row.flagged)}/{int(row.n_test)}",
            va="center",
            fontsize=8,
        )
    axes[0].set_xlim(0, 1.15)
    axes[0].set_xlabel("Recall at frozen threshold (test, Wilson 95% interval)")
    axes[0].set_title("Per-type recall: which injected anomalies are missed")

    ordered = slices.sort_values("fpr")
    axes[1].barh(ordered["archetype"], ordered["fpr"], color=NORMAL_COLOR)
    axes[1].errorbar(
        ordered["fpr"],
        ordered["archetype"],
        xerr=[
            ordered["fpr"] - ordered["wilson_low"],
            ordered["wilson_high"] - ordered["fpr"],
        ],
        fmt="none",
        ecolor="black",
        capsize=4,
    )
    for y_pos, row in enumerate(ordered.itertuples()):
        axes[1].text(
            row.wilson_high * 1.05,
            y_pos,
            f"{int(row.fp)}/{int(row.n_normal):,}",
            va="center",
            fontsize=8,
        )
    axes[1].set_xlim(0, max(0.02, float(ordered["wilson_high"].max()) * 1.35))
    axes[1].set_xlabel("False-positive rate on normal logins (test)")
    axes[1].set_title("FPR by user archetype")
    fig.suptitle("Where the frozen threshold succeeds and fails (synthetic test set)")
    return _save(fig, "04_type_recall_archetype_fpr.png")


def chart_calibration(calibration: pd.DataFrame) -> Path:
    """05: test calibration bins vs diagonal, counts annotated."""
    frame = calibration[calibration["n"] > 0]
    model = str(calibration["model"].iloc[0])
    fig, ax = plt.subplots(figsize=(8, 6))
    ax.plot([0, 1], [0, 1], linestyle="--", color="grey", label="perfect")
    ax.plot(
        frame["mean_score"],
        frame["observed_rate"],
        marker="o",
        color=WINNER_COLOR,
        label=f"{model} calibrated (test)",
    )
    for row in frame.itertuples():
        ax.annotate(
            f"n={int(row.n):,}",
            (row.mean_score, row.observed_rate),
            textcoords="offset points",
            xytext=(6, 6),
            fontsize=8,
        )
    ax.set_xlabel("Mean calibrated score")
    ax.set_ylabel("Observed injected-anomaly rate")
    ax.set_xlim(-0.02, 1.02)
    ax.set_ylim(-0.02, 1.02)
    ax.set_title(f"Calibration on test, equal-width bins (synthetic; {model})")
    ax.legend()
    return _save(fig, "05_calibration.png")


def main() -> None:
    summary = pd.read_csv(PROCESSED / "split_summary.csv")
    validation = pd.read_csv(PROCESSED / "validation_predictions.csv.gz")
    metrics = pd.read_csv(PROCESSED / "model_metrics.csv")
    sweep = pd.read_csv(PROCESSED / "threshold_sweep.csv")
    types = pd.read_csv(PROCESSED / "type_metrics.csv")
    slices = pd.read_csv(PROCESSED / "slice_metrics.csv")
    calibration = pd.read_csv(PROCESSED / "calibration_bins.csv")
    winner = winner_name(metrics)
    threshold = float(
        metrics[(metrics["model"] == winner) & (metrics["split"] == "test")][
            "threshold"
        ].iloc[0]
    )
    paths = [
        chart_composition(summary),
        chart_pr_curves(validation, metrics),
        chart_threshold(validation, sweep, threshold),
        chart_type_recall(types, slices),
        chart_calibration(calibration),
    ]
    for path in paths:
        print(path.name, path.stat().st_size)


if __name__ == "__main__":
    main()
