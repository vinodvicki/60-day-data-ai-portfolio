"""Generate the five Day 40 charts from processed CSVs (matplotlib)."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
PROCESSED = ROOT / "data" / "processed"
CHARTS = ROOT / "outputs" / "charts"
FOOTNOTE = (
    "Source: SMARD (Bundesnetzagentur), filter 410, DE total load, CC BY 4.0. "
    "Calendar seasonality only - no weather."
)
DOW_LABELS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
MONTH_LABELS = [
    "Jan",
    "Feb",
    "Mar",
    "Apr",
    "May",
    "Jun",
    "Jul",
    "Aug",
    "Sep",
    "Oct",
    "Nov",
    "Dec",
]


def _load(name: str) -> pd.DataFrame:
    return pd.read_csv(PROCESSED / name)


def _finish(fig: plt.Figure, name: str) -> Path:
    fig.text(0.01, 0.005, FOOTNOTE, fontsize=7, color="#555555")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    CHARTS.mkdir(parents=True, exist_ok=True)
    path = CHARTS / name
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def chart_history_forecast(daily: pd.DataFrame, forecast: pd.DataFrame) -> Path:
    fig, ax = plt.subplots(figsize=(11, 4.8))
    dates = pd.to_datetime(daily["date"])
    ax.plot(
        dates,
        daily["total_mwh"] / 1000,
        lw=0.7,
        color="#4C72B0",
        label="Daily total (actual)",
    )
    fdates = pd.to_datetime(forecast["date"])
    ax.plot(
        fdates,
        forecast["total_forecast"] / 1000,
        color="#C44E52",
        lw=2,
        label=f"28-day forecast ({forecast['total_model'].iloc[0]})",
    )
    ax.fill_between(
        fdates,
        forecast["total_lo95"] / 1000,
        forecast["total_hi95"] / 1000,
        color="#C44E52",
        alpha=0.15,
        label="95% interval",
    )
    ax.fill_between(
        fdates,
        forecast["total_lo80"] / 1000,
        forecast["total_hi80"] / 1000,
        color="#C44E52",
        alpha=0.30,
        label="80% interval",
    )
    ax.set_ylabel("Daily consumption (GWh)")
    ax.set_title("Germany daily electricity consumption and 28-day forecast")
    ax.legend(loc="upper left", fontsize=8)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    ax.grid(alpha=0.3)
    return _finish(fig, "01_daily_total_forecast.png")


def chart_heatmap(profile: pd.DataFrame) -> Path:
    pivot = (
        profile.pivot(index="day_of_week", columns="hour_local", values="mean_mw")
        / 1000.0
    )
    fig, ax = plt.subplots(figsize=(11, 4.2))
    image = ax.imshow(pivot.to_numpy(), aspect="auto", cmap="viridis")
    ax.set_xticks(range(24))
    ax.set_xticklabels([str(h) for h in range(24)], fontsize=8)
    ax.set_yticks(range(7))
    ax.set_yticklabels(DOW_LABELS)
    ax.set_xlabel("Hour of day (Europe/Berlin)")
    ax.set_title("Mean load by hour and day of week (GW)")
    fig.colorbar(image, ax=ax, label="Mean load (GW)")
    return _finish(fig, "02_hour_dow_heatmap.png")


def chart_backtest(metrics: pd.DataFrame) -> Path:
    pooled = metrics[metrics["band"] == "all"]
    models = ["naive", "seasonal_naive", "holt_winters", "seasonal_ridge"]
    labels = ["Naive", "Seasonal\nnaive", "Holt-\nWinters", "Seasonal\nridge"]
    x = np.arange(len(models))
    fig, ax = plt.subplots(figsize=(9, 4.8))
    for offset, series, label in (
        (-0.2, "daily_total", "Daily total"),
        (0.2, "daily_peak", "Daily peak"),
    ):
        values = [
            float(
                pooled[(pooled["series"] == series) & (pooled["model"] == m)][
                    "wape_pct"
                ].iloc[0]
            )
            for m in models
        ]
        bars = ax.bar(x + offset, values, width=0.4, label=label)
        for bar, value in zip(bars, values):
            ax.text(
                bar.get_x() + bar.get_width() / 2,
                value + 0.15,
                f"{value:.2f}%",
                ha="center",
                fontsize=8,
            )
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylabel("Backtest WAPE (%) - lower is better")
    ax.set_title("Rolling-origin backtest accuracy (26 origins, horizon 28 days)")
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    ax.set_ylim(0, ax.get_ylim()[1] * 1.15)
    return _finish(fig, "03_backtest_wape.png")


def chart_seasonal(indices: pd.DataFrame) -> Path:
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.4))
    dow = indices[indices["kind"] == "day_of_week"].sort_values("key")
    x = np.arange(len(dow))
    axes[0].bar(
        x - 0.2, dow["total_index"], width=0.4, color="#4C72B0", label="Daily total"
    )
    axes[0].bar(
        x + 0.2, dow["peak_index"], width=0.4, color="#DD8452", label="Daily peak"
    )
    axes[0].set_xticks(x)
    axes[0].set_xticklabels([DOW_LABELS[int(k)] for k in dow["key"]])
    axes[0].set_ylim(0.75, 1.12)
    axes[0].axhline(1.0, color="black", lw=1)
    axes[0].set_title("Day-of-week index (1.0 = average day)")
    axes[0].legend(fontsize=8)
    month = indices[indices["kind"] == "month"].sort_values("key")
    axes[1].plot(
        [MONTH_LABELS[int(k) - 1] for k in month["key"]],
        month["total_index"],
        marker="o",
        label="Daily total",
    )
    axes[1].plot(
        [MONTH_LABELS[int(k) - 1] for k in month["key"]],
        month["peak_index"],
        marker="s",
        label="Daily peak",
    )
    axes[1].axhline(1.0, color="black", lw=1)
    axes[1].set_title("Month index (1.0 = average day)")
    axes[1].tick_params(axis="x", rotation=45)
    axes[1].legend(fontsize=8)
    for ax in axes:
        ax.grid(axis="y", alpha=0.3)
    fig.suptitle("Seasonal shape of German electricity load")
    return _finish(fig, "04_seasonal_indices.png")


def chart_peak(daily: pd.DataFrame, forecast: pd.DataFrame) -> Path:
    recent = daily.tail(180)
    fig, ax = plt.subplots(figsize=(11, 4.8))
    ax.plot(
        pd.to_datetime(recent["date"]),
        recent["peak_mw"] / 1000,
        lw=1,
        color="#4C72B0",
        label="Daily peak (actual, last 180 days)",
    )
    fdates = pd.to_datetime(forecast["date"])
    ax.plot(
        fdates,
        forecast["peak_forecast"] / 1000,
        color="#C44E52",
        lw=2,
        marker="o",
        ms=3,
        label=f"28-day peak forecast ({forecast['peak_model'].iloc[0]})",
    )
    ax.fill_between(
        fdates,
        forecast["peak_lo80"] / 1000,
        forecast["peak_hi80"] / 1000,
        color="#C44E52",
        alpha=0.25,
        label="80% interval",
    )
    peak_row = forecast.loc[forecast["peak_forecast"].idxmax()]
    ax.annotate(
        f"Forecast peak {peak_row['peak_forecast'] / 1000:.1f} GW\n"
        f"{peak_row['date']} ~{int(peak_row['expected_peak_hour_local']):02d}:00",
        xy=(pd.to_datetime(peak_row["date"]), peak_row["peak_forecast"] / 1000),
        xytext=(-130, 25),
        textcoords="offset points",
        fontsize=9,
        arrowprops={"arrowstyle": "->"},
    )
    ax.set_ylabel("Daily peak demand (GW)")
    ax.set_title("Peak-demand forecast: next 28 days")
    ax.legend(loc="upper left", fontsize=8)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m-%d"))
    fig.autofmt_xdate(rotation=30)
    ax.grid(alpha=0.3)
    return _finish(fig, "05_peak_demand_forecast.png")


def main() -> list[Path]:
    daily = _load("daily_load.csv")
    forecast = _load("forecast_28d.csv")
    paths = [
        chart_history_forecast(daily, forecast),
        chart_heatmap(_load("hourly_profile.csv")),
        chart_backtest(_load("backtest_metrics.csv")),
        chart_seasonal(_load("seasonal_indices.csv")),
        chart_peak(daily, forecast),
    ]
    for path in paths:
        print(path.name, path.stat().st_size)
    return paths


if __name__ == "__main__":
    main()
