"""Booking-time feature engineering for Cargo 2000 delivery delay.

Leakage discipline: only planned durations (``*_p``), hop counts and the
incoming-leg count are knowable when the route map is created. Every
effective duration (``*_e``) is post-outcome and must never enter a
feature matrix; identifiers (``nr``, ``*_legid``) and masked airport
IDs (``*_place``) are excluded from the primary model as documented in
``research_brief.md``.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

LEGS: tuple[str, ...] = ("i1", "i2", "i3", "o")
INCOMING_LEGS: tuple[str, ...] = ("i1", "i2", "i3")
STAGES: tuple[str, ...] = (
    "rcs",
    "dep_1",
    "rcf_1",
    "dep_2",
    "rcf_2",
    "dep_3",
    "rcf_3",
    "dlv",
)
STAGE_GROUPS: dict[str, tuple[str, ...]] = {
    "rcs": ("rcs",),
    "dep": ("dep_1", "dep_2", "dep_3"),
    "rcf": ("rcf_1", "rcf_2", "rcf_3"),
    "dlv": ("dlv",),
}
FORBIDDEN_SUFFIXES: tuple[str, ...] = ("_e", "_legid", "_place")
FORBIDDEN_COLUMNS: frozenset[str] = frozenset({"nr"})


def is_forbidden(column: str) -> bool:
    """True if a raw column must never be used as a model feature."""
    return column in FORBIDDEN_COLUMNS or column.endswith(FORBIDDEN_SUFFIXES)


def planned_columns(df: pd.DataFrame) -> list[str]:
    """Raw booking-time columns: planned durations, hops, leg count."""
    cols = [c for c in df.columns if c.endswith(("_p", "_hops")) or c == "legs"]
    return sorted(cols)


def leg_total(df: pd.DataFrame, leg: str, suffix: str) -> pd.Series:
    """Sum of stage durations for one leg (absent stages count as 0)."""
    total = pd.Series(0.0, index=df.index)
    for stage in STAGES:
        total = total + df[f"{leg}_{stage}_{suffix}"].fillna(0.0)
    return total


def build_labels(df: pd.DataFrame) -> pd.DataFrame:
    """Late-delivery label and delay magnitude from the outgoing leg.

    ``late`` is 1 when the outgoing leg's total effective duration
    exceeds its total planned duration. Effective columns are used
    here, for the label only — never as features.
    """
    planned = leg_total(df, "o", "p")
    effective = leg_total(df, "o", "e")
    out = pd.DataFrame(index=df.index)
    out["source_row"] = df["nr"].astype(int)
    out["outgoing_planned_min"] = planned
    out["outgoing_effective_min"] = effective
    out["delay_min"] = effective - planned
    out["late"] = (effective > planned).astype(int)
    out["dlv_late"] = (df["o_dlv_e"] > df["o_dlv_p"]).astype(int)
    any_late = pd.Series(False, index=df.index)
    for leg in LEGS:
        present = df[f"{leg}_legid"].notna()
        any_late = any_late | (
            present & (leg_total(df, leg, "e") > leg_total(df, leg, "p"))
        )
    out["any_leg_late"] = any_late.astype(int)
    return out


def raw_planned_matrix(df: pd.DataFrame) -> pd.DataFrame:
    """Log1p planned durations + hops/legs, no engineering."""
    cols = planned_columns(df)
    matrix = df[cols].astype(float).copy()
    for col in cols:
        if col.endswith("_p"):
            matrix[col] = np.log1p(matrix[col].clip(lower=0.0))
    return matrix


def engineered_matrix(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregated booking-time route features (all from planned data)."""
    feats: dict[str, pd.Series] = {}
    planned_totals: dict[str, pd.Series] = {}
    for leg in LEGS:
        total = leg_total(df, leg, "p")
        planned_totals[leg] = total
        present = df[f"{leg}_legid"].notna().astype(float)
        feats[f"{leg}_present"] = present
        feats[f"{leg}_planned_log"] = np.log1p(total.clip(lower=0.0))
        feats[f"{leg}_hops"] = df[f"{leg}_hops"].astype(float)
        for group, stages in STAGE_GROUPS.items():
            group_total = pd.Series(0.0, index=df.index)
            for stage in stages:
                group_total = group_total + df[f"{leg}_{stage}_p"].fillna(0.0)
            feats[f"{leg}_{group}_share"] = np.where(
                total > 0, group_total / total.replace(0.0, np.nan), np.nan
            )
        stage_present = sum(
            df[f"{leg}_{stage}_p"].notna().astype(float) for stage in STAGES
        )
        feats[f"{leg}_stages_present"] = stage_present
    incoming = pd.DataFrame(
        {leg: planned_totals[leg] for leg in INCOMING_LEGS}, index=df.index
    )
    incoming_present = pd.DataFrame(
        {leg: df[f"{leg}_legid"].notna() for leg in INCOMING_LEGS},
        index=df.index,
    )
    incoming_masked = incoming.where(incoming_present)
    feats["incoming_planned_max_log"] = np.log1p(
        incoming_masked.max(axis=1).clip(lower=0.0)
    )
    feats["incoming_planned_mean_log"] = np.log1p(
        incoming_masked.mean(axis=1).clip(lower=0.0)
    )
    feats["incoming_planned_spread_log"] = np.log1p(
        (incoming_masked.max(axis=1) - incoming_masked.min(axis=1)).clip(lower=0.0)
    )
    feats["outgoing_vs_incoming_max"] = (
        np.log1p(planned_totals["o"].clip(lower=0.0))
        - feats["incoming_planned_max_log"]
    )
    feats["legs"] = df["legs"].astype(float)
    feats["total_hops"] = sum(df[f"{leg}_hops"].fillna(0.0) for leg in LEGS)
    feats["outgoing_planned_hours_log"] = np.log1p(
        (planned_totals["o"] / 60.0).clip(lower=0.0)
    )
    matrix = pd.DataFrame(feats, index=df.index)
    return matrix[sorted(matrix.columns)]


def assert_no_leakage(columns: list[str]) -> None:
    """Raise if any forbidden raw column name appears in a feature list."""
    bad = [c for c in columns if is_forbidden(c)]
    if bad:
        raise ValueError(f"leakage columns in feature matrix: {bad}")
