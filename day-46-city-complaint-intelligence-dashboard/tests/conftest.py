"""Shared fixtures: small synthetic frames, never the live API."""

from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
PROCESSED = ROOT / "data" / "processed"
RAW = ROOT / "data" / "raw"
FETCH_LOCAL = datetime(2026, 12, 23, 9, 4, 58)


@pytest.fixture(scope="session")
def processed_dir() -> Path:
    return PROCESSED


@pytest.fixture(scope="session")
def raw_dir() -> Path:
    return RAW


@pytest.fixture()
def raw_complaint_counts() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "complaint_type": [
                "HEAT/HOT WATER",
                "Heat/Hot Water",
                " heat/hot water ",
                "Noise",
                "NOISE",
            ],
            "n": [100, 40, 5, 30, 30],
        }
    )
