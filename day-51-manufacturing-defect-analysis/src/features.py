"""Column constants, label construction and leakage guards.

Single source of truth for the 34-column schema of UCI Steel Plates
Faults (198): 27 inspection/process features followed by 7 binary fault
indicators. The indicators *are* the label, so they must never enter a
feature matrix; :func:`assert_no_leakage` enforces that for every
feature set used anywhere in the project.
"""

from __future__ import annotations

import pandas as pd

FEATURES: list[str] = [
    "X_Minimum",
    "X_Maximum",
    "Y_Minimum",
    "Y_Maximum",
    "Pixels_Areas",
    "X_Perimeter",
    "Y_Perimeter",
    "Sum_of_Luminosity",
    "Minimum_of_Luminosity",
    "Maximum_of_Luminosity",
    "Length_of_Conveyer",  # [sic] raw UCI spelling, preserved
    "TypeOfSteel_A300",
    "TypeOfSteel_A400",
    "Steel_Plate_Thickness",
    "Edges_Index",
    "Empty_Index",
    "Square_Index",
    "Outside_X_Index",
    "Edges_X_Index",
    "Edges_Y_Index",
    "Outside_Global_Index",
    "LogOfAreas",
    "Log_X_Index",
    "Log_Y_Index",
    "Orientation_Index",
    "Luminosity_Index",
    "SigmoidOfAreas",
]

INDICATORS: list[str] = [
    "Pastry",
    "Z_Scratch",
    "K_Scatch",  # [sic] raw UCI spelling, preserved
    "Stains",
    "Dirtiness",
    "Bumps",
    "Other_Faults",
]

ALL_COLUMNS: list[str] = FEATURES + INDICATORS
LABEL = "fault_type"

# First 14 columns are direct measurements / process context; the last 13
# are derived index/log/sigmoid transforms with undocumented formulas.
RAW_FEATURES: list[str] = FEATURES[:14]
DERIVED_FEATURES: list[str] = FEATURES[14:]
POSITION_FEATURES: list[str] = [
    "X_Minimum",
    "X_Maximum",
    "Y_Minimum",
    "Y_Maximum",
]
# Three upstream process variables, four columns (steel type is a
# complementary A300/A400 one-hot pair).
PROCESS_FEATURES: list[str] = [
    "Length_of_Conveyer",
    "TypeOfSteel_A300",
    "TypeOfSteel_A400",
    "Steel_Plate_Thickness",
]
GEOMETRY_FEATURES: list[str] = [
    "X_Minimum",
    "X_Maximum",
    "Y_Minimum",
    "Y_Maximum",
    "Pixels_Areas",
    "X_Perimeter",
    "Y_Perimeter",
]
LUMINOSITY_FEATURES: list[str] = [
    "Sum_of_Luminosity",
    "Minimum_of_Luminosity",
    "Maximum_of_Luminosity",
]

FEATURE_GROUPS: dict[str, list[str]] = {
    "geometry_position": GEOMETRY_FEATURES,
    "luminosity": LUMINOSITY_FEATURES,
    "process_context": PROCESS_FEATURES,
    "derived_indexes": DERIVED_FEATURES,
}

FEATURE_SETS: dict[str, list[str]] = {
    "all_27": list(FEATURES),
    "raw_14": list(RAW_FEATURES),
    "no_position_23": [c for c in FEATURES if c not in POSITION_FEATURES],
}


def feature_group(column: str) -> str:
    """Return the interpretation group a feature belongs to."""
    for group, members in FEATURE_GROUPS.items():
        if column in members:
            return group
    raise ValueError(f"unknown feature: {column}")


def assert_no_leakage(columns: list[str]) -> None:
    """Raise if any label indicator (or the label itself) is a feature."""
    leaked = sorted(set(columns) & (set(INDICATORS) | {LABEL}))
    if leaked:
        raise ValueError(f"label leakage into feature matrix: {leaked}")


def build_labels(df: pd.DataFrame) -> pd.Series:
    """Derive the single multiclass label from the 7 indicators.

    Asserts first — every indicator value in {0, 1} and every row sum
    exactly 1 — and stops with a report instead of silently argmax-ing
    a malformed row.
    """
    missing = [c for c in INDICATORS if c not in df.columns]
    if missing:
        raise ValueError(f"missing indicator columns: {missing}")
    block = df[INDICATORS]
    non_binary = int((~block.isin([0, 1])).sum().sum())
    if non_binary:
        raise ValueError(f"{non_binary} indicator values outside {{0, 1}}")
    row_sums = block.sum(axis=1)
    bad = int((row_sums != 1).sum())
    if bad:
        raise ValueError(f"{bad} rows have indicator row sum != 1")
    labels = block.idxmax(axis=1)
    labels.name = LABEL
    return labels
