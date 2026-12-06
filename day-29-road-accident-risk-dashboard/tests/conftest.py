"""Day 29 test bootstrap: sys.path + small seeded synthetic fixtures.

Adds the day folder to ``sys.path`` so ``src.*`` imports resolve (Day 17
fix). Fixtures are test-only, clearly labelled synthetic, and never
written to ``data/``.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

FETCH_COLUMNS = [
    "crash_date",
    "crash_time",
    "borough",
    "zip_code",
    "latitude",
    "longitude",
    "on_street_name",
    "cross_street_name",
    "contributing_factor_vehicle_1",
    "contributing_factor_vehicle_2",
    "vehicle_type_code1",
    "vehicle_type_code2",
    "number_of_persons_injured",
    "number_of_persons_killed",
    "number_of_pedestrians_injured",
    "number_of_pedestrians_killed",
    "number_of_cyclist_injured",
    "number_of_cyclist_killed",
    "number_of_motorist_injured",
    "number_of_motorist_killed",
    "collision_id",
]


@pytest.fixture()
def toy_crashes() -> pd.DataFrame:
    """Tiny labelled-synthetic crash frame (test-only, 12 rows)."""
    rng = np.random.default_rng(7)
    rows = []
    for i in range(12):
        rows.append(
            {
                "crash_date": "2026-01-05T00:00:00.000",
                "crash_time": f"{8 + i % 10:02d}:15",
                "borough": "MANHATTAN" if i % 2 == 0 else "BROOKLYN",
                "zip_code": "10001",
                "latitude": 40.75 + rng.uniform(-0.01, 0.01),
                "longitude": -73.98 + rng.uniform(-0.01, 0.01),
                "on_street_name": "Broadway" if i < 6 else "5th Ave",
                "cross_street_name": "W 42 St",
                "contributing_factor_vehicle_1": "Driver Inattention/Distraction",
                "contributing_factor_vehicle_2": "Unspecified",
                "vehicle_type_code1": "4 dr sedan",
                "vehicle_type_code2": "Taxi",
                "number_of_persons_injured": 1 if i % 4 == 0 else 0,
                "number_of_persons_killed": 0,
                "number_of_pedestrians_injured": 1 if i % 4 == 0 else 0,
                "number_of_pedestrians_killed": 0,
                "number_of_cyclist_injured": 0,
                "number_of_cyclist_killed": 0,
                "number_of_motorist_injured": 0,
                "number_of_motorist_killed": 0,
                "collision_id": f"toy-{i}",
            }
        )
    return pd.DataFrame(rows, columns=FETCH_COLUMNS)


@pytest.fixture()
def toy_cell_counts() -> pd.DataFrame:
    """Toy per-cell counts: one big cell, many small ones (test-only)."""
    counts = [100, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5]
    return pd.DataFrame(
        {
            "cell_lat": [40.755 + 0.01 * i for i in range(len(counts))],
            "cell_lon": [-73.985 for _ in counts],
            "crashes": counts,
        }
    )


@pytest.fixture()
def toy_boundaries() -> list[dict]:
    """Five toy borough squares (test-only synthetic geometry)."""
    names = ["Manhattan", "Bronx", "Brooklyn", "Queens", "Staten Island"]
    boundaries = []
    for code, name in enumerate(names, start=1):
        x0 = -74.0 + 0.02 * code
        square = [
            [x0, 40.70],
            [x0 + 0.01, 40.70],
            [x0 + 0.01, 40.71],
            [x0, 40.71],
            [x0, 40.70],
        ]
        boundaries.append(
            {
                "borocode": code,
                "boroname": name,
                "the_geom": {"type": "MultiPolygon", "coordinates": [[square]]},
            }
        )
    return boundaries
