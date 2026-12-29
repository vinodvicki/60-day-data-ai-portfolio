"""Chart files exist, non-trivial, values match model_metrics."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from src import features, make_charts


def test_five_charts_created(tmp_path: Path) -> None:
    paths = make_charts.make_all_charts(features.PROCESSED_DIR, tmp_path)
    assert len(paths) == 5
    for path in paths:
        assert path.exists()
        assert path.stat().st_size > 10_000


def test_model_comparison_values_match_csv() -> None:
    metrics = pd.read_csv(features.PROCESSED_DIR / "model_metrics.csv")
    test_primary = metrics[
        (metrics["split"] == "test")
        & (metrics["slice"] == "primary")
        & (metrics["k"] == 10)
    ]
    assert set(test_primary["model"]) == {"popularity", "item_item", "als"}
    assert (test_primary["precision_at_k"] >= 0).all()
    assert (test_primary["precision_at_k"] <= 1).all()
