"""Committed-data schemas, sizes and provenance smoke checks."""

from __future__ import annotations

import importlib

import pandas as pd
from conftest import PROCESSED, ROOT


def read(name: str) -> pd.DataFrame:
    """Read one processed table."""
    return pd.read_csv(PROCESSED / f"{name}.csv")


def test_processed_row_counts() -> None:
    assert len(read("split_summary")) == 3
    assert len(read("cv_summary")) == 4
    assert len(read("alert_budget")) == 6
    assert len(read("priority_list")) == 50
    assert len(read("test_predictions")) == 789
    assert len(read("validation_predictions")) == 789
    assert len(read("calibration_bins")) == 20


def test_priority_list_invariants() -> None:
    priority = read("priority_list")
    assert list(priority["rank"]) == list(range(1, 51))
    assert priority["score"].is_monotonic_decreasing
    assert set(priority["source_row"]) <= set(read("test_predictions")["source_row"])


def test_app_imports_without_side_effects() -> None:
    module = importlib.import_module("src.app")
    assert callable(module.main)


def test_gitignore_does_not_exclude_data() -> None:
    lines = [
        line.strip()
        for line in (ROOT / ".gitignore").read_text().splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    assert not any(
        line in {"data", "data/", "data/*", "data/raw", "data/raw/*"} for line in lines
    )


def test_primary_beats_prevalence_on_test() -> None:
    metrics = read("model_metrics")
    primary = metrics[(metrics["split"] == "test") & (metrics["is_primary"] == 1)]
    assert len(primary) == 1
    assert primary["pr_auc"].iloc[0] > primary["prevalence"].iloc[0]
