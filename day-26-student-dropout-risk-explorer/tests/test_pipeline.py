"""Day 26 pipeline tests: raw-file shape, derived columns, pooled
counts, offline reproducibility, data_source.json protection, and the
synthetic fallback."""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src import data_pipeline
from src.data_pipeline import DATA_MD5, SOURCE_COLUMNS

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "data.csv"
PROCESSED = ROOT / "data" / "processed"


def _md5(path: Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()


# Columns of at_risk.csv that carry no model output: compared exactly,
# as a row multiset grouped by these columns — a wrong band, wrong
# factor, wrong row or dropped row changes a group and fails.
AT_RISK_GROUP_COLUMNS: list[str] = [
    "risk_band",
    "risk_factors",
    "age_band",
    "gender",
    "scholarship",
    "debtor",
    "tuition",
    "sem1_approved",
    "dropout",
]

# One published rounding quantum (probabilities are stored to 6
# decimals). A last-bit solver difference flips a published digit by
# exactly this much, so the at_risk comparison tolerates a one-quantum
# move — and no more.
AT_RISK_QUANTUM = 1e-6


def _assert_at_risk_equal(rebuilt: Path, committed: Path) -> None:
    """Compare two at_risk.csv files up to float tolerance.

    CI, Dec 2026: rebuilding from the committed raw produced a
    different at_risk.csv md5 (b9687089… vs committed 63550b44…)
    while the other 7 processed files matched byte-identically.
    at_risk.csv is the only processed file carrying individual
    model probabilities, and one flagged value (0.750687499557)
    sits 4.4e-10 from a 6-decimal rounding boundary — 19 values sit
    within 1e-8 — so any last-bit difference in the logistic
    regression solver output flips a published digit. The row order
    is not content either: 4 probability ties mean the order depends
    on the sort's tie handling (quicksort and stable sort order the
    same frame differently, verified locally). So: non-float columns
    are compared exactly per group (same groups, same sizes), the
    probabilities within each group within one rounding quantum, and
    sem2_grade exactly (raw-derived: any real change is >= 0.0013).
    The probability check works in integer micro-units
    (round(prob * 1e6)): two 6-decimal strings one quantum apart can
    differ by slightly MORE than 1e-6 as float64s (0.999796 - 0.999795
    == 1.0000000000287557e-06), which defeats a plain atol=1e-6 check.
    """
    new = pd.read_csv(rebuilt)
    old = pd.read_csv(committed)
    assert list(new.columns) == list(old.columns)
    assert len(new) == len(old)
    new_groups = {
        key: frame for key, frame in new.groupby(AT_RISK_GROUP_COLUMNS, sort=True)
    }
    old_groups = {
        key: frame for key, frame in old.groupby(AT_RISK_GROUP_COLUMNS, sort=True)
    }
    assert set(new_groups) == set(old_groups)
    for key, old_frame in old_groups.items():
        new_frame = new_groups[key]
        assert len(new_frame) == len(old_frame)
        new_probs = np.sort(new_frame["predicted_probability"].to_numpy(dtype=float))
        old_probs = np.sort(old_frame["predicted_probability"].to_numpy(dtype=float))
        new_micro = np.round(new_probs * 1_000_000).astype(int)
        old_micro = np.round(old_probs * 1_000_000).astype(int)
        assert np.all(np.abs(new_micro - old_micro) <= 1)
        new_grades = np.sort(new_frame["sem2_grade"].to_numpy(dtype=float))
        old_grades = np.sort(old_frame["sem2_grade"].to_numpy(dtype=float))
        assert np.array_equal(new_grades, old_grades)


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


def test_offline_rebuild_is_identical(tmp_path: Path) -> None:
    """Rebuilding from the committed raw reproduces every processed
    file: byte-identically, except at_risk.csv, which is compared
    with a 1e-6 tolerance on predicted probabilities (see
    _assert_at_risk_equal) — the model probabilities are rounded to
    6 decimals and one flagged value sits 4.4e-10 from a rounding
    boundary, so a last-bit solver difference on another machine
    flips a published digit (CI flake, Dec 2026)."""
    out_dir = tmp_path / "processed"
    data_pipeline.build_processed(RAW, out_dir)
    for name in [
        "students.csv",
        "summaries.csv",
        "inference.csv",
        "classifier_metrics.csv",
        "fairness.csv",
        "risk_bands.csv",
        "students.sqlite",
    ]:
        assert _md5(out_dir / name) == _md5(PROCESSED / name), name
    _assert_at_risk_equal(out_dir / "at_risk.csv", PROCESSED / "at_risk.csv")


def test_at_risk_comparison_tolerates_last_decimal_flip(
    tmp_path: Path,
) -> None:
    """The at_risk comparison passes when one probability moves by a
    single published quantum (1e-6) and the row order is shuffled:
    that is the CI flake (Dec 2026), not a content change."""
    perturbed = pd.read_csv(PROCESSED / "at_risk.csv")
    perturbed.loc[0, "predicted_probability"] = (
        float(perturbed.loc[0, "predicted_probability"]) + AT_RISK_QUANTUM
    )
    perturbed = perturbed.sample(frac=1.0, random_state=7).reset_index(drop=True)
    perturbed_path = tmp_path / "at_risk.csv"
    perturbed.to_csv(perturbed_path, index=False)
    _assert_at_risk_equal(perturbed_path, PROCESSED / "at_risk.csv")


def test_at_risk_comparison_rejects_genuine_change(tmp_path: Path) -> None:
    """The at_risk comparison still fails on a real content change:
    a probability moved by 0.01, a changed band, a changed factor,
    a dropped row — each must raise."""
    base = pd.read_csv(PROCESSED / "at_risk.csv")

    changed_prob = base.copy()
    changed_prob.loc[0, "predicted_probability"] = (
        float(changed_prob.loc[0, "predicted_probability"]) + 0.01
    )
    prob_path = tmp_path / "prob.csv"
    changed_prob.to_csv(prob_path, index=False)
    with pytest.raises(AssertionError):
        _assert_at_risk_equal(prob_path, PROCESSED / "at_risk.csv")

    changed_band = base.copy()
    changed_band.loc[0, "risk_band"] = "medium"
    band_path = tmp_path / "band.csv"
    changed_band.to_csv(band_path, index=False)
    with pytest.raises(AssertionError):
        _assert_at_risk_equal(band_path, PROCESSED / "at_risk.csv")

    changed_factors = base.copy()
    changed_factors.loc[0, "risk_factors"] = "none_listed"
    factors_path = tmp_path / "factors.csv"
    changed_factors.to_csv(factors_path, index=False)
    with pytest.raises(AssertionError):
        _assert_at_risk_equal(factors_path, PROCESSED / "at_risk.csv")

    dropped = base.iloc[:-1].copy()
    dropped_path = tmp_path / "dropped.csv"
    dropped.to_csv(dropped_path, index=False)
    with pytest.raises(AssertionError):
        _assert_at_risk_equal(dropped_path, PROCESSED / "at_risk.csv")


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
