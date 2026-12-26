"""Shared fixtures: small synthetic records, never the live download."""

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


def make_row(**overrides: Any) -> dict[str, Any]:
    row: dict[str, Any] = {
        "UDI": 1,
        "Product ID": "L10001",
        "Type": "L",
        "Air temperature [K]": 300.0,
        "Process temperature [K]": 310.0,
        "Rotational speed [rpm]": 1500,
        "Torque [Nm]": 40.0,
        "Tool wear [min]": 100,
        "Machine failure": 0,
        "TWF": 0,
        "HDF": 0,
        "PWF": 0,
        "OSF": 0,
        "RNF": 0,
    }
    row.update(overrides)
    return row


def make_frame(n: int = 1000, failure_every: int = 20) -> pd.DataFrame:
    """Deterministic frame with both classes and all three Types."""
    rows = []
    for i in range(1, n + 1):
        product_type = ("L", "M", "H")[i % 3]
        failure = 1 if i % failure_every == 0 else 0
        rows.append(
            make_row(
                UDI=i,
                **{
                    "Product ID": f"{product_type}{10000 + i}",
                    "Type": product_type,
                    "Air temperature [K]": 295.0 + (i % 10),
                    "Process temperature [K]": 305.0 + (i % 10) + (i % 5),
                    "Rotational speed [rpm]": 1200 + (i % 50) * 20,
                    "Torque [Nm]": 20.0 + (i % 40),
                    "Tool wear [min]": i % 250,
                    "Machine failure": failure,
                    "HDF": failure,
                },
            )
        )
    return pd.DataFrame(rows)


@pytest.fixture()
def frame() -> pd.DataFrame:
    return make_frame()
