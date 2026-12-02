"""Day 25 — Student Performance Analytics: chart rendering.

Draws the 4 charts from the processed CSVs only, to scale, legible,
1280 px wide. Absences are shown banded, never on a linear axis to
75 (brief §1.6 — one student has 75 absences).
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
CHARTS = ROOT / "outputs" / "charts"

WIDTH_PX = 1280
DPI = 100
FIG_W = WIDTH_PX / DPI

COLOR_MAT = "#1565c0"
COLOR_POR = "#ef6c00"
COLOR_FAIL = "#c62828"
COLOR_PASS = "#2e7d32"
COLOR_GRID = "#e0e0e0"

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


def chart_01_grade_distribution(students: pd.DataFrame) -> Path:
    """G3 histograms by subject, pass line at 10, pass rates annotated."""
    fig, axes = plt.subplots(1, 2, figsize=(FIG_W, 5.2), sharey=True)
    for ax, subject, color in [
        (axes[0], "Mathematics", COLOR_MAT),
        (axes[1], "Portuguese", COLOR_POR),
    ]:
        grades = students.loc[students["subject"] == subject, "G3"]
        ax.hist(
            grades,
            bins=np.arange(-0.5, 21, 1),
            color=color,
            alpha=0.85,
            edgecolor="white",
            linewidth=0.5,
        )
        ax.axvline(
            10, color=COLOR_FAIL, linestyle="--", linewidth=1.5, label="Pass mark (10)"
        )
        n = len(grades)
        passed = int((grades >= 10).sum())
        zero = int((grades == 0).sum())
        ax.set_title(f"{subject} (n={n})\nPass {passed}/{n} = {100 * passed / n:.1f}%")
        ax.set_xlabel("Final grade G3 (0–20)")
        ax.set_xlim(-1, 21)
        ax.grid(axis="y", color=COLOR_GRID, linewidth=0.5)
        ax.legend(loc="upper left")
        ax.text(
            0.98,
            0.92,
            f"G3 = 0: {zero} students",
            transform=ax.transAxes,
            ha="right",
            va="top",
            fontsize=10,
            bbox={"facecolor": "white", "edgecolor": COLOR_GRID, "pad": 3},
        )
    axes[0].set_ylabel("Students")
    fig.suptitle("Final grade (G3) distribution by subject", fontsize=14)
    fig.tight_layout()
    return _save(fig, "01_grade_distribution.png")


def chart_02_relationships(students: pd.DataFrame, correlations: pd.DataFrame) -> Path:
    """G3 vs G2 scatter + G3 vs absence-band means (banded, never linear to 75)."""
    fig, axes = plt.subplots(1, 2, figsize=(FIG_W, 5.2))
    ax = axes[0]
    for subject, color in [("Mathematics", COLOR_MAT), ("Portuguese", COLOR_POR)]:
        frame = students[students["subject"] == subject]
        ax.scatter(
            frame["G2"], frame["G3"], s=14, alpha=0.45, color=color, label=subject
        )
    ax.axhline(10, color=COLOR_FAIL, linestyle="--", linewidth=1)
    ax.axvline(10, color=COLOR_FAIL, linestyle="--", linewidth=1)
    ax.set_xlabel("Second-period grade G2 (0–20)")
    ax.set_ylabel("Final grade G3 (0–20)")
    ax.set_title("G3 vs G2 — past grades track the final grade")
    ax.set_xlim(-1, 21)
    ax.set_ylim(-1, 21)
    ax.grid(color=COLOR_GRID, linewidth=0.5)
    ax.legend(loc="upper left")
    combined = correlations[
        (correlations["variable"] == "G2") & (correlations["subject"] == "Combined")
    ].iloc[0]
    ax.text(
        0.98,
        0.04,
        f"r = {combined['r']:.2f} (n=1,044)",
        transform=ax.transAxes,
        ha="right",
        va="bottom",
        fontsize=10,
        bbox={"facecolor": "white", "edgecolor": COLOR_GRID, "pad": 3},
    )

    ax = axes[1]
    summaries = pd.read_csv(PROCESSED / "summaries.csv")
    bands = summaries[
        (summaries["grouping"] == "abs_band") & (summaries["subject"] == "Combined")
    ]
    order = ["0", "1–5", "6–10", "11–20", "21+"]
    bands = bands.set_index("level").loc[order].reset_index()
    x = np.arange(len(bands))
    ax.errorbar(
        x,
        bands["mean_g3"],
        yerr=[bands["mean_g3"] - bands["ci_low"], bands["ci_high"] - bands["mean_g3"]],
        fmt="o",
        color=COLOR_MAT,
        capsize=5,
        markersize=7,
        linewidth=1.5,
    )
    for xi, mean, hi, n in zip(x, bands["mean_g3"], bands["ci_high"], bands["n"]):
        ax.text(
            xi,
            float(hi) + 0.35,
            f"{float(mean):.2f}\n(n={int(n)})",
            ha="center",
            va="bottom",
            fontsize=9,
        )
    ax.set_xticks(x)
    ax.set_xticklabels([f"{lvl}\nabsences" for lvl in bands["level"]])
    ax.set_ylabel("Mean final grade G3")
    ax.set_ylim(8.5, 13.5)
    ax.set_title("Mean G3 by absence band — no smooth gradient")
    ax.grid(axis="y", color=COLOR_GRID, linewidth=0.5)
    combined_abs = correlations[
        (correlations["variable"] == "absences")
        & (correlations["subject"] == "Combined")
    ].iloc[0]
    ax.text(
        0.98,
        0.04,
        f"linear r = {combined_abs['r']:.2f}, p = {combined_abs['p_value']:.2f}",
        transform=ax.transAxes,
        ha="right",
        va="bottom",
        fontsize=10,
        bbox={"facecolor": "white", "edgecolor": COLOR_GRID, "pad": 3},
    )
    fig.suptitle(
        "How attendance, past grades and study behaviour relate to G3", fontsize=14
    )
    fig.tight_layout()
    return _save(fig, "02_relationships.png")


def chart_03_group_means() -> Path:
    """Mean G3 with 95% CIs: by studytime, by past failures, by absence band."""
    summaries = pd.read_csv(PROCESSED / "summaries.csv")
    fig, axes = plt.subplots(1, 3, figsize=(FIG_W, 5.2), sharey=True)
    panels = [
        (
            "studytime",
            "Mean G3 by weekly study time",
            ["1\n<2 h", "2\n2–5 h", "3\n5–10 h", "4\n>10 h"],
        ),
        ("failures", "Mean G3 by past class failures", ["0", "1", "2", "3"]),
        ("abs_band", "Mean G3 by absence band", ["0", "1–5", "6–10", "11–20", "21+"]),
    ]
    for ax, (grouping, title, labels) in zip(axes, panels):
        frame = summaries[
            (summaries["grouping"] == grouping) & (summaries["subject"] == "Combined")
        ].copy()
        frame["level"] = frame["level"].astype(str)
        order = [str(v) for v in frame["level"]]
        if grouping == "studytime":
            order = ["1", "2", "3", "4"]
        frame = frame.set_index("level").loc[order].reset_index()
        x = np.arange(len(frame))
        ax.errorbar(
            x,
            frame["mean_g3"],
            yerr=[
                frame["mean_g3"] - frame["ci_low"],
                frame["ci_high"] - frame["mean_g3"],
            ],
            fmt="o",
            color=COLOR_MAT,
            capsize=5,
            markersize=7,
            linewidth=1.5,
        )
        for xi, mean, hi, n in zip(x, frame["mean_g3"], frame["ci_high"], frame["n"]):
            ax.text(
                xi,
                float(hi) + 0.3,
                f"{float(mean):.2f}\n(n={int(n)})",
                ha="center",
                va="bottom",
                fontsize=9,
            )
        ax.set_xticks(x)
        ax.set_xticklabels(labels)
        ax.set_title(title)
        ax.grid(axis="y", color=COLOR_GRID, linewidth=0.5)
    axes[0].set_ylabel("Mean final grade G3")
    axes[0].set_ylim(5.5, 14.2)
    fig.suptitle(
        "Group means with 95% confidence intervals (combined, n=1,044)", fontsize=14
    )
    fig.tight_layout()
    return _save(fig, "03_group_means.png")


def chart_04_classifier(metrics: pd.DataFrame, students: pd.DataFrame) -> Path:
    """Confusion matrices (G1+G2) + ROC curves for both models × both variants."""
    from sklearn.metrics import roc_curve

    from src import classify

    fig, axes = plt.subplots(1, 2, figsize=(FIG_W, 5.2))
    ax = axes[0]
    x, y = classify.make_features(students, "G1+G2")
    # Re-train deterministically (same split, same seed as the pipeline).
    x_train, x_test2, y_train, y_test2 = classify.split_data(x, y)
    matrices = {}
    for model in ["logistic_regression", "decision_tree"]:
        res = classify.train_evaluate(x_train, y_train, x_test2, y_test2, model)
        matrices[model] = (
            int(res["tn"]),
            int(res["fp"]),
            int(res["fn"]),
            int(res["tp"]),
        )
    labels = ["Logistic\nregression", "Decision\ntree (depth 3)"]
    width = 0.2
    xs = np.arange(2)
    tps = [matrices[m][3] for m in ["logistic_regression", "decision_tree"]]
    fns = [matrices[m][2] for m in ["logistic_regression", "decision_tree"]]
    fps = [matrices[m][1] for m in ["logistic_regression", "decision_tree"]]
    tns = [matrices[m][0] for m in ["logistic_regression", "decision_tree"]]
    ax.bar(xs - width * 1.65, tps, width, label="Fail caught (TP)", color=COLOR_FAIL)
    ax.bar(xs - width * 0.55, fns, width, label="Fail missed (FN)", color="#ef9a9a")
    ax.bar(xs + width * 0.55, fps, width, label="Pass flagged (FP)", color="#ffcc80")
    ax.bar(xs + width * 1.65, tns, width, label="Pass correct (TN)", color=COLOR_PASS)
    for xi, vals in zip(xs, zip(tps, fns, fps, tns)):
        for j, v in enumerate(vals):
            ax.text(
                xi + width * (j * 1.1 - 1.65),
                v + 3,
                str(v),
                ha="center",
                fontsize=9,
                bbox={"facecolor": "white", "edgecolor": "none", "pad": 1},
            )
    ax.set_xticks(xs)
    ax.set_xticklabels(labels)
    ax.set_xlim(-0.75, 1.95)
    ax.set_ylabel("Test students (n=209, 46 fail)")
    ax.set_title("Confusion counts, G1+G2 variant")
    ax.legend(fontsize=9, loc="upper left")
    ax.grid(axis="y", color=COLOR_GRID, linewidth=0.5)
    ax.set_ylim(0, 195)

    ax = axes[1]
    for model, color, style in [
        ("logistic_regression", COLOR_MAT, "-"),
        ("decision_tree", COLOR_POR, "-"),
    ]:
        for variant, marker in [("G1+G2", "o"), ("G1-only", "s")]:
            xv, yv = classify.make_features(students, variant)
            x_tr, x_te, y_tr, y_te = classify.split_data(xv, yv)
            if model == "logistic_regression":
                from sklearn.linear_model import LogisticRegression

                clf = LogisticRegression(max_iter=1000)
            else:
                from sklearn.tree import DecisionTreeClassifier

                clf = DecisionTreeClassifier(max_depth=3, random_state=42)
            clf.fit(x_tr, y_tr)
            proba = clf.predict_proba(x_te)[:, 1]
            fpr, tpr, _ = roc_curve(y_te, proba)
            auc = float(
                metrics[
                    (metrics["model"] == model) & (metrics["variant"] == variant)
                ].iloc[0]["roc_auc"]
            )
            label = f"{model.replace('_', ' ')} {variant} (AUC {auc:.3f})"
            ax.plot(
                fpr,
                tpr,
                color=color,
                linestyle=style,
                marker=marker,
                markevery=0.1,
                markersize=3,
                label=label,
            )
    ax.plot([0, 1], [0, 1], color="grey", linestyle=":", linewidth=1)
    ax.set_xlabel("False positive rate")
    ax.set_ylabel("True positive rate (fail recall)")
    ax.set_title("ROC curves — fail class")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1.02)
    ax.legend(fontsize=9, loc="lower right")
    ax.grid(color=COLOR_GRID, linewidth=0.5)
    fig.suptitle(
        "Pass/fail classification (test set, stratified 80/20, seed 42)", fontsize=14
    )
    fig.tight_layout()
    return _save(fig, "04_classifier.png")


def main() -> None:
    """Draw all 4 charts from the processed CSVs."""
    students = pd.read_csv(PROCESSED / "students.csv")
    correlations = pd.read_csv(PROCESSED / "correlations.csv")
    metrics = pd.read_csv(PROCESSED / "classifier_metrics.csv")
    for path in [
        chart_01_grade_distribution(students),
        chart_02_relationships(students, correlations),
        chart_03_group_means(),
        chart_04_classifier(metrics, students),
    ]:
        print(f"wrote {path} ({path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
