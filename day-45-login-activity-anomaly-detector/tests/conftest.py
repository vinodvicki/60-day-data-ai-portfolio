"""Shared fixtures: committed CSVs only, no network."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
PROCESSED = ROOT / "data" / "processed"
RAW = ROOT / "data" / "raw"


@pytest.fixture(scope="session")
def metrics() -> pd.DataFrame:
    return pd.read_csv(PROCESSED / "model_metrics.csv")


@pytest.fixture(scope="session")
def test_predictions() -> pd.DataFrame:
    return pd.read_csv(PROCESSED / "test_predictions.csv.gz")


@pytest.fixture(scope="session")
def validation_predictions() -> pd.DataFrame:
    return pd.read_csv(PROCESSED / "validation_predictions.csv.gz")


@pytest.fixture(scope="session")
def split_summary() -> pd.DataFrame:
    return pd.read_csv(PROCESSED / "split_summary.csv")
