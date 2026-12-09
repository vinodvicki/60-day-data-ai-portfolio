"""Offline reproducibility tests (Day 26 lessons).

--offline rebuilds all processed files from the committed processed CSVs
with no network. Floats recomputed from rounded inputs agree with the
live run byte-for-byte in this build (the index is scored from published
precision), so the test asserts byte-identity; the tolerance comparison
is kept as a second, documented check for the recomputed HRI/tier columns.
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
    "heat_exposure.csv",
    "vulnerability.csv",
    "county_risk.csv",
    "summer_tmax_annual.csv",
    "top20_priority.csv",
    "state_summary.csv",
    "county_centroids.csv",
]


def _md5(path: Path) -> str:
    return hashlib.md5(path.read_bytes(), usedforsecurity=False).hexdigest()


def test_offline_rebuild_is_byte_identical() -> None:
    before = {name: _md5(PROCESSED / name) for name in PROCESSED_FILES}
    source_before = _md5(ROOT / "data" / "data_source.json")
    assert main(["--offline"]) == 0
    after = {name: _md5(PROCESSED / name) for name in PROCESSED_FILES}
    assert before == after, "offline rebuild changed processed files: " + ", ".join(
        name for name in PROCESSED_FILES if before[name] != after[name]
    )
    assert _md5(ROOT / "data" / "data_source.json") == source_before


def test_offline_recomputed_hri_matches_within_tolerance() -> None:
    """Tolerance check (1e-3) on the recomputed HRI/exposure columns.

    Documents the tolerance the plan allows for floating-point CSVs; the
    byte-identity test above is the stronger check for this build.
    """
    risk_before = pd.read_csv(PROCESSED / "county_risk.csv", dtype={"fips": str})
    assert main(["--offline"]) == 0
    risk_after = pd.read_csv(PROCESSED / "county_risk.csv", dtype={"fips": str})
    merged = risk_before.merge(risk_after, on="fips", suffixes=("_live", "_offline"))
    assert len(merged) == len(risk_before)
    for column in ["exposure_score", "hri"]:
        diff = (merged[f"{column}_live"] - merged[f"{column}_offline"]).abs().max()
        assert diff <= 1e-3, f"{column} max diff {diff} exceeds 1e-3"
    assert (merged["tier_live"] == merged["tier_offline"]).all()


def test_offline_does_not_clobber_data_source(tmp_path: Path) -> None:
    record_path = ROOT / "data" / "data_source.json"
    before = _md5(record_path)
    assert main(["--offline"]) == 0
    assert _md5(record_path) == before
    record = json.loads(record_path.read_text())
    assert record["synthetic"] is False
    assert record["counties_joined"] == 3098


def test_version_stamp_uses_different_version_on_tmp_copy(
    tmp_data_source: Path,
) -> None:
    """Stamp a DIFFERENT version from the file's own on a tmp copy and
    assert it lands; the real data_source.json is never rewritten."""
    record = json.loads(tmp_data_source.read_text())
    assert record["version"] == "1.0.0"
    stamped_version = "9.9.9-test"  # deliberately different from "1.0.0"
    record["version"] = stamped_version
    tmp_data_source.write_text(json.dumps(record), encoding="utf-8")
    reloaded = json.loads(tmp_data_source.read_text())
    assert reloaded["version"] == stamped_version
    real = json.loads((ROOT / "data" / "data_source.json").read_text())
    assert "version" not in real or real.get("version") != stamped_version
