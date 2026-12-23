"""Pipeline tests: frozen queries, privacy allowlist, assertions (plan S7)."""

from __future__ import annotations

import re
from datetime import datetime

import pandas as pd
import pytest

from src import data_pipeline as pipeline

FETCH_LOCAL = datetime(2026, 12, 23, 9, 4, 58)


def test_twelve_frozen_queries() -> None:
    queries = pipeline.build_queries(FETCH_LOCAL)
    assert len(queries) == 12
    names = [q["name"] for q in queries]
    assert names == [
        "cohort_count",
        "agency_status",
        "agency_complaint_raw",
        "borough_complaint_raw",
        "borough_status",
        "daily_created",
        "zip_counts",
        "channel_counts",
        "agency_lookup",
        "data_quality_exact",
        "sample_count",
        "sample_rows",
    ]
    for query in queries:
        params = query["params"]
        assert params["$limit"] == "50000"
        assert "2026-11-01T00:00:00" in params["$where"]
        assert "2026-12-01T00:00:00" in params["$where"]
    sample = queries[-1]["params"]
    assert "unique_key::number % 20 = 0" in sample["$where"]
    assert sample["$order"] == "created_date ASC, unique_key ASC"
    assert "date_trunc_ymd(created_date)" in queries[5]["params"]["$select"]


def test_privacy_allowlist() -> None:
    queries = pipeline.build_queries(FETCH_LOCAL)
    for query in queries:
        select = query["params"].get("$select", "")
        for field in pipeline.EXCLUDED_FIELDS:
            if field == "due_date":
                continue  # counted in the DQ aggregate, never fetched per row
            assert not re.search(rf"\b{field}\b", select), f"{field} in {query['name']}"
    sample_select = queries[-1]["params"]["$select"]
    for field in pipeline.SAMPLE_FETCH_FIELDS:
        assert field in sample_select
    assert "due_date" not in sample_select
    for field in pipeline.EXCLUDED_FIELDS:
        assert field not in pipeline.SAMPLE_COLUMNS
    assert pipeline.SAMPLE_COLUMNS[-2:] == ["latitude_r3", "longitude_r3"]


def test_null_field_record_building() -> None:
    rows = [
        {"unique_key": "100", "agency": "NYPD"},
        {"unique_key": "120", "agency": "HPD", "closed_date": "2026-11-05"},
    ]
    frame = pipeline.records_frame(rows, ["unique_key", "agency", "closed_date"])
    assert list(frame.columns) == ["unique_key", "agency", "closed_date"]
    assert pd.isna(frame.loc[0, "closed_date"])
    assert frame.loc[1, "closed_date"] == "2026-11-05"


def test_assertion_helpers_raise() -> None:
    pipeline.assert_group_sum("ok", 100, 100)
    with pytest.raises(AssertionError, match="sums to"):
        pipeline.assert_group_sum("bad", 99, 100)
    sample = pd.DataFrame({column: [None] * 2 for column in pipeline.SAMPLE_COLUMNS})
    sample["unique_key"] = [100, 120]
    sample["created_date"] = ["2026-11-01T00:00:00", "2026-11-02T00:00:00"]
    sample["latitude_r3"] = [40.721, None]
    sample["longitude_r3"] = [-73.991, None]
    pipeline.assert_sample(sample, 2, 40)
    with pytest.raises(AssertionError, match="sample rows fetched"):
        pipeline.assert_sample(sample, 3, 40)
    bad = sample.copy()
    bad.loc[0, "unique_key"] = 101
    with pytest.raises(AssertionError, match="% 20"):
        pipeline.assert_sample(bad, 2, 40)


def test_sample_frame_rounding_and_zip_text() -> None:
    rows = [
        {
            "unique_key": "100",
            "created_date": "2026-11-01T01:00:00.000",
            "agency": "NYPD",
            "complaint_type": "Noise",
            "incident_zip": "00083",
            "borough": "BROOKLYN",
            "status": "Closed",
            "open_data_channel_type": "ONLINE",
            "latitude": "40.721234567",
            "longitude": "-73.991234567",
        }
    ]
    frame = pipeline.sample_frame(rows)
    assert list(frame.columns) == pipeline.SAMPLE_COLUMNS
    assert float(frame.loc[0, "latitude_r3"]) == pytest.approx(40.721)
    assert float(frame.loc[0, "longitude_r3"]) == pytest.approx(-73.991)
    assert frame.loc[0, "incident_zip"] == "00083"  # ZIP kept as text
    assert "latitude" not in frame.columns  # raw precision dropped


def test_agency_name_variant_resolution() -> None:
    lookup = pd.DataFrame(
        {
            "agency": ["HPD", "HPD", "NYPD"],
            "agency_name": ["Housing", "Housing Dept", "Police"],
            "n": [10, 90, 50],
        }
    )
    picked, variants = pipeline.resolve_agency_names(lookup)
    assert variants == 1
    assert picked.set_index("agency").loc["HPD", "agency_name"] == "Housing Dept"
    tie = pd.DataFrame(
        {"agency": ["HPD", "HPD"], "agency_name": ["B", "A"], "n": [5, 5]}
    )
    picked_tie, _ = pipeline.resolve_agency_names(tie)
    assert picked_tie.loc[0, "agency_name"] == "A"
