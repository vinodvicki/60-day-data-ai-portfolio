"""Five charts from processed CSVs only (plan section 6).

Bars start at zero, counts are labelled, and every chart that could be
misread carries its caveat in the subtitle.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
CHARTS_DIR = PROJECT_ROOT / "outputs" / "charts"

MODEL_LABELS = {
    "dummy": "Dummy",
    "rule": "Rule",
    "logistic": "Logistic",
    "logistic_calibrated": "Logistic (cal.)",
    "hgb": "HGB",
    "hgb_calibrated": "HGB (cal.)",
}
MODEL_ORDER = list(MODEL_LABELS)


def _save(fig: plt.Figure, name: str, charts_dir: Path) -> Path:
    charts_dir.mkdir(parents=True, exist_ok=True)
    path = charts_dir / name
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def _prevalence(processed_dir: Path) -> float:
    quality = pd.read_csv(processed_dir / "data_quality.csv", dtype=str)
    row = quality[quality["metric"] == "prevalence"].iloc[0]
    return float(row["value"])


def chart_segment_churn(
    processed_dir: Path = PROCESSED_DIR, charts_dir: Path = CHARTS_DIR
) -> Path:
    """01: churn rate by complains / status / tariff / charge band."""
    segments = pd.read_csv(processed_dir / "segment_churn_rates.csv")
    panels = [
        ("complains", "Complains"),
        ("status", "Status"),
        ("tariff_plan", "Tariff plan"),
        ("charge_band", "Charge band (ordinal)"),
    ]
    fig, axes = plt.subplots(1, 4, figsize=(12, 4.4), sharey=True)
    for axis, (segment_type, title) in zip(axes, panels, strict=True):
        part = segments[segments["segment_type"] == segment_type]
        labels = [str(s) for s in part["segment"]]
        rates = part["churn_rate"].to_numpy(dtype=float)
        axis.bar(range(len(part)), rates, color="#1f77b4")
        axis.axhline(_prevalence(processed_dir), color="#d62728", linestyle="--", lw=1)
        for i, (_, row) in enumerate(part.iterrows()):
            axis.text(
                i,
                float(row["churn_rate"]) + 0.02,
                f"n={int(row['n']):,}\n{int(row['positives'])} churn",
                ha="center",
                fontsize=7,
            )
        axis.set_xticks(range(len(part)))
        axis.set_xticklabels(labels, rotation=25, ha="right", fontsize=8)
        axis.set_title(title, fontsize=10)
        axis.set_ylim(0, 1.0)
    axes[0].set_ylabel("Churn rate by month 12")
    fig.suptitle(
        "Churn rate by segment (dashed = overall prevalence 0.157)\n"
        "Descriptive association, not causal effect; contractual n=245, "
        "6 churners",
        fontsize=11,
    )
    return _save(fig, "01_churn_rate_by_segment.png", charts_dir)


def chart_model_comparison(
    processed_dir: Path = PROCESSED_DIR, charts_dir: Path = CHARTS_DIR
) -> Path:
    """02: OOF vs test PR-AUC by model, prevalence baseline labelled."""
    metrics = pd.read_csv(processed_dir / "model_metrics.csv")
    fig, axis = plt.subplots(figsize=(10, 4.6))
    width = 0.38
    for offset, split, colour in (
        (-width / 2, "oof", "#7f7f7f"),
        (width / 2, "test", "#1f77b4"),
    ):
        part = metrics[metrics["split"] == split].set_index("model")
        values = [float(part.loc[m, "pr_auc"]) for m in MODEL_ORDER]
        positions = [i + offset for i in range(len(MODEL_ORDER))]
        axis.bar(positions, values, width=width, label=split.upper(), color=colour)
        for x, value in zip(positions, values, strict=True):
            axis.text(x, value + 0.02, f"{value:.3f}", ha="center", fontsize=8)
    axis.axhline(0.157143, color="#d62728", linestyle="--", lw=1)
    axis.text(
        len(MODEL_ORDER) - 0.5,
        0.175,
        "prevalence baseline 0.157",
        color="#d62728",
        fontsize=8,
        ha="right",
        bbox={"facecolor": "white", "alpha": 0.85, "edgecolor": "none", "pad": 1.5},
    )
    axis.set_xticks(range(len(MODEL_ORDER)))
    axis.set_xticklabels([MODEL_LABELS[m] for m in MODEL_ORDER], fontsize=9)
    axis.set_ylabel("PR-AUC (average precision)")
    axis.set_ylim(0, 1.12)
    axis.legend()
    axis.set_title(
        "Model comparison: PR-AUC, train OOF vs locked test\n"
        "Grouped holdout, test touched once; PR-AUC baseline = prevalence",
        fontsize=11,
    )
    return _save(fig, "02_model_comparison_pr_auc.png", charts_dir)


def chart_calibration(
    processed_dir: Path = PROCESSED_DIR, charts_dir: Path = CHARTS_DIR
) -> Path:
    """03: test calibration, calibrated models + uncalibrated headline."""
    bins = pd.read_csv(processed_dir / "calibration_bins.csv")
    test = bins[bins["split"] == "test"]
    # Headline is the calibrated model with the higher test PR-AUC in the
    # committed table; its uncalibrated twin is plotted beside it.
    metrics = pd.read_csv(processed_dir / "model_metrics.csv")
    test_metrics = metrics[metrics["split"] == "test"].set_index("model")
    headline = (
        "hgb"
        if float(test_metrics.loc["hgb_calibrated", "pr_auc"])
        >= float(test_metrics.loc["logistic_calibrated", "pr_auc"])
        else "logistic"
    )
    series = [
        ("logistic_calibrated", "Logistic (cal.)", "#1f77b4", "o"),
        ("hgb_calibrated", "HGB (cal.)", "#d62728", "s"),
        (headline, f"{MODEL_LABELS[headline]} (uncalibrated)", "#7f7f7f", "^"),
    ]
    fig, axis = plt.subplots(figsize=(7.5, 5.2))
    axis.plot([0, 1], [0, 1], color="black", linestyle="--", lw=1)
    for model_name, label, colour, marker in series:
        part = test[(test["model"] == model_name) & (test["n"] > 0)]
        axis.plot(
            part["mean_predicted"],
            part["observed_rate"],
            marker=marker,
            color=colour,
            label=label,
        )
        for _, row in part.iterrows():
            # Stagger the crowded bottom-left (n=422/499/520) and
            # right-edge (n=34/69/75) bin labels so none overlap;
            # every other label keeps the default offset.
            mean_predicted = float(row["mean_predicted"])
            if mean_predicted < 0.05:
                offset = {
                    "logistic_calibrated": (10, 11),
                    "hgb_calibrated": (10, 1),
                    headline: (10, 21),
                }[model_name]
            elif mean_predicted > 0.9:
                offset = {
                    "logistic_calibrated": (-24, 6),
                    "hgb_calibrated": (-10, 7),
                    headline: (-24, -13),
                }[model_name]
            else:
                offset = (4, 4)
            axis.annotate(
                f"{int(row['n'])}",
                (mean_predicted, float(row["observed_rate"])),
                textcoords="offset points",
                xytext=offset,
                fontsize=7,
                color=colour,
            )
    axis.set_xlabel("Mean predicted probability (test bin)")
    axis.set_ylabel("Observed churn rate (test bin)")
    axis.set_xlim(-0.02, 1.02)
    axis.set_ylim(-0.03, 1.09)
    axis.legend(loc="upper left")
    axis.set_title(
        "Calibration on the locked test set (labels = bin n)\n"
        "Platt fitted on train OOF only",
        fontsize=11,
    )
    return _save(fig, "03_calibration_curve.png", charts_dir)


def chart_alert_budgets(
    processed_dir: Path = PROCESSED_DIR, charts_dir: Path = CHARTS_DIR
) -> Path:
    """04: test precision@k and recall@k at 5/10/20% alert budgets."""
    budgets = pd.read_csv(processed_dir / "alert_budget_metrics.csv")
    test = budgets[budgets["split"] == "test"]
    models = ["rule", "logistic_calibrated", "hgb_calibrated"]
    colours = {
        "rule": "#7f7f7f",
        "logistic_calibrated": "#1f77b4",
        "hgb_calibrated": "#d62728",
    }
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), sharey=True)
    for axis, column, title in (
        (axes[0], "precision_at_k", "Precision@k (test)"),
        (axes[1], "recall_at_k", "Recall@k (test)"),
    ):
        width = 0.25
        for j, model_name in enumerate(models):
            part = test[test["model"] == model_name].sort_values("budget_pct")
            positions = [i + (j - 1) * width for i in range(len(part))]
            values = part[column].to_numpy(dtype=float)
            axis.bar(
                positions,
                values,
                width=width,
                color=colours[model_name],
                label=MODEL_LABELS[model_name],
            )
            for x, value, (_, row) in zip(
                positions, values, part.iterrows(), strict=True
            ):
                label = f"{value:.2f}"
                if column == "precision_at_k":
                    label += f"\nlift {float(row['lift_vs_prevalence']):.1f}x"
                axis.text(x, value + 0.02, label, ha="center", fontsize=7)
        ks = test[test["model"] == "rule"].sort_values("budget_pct")["k"].tolist()
        axis.set_xticks(range(3))
        axis.set_xticklabels(
            [f"top {pct}%\n(k={int(k)})" for pct, k in zip((5, 10, 20), ks)],
            fontsize=9,
        )
        axis.set_title(title, fontsize=10)
        axis.set_ylim(0, 1.18)
    axes[0].set_ylabel("Rate")
    axes[0].legend(fontsize=8)
    fig.suptitle(
        "Alert budgets on the locked test set (lift vs prevalence annotated)\n"
        "If the team can contact the top k% scored, how many churners are "
        "reached",
        fontsize=11,
    )
    return _save(fig, "04_alert_budget_precision_recall.png", charts_dir)


def chart_permutation_importance(
    processed_dir: Path = PROCESSED_DIR, charts_dir: Path = CHARTS_DIR
) -> Path:
    """05: OOF permutation importance, usage block highlighted."""
    importance = pd.read_csv(processed_dir / "permutation_importance.csv").sort_values(
        "rank"
    )
    labels = [str(v) for v in importance["feature_or_block"]]
    means = importance["mean_drop"].to_numpy(dtype=float)
    stds = importance["std_drop"].to_numpy(dtype=float)
    colours = [
        "#d62728" if block == "grouped_block" else "#1f77b4"
        for block in importance["block_type"]
    ]
    fig, axis = plt.subplots(figsize=(9.5, 5.4))
    positions = list(range(len(importance)))[::-1]
    axis.barh(positions, means, xerr=stds, color=colours, capsize=3)
    for y, value, std in zip(positions, means, stds, strict=True):
        axis.text(value + std + 0.012, y, f"{value:.3f}", va="center", fontsize=8)
    axis.set_yticks(positions)
    axis.set_yticklabels(labels, fontsize=9)
    axis.set_xlabel("Mean OOF PR-AUC drop when permuted (10 repeats, +/- sd)")
    axis.set_xlim(min(-0.03, float(means.min()) - 0.05), float(means.max()) * 1.18)
    model_name = str(importance["model"].iloc[0])
    axis.set_title(
        f"Permutation importance, headline model ({model_name}), train OOF\n"
        "Predictive contribution, not causal effect; correlated usage "
        "features share credit (usage block in red)",
        fontsize=11,
    )
    return _save(fig, "05_permutation_importance.png", charts_dir)


def make_all_charts(
    processed_dir: Path = PROCESSED_DIR, charts_dir: Path = CHARTS_DIR
) -> list[Path]:
    """Build exactly the 5 plan charts."""
    return [
        chart_segment_churn(processed_dir, charts_dir),
        chart_model_comparison(processed_dir, charts_dir),
        chart_calibration(processed_dir, charts_dir),
        chart_alert_budgets(processed_dir, charts_dir),
        chart_permutation_importance(processed_dir, charts_dir),
    ]


def main() -> None:
    """CLI entry point."""
    for path in make_all_charts():
        print(path)


if __name__ == "__main__":
    main()
