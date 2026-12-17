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
    frame = pd.read_csv(PROCESSED / "daily_load.csv", parse_dates=["date"])
    return frame


@pytest.fixture(scope="session")
def metrics() -> pd.DataFrame:
    return pd.read_csv(PROCESSED / "backtest_metrics.csv")


@pytest.fixture(scope="session")
def forecast() -> pd.DataFrame:
    return pd.read_csv(PROCESSED / "forecast_28d.csv", parse_dates=["date"])
