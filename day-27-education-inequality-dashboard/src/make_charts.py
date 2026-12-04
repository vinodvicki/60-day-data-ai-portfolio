"""Day 27 — Education Inequality Dashboard: chart rendering.

Draws the 4 charts from the processed CSVs only, to scale, legible,
1280 px wide. Every rate is shown with its n. The classifier chart
recomputes ROC curves and confusion matrices in-memory from the
processed panel CSVs (re-training the two specified models at
random_state=42); no live API and no raw file are touched.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import confusion_matrix, roc_curve

from src import classify, stats

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
CHARTS = ROOT / "outputs" / "charts"

WIDTH_PX = 1280
DPI = 100
FIG_W = WIDTH_PX / DPI

COLOR_LOW = "#1565c0"
COLOR_MEDIUM = "#ef6c00"
COLOR_HIGH = "#c62828"
COLOR_GRID = "#e0e0e0"
BAND_COLORS = {"Low": COLOR_LOW, "Medium": COLOR_MEDIUM, "High": COLOR_HIGH}
MODEL_COLORS = {
    ("logistic_regression", "full"): "#1565c0",
    ("logistic_regression", "funding_only"): "#64b5f6",
    ("decision_tree", "full"): "#c62828",
    ("decision_tree", "funding_only"): "#ef9a9a",
}
MODEL_LABELS = {
    ("logistic_regression", "full"): "Logistic regression (full)",
    ("logistic_regression", "funding_only"): "Logistic regression (funding only)",
    ("decision_tree", "full"): "Decision tree (full)",
    ("decision_tree", "funding_only"): "Decision tree (funding only)",
}

plt.rcParams.update(
    {
        "font.size": 11,
        "axes.titlesize": 13,
        "axes.labelsize": 11,
        "xtick.labelsize": 10,
        "ytick.labelsize": 10,
        "legend.fontsize": 10,
        "figure.dpi": DPI,
    }
)


def _save(fig: plt.Figure, name: str) -> Path:
    CHARTS.mkdir(parents=True, exist_ok=True)
    path = CHARTS / name
    fig.savefig(path, dpi=DPI, bbox_inches="tight")
    plt.close(fig)
    return path


def load_panel() -> pd.DataFrame:
    """Combined panel from the 6 per-state CSVs."""
    frames = [
        pd.read_csv(PROCESSED / f"panel_{code.lower()}.csv", dtype={"leaid": str})
        for code in ["CA", "TX", "NY", "FL", "MA", "WY"]
    ]
    return pd.concat(frames, ignore_index=True)


def chart_01_funding_vs_graduation(panel: pd.DataFrame) -> Path:
    """Scatter of funding per pupil vs graduation rate, coloured by band."""

    fig, ax = plt.subplots(figsize=(FIG_W, 7.2))
    for band in ["Low", "Medium", "High"]:
        frame = panel[panel["poverty_band"] == band]
        ax.scatter(
            frame["funding_per_pupil"],
            frame["grad_rate_pct"],
            s=8,
            alpha=0.45,
            color=BAND_COLORS[band],
            label=f"{band} poverty (n={len(frame):,})",
        )
    x = panel["funding_per_pupil"].to_numpy(dtype=float)
    y = panel["grad_rate_pct"].to_numpy(dtype=float)
    slope, intercept = np.polyfit(x, y, 1)
    # Fit uses all rows; the display is truncated at $60,000 so the bulk
    # of the data stays legible (only 4 district-years lie above $60,000;
    # max $201,845).
    xs = np.array([0.0, 60000.0])
    ax.plot(
        xs, slope * xs + intercept, color="#212121", linewidth=2, label="Pooled OLS fit"
    )
    # Headline association per plan §6.1 is the within-state-year
    # demeaned r, not the pooled r (the fit line stays the pooled OLS fit).
    demeaned_frame = panel.copy()
    demeaned_frame["state_year"] = (
        demeaned_frame["state"] + "-" + demeaned_frame["year"].astype(str)
    )
    r_demeaned, _ = stats.demeaned_r(
        demeaned_frame, "funding_per_pupil", "grad_rate_pct", "state_year"
    )
    ax.set_title(
        "Funding per pupil vs graduation rate (district-years, 2015-2019)\n"
        f"Within-state-year demeaned Pearson r = {r_demeaned:.2f} "
        f"(n={len(panel):,}); points coloured by child-poverty band"
    )
    ax.set_xlabel("Funding per pupil (USD, current expenditure)")
    ax.set_ylabel("Graduation rate (%)")
    ax.set_xlim(0, 60000)
    ax.set_ylim(55, 101)
    ax.grid(color=COLOR_GRID, linewidth=0.7)
    ax.legend(loc="lower right")
    # No "$" in figure text: matplotlib treats it as mathtext and mangles
    # the string (found on visual inspection of the first render).
    fig.text(
        0.5,
        -0.01,
        "x-axis truncated at USD 60,000: 4 district-years above it (max USD 201,845) "
        "are not shown; the fit line uses all 10,659 rows.",
        ha="center",
        fontsize=9,
    )
    fig.tight_layout()
    return _save(fig, "01_funding_vs_graduation.png")


def chart_02_quintile_gap(
    panel: pd.DataFrame,
    summaries: pd.DataFrame,
    inference: pd.DataFrame | None = None,
) -> Path:
    """Cohort-weighted graduation rate by within-state-year funding quintile."""
    if inference is None:
        inference = pd.read_csv(PROCESSED / "inference.csv")
    rows = summaries[summaries["scope"] == "funding_quintile"].sort_values("level")
    fig, ax = plt.subplots(figsize=(FIG_W, 7.2))
    xs = list(range(len(rows)))
    heights = rows["grad_rate_w_pct"].to_numpy(dtype=float)
    bars = ax.bar(xs, heights, color="#1565c0", width=0.6)
    ax.set_ylim(min(60, heights.min() - 5), 100)
    for bar, (_, row) in zip(bars, rows.iterrows()):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 0.7,
            f"{row['grad_rate_w_pct']:.1f}%\n(n={int(row['n_districts']):,}, "
            f"cohort {int(row['n_cohort']):,})",
            ha="center",
            va="bottom",
            fontsize=10,
        )
    q5 = float(rows.loc[rows["level"] == "Q5", "grad_rate_w_pct"].iloc[0])
    q1 = float(rows.loc[rows["level"] == "Q1", "grad_rate_w_pct"].iloc[0])
    # 95% CI of the Q5-Q1 district-mean difference, from inference.csv
    # (plan §6.2: the gap is annotated with its CI).
    q5q1 = inference[inference["test"] == "ttest_q5_minus_q1"].iloc[0]
    ax.set_title(
        "Graduation rate by funding quintile (within state-year)\n"
        f"Cohort-weighted rate; Q5-Q1 gap = {q5 - q1:.1f} percentage points "
        f"(district-mean {float(q5q1['effect_size']):.1f} pp, 95% CI "
        f"{float(q5q1['ci_low']):.1f} to {float(q5q1['ci_high']):.1f}, "
        f"n={int(q5q1['n']):,})"
    )
    ax.set_xlabel("Funding quintile within state-year (Q1 lowest - Q5 highest)")
    ax.set_ylabel("Cohort-weighted graduation rate (%)")
    ax.set_xticks(xs)
    ax.set_xticklabels([f"Q{i}" for i in range(1, 6)])
    ax.grid(axis="y", color=COLOR_GRID, linewidth=0.7)
    fig.tight_layout()
    return _save(fig, "02_quintile_gap.png")


def chart_03_poverty_trends(panel: pd.DataFrame) -> Path:
    """Graduation-rate and funding trends 2015-2019 by poverty band."""
    fig, axes = plt.subplots(1, 2, figsize=(FIG_W, 6.4))
    for band in ["Low", "Medium", "High"]:
        frame = panel[panel["poverty_band"] == band]
        years = sorted(frame["year"].unique())
        rates = []
        funds = []
        ns = []
        for year in years:
            year_frame = frame[frame["year"] == year]
            total_cohort = year_frame["cohort_num"].sum()
            rates.append(
                (year_frame["grad_rate_pct"] * year_frame["cohort_num"]).sum()
                / total_cohort
            )
            funds.append(year_frame["funding_per_pupil"].median())
            ns.append(len(year_frame))
        axes[0].plot(
            years,
            rates,
            marker="o",
            color=BAND_COLORS[band],
            label=f"{band} (n={min(ns):,}-{max(ns):,}/yr)",
        )
        axes[1].plot(
            years,
            funds,
            marker="o",
            color=BAND_COLORS[band],
            label=f"{band} (n={min(ns):,}-{max(ns):,}/yr)",
        )
    axes[0].set_title("(a) Cohort-weighted graduation rate by poverty band")
    axes[0].set_xlabel("School year")
    axes[0].set_ylabel("Graduation rate (%)")
    axes[0].set_ylim(70, 100)
    axes[0].grid(color=COLOR_GRID, linewidth=0.7)
    axes[0].legend()
    axes[1].set_title("(b) Median funding per pupil by poverty band")
    axes[1].set_xlabel("School year")
    axes[1].set_ylabel("Median funding per pupil (USD)")
    axes[1].grid(color=COLOR_GRID, linewidth=0.7)
    axes[1].legend()
    fig.suptitle(
        "Funding and graduation trends, 2015-2019 (district-years)", fontsize=13
    )
    fig.text(
        0.5,
        -0.01,
        "Note: 2019 excludes Texas (the portal returns no EDFacts grad-rate rows for "
        "TX 2019), so 2019 is not directly comparable with 2015-2018.",
        ha="center",
        fontsize=9,
    )
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    return _save(fig, "03_poverty_trends.png")


def chart_04_classifier(panel: pd.DataFrame, metrics: pd.DataFrame) -> Path:
    """Confusion matrices (full variant) + ROC curves (both models x variants)."""
    fig = plt.figure(figsize=(FIG_W, 6.8))
    grid = fig.add_gridspec(2, 2, width_ratios=[1, 1.4], hspace=0.55, wspace=0.35)
    cm_axes = [fig.add_subplot(grid[0, 0]), fig.add_subplot(grid[1, 0])]
    for ax, model in zip(
        cm_axes, ["logistic_regression", "decision_tree"], strict=True
    ):
        _test_frame, y_test, y_pred = classify.predict_test(panel, "full", model)
        cm = confusion_matrix(y_test, y_pred, labels=[0, 1])
        ax.imshow(cm, cmap="Blues", vmin=0)
        title = (
            "Logistic regression (full)"
            if model == "logistic_regression"
            else "Decision tree (full)"
        )
        ax.set_title(f"{title}\ntest 2019 (n={len(y_test):,})", fontsize=10)
        ax.set_xticks([0, 1])
        ax.set_xticklabels(["pred low", "pred high"])
        ax.set_yticks([0, 1])
        ax.set_yticklabels(["true low", "true high"])
        for i in range(2):
            for j in range(2):
                ax.text(j, i, str(cm[i, j]), ha="center", va="center", fontsize=12)
    # ROC curves on the right (spanning both rows).
    roc_ax = fig.add_subplot(grid[:, 1])
    for _, row in metrics.sort_values(["model", "variant"], kind="stable").iterrows():
        model = str(row["model"])
        variant = str(row["variant"])
        X, y = classify.make_features(panel, variant)
        X_train, X_test, y_train, y_test = classify.split_by_year(X, y, panel["year"])
        pipe = classify._model(model)
        pipe.fit(X_train, y_train)
        proba = pipe.predict_proba(X_test)[:, 1]
        fpr, tpr, _ = roc_curve(y_test, proba)
        roc_ax.plot(
            fpr,
            tpr,
            color=MODEL_COLORS[(model, variant)],
            label=f"{MODEL_LABELS[(model, variant)]} (AUC {float(row['roc_auc']):.2f})",
        )
    roc_ax.plot([0, 1], [0, 1], color="#9e9e9e", linestyle="--", label="Chance")
    roc_ax.set_title("ROC curves, test year 2019", fontsize=11)
    roc_ax.set_xlabel("False positive rate")
    roc_ax.set_ylabel("True positive rate (high-class recall)")
    roc_ax.set_xlim(0, 1)
    roc_ax.set_ylim(0, 1.02)
    roc_ax.grid(color=COLOR_GRID, linewidth=0.7)
    roc_ax.legend(fontsize=9, loc="lower right")
    fig.suptitle(
        "Classifier: high-graduation district-years (test year 2019)",
        fontsize=13,
    )
    return _save(fig, "04_classifier.png")


def main() -> None:
    """Draw all 4 charts from the processed CSVs."""
    panel = load_panel()
    summaries = pd.read_csv(PROCESSED / "summaries.csv")
    inference = pd.read_csv(PROCESSED / "inference.csv")
    metrics = pd.read_csv(PROCESSED / "classifier_metrics.csv")
    paths = [
        chart_01_funding_vs_graduation(panel),
        chart_02_quintile_gap(panel, summaries, inference),
        chart_03_poverty_trends(panel),
        chart_04_classifier(panel, metrics),
    ]
    for path in paths:
        print(f"wrote {path} ({path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
