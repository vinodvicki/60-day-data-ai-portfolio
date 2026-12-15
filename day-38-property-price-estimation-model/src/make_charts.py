"""Five charts from the processed CSVs (offline, plan §6)."""

from __future__ import annotations

import sys
import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

try:
    from src.features import BAND_LABELS, PRICE_BANDS
except ImportError:  # pragma: no cover - direct script execution
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from src.features import BAND_LABELS, PRICE_BANDS

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
CHARTS = ROOT / "outputs" / "charts"
SOURCE_NOTE = (
    "Source: Ames Housing data, Ames (Iowa) Assessor's Office, via De Cock "
    "(2011), JSE 19(3) — Ames sales 2006–2010, nominal $"
)
CAVEAT = "Historical 2006–2010 Ames sample — not a valuation or appraisal."
BAND_COLORS = ["#7fb3d5", "#2e86c1", "#1a5276", "#b7950b", "#922b21"]
MODEL_LABELS = {
    "median_baseline": "Median baseline",
    "sqft_baseline": "$/sq-ft baseline",
    "ridge": "Ridge (log)",
    "random_forest": "RandomForest (log)",
    "hist_gradient_boosting": "HistGB (log)",
    "hgb_raw": "HistGB (raw $)",
}


def _esc(text: str) -> str:
    """Escape $ so matplotlib does not parse mathtext."""
    return text.replace("$", r"\$")


def _finish(fig: plt.Figure, path: Path, caption: str) -> Path:
    fig.text(
        0.01,
        0.01,
        _esc(SOURCE_NOTE + "\n" + "\n".join(textwrap.wrap(caption, 118))),
        fontsize=7.5,
        color="#444444",
    )
    fig.tight_layout(rect=(0, 0.07, 1, 0.96))
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def _winner(comparison: pd.DataFrame) -> str:
    return str(
        comparison[comparison["is_winner"].astype(str) == "True"].iloc[0]["model"]
    )


def chart01_distribution(oof: pd.DataFrame, out: Path) -> Path:
    fig, ax = plt.subplots(figsize=(10, 5.5))
    prices = oof["actual_price_usd"] / 1000.0
    counts = oof["price_band"].value_counts()
    ax.hist(prices, bins=60, color="#1a5276", alpha=0.85)
    top = ax.get_ylim()[1]
    for i, ((label, low, high), color) in enumerate(zip(PRICE_BANDS, BAND_COLORS)):
        ax.axvspan(
            low / 1000.0,
            (high if high is not None else 650_000.0) / 1000.0,
            color=color,
            alpha=0.13,
        )
        mid = (low + (high if high is not None else 460_000.0)) / 2000.0
        ax.text(
            mid,
            top * (0.97 if i % 2 == 0 else 0.84),
            _esc(f"{label}\nn={int(counts[label]):,}"),
            ha="center",
            va="top",
            fontsize=8,
            bbox={"facecolor": "white", "alpha": 0.75, "edgecolor": "none", "pad": 1.5},
        )
    median = float(oof["actual_price_usd"].median())
    ax.axvline(median / 1000.0, color="#922b21", linestyle="--", linewidth=1.5)
    ax.text(
        median / 1000.0 + 8,
        ax.get_ylim()[1] * 0.72,
        _esc(f"primary median ${median:,.0f}"),
        color="#922b21",
        fontsize=9,
    )
    ax.set_xlabel(_esc("Actual sale price ($000, nominal 2006–2010)"))
    ax.set_ylabel("Homes")
    ax.set_title(
        "Sale-price distribution and the five fixed price bands (n=2,925)",
        fontsize=12,
    )
    ax.set_xlim(0, 650)
    return _finish(fig, out, CAVEAT)


def chart02_actual_vs_predicted(
    oof: pd.DataFrame, comparison: pd.DataFrame, out: Path
) -> Path:
    winner = _winner(comparison)
    row = comparison[comparison["model"] == winner].iloc[0]
    fig, ax = plt.subplots(figsize=(8.5, 7))
    for label, color in zip(BAND_LABELS, BAND_COLORS):
        sub = oof[oof["price_band"] == label]
        ax.scatter(
            sub["actual_price_usd"] / 1000.0,
            sub["pred_winner_usd"] / 1000.0,
            s=9,
            alpha=0.55,
            color=color,
            label=_esc(f"{label} (n={len(sub):,})"),
        )
    limit = 620.0
    ax.plot([0, limit], [0, limit], color="black", linewidth=1.2, label="perfect")
    ax.plot([0, limit], [0, limit * 1.2], color="grey", linestyle=":", label="+20%")
    ax.plot([0, limit], [0, limit * 0.8], color="grey", linestyle=":", label="-20%")
    ax.set_xlim(0, limit)
    ax.set_ylim(0, limit)
    ax.set_xlabel(_esc("Actual sale price ($000)"))
    ax.set_ylabel(_esc("Out-of-fold predicted price ($000)"))
    ax.set_title(
        _esc(
            f"Actual vs predicted, 5-fold OOF — {MODEL_LABELS[winner]}\n"
            f"MAE ${row['mae_usd']:,.0f} · MAPE {row['mape_pct']:.1f}% · "
            f"{row['within_20_pct']:.1f}% within ±20%"
        ),
        fontsize=12,
    )
    ax.legend(fontsize=8.5, loc="upper left")
    return _finish(fig, out, CAVEAT)


def chart03_error_by_band(
    bands: pd.DataFrame, comparison: pd.DataFrame, out: Path
) -> Path:
    winner = _winner(comparison)
    models = [winner, "median_baseline", "sqft_baseline"]
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.5), sharex=True)
    x = np.arange(len(BAND_LABELS))
    width = 0.26
    winner_rows = bands[bands["model"] == winner].set_index("price_band")
    for i, model_name in enumerate(models):
        sub = bands[bands["model"] == model_name].set_index("price_band")
        offset = (i - 1) * width
        axes[0].bar(
            x + offset,
            [sub.loc[b, "mae_usd"] / 1000.0 for b in BAND_LABELS],
            width,
            label=_esc(MODEL_LABELS[model_name]),
        )
        axes[1].bar(
            x + offset,
            [sub.loc[b, "median_ape_pct"] for b in BAND_LABELS],
            width,
            label=_esc(MODEL_LABELS[model_name]),
        )
    # Bias direction markers for the winner on the % panel.
    for i, band in enumerate(BAND_LABELS):
        bias = float(winner_rows.loc[band, "bias_usd"])
        axes[1].annotate(
            _esc(f"bias ${bias / 1000:+.1f}k"),
            (i, float(winner_rows.loc[band, "median_ape_pct"]) + 1.2),
            ha="center",
            fontsize=8,
            rotation=0,
            bbox={"facecolor": "white", "alpha": 0.85, "edgecolor": "none", "pad": 1.2},
        )
    labels = [_esc(f"{b}\nn={int(winner_rows.loc[b, 'n']):,}") for b in BAND_LABELS]
    for ax in axes:
        ax.set_xticks(x)
        ax.set_xticklabels(labels, fontsize=9)
        ax.set_xlabel("Price band by actual sale price")
        ax.legend(fontsize=9)
    axes[0].set_ylabel(_esc("MAE ($000)"))
    axes[0].set_title("Dollar error (MAE) by band")
    axes[1].set_ylabel("Median absolute % error")
    axes[1].set_title("Percent error (median APE) + winner bias by band")
    fig.suptitle("Headline: error by price band — winner vs baselines", fontsize=13)
    return _finish(
        fig,
        out,
        "Banding by actual price mechanically over-predicts the bottom band "
        "and under-predicts the top (regression to the mean). " + CAVEAT,
    )


def chart04_residuals(oof: pd.DataFrame, out: Path) -> Path:
    fig, ax = plt.subplots(figsize=(10, 5.5))
    residual_pct = (
        (oof["pred_winner_usd"] - oof["actual_price_usd"])
        / oof["actual_price_usd"]
        * 100.0
    )
    for i, ((label, low, high), color) in enumerate(zip(PRICE_BANDS, BAND_COLORS)):
        ax.axvspan(
            low / 1000.0,
            (high if high is not None else 650_000.0) / 1000.0,
            color=color,
            alpha=0.10,
        )
        ax.text(
            (low + (high if high is not None else 460_000.0)) / 2000.0,
            98 if i % 2 == 0 else 84,
            _esc(label),
            ha="center",
            fontsize=8.5,
        )
    ax.scatter(
        oof["actual_price_usd"] / 1000.0, residual_pct, s=8, alpha=0.45, color="#1a5276"
    )
    ordered = oof.assign(residual_pct=residual_pct).sort_values("actual_price_usd")
    rolling = ordered["residual_pct"].rolling(201, center=True, min_periods=50).median()
    ax.plot(
        ordered["actual_price_usd"] / 1000.0,
        rolling,
        color="#922b21",
        linewidth=2,
        label="rolling median (201 homes)",
    )
    ax.axhline(0, color="black", linewidth=1)
    ax.set_ylim(-100, 110)
    ax.set_xlim(0, 650)
    ax.set_xlabel(_esc("Actual sale price ($000)"))
    ax.set_ylabel("OOF residual %  (predicted − actual) / actual")
    ax.set_title("Winner residuals vs actual price (n=2,925)", fontsize=12)
    ax.legend(fontsize=9)
    clipped = residual_pct[residual_pct > 110.0]
    return _finish(
        fig,
        out,
        f"Y-axis clipped at +110%: {len(clipped)} of {len(oof):,} residuals "
        f"above it (max +{clipped.max():.0f}%) are drawn at the top border. "
        "Regression to the mean: banding by actual price mechanically "
        "over-predicts cheap homes and under-predicts expensive ones. " + CAVEAT,
    )


def chart05_importance(importance: pd.DataFrame, out: Path) -> Path:
    top = importance.head(15).iloc[::-1]
    fig, ax = plt.subplots(figsize=(10, 6.5))
    ax.barh(
        top["feature"],
        top["mae_increase_mean_usd"] / 1000.0,
        xerr=top["mae_increase_sd_usd"] / 1000.0,
        color="#2e86c1",
        error_kw={"capsize": 3},
    )
    ax.set_xlabel(_esc("MAE increase when permuted ($000, mean ± sd over 5 repeats)"))
    ax.set_ylabel("Feature")
    ax.set_title(
        "Permutation importance, top 15 (held-out 20% split, winner model)",
        fontsize=12,
    )
    return _finish(
        fig,
        out,
        "Split-based model reliance, not causal; correlated features share "
        "importance. " + CAVEAT,
    )


def make_all(processed_dir: Path = PROCESSED, charts_dir: Path = CHARTS) -> list[Path]:
    oof = pd.read_csv(processed_dir / "oof_predictions.csv")
    comparison = pd.read_csv(processed_dir / "model_comparison.csv")
    bands = pd.read_csv(processed_dir / "error_by_band.csv")
    importance = pd.read_csv(processed_dir / "permutation_importance.csv")
    return [
        chart01_distribution(oof, charts_dir / "01_price_distribution_bands.png"),
        chart02_actual_vs_predicted(
            oof, comparison, charts_dir / "02_actual_vs_predicted_oof.png"
        ),
        chart03_error_by_band(
            bands, comparison, charts_dir / "03_error_by_price_band.png"
        ),
        chart04_residuals(oof, charts_dir / "04_residuals_vs_actual_price.png"),
        chart05_importance(importance, charts_dir / "05_permutation_importance.png"),
    ]


def main() -> int:
    for path in make_all():
        print(path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
