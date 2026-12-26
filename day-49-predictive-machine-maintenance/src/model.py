"""Frozen modelling design (plan section 4): split, pipelines, selection.

Stratified 60/20/20 train/validation/test (seed 42); models fit on train
only; validation used for primary selection, Platt calibration and
threshold choice (reuse disclosed); test touched once for final metrics.
Class weights + threshold moving only; resampling is banned. Engineered
features are disclosed rule recovery. No file I/O.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

try:
    from src import features, metrics
except ImportError:  # pragma: no cover - direct src/ execution
    import features  # type: ignore[no-redef]
    import metrics  # type: ignore[no-redef]

SEED = 42
ML_MODELS = ["logreg_raw", "logreg_engineered", "random_forest_engineered"]
MODEL_ORDER = [
    "never_alert",
    "rules_strict",
    "rules_plus_twf",
    *ML_MODELS,
]
SIMPLICITY_ORDER = list(ML_MODELS)  # tie-break: earlier = simpler
TIE_TOLERANCE = 0.005
BUDGET_PCTS = [1.0, 2.0, 5.0, 10.0]


def make_splits(
    df: pd.DataFrame, seed: int = SEED
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Stratified 60/20/20 train/validation/test on Machine failure."""
    train, rest = train_test_split(
        df,
        test_size=0.4,
        random_state=seed,
        shuffle=True,
        stratify=df["Machine failure"],
    )
    validation, test = train_test_split(
        rest,
        test_size=0.5,
        random_state=seed,
        shuffle=True,
        stratify=rest["Machine failure"],
    )
    return (
        train.sort_values("UDI", kind="mergesort").reset_index(drop=True),
        validation.sort_values("UDI", kind="mergesort").reset_index(drop=True),
        test.sort_values("UDI", kind="mergesort").reset_index(drop=True),
    )


def build_pipeline(model_id: str) -> Pipeline:
    """One frozen sklearn pipeline; preprocessing fitted on train only."""
    engineered = model_id != "logreg_raw"
    numeric = list(features.PROCESS_COLUMNS)
    if engineered:
        numeric = [*numeric, *features.ENGINEERED_COLUMNS]
    if model_id in ("logreg_raw", "logreg_engineered"):
        prep = ColumnTransformer(
            [
                ("numeric", StandardScaler(), numeric),
                (
                    "onehot",
                    OneHotEncoder(
                        categories=[["H", "L", "M"]], handle_unknown="ignore"
                    ),
                    [features.TYPE_COL],
                ),
            ]
        )
        clf = LogisticRegression(
            C=1.0,
            solver="lbfgs",
            max_iter=1000,
            class_weight="balanced",
            random_state=SEED,
        )
    elif model_id == "random_forest_engineered":
        prep = ColumnTransformer(
            [
                ("numeric", "passthrough", numeric),
                (
                    "onehot",
                    OneHotEncoder(
                        categories=[["H", "L", "M"]], handle_unknown="ignore"
                    ),
                    [features.TYPE_COL],
                ),
            ]
        )
        clf = RandomForestClassifier(
            n_estimators=500,
            min_samples_leaf=2,
            max_features="sqrt",
            class_weight="balanced_subsample",
            random_state=SEED,
            n_jobs=1,
        )
    else:
        raise ValueError(f"unknown ML model: {model_id}")
    return Pipeline([("prep", prep), ("clf", clf)])


def feature_frame(df: pd.DataFrame, model_id: str) -> pd.DataFrame:
    """Allowlisted feature frame for one ML model (leakage-guarded)."""
    return features.build_feature_frame(df, engineered=model_id != "logreg_raw")


def select_primary(validation_pr_aucs: dict[str, float]) -> str:
    """Highest validation PR-AUC; within 0.005 prefer the simpler model."""
    best = max(validation_pr_aucs[m] for m in ML_MODELS)
    for model_id in SIMPLICITY_ORDER:
        if validation_pr_aucs[model_id] >= best - TIE_TOLERANCE:
            return model_id
    raise AssertionError("unreachable")  # pragma: no cover


def fit_platt(scores: Any, y_true: Any) -> LogisticRegression:
    """Platt scaling fitted on validation scores only."""
    vals = np.asarray(scores, dtype=float).reshape(-1, 1)
    platt = LogisticRegression(C=1.0, solver="lbfgs", max_iter=1000)
    platt.fit(vals, np.asarray(y_true, dtype=int))
    return platt


def apply_platt(platt: LogisticRegression, scores: Any) -> np.ndarray:
    """Calibrated probabilities (monotonic: ranking/PR-AUC unchanged)."""
    vals = np.asarray(scores, dtype=float).reshape(-1, 1)
    result: np.ndarray = platt.predict_proba(vals)[:, 1]
    return result


def _rule_alerts(df: pd.DataFrame, model_id: str) -> np.ndarray:
    flags = features.rule_flags(df)
    strict = (
        (flags["hdf_rule"] == 1) | (flags["pwf_rule"] == 1) | (flags["osf_rule"] == 1)
    )
    if model_id == "rules_plus_twf":
        strict = strict | (flags["twf_window"] == 1)
    result: np.ndarray = strict.to_numpy(dtype=int)
    return result


def _metrics_row(
    model_id: str,
    split: str,
    frame: pd.DataFrame,
    alerts: np.ndarray,
    scores: np.ndarray | None,
    threshold: float | None,
    is_primary: bool,
    brier_uncalibrated: float | None = None,
    bootstrap: tuple[float, float] | None = None,
) -> dict[str, Any]:
    y = frame["Machine failure"].to_numpy(dtype=int)
    counts = metrics.confusion_counts(y, alerts)
    rates = metrics.precision_recall_f1(counts)
    prec_lo, prec_hi = metrics.wilson_interval(
        counts["tp"], counts["tp"] + counts["fp"]
    )
    rec_lo, rec_hi = metrics.wilson_interval(counts["tp"], counts["tp"] + counts["fn"])
    n = len(frame)
    positives = int(y.sum())
    return {
        "model": model_id,
        "split": split,
        "n": n,
        "positives": positives,
        "prevalence": positives / n,
        "pr_auc": metrics.pr_auc(y, scores) if scores is not None else np.nan,
        "roc_auc": metrics.roc_auc(y, scores) if scores is not None else np.nan,
        "brier": metrics.brier_score(y, scores) if scores is not None else np.nan,
        "brier_uncalibrated": (
            brier_uncalibrated if brier_uncalibrated is not None else np.nan
        ),
        "threshold": threshold if threshold is not None else np.nan,
        **counts,
        "alerts": counts["tp"] + counts["fp"],
        "alert_rate": (counts["tp"] + counts["fp"]) / n,
        **rates,
        "precision_wilson_low": prec_lo,
        "precision_wilson_high": prec_hi,
        "recall_wilson_low": rec_lo,
        "recall_wilson_high": rec_hi,
        "pr_auc_bootstrap_low": bootstrap[0] if bootstrap else np.nan,
        "pr_auc_bootstrap_high": bootstrap[1] if bootstrap else np.nan,
        "is_primary": is_primary,
        "accuracy_reference": (counts["tp"] + counts["tn"]) / n,
    }


def _prediction_frame(
    frame: pd.DataFrame,
    scores: dict[str, np.ndarray],
    primary: str,
    calibrated: np.ndarray,
) -> pd.DataFrame:
    eng = features.add_engineered(frame)
    flags = features.rule_flags(frame)
    out = pd.DataFrame(
        {
            "UDI": frame["UDI"].to_numpy(),
            "Product ID": frame["Product ID"].to_numpy(),
            "Type": frame["Type"].to_numpy(),
        }
    )
    for col in features.PROCESS_COLUMNS:
        out[col] = frame[col].to_numpy()
    for col in features.ENGINEERED_COLUMNS:
        out[col] = eng[col].to_numpy()
    for col in ["hdf_rule", "pwf_rule", "osf_rule", "twf_window"]:
        out[col] = flags[col].to_numpy()
    for model_id in ML_MODELS:
        out[f"score_{model_id}"] = scores[model_id]
    out["primary_model"] = primary
    out["primary_risk_score_calibrated"] = calibrated
    out["actual_machine_failure_posthoc"] = frame["Machine failure"].to_numpy()
    for mode in features.MODE_COLUMNS:
        out[f"actual_{mode}_posthoc"] = frame[mode].to_numpy()
    out["actual_modes_posthoc"] = [
        "|".join(m for m in features.MODE_COLUMNS if int(row[m]) == 1)
        for _, row in frame.iterrows()
    ]
    return out.sort_values("UDI", kind="mergesort").reset_index(drop=True)


def run_modelling(df: pd.DataFrame) -> dict[str, Any]:
    """Run the full frozen design; return processed tables + metadata."""
    train, validation, test = make_splits(df)
    splits = {"train": train, "validation": validation, "test": test}
    split_summary = pd.DataFrame(
        [
            {
                "split": name,
                "n": len(part),
                "positives": int(part["Machine failure"].sum()),
                "prevalence": float(part["Machine failure"].mean()),
            }
            for name, part in splits.items()
        ]
    )

    pipelines: dict[str, Pipeline] = {}
    scores: dict[str, dict[str, np.ndarray]] = {name: {} for name in splits}
    cv_rows: list[dict[str, Any]] = []
    for model_id in ML_MODELS:
        pipe = build_pipeline(model_id)
        x_train = feature_frame(train, model_id)
        y_train = train["Machine failure"].to_numpy(dtype=int)
        fold_aucs: list[float] = []
        cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
        for fit_idx, hold_idx in cv.split(x_train, y_train):
            fold_pipe = clone(pipe)
            fold_pipe.fit(x_train.iloc[fit_idx], y_train[fit_idx])
            fold_scores = fold_pipe.predict_proba(x_train.iloc[hold_idx])[:, 1]
            fold_aucs.append(metrics.pr_auc(y_train[hold_idx], fold_scores))
        cv_rows.append(
            {
                "model": model_id,
                **{f"fold{i + 1}_pr_auc": fold_aucs[i] for i in range(5)},
                "mean_pr_auc": float(np.mean(fold_aucs)),
                "sd_pr_auc": float(np.std(fold_aucs, ddof=1)),
            }
        )
        pipe.fit(x_train, y_train)
        pipelines[model_id] = pipe
        for name, part in splits.items():
            scores[name][model_id] = pipe.predict_proba(feature_frame(part, model_id))[
                :, 1
            ]
    cv_summary = pd.DataFrame(cv_rows)

    validation_aucs = {
        m: metrics.pr_auc(
            validation["Machine failure"].to_numpy(), scores["validation"][m]
        )
        for m in ML_MODELS
    }
    primary = select_primary(validation_aucs)

    platt = fit_platt(
        scores["validation"][primary],
        validation["Machine failure"].to_numpy(dtype=int),
    )
    calibrated = {name: apply_platt(platt, scores[name][primary]) for name in splits}

    # Operating thresholds: validation only, labelled 10:1 cost assumption.
    thresholds: dict[str, float] = {}
    sweep = metrics.threshold_sweep(
        validation["Machine failure"].to_numpy(), calibrated["validation"]
    )
    thresholds[primary] = metrics.select_threshold(sweep, "cost_10_to_1")
    for model_id in ML_MODELS:
        if model_id == primary:
            continue
        model_sweep = metrics.threshold_sweep(
            validation["Machine failure"].to_numpy(), scores["validation"][model_id]
        )
        thresholds[model_id] = metrics.select_threshold(model_sweep, "cost_10_to_1")

    bootstrap = metrics.bootstrap_pr_auc_interval(
        test["Machine failure"].to_numpy(), calibrated["test"]
    )

    metric_rows: list[dict[str, Any]] = []
    for model_id in MODEL_ORDER:
        for split in ("validation", "test"):
            frame = splits[split]
            if model_id == "never_alert":
                alerts = np.zeros(len(frame), dtype=int)
                metric_rows.append(
                    _metrics_row(model_id, split, frame, alerts, None, None, False)
                )
            elif model_id in ("rules_strict", "rules_plus_twf"):
                alerts = _rule_alerts(frame, model_id)
                metric_rows.append(
                    _metrics_row(model_id, split, frame, alerts, None, None, False)
                )
            elif model_id == primary:
                alerts = (calibrated[split] >= thresholds[model_id]).astype(int)
                metric_rows.append(
                    _metrics_row(
                        model_id,
                        split,
                        frame,
                        alerts,
                        calibrated[split],
                        thresholds[model_id],
                        True,
                        brier_uncalibrated=metrics.brier_score(
                            frame["Machine failure"].to_numpy(),
                            scores[split][model_id],
                        ),
                        bootstrap=bootstrap if split == "test" else None,
                    )
                )
            else:
                alerts = (scores[split][model_id] >= thresholds[model_id]).astype(int)
                metric_rows.append(
                    _metrics_row(
                        model_id,
                        split,
                        frame,
                        alerts,
                        scores[split][model_id],
                        thresholds[model_id],
                        False,
                    )
                )
    model_metrics = pd.DataFrame(metric_rows)

    budget_rows: list[dict[str, Any]] = []
    for model_id in ML_MODELS:
        ranking = (
            calibrated["test"] if model_id == primary else scores["test"][model_id]
        )
        for pct in BUDGET_PCTS:
            row = metrics.alert_budget_row(
                test["Machine failure"].to_numpy(),
                ranking,
                test["UDI"].to_numpy(),
                pct,
            )
            budget_rows.append({"model": model_id, **row})
    alert_budget = pd.DataFrame(budget_rows)

    calib_frames = []
    for version, vals in (
        ("uncalibrated", scores["test"][primary]),
        ("calibrated", calibrated["test"]),
    ):
        bins = metrics.calibration_bins(test["Machine failure"].to_numpy(), vals)
        bins.insert(0, "score_version", version)
        calib_frames.append(bins)
    calibration_bins = pd.concat(calib_frames, ignore_index=True)

    per_mode_rows: list[dict[str, Any]] = []
    primary_test_alerts = (calibrated["test"] >= thresholds[primary]).astype(int)
    for model_id, alerts in (
        ("rules_strict", _rule_alerts(test, "rules_strict")),
        ("rules_plus_twf", _rule_alerts(test, "rules_plus_twf")),
        (primary, primary_test_alerts),
    ):
        for row in metrics.per_mode_recall(test, alerts, features.MODE_COLUMNS):
            per_mode_rows.append({"model": model_id, **row})
    per_mode = pd.DataFrame(per_mode_rows)

    # Permutation importance on validation, per transformed input column.
    pipe = pipelines[primary]
    x_val = feature_frame(validation, primary)
    transformed = pipe.named_steps["prep"].transform(x_val)
    names = [
        str(name).split("__", 1)[-1]
        for name in pipe.named_steps["prep"].get_feature_names_out()
    ]
    perm = permutation_importance(
        pipe.named_steps["clf"],
        transformed,
        validation["Machine failure"].to_numpy(dtype=int),
        scoring="average_precision",
        n_repeats=10,
        random_state=SEED,
        n_jobs=1,
    )
    permutation = (
        pd.DataFrame(
            {
                "feature": names,
                "importance_mean": perm.importances_mean,
                "importance_std": perm.importances_std,
            }
        )
        .sort_values(
            ["importance_mean", "feature"],
            ascending=[False, True],
            kind="mergesort",
        )
        .reset_index(drop=True)
    )

    validation_predictions = _prediction_frame(
        validation, scores["validation"], primary, calibrated["validation"]
    )
    test_predictions = _prediction_frame(
        test, scores["test"], primary, calibrated["test"]
    )

    order = metrics.ranked_order(calibrated["test"], test["UDI"].to_numpy())
    top = test.iloc[order[:50]].reset_index(drop=True)
    eng_top = features.add_engineered(top)
    flags_top = features.rule_flags(top)
    priority = pd.DataFrame(
        {
            "rank": np.arange(1, 51),
            "UDI": top["UDI"].to_numpy(),
            "Product ID": top["Product ID"].to_numpy(),
            "Type": top["Type"].to_numpy(),
        }
    )
    for col in features.PROCESS_COLUMNS:
        priority[col] = top[col].to_numpy()
    for col in features.ENGINEERED_COLUMNS:
        priority[col] = eng_top[col].to_numpy()
    priority["risk_score"] = calibrated["test"][order[:50]]
    priority["alert_at_chosen_threshold"] = (
        priority["risk_score"] >= thresholds[primary]
    )
    for col in ["hdf_rule", "pwf_rule", "osf_rule", "twf_window"]:
        priority[col] = flags_top[col].to_numpy()
    priority["actual_machine_failure_posthoc"] = top["Machine failure"].to_numpy()
    priority["actual_modes_posthoc"] = [
        "|".join(m for m in features.MODE_COLUMNS if int(row[m]) == 1)
        for _, row in top.iterrows()
    ]

    return {
        "split_summary": split_summary,
        "cv_summary": cv_summary,
        "model_metrics": model_metrics,
        "alert_budget": alert_budget,
        "threshold_sweep": sweep,
        "calibration_bins": calibration_bins,
        "per_mode_recall": per_mode,
        "permutation_importance": permutation,
        "validation_predictions": validation_predictions,
        "test_predictions": test_predictions,
        "priority_list": priority,
        "primary_model": primary,
        "validation_pr_aucs": validation_aucs,
        "thresholds": thresholds,
        "splits": splits,
    }
