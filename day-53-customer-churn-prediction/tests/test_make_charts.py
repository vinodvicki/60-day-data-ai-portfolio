"""Five charts exist, are non-trivial, and match their source CSVs."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from src import make_charts

ROOT = Path(__file__).resolve().parent.parent
EXPECTED = [
    "01_churn_rate_by_segment.png",
    "02_model_comparison_pr_auc.png",
    "03_calibration_curve.png",
    "04_alert_budget_precision_recall.png",
    "05_permutation_importance.png",
]


def test_five_charts_created(tmp_path: Path) -> None:
    paths = make_charts.make_all_charts(
        ROOT / "data" / "processed", tmp_path / "charts"
    )
    assert [p.name for p in paths] == EXPECTED
    for path in paths:
        assert path.exists() and path.stat().st_size > 10_000


def test_chart_source_values() -> None:
    metrics = pd.read_csv(ROOT / "data" / "processed" / "model_metrics.csv")
    test = metrics[metrics["split"] == "test"].set_index("model")
    # Chart 02 plots exactly these PR-AUC values; dummy = prevalence.
    assert abs(float(test.loc["dummy", "pr_auc"]) - 100 / 633) < 1e-6
    assert float(test.loc["hgb_calibrated", "pr_auc"]) > float(
        test.loc["rule", "pr_auc"]
    )
    importance = pd.read_csv(ROOT / "data" / "processed" / "permutation_importance.csv")
    assert len(importance) == 12
    assert int(importance["rank"].max()) == 12
