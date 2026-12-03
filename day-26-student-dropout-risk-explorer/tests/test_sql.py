"""Day 26 SQL tests: the committed SQLite DB and the four canonical
queries, verified against the CSV summaries exactly."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

from src.sql_queries import QUERIES, run_queries

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
DB = PROCESSED / "students.sqlite"


def test_db_exists_with_4424_rows_and_41_columns() -> None:
    """Table students: 4,424 rows, 41 columns (37 source + 4 derived)."""
    assert DB.exists()
    assert DB.stat().st_size < 1_000_000
    with sqlite3.connect(DB) as conn:
        count = conn.execute("SELECT COUNT(*) FROM students").fetchone()[0]
        cols = [row[1] for row in conn.execute("PRAGMA table_info(students)")]
    assert count == 4424
    assert len(cols) == 41
    assert cols[-4:] == ["dropout", "age_band", "marital_pooled", "nationality_pooled"]


def test_four_canonical_queries_exist() -> None:
    """Exactly the four canonical queries, no other SQL anywhere."""
    assert set(QUERIES) == {
        "target_dist",
        "dropout_by_gender",
        "dropout_by_scholarship",
        "dropout_by_age_band",
    }


def test_queries_return_expected_shapes() -> None:
    """Each canonical query returns its expected shape."""
    results = run_queries(DB)
    assert len(results["target_dist"]) == 3
    assert list(results["target_dist"].columns) == ["target", "n"]
    assert len(results["dropout_by_gender"]) == 2
    assert len(results["dropout_by_scholarship"]) == 2
    assert len(results["dropout_by_age_band"]) == 4


def test_sql_target_counts_match_students_csv() -> None:
    """SQL target counts match students.csv exactly (2209 / 1421 / 794)."""
    students = pd.read_csv(PROCESSED / "students.csv")
    results = run_queries(DB)
    sql_counts = {
        str(row["target"]): int(row["n"])
        for _, row in results["target_dist"].iterrows()
    }
    csv_counts = students["Target"].value_counts().to_dict()
    assert sql_counts == csv_counts
    assert sql_counts == {"Graduate": 2209, "Dropout": 1421, "Enrolled": 794}


def test_sql_dropout_rates_match_summaries() -> None:
    """SQL dropout rates match summaries.csv exactly (gender,
    scholarship, age band)."""
    summaries = pd.read_csv(PROCESSED / "summaries.csv")
    results = run_queries(DB)
    from src.stats import level_label

    for key, grouping, level_col in [
        ("dropout_by_gender", "gender", "gender"),
        ("dropout_by_scholarship", "scholarship", "scholarship"),
        ("dropout_by_age_band", "age_band", "age_band"),
    ]:
        group_rows = summaries[summaries["grouping"] == grouping]
        assert len(results[key]) == len(group_rows)
        for _, row in results[key].iterrows():
            label = level_label(grouping, row[level_col])
            match = group_rows[group_rows["level"] == label]
            assert len(match) == 1, (key, label)
            assert int(row["n"]) == int(match.iloc[0]["n"])
            assert (
                abs(float(row["dropout_rate"]) - float(match.iloc[0]["dropout_rate"]))
                < 1e-6
            )
