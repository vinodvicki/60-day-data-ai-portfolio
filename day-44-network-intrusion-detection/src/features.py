"""Label mapping, leakage deny-list, cleaning, splits and models.

Day 44 protocol (plan.md §3): drop identifiers/ports, drop
conflicting-label feature vectors, exact-dedup, stratified-by-category
60/20/20 split (seed 44), preprocessing fit on train only inside
sklearn pipelines.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

LABEL_COLUMN = "Attack_type"
NORMAL_LABELS = ("Thing_Speak", "MQTT_Publish", "Wipro_bulb")
ATTACK_LABELS = (
    "DOS_SYN_Hping",
    "ARP_poisioning",
    "NMAP_UDP_SCAN",
    "NMAP_XMAS_TREE_SCAN",
    "NMAP_OS_DETECTION",
    "NMAP_TCP_scan",
    "DDOS_Slowloris",
    "Metasploit_Brute_Force_SSH",
    "NMAP_FIN_SCAN",
)
# Identifiers / session fingerprints: never features.
DENY_COLUMNS = ("id", "id.orig_p", "id.resp_p")
CATEGORICAL_COLUMNS = ("proto", "service")
WINDOW_COLUMNS = (
    "fwd_init_window_size",
    "bwd_init_window_size",
    "fwd_last_window_size",
)
SIMPLE_FEATURES = (
    "flow_duration",
    "fwd_pkts_tot",
    "bwd_pkts_tot",
    "flow_pkts_per_sec",
    "flow_SYN_flag_count",
    "payload_bytes_per_second",
)
SEED = 44


def binary_label(frame: pd.DataFrame) -> np.ndarray:
    """1 = attack, 0 = normal device traffic."""
    return np.asarray(
        (~frame[LABEL_COLUMN].isin(NORMAL_LABELS)).astype(int).to_numpy(),
        dtype=int,
    )


def feature_columns(frame: pd.DataFrame, exclude: tuple[str, ...] = ()) -> list[str]:
    """Allow-list: every column except label, deny-list and exclusions."""
    skip = {
        LABEL_COLUMN,
        "source_row",
        "split",
        "label",
        "multiplicity",
        *DENY_COLUMNS,
        *exclude,
    }
    return [c for c in frame.columns if c not in skip]


def clean_frame(frame: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int]]:
    """Drop deny columns, conflicting-label groups, exact duplicates.

    ``source_row`` (position in the committed extract) is attached
    before cleaning so every later table can join back to the extract.
    """
    work = frame.drop(columns=[c for c in DENY_COLUMNS if c in frame]).copy()
    work.insert(0, "source_row", np.arange(len(work)))
    features = feature_columns(work)
    stats: dict[str, int] = {"rows_in": len(work)}
    label_counts = work.groupby(features, dropna=False)[LABEL_COLUMN].nunique()
    conflict_keys = label_counts[label_counts > 1].index
    stats["conflicting_groups"] = len(conflict_keys)
    if len(conflict_keys):
        key_frame = pd.DataFrame(list(conflict_keys), columns=features).assign(
            _conflict=1
        )
        merged = work.merge(key_frame, on=features, how="left")
        stats["conflicting_rows_dropped"] = int(merged["_conflict"].notna().sum())
        work = merged[merged["_conflict"].isna()].drop(columns=["_conflict"])
    else:
        stats["conflicting_rows_dropped"] = 0
    before = len(work)
    work["multiplicity"] = work.groupby([*features, LABEL_COLUMN], dropna=False)[
        LABEL_COLUMN
    ].transform("size")
    work = work.drop_duplicates(subset=[*features, LABEL_COLUMN], keep="first")
    stats["exact_duplicates_dropped"] = int(before - len(work))
    stats["rows_represented"] = int(work["multiplicity"].sum())
    stats["rows_kept"] = len(work)
    # Deterministic order: merge/groupby row order can vary with hash
    # seed, which would change split membership run-to-run.
    work = work.sort_values("source_row")
    return work.reset_index(drop=True), stats


def assign_splits(frame: pd.DataFrame, seed: int = SEED) -> pd.DataFrame:
    """Stratified-by-Attack_type 60/20/20 split, deterministic per seed."""
    rng = np.random.default_rng(seed)
    split = np.empty(len(frame), dtype=object)
    for label in sorted(frame[LABEL_COLUMN].unique()):
        idx = np.flatnonzero(frame[LABEL_COLUMN].to_numpy() == label)
        order = rng.permutation(idx)
        n = len(order)
        n_train = min(max(round(0.6 * n), 1), n - 2) if n >= 3 else n
        n_val = min(max(round(0.2 * n), 1), n - n_train - 1) if n >= 3 else 0
        split[order[:n_train]] = "train"
        split[order[n_train : n_train + n_val]] = "validation"
        split[order[n_train + n_val :]] = "test"
    out = frame.copy()
    out["split"] = split
    out["label"] = binary_label(out)
    return out


def build_preprocessor(
    numeric: list[str], categorical: list[str], scale: bool
) -> ColumnTransformer:
    """Median-impute numeric (+ optional scaling); one-hot categorical."""
    numeric_steps: list[tuple[str, object]] = [("impute", SimpleImputer())]
    if scale:
        numeric_steps.append(("scale", StandardScaler()))
    transformers: list[tuple[str, object, list[str]]] = [
        ("num", Pipeline(numeric_steps), numeric)
    ]
    if categorical:
        transformers.append(
            (
                "cat",
                OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                categorical,
            )
        )
    return ColumnTransformer(transformers)


def make_model(name: str, numeric: list[str], categorical: list[str]) -> Pipeline:
    """One of the pre-registered model pipelines (plan.md §3.5)."""
    if name == "simple_logreg":
        cols = [c for c in SIMPLE_FEATURES if c in numeric]
        return Pipeline(
            [
                ("prep", build_preprocessor(cols, [], scale=True)),
                ("clf", LogisticRegression(max_iter=1000, random_state=SEED)),
            ]
        )
    if name == "logreg":
        return Pipeline(
            [
                ("prep", build_preprocessor(numeric, categorical, scale=True)),
                (
                    "clf",
                    LogisticRegression(
                        max_iter=1000,
                        class_weight="balanced",
                        random_state=SEED,
                    ),
                ),
            ]
        )
    if name == "histgb":
        return Pipeline(
            [
                ("prep", build_preprocessor(numeric, categorical, scale=False)),
                (
                    "clf",
                    HistGradientBoostingClassifier(
                        max_iter=300,
                        learning_rate=0.06,
                        max_leaf_nodes=31,
                        random_state=SEED,
                    ),
                ),
            ]
        )
    if name == "random_forest":
        return Pipeline(
            [
                ("prep", build_preprocessor(numeric, categorical, scale=False)),
                (
                    "clf",
                    RandomForestClassifier(
                        n_estimators=300,
                        min_samples_leaf=2,
                        n_jobs=-1,
                        random_state=SEED,
                    ),
                ),
            ]
        )
    raise ValueError(f"unknown model: {name}")


MODEL_NAMES = ("simple_logreg", "logreg", "histgb", "random_forest")
