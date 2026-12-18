"""Shared fixtures: committed processed CSVs, loaded once."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:  # allow pytest from repo root
    sys.path.insert(0, str(ROOT))
PROCESSED = ROOT / "data" / "processed"


@pytest.fixture(scope="session")
def daily() -> pd.DataFrame:
    return pd.read_csv(PROCESSED / "daily_solar.csv", parse_dates=["date"])


@pytest.fixture(scope="session")
def city_yield() -> pd.DataFrame:
    return pd.read_csv(PROCESSED / "city_daily_yield.csv", parse_dates=["date"])


@pytest.fixture(scope="session")
def metrics() -> pd.DataFrame:
    return pd.read_csv(PROCESSED / "holdout_metrics.csv")


@pytest.fixture(scope="session")
def correlations() -> pd.DataFrame:
    return pd.read_csv(PROCESSED / "correlations.csv")
