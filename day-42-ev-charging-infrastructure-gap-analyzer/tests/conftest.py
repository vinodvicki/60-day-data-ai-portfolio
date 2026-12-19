"""Shared fixtures: committed CSVs and toy geometries (in-memory only)."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:  # allow pytest from repo root
    sys.path.insert(0, str(ROOT))
PROCESSED = ROOT / "data" / "processed"
RAW = ROOT / "data" / "raw"


@pytest.fixture(scope="session")
def coverage() -> pd.DataFrame:
    return pd.read_csv(PROCESSED / "county_coverage.csv")


@pytest.fixture(scope="session")
def ranking() -> pd.DataFrame:
    return pd.read_csv(PROCESSED / "county_priority_ranking.csv")


@pytest.fixture(scope="session")
def metrics() -> pd.DataFrame:
    return pd.read_csv(PROCESSED / "holdout_metrics.csv")


@pytest.fixture(scope="session")
def state_monthly() -> pd.DataFrame:
    return pd.read_csv(PROCESSED / "state_ev_monthly.csv")
