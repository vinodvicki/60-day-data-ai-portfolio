"""Schema assertions, route fallback, cleaning, outputs (plan §2, §5-6)."""

from __future__ import annotations

import io
import zipfile
from pathlib import Path

import pandas as pd
import pytest

from src.data_pipeline import (
    KAGGLE_URL,
    S3_URL,
    TABLE_NAMES,
    PipelineConfig,
    assert_schema,
    build_tables,
    download_raw,
    prepare_corpus,
    write_tables,
)


def test_schema_assertions_raise(synthetic_df: pd.DataFrame) -> None:
    assert_schema(synthetic_df, expected_rows=120)
    with pytest.raises(ValueError, match="row count"):
        assert_schema(synthetic_df, expected_rows=23486)
    with pytest.raises(ValueError, match="missing columns"):
        assert_schema(synthetic_df.drop(columns=["Rating"]), expected_rows=None)
    bad_rating = synthetic_df.copy()
    bad_rating.loc[0, "Rating"] = 9
    with pytest.raises(ValueError, match="Rating"):
        assert_schema(bad_rating, expected_rows=None)
    bad_recommended = synthetic_df.copy()
    bad_recommended.loc[0, "Recommended IND"] = 3
    with pytest.raises(ValueError, match="Recommended"):
        assert_schema(bad_recommended, expected_rows=None)
    mostly_empty = synthetic_df.copy()
    mostly_empty["Review Text"] = ""
    with pytest.raises(ValueError, match="empty review text"):
        assert_schema(mostly_empty, expected_rows=None)


def test_route_fallback_only_on_transport_failure() -> None:
    calls: list[str] = []

    def failing_s3(url: str) -> bytes:
        calls.append(url)
        if url == S3_URL:
            raise ConnectionError("s3 down")
        return b"a,b\n1,2\n"

    record = download_raw(transport=failing_s3, sleep=lambda _: None)
    assert record.route == "kaggle_endpoint"
    assert calls == [S3_URL, S3_URL, S3_URL, KAGGLE_URL]


def test_kaggle_zip_member_extracted() -> None:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("Womens Clothing E-Commerce Reviews.csv", "a,b\n1,2\n")
    payload = buffer.getvalue()

    def transport(url: str) -> bytes:
        if url == S3_URL:
            raise ConnectionError("s3 down")
        return payload

    record = download_raw(transport=transport, sleep=lambda _: None)
    assert record.zip_member == "Womens Clothing E-Commerce Reviews.csv"
    assert record.raw_bytes == b"a,b\n1,2\n"


def test_both_routes_fail_stop_and_report() -> None:
    def transport(url: str) -> bytes:
        raise ConnectionError("down")

    with pytest.raises(RuntimeError, match="Stop and report"):
        download_raw(transport=transport, sleep=lambda _: None)


def test_cleaning_counts_and_normalisation(synthetic_df: pd.DataFrame) -> None:
    corpus = prepare_corpus(synthetic_df)
    assert len(corpus) == 118  # two empty texts excluded
    assert "Unknown" in set(corpus["department"])
    assert "Intimates" in set(corpus["department"])  # Initmates remapped
    assert "Initmates" not in set(corpus["department"])


def test_processed_outputs_columns_and_caps(
    synthetic_df: pd.DataFrame, small_config: PipelineConfig, tmp_path: Path
) -> None:
    tables, meta = build_tables(synthetic_df, small_config)
    assert sorted(tables) == sorted(TABLE_NAMES)
    assert len(tables) == 15
    examples = tables["example_reviews"]
    assert len(examples) <= 36
    assert examples["review_text_truncated"].str.len().max() <= 240
    assert examples["title_truncated"].str.len().max() <= 80
    assert "age" not in examples.columns
    assert "clothing_id" not in examples.columns
    assert meta["corpus_n"] == 118
    written = write_tables(tables, tmp_path)
    assert len(written) == 15
    for path in written:
        assert path.stat().st_size > 0
        text = path.read_text(encoding="utf-8")
        assert "_version" not in text
