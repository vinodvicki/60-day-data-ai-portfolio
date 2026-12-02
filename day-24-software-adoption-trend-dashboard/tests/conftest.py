"""Pytest bootstrap for Day 24: make `src` importable from any cwd.

The orchestrator's `validate` re-runs pytest from the repo root, so the
day folder is not on sys.path there and `from src import ...` fails at
collection. Insert the day folder here, the way Days 15/17/18/19/20/21/22
do, so the tests pass from any working directory.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest

# Small seeded synthetic fixture (test-only, clearly labelled; never
# written to data/). Three items with distinct indicator profiles so the
# clustering and momentum paths have something to separate.
TINY_INDICATORS_ROWS: list[dict] = [
    {
        "item": "Alpha",
        "group": "language",
        "n_2023": 1000,
        "n_2024": 1200,
        "n_2025": 1800,
        "yoy_2024": 0.20,
        "yoy_2025": 0.50,
        "cagr_3y": 0.3416,
        "share_2023": 0.5,
        "share_2024": 0.5,
        "share_2025": 0.6,
        "momentum": 80.0,
        "momentum_rank_within_group": 1,
    },
    {
        "item": "Beta",
        "group": "language",
        "n_2023": 800,
        "n_2024": 840,
        "n_2025": 900,
        "yoy_2024": 0.05,
        "yoy_2025": 0.0714,
        "cagr_3y": 0.0607,
        "share_2023": 0.4,
        "share_2024": 0.35,
        "share_2025": 0.3,
        "momentum": 40.0,
        "momentum_rank_within_group": 2,
    },
    {
        "item": "Gamma",
        "group": "language",
        "n_2023": 200,
        "n_2024": 210,
        "n_2025": 220,
        "yoy_2024": 0.05,
        "yoy_2025": 0.0476,
        "cagr_3y": 0.0488,
        "share_2023": 0.1,
        "share_2024": 0.15,
        "share_2025": 0.1,
        "momentum": 20.0,
        "momentum_rank_within_group": 3,
    },
]

TINY_HEALTH_ROWS: list[dict] = [
    {
        "item": "Alpha",
        "group": "language",
        "flagship_repo": "alpha/alpha",
        "stars": 10000,
        "forks": 2000,
        "open_issues": 100,
        "issues_per_1k_stars": 10.0,
        "pushed_at": "2026-11-30T00:00:00Z",
        "days_since_push": 1,
        "recency_band": "active",
        "releases_365": 24,
        "releases_365_lower_bound": False,
        "flagship_status": "verified",
    },
    {
        "item": "Beta",
        "group": "language",
        "flagship_repo": "beta/beta",
        "stars": 5000,
        "forks": 1000,
        "open_issues": 50,
        "issues_per_1k_stars": 10.0,
        "pushed_at": "2026-10-01T00:00:00Z",
        "days_since_push": 61,
        "recency_band": "quiet",
        "releases_365": 6,
        "releases_365_lower_bound": False,
        "flagship_status": "verified",
    },
    {
        "item": "Gamma",
        "group": "language",
        "flagship_repo": "gamma/gamma",
        "stars": 1000,
        "forks": 200,
        "open_issues": 10,
        "issues_per_1k_stars": 10.0,
        "pushed_at": "2026-01-01T00:00:00Z",
        "days_since_push": 334,
        "recency_band": "stale",
        "releases_365": 2,
        "releases_365_lower_bound": False,
        "flagship_status": "verified",
    },
]


@pytest.fixture
def tiny_indicators() -> pd.DataFrame:
    """Seeded tiny indicators fixture (3 language items)."""
    return pd.DataFrame(TINY_INDICATORS_ROWS)


@pytest.fixture
def tiny_health() -> pd.DataFrame:
    """Seeded tiny flagship-health fixture (3 language items)."""
    return pd.DataFrame(TINY_HEALTH_ROWS)
