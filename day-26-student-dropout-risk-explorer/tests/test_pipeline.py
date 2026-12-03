"""Day 26 pipeline tests: raw-file shape, derived columns, pooled
counts, offline reproducibility, data_source.json protection, and the
synthetic fallback."""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import pandas as pd
import pytest

from src import data_pipeline
from src.data_pipeline import DATA_MD5, SOURCE_COLUMNS

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "data.csv"
PROCESSED = ROOT / "data" / "processed"


def _md5(path: Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()


def test_raw_file_shape_and_md5() -> None:
    """Raw file: 4,424 rows, 37 columns, comma-separated, md5-verified."""
    assert RAW.exists()
    assert RAW.stat().st_size == 495642
    assert _md5(RAW) == DATA_MD5
    frame = pd.read_csv(RAW, encoding="utf-8-sig")
    assert list(frame.columns) == SOURCE_COLUMNS
    assert len(frame) == 4424
    assert int(frame.isna().sum().sum()) == 0
    assert int(frame.duplicated().sum()) == 0


def test_raw_headers_have_no_bom() -> None:
    """utf-8-sig reading leaves a clean first header (BOM trap)."""
    frame = pd.read_csv(RAW, encoding="utf-8-sig")
    assert frame.columns[0] == "Marital Status"
    assert not frame.columns[0].startswith("\ufeff")


def test_target_counts() -> None:
    """Target: Graduate 2,209 / Dropout 1,421 / Enrolled 794."""
    frame = pd.read_csv(RAW, encoding="utf-8-sig")
    counts = frame["Target"].value_counts().to_dict()
    assert counts == {"Graduate": 2209, "Dropout": 1421, "Enrolled": 794}


def test_students_csv_derived_columns() -> None:
    """students.csv: 4,424 rows, 41 columns, dropout base rate 32.12%."""
    students = pd.read_csv(PROCESSED / "students.csv")
    assert list(students.columns) == SOURCE_COLUMNS + [
        "dropout",
        "age_band",
        "marital_pooled",
        "nationality_pooled",
    ]
    assert len(students) == 4424
    assert int(students["dropout"].sum()) == 1421
    assert abs(float(students["dropout"].mean()) - 0.3212) < 0.001


def test_pooled_counts_pinned() -> None:
    """Marital pooling pins the planner-caught trap: code 3 is widower
    (other), code 4 is divorced — pooled counts 3919 / 379 / 91 / 35."""
    students = pd.read_csv(PROCESSED / "students.csv")
    marital = students["marital_pooled"].value_counts().to_dict()
    assert marital == {"single": 3919, "married": 379, "divorced": 91, "other": 35}
    nationality = students["nationality_pooled"].value_counts().to_dict()
    assert nationality == {"Portuguese": 4314, "non-Portuguese": 110}
    age_bands = students["age_band"].value_counts().to_dict()
    assert age_bands == {"17–19": 1952, "20–24": 1334, "25–29": 427, "30+": 711}


def test_course_33_omitted_from_summaries() -> None:
    """Course 33 (n=12) is omitted from summaries.csv; 16 courses remain."""
    summaries = pd.read_csv(PROCESSED / "summaries.csv")
    courses = summaries[summaries["grouping"] == "course"]
    assert len(courses) == 16
    assert "33" not in {str(level) for level in courses["level"]}
    assert int(courses["n"].sum()) == 4424 - 12


def test_risk_bands_and_flagged_counts() -> None:
    """Risk bands: low 2,579 / medium 624 / high 1,221; the flagged file
    has 1,221 rows, and exactly 3 flagged students carry none of the
    seven listed risk factors (recorded as 'none_listed', never blank)."""
    bands = pd.read_csv(PROCESSED / "risk_bands.csv")
    assert list(bands["band"]) == ["low", "medium", "high"]
    assert list(bands["n"]) == [2579, 624, 1221]
    at_risk = pd.read_csv(PROCESSED / "at_risk.csv")
    assert len(at_risk) == 1221
    assert at_risk["risk_factors"].notna().all()
    assert int((at_risk["risk_factors"] == "none_listed").sum()) == 3
    assert abs(float(at_risk["dropout"].mean()) - 0.8812) < 0.001


def test_offline_rebuild_is_byte_identical(tmp_path: Path) -> None:
    """Rebuilding from the committed raw reproduces every processed
    file byte-identically (including the SQLite DB)."""
    out_dir = tmp_path / "processed"
    data_pipeline.build_processed(RAW, out_dir)
    for name in [
        "students.csv",
        "summaries.csv",
        "inference.csv",
        "classifier_metrics.csv",
        "fairness.csv",
        "risk_bands.csv",
        "at_risk.csv",
        "students.sqlite",
    ]:
        assert _md5(out_dir / name) == _md5(PROCESSED / name), name


def test_offline_run_does_not_clobber_data_source(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """An offline run leaves an existing live data_source.json untouched."""
    record_path = ROOT / "data" / "data_source.json"
    before = record_path.read_bytes()
    monkeypatch.setattr(sys, "argv", ["data_pipeline", "--offline"])
    data_pipeline.main()
    assert record_path.read_bytes() == before


def test_synthetic_fallback_is_internally_consistent(tmp_path: Path) -> None:
    """Synthetic fallback (seed 42): same schema, exact target counts,
    no nulls, and never written over the real raw file."""
    raw_dir = tmp_path / "raw"
    dest = data_pipeline.generate_synthetic(raw_dir)
    assert dest.name == "data_synthetic.csv"
    assert not (raw_dir / "data.csv").exists()
    frame = data_pipeline.load_raw(dest)
    assert len(frame) == 4424
    assert list(frame.columns) == SOURCE_COLUMNS
    counts = frame["Target"].value_counts().to_dict()
    assert counts == {"Graduate": 2209, "Dropout": 1421, "Enrolled": 794}
    assert int((frame["Gender"] == 0).sum()) == 2868
    assert int((frame["Scholarship holder"] == 1).sum()) == 1099
    assert int((frame["Debtor"] == 1).sum()) == 503
    assert int((frame["Tuition fees up to date"] == 0).sum()) == 528
