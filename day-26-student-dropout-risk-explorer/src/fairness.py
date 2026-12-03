"""Day 26 — Student Dropout Risk Explorer: fairness testing.

Per-group observed vs predicted dropout rates and dropout-class
recall, with the demographic-parity and equal-opportunity gaps
(plan §3.2). Fairness results are descriptive disparities in the
data and in the model — they show where the indicator performs
differently, not why. No causal claim about any group.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.stats import GROUPING_COLUMNS, level_label, wilson_ci

# The 9 fairness groupings (plan §3.2).
FAIRNESS_GROUPINGS: list[str] = [
    "gender",
    "age_band",
    "scholarship",
    "debtor",
    "tuition",
    "displaced",
    "daytime_evening",
    "international",
    "special_needs",
]


def fairness_table(
    df: pd.DataFrame,
    y_true: np.ndarray,
    y_pred: np.ndarray,
    proba: np.ndarray,
    grouping: str,
    scope: str,
) -> pd.DataFrame:
    """Per-level fairness rows for one grouping and scope.

    ``df`` holds the grouping column for the rows scored; the three
    arrays are aligned with ``df`` in row order. Levels with n < 30
    are omitted from the returned frame (plan §0) — the caller
    records the omission; it is never reported as a rate. Recall is
    computed on the dropout class only. Raises ValueError on an
    empty frame or mismatched array lengths.
    """
    if df.empty:
        raise ValueError("fairness_table needs a non-empty frame")
    if not (len(y_true) == len(y_pred) == len(proba) == len(df)):
        raise ValueError("fairness_table arrays must align with the frame")
    if grouping not in GROUPING_COLUMNS:
        raise ValueError(f"unknown grouping {grouping!r}")
    col = GROUPING_COLUMNS[grouping]
    frame = df.copy()
    frame["_y_true"] = np.asarray(y_true)
    frame["_y_pred"] = np.asarray(y_pred)
    frame["_proba"] = np.asarray(proba)
    rows: list[dict[str, object]] = []
    for value, level_frame in frame.groupby(col, sort=True):
        n = len(level_frame)
        if n < 30:
            continue
        k = int(level_frame["_y_true"].sum())
        low, high = wilson_ci(k, n)
        positives = level_frame[level_frame["_y_true"] == 1]
        recall = (
            float((positives["_y_pred"] == 1).mean()) if len(positives) > 0 else 0.0
        )
        rows.append(
            {
                "grouping": grouping,
                "level": level_label(grouping, value),
                "n": n,
                "observed_rate": k / n,
                "ci_low": low,
                "ci_high": high,
                "predicted_positive_rate": float((level_frame["_y_pred"] == 1).mean()),
                "recall_dropout": recall,
            }
        )
    out = pd.DataFrame(
        rows,
        columns=[
            "grouping",
            "level",
            "n",
            "observed_rate",
            "ci_low",
            "ci_high",
            "predicted_positive_rate",
            "recall_dropout",
        ],
    )
    out["scope"] = scope
    return out


def gap_metrics(table: pd.DataFrame) -> dict[str, float]:
    """Demographic-parity and equal-opportunity differences.

    Each gap is max − min across the levels of one grouping:
    parity over the predicted-positive rates, opportunity over
    the dropout-class recall. Raises ValueError on an empty table.
    """
    if table.empty:
        raise ValueError("gap_metrics needs a non-empty table")
    return {
        "demographic_parity_diff": float(
            table["predicted_positive_rate"].max()
            - table["predicted_positive_rate"].min()
        ),
        "equal_opportunity_diff": float(
            table["recall_dropout"].max() - table["recall_dropout"].min()
        ),
    }
