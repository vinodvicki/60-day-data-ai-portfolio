"""Chart tests — the 5 charts exist, are real PNGs, and handle edge cases."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from src import make_charts as mc

CHART_FILES = [
    "01_decision_chart.png",
    "02_anomaly_vs_sales.png",
    "03_lag_correlations.png",
    "04_time_series.png",
    "05_subsector_contrast.png",
]

PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def test_make_all_charts_produces_exactly_five_pngs(
    fixture_processed: Path, tmp_path: Path
) -> None:
    charts_dir = tmp_path / "charts"
    made = mc.make_all_charts(fixture_processed, charts_dir)
    assert [path.name for path in made] == CHART_FILES
    assert sorted(p.name for p in charts_dir.glob("*.png")) == CHART_FILES
    for path in made:
        data = path.read_bytes()
        assert data[:8] == PNG_MAGIC
        assert path.stat().st_size > 10_000


def test_decision_chart_renders_null_result_wording(
    fixture_processed: Path, tmp_path: Path
) -> None:
    summary = pd.read_csv(fixture_processed / "association_summary.csv")
    decisions = summary[summary["kind"] == "decision"]
    assert len(decisions) == 2
    assert all(
        "no weather signal strong enough to plan on" in str(v)
        for v in decisions["verdict"]
    )
    out = mc.chart_decision_chart(summary, tmp_path / "decision.png")
    assert out.read_bytes()[:8] == PNG_MAGIC
    assert out.stat().st_size > 10_000


def test_charts_handle_empty_input_without_crashing(
    tmp_path: Path,
) -> None:
    empty_pair = pd.DataFrame(
        columns=[
            "year_month",
            "tmax",
            "pcpn",
            "tmax_anomaly",
            "pcpn_anomaly",
            "tmax_yoy",
            "pcpn_yoy",
            "sales",
            "pandemic",
        ]
    )
    out = mc.chart_anomaly_vs_sales(empty_pair, empty_pair, tmp_path / "scatter.png")
    assert out.read_bytes()[:8] == PNG_MAGIC
    out = mc.chart_time_series(empty_pair, empty_pair, tmp_path / "series.png")
    assert out.read_bytes()[:8] == PNG_MAGIC


def test_decision_chart_skips_nan_flag_diffs(
    fixture_processed: Path, tmp_path: Path
) -> None:
    """Regression: synthetic mode emits flag rows with NaN diffs for the
    absent national pair; the decision chart must render 'no data' for
    that panel instead of raising on NaN axis limits."""
    import numpy as np

    summary = pd.read_csv(fixture_processed / "association_summary.csv")
    national_flags = (summary["pair"] == "national") & (summary["kind"] == "flag")
    for col in ("diff", "diff_ci_low", "diff_ci_high"):
        summary.loc[national_flags, col] = np.nan
    out = mc.chart_decision_chart(summary, tmp_path / "decision_nan.png")
    assert out.read_bytes()[:8] == PNG_MAGIC
    assert out.stat().st_size > 10_000


def test_lag_and_subsector_charts_handle_low_n(
    fixture_processed: Path, tmp_path: Path
) -> None:
    summary = pd.read_csv(fixture_processed / "association_summary.csv")
    subsector = pd.read_csv(fixture_processed / "subsector_correlations.csv")
    out = mc.chart_lag_correlations(summary, tmp_path / "lag.png")
    assert out.read_bytes()[:8] == PNG_MAGIC
    out = mc.chart_subsector_contrast(subsector, tmp_path / "sub.png")
    assert out.read_bytes()[:8] == PNG_MAGIC
