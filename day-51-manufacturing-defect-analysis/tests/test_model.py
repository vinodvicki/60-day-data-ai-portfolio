"""Split, baselines, selection, anomaly rate, determinism."""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.features import FEATURE_SETS, INDICATORS
from src.model import (
    anomaly_scores,
    make_baseline,
    make_candidate,
    select_winner,
    stratified_split,
)


def test_split_stratified_sizes(
    synthetic: tuple[pd.DataFrame, pd.Series],
) -> None:
    df, labels = synthetic
    splits = stratified_split(df, labels)
    assert len(splits["train"][0]) == 126
    assert len(splits["validation"][0]) == 42
    assert len(splits["test"][0]) == 42
    for _, y_part in splits.values():
        for fault in INDICATORS:
            assert int((y_part == fault).sum()) >= 6
    ids = [set(part[0].index) for part in splits.values()]
    assert not ids[0] & ids[1] and not ids[0] & ids[2] and not ids[1] & ids[2]


def test_majority_dummy_behaviour(
    synthetic: tuple[pd.DataFrame, pd.Series],
) -> None:
    df, labels = synthetic
    columns = FEATURE_SETS["all_27"]
    dummy = make_baseline("majority_dummy").fit(df[columns], labels)
    predictions = dummy.predict(df[columns])
    assert len(set(predictions)) == 1
    stratified = make_baseline("stratified_dummy").fit(df[columns], labels)
    assert stratified.predict_proba(df[columns]).shape == (len(df), 7)


def test_select_winner_by_cv_macro_f1() -> None:
    cv = pd.DataFrame(
        {
            "model": ["a", "b", "b"],
            "feature_set": ["all_27", "all_27", "raw_14"],
            "cv_macro_f1_mean": [0.70, 0.80, 0.99],
        }
    )
    assert select_winner(cv) == "b"  # raw_14 row must not win selection


def test_candidate_determinism(
    synthetic: tuple[pd.DataFrame, pd.Series],
) -> None:
    df, labels = synthetic
    columns = FEATURE_SETS["raw_14"]
    first = make_candidate("random_forest", columns).fit(df[columns], labels)
    second = make_candidate("random_forest", columns).fit(df[columns], labels)
    assert (first.predict(df[columns]) == second.predict(df[columns])).all()


def test_anomaly_flag_rate_on_train(
    synthetic: tuple[pd.DataFrame, pd.Series],
) -> None:
    df, _ = synthetic
    if_scores, maha, if_thr, maha_thr = anomaly_scores(df, df)
    assert 0.03 <= float((if_scores >= if_thr).mean()) <= 0.08
    assert 0.03 <= float((maha >= maha_thr).mean()) <= 0.08
    assert np.isfinite(maha).all()
