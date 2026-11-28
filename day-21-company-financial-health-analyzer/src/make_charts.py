"""Day 21 — chart builder: 4 PNGs from the processed CSVs only.

Reads ``data/processed/*.csv``; writes ``outputs/charts/01_*.png`` …
``04_*.png`` at 1280 px wide. Missing values are shown as gaps (never
as zeros) and labelled n/a in the figure footers.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

PALETTE: dict[str, str] = {
    "AAPL": "#1f77b4",
    "MSFT": "#2ca02c",
    "NVDA": "#76b900",
    "AMZN": "#ff7f0e",
    "WMT": "#9467bd",
    "JNJ": "#d62728",
}
NAMES: dict[str, str] = {
    "AAPL": "Apple",
    "MSFT": "Microsoft",
    "NVDA": "NVIDIA",
    "AMZN": "Amazon",
    "WMT": "Walmart",
    "JNJ": "Johnson & Johnson",
}
ORDER = ["AAPL", "MSFT", "NVDA", "AMZN", "WMT", "JNJ"]
CHARTS_DIRNAME = "outputs/charts"


def project_root() -> Path:
    """Day folder root (parent of ``src/``)."""
    return Path(__file__).resolve().parent.parent


def _style(ax: plt.Axes) -> None:
    """House chart style: light grid, no top/right spines."""
    ax.grid(True, axis="y", alpha=0.3, linestyle="--")
    ax.set_axisbelow(True)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)


def _save(fig: plt.Figure, path: Path) -> Path:
    """Save a figure at 1280 px wide and close it."""
    fig.savefig(path, dpi=100, bbox_inches="tight")
    plt.close(fig)
    return path


def chart_revenue_growth(root: Path) -> Path:
    """01 — revenue indexed FY2019 = 100 (log scale: NVIDIA is ~18x)."""
    facts = pd.read_csv(root / "data/processed/annual_facts.csv")
    fig, ax = plt.subplots(figsize=(12.8, 6.4))
    for ticker in ORDER:
        frame = facts[facts["ticker"] == ticker].sort_values("fiscal_year")
        if frame.empty:
            continue
        base = float(frame.iloc[0]["revenue"])
        index = frame["revenue"] / base * 100.0
        ax.plot(
            frame["fiscal_year"],
            index,
            marker="o",
            linewidth=2,
            label=f"{NAMES[ticker]} ({ticker})",
            color=PALETTE[ticker],
        )
        last = frame.iloc[-1]
        ax.annotate(
            f"{float(index.iloc[-1]):,.0f}",
            (int(last["fiscal_year"]), float(index.iloc[-1])),
            textcoords="offset points",
            xytext=(6, 4),
            fontsize=9,
            color=PALETTE[ticker],
        )
    ax.set_yscale("log")
    ax.set_title("Revenue growth — indexed, FY2019 = 100 (log scale)", fontsize=14)
    ax.set_xlabel("Fiscal year")
    ax.set_ylabel("Revenue index (FY2019 = 100, log scale)")
    ax.legend(fontsize=9, loc="upper left")
    ax.set_xticks(sorted(facts["fiscal_year"].unique()))
    _style(ax)
    fig.text(
        0.01,
        -0.01,
        "Source: SEC EDGAR 10-K filings. Fiscal years end in different months (see README). "
        "NVIDIA FY2019 revenue USD 11.7B to FY2026 USD 215.9B.",
        fontsize=8,
        color="#555555",
    )
    return _save(fig, root / CHARTS_DIRNAME / "01_revenue_growth.png")


def chart_margins(root: Path) -> Path:
    """02 — latest filed year: gross, operating and net margin by company."""
    summary = pd.read_csv(root / "data/processed/company_summary.csv")
    labels = ["Gross margin", "Operating margin", "Net margin"]
    columns = ["gross_margin_latest", "operating_margin_latest", "net_margin_latest"]
    fig, ax = plt.subplots(figsize=(12.8, 6.4))
    x = np.arange(len(summary))
    width = 0.25
    for i, (label, column) in enumerate(zip(labels, columns)):
        values = summary[column].to_numpy(dtype=float) * 100.0
        bars = ax.bar(
            x + (i - 1) * width, np.nan_to_num(values, nan=0.0), width, label=label
        )
        for bar, value in zip(bars, summary[column].to_numpy(dtype=float)):
            if np.isnan(value):
                ax.text(
                    bar.get_x() + bar.get_width() / 2,
                    2,
                    "n/a",
                    ha="center",
                    fontsize=9,
                    color="#555555",
                )
            else:
                ax.text(
                    bar.get_x() + bar.get_width() / 2,
                    bar.get_height() + 1,
                    f"{value * 100:.1f}%",
                    ha="center",
                    fontsize=8,
                )
    ax.set_xticks(x)
    ax.set_xticklabels(
        [
            f"{NAMES[t]} ({t})\nFY{int(fy)}"
            for t, fy in zip(summary["ticker"], summary["latest_fy"])
        ]
    )
    ax.set_title("Profitability in the latest filed year — margins (%)", fontsize=14)
    ax.set_ylabel("Margin (%)")
    ax.set_ylim(0, 80)
    ax.legend(fontsize=9)
    _style(ax)
    fig.text(
        0.01,
        -0.01,
        "Source: SEC EDGAR 10-K filings. AMZN/WMT gross margin is revenue minus the "
        "filer's cost-of-sales tag (derived, see data/README.md). J&J reports no "
        "operating-income tag, so its operating margin is n/a.",
        fontsize=8,
        color="#555555",
    )
    return _save(fig, root / CHARTS_DIRNAME / "02_margins.png")


def chart_leverage_liquidity(root: Path) -> Path:
    """03 — latest filed year: debt-to-equity and current ratio."""
    summary = pd.read_csv(root / "data/processed/company_summary.csv")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.8, 6.4))
    x = np.arange(len(summary))
    dte = summary["debt_to_equity_latest"].to_numpy(dtype=float)
    ax1.bar(x, np.nan_to_num(dte, nan=0.0), color="#455a64")
    for i, value in enumerate(summary["debt_to_equity_latest"].to_numpy(dtype=float)):
        if np.isnan(value):
            ax1.text(i, 0.05, "n/a", ha="center", fontsize=9, color="#555555")
        else:
            ax1.text(i, value + 0.03, f"{value:.2f}", ha="center", fontsize=9)
    ax1.set_xticks(x)
    ax1.set_xticklabels(summary["ticker"])
    ax1.set_title("Long-term debt / equity (noncurrent debt)", fontsize=12)
    ax1.set_ylabel("Debt-to-equity (x)")
    _style(ax1)
    cr = summary["current_ratio_latest"].to_numpy(dtype=float)
    ax2.bar(x, np.nan_to_num(cr, nan=0.0), color="#2e7d32")
    ax2.axhline(
        1.0,
        color="#d62728",
        linestyle="--",
        linewidth=1.5,
        label="1.0x — bills just covered",
    )
    for i, value in enumerate(summary["current_ratio_latest"].to_numpy(dtype=float)):
        if np.isnan(value):
            ax2.text(i, 0.1, "n/a", ha="center", fontsize=9, color="#555555")
        else:
            ax2.text(i, value + 0.08, f"{value:.2f}", ha="center", fontsize=9)
    ax2.set_xticks(x)
    ax2.set_xticklabels(summary["ticker"])
    ax2.set_title("Current ratio (current assets / current liabilities)", fontsize=12)
    ax2.set_ylabel("Current ratio (x)")
    ax2.legend(fontsize=8)
    _style(ax2)
    fig.suptitle("Leverage and liquidity in the latest filed year", fontsize=14)
    fig.text(
        0.01,
        -0.01,
        "Source: SEC EDGAR 10-K filings. Long-term debt is the noncurrent portion only "
        "(see data/README.md). Walmart's current ratio is below 1.0x — normal for a "
        "retailer that collects cash before it pays suppliers.",
        fontsize=8,
        color="#555555",
    )
    fig.tight_layout()
    return _save(fig, root / CHARTS_DIRNAME / "03_leverage_liquidity.png")


def chart_zscore(root: Path) -> Path:
    """04 — Altman Z' history with Safe / Grey / Distress bands."""
    zscore = pd.read_csv(root / "data/processed/zscore.csv")
    fig, ax = plt.subplots(figsize=(12.8, 6.4))
    ax.axhspan(2.90, 7.0, color="#c8e6c9", alpha=0.6)
    ax.axhspan(1.23, 2.90, color="#fff9c4", alpha=0.7)
    ax.axhspan(0.0, 1.23, color="#ffcdd2", alpha=0.6)
    ax.axhline(2.90, color="#2e7d32", linestyle="--", linewidth=1)
    ax.axhline(1.23, color="#c62828", linestyle="--", linewidth=1)
    ax.text(2026.6, 3.1, "Safe (> 2.90)", fontsize=9, color="#2e7d32", va="center")
    ax.text(
        2026.6, 2.0, "Grey zone (1.23–2.90)", fontsize=9, color="#795548", va="center"
    )
    ax.text(
        2026.6, 0.6, "Distress zone (< 1.23)", fontsize=9, color="#c62828", va="center"
    )
    for ticker in ORDER:
        frame = zscore[zscore["ticker"] == ticker].sort_values("fiscal_year")
        frame = frame.dropna(subset=["zprime"])
        if frame.empty:
            continue
        ax.plot(
            frame["fiscal_year"],
            frame["zprime"],
            marker="o",
            linewidth=2,
            label=f"{NAMES[ticker]} ({ticker})",
            color=PALETTE[ticker],
        )
    ax.set_title(
        "Altman Z'-score history — financial-health classification", fontsize=14
    )
    ax.set_xlabel("Fiscal year")
    ax.set_ylabel("Altman Z' (book-equity variant)")
    ax.set_xlim(2018.8, 2027.8)
    ax.set_ylim(0, 7.0)
    ax.set_xticks(sorted(zscore["fiscal_year"].unique()))
    ax.legend(fontsize=9, loc="upper left")
    _style(ax)
    fig.text(
        0.01,
        -0.01,
        "Z' is an evidence-limited classification from reported figures only — not a "
        "default prediction and not investment advice. J&J has no Z' (no operating-"
        "income tag in its filings). See README for the formula and bands.",
        fontsize=8,
        color="#555555",
    )
    return _save(fig, root / CHARTS_DIRNAME / "04_zscore.png")


def make_all_charts(root: Path | None = None) -> list[Path]:
    """Build all 4 charts; returns the written paths."""
    root = root or project_root()
    (root / CHARTS_DIRNAME).mkdir(parents=True, exist_ok=True)
    return [
        chart_revenue_growth(root),
        chart_margins(root),
        chart_leverage_liquidity(root),
        chart_zscore(root),
    ]


def main() -> None:
    """CLI: ``python -m src.make_charts``."""
    for path in make_all_charts():
        print(path)


if __name__ == "__main__":
    main()
