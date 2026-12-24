"""Pipeline tests: frozen queries, privacy allowlist, assertions."""

from __future__ import annotations

import pandas as pd
import pytest

from src import data_pipeline as pipeline


def test_eighteen_frozen_queries() -> None:
    queries = pipeline.build_queries()
    assert len(queries) == 18
    names = [q["name"] for q in queries]
    assert names[0] == "window_count"
    assert names[-1] == "sample_rows"
    for query in queries:
        assert query["params"]["$limit"] == "50000"
    window_queries = [
        q for q in queries if q["name"] not in ("sentinel_count", "record_date_max")
    ]
    for query in window_queries:
        assert "2025-01-01T00:00:00" in query["params"]["$where"]
        assert "2026-12-01T00:00:00" in query["params"]["$where"]
    sample_count = next(q for q in queries if q["name"] == "sample_count")
    assert "camis::number % 10 = 0" in sample_count["params"]["$where"]
    sample_rows = next(q for q in queries if q["name"] == "sample_rows")
    assert "camis::number % 10 = 0" in sample_rows["params"]["$where"]
    assert sample_rows["params"]["$order"] == (
        "inspection_date ASC, camis ASC, inspection_type ASC, " "violation_code ASC"
    )
    group_queries = [q for q in queries if "$group" in q["params"]]
    assert len(group_queries) == 13  # queries 2-14
    for query in group_queries:
        assert "$order" in query["params"]


def test_privacy_allowlist() -> None:
    queries = pipeline.build_queries()
    for query in queries:
        select = query["params"].get("$select", "")
        for field in pipeline.EXCLUDED_FIELDS:
            if field == "record_date":
                continue  # only max(record_date) provenance is allowed
            assert field not in select, f"{field} in {query['name']} $select"
    record_query = next(q for q in queries if q["name"] == "record_date_max")
    assert record_query["params"]["$select"] == "max(record_date) as record_date_max"
    for field in pipeline.EXCLUDED_FIELDS:
        assert field not in pipeline.SAMPLE_COLUMNS
        assert field not in pipeline.SAMPLE_FETCH_FIELDS
    assert "action" in pipeline.SAMPLE_FETCH_FIELDS
    assert "action" not in pipeline.SAMPLE_COLUMNS  # mapped before write
    assert "action_category" in pipeline.SAMPLE_COLUMNS
    assert "source_row" in pipeline.SAMPLE_COLUMNS


def test_records_frame_null_fields() -> None:
    rows = [{"camis": "50000010"}, {"camis": "50000020", "grade": "A"}]
    frame = pipeline.records_frame(rows, ["camis", "grade", "score"])
    assert list(frame.columns) == ["camis", "grade", "score"]
    assert pd.isna(frame.iloc[0]["grade"])
    assert frame.iloc[1]["grade"] == "A"


def test_sample_frame_maps_action_and_source_row() -> None:
    rows = [
        {
            "camis": "50000010",
            "boro": "Queens",
            "zipcode": "11101",
            "cuisine_description": "American",
            "inspection_date": "2025-06-15T00:00:00.000",
            "inspection_type": "Cycle Inspection / Initial Inspection",
            "action": "Establishment Closed by DOHMH. Violations were cited.",
            "violation_code": "06C",
            "critical_flag": "Critical",
            "score": "20",
            "grade": None,
            "grade_date": None,
        },
        {
            "camis": "50000020",
            "inspection_date": "2025-06-16T00:00:00.000",
            "action": None,
        },
    ]
    frame = pipeline.sample_frame(rows)
    assert list(frame.columns) == pipeline.SAMPLE_COLUMNS
    assert list(frame["source_row"]) == [0, 1]
    assert frame.iloc[0]["action_category"] == "closed_by_dohmh"
    assert frame.iloc[1]["action_category"] == "other"
    assert frame.iloc[0]["inspection_date"] == "2025-06-15"
    assert isinstance(frame.iloc[0]["camis"], str)
    assert isinstance(frame.iloc[0]["zipcode"], str)
    assert float(frame.iloc[0]["score"]) == 20.0


def test_assert_group_sum() -> None:
    pipeline.assert_group_sum("ok", 100, 100)
    with pytest.raises(AssertionError, match="sums to 99"):
        pipeline.assert_group_sum("bad", 99, 100)


def _sample_rows(n_establishments: int = 10) -> list[dict[str, object]]:
    return [
        {
            "camis": f"5000{i:03d}0",
            "inspection_date": "2025-06-15T00:00:00.000",
            "action": "Violations were cited in the following area(s).",
        }
        for i in range(n_establishments)
    ]


def test_assert_sample_passes() -> None:
    frame = pipeline.sample_frame(_sample_rows(10))
    pipeline.assert_sample(frame, 10, 10, 100, 100)


def test_assert_sample_count_mismatch() -> None:
    frame = pipeline.sample_frame(_sample_rows(10))
    with pytest.raises(AssertionError, match="sample rows fetched"):
        pipeline.assert_sample(frame, 11, 10, 100, 100)


def test_assert_sample_share_outside_band() -> None:
    frame = pipeline.sample_frame(_sample_rows(10))
    with pytest.raises(AssertionError, match="row share"):
        pipeline.assert_sample(frame, 10, 10, 1000, 100)


def test_assert_sample_modulo() -> None:
    rows = _sample_rows(10)
    rows[0]["camis"] = "50000011"  # not divisible by 10
    frame = pipeline.sample_frame(rows)
    with pytest.raises(AssertionError, match="camis % 10"):
        pipeline.assert_sample(frame, 10, 10, 100, 100)
