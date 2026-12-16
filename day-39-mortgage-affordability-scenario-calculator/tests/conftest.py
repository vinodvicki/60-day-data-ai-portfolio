"""Shared fixtures: committed raw extracts + processed CSVs (offline)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

ROOT: Path = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def root() -> Path:
    return ROOT


@pytest.fixture(scope="session")
def processed(root: Path) -> dict[str, pd.DataFrame]:
    return {
        path.stem: pd.read_csv(path)
        for path in sorted((root / "data" / "processed").glob("*.csv"))
    }


@pytest.fixture(scope="session")
def states(root: Path) -> pd.DataFrame:
    return pd.read_csv(root / "data" / "raw" / "state_inputs_2025.csv")


@pytest.fixture(scope="session")
def rates(root: Path) -> pd.DataFrame:
    return pd.read_csv(
        root / "data" / "raw" / "fred_mortgage_rates_weekly.csv",
        dtype={"date": str},
    )
