"""Committed artefacts agree with each other (no network)."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent
PROCESSED = ROOT / "data" / "processed"
RAW = ROOT / "data" / "raw"


def test_data_source_provenance() -> None:
    source = json.loads((ROOT / "data" / "data_source.json").read_text())
    assert source["synthetic"] is True
    assert source["seed"] == 42
    assert source["network_fetch"] is False
    assert "TEST-NET-1" in source["test_net_statement"]
    assert source["row_counts"]["test"]["n"] == 17099
    assert source["row_counts"]["test"]["anomalies"] == 374
    assert len(source["raw_files"]) == 14


def test_raw_parts_within_size_rule() -> None:
    parts = sorted(RAW.glob("*.csv.gz"))
    assert len(parts) == 14
    assert all(p.stat().st_size < 1_000_000 for p in parts)
    total = sum(p.stat().st_size for p in (ROOT / "data").rglob("*") if p.is_file())
    assert total < 5_000_000
    processed = sorted(PROCESSED.glob("*"))
    assert all(p.stat().st_size < 1_000_000 for p in processed if p.is_file())


def test_split_summary_totals(split_summary: pd.DataFrame) -> None:
    assert int(split_summary["n"].sum()) == 84605
    assert int(split_summary["normal"].sum()) == 82762
    assert int(split_summary["anomalies"].sum()) == 1843
    test = split_summary[split_summary["split"] == "test"].iloc[0]
    assert float(test["prevalence"]) == pytest.approx(374 / 17099, abs=1e-6)
    # Hard negatives are present at comparable rates, not absent.
    assert float(test["hardneg_legit_travel_share_normal"]) > 0.003
    assert float(test["hardneg_vpn_egress_share_normal"]) > 0.003


def test_winner_and_threshold_from_validation(metrics: pd.DataFrame) -> None:
    validation = metrics[metrics["split"] == "validation"]
    winner = validation[validation["is_winner"] == 1].iloc[0]
    assert winner["model"] == "histgb"
    assert float(winner["pr_auc"]) == pytest.approx(0.962342, abs=1e-6)
    assert float(winner["pr_auc"]) < 0.98  # trivial-separability guard
    test = metrics[(metrics["model"] == "histgb") & (metrics["split"] == "test")]
    assert float(test.iloc[0]["threshold"]) == float(winner["threshold"])
    rules = validation[validation["model"] == "rules"].iloc[0]
    assert float(winner["pr_auc"]) > float(rules["pr_auc"])


def test_test_predictions_recompute_headline(
    metrics: pd.DataFrame, test_predictions: pd.DataFrame
) -> None:
    row = metrics[(metrics["model"] == "histgb") & (metrics["split"] == "test")].iloc[0]
    y = test_predictions["is_anomaly"].to_numpy(dtype=int)
    alert = test_predictions["winner_alert"].to_numpy(dtype=int) == 1
    tp = int((alert & (y == 1)).sum())
    fp = int((alert & (y == 0)).sum())
    tn = int((~alert & (y == 0)).sum())
    fn = int((~alert & (y == 1)).sum())
    assert (tp, fp, tn, fn) == (
        int(row["tp"]),
        int(row["fp"]),
        int(row["tn"]),
        int(row["fn"]),
    )
    assert tp / (tp + fp) == pytest.approx(float(row["precision"]), abs=1e-6)
    assert tp / (tp + fn) == pytest.approx(float(row["recall"]), abs=1e-6)
    # Alert flag is the frozen threshold applied to the winner score.
    threshold = float(row["threshold"])
    assert ((test_predictions["score_winner"] >= threshold).to_numpy() == alert).all()


def test_type_slice_episode_consistency(test_predictions: pd.DataFrame) -> None:
    types = pd.read_csv(PROCESSED / "type_metrics.csv")
    assert (
        int(types.loc[types["anomaly_type"] == "all_anomalies", "n_test"].iloc[0])
        == 374
    )
    unusual = types[types["anomaly_type"] == "unusual_hour"].iloc[0]
    assert int(unusual["flagged"]) == 61
    assert int(unusual["n_test"]) == 84
    slices = pd.read_csv(PROCESSED / "slice_metrics.csv")
    assert int(slices["fp"].sum()) == 174
    assert slices.loc[slices["fpr"].idxmax(), "archetype"] == "traveller"
    episodes = pd.read_csv(PROCESSED / "episode_metrics.csv")
    overall = episodes[episodes["anomaly_type"] == "all_anomalies"].iloc[0]
    assert int(overall["episodes"]) == 231
    assert int(overall["detected"]) == 208
    assert test_predictions["episode_id"].fillna("").ne("").sum() == 374


def test_sensitivities_and_prevalence_scenarios(metrics: pd.DataFrame) -> None:
    sensitivity = pd.read_csv(PROCESSED / "sensitivity_metrics.csv")
    assert len(sensitivity) == 3
    s1 = sensitivity.iloc[0]
    assert int(s1["episodes"]) == 5
    assert int(s1["episodes_detected"]) == 5
    assert float(s1["recall"]) == pytest.approx(491 / 507, abs=1e-6)
    scenarios = pd.read_csv(PROCESSED / "prevalence_scenarios.csv")
    assert scenarios["prevalence"].tolist() == [0.025, 0.005, 0.001, 0.0001]
    row = metrics[(metrics["model"] == "histgb") & (metrics["split"] == "test")].iloc[0]
    # Exact counts from the metrics row; its rate columns are rounded.
    se = int(row["tp"]) / (int(row["tp"]) + int(row["fn"]))
    fpr = int(row["fp"]) / (int(row["fp"]) + int(row["tn"]))
    for scenario in scenarios.itertuples():
        expected = (
            se
            * scenario.prevalence
            / (se * scenario.prevalence + fpr * (1 - scenario.prevalence))
        )
        assert scenario.precision == pytest.approx(expected, abs=1e-6)


def test_explainability_artefacts() -> None:
    permutation = pd.read_csv(PROCESSED / "permutation_importance.csv")
    assert permutation["importance_mean"].is_monotonic_decreasing
    assert permutation.iloc[0]["feature"] == "days_since_ip_last_seen"
    coefficients = pd.read_csv(PROCESSED / "logistic_coefficients.csv")
    assert len(coefficients) > 50
    reason = pd.read_csv(PROCESSED / "reason_code_summary.csv")
    any_row = reason[reason["reason_code"] == "ANY"].iloc[0]
    assert float(any_row["share_tp_alerts"]) == pytest.approx(332 / 349, abs=1e-6)
    errors = pd.read_csv(PROCESSED / "error_cases.csv")
    assert "ip_address" not in errors.columns
    assert "device_id" not in errors.columns
    assert set(errors["error"]) == {"false_positive", "false_negative"}
    feature_summary = pd.read_csv(PROCESSED / "feature_summary.csv")
    assert int(feature_summary["used"].sum()) == 50  # 48 numeric + 2 categorical


def test_io_helpers_roundtrip(tmp_path: Path) -> None:
    from src.data_pipeline import (
        assign_split,
        data_source_dict,
        generator_gate_summary,
        load_raw,
        write_gzip_csv,
        write_raw,
    )

    frame = pd.DataFrame(
        {
            "event_id": [1, 2],
            "timestamp": pd.to_datetime(["2025-09-01 09:00:00", "2026-01-01 09:00:00"]),
        }
    )
    path = write_gzip_csv(frame, tmp_path / "x.csv.gz")
    assert pd.read_csv(path)["event_id"].tolist() == [1, 2]
    splits = assign_split(frame["timestamp"])
    assert splits.tolist() == ["burn_in", "test"]
    events, labels, s1_events, s1_labels = load_raw()
    assert len(events) == 84605
    assert len(s1_events) == 507
    written = write_raw(
        events.head(10),
        labels.head(10),
        s1_events.head(3),
        s1_labels.head(3),
        raw_dir=tmp_path / "raw",
    )
    assert len(written) == 4
    source = data_source_dict(events, labels, s1_events, written)
    assert source["synthetic"] is True
    with pytest.raises(ValueError):
        generator_gate_summary(events.head(10), labels.head(10))
    _ = np.array([1])
