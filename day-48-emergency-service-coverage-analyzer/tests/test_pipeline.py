"""Pipeline tests: frozen queries, assertions, classification (offline)."""

from __future__ import annotations

from typing import Any

import pytest
from conftest import make_station

from src import data_pipeline as pipeline


def test_six_frozen_queries() -> None:
    queries = pipeline.build_queries()
    assert len(queries) == 6
    assert [q["dataset"] for q in queries] == [
        "ji82-xba5",
        "ji82-xba5",
        "pri4-ifjk",
        "pri4-ifjk",
        "hc8x-tcnd",
        "hc8x-tcnd",
    ]
    for query in queries:
        assert query["params"]["$limit"] == "50000"
    station_select = queries[1]["params"]["$select"]
    assert station_select.split(",") == pipeline.STATION_FIELDS
    for factype in pipeline.FACTYPES:
        assert f"'{factype}'" in queries[0]["params"]["$where"]
    assert queries[1]["params"]["$order"] == "uid ASC"
    assert queries[3]["params"]["$order"] == "modzcta ASC"
    assert queries[4]["params"]["$group"] == "borough"


def test_no_excluded_field_anywhere() -> None:
    for query in pipeline.build_queries():
        select = query["params"].get("$select", "")
        for field in pipeline.EXCLUDED_FIELDS + ["geometry"]:
            assert field not in select.split(",")
    for field in pipeline.EXCLUDED_FIELDS:
        assert field not in pipeline.STATION_FIELDS
        assert field not in pipeline.AREA_FIELDS


def test_null_field_record_building() -> None:
    records = pipeline.build_records([{"uid": "a"}], ["uid", "zipcode", "nta2020"])
    assert records == [{"uid": "a", "zipcode": None, "nta2020": None}]


def test_assertion_helpers() -> None:
    pipeline.assert_count_match(5, 5, "x")
    with pytest.raises(ValueError):
        pipeline.assert_count_match(4, 5, "x")
    with pytest.raises(ValueError):
        pipeline.assert_distinct(["a", "a"], "uid")
    with pytest.raises(ValueError):
        pipeline.assert_distinct(["a", None], "uid")
    with pytest.raises(ValueError):
        pipeline.assert_in_bbox(0.0, 0.0, "null island")
    pipeline.assert_in_bbox(40.75, -73.98, "nyc")
    assert pipeline.parse_population("1234", "a") == 1234
    with pytest.raises(ValueError):
        pipeline.parse_population("12.5", "a")
    with pytest.raises(ValueError):
        pipeline.parse_population(-1, "a")


def test_layer_classification() -> None:
    assert pipeline.classify_layer("FIREHOUSE") == "fire"
    assert pipeline.classify_layer("AMBULANCE STATION") == "ems"
    assert pipeline.classify_layer("EMERGENCY MEDICAL STATION") == "excluded"
    assert pipeline.classify_layer("EMERGENCY MEDICL STN") == "excluded"
    with pytest.raises(ValueError):
        pipeline.classify_layer("LIBRARY")


def test_geometry_branch_gate() -> None:
    assert pipeline.geometry_branch(949_999) == "A"
    assert pipeline.geometry_branch(950_000) == "B"


def test_prepare_stations_text_keys_and_quantisation() -> None:
    rows: list[dict[str, Any]] = [
        {
            "uid": "u1",
            "facname": "ENGINE 1",
            "factype": "FIREHOUSE",
            "facsubgrp": None,
            "boro": "MANHATTAN",
            "zipcode": 10001,
            "latitude": "40.7500004",
            "longitude": "-73.9800004",
            "nta2020": "MN0101",
            "opabbrev": "FDNY",
            "opname": "Fire Department",
        },
        {
            "uid": "u2",
            "facname": "EMS 1",
            "factype": "AMBULANCE STATION",
            "boro": "MANHATTAN",
            "latitude": 40.76,
            "longitude": -73.97,
        },
    ]
    stations = pipeline.prepare_stations(rows)
    assert stations[0]["zipcode"] == "10001"  # kept as text
    assert stations[0]["latitude"] == 40.75  # quantised to 6 dp
    assert stations[1]["zipcode"] is None  # omitted null field
    with pytest.raises(ValueError):
        pipeline.prepare_stations(rows + [dict(rows[0])])  # duplicate uid


def test_fdny_validation_match_mismatch_unavailable() -> None:
    stations = [make_station("f1", "fire", boro="BRONX")]
    match = pipeline.fdny_validation_result(
        [{"borough": "Bronx", "n": "1"}], 1, stations
    )
    assert match["status"] == "match" and match["match"] is True
    mismatch = pipeline.fdny_validation_result(
        [{"borough": "Bronx", "n": "2"}], 2, stations
    )
    assert mismatch["status"] == "mismatch" and mismatch["match"] is False
    bad_sum = pipeline.fdny_validation_result(
        [{"borough": "Bronx", "n": "1"}], 5, stations
    )
    assert bad_sum["status"] == "unavailable"
    unavailable = pipeline.fdny_validation_result(None, None, stations, "HTTP 500")
    assert unavailable["status"] == "unavailable"
    assert unavailable["error"] == "HTTP 500"
