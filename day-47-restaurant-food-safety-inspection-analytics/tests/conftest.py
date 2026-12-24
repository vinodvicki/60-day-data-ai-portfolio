"""Shared fixtures: small synthetic frames, never the live API."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
PROCESSED = ROOT / "data" / "processed"
RAW = ROOT / "data" / "raw"

SAMPLE_COLUMNS = [
    "camis",
    "boro",
    "zipcode",
    "cuisine_description",
    "inspection_date",
    "inspection_type",
    "action_category",
    "violation_code",
    "critical_flag",
    "score",
    "grade",
    "grade_date",
    "source_row",
]


def make_sample(rows: list[dict[str, Any]]) -> pd.DataFrame:
    """Citation-row sample frame from partial row dicts (synthetic)."""
    defaults: dict[str, Any] = {
        "camis": "50000010",
        "boro": "Queens",
        "zipcode": "11101",
        "cuisine_description": "American",
        "inspection_date": "2025-06-15",
        "inspection_type": "Cycle Inspection / Initial Inspection",
        "action_category": "violations_cited",
        "violation_code": "06C",
        "critical_flag": "Critical",
        "score": 20.0,
        "grade": None,
        "grade_date": None,
    }
    records = []
    for idx, row in enumerate(rows):
        record = {**defaults, **row}
        record["source_row"] = idx
        records.append(record)
    return pd.DataFrame(records, columns=SAMPLE_COLUMNS)


@pytest.fixture(scope="session")
def processed_dir() -> Path:
    return PROCESSED


@pytest.fixture(scope="session")
def raw_dir() -> Path:
    return RAW


@pytest.fixture()
def sample_factory() -> Any:
    return make_sample
