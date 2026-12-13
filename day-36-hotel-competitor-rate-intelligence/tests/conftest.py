"""Shared fixtures: committed slim extract + processed CSVs (offline)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from src import data_pipeline, rate_metrics

ROOT: Path = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def root() -> Path:
    return ROOT


@pytest.fixture(scope="session")
def slim(root: Path) -> pd.DataFrame:
    return data_pipeline.read_slim(root)


@pytest.fixture(scope="session")
def bookings(slim: pd.DataFrame) -> pd.DataFrame:
    return rate_metrics.add_derived(slim)


@pytest.fixture(scope="session")
def processed(root: Path) -> dict[str, pd.DataFrame]:
    return {
        path.stem: pd.read_csv(path)
        for path in sorted((root / "data" / "processed").glob("*.csv"))
    }
