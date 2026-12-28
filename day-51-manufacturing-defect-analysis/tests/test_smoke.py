"""App imports and data-loading helpers run headless."""

from __future__ import annotations

from src.app import abstention_curve, load


def test_load_tables() -> None:
    summary = load("class_summary")
    assert len(summary) == 7
    assert int(summary["count"].sum()) == 1941


def test_abstention_curve_shape() -> None:
    curve = abstention_curve(load("validation_predictions"))
    assert curve["coverage"].iloc[0] == 1.0
    assert curve["routed_to_review"].iloc[0] == 0
    assert curve["accuracy_on_kept"].between(0, 1).all()
    assert curve["routed_to_review"].is_monotonic_increasing
