"""Day 41 charts: exactly five PNGs from the committed processed CSVs.

01 + 02 are the roadmap deliverable (generation chart and solar yield
comparison). Measured feed-in (SMARD) and modelled city yield (ERA5 x
assumed PR 0.80) are labelled as such on every chart that shows them.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
PROCESSED = ROOT / "data" / "processed"
CHARTS = ROOT / "outputs" / "charts"
ATTRIBUTION = (
    "Measured feed-in: Bundesnetzagentur | SMARD.de (CC BY 4.0). "
    "Weather/yield: ERA5 via Open-Meteo (CC BY 4.0), modelled."
)
plt.rcParams.update(
    {"font.size": 11, "axes.titlesize": 13, "axes.labelsize": 11, "figure.dpi": 150}
)


def _load(name: str) -> pd.DataFrame:
    return pd.read_csv(PROCESSED / name)


def _finish(fig: plt.Figure, path: Path) -> Path:
    fig.text(0.01, 0.005, ATTRIBUTION, fontsize=8, color="#555555")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def chart_generation_cf(output_dir: Path = CHARTS) -> Path:
    """01: daily generation + 28-day mean, CF-proxy panel below."""
    daily = _load("daily_solar.csv")
    daily["date"] = pd.to_datetime(daily["date"])
    daily["rolling"] = daily["generation_gwh"].rolling(28, center=True).mean()
    fig, axes = plt.subplots(2, 1, figsize=(11, 6.5), sharex=True)
    axes[0].plot(
        daily["date"],
        daily["generation_gwh"],
        lw=0.7,
        color="#9db8d2",
        label="Daily feed-in",
    )
    axes[0].plot(
        daily["date"],
        daily["rolling"],
        lw=2.0,
        color="#c25e00",
        label="28-day rolling mean",
    )
    axes[0].set_ylabel("PV feed-in (GWh/day)")
    axes[0].set_title(
        "Germany measured PV feed-in and capacity-factor proxy\n"
        "(feed-in excludes self-consumption; CF is a trailing-P99 proxy)"
    )
    axes[0].legend(loc="upper left")
    axes[0].grid(alpha=0.3)
    axes[1].plot(daily["date"], daily["cf_proxy"], lw=0.9, color="#1a7a4a")
    axes[1].plot(
        daily["date"],
        daily["cf_proxy"].rolling(28, center=True).mean(),
        lw=2.0,
        color="#0b3d24",
        label="CF proxy, 28-day mean",
    )
    axes[1].set_ylabel("CF proxy")
    axes[1].set_xlabel("Date (Europe/Berlin day)")
    axes[1].legend(loc="upper left")
    axes[1].grid(alpha=0.3)
    axes[1].xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    return _finish(fig, output_dir / "01_daily_generation_cf_proxy.png")


def chart_monthly_yield(output_dir: Path = CHARTS) -> Path:
    """02: monthly modelled specific yield by city (PR 0.80 assumed)."""
    monthly = _load("monthly_yield_by_city.csv")
    monthly["month_start"] = pd.to_datetime(monthly["month"] + "-01")
    fig, ax = plt.subplots(figsize=(11, 6))
    for city, group in monthly.groupby("city"):
        ax.plot(
            group["month_start"],
            group["mean_daily_yield_kwh_per_kwp_pr080"],
            marker="o",
            ms=3,
            lw=1.8,
            label=city,
        )
    ax.set_ylabel("Modelled yield (kWh/kWp/day, monthly mean)")
    ax.set_xlabel("Month")
    ax.set_title(
        "Modelled solar yield comparison by city (ERA5 radiation x PR 0.80 assumed)\n"
        "Weather-only comparison; no city-level measured generation exists"
    )
    ax.legend(ncol=5, loc="upper center", bbox_to_anchor=(0.5, -0.14))
    ax.grid(alpha=0.3)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    return _finish(fig, output_dir / "02_monthly_yield_by_city.png")


def chart_radiation_scatter(output_dir: Path = CHARTS) -> Path:
    """03: radiation vs generation coloured by year (capacity confound)."""
    daily = _load("daily_solar.csv")
    daily["date"] = pd.to_datetime(daily["date"])
    fig, ax = plt.subplots(figsize=(11, 6))
    for year, group in daily.groupby(daily["date"].dt.year):
        ax.scatter(
            group["radiation_kwh_m2_day_5city_mean"],
            group["generation_gwh"],
            s=14,
            alpha=0.55,
            label=str(int(year)),
        )
    ax.set_xlabel("5-city mean radiation (kWh/m2/day, ERA5 modelled GHI)")
    ax.set_ylabel("Measured PV feed-in (GWh/day)")
    ax.set_title(
        "Same sun, more fleet: generation vs radiation by year\n"
        "The upward year shift is capacity growth, not better weather"
    )
    ax.legend(title="Year")
    ax.grid(alpha=0.3)
    return _finish(fig, output_dir / "03_radiation_vs_generation_by_year.png")


def chart_holdout(output_dir: Path = CHARTS) -> Path:
    """04: holdout actual vs the three models, winner/WAPE annotated."""
    predictions = _load("holdout_predictions.csv")
    metrics = _load("holdout_metrics.csv")
    predictions["date"] = pd.to_datetime(predictions["date"])
    labels = {
        "seasonal_naive_gwh": ("seasonal_naive", "Seasonal-naive (lag 364)"),
        "radiation_ols_gwh": ("radiation_ols", "Radiation-only OLS"),
        "ridge_gwh": ("ridge", "Ridge (weather+trend+Fourier)"),
    }
    fig, ax = plt.subplots(figsize=(11, 6))
    ax.plot(
        predictions["date"],
        predictions["actual_gwh"],
        lw=2.2,
        color="black",
        label="Actual",
    )
    for column, (model, label) in labels.items():
        wape = float(metrics.loc[metrics["model"] == model, "wape_pct"].iloc[0])
        winner = bool(metrics.loc[metrics["model"] == model, "is_winner"].iloc[0])
        ax.plot(
            predictions["date"],
            predictions[column],
            lw=1.6,
            label=f"{label} — WAPE {wape:.2f}%" + (" (winner)" if winner else ""),
        )
    ax.set_ylabel("PV feed-in (GWh/day)")
    ax.set_xlabel("Holdout date (chronological last 20%)")
    ax.set_title(
        "Holdout: actual vs predicted daily PV feed-in\n"
        "Test block is seasonally narrow; not annual-average skill"
    )
    ax.legend(loc="best", fontsize=10)
    ax.grid(alpha=0.3)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
    return _finish(fig, output_dir / "04_holdout_actual_vs_predicted.png")


def chart_diurnal(output_dir: Path = CHARTS) -> Path:
    """05: mean hourly MW by Berlin hour, by season."""
    profile = _load("hourly_profile.csv")
    fig, ax = plt.subplots(figsize=(11, 6))
    for season in ("winter", "spring", "summer", "autumn"):
        group = profile[profile["season"] == season]
        ax.plot(
            group["hour_berlin"],
            group["mean_mw"] / 1000.0,
            marker="o",
            ms=3,
            lw=2.0,
            label=season.capitalize(),
        )
    ax.set_xlabel("Hour of day (Europe/Berlin, interval start)")
    ax.set_ylabel("Mean PV feed-in (GW)")
    ax.set_xticks(range(0, 24, 2))
    ax.set_title(
        "Diurnal profile of measured PV feed-in by season\n"
        "Summer midday peak vs winter: the daily shape behind the totals"
    )
    ax.legend()
    ax.grid(alpha=0.3)
    return _finish(fig, output_dir / "05_diurnal_profile_by_season.png")


def make_all(output_dir: Path = CHARTS) -> list[Path]:
    """Write exactly the five planned charts."""
    return [
        chart_generation_cf(output_dir),
        chart_monthly_yield(output_dir),
        chart_radiation_scatter(output_dir),
        chart_holdout(output_dir),
        chart_diurnal(output_dir),
    ]


if __name__ == "__main__":
    for written in make_all():
        print(written)
