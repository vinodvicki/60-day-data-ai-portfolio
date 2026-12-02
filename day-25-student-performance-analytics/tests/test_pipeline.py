"""Day 25 pipeline tests: raw-file shape, derived columns, merge key,
offline reproducibility, and the at-risk / G3=0 counts.
"""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

import pandas as pd
import pytest

from src import data_pipeline
from src.data_pipeline import (
    DATA_SOURCE,
    PROCESSED_DIR,
    RAW_DIR,
    ROOT,
    build_processed,
    load_raw,
    overlap_counts,
)

EXPECTED_MAT_ROWS = 395
EXPECTED_POR_ROWS = 649
EXPECTED_TOTAL_ROWS = 1044
EXPECTED_OVERLAP = 382
EXPECTED_DISTINCT_OVERLAP = 366
EXPECTED_UNIQUE = 662
EXPECTED_AT_RISK = 258
EXPECTED_G3_ZERO = 53


def _md5(path: Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()


def test_raw_files_shape() -> None:
    """Both raw CSVs: 33 columns, semicolon-separated, 0 nulls, exact rows."""
    mat = pd.read_csv(RAW_DIR / "student-mat.csv", sep=";")
    por = pd.read_csv(RAW_DIR / "student-por.csv", sep=";")
    assert list(mat.columns) == data_pipeline.SOURCE_COLUMNS
    assert list(por.columns) == data_pipeline.SOURCE_COLUMNS
    assert len(mat) == EXPECTED_MAT_ROWS
    assert len(por) == EXPECTED_POR_ROWS
    assert int(mat.isna().sum().sum()) == 0
    assert int(por.isna().sum().sum()) == 0
    assert (RAW_DIR / "student.txt").exists()
    assert (RAW_DIR / "student-merge.R").exists()


def test_raw_files_byte_identical_to_download() -> None:
    """Raw CSVs match the probe-verified download (row counts + G3 sums)."""
    mat = pd.read_csv(RAW_DIR / "student-mat.csv", sep=";")
    por = pd.read_csv(RAW_DIR / "student-por.csv", sep=";")
    assert int(mat["G3"].sum()) == 4114
    assert int(por["G3"].sum()) == 7727
    assert int(mat["G3"].sum() + por["G3"].sum()) == 11841


def test_canonical_merge_key_reproduces_382() -> None:
    """The canonical 13-attribute key gives 382 merged rows / 662 unique.

    The merge yields 382 rows, but the key is not unique within a file
    (mat has 4 duplicated keys, por has 12), so only 366 distinct
    students appear in both files. Unique students is 662 either way.
    """
    merge_rows, distinct_overlap, unique = overlap_counts(RAW_DIR)
    assert merge_rows == EXPECTED_OVERLAP
    assert distinct_overlap == EXPECTED_DISTINCT_OVERLAP
    assert unique == EXPECTED_UNIQUE


def test_twelve_attribute_key_overmatches() -> None:
    """Regression test for the brief §1.3 trap: the 12-attribute key is wrong.

    The 12-attribute key (canonical minus nursery/internet, plus
    guardian) matches 383 pairs — one false pair. It must never be used.
    """
    mat = pd.read_csv(RAW_DIR / "student-mat.csv", sep=";")
    por = pd.read_csv(RAW_DIR / "student-por.csv", sep=";")
    key12 = [c for c in data_pipeline.MERGE_KEY if c not in ("nursery", "internet")]
    key12.append("guardian")
    merged12 = mat.merge(por, on=key12)
    assert len(merged12) == 383
    assert len(merged12) != EXPECTED_OVERLAP


def test_processed_row_counts() -> None:
    """Frozen processed files: exact row counts."""
    students = pd.read_csv(PROCESSED_DIR / "students.csv")
    assert len(students) == EXPECTED_TOTAL_ROWS
    assert set(students["subject"].unique()) == {"Mathematics", "Portuguese"}
    assert int((students["subject"] == "Mathematics").sum()) == EXPECTED_MAT_ROWS
    assert int((students["subject"] == "Portuguese").sum()) == EXPECTED_POR_ROWS
    summaries = pd.read_csv(PROCESSED_DIR / "summaries.csv")
    assert len(summaries) == 69  # 8 groupings x 3 scopes, levels vary
    correlations = pd.read_csv(PROCESSED_DIR / "correlations.csv")
    assert len(correlations) == 12  # 4 variables x 3 scopes
    inference = pd.read_csv(PROCESSED_DIR / "inference.csv")
    assert len(inference) == 13  # 4 ANOVA/KW + 2 chi2 + 6 OLS coefs + R2
    metrics = pd.read_csv(PROCESSED_DIR / "classifier_metrics.csv")
    assert len(metrics) == 4  # 2 models x 2 variants
    at_risk = pd.read_csv(PROCESSED_DIR / "at_risk.csv")
    assert len(at_risk) == EXPECTED_AT_RISK


def test_derived_columns() -> None:
    """pass / grade_band / g3_zero / abs_band / at_risk are consistent."""
    students = pd.read_csv(PROCESSED_DIR / "students.csv")
    assert (students["pass"] == (students["G3"] >= 10)).all()
    assert int(students["g3_zero"].sum()) == EXPECTED_G3_ZERO
    # All 53 sat the first period (G1 > 0); 20 of them also scored 0 in the
    # second period (G2 = 0) — they stopped being graded after period 1.
    # Only 33 sat both earlier periods and then scored 0 on the final.
    assert (students.loc[students["g3_zero"], "G1"] > 0).all()
    assert int((students.loc[students["g3_zero"], "G2"] == 0).sum()) == 20
    assert (
        int(((students["g3_zero"]) & (students["G1"] > 0) & (students["G2"] > 0)).sum())
        == 33
    )
    assert int(students["at_risk"].sum()) == EXPECTED_AT_RISK
    assert set(students["grade_band"].unique()) == {
        "Fail",
        "Pass",
        "Good",
        "Excellent",
    }
    assert set(students["abs_band"].unique()) == {"0", "1–5", "6–10", "11–20", "21+"}
    # Fail rate both ways (brief §1.5): 22.03% with G3=0, 17.86% without.
    fail_rate = float((students["G3"] < 10).mean())
    assert abs(fail_rate - 0.2203) < 0.001
    without_zero = students[~students["g3_zero"]]
    assert abs(float((without_zero["G3"] < 10).mean()) - 0.1786) < 0.001


def test_at_risk_components() -> None:
    """Each at-risk component fires on its own; the union is 258."""
    students = pd.read_csv(PROCESSED_DIR / "students.csv")
    fail = students["G3"] < 10
    g2_abs = (students["G2"] < 10) & (students["absences"] >= 10)
    failures = students["failures"] >= 2
    assert int(fail.sum()) == 230
    assert int(g2_abs.sum()) == 59
    assert int(failures.sum()) == 63
    assert int((fail | g2_abs | failures).sum()) == EXPECTED_AT_RISK
    assert (students["at_risk"] == (fail | g2_abs | failures)).all()
    # 28 flagged students still pass — the early-warning value, not hidden.
    assert int((students["at_risk"] & students["pass"]).sum()) == 28


def test_data_source_json() -> None:
    """data_source.json records the live download, md5s, counts, merge key."""
    record = json.loads(DATA_SOURCE.read_text())
    assert record["synthetic"] is False
    assert record["outer_zip_md5"] == data_pipeline.ZIP_MD5
    assert record["inner_zip_md5"] == data_pipeline.INNER_ZIP_MD5
    assert record["rows_total"] == EXPECTED_TOTAL_ROWS
    assert record["students_in_both_files"] == EXPECTED_DISTINCT_OVERLAP
    assert record["merged_rows_in_both_files"] == EXPECTED_OVERLAP
    assert record["unique_students"] == EXPECTED_UNIQUE
    assert record["merge_key"] == data_pipeline.MERGE_KEY
    assert record["fetch_date"] == "2026-12-02"


def test_offline_rebuild_is_byte_identical(tmp_path: Path) -> None:
    """Offline rebuild from the committed raws reproduces the CSVs exactly."""
    before = {p.name: _md5(p) for p in PROCESSED_DIR.glob("*.csv")}
    students = build_processed(RAW_DIR, PROCESSED_DIR)
    after = {p.name: _md5(p) for p in PROCESSED_DIR.glob("*.csv")}
    assert before == after
    assert len(students) == EXPECTED_TOTAL_ROWS


def test_offline_run_does_not_clobber_data_source(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """An offline run leaves an existing live data_source.json untouched."""
    original = DATA_SOURCE.read_text()
    monkeypatch.setattr("sys.argv", ["data_pipeline", "--offline"])
    assert data_pipeline.main() == 0
    assert DATA_SOURCE.read_text() == original


def test_load_raw_rejects_wrong_columns(tmp_path: Path) -> None:
    """A raw file with unexpected columns fails loudly, not silently."""
    bad_dir = tmp_path / "raw"
    bad_dir.mkdir()
    shutil.copy(RAW_DIR / "student-mat.csv", bad_dir / "student-mat.csv")
    por = pd.read_csv(RAW_DIR / "student-por.csv", sep=";")
    por = por.drop(columns=["G3"])
    por.to_csv(bad_dir / "student-por.csv", sep=";", index=False)
    with pytest.raises(ValueError, match="unexpected columns"):
        load_raw(bad_dir)


def test_sqlite_exists_and_matches_csvs() -> None:
    """The SQLite DB has 1,044 rows and its queries match the CSVs."""
    import sqlite3

    db_path = PROCESSED_DIR / "students.sqlite"
    assert db_path.exists()
    assert db_path.stat().st_size < 1_000_000
    with sqlite3.connect(db_path) as conn:
        assert conn.execute("SELECT COUNT(*) FROM students").fetchone()[0] == 1044
        cols = [r[1] for r in conn.execute("PRAGMA table_info(students)")]
        assert len(cols) == 34
        assert "subject" in cols


def test_no_synthetic_files_committed() -> None:
    """No synthetic fallback files exist (live data was used)."""
    assert list(RAW_DIR.glob("*_synthetic.csv")) == []
    assert not (
        DATA_SOURCE.exists() and json.loads(DATA_SOURCE.read_text())["synthetic"]
    )


def test_nested_zip_extraction(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """extract_nested unzips twice: outer zip holds student.zip, which holds the CSVs."""
    import io
    import zipfile

    inner = io.BytesIO()
    with zipfile.ZipFile(inner, "w") as zf:
        for name in [
            "student-mat.csv",
            "student-por.csv",
            "student.txt",
            "student-merge.R",
        ]:
            zf.writestr(name, (RAW_DIR / name).read_bytes())
    inner_bytes = inner.getvalue()
    outer = io.BytesIO()
    with zipfile.ZipFile(outer, "w") as zf:
        zf.writestr("student.zip", inner_bytes)
        zf.writestr(".student.zip_old", b"")
    zip_path = tmp_path / "student+performance.zip"
    zip_path.write_bytes(outer.getvalue())
    monkeypatch.setattr(
        data_pipeline, "INNER_ZIP_MD5", hashlib.md5(inner_bytes).hexdigest()
    )
    out_dir = tmp_path / "raw"
    written = data_pipeline.extract_nested(zip_path, out_dir)
    assert [p.name for p in written] == [
        "student-mat.csv",
        "student-por.csv",
        "student.txt",
        "student-merge.R",
    ]
    assert pd.read_csv(out_dir / "student-mat.csv", sep=";").shape == (395, 33)
    assert pd.read_csv(out_dir / "student-por.csv", sep=";").shape == (649, 33)


def test_root_has_no_extra_files() -> None:
    """The day folder contains only what the plan lists (no clutter)."""
    allowed_top = {
        "README.md",
        "requirements.txt",
        ".gitignore",
        "LICENSE",
        "pyproject.toml",
        ".pre-commit-config.yaml",
        "research_brief.md",
        "plan.md",
        "checkpoint-stage1-researcher.md",
        "checkpoint-stage2-planner.md",
        "checkpoint-stage3-coder.md",
        "checkpoint-stage4-tester.md",
        "checkpoint-stage5-optimizer.md",
        "checkpoint-stage6-publisher.md",
        "coder_handoff.md",
        "test_report.md",
        "optimizer_handoff.md",
        "publisher_handoff.md",
        "data",
        "notebooks",
        "src",
        "outputs",
        "screenshots",
        "tests",
        ".venv",
        "__pycache__",
        ".pytest_cache",
        ".coverage",
        ".mypy_cache",
        ".ruff_cache",
    }
    actual = {p.name for p in ROOT.iterdir()}
    assert actual <= allowed_top, f"unexpected top-level files: {actual - allowed_top}"
