"""Split, baselines, candidates, selection, ablations, anomaly flags.

Design (plan §4.3-4.5): stratified 60/20/20 train/validation/test,
seed 42. Model selection is 5-fold CV macro-F1 on train only, all-27
features; validation is a sanity check plus the descriptive
confidence/abstention view; test is touched once after locking (all
candidates' test scores are reported, pre-registered, never selected
on). Multiclass argmax throughout — no threshold is tuned. Class
weights only, no resampling. Anomaly flagging is descriptive: no
ground truth exists, so no anomaly precision/recall is ever computed.
"""

from __future__ import annotations

import platform
from typing import Any

import numpy as np
import pandas as pd
import scipy
import sklearn
from sklearn.compose import ColumnTransformer
from sklearn.covariance import LedoitWolf
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import (
    HistGradientBoostingClassifier,
    IsolationForest,
    RandomForestClassifier,
)
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import RobustScaler, StandardScaler

from src.features import (
    FEATURE_GROUPS,
    FEATURE_SETS,
    INDICATORS,
    RAW_FEATURES,
    assert_no_leakage,
)
from src.metrics import (
    accuracy,
    balanced_accuracy,
    bootstrap_macro_f1_ci,
    confusion_long,
    macro_f1,
    macro_pr_auc,
    multiclass_log_loss,
    per_class_table,
)

SEED = 42
CLASSES: list[str] = list(INDICATORS)  # file order, used for proba columns
CANDIDATES: list[str] = [
    "logistic_regression",
    "random_forest",
    "hist_gradient_boosting",
]
BASELINES: list[str] = ["majority_dummy", "stratified_dummy"]


def stratified_split(
    df: pd.DataFrame, labels: pd.Series
) -> dict[str, tuple[pd.DataFrame, np.ndarray]]:
    """Two-stage stratified 60/20/20 split (80/20 holdout, then 75/25)."""
    rest, test = train_test_split(
        df, test_size=0.20, random_state=SEED, stratify=labels
    )
    train, val = train_test_split(
        rest, test_size=0.25, random_state=SEED, stratify=labels.loc[rest.index]
    )
    out: dict[str, tuple[pd.DataFrame, np.ndarray]] = {}
    for name, part in [("train", train), ("validation", val), ("test", test)]:
        ordered = part.sort_index()
        out[name] = (ordered, labels.loc[ordered.index].to_numpy())
    return out


def make_candidate(name: str, columns: list[str]) -> Any:
    """Fresh candidate estimator for one feature set (seed 42, n_jobs=1)."""
    assert_no_leakage(columns)
    if name == "logistic_regression":
        steps: list[tuple[str, Any]] = []
        if "TypeOfSteel_A400" in columns:
            # A300 + A400 = 1 exactly; drop one inside the linear pipeline.
            steps.append(
                (
                    "drop_a400",
                    ColumnTransformer(
                        [("drop", "drop", ["TypeOfSteel_A400"])],
                        remainder="passthrough",
                    ),
                )
            )
        steps.append(("scale", StandardScaler()))
        steps.append(
            (
                "clf",
                LogisticRegression(
                    C=1.0,
                    class_weight="balanced",
                    max_iter=1000,
                    random_state=SEED,
                ),
            )
        )
        return Pipeline(steps)
    if name == "random_forest":
        return RandomForestClassifier(
            n_estimators=300,
            class_weight="balanced_subsample",
            random_state=SEED,
            n_jobs=1,
        )
    if name == "hist_gradient_boosting":
        return HistGradientBoostingClassifier(
            max_iter=300,
            learning_rate=0.05,
            class_weight="balanced",
            random_state=SEED,
        )
    raise ValueError(f"unknown candidate: {name}")


def make_baseline(name: str) -> Any:
    """Dummy baselines, always reported before any ML candidate."""
    if name == "majority_dummy":
        return DummyClassifier(strategy="most_frequent")
    if name == "stratified_dummy":
        return DummyClassifier(strategy="stratified", random_state=SEED)
    raise ValueError(f"unknown baseline: {name}")


def aligned_proba(estimator: Any, x: pd.DataFrame) -> np.ndarray:
    """Predict probabilities reordered to the canonical class order."""
    proba = np.asarray(estimator.predict_proba(x), dtype=float)
    order = [list(estimator.classes_).index(c) for c in CLASSES]
    return proba[:, order]


def score_row(
    model: str,
    split: str,
    y_true: np.ndarray,
    y_pred: np.ndarray,
    proba: np.ndarray,
) -> dict[str, Any]:
    """One model_metrics row (CI columns filled later for the winner)."""
    return {
        "model": model,
        "split": split,
        "macro_f1": macro_f1(y_true, y_pred),
        "balanced_accuracy": balanced_accuracy(y_true, y_pred),
        "accuracy": accuracy(y_true, y_pred),
        "macro_pr_auc": macro_pr_auc(y_true, proba, CLASSES),
        "log_loss": multiclass_log_loss(y_true, proba, CLASSES),
        "macro_f1_ci_low": np.nan,
        "macro_f1_ci_high": np.nan,
        "is_winner": 0,
    }


def select_winner(cv: pd.DataFrame) -> str:
    """Winner = best CV macro-F1 on train only, all-27 feature set."""
    primary = cv[cv["feature_set"] == "all_27"].sort_values(
        ["cv_macro_f1_mean", "model"], ascending=[False, True]
    )
    return str(primary.iloc[0]["model"])


def anomaly_scores(
    train: pd.DataFrame, frame: pd.DataFrame
) -> tuple[np.ndarray, np.ndarray, float, float]:
    """IsolationForest + Mahalanobis scores with train 95th-pct thresholds.

    IsolationForest: robust-scaled all-27. Mahalanobis: Ledoit-Wolf
    covariance on robust-scaled raw-14 (scaling first keeps the huge
    Y-coordinate scale from dominating the covariance). Both fitted on
    train only; higher score = more atypical.
    """
    cols27 = FEATURE_SETS["all_27"]
    scaler = RobustScaler().fit(train[cols27])
    train_scaled = scaler.transform(train[cols27])
    frame_scaled = scaler.transform(frame[cols27])
    forest = IsolationForest(n_estimators=300, random_state=SEED, n_jobs=1)
    forest.fit(train_scaled)
    if_train = -forest.score_samples(train_scaled)
    if_frame = -forest.score_samples(frame_scaled)
    if_threshold = float(np.percentile(if_train, 95))

    raw_scaler = RobustScaler().fit(train[RAW_FEATURES])
    raw_train = raw_scaler.transform(train[RAW_FEATURES])
    raw_frame = raw_scaler.transform(frame[RAW_FEATURES])
    covariance = LedoitWolf().fit(raw_train)

    def distances(scaled: np.ndarray) -> np.ndarray:
        centred = scaled - covariance.location_
        quad = np.einsum("ij,jk,ik->i", centred, covariance.precision_, centred)
        return np.asarray(np.sqrt(np.maximum(quad, 0.0)), dtype=float)

    maha_threshold = float(np.percentile(distances(raw_train), 95))
    return if_frame, distances(raw_frame), if_threshold, maha_threshold


def predictions_frame(
    frame: pd.DataFrame, y_true: np.ndarray, proba: np.ndarray
) -> pd.DataFrame:
    """row_id / true / predicted / per-class probabilities."""
    predicted = np.array(CLASSES)[np.argmax(proba, axis=1)]
    out = pd.DataFrame(
        {
            "row_id": frame.index.to_numpy(dtype=int),
            "true_label": y_true,
            "predicted_label": predicted,
        }
    )
    for j, cls in enumerate(CLASSES):
        out[f"prob_{cls}"] = proba[:, j]
    return out.sort_values("row_id").reset_index(drop=True)


def evaluate_all(df: pd.DataFrame, labels: pd.Series) -> dict[str, pd.DataFrame]:
    """Run the full locked design; return the model-side tables."""
    splits = stratified_split(df, labels)
    x_train, y_train = splits["train"]
    x_val, y_val = splits["validation"]
    x_test, y_test = splits["test"]

    split_rows: list[dict[str, Any]] = []
    for split_name, (_, y_part) in splits.items():
        for cls in CLASSES:
            n_cls = int((y_part == cls).sum())
            split_rows.append(
                {
                    "fault_type": cls,
                    "split": split_name,
                    "n": n_cls,
                    "share_of_class_pct": 100.0 * n_cls / int((labels == cls).sum()),
                    "share_of_split_pct": 100.0 * n_cls / len(y_part),
                }
            )
    split_summary = pd.DataFrame(split_rows)

    # CV on train only, every candidate x feature set, + validation check.
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
    cv_rows: list[dict[str, Any]] = []
    fitted: dict[tuple[str, str], Any] = {}
    for set_name, columns in FEATURE_SETS.items():
        assert_no_leakage(columns)
        for name in CANDIDATES:
            estimator = make_candidate(name, columns)
            scores = cross_val_score(
                estimator,
                x_train[columns],
                y_train,
                cv=cv,
                scoring="f1_macro",
                n_jobs=1,
            )
            estimator.fit(x_train[columns], y_train)
            fitted[(name, set_name)] = estimator
            val_pred = estimator.predict(x_val[columns])
            cv_rows.append(
                {
                    "model": name,
                    "feature_set": set_name,
                    "n_features": len(columns),
                    "cv_macro_f1_mean": float(scores.mean()),
                    "cv_macro_f1_sd": float(scores.std(ddof=1)),
                    "validation_macro_f1": macro_f1(y_val, np.asarray(val_pred)),
                }
            )
    cv_summary = pd.DataFrame(cv_rows)
    winner = select_winner(cv_summary)
    winner_est = fitted[(winner, "all_27")]
    cols27 = FEATURE_SETS["all_27"]

    # Baselines + candidates on validation and test (test reported for
    # all, pre-registered in the plan; never used for selection).
    metric_rows: list[dict[str, Any]] = []
    for name in BASELINES:
        dummy = make_baseline(name).fit(x_train[cols27], y_train)
        for split_name, x_part, y_part in [
            ("validation", x_val, y_val),
            ("test", x_test, y_test),
        ]:
            proba = aligned_proba(dummy, x_part[cols27])
            pred = np.array(CLASSES)[np.argmax(proba, axis=1)]
            if name == "stratified_dummy":
                pred = np.asarray(dummy.predict(x_part[cols27]))
            metric_rows.append(score_row(name, split_name, y_part, pred, proba))
    for name in CANDIDATES:
        estimator = fitted[(name, "all_27")]
        for split_name, x_part, y_part in [
            ("validation", x_val, y_val),
            ("test", x_test, y_test),
        ]:
            proba = aligned_proba(estimator, x_part[cols27])
            pred = np.asarray(estimator.predict(x_part[cols27]))
            metric_rows.append(score_row(name, split_name, y_part, pred, proba))
    model_metrics = pd.DataFrame(metric_rows)

    test_proba = aligned_proba(winner_est, x_test[cols27])
    test_pred = np.asarray(winner_est.predict(x_test[cols27]))
    val_proba = aligned_proba(winner_est, x_val[cols27])
    ci_low, ci_high = bootstrap_macro_f1_ci(y_test, test_pred)
    winner_mask = (model_metrics["model"] == winner) & (
        model_metrics["split"] == "test"
    )
    model_metrics.loc[winner_mask, "macro_f1_ci_low"] = ci_low
    model_metrics.loc[winner_mask, "macro_f1_ci_high"] = ci_high
    model_metrics.loc[model_metrics["model"] == winner, "is_winner"] = 1

    # Ablation: winning family across feature sets, deltas vs all-27.
    ablation_rows: list[dict[str, Any]] = []
    reference_test = macro_f1(y_test, test_pred)
    for set_name, columns in FEATURE_SETS.items():
        row = cv_summary[
            (cv_summary["model"] == winner) & (cv_summary["feature_set"] == set_name)
        ].iloc[0]
        est = fitted[(winner, set_name)]
        test_f1 = macro_f1(y_test, np.asarray(est.predict(x_test[columns])))
        ablation_rows.append(
            {
                "model": winner,
                "feature_set": set_name,
                "n_features": len(columns),
                "cv_macro_f1_mean": float(row["cv_macro_f1_mean"]),
                "cv_macro_f1_sd": float(row["cv_macro_f1_sd"]),
                "validation_macro_f1": float(row["validation_macro_f1"]),
                "test_macro_f1": test_f1,
                "test_macro_f1_delta_vs_all_27": test_f1 - reference_test,
            }
        )
    ablation_summary = pd.DataFrame(ablation_rows)

    per_class = per_class_table(y_test, test_pred, test_proba, CLASSES)
    confusion = confusion_long(y_test, test_pred, CLASSES)

    # Permutation importance on validation: individual + grouped.
    base_f1 = macro_f1(y_val, np.asarray(winner_est.predict(x_val[cols27])))
    individual = permutation_importance(
        winner_est,
        x_val[cols27],
        y_val,
        n_repeats=10,
        random_state=SEED,
        scoring="f1_macro",
        n_jobs=1,
    )
    perm_rows: list[dict[str, Any]] = [
        {
            "scope": "individual",
            "name": column,
            "group": next(g for g, m in FEATURE_GROUPS.items() if column in m),
            "macro_f1_drop_mean": float(individual.importances_mean[i]),
            "macro_f1_drop_sd": float(individual.importances_std[i]),
        }
        for i, column in enumerate(cols27)
    ]
    rng = np.random.default_rng(SEED)
    for group, members in FEATURE_GROUPS.items():
        drops: list[float] = []
        for _ in range(10):
            shuffled = x_val[cols27].copy()
            shuffled[members] = shuffled[members].to_numpy()[
                rng.permutation(len(shuffled))
            ]
            drops.append(
                base_f1 - macro_f1(y_val, np.asarray(winner_est.predict(shuffled)))
            )
        perm_rows.append(
            {
                "scope": "grouped",
                "name": group,
                "group": group,
                "macro_f1_drop_mean": float(np.mean(drops)),
                "macro_f1_drop_sd": float(np.std(drops, ddof=1)),
            }
        )
    permutation = (
        pd.DataFrame(perm_rows)
        .sort_values(["scope", "macro_f1_drop_mean"], ascending=[True, False])
        .reset_index(drop=True)
    )

    if_scores, maha, if_thr, maha_thr = anomaly_scores(x_train, x_test)
    anomaly = (
        pd.DataFrame(
            {
                "row_id": x_test.index.to_numpy(dtype=int),
                "true_label": y_test,
                "predicted_label": test_pred,
                "max_probability": test_proba.max(axis=1),
                "isolation_forest_score": if_scores,
                "isolation_forest_flag": (if_scores >= if_thr).astype(int),
                "mahalanobis_distance": maha,
                "mahalanobis_flag": (maha >= maha_thr).astype(int),
                "correct": (test_pred == y_test).astype(int),
            }
        )
        .sort_values("row_id")
        .reset_index(drop=True)
    )

    meta_rows: list[tuple[str, str]] = [
        ("winner", winner),
        ("feature_set", "all_27 (27 features; indicators never features)"),
        ("selection", "5-fold stratified CV macro-F1 on train only"),
        ("primary_metric", "test macro-F1 (multiclass argmax, no threshold)"),
        ("seed", str(SEED)),
        ("train_n", str(len(x_train))),
        ("validation_n", str(len(x_val))),
        ("test_n", str(len(x_test))),
        ("isolation_forest_threshold_train_p95", f"{if_thr:.6f}"),
        ("mahalanobis_threshold_train_p95", f"{maha_thr:.6f}"),
        ("python_version", platform.python_version()),
        ("scikit_learn_version", sklearn.__version__),
        ("scipy_version", scipy.__version__),
        ("pandas_version", pd.__version__),
        ("numpy_version", np.__version__),
    ]
    model_meta = pd.DataFrame(meta_rows, columns=["key", "value"])

    return {
        "split_summary": split_summary,
        "cv_summary": cv_summary,
        "ablation_summary": ablation_summary,
        "model_metrics": model_metrics,
        "per_class_metrics": per_class,
        "confusion_matrix": confusion,
        "permutation_importance": permutation,
        "anomaly_flags": anomaly,
        "validation_predictions": predictions_frame(x_val, y_val, val_proba),
        "test_predictions": predictions_frame(x_test, y_test, test_proba),
        "model_meta": model_meta,
    }
