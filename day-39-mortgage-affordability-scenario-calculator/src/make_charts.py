"""Day 39 charts: five matplotlib figures from processed CSVs."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
CHARTS = ROOT / "outputs" / "charts"
TEAL = "#0f766e"
RUST = "#b45309"
GREY = "#64748b"
NOTE = (
    "Scenario arithmetic, not lending advice. Tax 1.10% + insurance 0.35% "
    "of price/yr are labelled assumptions."
)


def _save(fig: plt.Figure, name: str) -> Path:
    CHARTS.mkdir(parents=True, exist_ok=True)
    path = CHARTS / name
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def chart_state_dti(table: pd.DataFrame) -> Path:
    ordered = table.sort_values("front_dti_pct")
    colors = [TEAL if v <= 28 else RUST for v in ordered["front_dti_pct"]]
    fig, ax = plt.subplots(figsize=(11, 8))
    ax.barh(ordered["state_abbr"], ordered["front_dti_pct"], color=colors)
    ax.axvline(28, color="black", linestyle="--", linewidth=1.2)
    ax.text(28.3, len(ordered) - 1, "28% guidepost", fontsize=9, va="center")
    ax.set_xlabel("Front DTI: PITI as % of ACS 2025 median household income")
    ax.set_title(
        "Typical-home PITI burden by state\n"
        "ZHVI Dec-2025 price, 20% down, 30-yr PMMS rate, labelled tax/insurance",
        fontsize=12,
    )
    ax.tick_params(axis="y", labelsize=8)
    fig.text(0.01, 0.005, NOTE, fontsize=7.5, color=GREY)
    return _save(fig, "01_state_front_dti.png")


def chart_heatmap(grid: pd.DataFrame) -> Path:
    pivot = grid.pivot(index="rate_pct", columns="down_pct", values="piti_monthly_usd")
    fig, ax = plt.subplots(figsize=(9, 6.5))
    image = ax.imshow(pivot.to_numpy(), cmap="YlOrRd", aspect="auto")
    ax.set_xticks(range(len(pivot.columns)), [f"{c:.0%}" for c in pivot.columns])
    ax.set_yticks(range(len(pivot.index)), [f"{i:.2f}%" for i in pivot.index])
    ax.set_xlabel("Down payment (PMI applies below 20%)")
    ax.set_ylabel("30-yr fixed rate")
    for i in range(pivot.shape[0]):
        for j in range(pivot.shape[1]):
            ax.text(
                j, i, f"${pivot.iloc[i, j]:,.0f}", ha="center", va="center", fontsize=8
            )
    fig.colorbar(image, ax=ax, label="Monthly PITI ($)")
    ax.set_title("Reference-home monthly PITI: rate x down payment", fontsize=12)
    fig.text(0.01, 0.005, NOTE, fontsize=7.5, color=GREY)
    return _save(fig, "02_rate_down_heatmap.png")


def chart_tornado(tornado: pd.DataFrame) -> Path:
    ordered = tornado.sort_values("swing_usd")
    base = float(ordered["base_piti_usd"].iloc[0])
    fig, ax = plt.subplots(figsize=(10, 5.5))
    ax.barh(
        ordered["assumption"],
        ordered["piti_low_usd"] - base,
        left=base,
        color=TEAL,
        label="Low setting",
    )
    ax.barh(
        ordered["assumption"],
        ordered["piti_high_usd"] - base,
        left=base,
        color=RUST,
        label="High setting",
    )
    ax.axvline(base, color="black", linewidth=1.2)
    for pos, (_, row) in enumerate(ordered.iterrows()):
        ax.text(
            float(row["piti_high_usd"]) + 15,
            pos,
            f"swing ${float(row['swing_usd']):,.0f}",
            va="center",
            fontsize=9,
        )
    ax.set_xlabel("Monthly PITI ($) — one assumption moved at a time")
    ax.set_title(f"Tornado sensitivity around base PITI ${base:,.0f}/mo", fontsize=12)
    ax.legend(loc="lower right", fontsize=9)
    ax.set_xlim(
        float(ordered["piti_low_usd"].min()) - 120,
        float(ordered["piti_high_usd"].max()) + 260,
    )
    fig.text(0.01, 0.005, NOTE, fontsize=7.5, color=GREY)
    return _save(fig, "03_tornado_sensitivity.png")


def chart_amortisation(frame: pd.DataFrame) -> Path:
    fig, axes = plt.subplots(1, 2, figsize=(11, 5), sharex=True)
    axes[0].plot(
        frame["year"],
        frame["balance_base_usd"] / 1000,
        color=TEAL,
        linewidth=2,
        label="Base payment",
    )
    axes[0].plot(
        frame["year"],
        frame["balance_extra200_usd"] / 1000,
        color=RUST,
        linewidth=2,
        label="+$200/mo extra principal",
    )
    axes[0].set_ylabel("Loan balance ($000)")
    axes[0].set_xlabel("Year")
    axes[0].set_title("Balance path (reference loan)")
    axes[0].legend(fontsize=9)
    axes[0].grid(alpha=0.3)
    axes[1].plot(
        frame["year"],
        frame["cum_interest_base_usd"] / 1000,
        color=TEAL,
        linewidth=2,
        label="Base",
    )
    axes[1].plot(
        frame["year"],
        frame["cum_interest_extra200_usd"] / 1000,
        color=RUST,
        linewidth=2,
        label="+$200/mo extra",
    )
    axes[1].set_ylabel("Cumulative interest paid ($000)")
    axes[1].set_xlabel("Year")
    axes[1].set_title("Cumulative interest")
    axes[1].legend(fontsize=9)
    axes[1].grid(alpha=0.3)
    fig.suptitle("Amortisation: extra principal bends both curves", fontsize=12)
    fig.text(0.01, 0.005, NOTE, fontsize=7.5, color=GREY)
    return _save(fig, "04_amortisation_paths.png")


def chart_rates(rates: pd.DataFrame) -> Path:
    dates = pd.to_datetime(rates["date"])
    fig, ax = plt.subplots(figsize=(11, 5.5))
    ax.plot(
        dates, rates["rate_30yr_pct"], color=TEAL, linewidth=2, label="30-yr fixed PMMS"
    )
    ax.plot(
        dates, rates["rate_15yr_pct"], color=RUST, linewidth=2, label="15-yr fixed PMMS"
    )
    for col, color in [("rate_30yr_pct", TEAL), ("rate_15yr_pct", RUST)]:
        last = float(rates[col].iloc[-1])
        ax.annotate(
            f"{last:.2f}%",
            (dates.iloc[-1], last),
            textcoords="offset points",
            xytext=(6, 6),
            fontsize=10,
            color=color,
            fontweight="bold",
        )
    spread = rates["rate_30yr_pct"] - rates["rate_15yr_pct"]
    ax.fill_between(
        dates, rates["rate_15yr_pct"], rates["rate_30yr_pct"], color=GREY, alpha=0.15
    )
    ax.set_ylabel("Weekly average rate (%)")
    ax.set_title(
        "Freddie Mac PMMS via FRED, weekly 2024-2026 "
        f"(latest spread {float(spread.iloc[-1]):.2f}pp)",
        fontsize=12,
    )
    ax.legend(fontsize=9)
    ax.grid(alpha=0.3)
    fig.text(
        0.01,
        0.005,
        "PMMS is a survey average for prime conforming borrowers, "
        "not an individual quote.",
        fontsize=7.5,
        color=GREY,
    )
    return _save(fig, "05_pmms_rate_history.png")


def main() -> int:
    processed = ROOT / "data" / "processed"
    paths = [
        chart_state_dti(pd.read_csv(processed / "state_scenarios.csv")),
        chart_heatmap(pd.read_csv(processed / "sensitivity_grid.csv")),
        chart_tornado(pd.read_csv(processed / "tornado_sensitivity.csv")),
        chart_amortisation(pd.read_csv(processed / "amortisation_reference.csv")),
        chart_rates(
            pd.read_csv(ROOT / "data" / "raw" / "fred_mortgage_rates_weekly.csv")
        ),
    ]
    for path in paths:
        print(path.name, path.stat().st_size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
