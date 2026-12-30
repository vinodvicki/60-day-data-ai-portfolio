"""Shared fixtures: tiny synthetic churn frame, never the real data."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest


@pytest.fixture()
def synthetic_df() -> pd.DataFrame:
    """80-row frame with known prevalence and a conflicting duplicate.

    Rows 0 and 1 are exact duplicates on all model-usable columns with
    opposite labels; row 2 duplicates row 3 with the same label.
    """
    rng = np.random.default_rng(7)
    n = 80
    age_group = rng.integers(1, 6, size=n)
    age_map = {1: 15, 2: 25, 3: 30, 4: 45, 5: 55}
    df = pd.DataFrame(
        {
            "call_failure": rng.integers(0, 20, size=n),
            "complains": rng.integers(0, 2, size=n),
            "subscription_length": rng.integers(3, 48, size=n),
            "charge_amount": rng.integers(0, 6, size=n),
            "seconds_of_use": rng.integers(0, 12000, size=n),
            "frequency_of_use": rng.integers(0, 150, size=n),
            "frequency_of_sms": rng.integers(0, 200, size=n),
            "distinct_called_numbers": rng.integers(0, 60, size=n),
            "age_group": age_group,
            "tariff_plan": rng.integers(1, 3, size=n),
            "status": rng.integers(1, 3, size=n),
            "age": [age_map[int(v)] for v in age_group],
            "customer_value": rng.uniform(0, 1500, size=n).round(2),
            "churn": (rng.uniform(size=n) < 0.25).astype(int),
        }
    )
    # Exact duplicates: row 1 copies row 0 with a flipped label, row 3
    # copies row 2 exactly (including the label).
    df.iloc[1] = df.iloc[0]
    df.loc[1, "churn"] = 1 - int(df.loc[0, "churn"])
    df.iloc[3] = df.iloc[2]
    df.insert(0, "row_index", np.arange(n, dtype=np.int64))
    return df
