"""Smoke tests: schemas, sizes, gitignore, app import (plan S7)."""

from __future__ import annotations

import importlib
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
PROCESSED = ROOT / "data" / "processed"
RAW = ROOT / "data" / "raw"

EXPECTED_PROCESSED = {
    "agency_summary.csv": [
        "agency",
        "agency_name",
        "cohort_n",
        "share",
        "closed_n",
        "backlog_n",
        "pct_still_open",
    ],
    "agency_sample_metrics.csv": [
        "agency",
        "sampled_n",
        "valid_closed_n",
        "median_response_days",
        "p90_response_days",
    ],
    "complaint_summary.csv": [
        "rank",
        "complaint_key",
        "complaint_type",
        "cohort_n",
        "share",
        "raw_variant_count",
    ],
    "complaint_mapping.csv": [
        "complaint_type_raw",
        "complaint_key",
        "display_label",
        "cohort_n",
    ],
    "agency_top_complaints.csv": [
        "agency",
        "rank",
        "complaint_type",
        "cohort_n",
        "share_of_agency",
    ],
    "borough_summary.csv": [
        "borough",
        "cohort_n",
        "share",
        "closed_n",
        "backlog_n",
        "pct_still_open",
    ],
    "borough_top_complaints.csv": [
        "borough",
        "rank",
        "complaint_type",
        "cohort_n",
        "share_of_borough",
    ],
    "zip_summary.csv": ["rank", "incident_zip", "cohort_n", "share"],
    "daily_trend.csv": ["date", "weekday", "cohort_n", "share", "trailing_7d_mean"],
    "channel_summary.csv": ["channel", "cohort_n", "share"],
    "closure_thresholds.csv": [
        "group_type",
        "group",
        "sampled_n",
        "share_1d",
        "share_14d",
        "share_30d_subset",
    ],
    "backlog_age_by_agency.csv": [
        "agency",
        "exact_backlog_n",
        "sampled_backlog_n",
        "bucket_le30_share",
    ],
    "grid_cells.csv": ["lat_cell", "lon_cell", "sampled_n", "approx_cohort_n"],
    "sample_validation.csv": [
        "dimension",
        "group",
        "exact_n",
        "exact_share",
        "sampled_n",
        "sample_share",
        "abs_diff_pp",
    ],
    "data_quality.csv": ["check", "source", "count", "share", "note"],
}
EXPECTED_RAW = [
    "agency_status.csv",
    "agency_complaint_raw.csv",
    "borough_complaint_raw.csv",
    "borough_status.csv",
    "daily_created.csv",
    "zip_counts.csv",
    "channel_counts.csv",
    "agency_lookup.csv",
    "nyc311_nov2026_sample.csv.gz",
]


def test_processed_schemas() -> None:
    assert sorted(p.name for p in PROCESSED.glob("*.csv")) == sorted(EXPECTED_PROCESSED)
    for filename, columns in EXPECTED_PROCESSED.items():
        frame = pd.read_csv(PROCESSED / filename, nrows=2)
        for column in columns:
            assert column in frame.columns, f"{filename} missing {column}"


def test_raw_files_and_sizes() -> None:
    assert sorted(p.name for p in RAW.iterdir()) == sorted(EXPECTED_RAW)
    total = 0
    for path in (ROOT / "data").rglob("*"):
        if path.is_file():
            assert path.stat().st_size < 1_000_000, path
            total += path.stat().st_size
    assert total < 5_000_000


def test_data_source_provenance() -> None:
    source = json.loads((ROOT / "data" / "data_source.json").read_text())
    assert source["dataset_id"] == "erm2-nwe9"
    assert source["synthetic"] is False
    assert source["cohort_rows"] == 332631
    assert source["sample_rows"] == 16621
    assert 0.045 <= source["sample_share"] <= 0.055
    assert len(source["queries"]) == 12
    assert source["coordinate_rounding_dp"] == 3
    for field in ("incident_address", "street_name", "bbl", "location"):
        assert field in source["fields_excluded_privacy"]
        assert field not in source["fields_fetched"]


def test_sample_privacy_columns() -> None:
    sample = pd.read_csv(RAW / "nyc311_nov2026_sample.csv.gz", nrows=5)
    assert list(sample.columns) == [
        "unique_key",
        "created_date",
        "closed_date",
        "agency",
        "complaint_type",
        "descriptor",
        "location_type",
        "incident_zip",
        "borough",
        "status",
        "open_data_channel_type",
        "latitude_r3",
        "longitude_r3",
    ]


def test_gitignore_has_no_data_pattern() -> None:
    lines = [
        line.strip()
        for line in (ROOT / ".gitignore").read_text().splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    assert not any("data/" in line or line == "data" for line in lines)


def test_app_imports_without_side_effects() -> None:
    app = importlib.import_module("src.app")
    assert callable(app.main)
    assert callable(app.filter_sample)
    sample = app.load_sample()
    filtered = app.filter_sample(sample, "HPD", "All", "All", "All", "All", [])
    assert 0 < len(filtered) < len(sample)
    assert set(filtered["agency"]) == {"HPD"}


def test_validation_gate() -> None:
    validation = pd.read_csv(PROCESSED / "sample_validation.csv")
    assert float(validation["abs_diff_pp"].max()) <= 1.0
