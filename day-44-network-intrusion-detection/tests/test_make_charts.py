"""Chart artefacts exist and are non-trivial."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHARTS = ROOT / "outputs" / "charts"

EXPECTED = [
    "01_class_composition.png",
    "02_pr_roc_curves.png",
    "03_threshold_tradeoff.png",
    "04_category_recall_fpr.png",
    "05_calibration.png",
]


def test_five_charts_exist() -> None:
    for name in EXPECTED:
        path = CHARTS / name
        assert path.exists(), name
        assert path.stat().st_size > 20_000, name
    assert len(list(CHARTS.glob("*.png"))) == 5


def test_chart_functions_render(tmp_path: Path, monkeypatch: object) -> None:
    import pandas as pd

    from src import make_charts

    monkeypatch.setattr(make_charts, "CHARTS", tmp_path)  # type: ignore[attr-defined]
    processed = ROOT / "data" / "processed"
    summary = pd.read_csv(processed / "split_summary.csv")
    validation = pd.read_csv(processed / "validation_predictions.csv")
    metrics = pd.read_csv(processed / "model_metrics.csv")
    sweep = pd.read_csv(processed / "threshold_sweep.csv")
    categories = pd.read_csv(processed / "category_metrics.csv")
    calibration = pd.read_csv(processed / "calibration_bins.csv")
    paths = [
        make_charts.chart_composition(summary),
        make_charts.chart_curves(validation, metrics),
        make_charts.chart_threshold(sweep, 0.379338),
        make_charts.chart_categories(categories),
        make_charts.chart_calibration(calibration),
    ]
    assert all(p.exists() and p.stat().st_size > 10_000 for p in paths)
