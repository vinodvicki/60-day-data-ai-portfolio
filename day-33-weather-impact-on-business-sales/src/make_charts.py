"""Day 33 — Weather Impact On Business Sales: charts.

Exactly 5 matplotlib charts (plan section 6). Every chart carries the
association wording ("associated with", never causal) and, where a
California number appears, the MSRS experimental-product caveat in short
form. The two pairs are never pooled: charts that show both pairs use
separate panels or separate labelled series.

Chart list:
    01_decision_chart.png   the roadmap deliverable (two panels, signal
                            bar printed, null-result wording where the
                            bar is not cleared)
    02_anomaly_vs_sales.png
    03_lag_correlations.png
    04_time_series.png
    05_subsector_contrast.png
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

SOURCE_LINE = "Source: NOAA nClimDiv + U.S. Census via FRED"
MSRS_SHORT = (
    "California sales: MSRS experimental blended Census product "
    "(YoY % only, ~3-month lag)"
)
SIGNAL_BAR_TEXT = "Signal bar: |r| >= 0.3 and 95% CI excludes 0 (ex-pandemic window)"
ASSOCIATION_NOTE = (
    "Associations only — this does not show that weather caused sales to move."
)
FLAG_LABELS = {"hot": "Hot", "cold": "Cold", "wet": "Wet", "dry": "Dry"}
FLAG_ORDER = ["hot", "cold", "wet", "dry"]
PANDEMIC_START = "2020-01"
PANDEMIC_END = "2021-12"


def _save(fig: plt.Figure, out: Path) -> Path:
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=150)
    plt.close(fig)
    return out


def _lag0_r(summary: pd.DataFrame, pair: str, weather_var: str) -> str:
    """Format a same-month ex-pandemic r with CI, or 'n/a' if absent."""
    rows = summary[
        (summary["pair"] == pair)
        & (summary["kind"] == "correlation")
        & (summary["weather_var"] == weather_var)
        & (summary["window"] == "ex_pandemic")
        & (summary["lag"] == 0)
    ]
    if rows.empty:
        return "n/a"
    row = rows.iloc[0]
    return (
        f"r = {row['r']:.2f} [{row['ci_low']:.2f}, {row['ci_high']:.2f}]"
        f" (n = {int(row['n'])})"
    )


def chart_decision_chart(summary: pd.DataFrame, out: Path) -> Path:
    """Decision chart: flag differences + same-month r + verdict, per pair."""
    fig = plt.figure(figsize=(15, 9.5))
    gs = fig.add_gridspec(2, 2, height_ratios=[3, 1.15], hspace=0.55, wspace=0.35)
    fig.suptitle(
        "Weather and retail sales — what should a retailer do differently?",
        fontsize=15,
        fontweight="bold",
    )
    specs = [
        ("national", "National (CONUS)\nRSXFS MoM % vs weather anomaly"),
        (
            "california",
            "California\nMSRS YoY % vs YoY weather change",
        ),
    ]
    for col, (pair, title) in enumerate(specs):
        ax = fig.add_subplot(gs[0, col])
        flags = summary[
            (summary["pair"] == pair)
            & (summary["kind"] == "flag")
            & (summary["window"] == "ex_pandemic")
        ]
        ax.set_title(title, fontsize=12)
        ax.axvline(0, color="grey", linewidth=0.8)
        values: list[tuple[int, float, float, float, int]] = []
        for i, flag in enumerate(FLAG_ORDER):
            row = flags[flags["flag"] == flag]
            if row.empty:
                continue
            r = row.iloc[0]
            # A pair with no data (synthetic mode: national absent) emits
            # flag rows with NaN diffs — skip them, do not plot NaN limits.
            if not np.isfinite(float(r["diff"])):
                continue
            values.append(
                (
                    i,
                    float(r["diff"]),
                    float(r["diff_ci_low"]),
                    float(r["diff_ci_high"]),
                    int(r["n_flagged"]),
                )
            )
        if values:
            lo_min = min(v[2] for v in values)
            hi_max = max(v[3] for v in values)
            span = max(hi_max - lo_min, 0.5)
            x_lo = lo_min - 0.35 * span
            x_hi = hi_max + 0.75 * span
            ax.set_xlim(x_lo, x_hi)
            for i, diff, lo, hi, n_flag in values:
                ax.errorbar(
                    [diff],
                    [i],
                    xerr=[[diff - lo], [hi - diff]],
                    fmt="o",
                    capsize=5,
                    color="#1f77b4",
                )
                # Right-aligned at the panel edge: clear of every bar.
                ax.text(
                    x_hi - 0.02 * span,
                    i,
                    f"{diff:+.2f} [{lo:+.2f}, {hi:+.2f}] (n={n_flag})",
                    va="center",
                    ha="right",
                    fontsize=9,
                )
        else:
            ax.text(
                0.5,
                0.5,
                "No flag data available",
                ha="center",
                va="center",
                transform=ax.transAxes,
            )
        ax.set_yticks(range(len(FLAG_ORDER)))
        ax.set_yticklabels([FLAG_LABELS[f] for f in FLAG_ORDER])
        ax.set_xlabel("Mean sales difference, flagged vs unflagged months")
        ax.invert_yaxis()
        verdict_rows = summary[
            (summary["pair"] == pair) & (summary["kind"] == "decision")
        ]
        verdict = (
            verdict_rows.iloc[0]["verdict"]
            if not verdict_rows.empty
            else "no weather signal strong enough to plan on"
        )
        if pair == "national":
            r_lines = (
                "tmax anomaly "
                + _lag0_r(summary, pair, "tmax_anomaly")
                + "\npcpn anomaly "
                + _lag0_r(summary, pair, "pcpn_anomaly")
            )
        else:
            r_lines = (
                "tmax YoY change "
                + _lag0_r(summary, pair, "tmax_yoy")
                + "\npcpn YoY change "
                + _lag0_r(summary, pair, "pcpn_yoy")
            )
        text_ax = fig.add_subplot(gs[1, col])
        text_ax.axis("off")
        text_ax.text(
            0.0,
            1.0,
            "Same-month r (ex-pandemic):\n" + r_lines + "\nVerdict: " + verdict + ".\n"
            "Action: plan on calendar/season, not on weather anomalies.",
            transform=text_ax.transAxes,
            fontsize=10,
            va="top",
            ha="left",
            bbox={
                "boxstyle": "round,pad=0.5",
                "facecolor": "#f2f2f2",
                "edgecolor": "#999999",
            },
        )
    fig.text(0.5, 0.03, f"{SIGNAL_BAR_TEXT}. {SOURCE_LINE}.", ha="center", fontsize=9)
    fig.text(0.5, 0.005, ASSOCIATION_NOTE, ha="center", fontsize=9, style="italic")
    fig.subplots_adjust(
        left=0.06, right=0.98, top=0.90, bottom=0.14, hspace=0.6, wspace=0.3
    )
    return _save(fig, out)


def chart_anomaly_vs_sales(
    national: pd.DataFrame, california: pd.DataFrame, out: Path
) -> Path:
    """Scatter: weather anomaly vs sales measure, both pairs, both variables."""
    fig, axes = plt.subplots(2, 2, figsize=(14, 10), sharex="col")
    fig.suptitle(
        "Monthly sales against weather anomalies — one dot per month",
        fontsize=15,
        fontweight="bold",
    )
    specs = [
        (
            national,
            "tmax_anomaly",
            "RSXFS MoM %",
            "National: tmax anomaly vs RSXFS MoM % (1992-02 – 2026-10)",
        ),
        (
            california,
            "tmax_yoy",
            "MSRS YoY %",
            "California: YoY tmax change vs MSRS YoY % (2019-01 – 2026-08)",
        ),
        (
            national,
            "pcpn_anomaly",
            "RSXFS MoM %",
            "National: pcpn anomaly vs RSXFS MoM %",
        ),
        (
            california,
            "pcpn_yoy",
            "MSRS YoY %",
            "California: YoY pcpn change vs MSRS YoY %",
        ),
    ]
    for ax, (pair, weather_col, sales_label, title) in zip(
        axes.flat, specs, strict=True
    ):
        ax.set_title(title, fontsize=11)
        if pair.empty:
            ax.text(
                0.5, 0.5, "No data", ha="center", va="center", transform=ax.transAxes
            )
            continue
        pandemic = pair["pandemic"].fillna(False).to_numpy(dtype=bool)
        ax.scatter(
            pair.loc[~pandemic, weather_col],
            pair.loc[~pandemic, "sales"],
            s=14,
            alpha=0.6,
            label="Other months",
        )
        ax.scatter(
            pair.loc[pandemic, weather_col],
            pair.loc[pandemic, "sales"],
            s=14,
            alpha=0.8,
            color="#d62728",
            label="Pandemic months (2020-01 – 2021-12)",
        )
        ax.axhline(0, color="grey", linewidth=0.8)
        ax.axvline(0, color="grey", linewidth=0.8)
        ax.set_xlabel("Weather variable (°F or inches)")
        ax.set_ylabel(f"Sales measure ({sales_label})")
        ax.legend(fontsize=8, loc="best")
    fig.text(
        0.5,
        0.01,
        f"{SOURCE_LINE}. {MSRS_SHORT}. {ASSOCIATION_NOTE}",
        ha="center",
        fontsize=9,
    )
    fig.tight_layout(rect=(0, 0.04, 1, 0.95))
    return _save(fig, out)


def chart_lag_correlations(summary: pd.DataFrame, out: Path) -> Path:
    """Lag profile: r vs lag (-2..+2) with 95% CI whiskers, ex-pandemic."""
    fig, axes = plt.subplots(1, 2, figsize=(14, 7), sharey=True)
    fig.suptitle(
        "Does weather lead sales? Lagged correlations (ex-pandemic window)",
        fontsize=15,
        fontweight="bold",
    )
    var_specs = [
        ("tmax", "tmax_anomaly", "tmax_yoy"),
        ("pcpn", "pcpn_anomaly", "pcpn_yoy"),
    ]
    for ax, (label, nat_var, ca_var) in zip(axes, var_specs, strict=True):
        ax.set_title(f"{label} — same-month and lagged r", fontsize=12)
        ax.axvspan(0.5, 2.5, color="#ffe6e6", alpha=0.6)
        ax.axhline(0, color="grey", linewidth=0.8)
        ax.axvline(0.5, color="#d62728", linewidth=0.8, linestyle="--")
        for pair, var, marker, color in (
            ("national", nat_var, "o", "#1f77b4"),
            ("california", ca_var, "s", "#ff7f0e"),
        ):
            rows = summary[
                (summary["pair"] == pair)
                & (summary["kind"] == "correlation")
                & (summary["weather_var"] == var)
                & (summary["window"] == "ex_pandemic")
            ].sort_values("lag")
            if rows.empty:
                continue
            lags = rows["lag"].to_numpy(dtype=float)
            r_vals = rows["r"].to_numpy(dtype=float)
            lo = rows["ci_low"].to_numpy(dtype=float)
            hi = rows["ci_high"].to_numpy(dtype=float)
            ax.errorbar(
                lags,
                r_vals,
                yerr=[r_vals - lo, hi - r_vals],
                fmt=marker + "-",
                capsize=4,
                color=color,
                label=f"{pair} ({var})",
            )
        ax.set_xticks([-2, -1, 0, 1, 2])
        ax.set_xlabel("Lag (months; -1 = weather one month before sales)")
        ax.legend(fontsize=9, loc="best")
    axes[0].set_ylabel("Pearson r (with 95% CI)")
    axes[1].text(
        0.98,
        0.02,
        "Shaded lags +1/+2: placebo — sales leading weather.\n"
        "A nonzero value here flags a seasonal artefact.",
        transform=axes[1].transAxes,
        fontsize=9,
        ha="right",
        va="bottom",
        bbox={
            "boxstyle": "round,pad=0.4",
            "facecolor": "#ffe6e6",
            "edgecolor": "#d62728",
        },
    )
    fig.text(
        0.5,
        0.01,
        f"{SOURCE_LINE}. {MSRS_SHORT}. {ASSOCIATION_NOTE}",
        ha="center",
        fontsize=9,
    )
    fig.tight_layout(rect=(0, 0.05, 1, 0.93))
    return _save(fig, out)


def chart_time_series(
    national: pd.DataFrame, california: pd.DataFrame, out: Path
) -> Path:
    """Dual-axis time series: sales measure + weather, pandemic shaded."""
    fig, axes = plt.subplots(2, 1, figsize=(14, 9), sharex=False)
    fig.suptitle(
        "Monthly sales and weather, side by side",
        fontsize=15,
        fontweight="bold",
    )
    specs = [
        (
            national,
            "tmax_anomaly",
            "RSXFS MoM %",
            "National: RSXFS MoM % and tmax anomaly (1992-02 – 2026-10)",
        ),
        (
            california,
            "tmax_yoy",
            "MSRS YoY %",
            "California: MSRS YoY % and YoY tmax change (2019-01 – 2026-08)",
        ),
    ]
    for ax, (pair, weather_col, sales_label, title) in zip(axes, specs, strict=True):
        ax.set_title(title, fontsize=12)
        if pair.empty:
            ax.text(
                0.5, 0.5, "No data", ha="center", va="center", transform=ax.transAxes
            )
            continue
        dates = pd.to_datetime(pair["year_month"])
        ax.axvspan(
            pd.Timestamp(PANDEMIC_START),
            pd.Timestamp("2022-01"),
            color="#ffe6e6",
            alpha=0.7,
            label="Pandemic window (2020-01 – 2021-12)",
        )
        ax.plot(
            dates,
            pair["sales"],
            color="#1f77b4",
            linewidth=0.9,
            label=f"Sales ({sales_label})",
        )
        ax.set_ylabel(f"Sales ({sales_label})", color="#1f77b4")
        ax.tick_params(axis="y", labelcolor="#1f77b4")
        ax2 = ax.twinx()
        ax2.plot(
            dates,
            pair[weather_col],
            color="#ff7f0e",
            linewidth=0.9,
            label="Weather (°F)",
        )
        ax2.set_ylabel("Weather (°F)", color="#ff7f0e")
        ax2.tick_params(axis="y", labelcolor="#ff7f0e")
        ax.legend(fontsize=9, loc="upper left")
    fig.text(
        0.5,
        0.01,
        f"{SOURCE_LINE}. {MSRS_SHORT}. {ASSOCIATION_NOTE}",
        ha="center",
        fontsize=9,
    )
    fig.tight_layout(rect=(0, 0.04, 1, 0.94))
    return _save(fig, out)


def chart_subsector_contrast(subsector: pd.DataFrame, out: Path) -> Path:
    """Grouped bars: same-month r for CA total vs 445 vs 448, ex-pandemic."""
    fig, axes = plt.subplots(1, 2, figsize=(14, 7), sharey=True)
    fig.suptitle(
        "California subsectors: which categories tracked the weather?",
        fontsize=15,
        fontweight="bold",
    )
    labels = ["total", "food_beverage_445", "clothing_448"]
    display = ["Total retail", "Food & beverage (445)", "Clothing (448)"]
    x = np.arange(len(labels))
    width = 0.6
    for ax, weather_var, title in zip(
        axes,
        ("tmax_yoy", "pcpn_yoy"),
        ("YoY tmax change", "YoY pcpn change"),
        strict=True,
    ):
        ax.set_title(f"{title} vs MSRS YoY %", fontsize=12)
        ax.axhline(0, color="grey", linewidth=0.8)
        rows = subsector[
            (subsector["weather_var"] == weather_var)
            & (subsector["window"] == "ex_pandemic")
        ]
        heights: list[float] = []
        lo_err: list[float] = []
        hi_err: list[float] = []
        ns: list[int] = []
        for label in labels:
            row = rows[rows["series"] == label]
            if row.empty:
                heights.append(0.0)
                lo_err.append(0.0)
                hi_err.append(0.0)
                ns.append(0)
            else:
                r0 = row.iloc[0]
                heights.append(float(r0["r"]))
                lo_err.append(float(r0["r"]) - float(r0["ci_low"]))
                hi_err.append(float(r0["ci_high"]) - float(r0["r"]))
                ns.append(int(r0["n"]))
        ax.bar(
            x,
            heights,
            width,
            yerr=[lo_err, hi_err],
            capsize=5,
            color=["#1f77b4", "#2ca02c", "#ff7f0e"],
        )
        for xi, h, n in zip(x, heights, ns, strict=True):
            ax.text(
                xi,
                h + (0.03 if h >= 0 else -0.06),
                f"{h:.2f} (n={n})",
                ha="center",
                fontsize=9,
            )
        ax.set_xticks(x)
        ax.set_xticklabels(display, fontsize=10)
        ax.set_ylabel("Same-month Pearson r (with 95% CI)")
    fig.text(
        0.5,
        0.02,
        f"{SOURCE_LINE}. {MSRS_SHORT}. {ASSOCIATION_NOTE}",
        ha="center",
        fontsize=9,
    )
    fig.tight_layout(rect=(0, 0.06, 1, 0.93))
    return _save(fig, out)


def make_all_charts(processed_dir: Path, charts_dir: Path) -> list[Path]:
    """Build all 5 charts from data/processed/*.csv only."""
    summary = pd.read_csv(processed_dir / "association_summary.csv")
    national = pd.read_csv(processed_dir / "national_pair.csv")
    california = pd.read_csv(processed_dir / "california_pair.csv")
    subsector = pd.read_csv(processed_dir / "subsector_correlations.csv")
    charts_dir.mkdir(parents=True, exist_ok=True)
    return [
        chart_decision_chart(summary, charts_dir / "01_decision_chart.png"),
        chart_anomaly_vs_sales(
            national,
            california,
            charts_dir / "02_anomaly_vs_sales.png",
        ),
        chart_lag_correlations(summary, charts_dir / "03_lag_correlations.png"),
        chart_time_series(national, california, charts_dir / "04_time_series.png"),
        chart_subsector_contrast(subsector, charts_dir / "05_subsector_contrast.png"),
    ]


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    made = make_all_charts(root / "data" / "processed", root / "outputs" / "charts")
    for path in made:
        print(f"{path} ({path.stat().st_size} bytes)")
