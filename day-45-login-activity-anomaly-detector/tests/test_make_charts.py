"""Chart functions render legible PNGs from processed CSVs."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
PROCESSED = ROOT / "data" / "processed"
CHART_NAMES = [
    "01_event_composition.png",
    "02_pr_curves.png",
    "03_threshold_tradeoff.png",
    "04_type_recall_archetype_fpr.png",
    "05_calibration.png",
]


def test_committed_charts_exist() -> None:
    charts = sorted((ROOT / "outputs" / "charts").glob("*.png"))
    assert [p.name for p in charts] == CHART_NAMES
    assert all(p.stat().st_size > 20_000 for p in charts)


def test_chart_functions_render(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from src import make_charts

    monkeypatch.setattr(make_charts, "CHARTS", tmp_path)
    summary = pd.read_csv(PROCESSED / "split_summary.csv")
    validation = pd.read_csv(PROCESSED / "validation_predictions.csv.gz")
    metrics = pd.read_csv(PROCESSED / "model_metrics.csv")
    sweep = pd.read_csv(PROCESSED / "threshold_sweep.csv")
    types = pd.read_csv(PROCESSED / "type_metrics.csv")
    slices = pd.read_csv(PROCESSED / "slice_metrics.csv")
    calibration = pd.read_csv(PROCESSED / "calibration_bins.csv")
    assert make_charts.winner_name(metrics) == "histgb"
    paths = [
        make_charts.chart_composition(summary),
        make_charts.chart_pr_curves(validation, metrics),
        make_charts.chart_threshold(validation, sweep, 0.040582),
        make_charts.chart_type_recall(types, slices),
        make_charts.chart_calibration(calibration),
    ]
    assert [p.name for p in paths] == CHART_NAMES
    for path in paths:
        assert path.stat().st_size > 20_000
        assert path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
