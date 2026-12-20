"""Committed-data integrity: counts, splits, metrics, leakage."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"


def test_extract_counts_and_caps() -> None:
    phishing = pd.read_csv(RAW / "nazario_phishing_extract.csv")
    ham = pd.concat(
        [pd.read_csv(RAW / f"spamassassin_ham_extract_part{i}.csv") for i in (1, 2, 3)]
    )
    spam = pd.read_csv(RAW / "spamassassin_spam_extract.csv")
    assert len(phishing) == 718 and len(ham) == 2704 and len(spam) == 470
    for path in RAW.glob("*.csv"):
        assert path.stat().st_size < 1_000_000, path.name


def test_no_artefact_tokens_in_extracts() -> None:
    for path in RAW.glob("*.csv"):
        text = path.read_text(errors="ignore").lower()
        for token in ("monkey org", "spamassassin.taint", "artefacttoken"):
            assert token not in text, (path.name, token)


def test_split_sizes_and_group_disjoint(splits: pd.DataFrame) -> None:
    counts = splits.split.value_counts().to_dict()
    assert counts == {"train": 2052, "validation": 685, "test": 685}
    groups = {s: set(splits.loc[splits.split == s, "group"]) for s in counts}
    assert not groups["train"] & groups["test"]
    assert not groups["train"] & groups["validation"]
    assert not groups["validation"] & groups["test"]


def test_winner_metrics_match_predictions(
    metrics: pd.DataFrame, test_predictions: pd.DataFrame
) -> None:
    row = metrics[(metrics.model == "tfidf_logreg") & (metrics.split == "test")].iloc[0]
    pred = test_predictions.predicted
    y = test_predictions.label
    assert int(((y == 1) & (pred == 1)).sum()) == int(row.tp) == 141
    assert int(((y == 0) & (pred == 1)).sum()) == int(row.fp) == 6
    assert row.precision == pytest.approx(141 / 147, abs=1e-6)
    assert row.recall == pytest.approx(141 / 144, abs=1e-6)
    assert row.fpr == pytest.approx(6 / 541, abs=1e-6)


def test_baselines_worse_than_winner(metrics: pd.DataFrame) -> None:
    test = metrics[metrics.split == "test"].set_index("model")
    assert test.loc["lexicon_baseline", "pr_auc"] < 0.6
    assert test.loc["tfidf_logreg", "pr_auc"] > 0.99
    assert test.loc["prevalence_baseline", "roc_auc"] == pytest.approx(0.5)


def test_subgroup_hard_ham_fp_concentration() -> None:
    sub = pd.read_csv(PROCESSED / "subgroup_metrics.csv").set_index("slice")
    assert sub.loc["spamassassin_hard_ham", "error_rate"] > 0.1
    assert sub.loc["spamassassin_easy_ham", "error_rate"] < 0.01


def test_sensitivity_transfer_is_weak() -> None:
    sens = pd.read_csv(PROCESSED / "sensitivity_metrics.csv").set_index("sensitivity")
    assert sens.loc["spamassassin_spam_transfer", "recall"] < 0.3
    assert sens.loc["temporal_2023_to_2024", "pr_auc"] > 0.99


def test_data_source_provenance() -> None:
    doc = json.loads((ROOT / "data" / "data_source.json").read_text())
    assert doc["synthetic"] is False
    assert "CC BY 4.0" in doc["licences"]["nazario"]
    assert "No licence" in doc["licences"]["spamassassin"]
    assert doc["model_summary"]["winner"] == "tfidf_logreg"


def test_pipeline_functions_roundtrip() -> None:
    from src.data_pipeline import (
        assign_splits,
        feature_matrix,
        fit_model,
        load_extracts,
        parse_message,
        predict_scores,
    )

    main, spam = load_extracts()
    assert len(main) == 3422 and len(spam) == 470
    frame = assign_splits(main)
    assert set(frame.split) == {"train", "validation", "test"}
    train = (
        frame[frame.split == "train"]
        .groupby("label", group_keys=False)
        .head(200)
        .reset_index(drop=True)
    )
    vec, scaler, clf = fit_model(train, use_engineered=True)
    scores = predict_scores(train.head(10), vec, scaler, clf)
    assert len(scores) == 10 and ((scores >= 0) & (scores <= 1)).all()
    assert feature_matrix(train.head(3)).shape == (3, 15)
    parsed = parse_message(
        b"Subject: Verify now\r\nFrom: a@evil.example\r\n\r\n"
        b"password at https://evil.example/x please"
    )
    assert parsed is not None and "urltoken" in str(parsed["text"])
    assert (
        parse_message(b"Subject: DON'T DELETE -- FOLDER INTERNAL DATA\r\n\r\nx") is None
    )


def test_build_processed_in_process() -> None:
    from src.data_pipeline import build_processed

    info = build_processed()
    assert info["winner"] == "tfidf_logreg"
    assert info["counts"]["total"] == 3422
