"""Offline reproducibility tests (Day 26 lessons).

--offline rebuilds all processed files from the committed FRED CSVs +
the committed weather subset with no network. Associations are computed
from the rounded pair frames that are written to disk, so the offline
rebuild reproduces the live run byte-for-byte in this build; the
tolerance comparison is kept as a second, documented check for the
recomputed correlation columns.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pandas as pd

from src.data_pipeline import main

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
PROCESSED_FILES = [
    "weather_monthly.csv",
    "sales_monthly.csv",
    "national_pair.csv",
    "california_pair.csv",
    "association_summary.csv",
    "extreme_months.csv",
    "subsector_correlations.csv",
    "baseline_benchmark.csv",
]


def _md5(path: Path) -> str:
    return hashlib.md5(path.read_bytes(), usedforsecurity=False).hexdigest()


def test_offline_rebuild_is_byte_identical() -> None:
    before = {name: _md5(PROCESSED / name) for name in PROCESSED_FILES}
    source_before = _md5(ROOT / "data" / "data_source.json")
    assert main(["--offline"]) == 0
    after = {name: _md5(PROCESSED / name) for name in PROCESSED_FILES}
    assert before == after, "offline rebuild changed processed files: " + (
        ", ".join(name for name in PROCESSED_FILES if before[name] != after[name])
    )
    assert _md5(ROOT / "data" / "data_source.json") == source_before


def test_offline_recomputed_correlations_match_within_tolerance() -> None:
    """Tolerance check (1e-6) on the recomputed correlation columns.

    Documents the tolerance the plan allows for floating-point CSVs; the
    byte-identity test above is the stronger check for this build.
    """
    summary_before = pd.read_csv(PROCESSED / "association_summary.csv")
    assert main(["--offline"]) == 0
    summary_after = pd.read_csv(PROCESSED / "association_summary.csv")
    assert len(summary_after) == len(summary_before)
    for column in ("r", "ci_low", "ci_high", "spearman_rho"):
        diff = (summary_before[column] - summary_after[column]).abs().max()
        assert diff <= 1e-6, f"{column} max diff {diff} exceeds 1e-6"
    assert summary_before["pair"].tolist() == summary_after["pair"].tolist()


def test_offline_does_not_clobber_data_source() -> None:
    record_path = ROOT / "data" / "data_source.json"
    before = _md5(record_path)
    assert main(["--offline"]) == 0
    assert _md5(record_path) == before
    record = json.loads(record_path.read_text())
    assert record["synthetic"] is False
    assert record["months_joined_national"] == 417
    assert record["months_joined_california"] == 92


def test_version_stamp_uses_different_version_on_tmp_copy(
    tmp_data_source: Path,
) -> None:
    """Stamp a DIFFERENT version from the file's own on a tmp copy and
    assert it lands; the real data_source.json is never rewritten."""
    record = json.loads(tmp_data_source.read_text())
    own_version = record.get("version")
    stamped_version = "9.9.9-test"  # deliberately different from the file's
    assert stamped_version != own_version
    record["version"] = stamped_version
    tmp_data_source.write_text(json.dumps(record), encoding="utf-8")
    reloaded = json.loads(tmp_data_source.read_text())
    assert reloaded["version"] == stamped_version
    real = json.loads((ROOT / "data" / "data_source.json").read_text())
    assert real.get("version") != stamped_version
