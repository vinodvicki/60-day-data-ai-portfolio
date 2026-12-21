"""Day 44 pipeline: RT-IoT2022 (UCI, CC BY 4.0) intrusion detection.

Live mode downloads the UCI CSV to a git-ignored cache, writes the
committed slim extract (81 features + label, floats rounded to 6 dp,
four gzip parts under ``data/raw/``), records provenance in
``data/data_source.json``, builds every processed CSV from the
*rounded extract* (so offline rebuilds are byte-identical), then
deletes the cache. ``--offline`` rebuilds processed CSVs from the
committed extract only and never touches ``data_source.json``.

Protocol: plan.md §3 (deny-list, conflict-drop, dedup, stratified
60/20/20 seed 44, winner/threshold on validation only).
"""

from __future__ import annotations

import os

# Single-threaded BLAS/OpenMP: multithreaded reductions made model
# scores vary run-to-run, breaking byte-identical offline rebuilds
# (tester defect, 2026-12-21). Must precede numpy/sklearn imports.
for _var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_var] = "1"

import argparse
import gzip
import hashlib
import io
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import requests
from sklearn.inspection import permutation_importance

try:
    from src.features import (
        ATTACK_LABELS,
        CATEGORICAL_COLUMNS,
        DENY_COLUMNS,
        LABEL_COLUMN,
        MODEL_NAMES,
        NORMAL_LABELS,
        SEED,
        SIMPLE_FEATURES,
        WINDOW_COLUMNS,
        assign_splits,
        clean_frame,
        feature_columns,
        make_model,
    )
    from src.model import (
        calibration_table,
        choose_threshold,
        confusion_at,
        expected_calibration_error,
        ranking_metrics,
        rates,
        scenario_metrics,
        wilson_interval,
    )
except ImportError:  # pragma: no cover - direct script execution
    from features import (  # type: ignore[no-redef]
        ATTACK_LABELS,
        CATEGORICAL_COLUMNS,
        DENY_COLUMNS,
        LABEL_COLUMN,
        MODEL_NAMES,
        NORMAL_LABELS,
        SEED,
        SIMPLE_FEATURES,
        WINDOW_COLUMNS,
        assign_splits,
        clean_frame,
        feature_columns,
        make_model,
    )
    from model import (  # type: ignore[no-redef]
        calibration_table,
        choose_threshold,
        confusion_at,
        expected_calibration_error,
        ranking_metrics,
        rates,
        scenario_metrics,
        wilson_interval,
    )

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
DATA_URL = "https://archive.ics.uci.edu/static/public/942/data.csv"
CACHE = RAW / "cache_rt_iot2022.csv"
EXTRACT_ROWS_PER_PART = 8000
PERMUTATION_SUBSAMPLE = 8000


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def download(url: str = DATA_URL) -> bytes:
    """Fetch the UCI CSV; raise on any non-200 (no silent fallback)."""
    response = requests.get(url, timeout=180)
    response.raise_for_status()
    return response.content


def extract_frame(raw: pd.DataFrame) -> pd.DataFrame:
    """Slim committed extract: drop identifiers/ports, round floats."""
    keep = [c for c in raw.columns if c not in DENY_COLUMNS]
    frame = raw[keep].copy()
    float_cols = frame.select_dtypes(include=["float"]).columns
    frame[float_cols] = frame[float_cols].round(6)
    return frame


def write_extract(frame: pd.DataFrame, raw_dir: Path = RAW) -> list[Path]:
    """Write the extract as deterministic gzip row-parts (<1 MB each)."""
    raw_dir.mkdir(parents=True, exist_ok=True)
    for old in raw_dir.glob("rt_iot2022_extract_part*.csv.gz"):
        old.unlink()
    paths = []
    chunks = [
        np.arange(start, min(start + EXTRACT_ROWS_PER_PART, len(frame)))
        for start in range(0, len(frame), EXTRACT_ROWS_PER_PART)
    ]
    for i, idx in enumerate(chunks, start=1):
        buffer = io.StringIO()
        frame.iloc[idx].to_csv(buffer, index=False)
        path = raw_dir / f"rt_iot2022_extract_part{i}.csv.gz"
        with open(path, "wb") as handle, gzip.GzipFile(
            filename="", mode="wb", fileobj=handle, mtime=0, compresslevel=9
        ) as gz:
            gz.write(buffer.getvalue().encode("utf-8"))
        paths.append(path)
    return paths


def load_extract(raw_dir: Path = RAW) -> pd.DataFrame:
    """Read the committed extract parts back into one frame."""
    parts = sorted(raw_dir.glob("rt_iot2022_extract_part*.csv.gz"))
    if not parts:
        raise FileNotFoundError(f"no extract parts in {raw_dir}")
    return pd.concat([pd.read_csv(p) for p in parts], ignore_index=True)


def _round(frame: pd.DataFrame, digits: int = 6) -> pd.DataFrame:
    out = frame.copy()
    float_cols = out.select_dtypes(include=["float"]).columns
    out[float_cols] = out[float_cols].round(digits)
    return out


def _write(frame: pd.DataFrame, name: str, out_dir: Path) -> None:
    _round(frame).to_csv(out_dir / name, index=False)


def _score_model(
    name: str,
    train: pd.DataFrame,
    numeric: list[str],
    categorical: list[str],
) -> Any:
    model = make_model(name, numeric, categorical)
    cols = numeric + categorical
    if name == "simple_logreg":
        cols = [c for c in SIMPLE_FEATURES if c in numeric]
    model.fit(train[cols], train["label"].to_numpy())
    return model, cols


def _predict(model: Any, cols: list[str], frame: pd.DataFrame) -> np.ndarray:
    return np.asarray(model.predict_proba(frame[cols])[:, 1], dtype=float)


def build_processed(extract: pd.DataFrame, out_dir: Path = PROCESSED) -> dict[str, Any]:
    """Build every processed CSV from the (rounded) extract frame."""
    out_dir.mkdir(parents=True, exist_ok=True)
    cleaned, clean_stats = clean_frame(extract)
    frame = assign_splits(cleaned)
    train = frame[frame["split"] == "train"]
    validation = frame[frame["split"] == "validation"]
    test = frame[frame["split"] == "test"]
    all_features = feature_columns(frame)
    constant = [c for c in all_features if train[c].nunique(dropna=False) <= 1]
    usable = [c for c in all_features if c not in constant]
    categorical = [c for c in CATEGORICAL_COLUMNS if c in usable]
    numeric = [c for c in usable if c not in categorical]

    # Split summary (counts per category x split).
    summary = frame.groupby([LABEL_COLUMN, "split"]).size().unstack(fill_value=0)
    for col in ("train", "validation", "test"):
        if col not in summary:
            summary[col] = 0
    summary = summary[["train", "validation", "test"]].reset_index()
    summary["total"] = summary[["train", "validation", "test"]].sum(axis=1)
    row_summary = (
        frame.groupby([LABEL_COLUMN, "split"])["multiplicity"]
        .sum()
        .unstack(fill_value=0)
    )
    for col in ("train", "validation", "test"):
        summary[f"{col}_rows"] = (
            summary[LABEL_COLUMN].map(row_summary[col]).fillna(0).astype(int)
        )
    summary["total_rows"] = summary[["train_rows", "validation_rows", "test_rows"]].sum(
        axis=1
    )
    summary["kind"] = np.where(
        summary[LABEL_COLUMN].isin(NORMAL_LABELS), "normal", "attack"
    )
    _write(summary, "split_summary.csv", out_dir)

    # Feature summary: train medians by class for numeric features.
    feature_rows = []
    for col in numeric:
        feature_rows.append(
            {
                "feature": col,
                "train_median_normal": float(
                    train.loc[train["label"] == 0, col].median()
                ),
                "train_median_attack": float(
                    train.loc[train["label"] == 1, col].median()
                ),
                "train_nunique": int(train[col].nunique(dropna=False)),
            }
        )
    _write(pd.DataFrame(feature_rows), "feature_summary.csv", out_dir)

    # Models: prevalence baseline + pre-registered pipelines.
    prevalence = float(train["label"].mean())
    scores: dict[str, dict[str, np.ndarray]] = {}
    fitted: dict[str, tuple[Any, list[str]]] = {}
    for name in MODEL_NAMES:
        model, cols = _score_model(name, train, numeric, categorical)
        fitted[name] = (model, cols)
        scores[name] = {
            "validation": _predict(model, cols, validation),
            "test": _predict(model, cols, test),
        }
    scores["prevalence"] = {
        "validation": np.full(len(validation), prevalence),
        "test": np.full(len(test), prevalence),
    }

    metric_rows = []
    thresholds: dict[str, float] = {}
    for name in ("prevalence", *MODEL_NAMES):
        val_y = validation["label"].to_numpy()
        threshold = (
            choose_threshold(val_y, scores[name]["validation"])
            if name != "prevalence"
            else prevalence
        )
        thresholds[name] = threshold
        for split_name, part in (("validation", validation), ("test", test)):
            y = part["label"].to_numpy()
            part_scores = scores[name][split_name]
            conf = confusion_at(y, part_scores, threshold)
            metric_rows.append(
                {
                    "model": name,
                    "split": split_name,
                    "n": len(part),
                    "prevalence": float(y.mean()),
                    "threshold": threshold,
                    **ranking_metrics(y, part_scores),
                    **conf,
                    **rates(conf),
                }
            )
    metrics = pd.DataFrame(metric_rows)
    _write(metrics, "model_metrics.csv", out_dir)

    # Winner by validation PR-AUC, tie-break lower validation Brier.
    candidates = metrics[
        (metrics["split"] == "validation") & (metrics["model"] != "prevalence")
    ].sort_values(["pr_auc", "brier"], ascending=[False, True])
    winner = str(candidates.iloc[0]["model"])
    threshold = thresholds[winner]
    val_scores = scores[winner]["validation"]
    test_scores = scores[winner]["test"]
    val_y = validation["label"].to_numpy()
    test_y = test["label"].to_numpy()

    # Threshold sweep on validation (winner).
    sweep_rows = []
    for thr in np.unique(np.quantile(val_scores, np.linspace(0, 1, 201))):
        conf = confusion_at(val_y, val_scores, float(thr))
        sweep_rows.append({"threshold": float(thr), **conf, **rates(conf)})
    _write(pd.DataFrame(sweep_rows), "threshold_sweep.csv", out_dir)

    # Calibration on test (winner).
    calibration = calibration_table(test_y, test_scores)
    _write(calibration, "calibration_bins.csv", out_dir)
    ece = expected_calibration_error(calibration)

    # Per-category recall / per-device FPR on test at frozen threshold.
    category_rows = []
    test_pred = test_scores >= threshold
    for label in (*ATTACK_LABELS, *NORMAL_LABELS):
        mask = (test[LABEL_COLUMN] == label).to_numpy()
        n = int(mask.sum())
        flagged = int(test_pred[mask].sum())
        low, high = wilson_interval(flagged, n)
        category_rows.append(
            {
                "category": label,
                "kind": "normal" if label in NORMAL_LABELS else "attack",
                "n_test": n,
                "flagged": flagged,
                "flagged_rate": flagged / n if n else 0.0,
                "wilson_low": low,
                "wilson_high": high,
                "n_test_rows": int(test.loc[mask, "multiplicity"].sum()),
                "flagged_rows": int(
                    test.loc[mask, "multiplicity"].to_numpy()[test_pred[mask]].sum()
                ),
            }
        )
    _write(pd.DataFrame(category_rows), "category_metrics.csv", out_dir)

    # Predictions (slim: join source_row back to the extract for detail).
    _write(
        pd.DataFrame(
            {
                "source_row": validation["source_row"].to_numpy(),
                "label": val_y,
                "score_winner": val_scores,
                "score_simple": scores["simple_logreg"]["validation"],
            }
        ),
        "validation_predictions.csv",
        out_dir,
    )
    _write(
        pd.DataFrame(
            {
                "source_row": test["source_row"].to_numpy(),
                "label": test_y,
                "score": test_scores,
                "predicted": test_pred.astype(int),
            }
        ),
        "test_predictions.csv",
        out_dir,
    )

    # Error cases on test with a few interpretable flow fields.
    error_mask = test_pred != (test_y == 1)
    errors = test.loc[error_mask, ["source_row", LABEL_COLUMN]].copy()
    errors["label"] = test_y[error_mask]
    errors["score"] = test_scores[error_mask]
    errors["error"] = np.where(errors["label"] == 1, "false_negative", "false_positive")
    for col in ("proto", "service", "flow_duration", "fwd_pkts_tot", "bwd_pkts_tot"):
        errors[col] = test.loc[error_mask, col].to_numpy()
    _write(errors.sort_values("source_row"), "error_cases.csv", out_dir)

    # Sensitivities S1/S2: winner architecture without fingerprint cols.
    sensitivity_rows: list[dict[str, Any]] = []

    def refit_row(sensitivity: str, exclude: tuple[str, ...]) -> dict[str, Any]:
        keep_numeric = [c for c in numeric if c not in exclude]
        keep_cat = [c for c in categorical if c not in exclude]
        model, cols = _score_model(winner, train, keep_numeric, keep_cat)
        refit_val = _predict(model, cols, validation)
        refit_test = _predict(model, cols, test)
        refit_thr = choose_threshold(val_y, refit_val)
        conf = confusion_at(test_y, refit_test, refit_thr)
        return {
            "sensitivity": sensitivity,
            "held_out": ",".join(exclude),
            "n_test": len(test),
            "threshold": refit_thr,
            **ranking_metrics(test_y, refit_test),
            **conf,
            **rates(conf),
        }

    sensitivity_rows.append(refit_row("no_window_features", WINDOW_COLUMNS))
    sensitivity_rows.append(refit_row("no_service", ("service",)))

    # Row-weighted (operational) view: weight test patterns by how
    # many extract flows each pattern represents.
    weights = test["multiplicity"].to_numpy(dtype=float)
    weighted_conf = {
        key: round(value)
        for key, value in {
            "tp": float(weights[test_pred & (test_y == 1)].sum()),
            "fp": float(weights[test_pred & (test_y == 0)].sum()),
            "tn": float(weights[~test_pred & (test_y == 0)].sum()),
            "fn": float(weights[~test_pred & (test_y == 1)].sum()),
        }.items()
    }
    sensitivity_rows.append(
        {
            "sensitivity": "row_weighted_test",
            "held_out": "duplicate multiplicity",
            "n_test": int(weights.sum()),
            "threshold": threshold,
            **ranking_metrics(test_y, test_scores, sample_weight=weights),
            **weighted_conf,
            **rates(weighted_conf),
        }
    )

    # S3/S4: leave-one-category-out (categories with >=500 cleaned rows).
    counts = frame[LABEL_COLUMN].value_counts()
    for label in (*ATTACK_LABELS, *NORMAL_LABELS):
        if counts.get(label, 0) < 500:
            continue
        sub_train = train[train[LABEL_COLUMN] != label]
        model, cols = _score_model(winner, sub_train, numeric, categorical)
        loo_val = _predict(model, cols, validation)
        loo_thr = choose_threshold(val_y, loo_val)
        held = test[test[LABEL_COLUMN] == label]
        held_scores = _predict(model, cols, held)
        flagged = int((held_scores >= loo_thr).sum())
        low, high = wilson_interval(flagged, len(held))
        sensitivity_rows.append(
            {
                "sensitivity": (
                    "leave_one_normal_device_out"
                    if label in NORMAL_LABELS
                    else "leave_one_attack_type_out"
                ),
                "held_out": label,
                "n_test": len(held),
                "threshold": loo_thr,
                "pr_auc": np.nan,
                "roc_auc": np.nan,
                "brier": np.nan,
                "tp": flagged if label not in NORMAL_LABELS else 0,
                "fp": flagged if label in NORMAL_LABELS else 0,
                "tn": len(held) - flagged if label in NORMAL_LABELS else 0,
                "fn": len(held) - flagged if label not in NORMAL_LABELS else 0,
                "precision": np.nan,
                "recall": flagged / len(held) if label not in NORMAL_LABELS else np.nan,
                "fpr": flagged / len(held) if label in NORMAL_LABELS else np.nan,
                "accuracy": np.nan,
                "alerts_per_10000": np.nan,
                "wilson_low": low,
                "wilson_high": high,
            }
        )
    sensitivity = pd.DataFrame(sensitivity_rows)
    for col in ("wilson_low", "wilson_high"):
        if col not in sensitivity:
            sensitivity[col] = np.nan
    _write(sensitivity, "sensitivity_metrics.csv", out_dir)

    # S5: prevalence scenarios from test sensitivity/FPR.
    test_conf = confusion_at(test_y, test_scores, threshold)
    test_rates = rates(test_conf)
    scenario_rows = [
        scenario_metrics(test_rates["recall"], test_rates["fpr"], p)
        for p in (float(test_y.mean()), 0.10, 0.01, 0.001)
    ]
    _write(pd.DataFrame(scenario_rows), "prevalence_scenarios.csv", out_dir)

    # Permutation importance on a stratified validation subsample.
    rng = np.random.default_rng(SEED)
    if len(validation) > PERMUTATION_SUBSAMPLE:
        idx = rng.choice(len(validation), size=PERMUTATION_SUBSAMPLE, replace=False)
        perm_frame = validation.iloc[np.sort(idx)]
    else:
        perm_frame = validation
    model, cols = fitted[winner]
    result = permutation_importance(
        model,
        perm_frame[cols],
        perm_frame["label"].to_numpy(),
        n_repeats=5,
        random_state=SEED,
        scoring="average_precision",
    )
    importance = pd.DataFrame(
        {
            "feature": cols,
            "importance_mean": result.importances_mean,
            "importance_std": result.importances_std,
        }
    ).sort_values("importance_mean", ascending=False)
    _write(importance, "permutation_importance.csv", out_dir)

    return {
        "clean_stats": clean_stats,
        "constant_columns_dropped": constant,
        "counts": {
            "extract_rows": len(extract),
            "kept_rows": len(frame),
            "train": len(train),
            "validation": len(validation),
            "test": len(test),
            "normal_kept": int((frame["label"] == 0).sum()),
            "attack_kept": int((frame["label"] == 1).sum()),
            "rows_represented": int(frame["multiplicity"].sum()),
        },
        "winner": winner,
        "threshold": threshold,
        "prevalence_train": prevalence,
        "ece_test": ece,
        "test_confusion": test_conf,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--offline",
        action="store_true",
        help="rebuild processed CSVs from the committed extract only",
    )
    args = parser.parse_args()
    if args.offline:
        summary = build_processed(load_extract())
        print(f"offline rebuild done: winner={summary['winner']}")
        return
    RAW.mkdir(parents=True, exist_ok=True)
    payload = download()
    CACHE.write_bytes(payload)
    raw = pd.read_csv(io.BytesIO(payload))
    extract = extract_frame(raw)
    parts = write_extract(extract)
    summary = build_processed(load_extract())
    source = {
        "day": 44,
        "title": "Network Intrusion Detection",
        "fetched_at_utc": datetime.now(UTC).isoformat(),
        "synthetic": False,
        "dataset": "RT-IoT2022 (UCI Machine Learning Repository, id 942)",
        "url": DATA_URL,
        "dataset_page": "https://archive.ics.uci.edu/dataset/942/rt-iot2022",
        "licence": "CC BY 4.0 (verified on UCI dataset page 2026-12-21)",
        "citation": (
            "S., B. & Nagapadma, R. (2023). RT-IoT2022 [Dataset]. UCI "
            "Machine Learning Repository. https://doi.org/10.24432/C5P338"
        ),
        "download_sha256": sha256_bytes(payload),
        "download_bytes": len(payload),
        "download_rows": len(raw),
        "download_columns": len(raw.columns),
        "extract_parts": [{"file": p.name, "bytes": p.stat().st_size} for p in parts],
        "extract_note": (
            "id/id.orig_p/id.resp_p dropped; floats rounded to 6 dp; "
            "all 123117 rows kept in original order (source_row = "
            "row position across parts)."
        ),
        "clean_stats": summary["clean_stats"],
        "constant_columns_dropped": summary["constant_columns_dropped"],
        "counts": summary["counts"],
        "model_summary": {
            "winner": summary["winner"],
            "threshold": summary["threshold"],
            "prevalence_train": summary["prevalence_train"],
            "ece_test": summary["ece_test"],
            "test_confusion": summary["test_confusion"],
        },
    }
    (ROOT / "data" / "data_source.json").write_text(
        json.dumps(source, indent=2) + "\n", encoding="utf-8"
    )
    CACHE.unlink(missing_ok=True)
    print(f"live build done: winner={summary['winner']} cache removed")


if __name__ == "__main__":
    main()
