"""Fetch AI4I 2020 (UCI 601) and build every processed table.

Default: live fetch (stdlib urllib/zipfile, one request, retries on
429/5xx) + assertions + processed build. ``--offline``: rebuild
processed from the committed raw CSV, no network, byte-identical
output, never touches ``data_source.json`` or the raw file.

The dataset is synthetic simulated records with deterministic published
failure rules; assertions verify that claim instead of assuming it.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import time
import urllib.error
import urllib.request
import zipfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd

try:
    from src import features, model
except ImportError:  # pragma: no cover - direct src/ execution
    import features  # type: ignore[no-redef]
    import model  # type: ignore[no-redef]

ROOT = Path(__file__).resolve().parent.parent
RAW_PATH = ROOT / "data" / "raw" / "ai4i2020.csv"
PROCESSED_DIR = ROOT / "data" / "processed"
SOURCE_PATH = ROOT / "data" / "data_source.json"
DOWNLOAD_URL = (
    "https://archive.ics.uci.edu/static/public/601/"
    "ai4i+2020+predictive+maintenance+dataset.zip"
)
EXPECTED_HEADER = [
    "UDI",
    "Product ID",
    "Type",
    "Air temperature [K]",
    "Process temperature [K]",
    "Rotational speed [rpm]",
    "Torque [Nm]",
    "Tool wear [min]",
    "Machine failure",
    "TWF",
    "HDF",
    "PWF",
    "OSF",
    "RNF",
]
EXPECTED_TYPE_COUNTS = {"L": 6000, "M": 2997, "H": 1003}
EXPECTED_MODE_COUNTS = {"TWF": 46, "HDF": 115, "PWF": 95, "OSF": 98, "RNF": 19}
EXPECTED_FAILURES = 339
PROCESSED_TABLES = [
    "split_summary",
    "data_quality",
    "class_and_type_summary",
    "cv_summary",
    "model_metrics",
    "alert_budget",
    "threshold_sweep",
    "calibration_bins",
    "per_mode_recall",
    "permutation_importance",
    "validation_predictions",
    "test_predictions",
    "priority_list",
]


def fetch_zip(url: str = DOWNLOAD_URL) -> bytes:
    """Download the UCI zip (max 3 attempts, backoff 1/2/4 s, 30 s)."""
    last_error: Exception | None = None
    for attempt, delay in enumerate((1, 2, 4)):
        request = urllib.request.Request(
            url, headers={"User-Agent": "day49-predictive-maintenance/1.0"}
        )
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                payload: bytes = response.read()
            return payload
        except urllib.error.HTTPError as exc:
            last_error = exc
            if exc.code not in (429, 500, 502, 503, 504) or attempt == 2:
                raise
        except urllib.error.URLError as exc:
            last_error = exc
            if attempt == 2:
                raise
        time.sleep(delay)
    raise RuntimeError(f"download failed: {last_error}")  # pragma: no cover


def extract_csv(zip_bytes: bytes) -> bytes:
    """Extract ai4i2020.csv byte-for-byte from the downloaded zip."""
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as archive:
        names = [n for n in archive.namelist() if n.endswith("ai4i2020.csv")]
        if len(names) != 1:
            raise ValueError(f"expected one ai4i2020.csv in zip, got {names}")
        return archive.read(names[0])


def load_frame(csv_bytes: bytes) -> pd.DataFrame:
    """Parse raw CSV bytes without altering values."""
    return pd.read_csv(io.BytesIO(csv_bytes))


def discrepancy_counts(df: pd.DataFrame) -> dict[str, Any]:
    """Label-vs-OR mismatch and overlap counts (disclosed, not repaired)."""
    mode_or = (df[features.MODE_COLUMNS].sum(axis=1) > 0).astype(int)
    failure = df["Machine failure"]
    per_mode_not_failure = {
        mode: int(((df[mode] == 1) & (failure == 0)).sum())
        for mode in features.MODE_COLUMNS
    }
    return {
        "failures_with_no_mode": int(((failure == 1) & (mode_or == 0)).sum()),
        "mode_flag_but_not_failure": int(((failure == 0) & (mode_or == 1)).sum()),
        "per_mode_flag_but_not_failure": per_mode_not_failure,
        "rows_with_multiple_modes": int(
            (df[features.MODE_COLUMNS].sum(axis=1) >= 2).sum()
        ),
        "mode_positives_sum": int(df[features.MODE_COLUMNS].sum().sum()),
    }


def rule_column_match(df: pd.DataFrame) -> dict[str, bool]:
    """Computed HDF/PWF/OSF flags exactly equal the published columns."""
    flags = features.rule_flags(df)
    return {
        "HDF": bool((flags["hdf_rule"].to_numpy() == df["HDF"].to_numpy()).all()),
        "PWF": bool((flags["pwf_rule"].to_numpy() == df["PWF"].to_numpy()).all()),
        "OSF": bool((flags["osf_rule"].to_numpy() == df["OSF"].to_numpy()).all()),
    }


def assert_dataset(df: pd.DataFrame) -> None:
    """Hard assertions (plan section 2); any mismatch stops the build."""
    if list(df.columns) != EXPECTED_HEADER:
        raise ValueError(f"header mismatch: {list(df.columns)}")
    if df.shape != (10000, 14):
        raise ValueError(f"shape mismatch: {df.shape}")
    if int(df.isna().sum().sum()) != 0:
        raise ValueError("missing values present")
    if sorted(df["UDI"].tolist()) != list(range(1, 10001)):
        raise ValueError("UDI is not exactly 1-10000 distinct")
    letters = df["Product ID"].astype(str).str[0]
    if not bool((letters == df["Type"]).all()):
        raise ValueError("Product ID first letter != Type on some row")
    type_counts = df["Type"].value_counts().to_dict()
    if type_counts != EXPECTED_TYPE_COUNTS:
        raise ValueError(f"Type counts mismatch: {type_counts}")
    if int(df["Machine failure"].sum()) != EXPECTED_FAILURES:
        raise ValueError(f"failures != {EXPECTED_FAILURES}")
    mode_counts = {m: int(df[m].sum()) for m in features.MODE_COLUMNS}
    if mode_counts != EXPECTED_MODE_COUNTS:
        raise ValueError(f"mode counts mismatch: {mode_counts}")
    for col in ["Machine failure", *features.MODE_COLUMNS]:
        if set(df[col].unique().tolist()) - {0, 1}:
            raise ValueError(f"{col} is not binary")
    if bool((df[features.TORQUE] < 0).any()):
        raise ValueError("negative torque")
    if bool((df[features.TOOL_WEAR] < 0).any()):
        raise ValueError("negative tool wear")
    if bool((df[features.SPEED] <= 0).any()):
        raise ValueError("non-positive rotational speed")
    match = rule_column_match(df)
    if not all(match.values()):
        raise ValueError(f"rule flags do not match published columns: {match}")


def data_quality_table(df: pd.DataFrame) -> pd.DataFrame:
    """Fixed-order check/value/detail disclosure table."""
    disc = discrepancy_counts(df)
    match = rule_column_match(df)
    rows: list[dict[str, str]] = []

    def add(check: str, value: Any, detail: str) -> None:
        rows.append({"check": check, "value": str(value), "detail": detail})

    add("shape", f"{df.shape[0]}x{df.shape[1]}", "rows x columns")
    add("header", ",".join(df.columns), "exact published header asserted")
    add("missing_values", int(df.isna().sum().sum()), "no missing values")
    for product_type in ("L", "M", "H"):
        add(
            f"type_count_{product_type}",
            int((df["Type"] == product_type).sum()),
            "documented mix 50/30/20 percent does not match the CSV",
        )
    add("machine_failure_positives", int(df["Machine failure"].sum()), "3.39% of 10000")
    documented = {"TWF": "51 documented", "RNF": "5 documented"}
    for mode in features.MODE_COLUMNS:
        add(
            f"mode_positives_{mode}",
            int(df[mode].sum()),
            documented.get(mode, "matches documented count"),
        )
    add(
        "failures_with_no_mode",
        disc["failures_with_no_mode"],
        "Machine failure=1 but no mode flag; data not repaired",
    )
    add(
        "mode_flag_but_not_failure",
        disc["mode_flag_but_not_failure"],
        "a mode flag set but Machine failure=0; data not repaired",
    )
    for mode in features.MODE_COLUMNS:
        add(
            f"mode_{mode}_but_not_failure",
            disc["per_mode_flag_but_not_failure"][mode],
            "per-mode label-vs-OR mismatch",
        )
    add(
        "rows_with_multiple_modes",
        disc["rows_with_multiple_modes"],
        f"mode positives sum to {disc['mode_positives_sum']} > 339 failures",
    )
    for mode in ("HDF", "PWF", "OSF"):
        add(
            f"rule_column_match_{mode}",
            str(match[mode]).lower(),
            "computed rule flag exactly equals published column on all rows",
        )
    add(
        "udi_vs_uid",
        "UDI",
        "CSV header says UDI; UCI feature table says UID (disclosed)",
    )
    for col in features.PROCESS_COLUMNS:
        add(
            f"sensor_range_{col}",
            f"{df[col].min()} to {df[col].max()}",
            "observed min to max in the published file",
        )
    return pd.DataFrame(rows)


def class_and_type_table(df: pd.DataFrame) -> pd.DataFrame:
    """Failure rate and mode counts per Type (L, M, H) plus overall."""
    rows: list[dict[str, Any]] = []
    for product_type in ("L", "M", "H", "ALL"):
        part = df if product_type == "ALL" else df[df["Type"] == product_type]
        row: dict[str, Any] = {
            "Type": product_type,
            "n": len(part),
            "failures": int(part["Machine failure"].sum()),
            "failure_rate": float(part["Machine failure"].mean()),
        }
        for mode in features.MODE_COLUMNS:
            row[mode] = int(part[mode].sum())
        rows.append(row)
    return pd.DataFrame(rows)


def build_processed(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """All 13 processed tables from the asserted raw frame."""
    assert_dataset(df)
    results = model.run_modelling(df)
    tables: dict[str, pd.DataFrame] = {
        "split_summary": results["split_summary"],
        "data_quality": data_quality_table(df),
        "class_and_type_summary": class_and_type_table(df),
        "cv_summary": results["cv_summary"],
        "model_metrics": results["model_metrics"],
        "alert_budget": results["alert_budget"],
        "threshold_sweep": results["threshold_sweep"],
        "calibration_bins": results["calibration_bins"],
        "per_mode_recall": results["per_mode_recall"],
        "permutation_importance": results["permutation_importance"],
        "validation_predictions": results["validation_predictions"],
        "test_predictions": results["test_predictions"],
        "priority_list": results["priority_list"],
    }
    return tables


def write_processed(
    tables: dict[str, pd.DataFrame], processed_dir: Path = PROCESSED_DIR
) -> None:
    """Write processed CSVs deterministically (6-dp floats, LF endings)."""
    processed_dir.mkdir(parents=True, exist_ok=True)
    # Score-bearing files use 10 dp: at 6 dp Platt-calibrated scores tie
    # and hand-recomputed PR-AUC differed by 1.26e-4 (gate is <1e-4).
    score_files = {
        "validation_predictions",
        "test_predictions",
        "priority_list",
        "threshold_sweep",
    }
    for name in PROCESSED_TABLES:
        tables[name].to_csv(
            processed_dir / f"{name}.csv",
            index=False,
            float_format="%.10f" if name in score_files else "%.6f",
            lineterminator="\n",
        )


def source_record(
    df: pd.DataFrame, zip_bytes: int, csv_bytes: bytes, fetched_at: str
) -> dict[str, Any]:
    """Provenance record written to data/data_source.json on live fetch."""
    disc = discrepancy_counts(df)
    return {
        "dataset": {
            "name": "AI4I 2020 Predictive Maintenance Dataset",
            "uci_id": 601,
            "doi": "10.24432/C5HS5C",
            "licence": "CC BY 4.0",
            "citation": "S. Matzka (2020), UCI Machine Learning Repository",
            "paper_doi": "10.1109/AI4I49448.2020.00023",
            "synthetic": True,
        },
        "download_url": DOWNLOAD_URL,
        "fetched_at_utc": fetched_at,
        "zip_bytes": zip_bytes,
        "csv_filename": "ai4i2020.csv",
        "csv_bytes": len(csv_bytes),
        "csv_sha256": hashlib.sha256(csv_bytes).hexdigest(),
        "rows": int(df.shape[0]),
        "columns": int(df.shape[1]),
        "header": list(df.columns),
        "counts": {
            "failure_positives": int(df["Machine failure"].sum()),
            "prevalence": round(float(df["Machine failure"].mean()), 6),
            "per_mode_positives": {m: int(df[m].sum()) for m in features.MODE_COLUMNS},
            "type_counts": {t: int((df["Type"] == t).sum()) for t in ("L", "M", "H")},
            "label_vs_or_mismatch": disc,
        },
        "rule_column_match": rule_column_match(df),
        "synthetic": False,
        "synthetic_note": (
            "synthetic=false means no locally generated fallback data; "
            "the AI4I 2020 dataset itself is synthetic simulated records"
        ),
        "modifications": "none to raw values; derived columns in processed files only",
        "known_discrepancies": [
            "TWF positives 46 in CSV vs 51 documented",
            "RNF positives 19 in CSV vs 5 documented",
            "Type counts L 6000/M 2997/H 1003 vs documented 50/30/20",
            "Machine failure is not exactly the OR of the mode columns",
            "CSV header UDI vs UCI feature table UID",
        ],
        "offline_note": (
            "--offline reproduces every processed figure from the committed CSV"
        ),
    }


def run_live() -> dict[str, Any]:
    """Fetch, assert, write raw byte-for-byte, provenance and processed."""
    zip_payload = fetch_zip()
    csv_bytes = extract_csv(zip_payload)
    df = load_frame(csv_bytes)
    assert_dataset(df)  # fail loudly before writing anything partial
    RAW_PATH.parent.mkdir(parents=True, exist_ok=True)
    RAW_PATH.write_bytes(csv_bytes)
    fetched_at = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    record = source_record(df, len(zip_payload), csv_bytes, fetched_at)
    SOURCE_PATH.write_text(json.dumps(record, sort_keys=True, indent=2) + "\n")
    write_processed(build_processed(df))
    return record


def run_offline(raw_path: Path = RAW_PATH, processed_dir: Path = PROCESSED_DIR) -> None:
    """Rebuild processed from committed raw; no network, no provenance edit."""
    df = load_frame(raw_path.read_bytes())
    write_processed(build_processed(df), processed_dir)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--offline",
        action="store_true",
        help="rebuild processed from committed raw CSV (no network)",
    )
    args = parser.parse_args()
    if args.offline:
        run_offline()
        print("offline rebuild complete: 13 processed tables")
    else:
        record = run_live()
        print(
            f"fetched ai4i2020.csv: {record['csv_bytes']} bytes, "
            f"sha256 {record['csv_sha256']}"
        )
        print("live build complete: 13 processed tables")


if __name__ == "__main__":
    main()
