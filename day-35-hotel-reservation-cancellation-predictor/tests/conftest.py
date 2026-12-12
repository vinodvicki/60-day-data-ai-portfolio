"""Shared fixtures: slim frame + featured frame (offline, committed data)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from src import data_pipeline, features

ROOT: Path = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def slim() -> pd.DataFrame:
    """Committed slim extract re-read from disk."""
    return data_pipeline.read_slim(ROOT / "data" / "raw")


@pytest.fixture(scope="session")
def featured(slim: pd.DataFrame) -> pd.DataFrame:
    """Slim frame with derived modelling features."""
    return features.add_features(slim)


@pytest.fixture(scope="session")
def processed() -> dict[str, pd.DataFrame]:
    """All committed processed CSVs by filename."""
    folder = ROOT / "data" / "processed"
    return {path.name: pd.read_csv(path) for path in sorted(folder.glob("*.csv"))}
