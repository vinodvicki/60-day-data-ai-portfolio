"""Committed artefacts agree with each other (no network)."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
PROCESSED = ROOT / "data" / "processed"
RAW = ROOT / "data" / "raw"


def test_data_source_provenance() -> None:
    source = json.loads((ROOT / "data" / "data_source.json").read_text())
    assert source["synthetic"] is False
    assert "CC BY 4.0" in source["licence"]
    assert source["download_rows"] == 123117
    assert len(source["download_sha256"]) == 64
    assert source["counts"]["kept_rows"] == 18262


def test_extract_parts_within_size_rule() -> None:
    parts = sorted(RAW.glob("rt_iot2022_extract_part*.csv.gz"))
    assert len(parts) == 16
    assert all(p.stat().st_size < 1_000_000 for p in parts)
    total = sum(p.stat().st_size for p in (ROOT / "data").rglob("*") if p.is_file())
    assert total < 5_000_000
    assert not (RAW / "cache_rt_iot2022.csv").exists()


def test_split_summary_totals() -> None:
    summary = pd.read_csv(PROCESSED / "split_summary.csv")
    assert int(summary["total"].sum()) == 18262
    assert int(summary["train"].sum()) == 10956
    assert int(summary["validation"].sum()) == 3651
    assert int(summary["test"].sum()) == 3655
    assert int(summary["total_rows"].sum()) == 122506
    dos = summary[summary["Attack_type"] == "DOS_SYN_Hping"].iloc[0]
    assert int(dos["total"]) == 57
    assert int(dos["total_rows"]) == 94659


def test_winner_and_threshold_from_validation(metrics: pd.DataFrame) -> None:
    validation = metrics[metrics["split"] == "validation"]
    candidates = validation[validation["model"] != "prevalence"]
    winner = candidates.sort_values(["pr_auc", "brier"], ascending=[False, True]).iloc[
        0
    ]
    assert winner["model"] == "histgb"
    assert float(winner["fpr"]) <= 0.01
    test = metrics[(metrics["model"] == "histgb") & (metrics["split"] == "test")]
    assert float(test.iloc[0]["threshold"]) == float(winner["threshold"])


def test_test_predictions_recompute_headline(
    metrics: pd.DataFrame, test_predictions: pd.DataFrame
) -> None:
    row = metrics[(metrics["model"] == "histgb") & (metrics["split"] == "test")].iloc[0]
    threshold = float(row["threshold"])
    pred = test_predictions["score"] >= threshold
    label = test_predictions["label"] == 1
    tp = int((pred & label).sum())
    fp = int((pred & ~label).sum())
    tn = int((~pred & ~label).sum())
    fn = int((~pred & label).sum())
    assert (tp, fp, tn, fn) == (1258, 21, 2370, 6)
    assert abs(tp / (tp + fp) - float(row["precision"])) < 1e-6
    assert abs(tp / (tp + fn) - float(row["recall"])) < 1e-6
    assert abs(fp / (fp + tn) - float(row["fpr"])) < 1e-6


def test_category_metrics_counts(categories: pd.DataFrame) -> None:
    assert int(categories["n_test"].sum()) == 3655
    wipro = categories[categories["category"] == "Wipro_bulb"].iloc[0]
    assert int(wipro["flagged"]) == 3
    assert int(wipro["n_test"]) == 44
    attacks = categories[categories["kind"] == "attack"]
    assert int(attacks["flagged"].sum()) == 1258


def test_sensitivities_present() -> None:
    sensitivity = pd.read_csv(PROCESSED / "sensitivity_metrics.csv")
    kinds = set(sensitivity["sensitivity"])
    assert {
        "no_window_features",
        "no_service",
        "row_weighted_test",
        "leave_one_attack_type_out",
        "leave_one_normal_device_out",
    } <= kinds
    arp = sensitivity[sensitivity["held_out"] == "ARP_poisioning"].iloc[0]
    assert float(arp["recall"]) < 0.8


def test_error_cases_match_confusion() -> None:
    errors = pd.read_csv(PROCESSED / "error_cases.csv")
    assert len(errors) == 27
    assert int((errors["error"] == "false_positive").sum()) == 21
    assert int((errors["error"] == "false_negative").sum()) == 6


def test_extract_roundtrip(tmp_path: Path) -> None:
    from src.data_pipeline import extract_frame, load_extract, write_extract

    raw = pd.DataFrame(
        {
            "id": [1, 2],
            "id.orig_p": [1000, 1001],
            "id.resp_p": [80, 53],
            "proto": ["tcp", "udp"],
            "flow_duration": [1.1234567, 0.5],
            "Attack_type": ["Thing_Speak", "NMAP_UDP_SCAN"],
        }
    )
    extract = extract_frame(raw)
    assert "id" not in extract.columns
    parts = write_extract(extract, raw_dir=tmp_path)
    assert parts and all(p.exists() for p in parts)
    loaded = load_extract(raw_dir=tmp_path)
    assert loaded["Attack_type"].tolist() == ["Thing_Speak", "NMAP_UDP_SCAN"]


def test_build_processed_toy(tmp_path: Path) -> None:
    import numpy as np

    from src.data_pipeline import build_processed

    rng = np.random.default_rng(7)
    rows = []
    for label, centre in (
        ("Thing_Speak", 0.0),
        ("MQTT_Publish", 0.2),
        ("DOS_SYN_Hping", 5.0),
        ("ARP_poisioning", 4.0),
    ):
        for i in range(150):
            rows.append(
                {
                    "proto": "tcp" if i % 3 else "udp",
                    "service": "http" if centre < 1 else "-",
                    "flow_duration": centre + rng.normal(0, 0.1),
                    "fwd_pkts_tot": centre + rng.normal(0, 0.1),
                    "bwd_pkts_tot": rng.normal(0, 0.1),
                    "flow_pkts_per_sec": centre + rng.normal(0, 0.1),
                    "flow_SYN_flag_count": centre,
                    "payload_bytes_per_second": centre * 10 + rng.normal(0, 0.1),
                    "fwd_init_window_size": 64 if centre > 1 else 1024,
                    "bwd_init_window_size": 0,
                    "fwd_last_window_size": 64 if centre > 1 else 502,
                    "Attack_type": label,
                }
            )
    summary = build_processed(pd.DataFrame(rows), out_dir=tmp_path)
    assert summary["winner"] in {"histgb", "random_forest", "logreg", "simple_logreg"}
    assert (tmp_path / "model_metrics.csv").exists()
    assert (tmp_path / "category_metrics.csv").exists()
