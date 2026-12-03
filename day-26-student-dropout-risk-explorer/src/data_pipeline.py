"""Day 26 — Student Dropout Risk Explorer: data pipeline.

Live fetch: one GET of the direct UCI ``data.csv`` (NOT the static
zip — the zip's CSV is a different format), md5-verified, raw file
written byte-identical. Builds the frozen processed set (7 CSVs +
SQLite DB) from the raw file and verifies the canonical SQL queries
against the CSV summaries. Offline mode rebuilds from the committed
raw with no network and never rewrites an existing live
``data_source.json``.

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
from pathlib import Path

import numpy as np
import pandas as pd
import requests

from src import classify, fairness, stats
from src.sql_queries import run_queries

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
DATA_SOURCE = DATA_DIR / "data_source.json"

DATA_URL = "https://archive.ics.uci.edu/static/public/697/data.csv"
DATA_MD5 = "9471116fe2990555ad12ecb543b3f792"
FETCH_DATE = "2026-12-03"
USER_AGENT = "day26-data-pipeline"
RAW_NAME = "data.csv"
SYNTHETIC_NAME = "data_synthetic.csv"

# The 37 source columns, in file order (read with utf-8-sig: the
# file carries a BOM, and plain utf-8 would corrupt the first header).
SOURCE_COLUMNS: list[str] = [
    "Marital Status",
    "Application mode",
    "Application order",
    "Course",
    "Daytime/evening attendance",
    "Previous qualification",
    "Previous qualification (grade)",
    "Nacionality",
    "Mother's qualification",
    "Father's qualification",
    "Mother's occupation",
    "Father's occupation",
    "Admission grade",
    "Displaced",
    "Educational special needs",
    "Debtor",
    "Tuition fees up to date",
    "Gender",
    "Scholarship holder",
    "Age at enrollment",
    "International",
    "Curricular units 1st sem (credited)",
    "Curricular units 1st sem (enrolled)",
    "Curricular units 1st sem (evaluations)",
    "Curricular units 1st sem (approved)",
    "Curricular units 1st sem (grade)",
    "Curricular units 1st sem (without evaluations)",
    "Curricular units 2nd sem (credited)",
    "Curricular units 2nd sem (enrolled)",
    "Curricular units 2nd sem (evaluations)",
    "Curricular units 2nd sem (approved)",
    "Curricular units 2nd sem (grade)",
    "Curricular units 2nd sem (without evaluations)",
    "Unemployment rate",
    "Inflation rate",
    "GDP",
    "Target",
]

# Groupings behind summaries.csv (plan §4), in file order.
SUMMARY_GROUPINGS: list[str] = [
    "gender",
    "age_band",
    "scholarship",
    "debtor",
    "tuition",
    "displaced",
    "daytime_evening",
    "international",
    "special_needs",
    "marital_pooled",
    "nationality_pooled",
    "course",
    "sem1_approved_zero",
    "sem2_grade_zero",
]

# Groupings behind inference.csv: chi-square vs dropout (plan §3.1).
INFERENCE_GROUPINGS: list[str] = [
    "gender",
    "scholarship",
    "debtor",
    "tuition",
    "displaced",
    "daytime_evening",
    "international",
    "special_needs",
    "age_band",
]


def md5_of(path: Path) -> str:
    """Hex md5 of a file."""
    return hashlib.md5(path.read_bytes()).hexdigest()


def download_csv(url: str, dest: Path) -> Path:
    """Download the direct data.csv once; verify its md5 or raise."""
    response = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=120)
    response.raise_for_status()
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(response.content)
    digest = hashlib.md5(response.content).hexdigest()
    if digest != DATA_MD5:
        raise ValueError(
            f"data.csv md5 mismatch: got {digest}, expected {DATA_MD5} — "
            "refusing to use a different file"
        )
    return dest


def load_raw(raw_path: Path) -> pd.DataFrame:
    """Load the raw CSV (comma-separated, UTF-8 with BOM).

    Validates the frozen scope: 4,424 rows, the 37 expected columns
    in order, 0 missing values. Raises ValueError otherwise.
    """
    frame = pd.read_csv(raw_path, encoding="utf-8-sig")
    if list(frame.columns) != SOURCE_COLUMNS:
        raise ValueError(f"{raw_path}: unexpected columns {list(frame.columns)}")
    if len(frame) != 4424:
        raise ValueError(f"{raw_path}: expected 4,424 rows, got {len(frame)}")
    if int(frame.isna().sum().sum()) != 0:
        raise ValueError(f"{raw_path}: raw file contains missing values")
    return frame


def add_derived(df: pd.DataFrame) -> pd.DataFrame:
    """Derived columns: dropout, age_band, marital/nationality pooled."""
    out = df.copy()
    out["dropout"] = (out["Target"] == "Dropout").astype(int)
    out["age_band"] = out["Age at enrollment"].astype(int).map(stats.age_band)
    out["marital_pooled"] = out["Marital Status"].astype(int).map(stats.marital_pooled)
    out["nationality_pooled"] = (
        out["Nacionality"].astype(int).map(stats.nationality_pooled)
    )
    return out


def _level_str(level: object) -> str:
    """Clean level label: integral floats (1.0) become '1', strings stay."""
    if isinstance(level, float) and level.is_integer():
        return str(int(level))
    return str(level)


def build_summaries(students: pd.DataFrame) -> pd.DataFrame:
    """Group dropout rates + Wilson CIs for every §4 grouping.

    Levels with n < 30 are omitted by ``stats.group_rates`` (plan
    §0) — exactly one level is omitted: course 33 (n=12).
    """
    frame = students.copy()
    frame["sem1_approved_zero"] = frame["Curricular units 1st sem (approved)"] == 0
    frame["sem2_grade_zero"] = frame["Curricular units 2nd sem (grade)"] == 0
    parts = [stats.group_rates(frame, grouping) for grouping in SUMMARY_GROUPINGS]
    return pd.concat(parts, ignore_index=True)


def build_inference(students: pd.DataFrame) -> pd.DataFrame:
    """Chi-square + Cramér's V for dropout vs each §3.1 grouping."""
    rows: list[dict[str, object]] = []
    for grouping in INFERENCE_GROUPINGS:
        col = stats.GROUPING_COLUMNS[grouping]
        res = stats.chi_square(students, col)
        rows.append(
            {
                "test": "chi_square",
                "grouping": grouping,
                # p-values span 1e-179 to 0.85: keep full precision as a
                # short string (float_format="%.6f" would round them to 0).
                "statistic": round(res["statistic"], 6),
                "p_value": f"{res['p_value']:.3g}",
                "effect_size": round(res["effect_size"], 6),
                "effect_label": "cramers_v",
                "note": (
                    f"dropout vs {grouping}; min expected cell "
                    f"{res['min_expected']:.1f}"
                ),
            }
        )
    return pd.DataFrame(rows)


def build_classifier_metrics(students: pd.DataFrame) -> pd.DataFrame:
    """Both models × both variants, dropout-class metrics, test split."""
    rows: list[dict[str, object]] = []
    for variant in ["enrolment-only", "full"]:
        x, y = classify.make_features(students, variant)
        x_train, x_test, y_train, y_test = classify.split_data(x, y)
        for model in classify.MODELS:
            res = classify.train_evaluate(x_train, y_train, x_test, y_test, model)
            rows.append(
                {
                    "model": model,
                    "variant": variant,
                    "n_test": int(res["n_test"]),
                    "n_dropout_test": int(res["n_dropout_test"]),
                    "accuracy": round(res["accuracy"], 6),
                    "precision_dropout": round(res["precision_dropout"], 6),
                    "recall_dropout": round(res["recall_dropout"], 6),
                    "f1_dropout": round(res["f1_dropout"], 6),
                    "roc_auc": round(res["roc_auc"], 6),
                    "tn": int(res["tn"]),
                    "fp": int(res["fp"]),
                    "fn": int(res["fn"]),
                    "tp": int(res["tp"]),
                }
            )
    return pd.DataFrame(rows)


def build_fairness(students: pd.DataFrame) -> pd.DataFrame:
    """Fairness rows: every model × variant × scope × grouping × level.

    Full scope scores the model re-trained on all data on the full
    cohort; test scope scores the train-fitted model on the held-out
    test set. Test-scope levels with n < 30 (international-yes,
    special-needs-yes) are omitted by ``fairness.fairness_table``;
    the omission is printed so the caller can record it.
    """
    rows: list[pd.DataFrame] = []
    for variant in ["enrolment-only", "full"]:
        x, y = classify.make_features(students, variant)
        x_train, x_test, y_train, y_test = classify.split_data(x, y)
        test_frame = students.loc[x_test.index]
        for model in classify.MODELS:
            # Full scope: re-train on all data, score the full cohort.
            full_pipe = classify.fit_pipeline(x, y, model)
            full_pred, full_proba = classify.predict_pipeline(full_pipe, x)
            # Test scope: train-fitted model, held-out test rows.
            test_pipe = classify.fit_pipeline(x_train, y_train, model)
            test_pred, test_proba = classify.predict_pipeline(test_pipe, x_test)
            for grouping in fairness.FAIRNESS_GROUPINGS:
                full_table = fairness.fairness_table(
                    students,
                    y.to_numpy(),
                    full_pred,
                    full_proba,
                    grouping,
                    "full",
                )
                test_table = fairness.fairness_table(
                    test_frame,
                    y_test.to_numpy(),
                    test_pred,
                    test_proba,
                    grouping,
                    "test",
                )
                for table, scope in [(full_table, "full"), (test_table, "test")]:
                    gaps = fairness.gap_metrics(table)
                    table = table.copy()
                    table["model"] = model
                    table["variant"] = variant
                    table["scope"] = scope
                    table["demographic_parity_diff"] = gaps["demographic_parity_diff"]
                    table["equal_opportunity_diff"] = gaps["equal_opportunity_diff"]
                    rows.append(table)
                # Record the n < 30 omissions once (first combo only).
                if model == "logistic_regression" and variant == "enrolment-only":
                    for omitted_scope in ["full", "test"]:
                        for level in _omitted_levels(
                            students, test_frame, grouping, omitted_scope
                        ):
                            print(
                                f"fairness: omitted {grouping} / {level} "
                                f"from {omitted_scope} scope (n < 30)"
                            )
    combined = pd.concat(rows, ignore_index=True)
    return combined[
        [
            "model",
            "variant",
            "scope",
            "grouping",
            "level",
            "n",
            "observed_rate",
            "ci_low",
            "ci_high",
            "predicted_positive_rate",
            "recall_dropout",
            "demographic_parity_diff",
            "equal_opportunity_diff",
        ]
    ]


def _omitted_levels(
    students: pd.DataFrame,
    test_frame: pd.DataFrame,
    grouping: str,
    scope: str,
) -> list[str]:
    """Levels with n < 30 in the given scope (for the omission record)."""
    frame = students if scope == "full" else test_frame
    col = stats.GROUPING_COLUMNS[grouping]
    omitted: list[str] = []
    for value, level_frame in frame.groupby(col, sort=True):
        if len(level_frame) < 30:
            omitted.append(stats.level_label(grouping, value))
    return omitted


def build_risk_bands(students: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Risk bands + flagged students from the primary model (LR full).

    The primary model is re-trained on all 4,424 students; bands are
    low < 20% / medium 20–50% / high > 50% predicted dropout
    probability, and the high band is the at-risk flag (plan §3.1).
    """
    pipe = classify.fit_primary(students)
    x, _ = classify.make_features(students, "full")
    _, proba = classify.predict_pipeline(pipe, x)
    frame = students.copy()
    frame["predicted_probability"] = np.round(proba, 6)
    frame["risk_band"] = [stats.risk_band(p) for p in proba]
    band_rows: list[dict[str, object]] = []
    for band, (low, high) in [
        ("low", (0.0, 0.20)),
        ("medium", (0.20, 0.50)),
        ("high", (0.50, 1.0)),
    ]:
        level_frame = frame[frame["risk_band"] == band]
        band_rows.append(
            {
                "band": band,
                "n": len(level_frame),
                "observed_dropout_rate": round(float(level_frame["dropout"].mean()), 6),
                "threshold_low": low,
                "threshold_high": high,
            }
        )
    flagged = frame[frame["risk_band"] == "high"].copy()
    # An empty join would read back from CSV as NaN — record explicitly
    # that no listed factor fired (3 of the 1,221 flagged students).
    flagged["risk_factors"] = flagged.apply(
        lambda r: "; ".join(stats.risk_factors(r)) or "none_listed", axis=1
    )
    flagged = flagged.sort_values("predicted_probability", ascending=False).reset_index(
        drop=True
    )
    at_risk = pd.DataFrame(
        {
            "predicted_probability": flagged["predicted_probability"],
            "risk_band": flagged["risk_band"],
            "risk_factors": flagged["risk_factors"],
            "age_band": flagged["age_band"],
            "gender": flagged["Gender"].map(lambda v: "female" if v == 0 else "male"),
            "scholarship": flagged["Scholarship holder"].astype(int),
            "debtor": flagged["Debtor"].astype(int),
            "tuition": flagged["Tuition fees up to date"].astype(int),
            "sem1_approved": flagged["Curricular units 1st sem (approved)"].astype(int),
            "sem2_grade": flagged["Curricular units 2nd sem (grade)"].astype(float),
            "dropout": flagged["dropout"].astype(int),
        }
    )
    return pd.DataFrame(band_rows), at_risk


def build_sqlite(students: pd.DataFrame, db_path: Path) -> None:
    """Load the students table into SQLite (4,424 rows, 41 columns)."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()
    with sqlite3.connect(db_path) as conn:
        students.to_sql("students", conn, index=False)
        conn.commit()


def build_processed(raw_path: Path, processed_dir: Path) -> None:
    """Build all frozen processed files from the raw CSV."""
    processed_dir.mkdir(parents=True, exist_ok=True)
    students = add_derived(load_raw(raw_path))
    students_out = students[
        SOURCE_COLUMNS + ["dropout", "age_band", "marital_pooled", "nationality_pooled"]
    ]
    students_out.to_csv(processed_dir / "students.csv", index=False)
    build_summaries(students).to_csv(
        processed_dir / "summaries.csv", index=False, float_format="%.6f"
    )
    build_inference(students).to_csv(
        processed_dir / "inference.csv", index=False, float_format="%.6f"
    )
    build_classifier_metrics(students).to_csv(
        processed_dir / "classifier_metrics.csv", index=False, float_format="%.6f"
    )
    build_fairness(students).to_csv(
        processed_dir / "fairness.csv", index=False, float_format="%.6f"
    )
    risk_bands, at_risk = build_risk_bands(students)
    risk_bands.to_csv(
        processed_dir / "risk_bands.csv", index=False, float_format="%.6f"
    )
    at_risk.to_csv(processed_dir / "at_risk.csv", index=False)
    build_sqlite(students_out, processed_dir / "students.sqlite")
    # Verify the SQL queries against the CSV summaries, exactly.
    sql = run_queries(processed_dir / "students.sqlite")
    summaries = pd.read_csv(processed_dir / "summaries.csv")
    target_counts = {
        str(row["target"]): int(row["n"]) for _, row in sql["target_dist"].iterrows()
    }
    assert target_counts == {
        "Graduate": 2209,
        "Dropout": 1421,
        "Enrolled": 794,
    }, target_counts
    for key, grouping in [
        ("dropout_by_gender", "gender"),
        ("dropout_by_scholarship", "scholarship"),
        ("dropout_by_age_band", "age_band"),
    ]:
        group_rows = summaries[summaries["grouping"] == grouping]
        assert len(sql[key]) == len(group_rows), (key, len(sql[key]), len(group_rows))
        level_col = {
            "dropout_by_gender": "gender",
            "dropout_by_scholarship": "scholarship",
            "dropout_by_age_band": "age_band",
        }[key]
        for _, row in sql[key].iterrows():
            match = group_rows[
                group_rows["level"].map(_level_str)
                == stats.level_label(grouping, row[level_col])
            ]
            assert len(match) == 1, (key, row[level_col])
            assert int(row["n"]) == int(match.iloc[0]["n"])
            # summaries.csv rounds rates to 6 decimals; allow that.
            assert (
                abs(float(row["dropout_rate"]) - float(match.iloc[0]["dropout_rate"]))
                < 1e-6
            )


def generate_synthetic(raw_dir: Path) -> Path:
    """Synthetic fallback (seed 42) — clearly-marked file only.

    Calibrated to the probed distributions (brief §4): 4,424 rows,
    the same 37 columns, Target 32.12% Dropout / 17.95% Enrolled /
    49.93% Graduate, group sizes matching the probed counts. The
    file never overwrites the real raw file.
    """
    rng = np.random.default_rng(42)
    n = 4424
    # Covariates with the probed marginal counts (exact, via shuffles).
    gender = np.array([0] * 2868 + [1] * 1556)
    rng.shuffle(gender)
    scholarship = np.array([1] * 1099 + [0] * 3325)
    rng.shuffle(scholarship)
    debtor = np.array([1] * 503 + [0] * 3921)
    rng.shuffle(debtor)
    tuition = np.array([0] * 528 + [1] * 3896)
    rng.shuffle(tuition)
    age_band_idx = np.array([0] * 1952 + [1] * 1334 + [2] * 427 + [3] * 711)
    rng.shuffle(age_band_idx)
    age = np.where(
        age_band_idx == 0,
        rng.integers(17, 20, n),
        np.where(
            age_band_idx == 1,
            rng.integers(20, 25, n),
            np.where(
                age_band_idx == 2, rng.integers(25, 30, n), rng.integers(30, 71, n)
            ),
        ),
    )
    sem1_zero = np.array([True] * 718 + [False] * 3706)
    rng.shuffle(sem1_zero)
    sem2_zero = np.array([True] * 870 + [False] * 3554)
    rng.shuffle(sem2_zero)
    marital = np.array([1] * 3919 + [2] * 379 + [3] * 4 + [4] * 91 + [5] * 25 + [6] * 6)
    rng.shuffle(marital)
    nationality = np.array(
        [1] * 4314
        + [41] * 38
        + [26] * 14
        + [6] * 13
        + [22] * 13
        + [24] * 5
        + [100] * 3
        + [11] * 3
        + [103] * 3
        + [62] * 2
        + [21] * 2
        + [101] * 2
        + [25] * 2
        + [2] * 2
        + [105] * 2
        + [32, 13, 109, 108, 14, 17]
    )
    rng.shuffle(nationality)
    # Risk score from the probed signals; dropout goes to the top
    # 1,421 scores so the target counts are exact and the conditional
    # rates track the probed ones.
    score = (
        2.2 * (tuition == 0)
        + 1.8 * sem1_zero
        + 1.6 * sem2_zero
        + 0.9 * debtor
        + 0.9 * (age >= 25)
        + 0.9 * (scholarship == 0)
        + 0.6 * gender
        + 0.3 * rng.standard_normal(n)
    )
    order = np.argsort(-score)
    target = np.array(["Graduate"] * n, dtype=object)
    target[order[:1421]] = "Dropout"
    enrolled_idx = rng.choice(order[1421:], size=794, replace=False)
    target[enrolled_idx] = "Enrolled"
    sem1_approved = np.where(sem1_zero, 0, rng.integers(1, 7, n))
    sem2_grade = np.where(sem2_zero, 0.0, np.round(rng.uniform(10, 19, n), 3))
    frame = pd.DataFrame(
        {
            "Marital Status": marital,
            "Application mode": rng.integers(1, 18, n),
            "Application order": rng.integers(1, 10, n),
            "Course": rng.choice(
                [
                    171,
                    8014,
                    9003,
                    9070,
                    9085,
                    9119,
                    9130,
                    9147,
                    9238,
                    9254,
                    9500,
                    9556,
                    9670,
                    9773,
                    9853,
                    9991,
                    33,
                ],
                n,
            ),
            "Daytime/evening attendance": rng.choice([1, 0], n, p=[0.89, 0.11]),
            "Previous qualification": rng.integers(1, 5, n),
            "Previous qualification (grade)": rng.integers(95, 200, n),
            "Nacionality": nationality,
            "Mother's qualification": rng.integers(1, 35, n),
            "Father's qualification": rng.integers(1, 35, n),
            "Mother's occupation": rng.integers(0, 10, n),
            "Father's occupation": rng.integers(0, 10, n),
            "Admission grade": np.round(rng.uniform(95, 190, n), 1),
            "Displaced": rng.choice([1, 0], n, p=[0.55, 0.45]),
            "Educational special needs": rng.choice([1, 0], n, p=[0.01, 0.99]),
            "Debtor": debtor,
            "Tuition fees up to date": tuition,
            "Gender": gender,
            "Scholarship holder": scholarship,
            "Age at enrollment": age,
            "International": (nationality != 1).astype(int),
            "Curricular units 1st sem (credited)": rng.integers(0, 7, n),
            "Curricular units 1st sem (enrolled)": rng.integers(0, 7, n),
            "Curricular units 1st sem (evaluations)": rng.integers(0, 7, n),
            "Curricular units 1st sem (approved)": sem1_approved,
            "Curricular units 1st sem (grade)": np.where(
                sem1_zero, 0.0, np.round(rng.uniform(10, 19, n), 3)
            ),
            "Curricular units 1st sem (without evaluations)": rng.integers(0, 3, n),
            "Curricular units 2nd sem (credited)": rng.integers(0, 7, n),
            "Curricular units 2nd sem (enrolled)": rng.integers(0, 7, n),
            "Curricular units 2nd sem (evaluations)": rng.integers(0, 7, n),
            "Curricular units 2nd sem (approved)": np.where(
                sem2_zero, 0, rng.integers(1, 7, n)
            ),
            "Curricular units 2nd sem (grade)": sem2_grade,
            "Curricular units 2nd sem (without evaluations)": rng.integers(0, 3, n),
            "Unemployment rate": rng.choice(
                [7.6, 8.9, 10.8, 11.1, 12.7, 13.9, 15.5, 16.2, 9.4, 8.9], n
            ),
            "Inflation rate": rng.choice(
                [0.3, 0.6, 1.4, -0.8, 2.3, 1.1, 0.7, 1.0, 0.4], n
            ),
            "GDP": rng.choice([0.8, 1.2, 1.7, 2.1, -0.5, 1.8, 2.4, 0.9, 1.5, 2.0], n),
            "Target": target,
        }
    )
    raw_dir.mkdir(parents=True, exist_ok=True)
    dest = raw_dir / SYNTHETIC_NAME
    frame[SOURCE_COLUMNS].to_csv(dest, index=False)
    return dest


def write_data_source(students: pd.DataFrame, synthetic: bool) -> None:
    """Write data_source.json (live mode only — offline never clobbers it)."""
    record = {
        "source": "UCI Machine Learning Repository, dataset 697",
        "title": "Predict Students' Dropout and Academic Success "
        "(Realinho, Martins, Machado & Baptista, 2021)",
        "doi": "10.24432/C5MC89",
        "download_url": DATA_URL,
        "fetch_date": FETCH_DATE,
        "file_md5": DATA_MD5 if not synthetic else None,
        "synthetic": synthetic,
        "seed": 42 if synthetic else None,
        "rows_total": len(students),
        "columns": 37,
        "target_counts": {
            target: int((students["Target"] == target).sum())
            for target in ["Graduate", "Dropout", "Enrolled"]
        },
        "files": sorted(p.name for p in RAW_DIR.iterdir() if p.is_file()),
    }
    DATA_SOURCE.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n")


def main() -> None:
    """CLI entry point: --live downloads, --offline/--use-cache replays."""
    parser = argparse.ArgumentParser(description="Day 26 data pipeline")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--live", action="store_true")
    group.add_argument("--offline", action="store_true")
    group.add_argument("--use-cache", action="store_true")
    args = parser.parse_args()

    if args.live:
        raw_path = RAW_DIR / RAW_NAME
        synthetic = False
        try:
            download_csv(DATA_URL, raw_path)
        except (requests.RequestException, ValueError) as exc:
            print(
                f"live download failed ({exc}) — using synthetic fallback",
                file=sys.stderr,
            )
            raw_path = generate_synthetic(RAW_DIR)
            synthetic = True
        build_processed(raw_path, PROCESSED_DIR)
        students = pd.read_csv(PROCESSED_DIR / "students.csv")
        write_data_source(students, synthetic=synthetic)
        print(
            f"live fetch complete: {len(students)} students "
            f"({'synthetic' if synthetic else 'live data'})"
        )
        return

    # Offline / use-cache: rebuild from the committed raw, no network.
    if not (RAW_DIR / RAW_NAME).exists() and not (RAW_DIR / SYNTHETIC_NAME).exists():
        print(
            "offline: raw files missing — run --live once, or place the "
            "downloaded data.csv in data/raw/",
            file=sys.stderr,
        )
        raise SystemExit(1)
    raw_path = RAW_DIR / RAW_NAME
    if not raw_path.exists():
        raw_path = RAW_DIR / SYNTHETIC_NAME
    build_processed(raw_path, PROCESSED_DIR)
    students = pd.read_csv(PROCESSED_DIR / "students.csv")
    if not DATA_SOURCE.exists():
        write_data_source(students, synthetic=raw_path.name == SYNTHETIC_NAME)
        print("offline: data_source.json written (no live record existed)")
    else:
        print("offline: data_source.json left untouched (live record kept)")
    print(f"offline rebuild complete: {len(students)} students")


if __name__ == "__main__":
    main()
