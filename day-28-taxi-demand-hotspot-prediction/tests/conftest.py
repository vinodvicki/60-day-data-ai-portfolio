"""Day 28 test bootstrap: sys.path + small seeded synthetic fixtures.

Adds the day folder to ``sys.path`` so ``src.*`` imports resolve (Day 17
fix). Fixtures are test-only, clearly labelled synthetic, and never
written to ``data/``.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


@pytest.fixture()
def toy_zones() -> pd.DataFrame:
    """Three-zone lookup frame (test-only synthetic)."""
    return pd.DataFrame(
        {
            "location_id": [1, 2, 3],
            "borough": ["Manhattan", "Queens", "Brooklyn"],
            "zone": ["Zone A", "Zone B", "Zone C"],
            "service_zone": ["Yellow Zone", "Boro Zone", "Boro Zone"],
            "ranked": [1, 1, 1],
        }
    )


@pytest.fixture()
def toy_zone_hour() -> pd.DataFrame:
    """Tiny zone-hour frame: 2 zones x 6 hours (test-only synthetic)."""
    hours = pd.date_range("2026-09-01", periods=6, freq="h")
    rows = []
    for location_id, pickups in [
        (1, [10, 20, 30, 40, 50, 60]),
        (2, [5, 5, 5, 5, 5, 5]),
    ]:
        for hour, count in zip(hours, pickups):
            rows.append(
                {
                    "location_id": location_id,
                    "hour": hour,
                    "pickups": count,
                    "dow": int(hour.day_of_week),
                    "hour_of_day": int(hour.hour),
                    "is_weekend": 0,
                    "is_holiday": 0,
                    "zscore": 0.0,
                }
            )
    return pd.DataFrame(rows)
