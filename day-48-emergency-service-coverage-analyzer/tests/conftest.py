"""Shared fixtures: small synthetic records, never the live API."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
PROCESSED = ROOT / "data" / "processed"
RAW = ROOT / "data" / "raw"


def make_station(
    uid: str,
    layer: str = "fire",
    lat: float = 40.75,
    lon: float = -73.98,
    boro: str = "MANHATTAN",
    factype: str | None = None,
) -> dict[str, Any]:
    factypes = {
        "fire": "FIREHOUSE",
        "ems": "AMBULANCE STATION",
        "excluded": "EMERGENCY MEDICAL STATION",
    }
    return {
        "uid": uid,
        "facname": f"STATION {uid}",
        "factype": factype or factypes[layer],
        "facsubgrp": None,
        "boro": boro,
        "zipcode": "10001",
        "latitude": lat,
        "longitude": lon,
        "nta2020": "MN0101",
        "opabbrev": "FDNY",
        "opname": "Fire Department",
        "layer": layer,
    }


def make_area(
    modzcta: str, pop: int = 1000, lat: float = 40.75, lon: float = -73.98
) -> dict[str, Any]:
    return {
        "modzcta": modzcta,
        "label": modzcta,
        "zcta": modzcta,
        "pop_est": pop,
        "centroid_lat": lat,
        "centroid_lon": lon,
        "centroid_outside_polygon": False,
    }


@pytest.fixture(scope="session")
def root() -> Path:
    return ROOT


@pytest.fixture(scope="session")
def processed_dir() -> Path:
    return PROCESSED


@pytest.fixture(scope="session")
def raw_dir() -> Path:
    return RAW
