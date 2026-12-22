"""Dashboard helper + AppTest smoke (server smoke is the tester gate)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
PROCESSED = ROOT / "data" / "processed"


def test_dashboard_helpers() -> None:
    from src.app import filter_alerts, threshold_metrics, winner_name

    # Real Streamlit capture (tester gate), not a skeleton/placeholder.
    assert (ROOT / "screenshots" / "dashboard.png").stat().st_size > 20_000

    metrics = pd.read_csv(PROCESSED / "model_metrics.csv")
    assert winner_name(metrics) == "histgb"
    validation = pd.read_csv(PROCESSED / "validation_predictions.csv.gz")
    val_b = validation[pd.to_datetime(validation["timestamp"]) >= "2025-12-08"]
    threshold = float(
        metrics[(metrics.model == "histgb") & (metrics.split == "test")][
            "threshold"
        ].iloc[0]
    )
    explored = threshold_metrics(val_b, threshold)
    assert explored["fpr"] <= 0.01
    assert explored["recall"] > 0.90
    test_predictions = pd.read_csv(PROCESSED / "test_predictions.csv.gz")
    alerts = filter_alerts(test_predictions, "unusual_hour", "all")
    assert len(alerts) == 61
    coded = filter_alerts(test_predictions, "all", "FAILURE_BURST")
    assert len(coded) == 119 + 11


def test_dashboard_app_renders() -> None:
    from streamlit.testing.v1 import AppTest

    app = AppTest.from_file(str(ROOT / "src" / "app.py"), default_timeout=120)
    app.run()
    assert not app.exception
    assert any("Synthetic" in warning.value for warning in app.warning)
