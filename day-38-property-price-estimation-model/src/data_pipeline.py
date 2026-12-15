"""Day 38 pipeline: live fetch -> slim extract -> processed CSVs.

Live mode downloads the verified JSE Ames file once (brief §2.1, URL
verbatim, no key), asserts bytes/SHA-256/anchors, writes the committed
slim extract (all 2,930 rows, every column except ``Order``/``PID``,
values otherwise verbatim), deletes the source download, records
provenance in ``data/data_source.json``, then builds every processed
CSV from the slim extract re-read from disk. Offline mode rebuilds the
processed CSVs from the committed slim extract only, byte-identically,
and does not touch ``data_source.json``. No synthetic mode: error-by-
band diagnostics on synthetic prices would be meaningless (plan §3).

CLI:
    python src/data_pipeline.py              # live fetch -> CSVs
    python src/data_pipeline.py --offline    # rebuild from slim extract
    python src/data_pipeline.py --use-cache  # alias of --offline
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import sys
import time
from datetime import date
from pathlib import Path
from typing import Any

import pandas as pd
import requests

try:
    from src import diagnostics, features, model
except ImportError:  # pragma: no cover - direct script execution
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from src import diagnostics, features, model

DATA_URL = "https://jse.amstat.org/v19n3/decock/AmesHousing.txt"
DOC_URL = "https://jse.amstat.org/v19n3/decock/DataDocumentation.txt"
SOURCE_BYTES = 960_807
SOURCE_SHA256 = "6cfe6cb525ba437de428653a1040e2aed7d696640bf75203786a6d7a0e67cfcc"
DOC_BYTES = 19_653
DOC_SHA256 = "93d741d17422cca39584c6f03fd3f45194501101790bd8241e33d21c991e3eed"
USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0 Safari/537.36"
)

ROOT = Path(__file__).resolve().parents[1]
SLIM_PATH = ROOT / "data" / "raw" / "ames_housing_slim.txt"
SOURCE_PATH = ROOT / "data" / "raw" / "ames_housing_source.txt"
PROCESSED_DIR = ROOT / "data" / "processed"
DATA_SOURCE_PATH = ROOT / "data" / "data_source.json"


def sha256_hex(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def fetch_source(url: str = DATA_URL, attempts: int = 3) -> bytes:
    """GET with browser UA, retry with backoff, stop after 3 attempts."""
    last_error: Exception | None = None
    for attempt in range(attempts):
        try:
            response = requests.get(url, headers={"User-Agent": USER_AGENT}, timeout=60)
            response.raise_for_status()
            return response.content
        except requests.RequestException as error:  # retry, then report
            last_error = error
            if attempt < attempts - 1:
                time.sleep(2**attempt)
    raise RuntimeError(f"source unreachable after {attempts} attempts: {last_error}")


def verify_source(payload: bytes) -> pd.DataFrame:
    """Assert size/hash/anchors on the downloaded source (brief §10)."""
    if len(payload) != SOURCE_BYTES:
        raise ValueError(f"source bytes {len(payload)} != anchor {SOURCE_BYTES}")
    digest = sha256_hex(payload)
    if digest != SOURCE_SHA256:
        raise ValueError(f"source SHA-256 {digest} != anchor {SOURCE_SHA256}")
    frame = pd.read_csv(io.BytesIO(payload), sep="\t", low_memory=False)
    if tuple(frame.columns) != features.SOURCE_COLUMNS:
        raise ValueError("source columns differ from the documented schema")
    if len(frame) != 2930:
        raise ValueError(f"source rows {len(frame)} != 2930")
    price = frame["SalePrice"]
    anchors = {
        "median": (float(price.median()), 160_000.0),
        "min": (float(price.min()), 12_789.0),
        "max": (float(price.max()), 755_000.0),
    }
    for name, (measured, expected) in anchors.items():
        if measured != expected:
            raise ValueError(f"SalePrice {name} {measured} != anchor {expected}")
    if int(price.isna().sum()) or int((price <= 0).sum()):
        raise ValueError("SalePrice has missing/non-positive values")
    if int((frame["Gr Liv Area"] > 4000).sum()) != 5:
        raise ValueError("Gr Liv Area > 4000 count != 5")
    band_counts = features.assign_bands(price).value_counts()
    expected_counts = [237, 1016, 801, 638, 238]
    measured_counts = [int(band_counts[label]) for label in features.BAND_LABELS]
    if measured_counts != expected_counts:
        raise ValueError(f"band counts {measured_counts} != {expected_counts}")
    if frame["Neighborhood"].nunique() != 28:
        raise ValueError("Neighborhood distinct values != 28")
    if int(frame["Lot Frontage"].isna().sum()) != 490:
        raise ValueError("Lot Frontage NA count != 490")
    return frame


def slim_bytes(payload: bytes) -> bytes:
    """Drop Order/PID columns textually; values otherwise verbatim."""
    text = payload.decode("utf-8")
    lines = text.split("\n")
    trailing_newline = lines[-1] == ""
    if trailing_newline:
        lines = lines[:-1]
    header = lines[0].rstrip("\r").split("\t")
    if tuple(header) != features.SOURCE_COLUMNS:
        raise ValueError("source header differs from the documented schema")
    keep = [i for i, name in enumerate(header) if name not in ("Order", "PID")]
    out_lines = []
    for line in lines:
        fields = line.rstrip("\r").split("\t")
        if len(fields) != len(header):
            raise ValueError(f"source row has {len(fields)} fields, expected 82")
        out_lines.append("\t".join(fields[i] for i in keep))
    result = "\n".join(out_lines)
    if trailing_newline:
        result += "\n"
    encoded = result.encode("utf-8")
    if len(encoded) >= 1_000_000:
        raise ValueError(f"slim extract {len(encoded)} B >= 1,000,000 B cap")
    return encoded


def _format_value(column: str, value: Any) -> Any:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return ""
    if isinstance(value, bool):
        return str(value)
    if column.endswith("_usd") or column in {"band_low_usd", "band_high_usd"}:
        return f"{float(value):.2f}"
    if (
        column.endswith("_pct")
        or column.startswith("actual_over_pred")
        or column in {"r2", "rmsle"}
    ):
        return f"{float(value):.6f}"
    return value


def write_processed(frame: pd.DataFrame, path: Path) -> None:
    """Write one processed CSV with fixed money/ratio formatting."""
    formatted = frame.copy()
    for column in formatted.columns:
        formatted[column] = [_format_value(column, v) for v in formatted[column]]
    formatted.to_csv(path, index=False, lineterminator="\n")


def build_processed(slim_path: Path, processed_dir: Path) -> dict[str, Any]:
    """Build all 10 processed CSVs from the slim extract (deterministic)."""
    processed_dir.mkdir(parents=True, exist_ok=True)
    raw = features.load_slim(slim_path)
    cleaned, audit = features.clean_frame(raw)
    features.assert_schema(cleaned)
    outlier_mask = cleaned["gr_liv_area"] > features.OUTLIER_GR_LIV_AREA
    primary = cleaned[~outlier_mask].reset_index(drop=True)
    if len(cleaned) != 2930 or len(primary) != 2925:
        raise AssertionError(f"rows full={len(cleaned)} primary={len(primary)}")

    oof = model.run_oof(primary)
    comparison = model.model_comparison_rows(primary, oof, winner="")
    winner = model.select_winner(comparison)
    comparison = model.model_comparison_rows(primary, oof, winner=winner)

    band_rows: list[dict[str, Any]] = []
    for name in model.MODEL_SPECS:
        band_rows.extend(
            diagnostics.error_by_band_rows(name, primary["sale_price"], oof[name])
        )

    oof_frame = pd.DataFrame(
        {
            "record_index": primary["record_index"].astype(int),
            "actual_price_usd": primary["sale_price"],
            "price_band": primary["price_band"],
            "neighborhood": primary["neighborhood"],
            "sale_condition": primary["sale_condition"],
            "yr_sold": primary["yr_sold"].astype(int),
            "gr_liv_area": primary["gr_liv_area"],
            "overall_qual": primary["overall_qual"],
            "pred_median_baseline_usd": oof["median_baseline"],
            "pred_sqft_baseline_usd": oof["sqft_baseline"],
            "pred_ridge_usd": oof["ridge"],
            "pred_random_forest_usd": oof["random_forest"],
            "pred_hist_gradient_boosting_usd": oof["hist_gradient_boosting"],
            "pred_hgb_raw_usd": oof["hgb_raw"],
            "pred_winner_usd": oof[winner],
        }
    )
    oof_frame["residual_winner_usd"] = (
        oof_frame["pred_winner_usd"] - oof_frame["actual_price_usd"]
    )
    oof_frame["abs_error_winner_usd"] = oof_frame["residual_winner_usd"].abs()
    oof_frame["ape_winner_pct"] = (
        oof_frame["abs_error_winner_usd"] / oof_frame["actual_price_usd"] * 100.0
    )
    oof_frame = oof_frame.sort_values("record_index").reset_index(drop=True)

    fitted_split, split_test, split_actual = model.permutation_split(primary, winner)
    importance = diagnostics.permutation_importance_rows(
        fitted_split, split_test, split_actual
    )
    sensitivities = model.sensitivity_rows(primary, cleaned, winner)
    subgroups = diagnostics.subgroup_error_rows(primary, oof[winner])
    predicted_bands = diagnostics.predicted_band_rows(
        primary["sale_price"], oof[winner]
    )

    outliers = cleaned[outlier_mask].sort_values("record_index")
    outlier_rows = pd.DataFrame(
        {
            "record_index": outliers["record_index"].astype(int),
            "gr_liv_area": outliers["gr_liv_area"],
            "sale_price_usd": outliers["sale_price"],
            "sale_condition": outliers["sale_condition"],
            "overall_qual": outliers["overall_qual"],
            "neighborhood": outliers["neighborhood"],
        }
    )

    band_counts_full = cleaned["price_band"].value_counts()
    band_counts_primary = primary["price_band"].value_counts()
    audit_rows = [
        {
            "step": "source_load",
            "rows_in": 2930,
            "rows_out": 2930,
            "rows_dropped": 0,
            "note": "slim extract read (80 columns, Order/PID already dropped)",
        },
        {
            "step": "identifier_drop",
            "rows_in": 2930,
            "rows_out": 2930,
            "rows_dropped": 0,
            "note": "Order and PID dropped when slimming; no rows dropped",
        },
        {
            "step": "outlier_exclusion",
            "rows_in": 2930,
            "rows_out": 2925,
            "rows_dropped": 5,
            "note": "Gr Liv Area > 4000 (De Cock recommendation); see "
            "excluded_outliers.csv",
        },
        {
            "step": "band_counts_full_sample",
            "rows_in": 2930,
            "rows_out": 2930,
            "rows_dropped": 0,
            "note": "fixed bands "
            + "/".join(str(int(band_counts_full[b])) for b in features.BAND_LABELS),
        },
        {
            "step": "band_counts_primary_sample",
            "rows_in": 2925,
            "rows_out": 2925,
            "rows_dropped": 0,
            "note": "fixed bands "
            + "/".join(str(int(band_counts_primary[b])) for b in features.BAND_LABELS),
        },
        {
            "step": "structural_na_to_none",
            "rows_in": 2930,
            "rows_out": 2930,
            "rows_dropped": 0,
            "note": f"{audit['structural_na_filled_none']} cells in 15 structural "
            'columns encoded as "None" category',
        },
        {
            "step": "other_categorical_na_to_missing",
            "rows_in": 2930,
            "rows_out": 2930,
            "rows_dropped": 0,
            "note": f"{audit['other_categorical_na_filled_missing']} cells encoded "
            'as "Missing" category',
        },
        {
            "step": "mas_vnr_area_na_to_zero",
            "rows_in": 2930,
            "rows_out": 2930,
            "rows_dropped": 0,
            "note": f"{audit['mas_vnr_area_na_filled_zero']} cells filled with 0",
        },
        {
            "step": "numeric_missing_median_imputed_in_folds",
            "rows_in": 2930,
            "rows_out": 2930,
            "rows_dropped": 0,
            "note": f"Lot Frontage {audit['lot_frontage_missing']} NA, Garage Yr Blt "
            f"{audit['garage_yr_blt_missing']} NA after fixes; training-fold "
            "median imputation with indicator",
        },
        {
            "step": "impossible_value_audit",
            "rows_in": 2930,
            "rows_out": 2930,
            "rows_dropped": 0,
            "note": "Garage Yr Blt after 2010 set missing: "
            f"{audit['garage_yr_blt_after_2010_set_missing']}; Garage Yr Blt after "
            f"Yr Sold: {audit['garage_yr_blt_after_yr_sold']}; Year Remod/Add "
            f"after Yr Sold: {audit['year_remod_after_yr_sold']}; Gr Liv Area "
            f"<= 0: {audit['gr_liv_area_nonpositive']}; Lot Area <= 0: "
            f"{audit['lot_area_nonpositive']}; ages clipped at 0: house "
            f"{audit['house_age_clipped_at_zero']}, remod "
            f"{audit['years_since_remod_clipped_at_zero']}",
        },
    ]

    outputs: dict[str, pd.DataFrame] = {
        "model_comparison.csv": pd.DataFrame(comparison),
        "error_by_band.csv": pd.DataFrame(band_rows),
        "oof_predictions.csv": oof_frame,
        "permutation_importance.csv": pd.DataFrame(importance),
        "sensitivity_results.csv": pd.DataFrame(sensitivities),
        "subgroup_error.csv": pd.DataFrame(subgroups),
        "predicted_band_summary.csv": pd.DataFrame(predicted_bands),
        "cleaning_audit.csv": pd.DataFrame(audit_rows),
        "excluded_outliers.csv": outlier_rows,
        "feature_dictionary.csv": pd.DataFrame(features.feature_dictionary_rows()),
    }
    for filename, frame in outputs.items():
        write_processed(frame, processed_dir / filename)
    return {"winner": winner, "n_primary": len(primary), "audit": audit}


def run_live() -> dict[str, Any]:
    """Fetch once, slim, delete source, record provenance, build CSVs."""
    payload = fetch_source()
    SOURCE_PATH.parent.mkdir(parents=True, exist_ok=True)
    SOURCE_PATH.write_bytes(payload)
    try:
        verify_source(payload)
        slim = slim_bytes(payload)
        SLIM_PATH.write_bytes(slim)
    finally:
        SOURCE_PATH.unlink(missing_ok=True)
    provenance = {
        "dataset": "Ames Housing (De Cock 2011)",
        "source_url": DATA_URL,
        "documentation_url": DOC_URL,
        "documentation_bytes": DOC_BYTES,
        "documentation_sha256": DOC_SHA256,
        "download_date": date.today().isoformat(),
        "source_bytes": len(payload),
        "source_sha256": sha256_hex(payload),
        "source_rows": 2930,
        "source_columns": 82,
        "slim_file": "data/raw/ames_housing_slim.txt",
        "slim_bytes": len(slim),
        "slim_sha256": sha256_hex(slim),
        "slim_rows": 2930,
        "slim_columns": 80,
        "slim_transformation": "tab-delimited, source row order, every column "
        "except Order and PID, values otherwise verbatim",
        "primary_rows": 2925,
        "excluded_outliers": 5,
        "synthetic": False,
        "licence_basis": "freely available with attribution (JSE data archive); "
        "no Creative Commons or public-domain licence stated or claimed",
    }
    DATA_SOURCE_PATH.write_text(json.dumps(provenance, indent=2) + "\n")
    return build_processed(SLIM_PATH, PROCESSED_DIR)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true", help="rebuild from slim")
    parser.add_argument("--use-cache", action="store_true", help="alias of --offline")
    args = parser.parse_args(argv)
    if args.offline or args.use_cache:
        if not SLIM_PATH.exists():
            print(f"offline rebuild needs {SLIM_PATH}", file=sys.stderr)
            return 1
        result = build_processed(SLIM_PATH, PROCESSED_DIR)
    else:
        result = run_live()
    print(f"winner={result['winner']} n_primary={result['n_primary']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
