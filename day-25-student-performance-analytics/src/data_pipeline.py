"""Day 25 — Student Performance Analytics: data pipeline.

Live fetch: one GET of the UCI static zip (nested zip — unzip twice),
md5-verified, raw files written byte-identical. Builds the frozen
processed set (6 CSVs + SQLite DB + data_source.json) from the raws.
Offline mode rebuilds from the committed raws with no network and
never rewrites an existing live data_source.json.

Usage:
    python -m src.data_pipeline --live
    python -m src.data_pipeline --offline
    python -m src.data_pipeline --use-cache   (alias for --offline)
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sqlite3
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import requests

from src import classify, stats
from src.sql_queries import run_queries

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
DATA_SOURCE = DATA_DIR / "data_source.json"

ZIP_URL = "https://archive.ics.uci.edu/static/public/320/student+performance.zip"
ZIP_MD5 = "b908a41a11800e011195dac372258c54"
INNER_ZIP_MD5 = "cbb2b0deb4c00e8edda91dd43c2a793f"
FETCH_DATE = "2026-12-02"
USER_AGENT = "day25-data-pipeline"

# Canonical 13-attribute merge key from student-merge.R — reproduces
# the documented 382-row merge exactly (366 distinct students: the key
# is not unique within a file — mat has 4 duplicated keys, por has 12).
# Do NOT use the 12-attribute variant (it over-matches at 383 rows).
MERGE_KEY: list[str] = [
    "school",
    "sex",
    "age",
    "address",
    "famsize",
    "Pstatus",
    "Medu",
    "Fedu",
    "Mjob",
    "Fjob",
    "reason",
    "nursery",
    "internet",
]
SOURCE_COLUMNS: list[str] = [
    "school",
    "sex",
    "age",
    "address",
    "famsize",
    "Pstatus",
    "Medu",
    "Fedu",
    "Mjob",
    "Fjob",
    "reason",
    "guardian",
    "traveltime",
    "studytime",
    "failures",
    "schoolsup",
    "famsup",
    "paid",
    "activities",
    "nursery",
    "higher",
    "internet",
    "romantic",
    "famrel",
    "freetime",
    "goout",
    "Dalc",
    "Walc",
    "health",
    "absences",
    "G1",
    "G2",
    "G3",
]
GROUPINGS: list[str] = [
    "studytime",
    "failures",
    "abs_band",
    "schoolsup",
    "higher",
    "internet",
    "sex",
    "school",
]
CORR_VARIABLES: list[str] = ["G1", "G2", "absences", "studytime"]
OLS_FEATURES: list[str] = ["G1", "G2", "studytime", "absences", "failures"]
SUBJECTS: dict[str, str] = {"mat": "Mathematics", "por": "Portuguese"}


def md5_of(path: Path) -> str:
    """Hex md5 of a file."""
    return hashlib.md5(path.read_bytes()).hexdigest()


def download_zip(url: str, dest: Path) -> Path:
    """Download the UCI zip once; verify its md5 or raise."""
    response = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=120)
    response.raise_for_status()
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(response.content)
    digest = hashlib.md5(response.content).hexdigest()
    if digest != ZIP_MD5:
        raise ValueError(
            f"zip md5 mismatch: got {digest}, expected {ZIP_MD5} — refusing "
            "to use a different file"
        )
    return dest


def extract_nested(zip_path: Path, out_dir: Path) -> list[Path]:
    """Unzip twice: outer zip holds student.zip, which holds the CSVs."""
    out_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as outer:
        names = outer.namelist()
        if names != ["student.zip", ".student.zip_old"] and "student.zip" not in names:
            raise ValueError(f"unexpected outer zip members: {names}")
        inner_bytes = outer.read("student.zip")
    inner_digest = hashlib.md5(inner_bytes).hexdigest()
    if inner_digest != INNER_ZIP_MD5:
        raise ValueError(
            f"inner zip md5 mismatch: got {inner_digest}, expected {INNER_ZIP_MD5}"
        )
    import io

    written: list[Path] = []
    with zipfile.ZipFile(io.BytesIO(inner_bytes)) as inner:
        for member in [
            "student-mat.csv",
            "student-por.csv",
            "student.txt",
            "student-merge.R",
        ]:
            target = out_dir / member
            target.write_bytes(inner.read(member))
            written.append(target)
    return written


def load_raw(raw_dir: Path) -> pd.DataFrame:
    """Load both raw CSVs (semicolon-separated) into one frame."""
    frames: list[pd.DataFrame] = []
    for slug, subject in SUBJECTS.items():
        path = raw_dir / f"student-{slug}.csv"
        frame = pd.read_csv(path, sep=";")
        if list(frame.columns) != SOURCE_COLUMNS:
            raise ValueError(f"{path}: unexpected columns {list(frame.columns)}")
        frame["subject"] = subject
        frames.append(frame)
    combined = pd.concat(frames, ignore_index=True)
    if int(combined.isna().sum().sum()) != 0:
        raise ValueError("raw files contain missing values")
    return combined


def add_derived(df: pd.DataFrame) -> pd.DataFrame:
    """Derived columns: pass, grade band, G3=0 flag, absence band, at-risk."""
    out = df.copy()
    out["pass"] = out["G3"] >= stats.PASS_MARK
    out["grade_band"] = out["G3"].astype(float).map(stats.grade_band)
    out["g3_zero"] = out["G3"] == 0
    out["abs_band"] = out["absences"].astype(int).map(stats.absence_band)
    out["at_risk"] = out.apply(stats.is_at_risk, axis=1)
    return out


def _level_str(level: object) -> str:
    """Clean level label: integral floats (1.0) become '1', strings stay as-is."""
    if isinstance(level, float) and level.is_integer():
        return str(int(level))
    return str(level)


def build_summaries(students: pd.DataFrame) -> pd.DataFrame:
    """Group means + CIs + pass rates, per grouping × subject scope."""
    rows: list[dict[str, object]] = []
    scopes = {
        "Mathematics": students[students["subject"] == "Mathematics"],
        "Portuguese": students[students["subject"] == "Portuguese"],
        "Combined": students,
    }
    for scope_name, frame in scopes.items():
        for grouping in GROUPINGS:
            means = stats.group_means(frame, grouping)
            for _, row in means.iterrows():
                rows.append(
                    {
                        "grouping": grouping,
                        "level": _level_str(row["level"]),
                        "subject": scope_name,
                        "n": int(row["n"]),
                        "mean_g3": round(float(row["mean_g3"]), 6),
                        "ci_low": round(float(row["ci_low"]), 6),
                        "ci_high": round(float(row["ci_high"]), 6),
                        "pass_rate": round(float(row["pass_rate"]), 6),
                    }
                )
    return pd.DataFrame(rows)


def build_correlations(students: pd.DataFrame) -> pd.DataFrame:
    """Pearson r + 95% CI + p per variable × subject scope."""
    rows: list[dict[str, object]] = []
    scopes = {
        "Mathematics": students[students["subject"] == "Mathematics"],
        "Portuguese": students[students["subject"] == "Portuguese"],
        "Combined": students,
    }
    for scope_name, frame in scopes.items():
        for var in CORR_VARIABLES:
            res = stats.pearson_ci(frame[var], frame["G3"])
            rows.append(
                {
                    "variable": var,
                    "subject": scope_name,
                    "n": int(res["n"]),
                    "r": round(res["r"], 6),
                    "ci_low": round(res["ci_low"], 6),
                    "ci_high": round(res["ci_high"], 6),
                    "p_value": round(res["p_value"], 6),
                }
            )
    return pd.DataFrame(rows)


def build_inference(students: pd.DataFrame) -> pd.DataFrame:
    """ANOVA, Kruskal–Wallis, chi-square and OLS rows (combined scope)."""
    rows: list[dict[str, object]] = []
    for grouping in ["studytime", "failures"]:
        for test_name, fn in [
            ("anova", stats.anova),
            ("kruskal_wallis", stats.kruskal),
        ]:
            res = fn(students, grouping)
            rows.append(
                {
                    "test": test_name,
                    "grouping": grouping,
                    "statistic": round(res["statistic"], 6),
                    "p_value": round(res["p_value"], 6),
                    "effect_size": round(res["effect_size"], 6),
                    "effect_label": "eta_squared",
                    "note": "G3 across group levels, combined subjects (n=1044)",
                }
            )
    for col in ["schoolsup", "higher"]:
        res = stats.chi_square(students, col)
        rows.append(
            {
                "test": "chi_square",
                "grouping": col,
                "statistic": round(res["statistic"], 6),
                "p_value": round(res["p_value"], 6),
                "effect_size": round(res["effect_size"], 6),
                "effect_label": "cramers_v",
                "note": (
                    "pass/fail vs " + col + "; min expected cell "
                    f"{res['min_expected']:.1f}"
                ),
            }
        )
    ols_res = stats.ols(students, OLS_FEATURES)
    for coef in ols_res["coefficients"]:
        rows.append(
            {
                "test": "ols",
                "grouping": str(coef["term"]),
                "statistic": round(float(coef["coefficient"]), 6),
                "p_value": round(float(coef["p_value"]), 6),
                "effect_size": round(float(coef["std_error"]), 6),
                "effect_label": "std_error",
                "note": "OLS of G3 on G1, G2, studytime, absences, failures",
            }
        )
    rows.append(
        {
            "test": "ols",
            "grouping": "r_squared",
            "statistic": round(float(ols_res["r_squared"]), 6),
            "p_value": float("nan"),
            "effect_size": float("nan"),
            "effect_label": "r_squared",
            "note": "OLS of G3 on G1, G2, studytime, absences, failures",
        }
    )
    return pd.DataFrame(rows)


def build_classifier_metrics(students: pd.DataFrame) -> pd.DataFrame:
    """Both models × both variants, fail-class metrics on the test split."""
    rows: list[dict[str, object]] = []
    for variant in ["G1+G2", "G1-only"]:
        x, y = classify.make_features(students, variant)
        x_train, x_test, y_train, y_test = classify.split_data(x, y)
        for model in ["logistic_regression", "decision_tree"]:
            res = classify.train_evaluate(x_train, y_train, x_test, y_test, model)
            rows.append(
                {
                    "model": model,
                    "variant": variant,
                    "n_test": int(res["n_test"]),
                    "n_fail_test": int(res["n_fail_test"]),
                    "accuracy": round(res["accuracy"], 6),
                    "precision_fail": round(res["precision_fail"], 6),
                    "recall_fail": round(res["recall_fail"], 6),
                    "f1_fail": round(res["f1_fail"], 6),
                    "roc_auc": round(res["roc_auc"], 6),
                    "tn": int(res["tn"]),
                    "fp": int(res["fp"]),
                    "fn": int(res["fn"]),
                    "tp": int(res["tp"]),
                }
            )
    return pd.DataFrame(rows)


def build_at_risk(students: pd.DataFrame) -> pd.DataFrame:
    """Flagged subject-records with their risk factors + questions."""
    flagged = students[students["at_risk"]].copy()
    flagged["risk_factors"] = flagged.apply(
        lambda r: "; ".join(stats.at_risk_flags(r)), axis=1
    )
    flagged["questions"] = flagged.apply(
        lambda r: " | ".join(stats.intervention_questions(r)), axis=1
    )
    cols = [
        "subject",
        "school",
        "sex",
        "age",
        "G1",
        "G2",
        "G3",
        "absences",
        "studytime",
        "failures",
        "schoolsup",
        "higher",
        "g3_zero",
        "risk_factors",
        "questions",
    ]
    return flagged[cols].reset_index(drop=True)


def build_sqlite(students: pd.DataFrame, db_path: Path) -> None:
    """Load the students table into SQLite (34 columns: 33 source + subject)."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()
    table = students[SOURCE_COLUMNS + ["subject"]].copy()
    with sqlite3.connect(db_path) as conn:
        table.to_sql("students", conn, index=False)
        conn.execute("CREATE INDEX idx_students_subject ON students(subject)")
        conn.commit()


def overlap_counts(raw_dir: Path) -> tuple[int, int, int]:
    """Merged rows, distinct overlapping students, and unique students.

    The canonical 13-attribute inner merge yields 382 rows, but the key
    is not unique within a file (mat: 4 duplicated keys, por: 12), so
    only 366 distinct students appear in both files. Unique students
    is 662 either way (395 + 649 − 382 = 391 + 637 − 366).
    """
    mat = pd.read_csv(raw_dir / "student-mat.csv", sep=";")
    por = pd.read_csv(raw_dir / "student-por.csv", sep=";")
    merged = mat.merge(por, on=MERGE_KEY)
    merge_rows = len(merged)
    mat_keys = set(map(tuple, mat[MERGE_KEY].values))
    por_keys = set(map(tuple, por[MERGE_KEY].values))
    distinct_overlap = len(mat_keys & por_keys)
    unique = int(len(mat) + len(por) - merge_rows)
    return merge_rows, distinct_overlap, unique


def write_data_source(raw_dir: Path, students: pd.DataFrame, synthetic: bool) -> None:
    """Write data_source.json (live mode only — offline never clobbers it)."""
    overlap, distinct_overlap, unique = overlap_counts(raw_dir)
    record = {
        "source": "UCI Machine Learning Repository, dataset 320",
        "title": "Student Performance (Cortez & Silva, 2008)",
        "doi": "10.24432/C5TG7T",
        "download_url": ZIP_URL,
        "fetch_date": FETCH_DATE,
        "outer_zip_md5": ZIP_MD5,
        "inner_zip_md5": INNER_ZIP_MD5,
        "synthetic": synthetic,
        "seed": 42 if synthetic else None,
        "rows_mathematics": int((students["subject"] == "Mathematics").sum()),
        "rows_portuguese": int((students["subject"] == "Portuguese").sum()),
        "rows_total": len(students),
        "students_in_both_files": distinct_overlap,
        "merged_rows_in_both_files": overlap,
        "unique_students": unique,
        "merge_key": MERGE_KEY,
        "pass_mark": stats.PASS_MARK,
        "files": sorted(p.name for p in raw_dir.iterdir() if p.is_file()),
    }
    DATA_SOURCE.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")


def build_processed(raw_dir: Path, processed_dir: Path) -> pd.DataFrame:
    """Build all frozen processed files from the raw CSVs; return students."""
    processed_dir.mkdir(parents=True, exist_ok=True)
    students = add_derived(load_raw(raw_dir))
    students_out = students[
        SOURCE_COLUMNS
        + ["subject", "pass", "grade_band", "g3_zero", "abs_band", "at_risk"]
    ]
    students_out.to_csv(processed_dir / "students.csv", index=False)
    build_summaries(students).to_csv(
        processed_dir / "summaries.csv", index=False, float_format="%.6f"
    )
    build_correlations(students).to_csv(
        processed_dir / "correlations.csv", index=False, float_format="%.6f"
    )
    build_inference(students).to_csv(
        processed_dir / "inference.csv", index=False, float_format="%.6f"
    )
    build_classifier_metrics(students).to_csv(
        processed_dir / "classifier_metrics.csv", index=False, float_format="%.6f"
    )
    build_at_risk(students).to_csv(processed_dir / "at_risk.csv", index=False)
    build_sqlite(students, processed_dir / "students.sqlite")
    # Verify the SQL queries against the CSV summaries, exactly.
    sql = run_queries(processed_dir / "students.sqlite")
    summaries = pd.read_csv(processed_dir / "summaries.csv")
    for _, row in sql["pass_by_subject"].iterrows():
        frame = students[students["subject"] == str(row["subject"])]
        assert int(row["n"]) == len(frame)
        assert abs(float(row["mean_g3"]) - float(frame["G3"].mean())) < 1e-9
        assert (
            abs(
                float(row["pass_rate"]) - float((frame["G3"] >= stats.PASS_MARK).mean())
            )
            < 1e-9
        )
    for key, grouping in [
        ("mean_by_studytime", "studytime"),
        ("mean_by_failures", "failures"),
    ]:
        combined = summaries[
            (summaries["grouping"] == grouping) & (summaries["subject"] == "Combined")
        ]
        assert len(sql[key]) == len(combined)
        for _, row in sql[key].iterrows():
            # iterrows() upcasts ints to floats — normalise both sides.
            match = combined[
                combined["level"].map(_level_str) == _level_str(row[grouping])
            ]
            assert len(match) == 1
            assert abs(float(row["mean_g3"]) - float(match.iloc[0]["mean_g3"])) < 1e-6
            assert int(row["n"]) == int(match.iloc[0]["n"])
    at_risk = pd.read_csv(processed_dir / "at_risk.csv")
    for _, row in sql["at_risk_by_subject"].iterrows():
        assert int(row["n_at_risk"]) == int(
            (at_risk["subject"] == str(row["subject"])).sum()
        )
    return students


def generate_synthetic(raw_dir: Path) -> None:
    """Synthetic fallback (seed 42) — clearly-marked files only, never real raws.

    Calibrated to the probed distributions (brief §1.4): G3 means
    ≈ 10.4 / 11.9, pass rates ≈ 67% / 85%, G2–G3 r ≈ 0.90, failures
    861/120/33/30 combined, absences means ≈ 5.7 / 3.7 with a tail.
    """
    rng = np.random.default_rng(42)
    targets = {"mat": (395, 10.4, 0.67), "por": (649, 11.9, 0.85)}
    corr = np.array([[1.0, 0.85, 0.80], [0.85, 1.0, 0.91], [0.80, 0.91, 1.0]])
    chol = np.linalg.cholesky(corr)
    for slug, (n, g3_mean, _pass_rate) in targets.items():
        latent = rng.standard_normal((n, 3)) @ chol.T
        g2 = np.clip(np.round(11.0 + 3.3 * latent[:, 1]), 0, 20).astype(int)
        g1 = np.clip(np.round(10.5 + 3.3 * latent[:, 0]), 0, 20).astype(int)
        shift = g3_mean - 11.0
        g3 = np.clip(np.round(11.0 + shift + 3.3 * latent[:, 2]), 0, 20).astype(int)
        frame = pd.DataFrame(
            {
                "school": rng.choice(["GP", "MS"], n, p=[0.74, 0.26]),
                "sex": rng.choice(["F", "M"], n, p=[0.57, 0.43]),
                "age": rng.integers(15, 23, n),
                "address": rng.choice(["U", "R"], n, p=[0.8, 0.2]),
                "famsize": rng.choice(["LE3", "GT3"], n, p=[0.55, 0.45]),
                "Pstatus": rng.choice(["T", "A"], n, p=[0.9, 0.1]),
                "Medu": rng.integers(0, 5, n),
                "Fedu": rng.integers(0, 5, n),
                "Mjob": rng.choice(
                    ["teacher", "health", "services", "at_home", "other"], n
                ),
                "Fjob": rng.choice(
                    ["teacher", "health", "services", "at_home", "other"], n
                ),
                "reason": rng.choice(["home", "reputation", "course", "other"], n),
                "guardian": rng.choice(["mother", "father", "other"], n),
                "traveltime": rng.integers(1, 5, n),
                "studytime": rng.choice([1, 2, 3, 4], n, p=[0.30, 0.48, 0.16, 0.06]),
                "failures": rng.choice([0, 1, 2, 3], n, p=[0.82, 0.12, 0.03, 0.03]),
                "schoolsup": rng.choice(["yes", "no"], n, p=[0.11, 0.89]),
                "famsup": rng.choice(["yes", "no"], n, p=[0.6, 0.4]),
                "paid": rng.choice(["yes", "no"], n, p=[0.35, 0.65]),
                "activities": rng.choice(["yes", "no"], n, p=[0.5, 0.5]),
                "nursery": rng.choice(["yes", "no"], n, p=[0.8, 0.2]),
                "higher": rng.choice(["yes", "no"], n, p=[0.91, 0.09]),
                "internet": rng.choice(["yes", "no"], n, p=[0.79, 0.21]),
                "romantic": rng.choice(["yes", "no"], n, p=[0.35, 0.65]),
                "famrel": rng.integers(1, 6, n),
                "freetime": rng.integers(1, 6, n),
                "goout": rng.integers(1, 6, n),
                "Dalc": rng.integers(1, 6, n),
                "Walc": rng.integers(1, 6, n),
                "health": rng.integers(1, 6, n),
                "absences": np.clip(rng.negative_binomial(2, 0.3, n), 0, 75).astype(
                    int
                ),
                "G1": g1,
                "G2": g2,
                "G3": g3,
            }
        )
        frame[SOURCE_COLUMNS].to_csv(
            raw_dir / f"student-{slug}_synthetic.csv", index=False, sep=";"
        )


def main() -> int:
    """CLI entry point: --live downloads, --offline/--use-cache replays."""
    parser = argparse.ArgumentParser(description="Day 25 data pipeline")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--live", action="store_true")
    group.add_argument("--offline", action="store_true")
    group.add_argument("--use-cache", action="store_true")
    args = parser.parse_args()

    if args.live:
        zip_path = DATA_DIR / "student+performance.zip"
        download_zip(ZIP_URL, zip_path)
        extract_nested(zip_path, RAW_DIR)
        students = build_processed(RAW_DIR, PROCESSED_DIR)
        write_data_source(RAW_DIR, students, synthetic=False)
        print(f"live fetch complete: {len(students)} subject-records")
        return 0

    # Offline / use-cache: rebuild from the committed raws, no network.
    if (
        not (RAW_DIR / "student-mat.csv").exists()
        or not (RAW_DIR / "student-por.csv").exists()
    ):
        print(
            "offline: raw files missing — run --live once, or place the "
            "downloaded CSVs in data/raw/",
            file=sys.stderr,
        )
        return 1
    students = build_processed(RAW_DIR, PROCESSED_DIR)
    if not DATA_SOURCE.exists():
        write_data_source(RAW_DIR, students, synthetic=False)
        print("offline: data_source.json written (no live record existed)")
    else:
        print("offline: data_source.json left untouched (live record kept)")
    print(f"offline rebuild complete: {len(students)} subject-records")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
