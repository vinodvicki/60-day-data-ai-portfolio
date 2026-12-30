"""Fetch/verify the UCI 563 zip, build all 16 processed tables (plan 6).

Default run downloads the zip with retry, verifies both SHA-256 hashes
against the plan, writes the committed raw CSV byte-identically, then
builds every processed table. ``--offline`` / ``--use-cache`` rebuilds
from the committed raw CSV with no network and must produce
byte-identical processed CSVs: no version rows, runtimes or timestamps
enter any byte-compared table.

Protocol (plan section 4): duplicate-grouped StratifiedGroupKFold(5,
shuffle, seed 42) over all rows, fold 0 = locked test; tuning,
calibration, thresholds, importance and ablations by grouped OOF inside
train only; test evaluated once with locked configs refit on full train.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
import time
import urllib.error
import urllib.request
import zipfile
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

try:
    from src import features, metrics, model
    from src.features import FloatArray, IntArray
except ImportError:  # pragma: no cover - script-mode fallback
    import features  # type: ignore[no-redef]
    import metrics  # type: ignore[no-redef]
    import model  # type: ignore[no-redef]
    from features import FloatArray, IntArray  # type: ignore[no-redef]

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
RAW_CSV = DATA_DIR / "raw" / "customer_churn.csv"
PROCESSED_DIR = DATA_DIR / "processed"
DATA_SOURCE_JSON = DATA_DIR / "data_source.json"

DATASET_URL = "https://archive.ics.uci.edu/static/public/563/iranian+churn+dataset.zip"
ZIP_SHA256 = "696c3a1812267980751f30d19193a1b430ac4ad76172bb089e664c96813ead66"
CSV_SHA256 = "90d5fb6bd1630cd4de4b4d28fcf8b4cb92a8f6ab7484605b0799d47386f7dbe1"
ZIP_BYTES = 41943
CSV_BYTES = 131728
ZIP_MEMBER = "Customer Churn.csv"

PRIMARY_THRESHOLD = 0.25
SECONDARY_THRESHOLD = 0.50
ALERT_BUDGETS = [5, 10, 20]
COST_GRID_COSTS = [5, 10, 20]
COST_GRID_SAVE_RATES = [0.10, 0.20, 0.30]
COST_GRID_MARGINS = [100, 200]

RETENTION_ACTIONS: dict[str, dict[str, str]] = {
    "1_complainers": {
        "definition": "complains = 1",
        "action": "Service recovery first: human outreach, resolve the "
        "complaint before any offer; contact order by headline risk "
        "score then customer_value",
        "owner": "Care team",
    },
    "2_non_active_pay_as_you_go": {
        "definition": "status = 2 (non-active), tariff_plan = 1 "
        "(pay-as-you-go), no complaint",
        "action": "Win-back / reactivation offer; contact order by "
        "headline risk score then customer_value",
        "owner": "Retention / CRM",
    },
    "3_non_active_contractual": {
        "definition": "status = 2 (non-active), tariff_plan = 2 "
        "(contractual), no complaint",
        "action": "Check contract and renewal timing, account review; "
        "no discounting by default",
        "owner": "Account management",
    },
    "4_active_pay_as_you_go_charge_0": {
        "definition": "status = 1 (active), tariff_plan = 1 "
        "(pay-as-you-go), charge_amount = 0, no complaint",
        "action": "Plan-fit / engagement check: verify the plan matches "
        "the customer's need",
        "owner": "Retention / CRM",
    },
    "5_active_other": {
        "definition": "active, all other (no complaint)",
        "action": "Monitor only; no proactive spend",
        "owner": "Retention / CRM",
    },
}
RETENTION_EXPERIMENT = (
    "Randomised holdout within segment (e.g. 80/20 contact/no-contact), "
    "pre-registered save definition and window, before any uplift claim"
)


def sha256_hex(data: bytes) -> str:
    """SHA-256 hex digest of raw bytes."""
    return hashlib.sha256(data).hexdigest()


def extract_verified_csv(zip_bytes: bytes) -> bytes:
    """Verify zip + member hashes and return the CSV bytes unchanged."""
    if len(zip_bytes) != ZIP_BYTES or sha256_hex(zip_bytes) != ZIP_SHA256:
        raise ValueError(
            "zip hash/size mismatch: stop and report, never proceed silently"
        )
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as archive:
        names = archive.namelist()
        if names != [ZIP_MEMBER]:
            raise ValueError(f"unexpected zip members: {names}")
        csv_bytes = archive.read(ZIP_MEMBER)
    if len(csv_bytes) != CSV_BYTES or sha256_hex(csv_bytes) != CSV_SHA256:
        raise ValueError(
            "CSV hash/size mismatch: stop and report, never proceed silently"
        )
    return csv_bytes


def fetch_dataset(raw_csv: Path = RAW_CSV, attempts: int = 3) -> bytes:
    """Download with retry/backoff, SHA-verify, write the raw CSV."""
    last_error: Exception | None = None
    for attempt in range(attempts):
        try:
            request = urllib.request.Request(
                DATASET_URL, headers={"User-Agent": "day53-portfolio-pipeline"}
            )
            with urllib.request.urlopen(request, timeout=60) as response:
                zip_bytes = bytes(response.read())
            csv_bytes = extract_verified_csv(zip_bytes)
            raw_csv.parent.mkdir(parents=True, exist_ok=True)
            raw_csv.write_bytes(csv_bytes)
            return csv_bytes
        except (urllib.error.URLError, TimeoutError) as error:
            last_error = error
            if attempt + 1 < attempts:
                time.sleep(2**attempt)
    raise RuntimeError(f"UCI download failed after {attempts} attempts: {last_error}")


def _write_csv(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False, float_format="%.6f", lineterminator="\n")


def _model_metric_row(
    split: str,
    name: str,
    y: IntArray,
    score: FloatArray,
    row_index: IntArray,
) -> dict[str, Any]:
    prevalence = float(y.mean())
    # Dummy PR-AUC equals prevalence by construction (constant score);
    # every other model uses the locked rank-order average precision.
    pr_auc = (
        prevalence
        if name == "dummy"
        else metrics.average_precision(y, score, row_index)
    )
    return {
        "split": split,
        "model": name,
        "n": len(y),
        "positives": int(y.sum()),
        "prevalence": prevalence,
        "pr_auc": pr_auc,
        "pr_auc_baseline": prevalence,
        "roc_auc": metrics.roc_auc(y, score),
        "brier": metrics.brier(y, score),
        "ece": metrics.expected_calibration_error(y, score),
    }


def _segment_rows(df: pd.DataFrame) -> list[dict[str, Any]]:
    """Descriptive full-data segment churn rates (plan 4.5)."""
    total_n = len(df)
    total_pos = int(df[features.LABEL].sum())

    def band_charge(value: int) -> str:
        if value == 0:
            return "0"
        if value == 1:
            return "1"
        if value <= 4:
            return "2-4"
        return "5+"

    def band_subscription(value: int) -> str:
        if value < 12:
            return "<12"
        if value <= 35:
            return "12-35"
        return "36+"

    definitions: list[tuple[str, pd.Series]] = [
        ("complains", df["complains"].map({0: "complains=0", 1: "complains=1"})),
        (
            "status",
            df["status"].map({1: "active (1)", 2: "non-active (2)"}),
        ),
        (
            "tariff_plan",
            df["tariff_plan"].map({1: "pay-as-you-go (1)", 2: "contractual (2)"}),
        ),
        ("charge_band", df["charge_amount"].map(band_charge)),
        ("age_group", df["age_group"].map(lambda v: f"age_group={int(v)}")),
        (
            "subscription_band",
            df["subscription_length"].map(band_subscription),
        ),
        (
            "complains_x_status",
            df["complains"].map({0: "complains=0", 1: "complains=1"})
            + ", "
            + df["status"].map({1: "active", 2: "non-active"}),
        ),
    ]
    rows: list[dict[str, Any]] = []
    for segment_type, labels in definitions:
        for segment in sorted(labels.unique()):
            mask = (labels == segment).to_numpy()
            n = int(mask.sum())
            positives = int(df[features.LABEL].to_numpy()[mask].sum())
            rows.append(
                {
                    "segment_type": segment_type,
                    "segment": str(segment),
                    "n": n,
                    "positives": positives,
                    "churn_rate": positives / n if n else 0.0,
                    "share_of_customers": n / total_n,
                    "share_of_churners": positives / total_pos,
                    "small_cell_flag": bool(n < 100 or positives < 10),
                }
            )
    rows.sort(key=lambda r: (str(r["segment_type"]), str(r["segment"])))
    return rows


def build_all(
    df: pd.DataFrame,
    processed_dir: Path = PROCESSED_DIR,
    data_source_path: Path = DATA_SOURCE_JSON,
    download_date: str = "not recorded (offline rebuild)",
) -> dict[str, Any]:
    """Build all 16 processed CSVs + data_source.json from the raw frame.

    Returns a summary dict of headline numbers for the console/checkpoint.
    """
    features.assert_real_data_facts(df)
    for variant, feature_list in features.ABLATION_VARIANTS.items():
        features.assert_no_denied_features(feature_list, variant)

    y_all = df[features.LABEL].to_numpy(dtype=np.int64)
    keys = features.group_keys(df)

    # Duplicate disclosure under both definitions (plan difference 8).
    dup12 = features.duplicate_stats(df, features.GROUP_KEY_COLUMNS)
    dup13 = features.duplicate_stats(
        df, [c for c in features.ALL_COLUMNS if c != features.LABEL]
    )
    if dup12 != dup13:
        raise ValueError(f"duplicate counts differ by definition: {dup12} vs {dup13}")

    # Locked split: fold 0 of grouped 5-fold over all rows is the test set.
    all_folds = model.grouped_folds(y_all, keys)
    test_idx = np.sort(all_folds[0][1])
    train_idx = np.sort(all_folds[0][0])
    features.assert_split_disjoint(train_idx, test_idx, keys)
    train_df = df.iloc[train_idx].reset_index(drop=True)
    test_df = df.iloc[test_idx].reset_index(drop=True)
    y_train = train_df[features.LABEL].to_numpy(dtype=np.int64)
    y_test = test_df[features.LABEL].to_numpy(dtype=np.int64)
    train_row_index = train_df["row_index"].to_numpy(dtype=np.int64)
    test_row_index = test_df["row_index"].to_numpy(dtype=np.int64)
    train_keys = features.group_keys(train_df)
    train_folds = model.grouped_folds(y_train, train_keys)
    for fold_train, fold_val in train_folds:
        features.assert_split_disjoint(fold_train, fold_val, train_keys)

    # --- Tuning on train OOF only (12 configs) ---
    tuning_rows: list[dict[str, Any]] = []
    oof_by_config: dict[str, FloatArray] = {}
    families: list[tuple[str, list[dict[str, float | int]]]] = [
        ("logistic", [{"C": c} for c in model.LR_C_GRID]),
        ("hgb", list(model.HGB_GRID)),
    ]
    for family, configs in families:
        for config in configs:
            oof = model.oof_predictions(
                train_df, features.PRIMARY_FEATURES, family, config, train_folds
            )
            cid = model.config_id(family, config)
            oof_by_config[cid] = oof
            tuning_rows.append(
                {
                    "family": family,
                    "config": config,
                    "model": family,
                    "config_id": cid,
                    "params": model.config_params_string(config),
                    "oof_pr_auc": metrics.average_precision(
                        y_train, oof, train_row_index
                    ),
                    "oof_roc_auc": metrics.roc_auc(y_train, oof),
                    "oof_brier": metrics.brier(y_train, oof),
                    "selected": False,
                }
            )
    locked: dict[str, dict[str, Any]] = {}
    for family, _ in families:
        family_rows = [r for r in tuning_rows if r["family"] == family]
        chosen = model.select_config(family_rows)
        chosen["selected"] = True
        locked[family] = chosen
    headline = model.headline_family(
        float(locked["logistic"]["oof_pr_auc"]), float(locked["hgb"]["oof_pr_auc"])
    )
    other = "hgb" if headline == "logistic" else "logistic"

    # --- Locked OOF scores, Platt on train OOF, full-train refit, test once ---
    train_prevalence = float(y_train.mean())
    oof_scores: dict[str, FloatArray] = {
        "dummy": np.full(len(train_df), train_prevalence, dtype=np.float64),
        "rule": model.rule_oof_scores(train_df, train_folds),
    }
    test_scores: dict[str, FloatArray] = {
        "dummy": np.full(len(test_df), train_prevalence, dtype=np.float64),
        "rule": model.rule_scores(train_df, test_df),
    }
    platt_params: dict[str, tuple[float, float]] = {}
    fitted_full: dict[str, model.FittedModel] = {}
    for family in ("logistic", "hgb"):
        config = locked[family]["config"]
        oof = oof_by_config[str(locked[family]["config_id"])]
        a, b = model.platt_fit(y_train, oof)
        platt_params[family] = (a, b)
        oof_scores[family] = oof
        oof_scores[f"{family}_calibrated"] = model.platt_apply(oof, a, b)
        fitted = model.fit_model(
            family,
            config,
            features.transform(train_df, features.PRIMARY_FEATURES),
            y_train,
        )
        fitted_full[family] = fitted
        test_raw = model.predict_scores(
            fitted, features.transform(test_df, features.PRIMARY_FEATURES)
        )
        test_scores[family] = test_raw
        test_scores[f"{family}_calibrated"] = model.platt_apply(test_raw, a, b)

    model_names = [
        "dummy",
        "rule",
        "logistic",
        "logistic_calibrated",
        "hgb",
        "hgb_calibrated",
    ]
    split_data = {
        "oof": (y_train, train_row_index, oof_scores),
        "test": (y_test, test_row_index, test_scores),
    }

    # 6. model_metrics
    metric_rows = [
        _model_metric_row(split, name, y, scores[name], ridx)
        for split, (y, ridx, scores) in split_data.items()
        for name in model_names
    ]
    metric_rows.sort(key=lambda r: (str(r["split"]), str(r["model"])))

    # 7. threshold_metrics (dummy excluded: constant score)
    threshold_rows: list[dict[str, Any]] = []
    for split, (y, _ridx, scores) in split_data.items():
        for name in model_names[1:]:
            for label, threshold in (
                ("cost_central_0.25", PRIMARY_THRESHOLD),
                ("conventional_0.50", SECONDARY_THRESHOLD),
            ):
                entry = metrics.threshold_metrics(y, scores[name], threshold)
                threshold_rows.append(
                    {
                        "split": split,
                        "model": name,
                        "threshold_label": label,
                        "threshold": threshold,
                        **entry,
                    }
                )
    threshold_rows.sort(
        key=lambda r: (str(r["split"]), str(r["model"]), float(r["threshold"]))
    )

    # 8. alert_budget_metrics
    budget_rows: list[dict[str, Any]] = []
    for split, (y, ridx, scores) in split_data.items():
        for name in ("rule", "logistic_calibrated", "hgb_calibrated"):
            for pct in ALERT_BUDGETS:
                entry = metrics.alert_budget_metrics(y, scores[name], ridx, pct)
                budget_rows.append(
                    {"split": split, "model": name, "budget_pct": pct, **entry}
                )
    budget_rows.sort(
        key=lambda r: (str(r["split"]), str(r["model"]), int(r["budget_pct"]))
    )

    # 9. calibration_bins (learned models only)
    calibration_rows: list[dict[str, Any]] = []
    for split, (y, _ridx, scores) in split_data.items():
        for name in (
            "logistic",
            "logistic_calibrated",
            "hgb",
            "hgb_calibrated",
        ):
            for bin_entry in metrics.calibration_bins(y, scores[name]):
                calibration_rows.append({"split": split, "model": name, **bin_entry})
    calibration_rows.sort(
        key=lambda r: (str(r["split"]), str(r["model"]), int(r["bin"]))
    )

    # 10. ablation_metrics (OOF only, locked hyperparameters)
    ablation_rows: list[dict[str, Any]] = []
    for family in ("logistic", "hgb"):
        config = locked[family]["config"]
        primary_pr_auc = float(locked[family]["oof_pr_auc"])
        for variant, feature_list in features.ABLATION_VARIANTS.items():
            if variant == "primary":
                oof = oof_by_config[str(locked[family]["config_id"])]
            else:
                oof = model.oof_predictions(
                    train_df, feature_list, family, config, train_folds
                )
            pr_auc = metrics.average_precision(y_train, oof, train_row_index)
            removed = sorted(set(features.PRIMARY_FEATURES) - set(feature_list))
            added = sorted(set(feature_list) - set(features.PRIMARY_FEATURES))
            ablation_rows.append(
                {
                    "model": family,
                    "variant": variant,
                    "features_removed": ";".join(removed),
                    "features_added": ";".join(added),
                    "n_features": len(feature_list),
                    "oof_pr_auc": pr_auc,
                    "oof_roc_auc": metrics.roc_auc(y_train, oof),
                    "oof_brier": metrics.brier(y_train, oof),
                    "delta_pr_auc_vs_primary": pr_auc - primary_pr_auc,
                }
            )
    ablation_rows.sort(key=lambda r: (str(r["model"]), str(r["variant"])))

    # 11. permutation_importance (headline model, OOF)
    importance = model.permutation_importance_oof(
        train_df,
        features.PRIMARY_FEATURES,
        headline,
        locked[headline]["config"],
        train_folds,
    )
    importance_rows = [{"model": headline, **entry} for entry in importance]

    # 12. logistic_coefficients (full-train locked LR; the app scorer)
    lr_fitted = fitted_full["logistic"]
    assert lr_fitted.scaler is not None
    coefficients = np.asarray(lr_fitted.estimator.coef_[0], dtype=np.float64)
    intercept = float(lr_fitted.estimator.intercept_[0])
    coefficient_rows: list[dict[str, Any]] = []
    for i, feature in enumerate(features.PRIMARY_FEATURES):
        coefficient_rows.append(
            {
                "feature": feature,
                "transform": features.transform_name(feature),
                "scaler_mean": float(lr_fitted.scaler.mean_[i]),
                "scaler_scale": float(lr_fitted.scaler.scale_[i]),
                "coefficient": float(coefficients[i]),
                "odds_ratio_per_sd": float(math.exp(float(coefficients[i]))),
            }
        )
    coefficient_rows.sort(key=lambda r: -abs(float(r["coefficient"])))
    for rank, entry in enumerate(coefficient_rows, start=1):
        entry["rank_abs"] = rank

    # 13. cost_sensitivity (headline calibrated, labelled assumptions)
    cost_rows: list[dict[str, Any]] = []
    for split, (y, _ridx, scores) in split_data.items():
        headline_scores = scores[f"{headline}_calibrated"]
        for offer_cost in COST_GRID_COSTS:
            for save_rate in COST_GRID_SAVE_RATES:
                for margin in COST_GRID_MARGINS:
                    threshold = offer_cost / (save_rate * margin)
                    entry = metrics.threshold_metrics(y, headline_scores, threshold)
                    alerts = int(entry["alert_count"])
                    expected_net = (
                        int(entry["tp"]) * save_rate * margin - alerts * offer_cost
                    )
                    cost_rows.append(
                        {
                            "split": split,
                            "offer_cost": offer_cost,
                            "save_rate": save_rate,
                            "margin": margin,
                            "threshold": threshold,
                            "alert_count": alerts,
                            "alert_rate": float(entry["alert_rate"]),
                            "tp": int(entry["tp"]),
                            "fp": int(entry["fp"]),
                            "expected_net_value": float(expected_net),
                            "expected_net_per_alert": (
                                float(expected_net / alerts) if alerts else 0.0
                            ),
                        }
                    )
    cost_rows.sort(
        key=lambda r: (
            str(r["split"]),
            int(r["offer_cost"]),
            float(r["save_rate"]),
            int(r["margin"]),
        )
    )

    # 14. retention_segments (full-data waterfall, sums to 3,150)
    segment_labels = features.retention_segment(df)
    retention_rows: list[dict[str, Any]] = []
    for rank, segment in enumerate(sorted(RETENTION_ACTIONS), start=1):
        mask = np.asarray([s == segment for s in segment_labels])
        n = int(mask.sum())
        positives = int(y_all[mask].sum())
        retention_rows.append(
            {
                "priority_rank": rank,
                "segment": segment,
                "definition": RETENTION_ACTIONS[segment]["definition"],
                "n": n,
                "share": n / len(df),
                # An empty waterfall segment (non-active contractual
                # without a complaint has n=0 in this file) records
                # blank rates, never a fabricated 0% churn.
                "churn_rate": positives / n if n else float("nan"),
                "median_customer_value": (
                    float(
                        np.median(df["customer_value"].to_numpy(dtype=np.float64)[mask])
                    )
                    if n
                    else float("nan")
                ),
                "action": RETENTION_ACTIONS[segment]["action"],
                "owner": RETENTION_ACTIONS[segment]["owner"],
                "experiment": RETENTION_EXPERIMENT,
            }
        )
    if sum(int(r["n"]) for r in retention_rows) != len(df):
        raise ValueError("retention waterfall does not sum to the full sample")

    # 15. bootstrap_ci (test, paired, 1,000 resamples, seed 42)
    headline_test = test_scores[f"{headline}_calibrated"]

    def pr_auc_metric(y: IntArray, s: FloatArray, ridx: IntArray) -> float:
        return metrics.average_precision(y, s, ridx)

    def dummy_pr_auc_metric(y: IntArray, _s: FloatArray, _ridx: IntArray) -> float:
        return float(y.mean())

    def brier_metric(y: IntArray, s: FloatArray, _ridx: IntArray) -> float:
        return metrics.brier(y, s)

    bootstrap_specs: list[tuple[str, str, FloatArray, FloatArray, Any, Any]] = [
        (
            f"{headline}_calibrated_vs_dummy",
            "pr_auc",
            headline_test,
            test_scores["dummy"],
            pr_auc_metric,
            dummy_pr_auc_metric,
        ),
        (
            f"{headline}_calibrated_vs_rule",
            "pr_auc",
            headline_test,
            test_scores["rule"],
            pr_auc_metric,
            pr_auc_metric,
        ),
        (
            f"{headline}_calibrated_vs_{other}_calibrated",
            "pr_auc",
            headline_test,
            test_scores[f"{other}_calibrated"],
            pr_auc_metric,
            pr_auc_metric,
        ),
        (
            f"{headline}_calibrated_vs_{headline}_uncalibrated",
            "brier",
            headline_test,
            test_scores[headline],
            brier_metric,
            brier_metric,
        ),
    ]
    bootstrap_rows: list[dict[str, Any]] = []
    for comparison, metric_name, score_a, score_b, fn_a, fn_b in bootstrap_specs:

        # Paired difference with possibly different metric definitions
        # (dummy PR-AUC = resample prevalence) needs its own loop.
        estimate = float(fn_a(y_test, score_a, test_row_index)) - float(
            fn_b(y_test, score_b, test_row_index)
        )
        rng = np.random.default_rng(model.SEED)
        differences: list[float] = []
        for _ in range(1000):
            idx = rng.integers(0, len(y_test), size=len(y_test)).astype(np.int64)
            y_resampled = y_test[idx]
            if int(y_resampled.sum()) in (0, len(y_test)):
                continue
            differences.append(
                float(fn_a(y_resampled, score_a[idx], test_row_index[idx]))
                - float(fn_b(y_resampled, score_b[idx], test_row_index[idx]))
            )
        lower, upper = np.percentile(np.asarray(differences), [2.5, 97.5])
        bootstrap_rows.append(
            {
                "comparison": comparison,
                "metric": metric_name,
                "estimate": estimate,
                "ci_lower": float(lower),
                "ci_upper": float(upper),
                "resamples": 1000,
                "seed": model.SEED,
            }
        )
    bootstrap_rows.sort(key=lambda r: (str(r["comparison"]), str(r["metric"])))

    # 16. scored_test_customers (ranked by headline calibrated score)
    order = metrics.ranking_order(headline_test, test_row_index)
    scored_rows: list[dict[str, Any]] = []
    for rank, position in enumerate(order, start=1):
        i = int(position)
        scored_rows.append(
            {
                "row_index": int(test_row_index[i]),
                "churn": int(y_test[i]),
                "p_dummy": float(test_scores["dummy"][i]),
                "p_rule": float(test_scores["rule"][i]),
                "p_logistic": float(test_scores["logistic_calibrated"][i]),
                "p_hgb": float(test_scores["hgb_calibrated"][i]),
                "p_headline_calibrated": float(headline_test[i]),
                "rank_headline": rank,
                "alert_cost_central": int(headline_test[i] >= PRIMARY_THRESHOLD),
                "complains": int(test_df["complains"].iloc[i]),
                "status": int(test_df["status"].iloc[i]),
                "tariff_plan": int(test_df["tariff_plan"].iloc[i]),
                "customer_value": float(test_df["customer_value"].iloc[i]),
            }
        )

    # 1. data_quality
    charge10 = df[df["charge_amount"] == 10]
    quality_entries: list[tuple[str, str, str, str]] = [
        ("age_mapping_deterministic", "1", "1", "age recode of age_group"),
        (
            "charge_amount_level_10_churners",
            str(int(charge10[features.LABEL].sum())),
            "0",
            "page says charge 0-9; file has level 10",
        ),
        (
            "charge_amount_level_10_rows",
            str(len(charge10)),
            "7",
            "kept as ordinal, never currency",
        ),
        ("columns", str(len(features.ALL_COLUMNS)), "14", "13 features + label"),
        (
            "conflicting_label_duplicate_groups_12col",
            str(dup12[2]),
            "14",
            "identical vectors, different labels",
        ),
        (
            "conflicting_label_duplicate_groups_13col",
            str(dup13[2]),
            "14",
            "13-feature definition; same grouping",
        ),
        (
            "duplicate_groups_12col",
            str(dup12[1]),
            "162",
            "group key = 12 model-usable columns",
        ),
        ("duplicate_groups_13col", str(dup13[1]), "162", "incl. age"),
        (
            "duplicate_rows_beyond_first_12col",
            str(dup12[0]),
            "314",
            "never deduped; grouped in every split",
        ),
        ("duplicate_rows_beyond_first_13col", str(dup13[0]), "314", "incl. age"),
        ("missing_total", "0", "0", "0 missing in every column"),
        ("positives", str(int(y_all.sum())), "495", "churned by month 12"),
        (
            "prevalence",
            f"{float(y_all.mean()):.6f}",
            "0.157143",
            "dummy accuracy 0.842857; PR-AUC baseline",
        ),
        ("rows", str(len(df)), "3150", "one row per sampled customer"),
        (
            "split_group_disjoint",
            "1",
            "1",
            "no duplicate group straddles train/test or any fold",
        ),
        (
            "zero_frequency_of_sms_rows",
            str(int((df["frequency_of_sms"] == 0).sum())),
            "603",
            "zero-inflated usage",
        ),
        (
            "zero_seconds_of_use_rows",
            str(int((df["seconds_of_use"] == 0).sum())),
            "154",
            "zero-inflated usage",
        ),
    ]
    quality_rows = [
        {"metric": m, "value": v, "expected": e, "note": n}
        for m, v, e, n in sorted(quality_entries)
    ]

    # 2. feature_summary
    feature_rows: list[dict[str, Any]] = []
    for column in features.ALL_COLUMNS:
        series = df[column].astype(np.float64)
        feature_rows.append(
            {
                "feature": column,
                "role": features.FEATURE_ROLES[column],
                "min": float(series.min()),
                "p25": float(series.quantile(0.25)),
                "median": float(series.median()),
                "p75": float(series.quantile(0.75)),
                "max": float(series.max()),
                "mean": float(series.mean()),
                "zero_count": int((series == 0).sum()),
                "missing_count": int(series.isna().sum()),
                "unique_count": int(series.nunique()),
            }
        )
    feature_rows.sort(key=lambda r: str(r["feature"]))

    # 4. split_summary
    split_rows: list[dict[str, Any]] = []
    for split_name, part in (
        ("full", df),
        ("test", test_df),
        ("train", train_df),
    ):
        part_keys = features.group_keys(part)
        counts: dict[tuple[float, ...], int] = {}
        for key in part_keys:
            counts[key] = counts.get(key, 0) + 1
        dup_groups = sum(1 for c in counts.values() if c > 1)
        rows_in_dup = sum(c for c in counts.values() if c > 1)
        split_rows.append(
            {
                "split": split_name,
                "n": len(part),
                "positives": int(part[features.LABEL].sum()),
                "prevalence": float(part[features.LABEL].mean()),
                "duplicate_groups": dup_groups,
                "rows_in_duplicate_groups": rows_in_dup,
            }
        )
    split_rows.sort(key=lambda r: str(r["split"]))

    # 5. validation_tuning (drop helper keys)
    tuning_table = [
        {
            "model": r["model"],
            "config_id": r["config_id"],
            "params": r["params"],
            "oof_pr_auc": r["oof_pr_auc"],
            "oof_roc_auc": r["oof_roc_auc"],
            "oof_brier": r["oof_brier"],
            "selected": bool(r["selected"]),
        }
        for r in tuning_rows
    ]
    tuning_table.sort(key=lambda r: (str(r["model"]), str(r["config_id"])))

    tables: dict[str, list[dict[str, Any]]] = {
        "data_quality": quality_rows,
        "feature_summary": feature_rows,
        "segment_churn_rates": _segment_rows(df),
        "split_summary": split_rows,
        "validation_tuning": tuning_table,
        "model_metrics": metric_rows,
        "threshold_metrics": threshold_rows,
        "alert_budget_metrics": budget_rows,
        "calibration_bins": calibration_rows,
        "ablation_metrics": ablation_rows,
        "permutation_importance": importance_rows,
        "logistic_coefficients": coefficient_rows,
        "cost_sensitivity": cost_rows,
        "retention_segments": retention_rows,
        "bootstrap_ci": bootstrap_rows,
        "scored_test_customers": scored_rows,
    }
    for name, rows in tables.items():
        _write_csv(pd.DataFrame(rows), processed_dir / f"{name}.csv")

    # data_source.json with the model_meta block (plan section 6).
    source: dict[str, Any] = {
        "dataset": "Iranian Churn",
        "uci_id": 563,
        "citation": "Iranian Churn [Dataset]. (2020). UCI Machine Learning "
        "Repository. https://doi.org/10.24432/C5JW3Z",
        "doi": "10.24432/C5JW3Z",
        "licence": "CC BY 4.0",
        "download_url": DATASET_URL,
        "download_date": download_date,
        "zip_bytes": ZIP_BYTES,
        "zip_sha256": ZIP_SHA256,
        "zip_member": ZIP_MEMBER,
        "raw_csv": "data/raw/customer_churn.csv",
        "raw_csv_bytes": CSV_BYTES,
        "raw_csv_sha256": CSV_SHA256,
        "rows": len(df),
        "columns": len(features.ALL_COLUMNS),
        "positives": int(y_all.sum()),
        "prevalence": round(float(y_all.mean()), 6),
        "duplicate_rows_beyond_first": dup12[0],
        "duplicate_groups": dup12[1],
        "conflicting_label_duplicate_groups": dup12[2],
        "synthetic": False,
        "model_meta": {
            "seed": model.SEED,
            "split_method": "StratifiedGroupKFold(n_splits=5, shuffle=True, "
            "random_state=42) on the 12-column duplicate-group key; "
            "fold 0 = locked test",
            "train_n": len(train_df),
            "train_positives": int(y_train.sum()),
            "test_n": len(test_df),
            "test_positives": int(y_test.sum()),
            "primary_features": features.PRIMARY_FEATURES,
            "locked_configs": {
                family: {
                    "config_id": locked[family]["config_id"],
                    "params": locked[family]["params"],
                    "oof_pr_auc": round(float(locked[family]["oof_pr_auc"]), 6),
                }
                for family in ("logistic", "hgb")
            },
            "headline_model": headline,
            "headline_oof_pr_auc_gap": round(
                abs(
                    float(locked["logistic"]["oof_pr_auc"])
                    - float(locked["hgb"]["oof_pr_auc"])
                ),
                6,
            ),
            "selection_source": "train OOF PR-AUC only; gap < 0.005 -> logistic",
            "platt_parameters": {
                family: {
                    "a": round(platt_params[family][0], 6),
                    "b": round(platt_params[family][1], 6),
                    "fitted_on": "train out-of-fold predictions",
                }
                for family in ("logistic", "hgb")
            },
            "logistic_intercept": round(intercept, 6),
            "thresholds": {
                "cost_central": PRIMARY_THRESHOLD,
                "conventional": SECONDARY_THRESHOLD,
            },
        },
    }
    data_source_path.parent.mkdir(parents=True, exist_ok=True)
    data_source_path.write_text(
        json.dumps(source, indent=2, sort_keys=False) + "\n", encoding="utf-8"
    )

    test_metrics = {str(r["model"]): r for r in metric_rows if r["split"] == "test"}
    return {
        "train_n": len(train_df),
        "train_positives": int(y_train.sum()),
        "test_n": len(test_df),
        "test_positives": int(y_test.sum()),
        "test_prevalence": float(y_test.mean()),
        "headline_model": headline,
        "locked_configs": {family: locked[family]["config_id"] for family in locked},
        "test_pr_auc": {
            name: float(test_metrics[name]["pr_auc"]) for name in model_names
        },
        "tables": sorted(tables),
    }


def main() -> None:
    """CLI: fetch + build by default; --offline rebuilds from the raw CSV."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--offline",
        action="store_true",
        help="rebuild from committed raw CSV, no network",
    )
    parser.add_argument(
        "--use-cache",
        action="store_true",
        help="alias for --offline",
    )
    args = parser.parse_args()

    if args.offline or args.use_cache:
        if not RAW_CSV.exists():
            raise SystemExit(f"offline rebuild needs {RAW_CSV} (missing)")
        csv_bytes = RAW_CSV.read_bytes()
        if sha256_hex(csv_bytes) != CSV_SHA256:
            raise SystemExit("committed raw CSV hash mismatch: stop and report")
        download_date = "not recorded (offline rebuild)"
        if DATA_SOURCE_JSON.exists():
            existing = json.loads(DATA_SOURCE_JSON.read_text(encoding="utf-8"))
            download_date = str(existing.get("download_date", download_date))
    else:
        fetch_dataset()
        download_date = time.strftime("%Y-%m-%d")

    df = features.load_raw(str(RAW_CSV))
    summary = build_all(df, download_date=download_date)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
