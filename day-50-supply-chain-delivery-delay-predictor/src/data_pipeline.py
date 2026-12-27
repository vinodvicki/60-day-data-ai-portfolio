"""Fetch / load Cargo 2000 and rebuild every processed table.

Online mode downloads the UCI zip, stores the raw CSV as deterministic
gzip (the plain CSV is 1,145,229 B, above the 1 MB/file commit rule;
decompressed bytes are identical to the UCI file) and writes
``data/data_source.json`` provenance. ``--offline`` rebuilds processed
tables from the committed gzip only and never touches provenance.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import urllib.request
import zipfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd

from src.features import build_labels
from src.model import evaluate_all

ROOT = Path(__file__).resolve().parents[1]
RAW_GZ = ROOT / "data" / "raw" / "c2k_data_comma.csv.gz"
PROCESSED_DIR = ROOT / "data" / "processed"
SOURCE_JSON = ROOT / "data" / "data_source.json"
DOWNLOAD_URL = (
    "https://archive.ics.uci.edu/static/public/382/"
    "cargo+2000+freight+tracking+and+tracing.zip"
)
SCORE_TABLES = {"validation_predictions", "test_predictions", "priority_list"}


def sha256_hex(data: bytes) -> str:
    """SHA-256 hex digest."""
    return hashlib.sha256(data).hexdigest()


def fetch_raw() -> tuple[bytes, int]:
    """Download the UCI zip; return (csv_bytes, zip_bytes_len)."""
    request = urllib.request.Request(
        DOWNLOAD_URL, headers={"User-Agent": "Mozilla/5.0"}
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        zip_bytes = response.read()
    archive = zipfile.ZipFile(io.BytesIO(zip_bytes))
    csv_bytes = archive.read("c2k_data_comma.csv")
    return csv_bytes, len(zip_bytes)


def store_raw(csv_bytes: bytes) -> bytes:
    """Write deterministic gzip (mtime=0); return the gz bytes."""
    gz_bytes = gzip.compress(csv_bytes, compresslevel=9, mtime=0)
    RAW_GZ.parent.mkdir(parents=True, exist_ok=True)
    RAW_GZ.write_bytes(gz_bytes)
    return gz_bytes


def load_raw() -> pd.DataFrame:
    """Load committed raw gzip, drop the trailing blank row, sort by nr."""
    csv_bytes = gzip.decompress(RAW_GZ.read_bytes())
    df = pd.read_csv(io.BytesIO(csv_bytes), na_values="?")
    df = df.dropna(subset=["nr"]).copy()
    df["nr"] = df["nr"].astype(int)
    return df.sort_values("nr").reset_index(drop=True)


def data_quality_table(df: pd.DataFrame, labels: pd.DataFrame) -> pd.DataFrame:
    """Row/column/missingness/label summary for provenance checks."""
    rows: list[dict[str, Any]] = [
        {"check": "rows", "value": float(len(df))},
        {"check": "columns", "value": float(len(df.columns))},
        {"check": "late_positives", "value": float(labels["late"].sum())},
        {"check": "late_prevalence", "value": float(labels["late"].mean())},
        {"check": "dlv_late_prevalence", "value": float(labels["dlv_late"].mean())},
        {
            "check": "any_leg_late_prevalence",
            "value": float(labels["any_leg_late"].mean()),
        },
        {
            "check": "median_delay_min_late_only",
            "value": float(labels.loc[labels["late"] == 1, "delay_min"].median()),
        },
        {
            "check": "median_outgoing_planned_min",
            "value": float(labels["outgoing_planned_min"].median()),
        },
        {
            "check": "median_outgoing_effective_min",
            "value": float(labels["outgoing_effective_min"].median()),
        },
        {
            "check": "missing_cells_total",
            "value": float(df.isna().sum().sum()),
        },
        {
            "check": "duplicate_nr",
            "value": float(df["nr"].duplicated().sum()),
        },
    ]
    for legs_value in (1, 2, 3):
        rows.append(
            {
                "check": f"rows_legs_{legs_value}",
                "value": float((df["legs"] == legs_value).sum()),
            }
        )
    return pd.DataFrame(rows)


def write_processed(tables: dict[str, pd.DataFrame]) -> list[Path]:
    """Write processed CSVs deterministically (6 dp; scores 10 dp)."""
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for name in sorted(tables):
        path = PROCESSED_DIR / f"{name}.csv"
        float_format = "%.10f" if name in SCORE_TABLES else "%.6f"
        tables[name].to_csv(path, index=False, float_format=float_format)
        written.append(path)
    return written


def build_tables(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """All processed tables from a loaded raw frame."""
    labels = build_labels(df)
    tables = evaluate_all(df, labels)
    tables["data_quality"] = data_quality_table(df, labels)
    return tables


def write_source_json(
    csv_bytes: bytes, gz_bytes: bytes, zip_len: int, df: pd.DataFrame
) -> None:
    """Provenance record (online fetch mode only)."""
    labels = build_labels(df)
    payload: dict[str, Any] = {
        "columns": len(df.columns),
        "counts": {
            "any_leg_late_prevalence": round(float(labels["any_leg_late"].mean()), 6),
            "dlv_late_prevalence": round(float(labels["dlv_late"].mean()), 6),
            "late_positives": int(labels["late"].sum()),
            "late_prevalence": round(float(labels["late"].mean()), 6),
            "legs_counts": {
                str(int(k)): int(v)
                for k, v in df["legs"].value_counts().sort_index().items()
            },
        },
        "csv_bytes": len(csv_bytes),
        "csv_filename": "c2k_data_comma.csv",
        "csv_sha256": sha256_hex(csv_bytes),
        "dataset": {
            "citation": "Andreas Metzger (2015), UCI Machine Learning Repository",
            "doi": "10.24432/C5559K",
            "licence": "CC BY 4.0",
            "name": "Cargo 2000 Freight Tracking and Tracing",
            "synthetic": False,
            "uci_id": 382,
        },
        "download_url": DOWNLOAD_URL,
        "fetched_at_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "gzip_bytes": len(gz_bytes),
        "gzip_filename": "c2k_data_comma.csv.gz",
        "gzip_note": (
            "plain CSV exceeds the 1 MB/file commit rule; committed "
            "gzip decompresses byte-identically to the UCI CSV"
        ),
        "header": list(df.columns),
        "label_definition": (
            "outgoing leg total effective duration > total planned "
            "duration (minutes, RCS/DEP/RCF/DLV stages present)"
        ),
        "modifications": (
            "none to raw values; trailing blank row dropped on load; "
            "derived columns in processed files only"
        ),
        "offline_note": "--offline reproduces every processed figure "
        "from the committed gzip and does not modify this file",
        "rows": len(df),
        "synthetic": False,
        "zip_bytes": zip_len,
    }
    SOURCE_JSON.write_text(
        json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )


def main() -> None:
    """CLI: fetch (default) or --offline rebuild."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--offline",
        action="store_true",
        help="rebuild processed tables from committed raw gzip only",
    )
    args = parser.parse_args()
    if args.offline:
        df = load_raw()
        written = write_processed(build_tables(df))
        print(f"offline rebuild: {len(df)} rows, {len(written)} tables")
        return
    csv_bytes, zip_len = fetch_raw()
    gz_bytes = store_raw(csv_bytes)
    df = load_raw()
    write_source_json(csv_bytes, gz_bytes, zip_len, df)
    written = write_processed(build_tables(df))
    print(
        f"fetched {len(df)} rows; csv {len(csv_bytes)} B "
        f"sha256 {sha256_hex(csv_bytes)}; gzip {len(gz_bytes)} B; "
        f"{len(written)} processed tables"
    )


if __name__ == "__main__":
    main()
