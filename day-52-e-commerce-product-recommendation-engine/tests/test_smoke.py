"""App imports and data loading run headless (server smoke is tester)."""

from __future__ import annotations

from src import app


def test_app_loads_committed_tables() -> None:
    tables = app.load_tables()
    assert "model_metrics" in tables
    scores = app.headline(tables)
    assert set(scores) == {"popularity", "item_item", "als"}
    assert all(0.0 <= value <= 1.0 for value in scores.values())
