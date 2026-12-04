"""Day 27 fairness: per-band rates carry n; gaps are max-min; D5 enforced."""

from __future__ import annotations

import numpy as np
import pandas as pd

from src import classify, fairness


def _fairness_frame(tiny_panel: pd.DataFrame) -> pd.DataFrame:
    test_frame, y_test, y_pred = classify.predict_test(
        tiny_panel, "full", "logistic_regression"
    )
    return fairness.fairness_table(
        test_frame, y_test, y_pred, "logistic_regression", "full"
    )


def test_every_rate_carries_n(tiny_panel: pd.DataFrame) -> None:
    """Every fairness row has an explicit band n."""
    table = _fairness_frame(tiny_panel)
    assert (table["n"] > 0).all()
    assert table["n"].sum() <= len(tiny_panel[tiny_panel["year"] == 2019])
    assert set(table["scope"]) == {"test_2019"}


def test_no_band_below_30_in_committed_csv() -> None:
    """No fairness band with test-year n < 30 appears in fairness.csv (D5)."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    table = pd.read_csv(root / "data" / "processed" / "fairness.csv")
    assert (table["n"] >= 30).all()
    assert set(table["scope"]) == {"test_2019"}
    assert set(table["poverty_band"]) <= {"Low", "Medium", "High"}


def test_gaps_are_max_minus_min(tiny_panel: pd.DataFrame) -> None:
    """Parity/opportunity gaps equal max-min across the bands in the table."""
    table = _fairness_frame(tiny_panel)
    gaps = fairness.gap_metrics(table)
    assert gaps["demographic_parity_diff"] == (
        table["predicted_positive_rate"].max() - table["predicted_positive_rate"].min()
    )
    assert gaps["equal_opportunity_diff"] == (
        table["recall_high"].max() - table["recall_high"].min()
    )
    assert 0.0 <= gaps["demographic_parity_diff"] <= 1.0
    assert 0.0 <= gaps["equal_opportunity_diff"] <= 1.0
    assert (table["demographic_parity_diff"] == gaps["demographic_parity_diff"]).all()
    assert (table["equal_opportunity_diff"] == gaps["equal_opportunity_diff"]).all()


def test_recall_is_high_class_only(tiny_panel: pd.DataFrame) -> None:
    """Per-band recall is computed on the high class only."""
    test_frame, y_test, y_pred = classify.predict_test(
        tiny_panel, "full", "logistic_regression"
    )
    table = fairness.fairness_table(
        test_frame, y_test, y_pred, "logistic_regression", "full"
    )
    frame = test_frame.copy()
    frame["_y_true"] = np.asarray(y_test, dtype=int)
    frame["_y_pred"] = np.asarray(y_pred, dtype=int)
    for _, row in table.iterrows():
        band = frame[frame["poverty_band"] == row["poverty_band"]]
        positives = band[band["_y_true"] == 1]
        expected = (positives["_y_pred"] == 1).mean() if len(positives) else 0.0
        assert (
            float(row["recall_high"]) == float(expected)
            or abs(float(row["recall_high"]) - float(expected)) < 1e-9
        )


def test_thin_band_omitted_not_reported(tiny_panel: pd.DataFrame) -> None:
    """A band with n < 30 in the test year is omitted, never reported."""
    frame = tiny_panel.copy()
    # Shrink the High band in 2019 to 5 rows by relabelling most of it.
    mask = (frame["year"] == 2019) & (frame["poverty_band"] == "High")
    idx = frame[mask].index
    frame.loc[idx[: len(idx) - 5], "poverty_band"] = "Medium"
    test_frame, y_test, y_pred = classify.predict_test(
        frame, "full", "logistic_regression"
    )
    table = fairness.fairness_table(
        test_frame, y_test, y_pred, "logistic_regression", "full"
    )
    assert "High" not in set(table["poverty_band"])
    assert int((test_frame["poverty_band"] == "High").sum()) == 5
