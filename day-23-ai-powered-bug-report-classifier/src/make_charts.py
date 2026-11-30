"""Day 23 — chart rendering from the processed CSVs only.

Draws the 4 frozen charts (plan §6), to scale, legible, 1280 px wide.
Run: ``python -m src.make_charts`` from the day folder.
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

plt.rcParams.update({"font.size": 11, "axes.titlesize": 13, "axes.labelsize": 11})

CHART_NAMES: list[str] = [
    "01_class_distribution.png",
    "02_confusion_matrix.png",
    "03_calibration.png",
    "04_per_class_performance.png",
]


def project_root() -> Path:
    """Day folder root (parent of ``src/``)."""
    return Path(__file__).resolve().parent.parent


def _save(fig: plt.Figure, path: Path) -> Path:
    """Save a figure at 1280 px wide and close it."""
    fig.set_size_inches(12.8, 7.2)
    fig.tight_layout()
    fig.subplots_adjust(bottom=0.15)
    fig.savefig(path, dpi=100)
    plt.close(fig)
    return path


def _short(repo: str) -> str:
    """Short label for a repo (``microsoft/vscode`` → ``vscode``)."""
    return repo.split("/")[-1]


def chart_class_distribution(
    issues: pd.DataFrame, dropped: dict[str, int], out: Path
) -> Path:
    """Chart 1: pooled labeled issues per final class, stacked by repo.

    Dropped classes (if any) are named in the caption with their support
    counts, not silently omitted.
    """
    classes = sorted(issues["category"].unique().tolist())
    repos = sorted(issues["repo"].unique().tolist())
    counts = {
        cls: [
            int(((issues["category"] == cls) & (issues["repo"] == repo)).sum())
            for repo in repos
        ]
        for cls in classes
    }
    colors = [
        "#1f77b4",
        "#ff7f0e",
        "#2ca02c",
        "#d62728",
        "#9467bd",
        "#8c564b",
        "#e377c2",
        "#7f7f7f",
        "#bcbd22",
    ]
    fig, ax = plt.subplots()
    bottom = np.zeros(len(classes))
    short_repos = [_short(r) for r in repos]
    for i, repo in enumerate(repos):
        values = np.array([counts[cls][i] for cls in classes], dtype=float)
        ax.bar(
            classes,
            values,
            bottom=bottom,
            label=short_repos[i],
            color=colors[i % len(colors)],
        )
        bottom += values
    totals = [int(sum(counts[cls])) for cls in classes]
    for j, total in enumerate(totals):
        ax.text(
            j, total + max(totals) * 0.02, str(total), ha="center", fontweight="bold"
        )
    ax.set_ylabel("Labeled issues")
    ax.set_title("Pooled labeled issues per final class, by repository")
    ax.legend(title="Repository", ncol=3)
    ax.grid(axis="y", alpha=0.3)
    caption = "Training pool after the >=25-example rule."
    if dropped:
        named = ", ".join(f"{cls} (n={n})" for cls, n in sorted(dropped.items()))
        caption += f" Dropped classes: {named}."
    fig.text(0.5, 0.02, caption, ha="center", fontsize=10)
    return _save(fig, out)


def chart_confusion_matrix(matrix: pd.DataFrame, out: Path) -> Path:
    """Chart 2: confusion-matrix heatmap on the held-out test set."""
    classes = matrix["true_class"].tolist()
    values = matrix.drop(columns=["true_class"]).to_numpy(dtype=float)
    fig, ax = plt.subplots()
    shown = ax.imshow(values, cmap="Blues", vmin=0)
    ax.set_xticks(range(len(classes)))
    ax.set_xticklabels(classes)
    ax.set_yticks(range(len(classes)))
    ax.set_yticklabels(classes)
    ax.set_xlabel("Predicted class")
    ax.set_ylabel("True class")
    ax.set_title("Confusion matrix — held-out test set (counts)")
    for i in range(len(classes)):
        for j in range(len(classes)):
            ax.text(
                j,
                i,
                str(int(values[i, j])),
                ha="center",
                va="center",
                color="white" if values[i, j] > values.max() / 2 else "black",
            )
    fig.colorbar(shown, ax=ax, shrink=0.8)
    return _save(fig, out)


def chart_calibration(calibration: pd.DataFrame, out: Path) -> Path:
    """Chart 3: 10-bin calibration — mean confidence vs observed accuracy.

    Only bins with predictions (n > 0) are plotted; empty bins carry
    mean 0 / accuracy 0 in the CSV and must not be drawn as (0, 0)
    points, which would fabricate a diagonal line to the origin.
    """
    plotted = calibration[calibration["n"] > 0]
    fig, ax = plt.subplots()
    ax.plot([0, 1], [0, 1], linestyle="--", color="grey", label="Perfect calibration")
    ax.plot(
        plotted["mean_confidence"],
        plotted["accuracy"],
        marker="o",
        color="#4C72B0",
        label="Observed accuracy",
    )
    for _, row in plotted.iterrows():
        if int(row["n"]) > 0:
            ax.annotate(
                f"n={int(row['n'])}",
                (float(row["mean_confidence"]), float(row["accuracy"])),
                textcoords="offset points",
                xytext=(0, 8),
                ha="center",
                fontsize=9,
            )
    max_gap = float(calibration["gap"].max())
    ax.set_xlabel("Mean predicted confidence")
    ax.set_ylabel("Observed accuracy")
    ax.set_title("Calibration — mean confidence vs observed accuracy (test set)")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1.05)
    ax.legend()
    ax.grid(alpha=0.3)
    fig.text(
        0.5,
        0.02,
        f"Max |confidence − accuracy| gap: {max_gap:.3f}.",
        ha="center",
        fontsize=10,
    )
    return _save(fig, out)


def chart_per_class_performance(metrics: pd.DataFrame, out: Path) -> Path:
    """Chart 4: per-class precision, recall, F1 (grouped bars) + support."""
    classes = sorted(metrics["class"].unique().tolist())
    classes = [c for c in classes if c != "overall"]
    series: dict[str, list[float]] = {}
    for metric in ("precision", "recall", "f1"):
        series[metric] = [
            float(
                metrics[(metrics["metric"] == metric) & (metrics["class"] == cls)][
                    "value"
                ].iloc[0]
            )
            for cls in classes
        ]
    support = {
        cls: int(
            metrics[(metrics["metric"] == "support") & (metrics["class"] == cls)][
                "value"
            ].iloc[0]
        )
        for cls in classes
    }
    x = np.arange(len(classes))
    width = 0.25
    fig, ax = plt.subplots()
    for i, (metric, color) in enumerate(
        [("precision", "#4C72B0"), ("recall", "#55A868"), ("f1", "#C44E52")]
    ):
        ax.bar(x + (i - 1) * width, series[metric], width, label=metric, color=color)
    ax.set_xticks(x)
    ax.set_xticklabels([f"{cls}\n(n={support[cls]})" for cls in classes])
    ax.set_ylabel("Score")
    ax.set_ylim(0, 1.05)
    ax.set_title("Per-class precision, recall, and F1 (held-out test set)")
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    return _save(fig, out)


def build_all(root: Path | None = None) -> list[Path]:
    """Render all 4 charts from the processed CSVs; returns the paths."""
    root = root or project_root()
    processed = root / "data" / "processed"
    charts_dir = root / "outputs" / "charts"
    charts_dir.mkdir(parents=True, exist_ok=True)
    issues = pd.read_csv(processed / "issues.csv")
    metrics = pd.read_csv(processed / "metrics.csv")
    calibration = pd.read_csv(processed / "calibration.csv")
    import json

    matrix = pd.read_csv(processed / "confusion_matrix.csv")
    data_source = json.loads(
        (processed / "data_source.json").read_text(encoding="utf-8")
    )
    dropped_raw = data_source.get("dropped_classes", {})
    dropped = {str(k): int(v) for k, v in dict(dropped_raw).items()}
    return [
        chart_class_distribution(issues, dropped, charts_dir / CHART_NAMES[0]),
        chart_confusion_matrix(matrix, charts_dir / CHART_NAMES[1]),
        chart_calibration(calibration, charts_dir / CHART_NAMES[2]),
        chart_per_class_performance(metrics, charts_dir / CHART_NAMES[3]),
    ]


def main() -> int:
    """CLI entry point."""
    for path in build_all():
        print(f"Wrote {path} ({path.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
