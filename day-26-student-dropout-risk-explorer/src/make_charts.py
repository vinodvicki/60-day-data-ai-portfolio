"""Day 26 — Student Dropout Risk Explorer: chart rendering.

Draws the 4 charts from the processed CSVs only, to scale, legible,
1280 px wide. Every rate is shown with its n. ROC curves and the
confusion matrices are recomputed in-memory from the processed
students.csv (re-training the two specified models at random_state=42);
no live API and no raw file are touched.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import confusion_matrix, roc_curve

from src import classify

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
CHARTS = ROOT / "outputs" / "charts"

WIDTH_PX = 1280
DPI = 100
FIG_W = WIDTH_PX / DPI

COLOR_DROPOUT = "#c62828"
COLOR_GRADUATE = "#2e7d32"
COLOR_ENROLLED = "#ef6c00"
COLOR_OBSERVED = "#1565c0"
COLOR_PREDICTED = "#ef6c00"
COLOR_GRID = "#e0e0e0"
MODEL_COLORS = {
    ("logistic_regression", "enrolment-only"): "#1565c0",
    ("logistic_regression", "full"): "#0d47a1",
    ("decision_tree", "enrolment-only"): "#ef6c00",
    ("decision_tree", "full"): "#e65100",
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


def _rate_label(row: pd.Series) -> str:
    """Bar label: percentage with n and Wilson CI."""
    return (
        f"{100 * float(row['dropout_rate']):.1f}% "
        f"(n={int(row['n'])}, 95% CI "
        f"{100 * float(row['ci_low']):.1f}–{100 * float(row['ci_high']):.1f}%)"
    )


def chart_01_target_distribution(students: pd.DataFrame) -> Path:
    """Target shares (Graduate / Dropout / Enrolled) with the binary
    dropout base rate annotated and the censored-Enrolled note."""
    counts = students["Target"].value_counts()
    total = len(students)
    order = ["Graduate", "Dropout", "Enrolled"]
    colors = [COLOR_GRADUATE, COLOR_DROPOUT, COLOR_ENROLLED]
    shares = [counts[o] / total for o in order]
    fig, ax = plt.subplots(figsize=(FIG_W, 5.2))
    bars = ax.bar(order, [100 * s for s in shares], color=colors, width=0.55)
    for bar, label, count, share in zip(bars, order, counts, shares):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 1,
            f"{counts[label]:,} students\n{100 * share:.2f}%",
            ha="center",
            va="bottom",
            fontsize=11,
        )
    ax.set_ylabel("Share of students (%)")
    ax.set_ylim(0, 60)
    ax.set_title("Target at the end of the normal course duration (n=4,424 students)")
    ax.grid(axis="y", color=COLOR_GRID, linewidth=0.5)
    ax.text(
        0.99,
        0.96,
        "Binary dropout base rate: 32.12% (1,421 / 4,424)\n"
        "Enrolled (17.95%) is a censored outcome — still enrolled,\n"
        "neither graduated nor dropped out.",
        transform=ax.transAxes,
        ha="right",
        va="top",
        fontsize=10,
        bbox={"facecolor": "white", "edgecolor": COLOR_GRID, "pad": 4},
    )
    fig.tight_layout()
    return _save(fig, "01_target_distribution.png")


def chart_02_signals(summaries: pd.DataFrame) -> Path:
    """Dropout rate by signal: (a) semester signals, (b) socio-economic
    signals — every bar labelled with its n and Wilson CI."""
    fig, axes = plt.subplots(1, 2, figsize=(FIG_W, 5.6), sharey=True)
    # (a) Semester signals.
    sem_rows = summaries[
        summaries["grouping"].isin(["sem1_approved_zero", "sem2_grade_zero"])
    ].copy()
    sem_rows["signal"] = sem_rows.apply(
        lambda r: (
            "1st-sem approved = 0"
            if r["grouping"] == "sem1_approved_zero" and r["level"] == "0 approved"
            else (
                "1st-sem approved > 0"
                if r["grouping"] == "sem1_approved_zero"
                else (
                    "2nd-sem grade = 0"
                    if r["level"] == "grade 0"
                    else "2nd-sem grade > 0"
                )
            )
        ),
        axis=1,
    )
    order_a = [
        "1st-sem approved = 0",
        "1st-sem approved > 0",
        "2nd-sem grade = 0",
        "2nd-sem grade > 0",
    ]
    sem_rows = sem_rows.set_index("signal").loc[order_a].reset_index()
    ax = axes[0]
    bars = ax.bar(
        sem_rows["signal"],
        100 * sem_rows["dropout_rate"],
        color=[COLOR_DROPOUT, COLOR_GRADUATE, COLOR_DROPOUT, COLOR_GRADUATE],
        width=0.6,
    )
    for bar, (_, row) in zip(bars, sem_rows.iterrows()):
        ax.errorbar(
            bar.get_x() + bar.get_width() / 2,
            100 * float(row["dropout_rate"]),
            yerr=[
                [100 * (float(row["dropout_rate"]) - float(row["ci_low"]))],
                [100 * (float(row["ci_high"]) - float(row["dropout_rate"]))],
            ],
            fmt="none",
            ecolor="black",
            capsize=4,
        )
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            100 * float(row["ci_high"]) + 2,
            _rate_label(row),
            ha="center",
            va="bottom",
            fontsize=9,
        )
    ax.set_title("(a) Semester performance signals")
    ax.set_ylabel("Dropout rate (%)")
    ax.set_ylim(0, 100)
    ax.tick_params(axis="x", labelrotation=18)
    ax.grid(axis="y", color=COLOR_GRID, linewidth=0.5)
    # (b) Socio-economic signals.
    spec = [
        ("tuition", "no", "Tuition: no"),
        ("tuition", "yes", "Tuition: yes"),
        ("debtor", "yes", "Debtor"),
        ("debtor", "no", "Not a debtor"),
        ("scholarship", "yes", "Scholarship"),
        ("scholarship", "no", "No scholarship"),
    ]
    rows = []
    for grouping, level, label in spec:
        row = summaries[
            (summaries["grouping"] == grouping) & (summaries["level"] == level)
        ].iloc[0]
        rows.append((label, row))
    age = summaries[summaries["grouping"] == "age_band"].copy()
    for _, row in age.iterrows():
        rows.append((f"Age {row['level']}", row))
    ax = axes[1]
    labels = [label for label, _ in rows]
    rates = [100 * float(row["dropout_rate"]) for _, row in rows]
    colors = [COLOR_DROPOUT if r >= 50 else COLOR_OBSERVED for r in rates]
    bars = ax.bar(labels, rates, color=colors, width=0.6)
    for bar, (_, row) in zip(bars, rows):
        ax.errorbar(
            bar.get_x() + bar.get_width() / 2,
            100 * float(row["dropout_rate"]),
            yerr=[
                [100 * (float(row["dropout_rate"]) - float(row["ci_low"]))],
                [100 * (float(row["ci_high"]) - float(row["dropout_rate"]))],
            ],
            fmt="none",
            ecolor="black",
            capsize=4,
        )
        # Two-line label: adjacent bars have similar heights, so a
        # one-line label would collide with its neighbour.
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            100 * float(row["ci_high"]) + 2,
            f"{100 * float(row['dropout_rate']):.1f}%\n(n={int(row['n'])})",
            ha="center",
            va="bottom",
            fontsize=9,
        )
    ax.set_title("(b) Socio-economic and age signals")
    ax.set_ylim(0, 100)
    ax.tick_params(axis="x", labelrotation=28)
    ax.grid(axis="y", color=COLOR_GRID, linewidth=0.5)
    fig.suptitle("Dropout rate by signal — each bar shows its n and 95% Wilson CI")
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    return _save(fig, "02_signals.png")


def chart_03_fairness(fairness: pd.DataFrame) -> Path:
    """(a) Observed vs predicted-positive rate by gender and age band;
    (b) dropout-class recall by group level — with the gap metrics."""
    sub = fairness[
        (fairness["model"] == "logistic_regression")
        & (fairness["variant"] == "full")
        & (fairness["scope"] == "full")
    ]
    fig, axes = plt.subplots(1, 2, figsize=(FIG_W, 5.6), sharey=False)
    # (a) Observed vs predicted by gender + age band.
    panel_a = sub[sub["grouping"].isin(["gender", "age_band"])].copy()
    order = ["female", "male", "17–19", "20–24", "25–29", "30+"]
    panel_a = panel_a.set_index("level").loc[order].reset_index()
    ax = axes[0]
    xs = np.arange(len(panel_a))
    width = 0.38
    ax.bar(
        xs - width / 2,
        100 * panel_a["observed_rate"],
        width,
        label="Observed dropout rate",
        color=COLOR_OBSERVED,
    )
    ax.bar(
        xs + width / 2,
        100 * panel_a["predicted_positive_rate"],
        width,
        label="Predicted-positive rate (LR full)",
        color=COLOR_PREDICTED,
    )
    for i, (_, row) in enumerate(panel_a.iterrows()):
        ax.text(
            i,
            max(
                100 * float(row["observed_rate"]),
                100 * float(row["predicted_positive_rate"]),
            )
            + 2,
            f"n={int(row['n'])}",
            ha="center",
            va="bottom",
            fontsize=9,
        )
    ax.set_xticks(xs)
    ax.set_xticklabels(panel_a["level"])
    ax.set_ylabel("Rate (%)")
    ax.set_ylim(0, 62)
    ax.set_title("(a) Observed vs predicted-positive rate")
    ax.legend(loc="upper left")
    ax.grid(axis="y", color=COLOR_GRID, linewidth=0.5)
    # (b) Dropout-class recall by group level.
    panel_b = sub[sub["grouping"].isin(["gender", "age_band", "scholarship"])].copy()
    order_b = ["female", "male", "17–19", "20–24", "25–29", "30+", "no", "yes"]
    panel_b = panel_b.set_index("level").loc[order_b].reset_index()
    labels_b = [
        (
            f"gender: {level}"
            if level in ("female", "male")
            else (
                f"age {level}"
                if level in ("17–19", "20–24", "25–29", "30+")
                else f"scholarship: {level}"
            )
        )
        for level in panel_b["level"]
    ]
    ax = axes[1]
    bars = ax.bar(
        labels_b,
        100 * panel_b["recall_dropout"],
        color=COLOR_OBSERVED,
        width=0.6,
    )
    for bar, (_, row) in zip(bars, panel_b.iterrows()):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 2,
            f"{100 * float(row['recall_dropout']):.1f}%\n(n={int(row['n'])})",
            ha="center",
            va="bottom",
            fontsize=9,
        )
    gender_gap = sub[sub["grouping"] == "gender"].iloc[0]
    age_gap = sub[sub["grouping"] == "age_band"].iloc[0]
    ax.set_title("(b) Dropout-class recall (true-positive rate)")
    ax.set_ylabel("Recall (%)")
    ax.set_ylim(0, 100)
    ax.tick_params(axis="x", labelrotation=28)
    ax.grid(axis="y", color=COLOR_GRID, linewidth=0.5)
    fig.text(
        0.5,
        -0.02,
        f"LR full, full scope (n=4,424). Gender parity "
        f"{float(gender_gap['demographic_parity_diff']):.3f} / opportunity "
        f"{float(gender_gap['equal_opportunity_diff']):.3f}; age parity "
        f"{float(age_gap['demographic_parity_diff']):.3f} / opportunity "
        f"{float(age_gap['equal_opportunity_diff']):.3f}. "
        "Gaps are descriptive disparities, not proof of bias.",
        ha="center",
        fontsize=10,
    )
    fig.suptitle("Fairness: the indicator performs differently across groups")
    fig.tight_layout(rect=(0, 0.04, 1, 0.94))
    return _save(fig, "03_fairness.png")


def chart_04_classifier(students: pd.DataFrame, metrics: pd.DataFrame) -> Path:
    """(a) Confusion matrices for LR and DT (full variant);
    (b) ROC curves for both models × both variants."""
    fig, axes = plt.subplots(1, 2, figsize=(FIG_W, 5.6))
    # (a) Confusion matrices (full variant, test set).
    ax = axes[0]
    for j, model in enumerate(["logistic_regression", "decision_tree"]):
        x, y = classify.make_features(students, "full")
        x_train, x_test, y_train, y_test = classify.split_data(x, y)
        pipe = classify.fit_pipeline(x_train, y_train, model)
        pred, _ = classify.predict_pipeline(pipe, x_test)
        cm = confusion_matrix(y_test, pred, labels=[0, 1])
        sub = ax.inset_axes([0.02 + j * 0.49, 0.08, 0.46, 0.82])
        sub.imshow(cm, cmap="Blues")
        sub.set_xticks([0, 1])
        sub.set_yticks([0, 1])
        sub.set_xticklabels(["Pred\nnot dropout", "Pred\ndropout"])
        # Only the left matrix carries row labels — the right one's
        # labels would collide with the left matrix's edge.
        if j == 0:
            sub.set_yticklabels(["True\nnot dropout", "True\ndropout"])
        else:
            sub.set_yticklabels([])
        sub.set_title(
            "LR full" if model == "logistic_regression" else "DT full",
            fontsize=11,
        )
        for r in range(2):
            for c in range(2):
                color = "white" if cm[r, c] > cm.max() / 2 else "black"
                weight = "bold" if (r, c) == (1, 1) else "normal"
                sub.text(
                    c,
                    r,
                    str(cm[r, c]),
                    ha="center",
                    va="center",
                    color=color,
                    fontsize=13,
                    fontweight=weight,
                )
    ax.set_title("(a) Confusion matrices, full variant (test n=885)")
    ax.axis("off")
    # (b) ROC curves.
    ax = axes[1]
    for _, row in metrics.iterrows():
        model = str(row["model"])
        variant = str(row["variant"])
        x, y = classify.make_features(students, variant)
        x_train, x_test, y_train, y_test = classify.split_data(x, y)
        pipe = classify.fit_pipeline(x_train, y_train, model)
        _, proba = classify.predict_pipeline(pipe, x_test)
        fpr, tpr, _ = roc_curve(y_test, proba)
        label = (
            f"{'LR' if model == 'logistic_regression' else 'DT'} "
            f"{variant} (AUC {float(row['roc_auc']):.3f})"
        )
        ax.plot(
            fpr,
            tpr,
            label=label,
            color=MODEL_COLORS[(model, variant)],
            linewidth=2,
        )
    ax.plot([0, 1], [0, 1], linestyle="--", color="grey", label="Chance")
    ax.set_xlabel("False positive rate")
    ax.set_ylabel("True positive rate (dropout recall)")
    ax.set_title("(b) ROC curves, both models × both variants")
    ax.legend(loc="lower right")
    ax.grid(color=COLOR_GRID, linewidth=0.5)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1.02)
    fig.suptitle("Classification: semester data adds a large early-warning gain")
    fig.tight_layout(rect=(0, 0, 1, 0.94))
    return _save(fig, "04_classifier.png")


def main() -> None:
    """Render all four charts from the processed CSVs."""
    students = pd.read_csv(PROCESSED / "students.csv")
    summaries = pd.read_csv(PROCESSED / "summaries.csv")
    fairness_df = pd.read_csv(PROCESSED / "fairness.csv")
    metrics = pd.read_csv(PROCESSED / "classifier_metrics.csv")
    for path in [
        chart_01_target_distribution(students),
        chart_02_signals(summaries),
        chart_03_fairness(fairness_df),
        chart_04_classifier(students, metrics),
    ]:
        print(f"wrote {path} ({path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
