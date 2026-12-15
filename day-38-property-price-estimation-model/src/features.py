"""Schema, leakage rules, cleaning and preprocessing for Day 38.

Ames Housing (De Cock 2011): the committed slim extract drops the
``Order``/``PID`` identifiers; transaction-only columns are diagnostics,
never features (plan §4.2). All preprocessing statistics are fit on
training folds only, inside the sklearn pipeline built here.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

# --- Source schema (82 columns, source order; brief §2.2) -------------------
SOURCE_COLUMNS: tuple[str, ...] = (
    "Order",
    "PID",
    "MS SubClass",
    "MS Zoning",
    "Lot Frontage",
    "Lot Area",
    "Street",
    "Alley",
    "Lot Shape",
    "Land Contour",
    "Utilities",
    "Lot Config",
    "Land Slope",
    "Neighborhood",
    "Condition 1",
    "Condition 2",
    "Bldg Type",
    "House Style",
    "Overall Qual",
    "Overall Cond",
    "Year Built",
    "Year Remod/Add",
    "Roof Style",
    "Roof Matl",
    "Exterior 1st",
    "Exterior 2nd",
    "Mas Vnr Type",
    "Mas Vnr Area",
    "Exter Qual",
    "Exter Cond",
    "Foundation",
    "Bsmt Qual",
    "Bsmt Cond",
    "Bsmt Exposure",
    "BsmtFin Type 1",
    "BsmtFin SF 1",
    "BsmtFin Type 2",
    "BsmtFin SF 2",
    "Bsmt Unf SF",
    "Total Bsmt SF",
    "Heating",
    "Heating QC",
    "Central Air",
    "Electrical",
    "1st Flr SF",
    "2nd Flr SF",
    "Low Qual Fin SF",
    "Gr Liv Area",
    "Bsmt Full Bath",
    "Bsmt Half Bath",
    "Full Bath",
    "Half Bath",
    "Bedroom AbvGr",
    "Kitchen AbvGr",
    "Kitchen Qual",
    "TotRms AbvGrd",
    "Functional",
    "Fireplaces",
    "Fireplace Qu",
    "Garage Type",
    "Garage Yr Blt",
    "Garage Finish",
    "Garage Cars",
    "Garage Area",
    "Garage Qual",
    "Garage Cond",
    "Paved Drive",
    "Wood Deck SF",
    "Open Porch SF",
    "Enclosed Porch",
    "3Ssn Porch",
    "Screen Porch",
    "Pool Area",
    "Pool QC",
    "Fence",
    "Misc Feature",
    "Misc Val",
    "Mo Sold",
    "Yr Sold",
    "Sale Type",
    "Sale Condition",
    "SalePrice",
)

IDENTIFIER_COLUMNS: tuple[str, ...] = ("Order", "PID")
TARGET_RAW = "SalePrice"
# Retained for subgroup diagnostics / sensitivities only — never features.
DIAGNOSTIC_RAW: tuple[str, ...] = (
    "Sale Type",
    "Sale Condition",
    "Mo Sold",
    "Yr Sold",
    "Misc Val",
)
# Leakage deny-list (plan §4.2), asserted in code and tests.
LEAKAGE_DENY_RAW: tuple[str, ...] = IDENTIFIER_COLUMNS + (TARGET_RAW,) + DIAGNOSTIC_RAW

SLIM_COLUMNS: tuple[str, ...] = tuple(
    c for c in SOURCE_COLUMNS if c not in IDENTIFIER_COLUMNS
)
RAW_FEATURE_COLUMNS: tuple[str, ...] = tuple(
    c for c in SLIM_COLUMNS if c != TARGET_RAW and c not in DIAGNOSTIC_RAW
)

# Categorical columns whose NA means structural absence (no pool, no alley,
# ...), encoded as the "None" category, never imputed away (plan §4.2).
STRUCTURAL_NA_RAW: tuple[str, ...] = (
    "Alley",
    "Bsmt Qual",
    "Bsmt Cond",
    "Bsmt Exposure",
    "BsmtFin Type 1",
    "BsmtFin Type 2",
    "Fireplace Qu",
    "Garage Type",
    "Garage Finish",
    "Garage Qual",
    "Garage Cond",
    "Pool QC",
    "Fence",
    "Misc Feature",
    "Mas Vnr Type",
)


def clean_name(raw: str) -> str:
    """Deterministic raw -> snake_case mapping (plan §4.2)."""
    name = raw.strip().lower()
    name = name.replace("1st", "first").replace("2nd", "second")
    name = name.replace("3ssn", "three_season")
    name = re.sub(r"[^a-z0-9]+", "_", name).strip("_")
    return name


CLEAN_NAME: dict[str, str] = {raw: clean_name(raw) for raw in SOURCE_COLUMNS}
# SalePrice -> saleprice by the generic rule; use the readable form.
CLEAN_NAME["SalePrice"] = "sale_price"
DERIVED_FEATURES: tuple[str, ...] = (
    "house_age_2010",
    "years_since_remod_2010",
    "total_bathrooms",
    "total_sf",
)
REPLACED_RAW: tuple[str, ...] = ("Year Built", "Year Remod/Add")

# Model features (clean names): 74 raw - 2 replaced years + 4 derived = 76.
# Overall Qual/Cond (1-10) and discrete counts are numeric; every other
# categorical (nominal and ordinal alike) is one-hot encoded (plan §4.2).
NUMERIC_FEATURES: tuple[str, ...] = (
    "lot_frontage",
    "lot_area",
    "overall_qual",
    "overall_cond",
    "mas_vnr_area",
    "bsmtfin_sf_1",
    "bsmtfin_sf_2",
    "bsmt_unf_sf",
    "total_bsmt_sf",
    "first_flr_sf",
    "second_flr_sf",
    "low_qual_fin_sf",
    "gr_liv_area",
    "bsmt_full_bath",
    "bsmt_half_bath",
    "full_bath",
    "half_bath",
    "bedroom_abvgr",
    "kitchen_abvgr",
    "totrms_abvgrd",
    "fireplaces",
    "garage_yr_blt",
    "garage_cars",
    "garage_area",
    "wood_deck_sf",
    "open_porch_sf",
    "enclosed_porch",
    "three_season_porch",
    "screen_porch",
    "pool_area",
    "house_age_2010",
    "years_since_remod_2010",
    "total_bathrooms",
    "total_sf",
)

NOMINAL_FEATURES: tuple[str, ...] = (
    "ms_subclass",
    "ms_zoning",
    "street",
    "alley",
    "lot_shape",
    "land_contour",
    "utilities",
    "lot_config",
    "land_slope",
    "neighborhood",
    "condition_1",
    "condition_2",
    "bldg_type",
    "house_style",
    "roof_style",
    "roof_matl",
    "exterior_first",
    "exterior_second",
    "mas_vnr_type",
    "exter_qual",
    "exter_cond",
    "foundation",
    "bsmt_qual",
    "bsmt_cond",
    "bsmt_exposure",
    "bsmtfin_type_1",
    "bsmtfin_type_2",
    "heating",
    "heating_qc",
    "central_air",
    "electrical",
    "kitchen_qual",
    "functional",
    "fireplace_qu",
    "garage_type",
    "garage_finish",
    "garage_qual",
    "garage_cond",
    "paved_drive",
    "pool_qc",
    "fence",
    "misc_feature",
)

MODEL_FEATURES: tuple[str, ...] = NUMERIC_FEATURES + NOMINAL_FEATURES

# Fixed, pre-registered price bands by actual SalePrice (plan §4.1).
# (label, low inclusive, high exclusive or None)
PRICE_BANDS: tuple[tuple[str, float, float | None], ...] = (
    ("<$100k", 0.0, 100_000.0),
    ("$100k-<$150k", 100_000.0, 150_000.0),
    ("$150k-<$200k", 150_000.0, 200_000.0),
    ("$200k-<$300k", 200_000.0, 300_000.0),
    (">=$300k", 300_000.0, None),
)
BAND_LABELS: tuple[str, ...] = tuple(b[0] for b in PRICE_BANDS)

REFERENCE_YEAR = 2010
OUTLIER_GR_LIV_AREA = 4000.0


def assign_band(price: float) -> str:
    """Fixed band label for one price (edges are [low, high))."""
    for label, low, high in PRICE_BANDS:
        if price >= low and (high is None or price < high):
            return label
    raise ValueError(f"price out of band range: {price}")


def assign_bands(prices: pd.Series) -> pd.Series:
    """Vectorised fixed band labels, preserving index."""
    labels = [assign_band(float(p)) for p in prices]
    return pd.Series(labels, index=prices.index, dtype=object)


def load_slim(path: Path) -> pd.DataFrame:
    """Read the committed slim extract (raw names, source row order)."""
    frame = pd.read_csv(path, sep="\t", low_memory=False)
    if tuple(frame.columns) != SLIM_COLUMNS:
        raise ValueError(
            f"slim extract columns differ from schema: {list(frame.columns)}"
        )
    frame.insert(0, "record_index", np.arange(len(frame), dtype=int))
    return frame


def clean_frame(raw: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int]]:
    """Clean the slim frame to snake_case + derived features.

    Returns (cleaned frame with every slim column plus derived features,
    audit counts). Structural categorical NA -> "None"; other categorical
    NA -> "Missing"; Mas Vnr Area NA -> 0; Garage Yr Blt > 2010 -> missing
    (then training-fold median imputed); ages clipped at 0. Nothing else
    is edited (plan §4.2).
    """
    audit: dict[str, int] = {}
    frame = pd.DataFrame(index=raw.index)
    frame["record_index"] = raw["record_index"].astype(int)
    structural_clean = {CLEAN_NAME[c] for c in STRUCTURAL_NA_RAW}
    numeric_raw = {
        raw_name
        for raw_name in SLIM_COLUMNS
        if CLEAN_NAME[raw_name] in NUMERIC_FEATURES
    }
    # Diagnostic numerics and the target are numeric too.
    numeric_raw |= {"SalePrice", "Mo Sold", "Yr Sold", "Misc Val"}
    numeric_raw |= set(REPLACED_RAW)

    structural_na = 0
    other_cat_na = 0
    for raw_name in SLIM_COLUMNS:
        clean = CLEAN_NAME[raw_name]
        column = raw[raw_name]
        if raw_name in numeric_raw:
            frame[clean] = pd.to_numeric(column, errors="coerce")
        else:
            values = column.astype(object)
            values = values.where(values.isna(), values.astype(str).str.strip())
            missing = values.isna()
            if clean in structural_clean:
                structural_na += int(missing.sum())
                values = values.where(~missing, "None")
            else:
                other_cat_na += int(missing.sum())
                values = values.where(~missing, "Missing")
            frame[clean] = values.astype(object)
    audit["structural_na_filled_none"] = structural_na
    audit["other_categorical_na_filled_missing"] = other_cat_na

    mas_na = int(frame["mas_vnr_area"].isna().sum())
    frame["mas_vnr_area"] = frame["mas_vnr_area"].fillna(0.0)
    audit["mas_vnr_area_na_filled_zero"] = mas_na

    future_garage = frame["garage_yr_blt"] > REFERENCE_YEAR
    audit["garage_yr_blt_after_2010_set_missing"] = int(future_garage.sum())
    frame.loc[future_garage, "garage_yr_blt"] = np.nan
    audit["garage_yr_blt_after_yr_sold"] = int(
        (raw["Garage Yr Blt"] > raw["Yr Sold"]).sum()
    )
    audit["year_remod_after_yr_sold"] = int(
        (raw["Year Remod/Add"] > raw["Yr Sold"]).sum()
    )
    audit["gr_liv_area_nonpositive"] = int((frame["gr_liv_area"] <= 0).sum())
    audit["lot_area_nonpositive"] = int((frame["lot_area"] <= 0).sum())
    audit["lot_frontage_missing"] = int(frame["lot_frontage"].isna().sum())
    audit["garage_yr_blt_missing"] = int(frame["garage_yr_blt"].isna().sum())

    house_age = REFERENCE_YEAR - frame["year_built"]
    remod_age = REFERENCE_YEAR - frame["year_remod_add"]
    audit["house_age_clipped_at_zero"] = int((house_age < 0).sum())
    audit["years_since_remod_clipped_at_zero"] = int((remod_age < 0).sum())
    frame["house_age_2010"] = house_age.clip(lower=0)
    frame["years_since_remod_2010"] = remod_age.clip(lower=0)
    frame["total_bathrooms"] = (
        frame["full_bath"]
        + 0.5 * frame["half_bath"]
        + frame["bsmt_full_bath"]
        + 0.5 * frame["bsmt_half_bath"]
    )
    frame["total_sf"] = frame["total_bsmt_sf"] + frame["gr_liv_area"]
    frame["price_band"] = assign_bands(frame["sale_price"])
    return frame, audit


def assert_schema(frame: pd.DataFrame) -> None:
    """Assert the feature partition and leakage rules on a cleaned frame."""
    if len(RAW_FEATURE_COLUMNS) != 74:
        raise AssertionError(f"raw features {len(RAW_FEATURE_COLUMNS)} != 74")
    if len(MODEL_FEATURES) != 76:
        raise AssertionError(f"model features {len(MODEL_FEATURES)} != 76")
    if set(NUMERIC_FEATURES) & set(NOMINAL_FEATURES):
        raise AssertionError("numeric/nominal feature lists overlap")
    expected = {
        CLEAN_NAME[c] for c in RAW_FEATURE_COLUMNS if c not in REPLACED_RAW
    } | set(DERIVED_FEATURES)
    if set(MODEL_FEATURES) != expected:
        raise AssertionError(
            f"feature partition mismatch: {sorted(set(MODEL_FEATURES) ^ expected)}"
        )
    deny_clean = {CLEAN_NAME[c] for c in LEAKAGE_DENY_RAW}
    leaked = deny_clean & set(MODEL_FEATURES)
    if leaked:
        raise AssertionError(f"leakage columns in features: {sorted(leaked)}")
    missing_cols = [c for c in MODEL_FEATURES if c not in frame.columns]
    if missing_cols:
        raise AssertionError(f"cleaned frame missing features: {missing_cols}")


def build_preprocessor() -> ColumnTransformer:
    """Train-fold-only preprocessing: median impute + scale numerics,
    one-hot every categorical (dense, unknown ignored)."""
    numeric = Pipeline(
        [
            ("impute", SimpleImputer(strategy="median", add_indicator=True)),
            ("scale", StandardScaler()),
        ]
    )
    categorical = Pipeline(
        [
            ("impute", SimpleImputer(strategy="constant", fill_value="Missing")),
            (
                "onehot",
                OneHotEncoder(handle_unknown="ignore", sparse_output=False),
            ),
        ]
    )
    return ColumnTransformer(
        [
            ("numeric", numeric, list(NUMERIC_FEATURES)),
            ("categorical", categorical, list(NOMINAL_FEATURES)),
        ]
    )


def feature_dictionary_rows() -> list[dict[str, Any]]:
    """One row per slim column (80): role, type, missing handling."""
    structural = set(STRUCTURAL_NA_RAW)
    rows: list[dict[str, Any]] = []
    for raw_name in SLIM_COLUMNS:
        clean = CLEAN_NAME[raw_name]
        if raw_name == TARGET_RAW:
            role, data_type = "target", "numeric"
            handling = "never missing in source; asserted > 0"
            notes = "nominal 2006-2010 USD; modelled as log1p for primary models"
        elif raw_name in DIAGNOSTIC_RAW:
            role = "diagnostic"
            data_type = (
                "numeric"
                if clean in {"mo_sold", "yr_sold", "misc_val"}
                else "categorical"
            )
            handling = "kept for subgroup/sensitivity diagnostics only"
            notes = "transaction-only: leakage deny-list, never a feature"
        else:
            role = "feature"
            if clean in NUMERIC_FEATURES or raw_name in REPLACED_RAW:
                data_type = "numeric"
            else:
                data_type = "categorical"
            if raw_name in structural:
                handling = 'structural NA (absence) encoded as "None" category'
            elif raw_name == "Mas Vnr Area":
                handling = "NA (no masonry veneer) filled with 0"
            elif data_type == "numeric":
                handling = "training-fold median imputation with indicator"
            else:
                handling = 'NA encoded as "Missing" category'
            notes = ""
            if raw_name == "Year Built":
                notes = "replaced by derived house_age_2010 = clip(2010 - year, 0, ...)"
            elif raw_name == "Year Remod/Add":
                notes = (
                    "replaced by derived years_since_remod_2010 "
                    "= clip(2010 - year, 0, ...)"
                )
            elif raw_name in {"Overall Qual", "Overall Cond"}:
                notes = "assessor 1-10 rating (subjective), treated as numeric"
            elif raw_name == "Garage Yr Blt":
                notes = "values after 2010 set missing, then median imputed"
            elif data_type == "categorical":
                notes = "one-hot encoded (nominal and ordinal alike)"
        rows.append(
            {
                "raw_name": raw_name,
                "clean_name": clean,
                "role": role,
                "data_type": data_type,
                "missing_handling": handling,
                "notes": notes,
            }
        )
    return rows
