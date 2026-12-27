"""Shared fixtures: small deterministic Cargo-2000-shaped frames."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
PROCESSED = ROOT / "data" / "processed"
RAW = ROOT / "data" / "raw"

LEGS = ("i1", "i2", "i3", "o")
STAGES = ("rcs", "dep_1", "rcf_1", "dep_2", "rcf_2", "dep_3", "rcf_3", "dlv")


def make_frame(n: int = 600, seed: int = 7) -> pd.DataFrame:
    """Deterministic frame with both classes and 1–3 incoming legs."""
    rng = np.random.default_rng(seed)
    rows: list[dict[str, Any]] = []
    for i in range(n):
        legs = 1 + (i % 3)
        row: dict[str, Any] = {"nr": i, "legs": float(legs)}
        for leg_index, leg in enumerate(LEGS):
            present = leg == "o" or leg_index < legs
            hops = 1 + (i % 2) if present else np.nan
            row[f"{leg}_legid"] = float(1000 + i) if present else np.nan
            row[f"{leg}_hops"] = float(hops) if present else np.nan
            for stage in STAGES:
                segment = stage.rsplit("_", 1)[-1]
                stage_present = present and (
                    segment not in ("2", "3") or float(hops) >= int(segment)
                )
                planned = float(rng.integers(100, 3000)) if stage_present else np.nan
                row[f"{leg}_{stage}_p"] = planned
                if stage_present:
                    factor = 1.4 if (leg == "o" and i % 4 == 0) else 0.7
                    row[f"{leg}_{stage}_e"] = planned * factor
                else:
                    row[f"{leg}_{stage}_e"] = np.nan
                if stage.startswith(("dep", "rcf")):
                    row[f"{leg}_{stage}_place"] = (
                        float(100 + (i % 50)) if stage_present else np.nan
                    )
        rows.append(row)
    return pd.DataFrame(rows)


@pytest.fixture()
def frame() -> pd.DataFrame:
    """Synthetic 600-row Cargo-shaped frame (never the live download)."""
    return make_frame()
