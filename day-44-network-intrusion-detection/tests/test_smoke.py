"""Dashboard helper smoke tests (no server needed here)."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def test_dashboard_helpers() -> None:
    from src.app import threshold_metrics, winner_name

    metrics = pd.read_csv(ROOT / "data" / "processed" / "model_metrics.csv")
    assert winner_name(metrics) == "histgb"
    validation = pd.read_csv(ROOT / "data" / "processed" / "validation_predictions.csv")
    explored = threshold_metrics(validation, 0.379338)
    assert explored["fpr"] <= 0.01
    assert explored["recall"] > 0.99


def test_dashboard_assets_exist() -> None:
    assert (ROOT / "screenshots" / "dashboard.png").stat().st_size > 20_000
    assert (ROOT / "data" / "processed" / "category_metrics.csv").exists()
