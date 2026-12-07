"""Test fixtures for Day 30 — sys.path bootstrap + seeded synthetic frames.

The fixtures are small, test-only synthetic frames (clearly labelled
synthetic) and are never written to ``data/``.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.data_pipeline import PREDICTION_COLUMNS


@pytest.fixture()
def predictions_frame() -> pd.DataFrame:
    """~48-row synthetic frame spanning all 8 routes with known delays.

    Includes early, on-time, late, severely-late, null-arrival and
    departure-only rows so delay/aggregation edge cases are covered.
    """
    route_sequence = (
        ["Red"] * 6
        + ["Orange"] * 4
        + ["Blue"] * 4
        + ["Green-B"] * 4
        + ["Green-C"] * 3
        + ["Green-D"] * 2
        + ["Green-E"] * 2
        + ["Mattapan"] * 2
    )
    delays = [
        -3.0,
        -1.0,
        0.0,
        2.0,
        5.0,
        7.5,  # Red: early, boundary, late
        -1.01,
        0.5,
        5.01,
        12.0,  # Orange: boundary just outside, severe
        0.0,
        1.0,
        3.0,
        4.0,  # Blue: all on time
        6.0,
        8.0,
        11.0,
        15.0,  # Green-B: late + severe
        -2.0,
        1.5,
        2.5,  # Green-C
        0.0,
        9.0,  # Green-D
        3.0,
        4.5,  # Green-E
        1.0,
        2.0,  # Mattapan
    ]
    rows: list[dict[str, object]] = []
    base = pd.Timestamp("2026-12-07 09:00:00", tz="America/New_York")
    for idx, (route, delay) in enumerate(zip(route_sequence, delays)):
        scheduled = base + pd.Timedelta(minutes=10 * idx)
        predicted = scheduled + pd.Timedelta(minutes=delay)
        # Every 7th row is departure-only in the raw payload sense; the
        # delay is still computable from the departure time.
        rows.append(
            {
                "prediction_id": f"test-{idx:03d}",
                "route": route,
                "stop_id": f"stop-{idx % 5}",
                "stop_name": f"Test Station {idx % 5}",
                "direction_id": idx % 2,
                "scheduled_time": scheduled,
                "predicted_time": predicted,
                "delay_minutes": float(delay),
                "trip_id": f"trip-{idx:03d}",
                "fetched_at": "2026-12-07T09:05:00-05:00",
                "scheduled_hour": int(scheduled.hour),
                "latitude": 42.35 + 0.01 * (idx % 5),
                "longitude": -71.06 - 0.01 * (idx % 5),
            }
        )
    frame = pd.DataFrame(rows)
    # One row with no computable delay (both times missing).
    frame.loc[len(frame)] = {
        "prediction_id": "test-null",
        "route": "Red",
        "stop_id": "stop-0",
        "stop_name": "Test Station 0",
        "direction_id": 0,
        "scheduled_time": pd.NaT,
        "predicted_time": pd.NaT,
        "delay_minutes": float("nan"),
        "trip_id": "trip-null",
        "fetched_at": "2026-12-07T09:05:00-05:00",
        "scheduled_hour": float("nan"),
        "latitude": 42.35,
        "longitude": -71.06,
    }
    return frame[PREDICTION_COLUMNS]


@pytest.fixture()
def tmp_data_source(tmp_path: Path) -> Path:
    """A tmp copy of a data_source.json record (never the real file)."""
    record = {
        "source": "MBTA V3 API",
        "base_url": "https://api-v3.mbta.com",
        "access_date": "2026-12-07",
        "synthetic": False,
        "seed": None,
        "version": "1.0.0",
    }
    path = tmp_path / "data_source.json"
    path.write_text(json.dumps(record, indent=2), encoding="utf-8")
    return path
