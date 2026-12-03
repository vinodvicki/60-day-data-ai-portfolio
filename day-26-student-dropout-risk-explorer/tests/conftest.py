"""Pytest bootstrap for Day 26: make `src` importable from any cwd.

The orchestrator's `validate` re-runs pytest from the repo root, so the
day folder is not on sys.path there and `from src import ...` fails at
collection. Insert the day folder here, the way Days 15/17/18/19/20/21/
22/23/24/25 do, so the tests pass from any working directory.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
import pandas as pd
import pytest

from src.data_pipeline import SOURCE_COLUMNS


@pytest.fixture
def tiny_students() -> pd.DataFrame:
    """Small seeded synthetic fixture (test-only, clearly labelled).

    120 rows with the same 37 source columns plus the 4 derived
    columns, built from a seeded generator so the stats/classify/
    fairness paths have something to separate. Never written to data/.
    """
    rng = np.random.default_rng(42)
    n = 120
    frame = pd.DataFrame(
        {
            "Marital Status": rng.choice([1, 2, 3, 4, 5, 6], n),
            "Application mode": rng.integers(1, 18, n),
            "Application order": rng.integers(1, 10, n),
            "Course": rng.choice([9500, 9147, 171, 9991], n),
            "Daytime/evening attendance": rng.choice([1, 0], n, p=[0.9, 0.1]),
            "Previous qualification": rng.integers(1, 5, n),
            "Previous qualification (grade)": rng.integers(95, 200, n),
            "Nacionality": rng.choice([1, 41, 6], n, p=[0.9, 0.05, 0.05]),
            "Mother's qualification": rng.integers(1, 35, n),
            "Father's qualification": rng.integers(1, 35, n),
            "Mother's occupation": rng.integers(0, 10, n),
            "Father's occupation": rng.integers(0, 10, n),
            "Admission grade": np.round(rng.uniform(95, 190, n), 1),
            "Displaced": rng.choice([1, 0], n),
            "Educational special needs": rng.choice([1, 0], n, p=[0.05, 0.95]),
            "Debtor": rng.choice([1, 0], n, p=[0.1, 0.9]),
            "Tuition fees up to date": rng.choice([1, 0], n, p=[0.9, 0.1]),
            "Gender": rng.choice([0, 1], n),
            "Scholarship holder": rng.choice([1, 0], n, p=[0.25, 0.75]),
            "Age at enrollment": rng.integers(17, 40, n),
            "International": rng.choice([1, 0], n, p=[0.03, 0.97]),
            "Curricular units 1st sem (credited)": rng.integers(0, 7, n),
            "Curricular units 1st sem (enrolled)": rng.integers(0, 7, n),
            "Curricular units 1st sem (evaluations)": rng.integers(0, 7, n),
            "Curricular units 1st sem (approved)": rng.integers(0, 7, n),
            "Curricular units 1st sem (grade)": np.round(rng.uniform(0, 19, n), 3),
            "Curricular units 1st sem (without evaluations)": rng.integers(0, 3, n),
            "Curricular units 2nd sem (credited)": rng.integers(0, 7, n),
            "Curricular units 2nd sem (enrolled)": rng.integers(0, 7, n),
            "Curricular units 2nd sem (evaluations)": rng.integers(0, 7, n),
            "Curricular units 2nd sem (approved)": rng.integers(0, 7, n),
            "Curricular units 2nd sem (grade)": np.round(rng.uniform(0, 19, n), 3),
            "Curricular units 2nd sem (without evaluations)": rng.integers(0, 3, n),
            "Unemployment rate": rng.choice([10.8, 11.1, 12.7], n),
            "Inflation rate": rng.choice([0.3, 1.4, 2.3], n),
            "GDP": rng.choice([0.8, 1.7, 2.1], n),
            "Target": rng.choice(
                ["Graduate", "Dropout", "Enrolled"], n, p=[0.5, 0.32, 0.18]
            ),
        }
    )
    assert list(frame.columns) == SOURCE_COLUMNS
    from src import stats

    frame["dropout"] = (frame["Target"] == "Dropout").astype(int)
    frame["age_band"] = frame["Age at enrollment"].astype(int).map(stats.age_band)
    frame["marital_pooled"] = (
        frame["Marital Status"].astype(int).map(stats.marital_pooled)
    )
    frame["nationality_pooled"] = (
        frame["Nacionality"].astype(int).map(stats.nationality_pooled)
    )
    return frame
