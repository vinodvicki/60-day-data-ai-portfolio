"""Offline determinism: fixture always, full rebuild where raw exists."""

from __future__ import annotations

import hashlib
from pathlib import Path

import pandas as pd
import pytest

from src.data_pipeline import (
    DATA_SOURCE_JSON,
    PROCESSED_DIR,
    RAW_PATH,
    TABLE_NAMES,
    PipelineConfig,
    build_tables,
    run,
    write_tables,
)


def _hashes(directory: Path) -> dict[str, str]:
    return {
        name: hashlib.sha256((directory / f"{name}.csv").read_bytes()).hexdigest()
        for name in TABLE_NAMES
    }


def test_fixture_determinism_byte_identical(
    synthetic_df: pd.DataFrame, small_config: PipelineConfig, tmp_path: Path
) -> None:
    first, _ = build_tables(synthetic_df, small_config)
    second, _ = build_tables(synthetic_df, small_config)
    write_tables(first, tmp_path / "a")
    write_tables(second, tmp_path / "b")
    assert _hashes(tmp_path / "a") == _hashes(tmp_path / "b")


def test_offline_never_clobbers_data_source(tmp_path: Path) -> None:
    raw = tmp_path / "raw.csv"
    raw.write_text("placeholder", encoding="utf-8")
    source = tmp_path / "data_source.json"
    source.write_text('{"download_route": "aws_s3_mirror"}', encoding="utf-8")
    with pytest.raises(ValueError):
        # Placeholder raw fails schema assertions; the point is that the
        # offline path must not rewrite data_source.json on the way.
        run(
            mode="offline",
            raw_path=raw,
            processed_dir=tmp_path / "processed",
            data_source_path=source,
            config=PipelineConfig(expected_rows=None),
        )
    assert source.read_text(encoding="utf-8") == '{"download_route": "aws_s3_mirror"}'


@pytest.mark.skipif(
    not RAW_PATH.exists(),
    reason="raw CSV is gitignored and absent (fresh CI); offline rebuild "
    "byte-compare runs where the raw file exists (plan difference 10)",
)
def test_full_offline_rebuild_byte_identical(tmp_path: Path) -> None:
    before_source = DATA_SOURCE_JSON.read_bytes()
    run(mode="offline", processed_dir=tmp_path / "processed")
    assert _hashes(tmp_path / "processed") == _hashes(PROCESSED_DIR)
    assert DATA_SOURCE_JSON.read_bytes() == before_source
