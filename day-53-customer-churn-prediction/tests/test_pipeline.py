"""Fetch-hash verification and processed-table contracts."""

from __future__ import annotations

import io
import zipfile
from pathlib import Path

import pandas as pd
import pytest

from src import data_pipeline

PROCESSED = Path(__file__).resolve().parent.parent / "data" / "processed"

EXPECTED_TABLES = {
    "data_quality": ["metric", "value", "expected", "note"],
    "feature_summary": [
        "feature",
        "role",
        "min",
        "p25",
        "median",
        "p75",
        "max",
        "mean",
        "zero_count",
        "missing_count",
        "unique_count",
    ],
    "segment_churn_rates": [
        "segment_type",
        "segment",
        "n",
        "positives",
        "churn_rate",
        "share_of_customers",
        "share_of_churners",
        "small_cell_flag",
    ],
    "split_summary": [
        "split",
        "n",
        "positives",
        "prevalence",
        "duplicate_groups",
        "rows_in_duplicate_groups",
    ],
    "validation_tuning": [
        "model",
        "config_id",
        "params",
        "oof_pr_auc",
        "oof_roc_auc",
        "oof_brier",
        "selected",
    ],
    "model_metrics": [
        "split",
        "model",
        "n",
        "positives",
        "prevalence",
        "pr_auc",
        "pr_auc_baseline",
        "roc_auc",
        "brier",
        "ece",
    ],
    "threshold_metrics": [
        "split",
        "model",
        "threshold_label",
        "threshold",
        "tp",
        "fp",
        "tn",
        "fn",
        "precision",
        "recall",
        "f1",
        "alert_count",
        "alert_rate",
    ],
    "alert_budget_metrics": [
        "split",
        "model",
        "budget_pct",
        "k",
        "tp",
        "precision_at_k",
        "recall_at_k",
        "lift_vs_prevalence",
    ],
    "calibration_bins": [
        "split",
        "model",
        "bin",
        "bin_lower",
        "bin_upper",
        "n",
        "mean_predicted",
        "observed_rate",
    ],
    "ablation_metrics": [
        "model",
        "variant",
        "features_removed",
        "features_added",
        "n_features",
        "oof_pr_auc",
        "oof_roc_auc",
        "oof_brier",
        "delta_pr_auc_vs_primary",
    ],
    "permutation_importance": [
        "model",
        "feature_or_block",
        "block_type",
        "baseline_oof_pr_auc",
        "mean_drop",
        "std_drop",
        "repeats",
        "rank",
    ],
    "logistic_coefficients": [
        "feature",
        "transform",
        "scaler_mean",
        "scaler_scale",
        "coefficient",
        "odds_ratio_per_sd",
        "rank_abs",
    ],
    "cost_sensitivity": [
        "split",
        "offer_cost",
        "save_rate",
        "margin",
        "threshold",
        "alert_count",
        "alert_rate",
        "tp",
        "fp",
        "expected_net_value",
        "expected_net_per_alert",
    ],
    "retention_segments": [
        "priority_rank",
        "segment",
        "definition",
        "n",
        "share",
        "churn_rate",
        "median_customer_value",
        "action",
        "owner",
        "experiment",
    ],
    "bootstrap_ci": [
        "comparison",
        "metric",
        "estimate",
        "ci_lower",
        "ci_upper",
        "resamples",
        "seed",
    ],
    "scored_test_customers": [
        "row_index",
        "churn",
        "p_dummy",
        "p_rule",
        "p_logistic",
        "p_hgb",
        "p_headline_calibrated",
        "rank_headline",
        "alert_cost_central",
        "complains",
        "status",
        "tariff_plan",
        "customer_value",
    ],
}


def test_hash_mismatch_raises() -> None:
    with pytest.raises(ValueError):
        data_pipeline.extract_verified_csv(b"not a zip")
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("Customer Churn.csv", "a,b\n1,2\n")
    with pytest.raises(ValueError):
        data_pipeline.extract_verified_csv(buffer.getvalue())


def test_exactly_sixteen_processed_tables_with_locked_columns() -> None:
    on_disk = {p.stem for p in PROCESSED.glob("*.csv")}
    assert on_disk == set(EXPECTED_TABLES)
    for name, columns in EXPECTED_TABLES.items():
        header = pd.read_csv(PROCESSED / f"{name}.csv", nrows=0)
        assert list(header.columns) == columns, name


def test_split_sizes_and_retention_sum() -> None:
    split = pd.read_csv(PROCESSED / "split_summary.csv").set_index("split")
    assert int(split.loc["full", "n"]) == 3150
    assert int(split.loc["train", "n"]) + int(split.loc["test", "n"]) == 3150
    assert (
        int(split.loc["train", "positives"]) + int(split.loc["test", "positives"])
        == 495
    )
    retention = pd.read_csv(PROCESSED / "retention_segments.csv")
    assert int(retention["n"].sum()) == 3150
    assert len(retention) == 5


def test_scored_test_ranking_is_stable_sorted() -> None:
    scored = pd.read_csv(PROCESSED / "scored_test_customers.csv")
    assert scored["rank_headline"].tolist() == list(range(1, len(scored) + 1))
    # Scores are rounded to 6 dp in the CSV, so rows that tie after
    # rounding may appear out of row_index order; the ranking itself was
    # computed on full-precision scores (score desc, row_index asc).
    # From the committed table, rank_headline order is authoritative.
    scores = scored["p_headline_calibrated"].tolist()
    assert scores == sorted(scores, reverse=True)
    assert scored["row_index"].is_unique


def test_no_version_rows_in_byte_compared_tables() -> None:
    for path in PROCESSED.glob("*.csv"):
        text = path.read_text(encoding="utf-8")
        assert "_version" not in text, path.name
