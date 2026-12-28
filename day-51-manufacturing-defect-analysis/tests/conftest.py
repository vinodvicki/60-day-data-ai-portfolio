"""Shared fixtures: tiny synthetic frames with known labels.

Unit logic never depends on the real data; the committed processed
CSVs are used only by the chart/smoke/offline tests.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.features import FEATURES, INDICATORS


@pytest.fixture()
def synthetic() -> tuple[pd.DataFrame, pd.Series]:
    """210 rows, 30 per fault type, class-shifted feature means."""
    rng = np.random.default_rng(42)
    frames: list[pd.DataFrame] = []
    labels: list[str] = []
    for k, fault in enumerate(INDICATORS):
        block = pd.DataFrame(
            rng.normal(loc=float(k), scale=1.0, size=(30, len(FEATURES))),
            columns=FEATURES,
        )
        block["TypeOfSteel_A300"] = rng.integers(0, 2, size=30)
        block["TypeOfSteel_A400"] = 1 - block["TypeOfSteel_A300"]
        for indicator in INDICATORS:
            block[indicator] = int(indicator == fault)
        frames.append(block)
        labels.extend([fault] * 30)
    df = pd.concat(frames, ignore_index=True)
    return df, pd.Series(labels, name="fault_type")
