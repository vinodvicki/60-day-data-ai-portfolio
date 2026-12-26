"""Engineered quantities, documented rule flags and the leakage guard.

Pure functions, no I/O. The three engineered quantities are exactly what
the AI4I 2020 simulator thresholded for its deterministic failure modes,
so models using them are labelled rule recovery wherever reported.
Thresholds come from the published documentation, fixed a priori and
never tuned on any split (plan section 2/4).
"""

from __future__ import annotations

import math
from collections.abc import Iterable

import pandas as pd

AIR_TEMP = "Air temperature [K]"
PROCESS_TEMP = "Process temperature [K]"
SPEED = "Rotational speed [rpm]"
TORQUE = "Torque [Nm]"
TOOL_WEAR = "Tool wear [min]"
TYPE_COL = "Type"
TARGET = "Machine failure"
MODE_COLUMNS = ["TWF", "HDF", "PWF", "OSF", "RNF"]
PROCESS_COLUMNS = [AIR_TEMP, PROCESS_TEMP, SPEED, TORQUE, TOOL_WEAR]
ENGINEERED_COLUMNS = ["temp_diff_K", "power_W", "overstrain_ratio"]
RAW_FEATURE_COLUMNS = [TYPE_COL, *PROCESS_COLUMNS]
ENGINEERED_FEATURE_COLUMNS = [*RAW_FEATURE_COLUMNS, *ENGINEERED_COLUMNS]
FORBIDDEN_FEATURE_COLUMNS = ["UDI", "Product ID", TARGET, *MODE_COLUMNS]

# Documented generating-rule thresholds (brief section 3, verbatim).
HDF_MAX_TEMP_DIFF_K = 8.6
HDF_MAX_SPEED_RPM = 1380.0
PWF_MIN_POWER_W = 3500.0
PWF_MAX_POWER_W = 9000.0
OVERSTRAIN_THRESHOLDS = {"L": 11000.0, "M": 12000.0, "H": 13000.0}
TWF_WINDOW_MIN_WEAR = 200.0


def overstrain_threshold(product_type: str) -> float:
    """Documented overstrain threshold (min*Nm) for one product type."""
    try:
        return OVERSTRAIN_THRESHOLDS[product_type]
    except KeyError as exc:
        raise ValueError(f"unknown Type: {product_type!r}") from exc


def add_engineered(df: pd.DataFrame) -> pd.DataFrame:
    """Return a copy with the three disclosed rule-recovery quantities."""
    out = df.copy()
    out["temp_diff_K"] = out[PROCESS_TEMP] - out[AIR_TEMP]
    out["power_W"] = out[TORQUE] * out[SPEED] * (2.0 * math.pi / 60.0)
    thresholds = out[TYPE_COL].map(OVERSTRAIN_THRESHOLDS)
    if thresholds.isna().any():
        raise ValueError("unknown Type value in frame")
    out["overstrain_ratio"] = (out[TOOL_WEAR] * out[TORQUE]) / thresholds
    return out


def rule_flags(df: pd.DataFrame) -> pd.DataFrame:
    """Documented-rule flags computed from inputs only (int 0/1 columns).

    HDF: temp diff < 8.6 K and speed < 1,380 rpm. PWF: power < 3,500 W
    or > 9,000 W. OSF: overstrain ratio > 1 (wear*torque above the
    per-type threshold). TWF window: tool wear >= 200 min (the random
    replace-or-fail window; only the window is observable signal).
    """
    eng = add_engineered(df) if "power_W" not in df.columns else df
    flags = pd.DataFrame(index=df.index)
    flags["hdf_rule"] = (
        (eng["temp_diff_K"] < HDF_MAX_TEMP_DIFF_K) & (eng[SPEED] < HDF_MAX_SPEED_RPM)
    ).astype(int)
    flags["pwf_rule"] = (
        (eng["power_W"] < PWF_MIN_POWER_W) | (eng["power_W"] > PWF_MAX_POWER_W)
    ).astype(int)
    flags["osf_rule"] = (eng["overstrain_ratio"] > 1.0).astype(int)
    flags["twf_window"] = (eng[TOOL_WEAR] >= TWF_WINDOW_MIN_WEAR).astype(int)
    return flags


def assert_no_leakage(columns: Iterable[str]) -> None:
    """Raise if any identifier, target or mode column is a feature."""
    present = [c for c in columns if c in FORBIDDEN_FEATURE_COLUMNS]
    if present:
        raise ValueError(f"leakage columns in feature matrix: {present}")


def build_feature_frame(df: pd.DataFrame, engineered: bool) -> pd.DataFrame:
    """Feature frame for the raw or engineered variant (allowlist only)."""
    columns = ENGINEERED_FEATURE_COLUMNS if engineered else RAW_FEATURE_COLUMNS
    assert_no_leakage(columns)
    source = add_engineered(df) if engineered else df
    return source[columns].copy()
