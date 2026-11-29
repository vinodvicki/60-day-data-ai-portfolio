"""Day 22 — chart rendering from the processed CSVs only.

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
    "01_stars_and_growth.png",
    "02_issue_activity.png",
    "03_release_cadence.png",
    "04_maintenance_momentum.png",
]


def project_root() -> Path:
    """Day folder root (parent of ``src/``)."""
    return Path(__file__).resolve().parent.parent


def _save(fig: plt.Figure, path: Path) -> Path:
    """Save a figure at 1280 px wide and close it."""
    fig.set_size_inches(12.8, 7.2)
    fig.tight_layout()
    fig.savefig(path, dpi=100)
    plt.close(fig)
    return path


def _short(repo: str) -> str:
    """Short label for a repo (``microsoft/vscode`` → ``vscode``)."""
    return repo.split("/")[-1]


def chart_stars_and_growth(summary: pd.DataFrame, out: Path) -> Path:
    """Chart 1: stars (bars) vs stars/year growth proxy (dots/line), ranked by stars."""
    data = summary.sort_values("stars", ascending=True)
    labels = [_short(r) for r in data["repo"]]
    fig, ax = plt.subplots()
    ax.barh(labels, data["stars"], color="#4C72B0", label="Stars (point-in-time)")
    ax.set_xlabel("Stars")
    ax.set_title("Stars vs growth proxy (stars per year of repo age)")
    ax2 = ax.twiny()
    ax2.plot(
        data["stars_per_year"],
        labels,
        color="#DD8452",
        marker="o",
        linestyle="-",
        label="Stars per year",
    )
    ax2.set_xlabel("Stars per year (growth proxy)")
    ax.grid(axis="x", alpha=0.3)
    fig.legend(loc="lower right")
    return _save(fig, out)


def chart_issue_activity(activity: pd.DataFrame, out: Path) -> Path:
    """Chart 2: issues opened vs closed in the last 90 days + median days to close."""
    data = activity.sort_values("opened_last_90d", ascending=True)
    labels = [_short(r) for r in data["repo"]]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.8, 7.2))
    x = np.arange(len(labels))
    width = 0.38
    ax1.bar(
        x - width / 2,
        data["opened_last_90d"],
        width,
        label="Opened (90d)",
        color="#4C72B0",
    )
    ax1.bar(
        x + width / 2,
        data["closed_last_90d"],
        width,
        label="Closed (90d)",
        color="#55A868",
    )
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, rotation=45, ha="right")
    ax1.set_ylabel("Issues")
    ax1.set_title("Issues opened vs closed, last 90 days")
    ax1.legend()
    ax1.grid(axis="y", alpha=0.3)
    order = activity.sort_values("median_days_to_close", ascending=True)
    labels2 = [_short(r) for r in order["repo"]]
    values = order["median_days_to_close"].tolist()
    counts = order["median_close_n"].tolist()
    bars2 = ax2.barh(
        labels2, [0.0 if pd.isna(v) else v for v in values], color="#C44E52"
    )
    for bar, value, n in zip(bars2, values, counts):
        y = bar.get_y() + bar.get_height() / 2
        if pd.isna(value):
            ax2.text(0.01, y, f"no closed issue in sample (n={int(n)})", va="center")
        else:
            ax2.text(
                bar.get_width() + 0.01,
                y,
                f"{value:.2f}d (n={int(n)})",
                va="center",
            )
    ax2.set_xlabel("Days")
    ax2.set_title("Median days to close, most recent 100 issues")
    ax2.set_xlim(0, max(0.6, max([v for v in values if not pd.isna(v)] or [0]) * 1.9))
    ax2.grid(axis="x", alpha=0.3)
    return _save(fig, out)


def chart_release_cadence(releases: pd.DataFrame, out: Path) -> Path:
    """Chart 3: releases in the last 12 months with mean days between releases."""
    data = releases.sort_values("release_count_12mo", ascending=True)
    labels = [_short(r) for r in data["repo"]]
    fig, ax = plt.subplots()
    bars = ax.barh(labels, data["release_count_12mo"], color="#55A868")
    for bar, cadence, age in zip(
        bars, data["release_cadence_days"], data["latest_release_age_days"]
    ):
        ax.text(
            bar.get_width() + 0.4,
            bar.get_y() + bar.get_height() / 2,
            f"every {cadence:.0f}d · latest {age:.0f}d ago",
            va="center",
        )
    ax.set_xlabel("Stable releases, last 12 months")
    ax.set_title("Release cadence: releases in the last 12 months")
    ax.set_xlim(0, max(data["release_count_12mo"]) * 1.9)
    ax.grid(axis="x", alpha=0.3)
    return _save(fig, out)


def chart_momentum(momentum: pd.DataFrame, out: Path) -> Path:
    """Chart 4: maintenance-momentum composite ranked, annotated by the four sub-scores."""
    data = momentum.sort_values("momentum", ascending=True)
    labels = [_short(r) for r in data["repo"]]
    fig, ax = plt.subplots()
    bars = ax.barh(labels, data["momentum"], color="#4C72B0")
    ax.set_xlim(0, 100)
    ax.set_xlabel("Maintenance momentum (0–100, fixed-weight formula)")
    ax.set_title("Maintenance momentum — composite with its four sub-scores")
    for bar, row in zip(bars, data.itertuples(index=False)):
        ax.text(
            bar.get_width() + 1,
            bar.get_y() + bar.get_height() / 2,
            f"push {row.push_recency:.0f} · rel {row.release_cadence_score:.0f} · "
            f"issues {row.issue_responsiveness:.0f} · contrib {row.contributor_breadth:.0f}",
            va="center",
            fontsize=10,
        )
    ax.grid(axis="x", alpha=0.3)
    return _save(fig, out)


def build_all(root: Path | None = None) -> list[Path]:
    """Render all 4 charts from the processed CSVs; returns the written paths."""
    root = root or project_root()
    processed = root / "data" / "processed"
    charts_dir = root / "outputs" / "charts"
    charts_dir.mkdir(parents=True, exist_ok=True)
    summary = pd.read_csv(processed / "repo_summary.csv")
    activity = pd.read_csv(processed / "issue_activity.csv")
    releases = pd.read_csv(processed / "releases.csv")
    momentum = pd.read_csv(processed / "momentum.csv")
    return [
        chart_stars_and_growth(summary, charts_dir / CHART_NAMES[0]),
        chart_issue_activity(activity, charts_dir / CHART_NAMES[1]),
        chart_release_cadence(releases, charts_dir / CHART_NAMES[2]),
        chart_momentum(momentum, charts_dir / CHART_NAMES[3]),
    ]


def main() -> int:
    """CLI entry point."""
    for path in build_all():
        print(f"Wrote {path} ({path.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
