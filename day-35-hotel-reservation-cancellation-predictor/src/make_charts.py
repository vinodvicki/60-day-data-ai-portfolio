"""Day 35 — five charts from processed CSVs (+ slim refit for curves).

Offline: reads data/processed/*.csv and the committed slim extract; the
ROC/PR curves refit both models on the training period exactly as the
pipeline does (deterministic, seed 42), so chart and CSV metrics agree.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

try:
    from src import data_pipeline, features, model
except ImportError:  # pragma: no cover - direct script execution
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from src import data_pipeline, features, model

ROOT: Path = Path(__file__).resolve().parents[1]
COLORS: dict[str, str] = {
    "logistic_regression": "#2563eb",
    "hist_gradient_boosting": "#dc2626",
}
LABELS: dict[str, str] = {
    "logistic_regression": "Logistic regression",
    "hist_gradient_boosting": "Hist. gradient boosting",
}


def _save(fig: Any, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def chart_curves(root: Path, out: Path) -> None:
    """01 — ROC + PR curves on the 2017 Jan-Aug test period."""
    slim = data_pipeline.read_slim(root / "data" / "raw")
    featured = features.add_features(slim)
    train, test = model.split_temporal(featured)
    fitted = model.fit_models(train)
    y_test = test[features.TARGET].to_numpy()
    metrics = pd.read_csv(root / "data" / "processed" / "model_metrics.csv")
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6))
    for name, fitted_model in fitted.items():
        risk = fitted_model.predict_risk(test)
        roc, pr = model.curve_points(y_test, risk)
        row = metrics[metrics["model"] == name].iloc[0]
        axes[0].plot(
            roc["fpr"],
            roc["tpr"],
            color=COLORS[name],
            label=f"{LABELS[name]} (AUC {row['roc_auc']:.3f})",
        )
        axes[1].plot(
            pr["recall"],
            pr["precision"],
            color=COLORS[name],
            label=f"{LABELS[name]} (PR-AUC {row['pr_auc']:.3f})",
        )
    prevalence = float(y_test.mean())
    axes[0].plot([0, 1], [0, 1], "--", color="grey", label="Chance (0.500)")
    axes[1].axhline(
        prevalence,
        linestyle="--",
        color="grey",
        label=f"Prevalence baseline ({prevalence:.3f})",
    )
    axes[0].set_xlabel("False positive rate")
    axes[0].set_ylabel("True positive rate")
    axes[0].set_title("ROC — test arrivals Jan-Aug 2017")
    axes[1].set_xlabel("Recall")
    axes[1].set_ylabel("Precision")
    axes[1].set_title("Precision-recall — test arrivals Jan-Aug 2017")
    for axis in axes:
        axis.legend(loc="best", fontsize=8)
        axis.grid(alpha=0.3)
    fig.suptitle(
        f"Leakage-free cancellation-risk ranking (test n={len(test):,}, "
        f"did-not-stay {prevalence:.1%})"
    )
    _save(fig, out / "01_roc_pr_curves.png")


def chart_calibration(root: Path, out: Path) -> None:
    """02 — calibration by predicted-risk decile."""
    table = pd.read_csv(root / "data" / "processed" / "calibration_deciles.csv")
    fig, axis = plt.subplots(figsize=(7.5, 5))
    axis.plot([0, 1], [0, 1], "--", color="grey", label="Perfect calibration")
    for name, group in table.groupby("model"):
        axis.plot(
            group["mean_predicted"],
            group["observed_rate"],
            marker="o",
            color=COLORS[str(name)],
            label=LABELS[str(name)],
        )
    axis.set_xlabel("Mean predicted risk (decile)")
    axis.set_ylabel("Observed did-not-stay rate")
    axis.set_title("Calibration on test arrivals Jan-Aug 2017 (deciles)")
    axis.legend(loc="best", fontsize=8)
    axis.grid(alpha=0.3)
    _save(fig, out / "02_calibration.png")


def chart_importance(root: Path, out: Path) -> None:
    """03 — HGB permutation importance (top 15)."""
    table = pd.read_csv(root / "data" / "processed" / "feature_importance.csv").head(15)
    fig, axis = plt.subplots(figsize=(8.5, 5.5))
    axis.barh(
        table["feature"][::-1],
        table["importance_mean"][::-1],
        xerr=table["importance_std"][::-1],
        color="#dc2626",
        alpha=0.85,
    )
    axis.set_xlabel("Permutation importance (ROC-AUC drop, test subsample)")
    axis.set_title("What the gradient-boosting model relies on (top 15)")
    axis.grid(axis="x", alpha=0.3)
    _save(fig, out / "03_feature_importance.png")


def chart_rates(root: Path, out: Path) -> None:
    """04 — observed did-not-stay rate by deposit / lead band / channel."""
    table = pd.read_csv(root / "data" / "processed" / "cancellation_rates.csv")
    panels = [
        ("Q1_deposit_type", "Deposit type"),
        ("Q2_lead_time_band", "Lead-time band (days)"),
        ("Q3_distribution_channel", "Distribution channel"),
    ]
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.6))
    for axis, (dimension, title) in zip(axes, panels, strict=True):
        group = table[table["dimension"] == dimension]
        if dimension == "Q2_lead_time_band":
            order = ["0-7", "8-30", "31-90", "91-180", "181-365", "366+"]
            group = group.set_index("category").loc[order].reset_index()
        bars = axis.bar(
            group["category"].astype(str),
            group["rate"] * 100,
            color="#2563eb",
            alpha=0.85,
        )
        for bar, (_, row) in zip(bars, group.iterrows(), strict=True):
            axis.text(
                bar.get_x() + bar.get_width() / 2,
                bar.get_height() + 1,
                f"{row['rate']:.1%}\nn={int(row['n']):,}",
                ha="center",
                va="bottom",
                fontsize=7,
            )
        axis.set_title(title)
        axis.set_ylabel("Did-not-stay rate (%)")
        axis.tick_params(axis="x", rotation=30, labelsize=8)
        axis.grid(axis="y", alpha=0.3)
        axis.set_ylim(0, max(105.0, float(group["rate"].max() * 115)))
    fig.suptitle(
        "Observed did-not-stay rate by booking feature (association only, "
        "all arrivals 2015-07-2017-08)"
    )
    _save(fig, out / "04_cancellation_rates.png")


def chart_tiers(root: Path, out: Path) -> None:
    """05 — risk-tier observed rate + lift, segment ROC-AUC panel."""
    tiers = pd.read_csv(root / "data" / "processed" / "risk_tiers.csv")
    segments = pd.read_csv(root / "data" / "processed" / "segment_performance.csv")
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
    bars = axes[0].bar(
        tiers["tier"], tiers["observed_rate"] * 100, color="#059669", alpha=0.85
    )
    for bar, (_, row) in zip(bars, tiers.iterrows(), strict=True):
        axes[0].text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 1,
            f"{row['observed_rate']:.1%}\nlift {row['lift_vs_prevalence']:.2f}x\n"
            f"n={int(row['n']):,}",
            ha="center",
            va="bottom",
            fontsize=7,
        )
    axes[0].set_xlabel("Predicted-risk tier (headline model, test period)")
    axes[0].set_ylabel("Observed did-not-stay rate (%)")
    axes[0].set_title("Risk tiers separate outcomes (test Jan-Aug 2017)")
    axes[0].grid(axis="y", alpha=0.3)
    axes[0].set_ylim(0, 112)
    hotel_channel = segments[
        segments["dimension"].isin(["hotel", "distribution_channel"])
    ].dropna(subset=["roc_auc"])
    labels = [
        f"{row['dimension']}: {row['category']} (n={int(row['n']):,})"
        for _, row in hotel_channel.iterrows()
    ]
    axes[1].barh(labels, hotel_channel["roc_auc"], color="#7c3aed", alpha=0.85)
    axes[1].axvline(0.5, linestyle="--", color="grey")
    axes[1].set_xlabel("ROC-AUC within segment (test period)")
    axes[1].set_title("Segment performance (headline model)")
    axes[1].tick_params(axis="y", labelsize=7)
    axes[1].grid(axis="x", alpha=0.3)
    _save(fig, out / "05_risk_tiers_segments.png")


def main(root: Path = ROOT) -> int:
    """Generate all five charts."""
    out = root / "outputs" / "charts"
    chart_curves(root, out)
    chart_calibration(root, out)
    chart_importance(root, out)
    chart_rates(root, out)
    chart_tiers(root, out)
    print(f"wrote 5 charts to {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
