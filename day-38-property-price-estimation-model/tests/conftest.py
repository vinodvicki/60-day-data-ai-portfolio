"""Shared fixtures: committed slim extract + processed CSVs (offline)."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from src import features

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
def raw_slim(root: Path) -> pd.DataFrame:
    return features.load_slim(root / "data" / "raw" / "ames_housing_slim.txt")


@pytest.fixture(scope="session")
def cleaned(raw_slim: pd.DataFrame) -> pd.DataFrame:
    frame, _ = features.clean_frame(raw_slim)
    return frame


@pytest.fixture(scope="session")
def primary(cleaned: pd.DataFrame) -> pd.DataFrame:
    return cleaned[cleaned["gr_liv_area"] <= features.OUTLIER_GR_LIV_AREA].reset_index(
        drop=True
    )
