"""Schema, feature sets, transforms and leakage guards (plan sections 2, 4.1).

The raw file is the Iranian Churn table (UCI 563): months 1-9 aggregate
features, a 3-month planning gap, and the churn label at end of month 12.
There is no customer-ID column; ``row_index`` is positional only and is
never a feature.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from numpy.typing import NDArray

FloatArray = NDArray[np.float64]
IntArray = NDArray[np.int64]

# Exact raw headers (note the double spaces in three of them) -> normalised.
RAW_TO_NORMALISED: dict[str, str] = {
    "Call  Failure": "call_failure",
    "Complains": "complains",
    "Subscription  Length": "subscription_length",
    "Charge  Amount": "charge_amount",
    "Seconds of Use": "seconds_of_use",
    "Frequency of use": "frequency_of_use",
    "Frequency of SMS": "frequency_of_sms",
    "Distinct Called Numbers": "distinct_called_numbers",
    "Age Group": "age_group",
    "Tariff Plan": "tariff_plan",
    "Status": "status",
    "Age": "age",
    "Customer Value": "customer_value",
    "Churn": "churn",
}

ALL_COLUMNS: list[str] = list(RAW_TO_NORMALISED.values())
LABEL = "churn"

# Locked primary feature set (plan section 4.1): 11 features. ``age`` is a
# deterministic recode of ``age_group`` and is dropped; ``customer_value``
# (undisclosed derived formula) is ablation-only.
PRIMARY_FEATURES: list[str] = [
    "call_failure",
    "complains",
    "subscription_length",
    "charge_amount",
    "seconds_of_use",
    "frequency_of_use",
    "frequency_of_sms",
    "distinct_called_numbers",
    "age_group",
    "tariff_plan",
    "status",
]

ABLATION_VARIANTS: dict[str, list[str]] = {
    "primary": list(PRIMARY_FEATURES),
    "without_status": [f for f in PRIMARY_FEATURES if f != "status"],
    "with_customer_value": [*PRIMARY_FEATURES, "customer_value"],
    "without_status_with_customer_value": [
        *[f for f in PRIMARY_FEATURES if f != "status"],
        "customer_value",
    ],
}

# Never features in any variant. ID / reason / save-offer fields do not
# exist in the file; they are listed so the deny-list test asserts absence.
DENIED_ALWAYS: frozenset[str] = frozenset(
    {
        "churn",
        "age",
        "row_index",
        "customer_id",
        "churn_reason",
        "save_offer",
        "retention_outcome",
    }
)

# Duplicate-group key: the 12 model-usable columns (11 primary +
# customer_value). ``age`` is excluded because it is a deterministic
# recode of ``age_group``, so this grouping equals the 13-feature one.
GROUP_KEY_COLUMNS: list[str] = [c for c in ALL_COLUMNS if c not in {LABEL, "age"}]

LOG1P_FEATURES: frozenset[str] = frozenset(
    {
        "call_failure",
        "seconds_of_use",
        "frequency_of_use",
        "frequency_of_sms",
        "distinct_called_numbers",
        "customer_value",
    }
)

USAGE_BLOCK: list[str] = [
    "seconds_of_use",
    "frequency_of_use",
    "frequency_of_sms",
    "distinct_called_numbers",
]

AGE_GROUP_TO_AGE: dict[int, int] = {1: 15, 2: 25, 3: 30, 4: 45, 5: 55}

FEATURE_ROLES: dict[str, str] = {
    **{f: "primary" for f in PRIMARY_FEATURES},
    "customer_value": "ablation_only",
    "age": "dropped_duplicate",
    "churn": "label",
}


def normalise_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Rename raw headers to snake_case; raise on unexpected headers."""
    unknown = [c for c in df.columns if c not in RAW_TO_NORMALISED]
    if unknown:
        raise ValueError(f"unexpected raw columns: {unknown}")
    return df.rename(columns=RAW_TO_NORMALISED)


def load_raw(path: str) -> pd.DataFrame:
    """Load the committed raw CSV, normalise headers, add ``row_index``."""
    df = normalise_columns(pd.read_csv(path))
    df.insert(0, "row_index", np.arange(len(df), dtype=np.int64))
    return df


def assert_schema(df: pd.DataFrame) -> None:
    """Assert column set, no missing values and locked value domains."""
    present = [c for c in df.columns if c != "row_index"]
    if present != ALL_COLUMNS:
        raise ValueError(f"normalised columns {present} != expected {ALL_COLUMNS}")
    if int(df[ALL_COLUMNS].isna().sum().sum()) != 0:
        raise ValueError("missing values present; plan asserts zero missing")
    for col, allowed in (
        ("complains", {0, 1}),
        ("tariff_plan", {1, 2}),
        ("status", {1, 2}),
        ("churn", {0, 1}),
    ):
        values = {int(v) for v in df[col].unique()}
        if not values <= allowed:
            raise ValueError(f"{col} values {values} outside {allowed}")
    expected_age = df["age_group"].map(AGE_GROUP_TO_AGE)
    if not bool((expected_age == df["age"]).all()):
        raise ValueError("age is not the deterministic recode of age_group")


def assert_real_data_facts(df: pd.DataFrame) -> None:
    """Assert the plan section 2.1 facts; mismatch means stop and report."""
    assert_schema(df)
    facts = {
        "rows": (len(df), 3150),
        "columns": (len(ALL_COLUMNS), 14),
        "positives": (int(df[LABEL].sum()), 495),
    }
    for name, (actual, expected) in facts.items():
        if actual != expected:
            raise ValueError(f"{name}: measured {actual}, plan expects {expected}")


def duplicate_stats(df: pd.DataFrame, columns: list[str]) -> tuple[int, int, int]:
    """Return (rows beyond first, duplicate groups, conflicting groups)."""
    grouped = df.groupby(columns, sort=False)[LABEL]
    sizes = grouped.size()
    dup_sizes = sizes[sizes > 1]
    label_counts = grouped.nunique()
    conflicting = int((label_counts[sizes > 1] > 1).sum())
    return int((dup_sizes - 1).sum()), len(dup_sizes), conflicting


def group_keys(df: pd.DataFrame) -> list[tuple[float, ...]]:
    """Exact duplicate-group key per row (12 model-usable columns)."""
    values = df[GROUP_KEY_COLUMNS].to_numpy(dtype=np.float64)
    return [tuple(row) for row in values]


def assert_no_denied_features(features: list[str], variant: str) -> None:
    """Leakage guard: no denied column in a variant's feature list."""
    denied = DENIED_ALWAYS & set(features)
    if variant == "primary" and "customer_value" in features:
        denied = denied | {"customer_value"}
    if denied:
        raise ValueError(f"variant {variant} contains denied features {denied}")


def assert_split_disjoint(
    train_idx: IntArray, test_idx: IntArray, keys: list[tuple[float, ...]]
) -> None:
    """Assert no duplicate-group key appears on both sides of a split."""
    train_keys = {keys[int(i)] for i in train_idx}
    test_keys = {keys[int(i)] for i in test_idx}
    overlap = train_keys & test_keys
    if overlap:
        raise ValueError(f"{len(overlap)} duplicate groups straddle the split")


def transform_name(feature: str) -> str:
    """Human-readable locked transform for one feature."""
    if feature in LOG1P_FEATURES:
        return "log1p"
    if feature == "tariff_plan":
        return "binary: pay-as-you-go=0, contractual=1"
    if feature == "status":
        return "binary: active=0, non-active=1"
    if feature == "complains":
        return "binary as-is"
    return "ordinal numeric as-is"


def transform(df: pd.DataFrame, feature_list: list[str]) -> FloatArray:
    """Locked feature matrix: binary recodes + log1p on skewed counts.

    Identical input for logistic regression and gradient boosting, so the
    model comparison is about the learner, not the preprocessing.
    """
    columns: list[FloatArray] = []
    for feature in feature_list:
        values = df[feature].to_numpy(dtype=np.float64).copy()
        if feature in ("tariff_plan", "status"):
            values = values - 1.0
        elif feature in LOG1P_FEATURES:
            values = np.log1p(values)
        columns.append(values)
    return np.column_stack(columns).astype(np.float64)


def rule_tier(df: pd.DataFrame) -> IntArray:
    """Rule-baseline tier: 2 complains, else 1 non-active, else 0."""
    tier = np.zeros(len(df), dtype=np.int64)
    tier[df["status"].to_numpy() == 2] = 1
    tier[df["complains"].to_numpy() == 1] = 2
    return tier


def retention_segment(df: pd.DataFrame) -> list[str]:
    """Mutually exclusive priority waterfall segment per customer (4.8)."""
    segments: list[str] = []
    for row in df.itertuples(index=False):
        record = row._asdict()
        if int(record["complains"]) == 1:
            segments.append("1_complainers")
        elif int(record["status"]) == 2 and int(record["tariff_plan"]) == 1:
            segments.append("2_non_active_pay_as_you_go")
        elif int(record["status"]) == 2 and int(record["tariff_plan"]) == 2:
            segments.append("3_non_active_contractual")
        elif (
            int(record["status"]) == 1
            and int(record["tariff_plan"]) == 1
            and int(record["charge_amount"]) == 0
        ):
            segments.append("4_active_pay_as_you_go_charge_0")
        else:
            segments.append("5_active_other")
    return segments
