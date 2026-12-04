"""Day 27 — Education Inequality Dashboard: fairness testing.

Groups: child-poverty band (Low / Medium / High). Scope: the 2019
test year only. Bands with test-year n < 30 are omitted with the
omission recorded by the caller, never silently dropped. Results are
descriptive disparities in the data and in the model — they show
where the classifier performs differently across poverty bands, not
why. No causal claim about any band.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.metrics import recall_score

MIN_BAND_N = 30
BAND_ORDER = ["Low", "Medium", "High"]


def fairness_table(
    df_test: pd.DataFrame,
    y_true: pd.Series,
    y_pred: np.ndarray | pd.Series,
    model: str,
    variant: str,
) -> pd.DataFrame:
    """Per-band fairness rates for one model x variant (test year only).

    Columns: model, variant, scope, poverty_band, n,
    observed_high_rate, predicted_positive_rate, recall_high,
    demographic_parity_diff, equal_opportunity_diff. The two gap
    metrics are repeated per row of the group so the gaps are readable
    from the CSV alone.
    """
    if df_test.empty:
        raise ValueError("fairness_table needs a non-empty test frame")
    frame = df_test.copy()
    frame["_y_true"] = np.asarray(y_true, dtype=int)
    frame["_y_pred"] = np.asarray(y_pred, dtype=int)
    rows: list[dict[str, object]] = []
    for band in BAND_ORDER:
        band_frame = frame[frame["poverty_band"] == band]
        n = len(band_frame)
        if n < MIN_BAND_N:
            continue
        y_t = band_frame["_y_true"]
        y_p = band_frame["_y_pred"]
        recall = (
            float(recall_score(y_t, y_p, pos_label=1, zero_division=0))
            if int(y_t.sum()) > 0
            else 0.0
        )
        rows.append(
            {
                "model": model,
                "variant": variant,
                "scope": "test_2019",
                "poverty_band": band,
                "n": n,
                "observed_high_rate": float(y_t.mean()),
                "predicted_positive_rate": float(y_p.mean()),
                "recall_high": recall,
                "demographic_parity_diff": float("nan"),
                "equal_opportunity_diff": float("nan"),
            }
        )
    if not rows:
        raise ValueError("fairness_table: no poverty band reaches n >= 30")
    table = pd.DataFrame(rows)
    gaps = gap_metrics(table)
    table["demographic_parity_diff"] = gaps["demographic_parity_diff"]
    table["equal_opportunity_diff"] = gaps["equal_opportunity_diff"]
    return table


def gap_metrics(table: pd.DataFrame) -> dict[str, float]:
    """Demographic-parity and equal-opportunity differences (max - min)."""
    if table.empty:
        raise ValueError("gap_metrics needs a non-empty table")
    return {
        "demographic_parity_diff": float(
            table["predicted_positive_rate"].max()
            - table["predicted_positive_rate"].min()
        ),
        "equal_opportunity_diff": float(
            table["recall_high"].max() - table["recall_high"].min()
        ),
    }
