"""Day 27 classification: year split, state-year-median label, both models."""

from __future__ import annotations

import numpy as np
import pandas as pd

from src import classify


def _real_panel() -> pd.DataFrame:
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    frames = [
        pd.read_csv(
            root / "data" / "processed" / f"panel_{c.lower()}.csv", dtype={"leaid": str}
        )
        for c in ["CA", "TX", "NY", "FL", "MA", "WY"]
    ]
    return pd.concat(frames, ignore_index=True)


def test_split_is_by_year(tiny_panel: pd.DataFrame) -> None:
    """Train is 2015-2018 only, test is 2019 only."""
    X, y = classify.make_features(tiny_panel, "full")
    X_train, X_test, _y_train, _y_test = classify.split_by_year(
        X, y, tiny_panel["year"]
    )
    assert set(tiny_panel.loc[X_train.index, "year"]) == {2015, 2016, 2017, 2018}
    assert set(tiny_panel.loc[X_test.index, "year"]) == {2019}
    assert len(X_train) + len(X_test) == len(tiny_panel)


def test_label_is_state_year_median(tiny_panel: pd.DataFrame) -> None:
    """About half the rows are high in every state-year (median split)."""
    labels = classify.make_label(tiny_panel)
    frame = tiny_panel.assign(high_grad=labels)
    for (_state, _year), group in frame.groupby(["state", "year"]):
        share = group["high_grad"].mean()
        assert 0.4 <= share <= 0.6, f"median split off in {_state}-{_year}: {share}"


def test_both_models_both_variants(tiny_panel: pd.DataFrame) -> None:
    """fit_all returns 4 rows (2 models x 2 variants) with metrics in [0, 1]."""
    table = classify.fit_all(tiny_panel)
    assert len(table) == 4
    assert set(table["model"]) == {"logistic_regression", "decision_tree"}
    assert set(table["variant"]) == {"full", "funding_only"}
    for col in ["accuracy", "precision_high", "recall_high", "f1_high", "roc_auc"]:
        assert table[col].between(0, 1).all(), col
    assert (
        table["tn"] + table["fp"] + table["fn"] + table["tp"] == table["n_test"]
    ).all()


def test_full_beats_funding_only_on_auc(tiny_panel: pd.DataFrame) -> None:
    """Sanity: poverty and enrolment add signal beyond funding alone.

    Checked on the real panel in test_full_beats_funding_only_real below;
    on the fixture the same ordering is expected (the fixture was built
    with poverty in the graduation formula).
    """
    table = classify.fit_all(tiny_panel)
    for model in ["logistic_regression", "decision_tree"]:
        full = float(
            table.loc[
                (table["model"] == model) & (table["variant"] == "full"), "roc_auc"
            ].iloc[0]
        )
        fund = float(
            table.loc[
                (table["model"] == model) & (table["variant"] == "funding_only"),
                "roc_auc",
            ].iloc[0]
        )
        assert full >= fund, f"{model}: full AUC {full} < funding-only AUC {fund}"


def test_full_beats_funding_only_real() -> None:
    """Same sanity check on the real panel (sanity, not a law — re-check once if it fails)."""
    panel = _real_panel()
    table = classify.fit_all(panel)
    for model in ["logistic_regression", "decision_tree"]:
        full = float(
            table.loc[
                (table["model"] == model) & (table["variant"] == "full"), "roc_auc"
            ].iloc[0]
        )
        fund = float(
            table.loc[
                (table["model"] == model) & (table["variant"] == "funding_only"),
                "roc_auc",
            ].iloc[0]
        )
        assert full >= fund, f"{model}: full AUC {full} < funding-only AUC {fund}"


def test_no_leakage_in_features(tiny_panel: pd.DataFrame) -> None:
    """The state-year median and grad_rate_pct itself are never features."""
    for variant in ["full", "funding_only"]:
        X, _ = classify.make_features(tiny_panel, variant)
        assert "grad_rate_pct" not in X.columns
        assert "cohort_num" not in X.columns
        assert "state" not in X.columns
        assert "year" not in X.columns
        assert not any("median" in c for c in X.columns)


def test_deterministic_retrain(tiny_panel: pd.DataFrame) -> None:
    """Re-training gives the same metrics within tolerance."""
    first = classify.fit_all(tiny_panel)
    second = classify.fit_all(tiny_panel)
    for col in ["accuracy", "precision_high", "recall_high", "f1_high", "roc_auc"]:
        assert np.allclose(first[col], second[col], atol=1e-9)
    assert (
        (first[["tn", "fp", "fn", "tp"]] == second[["tn", "fp", "fn", "tp"]])
        .all()
        .all()
    )


def test_metrics_match_committed_csv() -> None:
    """Committed classifier_metrics.csv matches a fresh re-train within tolerance."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    committed = pd.read_csv(root / "data" / "processed" / "classifier_metrics.csv")
    fresh = classify.fit_all(_real_panel())
    merged = committed.merge(
        fresh, on=["model", "variant"], suffixes=("_committed", "_fresh")
    )
    assert len(merged) == 4
    for col in ["accuracy", "precision_high", "recall_high", "f1_high", "roc_auc"]:
        assert np.allclose(
            merged[f"{col}_committed"], merged[f"{col}_fresh"], atol=1e-6
        ), col
