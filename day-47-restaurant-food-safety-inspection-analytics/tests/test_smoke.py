"""Smoke tests: schemas, sizes, gitignore, app import (plan section 7)."""

from __future__ import annotations

import gzip
import importlib
import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
PROCESSED = ROOT / "data" / "processed"
RAW = ROOT / "data" / "raw"

EXPECTED_PROCESSED = {
    "monthly_trend.csv": [
        "month",
        "citation_rows",
        "distinct_camis",
        "citations_per_camis",
        "trailing_3m_mean_rows",
        "sample_inspections",
    ],
    "inspection_type_summary.csv": [
        "inspection_type",
        "inspection_type_group",
        "citation_rows",
        "score_present_share",
        "grade_present_share",
    ],
    "grade_distribution.csv": [
        "inspection_type_group",
        "grade",
        "inspections",
        "denominator_all",
        "share_of_all",
        "denominator_graded",
        "share_of_graded",
    ],
    "score_distribution.csv": [
        "inspection_type_group",
        "median_score",
        "p25_score",
        "p75_score",
        "band_0_13_share",
        "band_28_plus_share",
    ],
    "monthly_grade_mix.csv": [
        "month",
        "sample_inspections",
        "pending_ungraded_share",
        "grade_a_share_of_graded",
    ],
    "critical_summary.csv": [
        "grain",
        "slice_type",
        "slice",
        "critical_n",
        "denominator",
        "critical_share",
    ],
    "violation_summary.csv": [
        "rank",
        "violation_code",
        "violation_description",
        "citation_rows",
        "modal_critical_flag",
    ],
    "repeat_summary.csv": [
        "scope",
        "stratum",
        "establishments_denominator",
        "repeat_share",
        "se_floor",
        "repeat_citation_share",
    ],
    "repeat_by_code.csv": [
        "violation_code",
        "exact_citation_rows",
        "sample_establishments_with_code",
        "repeat_rate",
        "suppression_flag",
    ],
    "reinspection_intervals.csv": [
        "cohort",
        "subset",
        "index_inspections",
        "observed_pairs",
        "censored_n",
        "within_30d_share",
        "within_60d_share",
        "median_days",
    ],
    "borough_summary.csv": [
        "boro",
        "citation_rows",
        "distinct_camis",
        "citations_per_camis",
        "critical_share",
        "a_share_of_graded",
        "pending_ungraded_share",
    ],
    "cuisine_summary.csv": [
        "cuisine_description",
        "display_group",
        "citation_rows",
        "distinct_camis",
    ],
    "zip_summary.csv": ["rank", "zipcode", "citation_rows", "distinct_camis"],
    "closures_summary.csv": [
        "slice_type",
        "month",
        "sample_inspections",
        "closed_by_dohmh_n",
        "closure_action_share",
    ],
    "sample_validation.csv": [
        "dimension",
        "group",
        "exact_n",
        "exact_share",
        "sample_n",
        "sample_share",
        "abs_diff_pp",
    ],
    "data_quality.csv": ["metric", "value", "denominator", "share", "grain"],
    "action_mapping.csv": [
        "mapping_rule",
        "action_category",
        "exact_citation_rows",
        "sample_inspections",
    ],
}
EXPECTED_RAW = [
    "monthly_counts.csv",
    "borough_counts.csv",
    "borough_critical.csv",
    "inspection_type_counts.csv",
    "grade_row_counts.csv",
    "critical_flag_counts.csv",
    "action_counts.csv",
    "violation_code_counts.csv",
    "violation_lookup.csv",
    "cuisine_counts.csv",
    "zip_counts.csv",
    "month_critical.csv",
    "month_inspection_type.csv",
    "nyc_restaurant_inspections_sample.csv.gz",
]
EXCLUDED = [
    "dba",
    "building",
    "street",
    "phone",
    "latitude",
    "longitude",
    "location",
    "bin",
    "bbl",
    "nta",
    "census_tract",
    "community_board",
    "council_district",
    "record_date",
]


def test_processed_schemas() -> None:
    assert sorted(p.name for p in PROCESSED.glob("*.csv")) == sorted(EXPECTED_PROCESSED)
    for filename, columns in EXPECTED_PROCESSED.items():
        frame = pd.read_csv(PROCESSED / filename, nrows=2)
        for column in columns:
            assert column in frame.columns, f"{filename} missing {column}"
    inspections = pd.read_csv(PROCESSED / "inspections_sample.csv.gz", nrows=2)
    for column in [
        "camis",
        "inspection_date",
        "inspection_type_group",
        "score",
        "grade",
        "action_category",
        "n_citation_rows",
        "has_critical",
        "has_field_conflict",
    ]:
        assert column in inspections.columns


def test_raw_files_and_sizes() -> None:
    assert sorted(p.name for p in RAW.iterdir()) == sorted(EXPECTED_RAW)
    total = 0
    for path in (ROOT / "data").rglob("*"):
        if path.is_file():
            assert path.stat().st_size < 1_000_000, f"{path} >= 1 MB"
            total += path.stat().st_size
    assert total < 5_000_000


def test_sample_header_privacy() -> None:
    with gzip.open(RAW / "nyc_restaurant_inspections_sample.csv.gz", "rt") as handle:
        header = handle.readline().strip().split(",")
    for field in EXCLUDED:
        assert field not in header
    assert "action" not in header  # only action_category is committed
    assert header[-1] == "source_row"


def test_data_source_provenance() -> None:
    source = json.loads((ROOT / "data" / "data_source.json").read_text())
    assert source["synthetic"] is False
    assert source["dataset_id"] == "43nn-pn8j"
    assert len(source["queries"]) == 18
    assert source["window_rows"] > 0
    assert 0.09 <= source["sample_row_share"] <= 0.11
    assert 0.09 <= source["sample_establishment_share"] <= 0.11
    assert "Local Law 11" in source["licence_note"]


def test_gitignore_does_not_exclude_data() -> None:
    lines = (ROOT / ".gitignore").read_text().splitlines()
    assert not any("data/" in line for line in lines)


def test_requirements_pinned_and_identical() -> None:
    root_req = (ROOT / "requirements.txt").read_text()
    src_req = (ROOT / "src" / "requirements.txt").read_text()
    assert root_req == src_req
    for line in root_req.splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            assert "==" in line, f"unpinned requirement: {line}"


def test_charts_exactly_five() -> None:
    charts = sorted(p.name for p in (ROOT / "outputs" / "charts").glob("*.png"))
    assert charts == [
        "01_monthly_trend.png",
        "02_grade_score_by_inspection_type.png",
        "03_critical_violations.png",
        "04_repeat_violations.png",
        "05_reinspection_and_closures.png",
    ]


def test_app_imports_without_side_effects() -> None:
    module = importlib.import_module("src.app")
    assert hasattr(module, "main")
    assert hasattr(module, "filter_inspections")
    assert hasattr(module, "explorer_aggregates")
