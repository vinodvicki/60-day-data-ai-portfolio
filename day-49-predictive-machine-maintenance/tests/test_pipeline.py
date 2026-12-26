"""Assertion helpers, discrepancy counters and provenance fields."""

from __future__ import annotations

import io
import zipfile
from typing import Self

import pandas as pd
import pytest
from conftest import RAW, make_frame, make_row

from src import data_pipeline


def committed() -> pd.DataFrame:
    return data_pipeline.load_frame((RAW / "ai4i2020.csv").read_bytes())


def test_assertions_pass_on_committed() -> None:
    data_pipeline.assert_dataset(committed())


@pytest.mark.parametrize(
    "mutate",
    [
        lambda df: df.drop(columns=["RNF"]),
        lambda df: df.iloc[:-1],
        lambda df: df.assign(**{"Torque [Nm]": [None] * len(df)}),
        lambda df: df.assign(UDI=[1] * len(df)),
        lambda df: df.assign(**{"Product ID": ["X1"] * len(df)}),
        lambda df: df.assign(RNF=[2] * len(df)),
        lambda df: df.assign(**{"Machine failure": [0] * len(df)}),
        lambda df: df.assign(HDF=[0] * len(df)),
        lambda df: df.assign(Type=["L"] * len(df)),
    ],
)
def test_assertions_raise(mutate: object) -> None:
    df = mutate(committed())  # type: ignore[operator]
    with pytest.raises(ValueError):
        data_pipeline.assert_dataset(df)


def test_discrepancy_counters_fixture() -> None:
    rows = [
        make_row(UDI=1, **{"Machine failure": 1}),  # failure, no mode
        make_row(UDI=2, RNF=1),  # mode, not failure
        make_row(UDI=3, **{"Machine failure": 1, "HDF": 1, "PWF": 1}),
        make_row(UDI=4),
    ]
    disc = data_pipeline.discrepancy_counts(pd.DataFrame(rows))
    assert disc["failures_with_no_mode"] == 1
    assert disc["mode_flag_but_not_failure"] == 1
    assert disc["per_mode_flag_but_not_failure"]["RNF"] == 1
    assert disc["rows_with_multiple_modes"] == 1
    assert disc["mode_positives_sum"] == 3


def test_extract_csv_and_source_record() -> None:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("ai4i2020.csv", b"a,b\n1,2\n")
    assert data_pipeline.extract_csv(buffer.getvalue()) == b"a,b\n1,2\n"
    with pytest.raises(ValueError):
        data_pipeline.extract_csv(_zip_without_csv())
    df = committed()
    record = data_pipeline.source_record(df, 123, b"x", "2026-12-26T00:00:00Z")
    assert record["download_url"] == data_pipeline.DOWNLOAD_URL
    assert record["dataset"]["licence"] == "CC BY 4.0"
    assert record["dataset"]["synthetic"] is True
    assert record["synthetic"] is False  # no local fallback data
    assert record["rule_column_match"] == {"HDF": True, "PWF": True, "OSF": True}
    assert record["counts"]["failure_positives"] == 339


def _zip_without_csv() -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("other.txt", b"hi")
    return buffer.getvalue()


def test_data_quality_and_class_tables() -> None:
    df = committed()
    quality = data_pipeline.data_quality_table(df)
    checks = dict(zip(quality["check"], quality["value"], strict=True))
    assert checks["machine_failure_positives"] == "339"
    assert checks["failures_with_no_mode"] == "9"
    assert checks["mode_flag_but_not_failure"] == "18"
    assert checks["rule_column_match_HDF"] == "true"
    summary = data_pipeline.class_and_type_table(df)
    assert list(summary["Type"]) == ["L", "M", "H", "ALL"]
    assert summary.loc[3, "failures"] == 339


def test_fetch_mocked_no_network(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeResponse:
        def __enter__(self) -> Self:
            return self

        def __exit__(self, *args: object) -> None:
            return None

        def read(self) -> bytes:
            return b"zip-bytes"

    monkeypatch.setattr(
        data_pipeline.urllib.request, "urlopen", lambda req, timeout: FakeResponse()
    )
    assert data_pipeline.fetch_zip() == b"zip-bytes"
    frame = make_frame(10)
    assert len(frame) == 10
