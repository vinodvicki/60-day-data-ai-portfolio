"""The 5 report charts, built from processed CSVs only.

Bars start at zero, counts are labelled, and any chart that could be
misread as a defect rate carries the faults-only caveat on-chart.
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

FAULT_COLOURS = {
    "Other_Faults": "#8c8c8c",
    "Bumps": "#1f77b4",
    "K_Scatch": "#ff7f0e",
    "Z_Scratch": "#2ca02c",
    "Pastry": "#d62728",
    "Stains": "#9467bd",
    "Dirtiness": "#8c564b",
}
GROUP_COLOURS = {
    "geometry_position": "#1f77b4",
    "luminosity": "#2ca02c",
    "process_context": "#d62728",
    "derived_indexes": "#9467bd",
}


def _load(processed: Path, name: str) -> pd.DataFrame:
    return pd.read_csv(processed / f"{name}.csv")


def _save(fig: plt.Figure, out_dir: Path, name: str) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / name
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return path


def chart_pareto(processed: Path, out_dir: Path) -> Path:
    """01 — Pareto of recorded fault categories."""
    summary = _load(processed, "class_summary")
    fig, ax = plt.subplots(figsize=(10, 5.5))
    colours = [FAULT_COLOURS[f] for f in summary["fault_type"]]
    bars = ax.bar(summary["fault_type"], summary["count"], color=colours)
    bars[0].set_hatch("///")
    bars[0].set_edgecolor("black")
    for bar, count, share in zip(
        bars, summary["count"], summary["share_among_faults_pct"], strict=True
    ):
        ax.annotate(
            f"{int(count)}\n{share:.1f}%",
            (
                bar.get_x() + bar.get_width() / 2,
                (
                    bar.get_height() - 12
                    if bar.get_height() >= 100
                    else bar.get_height() + 12
                ),
            ),
            ha="center",
            va="top" if bar.get_height() >= 100 else "bottom",
            fontsize=9,
            color="white" if bar.get_height() >= 100 else "black",
            fontweight="bold",
        )
    ax.set_ylim(0, summary["count"].max() * 1.22)
    ax.set_ylabel("Recorded faults (count)")
    ax2 = ax.twinx()
    ax2.plot(
        summary["fault_type"],
        summary["cumulative_share_pct"],
        color="black",
        marker="o",
        linewidth=2,
    )
    for x, cum in enumerate(summary["cumulative_share_pct"]):
        ax2.annotate(
            f"{cum:.1f}%",
            (x, cum),
            textcoords="offset points",
            xytext=(0, 8),
            ha="center",
            fontsize=9,
        )
    ax2.set_ylim(0, 112)
    ax2.set_ylabel("Cumulative share among recorded faults (%)")
    ax.set_title(
        "Pareto of steel-plate fault categories\n"
        "Share among recorded faults — no defect-free denominator; "
        "Other_Faults is a catch-all: split before acting",
        fontsize=12,
    )
    plt.setp(ax.get_xticklabels(), rotation=20, ha="right")
    return _save(fig, out_dir, "01_pareto_defect_categories.png")


def chart_process_context(processed: Path, out_dir: Path) -> Path:
    """02 — Fault mix by steel type; thickness/conveyor by fault type."""
    assoc = _load(processed, "process_associations")
    summary = _load(processed, "class_summary")
    order = list(summary["fault_type"])
    fig, axes = plt.subplots(
        1, 3, figsize=(13, 5.5), gridspec_kw={"width_ratios": [1.1, 1.4, 1.4]}
    )
    mix = assoc[assoc["analysis"] == "steel_type_mix"]
    bottom = {"A300": 0.0, "A400": 0.0}
    small_segments = []
    for fault in order:
        shares = []
        counts = []
        for steel in ("A300", "A400"):
            row = mix[(mix["category"] == steel) & (mix["fault_type"] == fault)]
            shares.append(float(row["share_within_category_pct"].iloc[0]))
            counts.append(int(row["n"].iloc[0]))
        axes[0].bar(
            ["A300", "A400"],
            shares,
            bottom=[bottom["A300"], bottom["A400"]],
            color=FAULT_COLOURS[fault],
            label=fault,
        )
        for x_pos, steel, share, count in zip(
            range(2), ("A300", "A400"), shares, counts, strict=True
        ):
            if share >= 5.0:
                axes[0].annotate(
                    str(count),
                    (x_pos, bottom[steel] + share / 2),
                    ha="center",
                    va="center",
                    fontsize=9,
                    color="white",
                    fontweight="bold",
                )
            else:
                small_segments.append(f"{steel} {fault} n={count}")
        bottom["A300"] += shares[0]
        bottom["A400"] += shares[1]
    totals = mix.groupby("category")["n"].sum()
    axes[0].set_title(
        f"Fault mix within steel type\n(A300 n={int(totals['A300'])}, "
        f"A400 n={int(totals['A400'])})"
    )
    axes[0].set_ylabel("Share of recorded faults within steel type (%)")
    axes[0].set_ylim(0, 100)
    axes[0].legend(fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=2)
    axes[0].text(
        0.5,
        -0.52,
        "Small segments not labelled in-stack:\n" + "; ".join(small_segments),
        transform=axes[0].transAxes,
        ha="center",
        va="top",
        fontsize=7.5,
    )

    for ax, variable, title in [
        (axes[1], "Steel_Plate_Thickness", "Plate thickness by fault type"),
        (axes[2], "Length_of_Conveyer", "Conveyor length by fault type"),
    ]:
        part = (
            assoc[assoc["analysis"] == f"{variable}_by_fault"]
            .set_index("fault_type")
            .loc[order]
        )
        y_pos = np.arange(len(order))
        ax.errorbar(
            part["median"],
            y_pos,
            xerr=[part["median"] - part["q1"], part["q3"] - part["median"]],
            fmt="o",
            color="#1f77b4",
            ecolor="#7f7f7f",
            capsize=4,
        )
        for y, median in zip(y_pos, part["median"], strict=True):
            ax.annotate(
                f"{median:.0f}",
                (median, y),
                textcoords="offset points",
                xytext=(6, 4),
                fontsize=9,
            )
        ax.set_yticks(y_pos, order)
        ax.invert_yaxis()
        ax.set_title(f"{title}\n(median, IQR whiskers)")
        ax.set_xlabel(variable)
        ax.grid(axis="x", alpha=0.3)
    fig.suptitle(
        "Process context vs fault mix (associations only — no causal claim; "
        "faults only, no denominator)",
        fontsize=12,
    )
    fig.tight_layout()
    return _save(fig, out_dir, "02_fault_mix_by_process_context.png")


def chart_effect_sizes(processed: Path, out_dir: Path) -> Path:
    """03 — Association effect size per feature, coloured by group."""
    assoc = _load(processed, "feature_associations").sort_values("effect_size")
    fig, ax = plt.subplots(figsize=(10, 8))
    colours = [GROUP_COLOURS[g] for g in assoc["group"]]
    bars = ax.barh(assoc["feature"], assoc["effect_size"], color=colours)
    for bar, value, p_adj in zip(
        bars, assoc["effect_size"], assoc["p_value_bh"], strict=True
    ):
        marker = "*" if p_adj < 0.05 else ""
        ax.annotate(
            f"{value:.3f}{marker}",
            (bar.get_width(), bar.get_y() + bar.get_height() / 2),
            va="center",
            xytext=(4, 0),
            textcoords="offset points",
            fontsize=8,
        )
    ax.set_xlim(0, assoc["effect_size"].max() * 1.18)
    ax.set_xlabel(
        "Effect size vs fault type (epsilon-squared; Cramér's V for steel type)"
    )
    handles = [
        plt.Rectangle((0, 0), 1, 1, color=colour, label=group)
        for group, colour in GROUP_COLOURS.items()
    ]
    ax.legend(handles=handles, loc="lower right", fontsize=9)
    ax.set_title(
        "How strongly each feature is associated with fault type\n"
        "* BH-adjusted p < 0.05; inspection signature vs process context",
        fontsize=12,
    )
    ax.grid(axis="x", alpha=0.3)
    return _save(fig, out_dir, "03_feature_association_effect_sizes.png")


def chart_confusion(processed: Path, out_dir: Path) -> Path:
    """04 — Winner confusion matrix on test (row shares, counts)."""
    confusion = _load(processed, "confusion_matrix")
    summary = _load(processed, "class_summary")
    order = list(summary["fault_type"])
    counts = confusion.pivot(
        index="true_label", columns="predicted_label", values="count"
    ).loc[order, order]
    shares = confusion.pivot(
        index="true_label", columns="predicted_label", values="row_share"
    ).loc[order, order]
    support = counts.sum(axis=1)
    fig, ax = plt.subplots(figsize=(9, 7.5))
    image = ax.imshow(shares.to_numpy(), cmap="Blues", vmin=0, vmax=1)
    labels = [f"{fault}\n(n={int(support[fault])})" for fault in order]
    ax.set_xticks(range(len(order)), labels, rotation=25, ha="right")
    ax.set_yticks(range(len(order)), labels)
    ax.set_xlabel("Predicted fault type")
    ax.set_ylabel("True fault type")
    for i in range(len(order)):
        for j in range(len(order)):
            share = float(shares.iloc[i, j])
            ax.text(
                j,
                i,
                f"{int(counts.iloc[i, j])}\n{share:.0%}",
                ha="center",
                va="center",
                fontsize=9,
                color="white" if share > 0.55 else "black",
            )
    fig.colorbar(image, ax=ax, label="Row share (recall on diagonal)")
    ax.set_title(
        "Confusion matrix — winning model, held-out test\n"
        "Small-support classes (Stains, Dirtiness) are noisy: read counts",
        fontsize=12,
    )
    return _save(fig, out_dir, "04_confusion_matrix.png")


def chart_per_class_anomaly(processed: Path, out_dir: Path) -> Path:
    """05 — Per-class P/R/F1 and anomaly flag rate by true class."""
    per_class = _load(processed, "per_class_metrics")
    anomaly = _load(processed, "anomaly_flags")
    summary = _load(processed, "class_summary")
    order = list(summary["fault_type"])
    per_class = per_class.set_index("fault_type").loc[order]
    flag_rate = (
        anomaly.groupby("true_label")["isolation_forest_flag"].mean().loc[order] * 100
    )
    support = per_class["support"]
    x = np.arange(len(order))
    width = 0.25
    fig, axes = plt.subplots(2, 1, figsize=(11, 8), sharex=True)
    for offset, metric, colour in [
        (-width, "precision", "#1f77b4"),
        (0.0, "recall", "#ff7f0e"),
        (width, "f1", "#2ca02c"),
    ]:
        bars = axes[0].bar(
            x + offset,
            per_class[metric],
            width=width,
            label=metric,
            color=colour,
        )
        for bar, value in zip(bars, per_class[metric], strict=True):
            axes[0].annotate(
                f"{value:.2f}",
                (bar.get_x() + bar.get_width() / 2, bar.get_height()),
                ha="center",
                va="bottom",
                fontsize=8,
            )
    axes[0].set_ylim(0, 1.15)
    axes[0].set_ylabel("Score (test)")
    axes[0].legend(ncol=3)
    axes[0].set_title("Per-class precision / recall / F1 — winning model, test")
    axes[0].grid(axis="y", alpha=0.3)

    bars = axes[1].bar(
        x, flag_rate, color=[FAULT_COLOURS[f] for f in order], width=0.55
    )
    for bar, value in zip(bars, flag_rate, strict=True):
        axes[1].annotate(
            f"{value:.1f}%",
            (bar.get_x() + bar.get_width() / 2, bar.get_height()),
            ha="center",
            va="bottom",
            fontsize=9,
        )
    axes[1].axhline(5, color="black", linestyle="--", linewidth=1)
    axes[1].annotate(
        "train threshold ≈ top 5%",
        (len(order) - 1, 5),
        ha="right",
        va="bottom",
        fontsize=9,
    )
    axes[1].set_ylim(0, max(12.0, float(flag_rate.max()) * 1.3))
    axes[1].set_ylabel("IsolationForest flag rate (%)")
    axes[1].set_title(
        "Atypical-fault flag rate by true class (descriptive — no ground truth; "
        "flagged ≠ faulty)"
    )
    axes[1].grid(axis="y", alpha=0.3)
    axes[1].set_xticks(
        x, [f"{fault}\n(test n={int(support[fault])})" for fault in order]
    )
    fig.tight_layout()
    return _save(fig, out_dir, "05_per_class_performance_and_anomaly_flags.png")


def make_all(processed: Path = PROCESSED, out_dir: Path = CHARTS) -> list[Path]:
    """Build all 5 charts; return their paths in order."""
    return [
        chart_pareto(processed, out_dir),
        chart_process_context(processed, out_dir),
        chart_effect_sizes(processed, out_dir),
        chart_confusion(processed, out_dir),
        chart_per_class_anomaly(processed, out_dir),
    ]


def main() -> int:
    """CLI entry point."""
    for path in make_all():
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
