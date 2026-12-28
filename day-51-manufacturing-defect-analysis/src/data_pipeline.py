"""Fetch / parse Steel Plates Faults and rebuild every processed table.

Online mode downloads the UCI zip, stores both raw members verbatim
(each <1 MB, committed as the provenance record) and writes
``data/data_source.json`` with SHA-256 hashes. ``--offline`` /
``--use-cache`` rebuilds the 15 processed CSVs from the committed raw
files only, byte-identically, and never touches provenance.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import urllib.request
import zipfile
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.features import (
    ALL_COLUMNS,
    FEATURES,
    INDICATORS,
    build_labels,
    feature_group,
)
from src.metrics import (
    bh_fdr,
    cramers_v,
    kruskal_epsilon_squared,
    standardised_residuals,
)
from src.model import evaluate_all

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"
SOURCE_JSON = ROOT / "data" / "data_source.json"
DOWNLOAD_URL = "https://archive.ics.uci.edu/static/public/198/steel+plates+faults.zip"
EXPECTED_ROWS = 1941
PROBABILITY_TABLES = {"validation_predictions", "test_predictions"}


def sha256_hex(data: bytes) -> str:
    """SHA-256 hex digest."""
    return hashlib.sha256(data).hexdigest()


def fetch_raw() -> tuple[bytes, dict[str, bytes]]:
    """Download the UCI zip; return (zip bytes, member name -> bytes)."""
    request = urllib.request.Request(
        DOWNLOAD_URL, headers={"User-Agent": "Mozilla/5.0"}
    )
    with urllib.request.urlopen(request, timeout=120) as response:
        zip_bytes: bytes = response.read()
    archive = zipfile.ZipFile(io.BytesIO(zip_bytes))
    members = {name: archive.read(name) for name in archive.namelist()}
    return zip_bytes, members


def store_raw(members: dict[str, bytes]) -> None:
    """Write the two raw members verbatim into data/raw/."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    for name in ("Faults.NNA", "Faults27x7_var"):
        if name not in members:
            raise ValueError(f"zip member missing: {name} (have {sorted(members)})")
        (RAW_DIR / name).write_bytes(members[name])


def parse_raw(matrix_text: str, var_text: str) -> pd.DataFrame:
    """Parse the headerless whitespace matrix using the variable list."""
    columns = var_text.split()
    if columns != ALL_COLUMNS:
        raise ValueError(f"column list mismatch: {columns}")
    df = pd.read_csv(io.StringIO(matrix_text), sep=r"\s+", header=None, names=columns)
    if df.shape != (EXPECTED_ROWS, len(ALL_COLUMNS)):
        raise ValueError(
            f"expected {(EXPECTED_ROWS, len(ALL_COLUMNS))}, got {df.shape}"
        )
    return df


def load_raw() -> pd.DataFrame:
    """Load committed raw files (offline path; file order preserved)."""
    matrix = (RAW_DIR / "Faults.NNA").read_text(encoding="utf-8")
    variables = (RAW_DIR / "Faults27x7_var").read_text(encoding="utf-8")
    return parse_raw(matrix, variables)


def class_summary(df: pd.DataFrame, labels: pd.Series) -> pd.DataFrame:
    """Pareto source: counts descending, share among recorded faults."""
    counts = labels.value_counts()
    total = len(df)
    rows: list[dict[str, Any]] = []
    cumulative = 0.0
    for rank, (fault, count) in enumerate(counts.items(), start=1):
        share = 100.0 * int(count) / total
        cumulative += share
        rows.append(
            {
                "fault_type": str(fault),
                "count": int(count),
                "share_among_faults_pct": share,
                "cumulative_share_pct": cumulative,
                "rank": rank,
                "is_catch_all": int(fault == "Other_Faults"),
            }
        )
    return pd.DataFrame(rows)


def data_quality(df: pd.DataFrame, labels: pd.Series) -> pd.DataFrame:
    """Shape, missingness, label/steel checks, duplicates, redundancy."""
    rows: list[dict[str, Any]] = [
        {"check": "rows", "value": float(len(df)), "detail": "recorded faults"},
        {"check": "columns", "value": float(len(df.columns)), "detail": "27+7"},
        {"check": "features", "value": float(len(FEATURES)), "detail": ""},
        {"check": "indicators", "value": float(len(INDICATORS)), "detail": ""},
        {
            "check": "missing_total",
            "value": float(df.isna().sum().sum()),
            "detail": "",
        },
    ]
    for column in ALL_COLUMNS:
        rows.append(
            {
                "check": f"missing_{column}",
                "value": float(df[column].isna().sum()),
                "detail": "",
            }
        )
    row_sums = df[INDICATORS].sum(axis=1)
    rows += [
        {
            "check": "indicator_rowsum_violations",
            "value": float((row_sums != 1).sum()),
            "detail": "rows with indicator sum != 1",
        },
        {
            "check": "indicator_nonbinary_values",
            "value": float((~df[INDICATORS].isin([0, 1])).sum().sum()),
            "detail": "indicator values outside {0, 1}",
        },
        {
            "check": "a300_plus_a400_violations",
            "value": float(
                ((df["TypeOfSteel_A300"] + df["TypeOfSteel_A400"]) != 1).sum()
            ),
            "detail": "steel one-hot pair not complementary",
        },
        {
            "check": "duplicate_rows",
            "value": float(df.duplicated().sum()),
            "detail": "exact duplicates across all 34 columns",
        },
        {
            "check": "constant_columns",
            "value": float(sum(df[c].nunique() == 1 for c in ALL_COLUMNS)),
            "detail": ", ".join(c for c in ALL_COLUMNS if df[c].nunique() == 1),
        },
        {
            "check": "fault_types_present",
            "value": float(labels.nunique()),
            "detail": ", ".join(sorted(labels.unique())),
        },
    ]
    derived = FEATURES[14:]
    corr = df[derived].corr(method="spearman").abs()
    pairs = sorted(
        (
            (float(corr.loc[a, b]), a, b)
            for i, a in enumerate(derived)
            for b in derived[i + 1 :]
        ),
        reverse=True,
    )
    for rank, (value, a, b) in enumerate(pairs[:3], start=1):
        rows.append(
            {
                "check": f"derived_spearman_top{rank}",
                "value": value,
                "detail": f"|Spearman| {a} vs {b} (empirical redundancy)",
            }
        )
    return pd.DataFrame(rows)


def _median_iqr(values: pd.Series) -> tuple[float, float, float]:
    return (
        float(values.median()),
        float(values.quantile(0.25)),
        float(values.quantile(0.75)),
    )


def process_associations(df: pd.DataFrame, labels: pd.Series) -> pd.DataFrame:
    """Steel-type mix, thickness/conveyor by class, confounding check.

    Associations only — no causal language. BH-FDR across the three
    headline tests (steel chi-square, thickness KW, conveyor KW).
    """
    work = df.assign(fault_type=labels.to_numpy())
    work["steel_type"] = np.where(work["TypeOfSteel_A300"] == 1, "A300", "A400")
    rows: list[dict[str, Any]] = []

    table = pd.crosstab(work["steel_type"], work["fault_type"]).reindex(
        index=["A300", "A400"], columns=INDICATORS, fill_value=0
    )
    chi2, p_steel, v_steel = cramers_v(table.to_numpy())
    residuals = standardised_residuals(table.to_numpy())
    for i, steel in enumerate(["A300", "A400"]):
        steel_total = int(table.loc[steel].sum())
        for j, fault in enumerate(INDICATORS):
            n = int(table.loc[steel, fault])
            rows.append(
                {
                    "analysis": "steel_type_mix",
                    "variable": "TypeOfSteel",
                    "category": steel,
                    "fault_type": fault,
                    "n": n,
                    "share_within_category_pct": 100.0 * n / steel_total,
                    "median": np.nan,
                    "q1": np.nan,
                    "q3": np.nan,
                    "test": "chi_square",
                    "test_statistic": chi2,
                    "effect_size_name": "cramers_v",
                    "effect_size": v_steel,
                    "p_value": p_steel,
                    "p_value_bh": np.nan,
                    "std_residual": float(residuals[i, j]),
                }
            )

    kw_p: dict[str, float] = {}
    for variable in ("Steel_Plate_Thickness", "Length_of_Conveyer"):
        groups = [
            work.loc[work["fault_type"] == fault, variable].to_numpy(dtype=float)
            for fault in INDICATORS
        ]
        h_stat, p_value, epsilon2 = kruskal_epsilon_squared(groups)
        kw_p[variable] = p_value
        for fault in INDICATORS:
            subset = work.loc[work["fault_type"] == fault, variable]
            median, q1, q3 = _median_iqr(subset)
            rows.append(
                {
                    "analysis": f"{variable}_by_fault",
                    "variable": variable,
                    "category": "all",
                    "fault_type": fault,
                    "n": len(subset),
                    "share_within_category_pct": np.nan,
                    "median": median,
                    "q1": q1,
                    "q3": q3,
                    "test": "kruskal_wallis",
                    "test_statistic": h_stat,
                    "effect_size_name": "epsilon_squared",
                    "effect_size": epsilon2,
                    "p_value": p_value,
                    "p_value_bh": np.nan,
                    "std_residual": np.nan,
                }
            )

    # Confounding: thickness distribution within each steel type.
    for steel in ("A300", "A400"):
        subset = work.loc[work["steel_type"] == steel, "Steel_Plate_Thickness"]
        median, q1, q3 = _median_iqr(subset)
        rows.append(
            {
                "analysis": "thickness_by_steel_type",
                "variable": "Steel_Plate_Thickness",
                "category": steel,
                "fault_type": "all",
                "n": len(subset),
                "share_within_category_pct": np.nan,
                "median": median,
                "q1": q1,
                "q3": q3,
                "test": "descriptive",
                "test_statistic": np.nan,
                "effect_size_name": "",
                "effect_size": np.nan,
                "p_value": np.nan,
                "p_value_bh": np.nan,
                "std_residual": np.nan,
            }
        )
    bands = pd.cut(
        work["Steel_Plate_Thickness"],
        bins=[-np.inf, 50, 70, 100, np.inf],
        labels=["<=50", "51-70", "71-100", ">100"],
    )
    band_labels = ["<=50", "51-70", "71-100", ">100"]
    band_counts = pd.crosstab(work["steel_type"], bands).reindex(
        index=["A300", "A400"], columns=band_labels, fill_value=0
    )
    band_table = band_counts.div(band_counts.sum(axis=1), axis=0) * 100
    for steel in ("A300", "A400"):
        for band in ["<=50", "51-70", "71-100", ">100"]:
            rows.append(
                {
                    "analysis": "thickness_band_by_steel_type",
                    "variable": "Steel_Plate_Thickness",
                    "category": steel,
                    "fault_type": band,
                    "n": int(band_counts.loc[steel, band]),
                    "share_within_category_pct": float(band_table.loc[steel, band]),
                    "median": np.nan,
                    "q1": np.nan,
                    "q3": np.nan,
                    "test": "descriptive",
                    "test_statistic": np.nan,
                    "effect_size_name": "",
                    "effect_size": np.nan,
                    "p_value": np.nan,
                    "p_value_bh": np.nan,
                    "std_residual": np.nan,
                }
            )

    adjusted = bh_fdr(
        [p_steel, kw_p["Steel_Plate_Thickness"], kw_p["Length_of_Conveyer"]]
    )
    p_adj = {
        "steel_type_mix": adjusted[0],
        "Steel_Plate_Thickness_by_fault": adjusted[1],
        "Length_of_Conveyer_by_fault": adjusted[2],
    }
    frame = pd.DataFrame(rows)
    frame["p_value_bh"] = frame["analysis"].map(p_adj)
    return frame


def feature_associations(df: pd.DataFrame, labels: pd.Series) -> pd.DataFrame:
    """Every feature vs fault type: effect size, BH p, median by class."""
    rows: list[dict[str, Any]] = []
    p_values: list[float] = []
    for column in FEATURES:
        if column in ("TypeOfSteel_A300", "TypeOfSteel_A400"):
            table = pd.crosstab(df[column], labels).reindex(
                index=[0, 1], columns=INDICATORS, fill_value=0
            )
            stat, p_value, effect = cramers_v(table.to_numpy())
            test, effect_name = "chi_square", "cramers_v"
        else:
            groups = [
                df.loc[labels == fault, column].to_numpy(dtype=float)
                for fault in INDICATORS
            ]
            stat, p_value, effect = kruskal_epsilon_squared(groups)
            test, effect_name = "kruskal_wallis", "epsilon_squared"
        p_values.append(p_value)
        row: dict[str, Any] = {
            "feature": column,
            "group": feature_group(column),
            "test": test,
            "test_statistic": stat,
            "effect_size_name": effect_name,
            "effect_size": effect,
            "p_value": p_value,
            "p_value_bh": np.nan,
            "median_overall": float(df[column].median()),
        }
        for fault in INDICATORS:
            row[f"median_{fault}"] = float(df.loc[labels == fault, column].median())
        rows.append(row)
    frame = pd.DataFrame(rows)
    frame["p_value_bh"] = bh_fdr(p_values)
    return frame.sort_values("effect_size", ascending=False).reset_index(drop=True)


def build_all(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """All 15 processed tables from the parsed raw frame."""
    labels = build_labels(df)
    tables: dict[str, pd.DataFrame] = {
        "class_summary": class_summary(df, labels),
        "data_quality": data_quality(df, labels),
        "process_associations": process_associations(df, labels),
        "feature_associations": feature_associations(df, labels),
    }
    tables.update(evaluate_all(df, labels))
    ordered = [
        "class_summary",
        "data_quality",
        "split_summary",
        "process_associations",
        "feature_associations",
        "cv_summary",
        "ablation_summary",
        "model_metrics",
        "per_class_metrics",
        "confusion_matrix",
        "permutation_importance",
        "anomaly_flags",
        "validation_predictions",
        "test_predictions",
        "model_meta",
    ]
    return {name: tables[name] for name in ordered}


def write_tables(
    tables: dict[str, pd.DataFrame], out_dir: Path = PROCESSED_DIR
) -> None:
    """Write CSVs deterministically (6 dp; probabilities 10 dp)."""
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, frame in tables.items():
        decimals = 10 if name in PROBABILITY_TABLES else 6
        frame.to_csv(
            out_dir / f"{name}.csv",
            index=False,
            float_format=f"%.{decimals}f",
            lineterminator="\n",
        )


def write_source_json(
    zip_bytes: bytes, members: dict[str, bytes], df: pd.DataFrame
) -> None:
    """Provenance record: source, licence, hashes, shape."""
    payload = {
        "dataset": "Steel Plates Faults",
        "uci_id": 198,
        "creators": "Buscema, Terzi & Tastle (2010)",
        "doi": "10.24432/C5J88N",
        "licence": "CC BY 4.0",
        "download_url": DOWNLOAD_URL,
        "download_date_utc": datetime.now(UTC).date().isoformat(),
        "zip_bytes": len(zip_bytes),
        "zip_sha256": sha256_hex(zip_bytes),
        "members": {
            name: {"bytes": len(data), "sha256": sha256_hex(data)}
            for name, data in sorted(members.items())
        },
        "rows": len(df),
        "columns": len(df.columns),
        "features": len(FEATURES),
        "indicators": len(INDICATORS),
        "synthetic": False,
    }
    SOURCE_JSON.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    """CLI: online fetch by default; --offline rebuilds from raw."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true", help="rebuild from raw")
    parser.add_argument("--use-cache", action="store_true", help="alias for --offline")
    args = parser.parse_args(argv)
    if args.offline or args.use_cache:
        df = load_raw()
    else:
        zip_bytes, members = fetch_raw()
        store_raw(members)
        df = load_raw()
        write_source_json(zip_bytes, members, df)
    labels = build_labels(df)  # asserts stop the pipeline on bad labels
    print(f"rows={len(df)} fault_types={labels.nunique()}")
    tables = build_all(df)
    write_tables(tables)
    print(f"wrote {len(tables)} processed tables to {PROCESSED_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
