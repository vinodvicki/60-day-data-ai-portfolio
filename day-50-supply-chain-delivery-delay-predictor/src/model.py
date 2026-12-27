"""Model comparison, selection and evaluation for Day 50.

Baselines first (prevalence, hops rule, logistic), then random forest
and histogram gradient boosting on engineered booking-time features.
Primary model and threshold are chosen on validation only; the test
split is touched once for final reporting.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from src.features import assert_no_leakage, engineered_matrix, raw_planned_matrix
from src.metrics import (
    bootstrap_pr_auc_ci,
    calibration_bins,
    confusion_at,
    expected_cost,
    precision_at_k,
    ranking_metrics,
    scenario_precision,
)

SEED = 42
MISS_COST = 5.0
ALERT_COST = 1.0


def split_indices(
    y: np.ndarray,
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Stratified 60/20/20 train/validation/test indices (seed 42).

    No timestamps or shipment groups exist in Cargo 2000, so a
    time/group split is impossible; stratification keeps prevalence
    matched across splits (justification in docs/methods_and_caveats.md).
    """
    idx = np.arange(len(y))
    train_val, test = train_test_split(
        idx, test_size=0.20, random_state=SEED, stratify=y
    )
    train, val = train_test_split(
        train_val, test_size=0.25, random_state=SEED, stratify=y[train_val]
    )
    return (
        np.sort(train),
        np.sort(val),
        np.sort(test),
    )


def make_models() -> dict[str, tuple[str, Any]]:
    """Candidate models mapped to (feature_set, estimator)."""
    logistic = make_pipeline(
        SimpleImputer(strategy="median"),
        StandardScaler(),
        LogisticRegression(max_iter=1000, random_state=SEED),
    )
    logistic_eng = make_pipeline(
        SimpleImputer(strategy="median"),
        StandardScaler(),
        LogisticRegression(max_iter=1000, random_state=SEED),
    )
    forest = make_pipeline(
        SimpleImputer(strategy="median"),
        RandomForestClassifier(
            n_estimators=400,
            min_samples_leaf=5,
            random_state=SEED,
            n_jobs=1,
        ),
    )
    boosting = HistGradientBoostingClassifier(
        max_iter=300, learning_rate=0.06, random_state=SEED
    )
    return {
        "logistic_raw": ("raw", logistic),
        "logistic_engineered": ("engineered", logistic_eng),
        "random_forest_engineered": ("engineered", forest),
        "hist_gradient_boosting_engineered": ("engineered", boosting),
    }


def feature_matrices(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Raw and engineered matrices, leakage-checked."""
    matrices = {
        "raw": raw_planned_matrix(df),
        "engineered": engineered_matrix(df),
    }
    for matrix in matrices.values():
        assert_no_leakage(list(matrix.columns))
    return matrices


def cross_validate(
    matrices: dict[str, pd.DataFrame],
    y: np.ndarray,
    train_val_idx: np.ndarray,
) -> pd.DataFrame:
    """5-fold stratified CV PR-AUC/ROC-AUC on train+validation."""
    rows: list[dict[str, Any]] = []
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
    y_tv = y[train_val_idx]
    for name, (feature_set, estimator) in make_models().items():
        x_tv = matrices[feature_set].iloc[train_val_idx]
        pr_scores: list[float] = []
        roc_scores: list[float] = []
        for fold_train, fold_val in cv.split(x_tv, y_tv):
            from sklearn.base import clone

            model = clone(estimator)
            model.fit(x_tv.iloc[fold_train], y_tv[fold_train])
            scores = model.predict_proba(x_tv.iloc[fold_val])[:, 1]
            metrics = ranking_metrics(y_tv[fold_val], scores)
            pr_scores.append(metrics["pr_auc"])
            roc_scores.append(metrics["roc_auc"])
        rows.append(
            {
                "model": name,
                "feature_set": feature_set,
                "cv_pr_auc_mean": float(np.mean(pr_scores)),
                "cv_pr_auc_std": float(np.std(pr_scores)),
                "cv_roc_auc_mean": float(np.mean(roc_scores)),
                "cv_roc_auc_std": float(np.std(roc_scores)),
            }
        )
    return pd.DataFrame(rows)


def choose_threshold(
    y_val: np.ndarray, val_scores: np.ndarray
) -> tuple[float, float, pd.DataFrame]:
    """Cost-optimal and F1-optimal thresholds from validation only."""
    candidates = np.unique(np.round(val_scores, 6))
    rows: list[dict[str, float]] = []
    for threshold in candidates:
        conf = confusion_at(y_val, val_scores, float(threshold))
        rows.append(
            {
                "threshold": float(threshold),
                "precision": conf["precision"],
                "recall": conf["recall"],
                "f1": conf["f1"],
                "alert_rate": conf["alert_rate"],
                "expected_cost": expected_cost(
                    y_val, val_scores, float(threshold), MISS_COST, ALERT_COST
                ),
            }
        )
    sweep = pd.DataFrame(rows).sort_values("threshold").reset_index(drop=True)
    cost_row = sweep.loc[sweep["expected_cost"].idxmin()]
    f1_row = sweep.loc[sweep["f1"].idxmax()]
    return float(cost_row["threshold"]), float(f1_row["threshold"]), sweep


def platt_fit(scores: np.ndarray, y: np.ndarray) -> LogisticRegression:
    """Platt scaling fitted on validation scores."""
    model = LogisticRegression(max_iter=1000, random_state=SEED)
    model.fit(scores.reshape(-1, 1), y)
    return model


def segment_performance(
    df: pd.DataFrame,
    labels: pd.DataFrame,
    test_idx: np.ndarray,
    test_scores: np.ndarray,
    threshold: float,
) -> pd.DataFrame:
    """Per-segment test performance by route structure."""
    frame = pd.DataFrame(
        {
            "y": labels["late"].to_numpy()[test_idx],
            "score": test_scores,
            "o_hops": df["o_hops"].to_numpy()[test_idx],
            "legs": df["legs"].to_numpy()[test_idx],
            "planned_min": labels["outgoing_planned_min"].to_numpy()[test_idx],
        }
    )
    frame["planned_quartile"] = pd.qcut(
        frame["planned_min"], 4, labels=["Q1", "Q2", "Q3", "Q4"]
    ).astype(str)
    rows: list[dict[str, Any]] = []
    for segment_col in ("o_hops", "legs", "planned_quartile"):
        for value, group in frame.groupby(segment_col, sort=True):
            y_seg = group["y"].to_numpy()
            s_seg = group["score"].to_numpy()
            conf = confusion_at(y_seg, s_seg, threshold)
            rows.append(
                {
                    "segment": segment_col,
                    "value": str(value),
                    "n": float(len(group)),
                    "positives": float(y_seg.sum()),
                    "prevalence": float(y_seg.mean()),
                    "pr_auc": (
                        ranking_metrics(y_seg, s_seg)["pr_auc"]
                        if len(np.unique(y_seg)) > 1
                        else 0.0
                    ),
                    "precision_at_threshold": conf["precision"],
                    "recall_at_threshold": conf["recall"],
                    "alert_rate": conf["alert_rate"],
                }
            )
    return pd.DataFrame(rows)


def evaluate_all(df: pd.DataFrame, labels: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Run the full comparison and return every processed table."""
    y = labels["late"].to_numpy()
    matrices = feature_matrices(df)
    train_idx, val_idx, test_idx = split_indices(y)
    train_val_idx = np.sort(np.concatenate([train_idx, val_idx]))

    cv_summary = cross_validate(matrices, y, train_val_idx)

    # Fit candidates on train, score validation for selection.
    fitted: dict[str, Any] = {}
    val_scores_by_model: dict[str, np.ndarray] = {}
    metric_rows: list[dict[str, Any]] = []
    for name, (feature_set, estimator) in make_models().items():
        x = matrices[feature_set]
        estimator.fit(x.iloc[train_idx], y[train_idx])
        fitted[name] = (feature_set, estimator)
        val_scores = estimator.predict_proba(x.iloc[val_idx])[:, 1]
        val_scores_by_model[name] = val_scores
        metrics = ranking_metrics(y[val_idx], val_scores)
        metric_rows.append({"model": name, "split": "validation", **metrics})

    # Primary chosen by 5-fold CV PR-AUC on train+validation (more
    # stable than a single validation split); validation is then used
    # only for threshold + calibration, test touched once.
    primary_name = str(cv_summary.loc[cv_summary["cv_pr_auc_mean"].idxmax(), "model"])
    primary_feature_set, primary = fitted[primary_name]
    x_primary = matrices[primary_feature_set]
    val_scores = val_scores_by_model[primary_name]
    test_scores = primary.predict_proba(x_primary.iloc[test_idx])[:, 1]

    threshold, f1_threshold, sweep = choose_threshold(y[val_idx], val_scores)

    # Baselines on test: prevalence, hops rule, primary, calibrated.
    prevalence = float(y[train_idx].mean())
    rule_scores = (df["o_hops"].to_numpy()[test_idx] >= 2).astype(float)
    platt = platt_fit(val_scores, y[val_idx])
    calibrated_test = platt.predict_proba(test_scores.reshape(-1, 1))[:, 1]
    ci_lo, ci_hi = bootstrap_pr_auc_ci(y[test_idx], test_scores)

    for name, scores in (
        ("prevalence_baseline", np.full(len(test_idx), prevalence)),
        ("rule_o_hops_ge_2", rule_scores),
        (primary_name, test_scores),
        (f"{primary_name}_platt_calibrated", calibrated_test),
    ):
        metrics = ranking_metrics(y[test_idx], scores)
        # Confusion only where the threshold is meaningful: primary at
        # the validation-chosen threshold, rule at its natural 0.5.
        # Prevalence/calibrated rows report ranking metrics only.
        if name == primary_name:
            conf = confusion_at(y[test_idx], scores, threshold)
            row_threshold = threshold
        elif name == "rule_o_hops_ge_2":
            conf = confusion_at(y[test_idx], scores, 0.5)
            row_threshold = 0.5
        else:
            conf = {
                key: np.nan
                for key in (
                    "tp",
                    "fp",
                    "fn",
                    "tn",
                    "precision",
                    "recall",
                    "f1",
                    "alert_rate",
                )
            }
            row_threshold = np.nan
        metric_rows.append(
            {
                "model": name,
                "split": "test",
                **metrics,
                "threshold": row_threshold,
                "tp": conf["tp"],
                "fp": conf["fp"],
                "fn": conf["fn"],
                "tn": conf["tn"],
                "precision": conf["precision"],
                "recall": conf["recall"],
                "f1": conf["f1"],
                "alert_rate": conf["alert_rate"],
                "expected_cost": (
                    expected_cost(
                        y[test_idx], scores, row_threshold, MISS_COST, ALERT_COST
                    )
                    if not np.isnan(row_threshold)
                    else np.nan
                ),
                "pr_auc_ci_lo": ci_lo if name == primary_name else np.nan,
                "pr_auc_ci_hi": ci_hi if name == primary_name else np.nan,
                "is_primary": float(name == primary_name),
            }
        )
    model_metrics = pd.DataFrame(metric_rows)

    alert_rows = [
        precision_at_k(y[test_idx], test_scores, fraction)
        for fraction in (0.05, 0.10, 0.20)
    ]
    conf_test = confusion_at(y[test_idx], test_scores, threshold)
    sensitivity = conf_test["recall"]
    fpr = conf_test["fp"] / (conf_test["fp"] + conf_test["tn"])
    for scenario_prev in (0.05, 0.10, 0.20):
        alert_rows.append(
            {
                "budget_fraction": np.nan,
                "k": np.nan,
                "hits": np.nan,
                "precision_at_k": scenario_precision(sensitivity, fpr, scenario_prev),
                "recall_at_k": sensitivity,
                "lift_vs_prevalence": scenario_precision(
                    sensitivity, fpr, scenario_prev
                )
                / scenario_prev,
                "scenario_prevalence": scenario_prev,
            }
        )
    alert_budget = pd.DataFrame(alert_rows)

    calibration = calibration_bins(y[test_idx], test_scores)
    calibration["model"] = primary_name
    calibrated_bins = calibration_bins(y[test_idx], calibrated_test)
    calibrated_bins["model"] = f"{primary_name}_platt_calibrated"
    calibration = pd.concat([calibration, calibrated_bins], ignore_index=True)

    segments = segment_performance(df, labels, test_idx, test_scores, threshold)

    importance = permutation_importance(
        primary,
        x_primary.iloc[test_idx],
        y[test_idx],
        n_repeats=10,
        random_state=SEED,
        scoring="average_precision",
        n_jobs=1,
    )
    permutation = (
        pd.DataFrame(
            {
                "feature": list(x_primary.columns),
                "importance_mean": importance.importances_mean,
                "importance_std": importance.importances_std,
            }
        )
        .sort_values("importance_mean", ascending=False)
        .reset_index(drop=True)
    )

    def prediction_frame(idx: np.ndarray, scores: np.ndarray) -> pd.DataFrame:
        return (
            pd.DataFrame(
                {
                    "source_row": labels["source_row"].to_numpy()[idx],
                    "y_true": y[idx],
                    "score": scores,
                    "o_hops": df["o_hops"].to_numpy()[idx],
                    "legs": df["legs"].to_numpy()[idx],
                    "outgoing_planned_min": labels["outgoing_planned_min"].to_numpy()[
                        idx
                    ],
                    "delay_min": labels["delay_min"].to_numpy()[idx],
                }
            )
            .sort_values("source_row")
            .reset_index(drop=True)
        )

    val_predictions = prediction_frame(val_idx, val_scores)
    test_predictions = prediction_frame(test_idx, test_scores)
    priority = (
        test_predictions.sort_values(["score", "source_row"], ascending=[False, True])
        .head(50)
        .reset_index(drop=True)
    )
    priority.insert(0, "rank", np.arange(1, len(priority) + 1))

    split_summary = pd.DataFrame(
        [
            {
                "split": name,
                "n": float(len(idx)),
                "positives": float(y[idx].sum()),
                "prevalence": float(y[idx].mean()),
            }
            for name, idx in (
                ("train", train_idx),
                ("validation", val_idx),
                ("test", test_idx),
            )
        ]
    )

    route_summary = (
        pd.DataFrame(
            {
                "o_hops": df["o_hops"],
                "legs": df["legs"],
                "late": y,
                "delay_min": labels["delay_min"],
            }
        )
        .groupby(["o_hops", "legs"], as_index=False)
        .agg(
            n=("late", "size"),
            positives=("late", "sum"),
            late_rate=("late", "mean"),
            median_delay_min=("delay_min", "median"),
        )
        .sort_values(["o_hops", "legs"])
        .reset_index(drop=True)
    )

    meta = pd.DataFrame(
        [
            {
                "primary_model": primary_name,
                "feature_set": primary_feature_set,
                "threshold_cost_5_to_1": threshold,
                "threshold_f1": f1_threshold,
                "miss_cost": MISS_COST,
                "alert_cost": ALERT_COST,
                "seed": float(SEED),
            }
        ]
    )

    return {
        "class_and_route_summary": route_summary,
        "split_summary": split_summary,
        "cv_summary": cv_summary,
        "model_metrics": model_metrics,
        "threshold_sweep": sweep,
        "alert_budget": alert_budget,
        "calibration_bins": calibration,
        "per_segment_performance": segments,
        "permutation_importance": permutation,
        "priority_list": priority,
        "validation_predictions": val_predictions,
        "test_predictions": test_predictions,
        "model_meta": meta,
    }
