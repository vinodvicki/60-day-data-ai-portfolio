"""Pytest bootstrap for Day 27: make `src` importable from any cwd.

The orchestrator's `validate` re-runs pytest from the repo root, so the
day folder is not on sys.path there and `from src import ...` fails at
collection. Insert the day folder here, the way Days 15-26 do, so the
tests pass from any working directory.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
import pandas as pd
import pytest

from src import stats

STATES = ["CA", "WY"]


@pytest.fixture
def tiny_panel() -> pd.DataFrame:
    """Small seeded synthetic panel fixture (test-only, clearly labelled).

    2 states x 5 years x 40 districts = 400 district-years with the
    frozen 20 panel columns, built from a seeded generator so the
    stats/classify/fairness paths have something to separate. Never
    written to data/.
    """
    rng = np.random.default_rng(42)
    rows: list[dict[str, object]] = []
    for state in STATES:
        for district in range(40):
            base_funding = float(rng.lognormal(np.log(13500), 0.28))
            base_poverty = float(np.clip(rng.beta(2.2, 8) * 100, 2, 45))
            base_enrol = float(np.clip(rng.lognormal(np.log(2500), 0.5), 100, 60000))
            for year in [2015, 2016, 2017, 2018, 2019]:
                funding = float(
                    np.clip(base_funding * rng.lognormal(0, 0.05), 6000, 30000)
                )
                poverty = float(np.clip(base_poverty + rng.normal(0, 1.5), 2, 45))
                enrol = int(np.clip(base_enrol, 100, 60000))
                grad = float(
                    np.clip(
                        84
                        + 0.35 * (funding - 13500) / 1000
                        - 0.45 * poverty
                        + rng.normal(0, 3),
                        60,
                        99,
                    )
                )
                cohort = max(30, round(enrol * 0.07))
                local = float(np.clip(rng.normal(45, 12), 0, 90))
                state_share = float(np.clip(rng.normal(45, 12), 0, 90))
                rows.append(
                    {
                        "state": state,
                        "leaid": f"{'06' if state == 'CA' else '56'}{district:05d}",
                        "district_name": f"District {district + 1}",
                        "year": year,
                        "enrollment": enrol,
                        "funding_per_pupil": round(funding),
                        "revenue_per_pupil": round(funding * 1.08),
                        "instruction_share_pct": round(
                            float(np.clip(rng.normal(60, 5), 40, 80)), 2
                        ),
                        "local_share_pct": round(local, 2),
                        "state_share_pct": round(state_share, 2),
                        "federal_share_pct": round(
                            float(np.clip(100 - local - state_share, 0, 90)), 2
                        ),
                        "grad_rate_pct": round(grad, 2),
                        "cohort_num": cohort,
                        "poverty_rate_pct": round(poverty, 2),
                        "econ_gap_pct": round(
                            float(np.clip(rng.normal(-8, 3), -25, 0)), 2
                        ),
                        "econ_cohort_num": max(30, round(cohort * 0.4)),
                        "race_gap_pct": round(
                            float(np.clip(rng.normal(6, 3), 0, 20)), 2
                        ),
                        "race_slices_n": int(rng.integers(2, 6)),
                        "funding_quintile": "",
                        "poverty_band": stats.poverty_band(poverty),
                    }
                )
    frame = pd.DataFrame(rows, columns=stats.PANEL_COLUMNS)
    for (_state, _year), group in frame.groupby(["state", "year"], sort=True):
        frame.loc[group.index, "funding_quintile"] = stats.funding_quintile(
            group["funding_per_pupil"]
        )
    return frame.sort_values(
        ["state", "year", "leaid"], kind="stable", ignore_index=True
    )
