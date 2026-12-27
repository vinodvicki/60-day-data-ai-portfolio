"""Feature engineering and leakage-guard tests."""

from __future__ import annotations

import pandas as pd
import pytest

from src import features


def test_label_is_outgoing_effective_over_planned(frame: pd.DataFrame) -> None:
    labels = features.build_labels(frame)
    assert set(labels["late"].unique()) <= {0, 1}
    late = labels[labels["late"] == 1]
    on_time = labels[labels["late"] == 0]
    assert (late["delay_min"] > 0).all()
    assert (on_time["delay_min"] <= 0).all()
    assert labels["late"].mean() == pytest.approx(0.25)


def test_no_leakage_columns_in_matrices(frame: pd.DataFrame) -> None:
    """Headline guard: no *_e / legid / place / nr reaches X."""
    for matrix in (
        features.raw_planned_matrix(frame),
        features.engineered_matrix(frame),
    ):
        for column in matrix.columns:
            assert not column.endswith("_e"), column
            assert not column.endswith("_legid"), column
            assert not column.endswith("_place"), column
            assert column != "nr"
        features.assert_no_leakage(list(matrix.columns))


def test_assert_no_leakage_raises() -> None:
    with pytest.raises(ValueError, match="leakage"):
        features.assert_no_leakage(["o_dlv_p", "o_dlv_e"])
    with pytest.raises(ValueError, match="leakage"):
        features.assert_no_leakage(["nr"])
    with pytest.raises(ValueError, match="leakage"):
        features.assert_no_leakage(["o_dep_1_place"])


def test_engineered_shares_sum_to_one(frame: pd.DataFrame) -> None:
    matrix = features.engineered_matrix(frame)
    share_cols = [f"o_{g}_share" for g in ("rcs", "dep", "rcf", "dlv")]
    totals = matrix[share_cols].sum(axis=1)
    assert totals.between(0.999, 1.001).all()


def test_planned_columns_exclude_effective(frame: pd.DataFrame) -> None:
    cols = features.planned_columns(frame)
    assert all(c.endswith(("_p", "_hops")) or c == "legs" for c in cols)
    assert "o_dlv_p" in cols and "o_dlv_e" not in cols


def test_leg_total_ignores_absent_stages(frame: pd.DataFrame) -> None:
    total = features.leg_total(frame, "o", "p")
    manual = frame[[f"o_{s}_p" for s in features.STAGES]].fillna(0).sum(axis=1)
    pd.testing.assert_series_equal(total, manual, check_names=False)
