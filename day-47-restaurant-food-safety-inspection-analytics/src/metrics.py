"""Pure metric functions for Day 47 (plan.md section 4).

No I/O, no network: every function takes frames/values and returns
frames/values, so this module is the unit-test surface. Grain rules
that govern everything here:

- One source row = one violation citation. Score/grade/action repeat
  on every citation row of an inspection.
- One inspection = distinct (camis, inspection_date, inspection_type).
- Grade A/B/C shares use graded inspections as the denominator, with
  Grade Pending (Z/P), Not Yet Graded (N) and null shown beside them.
- Critical share exists at citation grain (exact) and inspection
  grain (sample); the two are never averaged or conflated.
- Sample group statistics with denominator n < 30 are suppressed
  (value withheld, n still shown).
"""

from __future__ import annotations

import math
from collections import Counter
from typing import Any

import numpy as np
import pandas as pd

TYPE_GROUPS = [
    "cycle_initial",
    "cycle_reinspection",
    "prepermit_initial",
    "prepermit_reinspection",
    "other",
]
GRADE_ORDER = ["A", "B", "C", "Z", "P", "N", "null"]
GRADED = ("A", "B", "C")
PENDING = ("Z", "P", "N", "null")
SUPPRESSION_N = 30
MONTHS = [f"{y}-{m:02d}" for y in (2025, 2026) for m in range(1, 13)][
    :23
]  # 2025-01 .. 2026-11

# (prefix, category, human-readable mapping rule) — applied in order.
ACTION_RULES: list[tuple[str, str, str]] = [
    (
        "Violations were cited",
        "violations_cited",
        "action starts with 'Violations were cited'",
    ),
    (
        "Establishment Closed by DOHMH",
        "closed_by_dohmh",
        "action starts with 'Establishment Closed by DOHMH'",
    ),
    (
        "No violations were recorded",
        "no_violations",
        "action starts with 'No violations were recorded'",
    ),
    (
        "Establishment re-opened",
        "reopened",
        "action starts with 'Establishment re-opened'",
    ),
    (
        "Establishment re-closed",
        "reclosed",
        "action starts with 'Establishment re-closed'",
    ),
]
ACTION_CATEGORIES = [category for _, category, _ in ACTION_RULES] + ["other"]
CLOSURE_CATEGORIES = ("closed_by_dohmh", "reclosed", "reopened")


def _is_null(value: Any) -> bool:
    return (
        value is None
        or (isinstance(value, float) and math.isnan(value))
        or (isinstance(value, str) and value == "")
    )


def inspection_type_group(value: Any) -> str:
    """Map a raw inspection_type to its analysis group (plan section 4)."""
    if _is_null(value):
        return "other"
    text = str(value).strip()
    # Live values carry an " Inspection" suffix (e.g. "Cycle
    # Inspection / Initial Inspection"); match prefix + suffix so
    # both spellings map the same way (plan section 4).
    is_initial = text.endswith(("/ Initial", "/ Initial Inspection"))
    is_reinspection = text.endswith("/ Re-inspection")
    if text.startswith("Cycle Inspection"):
        if is_initial:
            return "cycle_initial"
        if is_reinspection:
            return "cycle_reinspection"
    if text.startswith("Pre-permit"):
        if is_initial:
            return "prepermit_initial"
        if is_reinspection:
            return "prepermit_reinspection"
    return "other"


def action_category(value: Any) -> str:
    """Map raw DOHMH action text to a category by prefix (plan section 4)."""
    if _is_null(value):
        return "other"
    text = str(value).strip()
    for prefix, category, _rule in ACTION_RULES:
        if text.startswith(prefix):
            return category
    return "other"


def display_boro(value: Any) -> str:
    """Borough display label: '0' and null kept as their own categories."""
    if _is_null(value):
        return "Unknown (null)"
    text = str(value).strip()
    if text == "0":
        return "Unknown (coded 0)"
    return text


def display_unknown(value: Any) -> str:
    """Display label for nullable category fields (cuisine, ZIP, ...)."""
    if _is_null(value):
        return "Unknown (null)"
    return str(value).strip()


def binomial_se(p: float, n: int) -> float:
    """Simple binomial SE floor sqrt(p(1-p)/n); NaN when n == 0."""
    if n <= 0 or math.isnan(p):
        return float("nan")
    return math.sqrt(p * (1.0 - p) / n)


def suppressed_share(numerator: int, denominator: int) -> float:
    """Share withheld (NaN) when the sample denominator is n < 30."""
    if denominator < SUPPRESSION_N:
        return float("nan")
    return numerator / denominator


def score_band(score: Any) -> str | None:
    """Score band label 0-13 / 14-27 / 28+; None for null/negative."""
    if _is_null(score):
        return None
    value = float(score)
    if value < 0:
        return None
    if value <= 13:
        return "0-13"
    if value <= 27:
        return "14-27"
    return "28+"


def _pick(values: list[Any], numeric: bool = False) -> tuple[Any, bool]:
    """Most frequent non-null value; ties broken by smallest value.

    Returns (picked, conflict) where conflict is True when more than
    one distinct non-null value was present. Never a silent ``first``.
    """
    present = [v for v in values if not _is_null(v)]
    if not present:
        return None, False
    counts = Counter(present)
    conflict = len(counts) > 1
    best = max(counts.values())
    candidates = [v for v, c in counts.items() if c == best]
    if numeric:
        picked = min(candidates, key=lambda v: float(v))
    else:
        picked = min(candidates, key=lambda v: str(v))
    return picked, conflict


INSPECTION_COLUMNS = [
    "camis",
    "inspection_date",
    "inspection_type",
    "inspection_type_group",
    "boro",
    "cuisine_description",
    "zipcode",
    "score",
    "grade",
    "grade_date",
    "action_category",
    "n_citation_rows",
    "n_distinct_codes",
    "n_critical_rows",
    "has_critical",
    "is_no_violation",
    "has_field_conflict",
]
CONFLICT_FIELDS = [
    "score",
    "grade",
    "action_category",
    "boro",
    "cuisine_description",
    "zipcode",
    "grade_date",
]


def derive_inspections(
    sample: pd.DataFrame,
) -> tuple[pd.DataFrame, dict[str, int]]:
    """Collapse citation rows to inspection grain (plan section 4).

    Returns the inspection frame plus per-field conflict counts
    (inspections with >1 distinct non-null value for the field).
    Single pass over column lists (no per-group frame slicing).
    """
    columns: dict[str, list[Any]] = {
        name: list(sample[name])
        for name in [
            "camis",
            "inspection_date",
            "inspection_type",
            "violation_code",
            "critical_flag",
            *CONFLICT_FIELDS,
        ]
    }
    groups: dict[tuple[Any, Any, str], list[int]] = {}
    for idx in range(len(sample)):
        itype = columns["inspection_type"][idx]
        key = (
            columns["camis"][idx],
            columns["inspection_date"][idx],
            "" if _is_null(itype) else str(itype),
        )
        groups.setdefault(key, []).append(idx)
    conflicts: dict[str, int] = {field: 0 for field in CONFLICT_FIELDS}
    rows: list[dict[str, Any]] = []
    for (camis, date, itype), positions in groups.items():
        record: dict[str, Any] = {
            "camis": camis,
            "inspection_date": date,
            "inspection_type": itype if itype != "" else None,
            "inspection_type_group": inspection_type_group(itype),
        }
        has_conflict = False
        for field in CONFLICT_FIELDS:
            values = [columns[field][i] for i in positions]
            if field == "score":
                values = [None if _is_null(v) else float(v) for v in values]
            picked, conflict = _pick(values, numeric=(field == "score"))
            record[field] = picked
            if conflict:
                conflicts[field] += 1
                has_conflict = True
        coded_codes = [
            columns["violation_code"][i]
            for i in positions
            if not _is_null(columns["violation_code"][i])
        ]
        record["n_citation_rows"] = len(coded_codes)
        record["n_distinct_codes"] = len(set(coded_codes))
        record["n_critical_rows"] = sum(
            1
            for i in positions
            if not _is_null(columns["violation_code"][i])
            and columns["critical_flag"][i] == "Critical"
        )
        record["has_critical"] = bool(record["n_critical_rows"] >= 1)
        record["is_no_violation"] = bool(record["n_citation_rows"] == 0)
        record["has_field_conflict"] = bool(has_conflict)
        rows.append(record)
    inspections = pd.DataFrame(rows, columns=INSPECTION_COLUMNS)
    if len(inspections):
        inspections = inspections.sort_values(
            ["inspection_date", "camis", "inspection_type"],
            kind="mergesort",
            na_position="last",
        ).reset_index(drop=True)
    return inspections, conflicts


def duplicate_stats(sample: pd.DataFrame) -> tuple[int, int]:
    """(duplicate groups, extra rows) for (camis,date,type,code), code non-null.

    Duplicates are kept as published; this only counts them.
    """
    coded = sample[sample["violation_code"].notna() & (sample["violation_code"] != "")]
    if coded.empty:
        return 0, 0
    counts = coded.groupby(
        ["camis", "inspection_date", "inspection_type", "violation_code"],
        dropna=False,
    ).size()
    dup = counts[counts > 1]
    return len(dup), int((dup - 1).sum())


def _grade_label(value: Any) -> str:
    return "null" if _is_null(value) else str(value).strip()


def grade_distribution(inspections: pd.DataFrame) -> pd.DataFrame:
    """Grade mix by type group + overall, inspection grain (sample).

    A/B/C shares use graded inspections as denominator; Z/P/N/null
    shares use all inspections in the slice and always sit beside.
    """
    rows: list[dict[str, Any]] = []
    slices: list[tuple[str, pd.DataFrame]] = [("overall", inspections)]
    for group in TYPE_GROUPS:
        slices.append(
            (group, inspections[inspections["inspection_type_group"] == group])
        )
    for group, subset in slices:
        labels = [_grade_label(v) for v in subset["grade"]]
        counts = Counter(labels)
        total = len(subset)
        graded = int(sum(counts[g] for g in GRADED))
        extra = sorted(g for g in counts if g not in GRADE_ORDER)
        for grade in GRADE_ORDER + extra:
            n = int(counts.get(grade, 0))
            rows.append(
                {
                    "inspection_type_group": group,
                    "grade": grade,
                    "inspections": n,
                    "denominator_all": total,
                    "share_of_all": (n / total) if total else float("nan"),
                    "denominator_graded": graded,
                    "share_of_graded": (
                        (n / graded) if grade in GRADED and graded else float("nan")
                    ),
                }
            )
    return pd.DataFrame(rows)


def score_distribution(inspections: pd.DataFrame) -> pd.DataFrame:
    """Score median/IQR/bands by type group + overall (sample).

    Denominator for bands = scored inspections with score >= 0;
    unscored and negative-score counts are disclosed per slice.
    """
    rows: list[dict[str, Any]] = []
    slices: list[tuple[str, pd.DataFrame]] = [("overall", inspections)]
    for group in TYPE_GROUPS:
        slices.append(
            (group, inspections[inspections["inspection_type_group"] == group])
        )
    for group, subset in slices:
        scores = pd.to_numeric(subset["score"], errors="coerce")
        scored = scores.dropna()
        valid = scored[scored >= 0]
        bands = Counter(score_band(v) for v in valid)
        denom = len(valid)
        rows.append(
            {
                "inspection_type_group": group,
                "inspections": len(subset),
                "scored_inspections": len(scored),
                "unscored_inspections": int(len(subset) - len(scored)),
                "negative_scores": int((scored < 0).sum()),
                "denominator_bands": denom,
                "median_score": float(valid.median()) if denom else float("nan"),
                "p25_score": (float(valid.quantile(0.25)) if denom else float("nan")),
                "p75_score": (float(valid.quantile(0.75)) if denom else float("nan")),
                "mean_score": float(valid.mean()) if denom else float("nan"),
                "band_0_13_n": int(bands.get("0-13", 0)),
                "band_0_13_share": (
                    bands.get("0-13", 0) / denom if denom else float("nan")
                ),
                "band_14_27_n": int(bands.get("14-27", 0)),
                "band_14_27_share": (
                    bands.get("14-27", 0) / denom if denom else float("nan")
                ),
                "band_28_plus_n": int(bands.get("28+", 0)),
                "band_28_plus_share": (
                    bands.get("28+", 0) / denom if denom else float("nan")
                ),
            }
        )
    return pd.DataFrame(rows)


def monthly_grade_mix(inspections: pd.DataFrame) -> pd.DataFrame:
    """Monthly A/B/C shares (of graded) + pending share (of all), sample."""
    frame = inspections.copy()
    frame["month"] = frame["inspection_date"].astype(str).str.slice(0, 7)
    frame["grade_label"] = [_grade_label(v) for v in frame["grade"]]
    rows: list[dict[str, Any]] = []
    for month in MONTHS:
        subset = frame[frame["month"] == month]
        counts = Counter(subset["grade_label"])
        total = len(subset)
        graded = int(sum(counts[g] for g in GRADED))
        pending = int(total - graded)
        row: dict[str, Any] = {
            "month": month,
            "sample_inspections": total,
            "graded_inspections": graded,
            "pending_ungraded_inspections": pending,
            "pending_ungraded_share": (pending / total if total else float("nan")),
        }
        for grade in ("A", "B", "C", "Z", "P", "N", "null"):
            row[f"grade_{grade.lower()}_n"] = int(counts.get(grade, 0))
        for grade in GRADED:
            row[f"grade_{grade.lower()}_share_of_graded"] = (
                counts.get(grade, 0) / graded if graded else float("nan")
            )
        rows.append(row)
    return pd.DataFrame(rows)


def critical_inspection_rows(inspections: pd.DataFrame) -> list[dict[str, Any]]:
    """Inspection-grain critical share rows (sample), overall + type group.

    Denominator = inspections with >=1 coded citation row.
    """
    rows: list[dict[str, Any]] = []
    slices: list[tuple[str, str, pd.DataFrame]] = [("overall", "overall", inspections)]
    for group in TYPE_GROUPS:
        slices.append(
            (
                "inspection_type_group",
                group,
                inspections[inspections["inspection_type_group"] == group],
            )
        )
    for slice_type, label, subset in slices:
        coded = subset[subset["n_citation_rows"] >= 1]
        critical = int(coded["has_critical"].sum())
        denom = len(coded)
        rows.append(
            {
                "grain": "inspection_sample",
                "slice_type": slice_type,
                "slice": label,
                "critical_n": critical,
                "not_critical_n": int(denom - critical),
                "not_applicable_n": int(len(subset) - denom),
                "denominator": denom,
                "critical_share": critical / denom if denom else float("nan"),
            }
        )
    return rows


def _scope_frames(
    sample: pd.DataFrame, inspections: pd.DataFrame, scope: str
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(coded citation rows, inspections) restricted to a repeat scope."""
    if scope == "cycle_only":
        keep = inspections["inspection_type_group"].isin(
            ["cycle_initial", "cycle_reinspection"]
        )
        scoped_insp = inspections[keep]
        keys = set(
            zip(
                scoped_insp["camis"],
                scoped_insp["inspection_date"],
                scoped_insp["inspection_type"].fillna(""),
                strict=True,
            )
        )
        mask = [
            (c, d, t if isinstance(t, str) else "") in keys
            for c, d, t in zip(
                sample["camis"],
                sample["inspection_date"],
                sample["inspection_type"],
                strict=True,
            )
        ]
        scoped_rows = sample[pd.Series(mask, index=sample.index)]
    else:
        scoped_insp = inspections
        scoped_rows = sample
    coded = scoped_rows[
        scoped_rows["violation_code"].notna() & (scoped_rows["violation_code"] != "")
    ].copy()
    return coded, scoped_insp


def repeat_analysis(
    sample: pd.DataFrame, inspections: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Repeat-violation summary + per-code rates (sample, plan section 4).

    A repeat = same camis + same code in >=2 distinct inspections.
    Scopes: all_types (primary) and cycle_only. Strata by inspection
    count 2 / 3 / 4+ always accompany the pooled share.
    """
    summary_rows: list[dict[str, Any]] = []
    code_frames: list[pd.DataFrame] = []
    for scope in ("all_types", "cycle_only"):
        coded, scoped_insp = _scope_frames(sample, inspections, scope)
        insp_counts = scoped_insp.groupby("camis").size()
        # Distinct inspections per (camis, code).
        distinct_pairs = coded.drop_duplicates(
            subset=["camis", "violation_code", "inspection_date", "inspection_type"]
        )
        pair_insp = distinct_pairs.groupby(["camis", "violation_code"]).size()
        repeat_pairs = set(pair_insp[pair_insp >= 2].index)
        repeat_camis = {camis for camis, _code in repeat_pairs}
        coded = coded.assign(
            _is_repeat=[
                (c, code) in repeat_pairs
                for c, code in zip(coded["camis"], coded["violation_code"], strict=True)
            ]
        )
        strata: list[tuple[str, pd.Series]] = [
            ("all_ge2", insp_counts[insp_counts >= 2]),
            ("2", insp_counts[insp_counts == 2]),
            ("3", insp_counts[insp_counts == 3]),
            ("4+", insp_counts[insp_counts >= 4]),
        ]
        for stratum, members in strata:
            denom = len(members)
            with_repeat = int(sum(1 for c in members.index if c in repeat_camis))
            share = with_repeat / denom if denom else float("nan")
            if stratum == "all_ge2":
                # Plan (iii): denominator is all coded rows in scope.
                coded_rows = len(coded)
                repeat_rows = int(coded["_is_repeat"].sum())
            else:
                member_rows = coded[coded["camis"].isin(set(members.index))]
                coded_rows = len(member_rows)
                repeat_rows = int(member_rows["_is_repeat"].sum())
            summary_rows.append(
                {
                    "scope": scope,
                    "stratum": stratum,
                    "establishments_denominator": denom,
                    "establishments_with_repeat": with_repeat,
                    "repeat_share": share,
                    "se_floor": binomial_se(share, denom),
                    "coded_citation_rows": coded_rows,
                    "repeat_citation_rows": repeat_rows,
                    "repeat_citation_share": (
                        repeat_rows / coded_rows if coded_rows else float("nan")
                    ),
                }
            )
        if scope == "all_types":
            per_code_rows: list[dict[str, Any]] = []
            codes = sorted(coded["violation_code"].unique())
            for code in codes:
                establishments = {camis for camis, c in pair_insp.index if c == code}
                repeat_est = {camis for camis, c in repeat_pairs if c == code}
                denom = len(establishments)
                numer = len(repeat_est)
                rate = numer / denom if denom >= SUPPRESSION_N else float("nan")
                per_code_rows.append(
                    {
                        "violation_code": code,
                        "sample_establishments_with_code": denom,
                        "sample_establishments_repeat": numer,
                        "repeat_rate": rate,
                        "se_floor": (
                            binomial_se(rate, denom)
                            if denom >= SUPPRESSION_N
                            else float("nan")
                        ),
                        "suppression_flag": "n<30" if denom < SUPPRESSION_N else "",
                    }
                )
            code_frames.append(pd.DataFrame(per_code_rows))
    summary = pd.DataFrame(summary_rows)
    by_code = code_frames[0] if code_frames else pd.DataFrame()
    return summary, by_code


def _interval_stats(days: list[int]) -> dict[str, float]:
    if not days:
        return {
            "median_days": float("nan"),
            "p25_days": float("nan"),
            "p75_days": float("nan"),
        }
    series = pd.Series(days, dtype=float)
    return {
        "median_days": float(series.median()),
        "p25_days": float(series.quantile(0.25)),
        "p75_days": float(series.quantile(0.75)),
    }


def reinspection_intervals(
    inspections: pd.DataFrame,
) -> tuple[pd.DataFrame, dict[str, int]]:
    """Time-to-re-inspection + A-initial next-cycle intervals (sample).

    Pairing: first cycle_reinspection strictly after a cycle_initial
    scoring >=14 and before that CAMIS's next cycle_initial. Shares
    use full-follow-up subsets; unobserved initials are censored.
    """
    dates = pd.to_datetime(inspections["inspection_date"])
    scores = pd.to_numeric(inspections["score"], errors="coerce")
    by_camis: dict[Any, list[tuple[Any, str, float]]] = {}
    for camis, date, group_name, score in zip(
        inspections["camis"],
        dates,
        inspections["inspection_type_group"],
        scores,
        strict=True,
    ):
        if group_name in ("cycle_initial", "cycle_reinspection"):
            by_camis.setdefault(camis, []).append((date, str(group_name), float(score)))

    poor: list[dict[str, Any]] = []  # index date + paired days or None
    a_initial: list[dict[str, Any]] = []
    same_day = 0
    for records in by_camis.values():
        records.sort(key=lambda r: (r[0], r[1]))
        initials = [r for r in records if r[1] == "cycle_initial"]
        reinsps = [r for r in records if r[1] == "cycle_reinspection"]
        for idx, (initial_date, _group, score) in enumerate(initials):
            next_initial_date = (
                initials[idx + 1][0] if idx + 1 < len(initials) else None
            )
            if not math.isnan(score) and score >= 14:
                if any(r[0] == initial_date for r in reinsps):
                    same_day += 1
                paired_days: int | None = None
                for reinspection_date, _g, _s in reinsps:
                    if reinspection_date <= initial_date:
                        continue
                    if (
                        next_initial_date is not None
                        and reinspection_date >= next_initial_date
                    ):
                        break
                    paired_days = int((reinspection_date - initial_date).days)
                    break
                poor.append({"date": initial_date, "days": paired_days})
            if not math.isnan(score) and 0 <= score <= 13:
                days_next: int | None = None
                if next_initial_date is not None and next_initial_date > initial_date:
                    days_next = int((next_initial_date - initial_date).days)
                a_initial.append({"date": initial_date, "days": days_next})

    rows: list[dict[str, Any]] = []

    def add_row(
        cohort: str,
        subset: str,
        entries: list[dict[str, Any]],
        with_median: bool,
    ) -> None:
        observed = [int(e["days"]) for e in entries if e["days"] is not None]
        stats = (
            _interval_stats(observed)
            if with_median
            else {
                "median_days": float("nan"),
                "p25_days": float("nan"),
                "p75_days": float("nan"),
            }
        )
        denom = len(entries)
        bins = {
            "days_le7_n": sum(1 for d in observed if d <= 7),
            "days_8_14_n": sum(1 for d in observed if 8 <= d <= 14),
            "days_15_30_n": sum(1 for d in observed if 15 <= d <= 30),
            "days_31_60_n": sum(1 for d in observed if 31 <= d <= 60),
            "days_61_90_n": sum(1 for d in observed if 61 <= d <= 90),
            "days_91_plus_n": sum(1 for d in observed if d >= 91),
        }
        rows.append(
            {
                "cohort": cohort,
                "subset": subset,
                "index_inspections": denom,
                "observed_pairs": len(observed),
                "censored_n": int(denom - len(observed)),
                "within_30d_n": int(sum(1 for d in observed if d <= 30)),
                "within_30d_share": (
                    sum(1 for d in observed if d <= 30) / denom
                    if denom
                    else float("nan")
                ),
                "within_60d_n": int(sum(1 for d in observed if d <= 60)),
                "within_60d_share": (
                    sum(1 for d in observed if d <= 60) / denom
                    if denom
                    else float("nan")
                ),
                "within_365d_n": int(sum(1 for d in observed if d <= 365)),
                "within_365d_share": (
                    sum(1 for d in observed if d <= 365) / denom
                    if denom
                    else float("nan")
                ),
                **stats,
                **bins,
            }
        )

    add_row(
        "poor_initial_ge14",
        "initial_le_2026_10_01",
        [e for e in poor if e["date"] <= pd.Timestamp("2026-10-01")],
        with_median=True,
    )
    add_row(
        "poor_initial_ge14",
        "initial_le_2026_11_01",
        [e for e in poor if e["date"] <= pd.Timestamp("2026-11-01")],
        with_median=False,
    )
    add_row("poor_initial_ge14", "all_window_observed", poor, with_median=False)
    add_row(
        "a_initial_0_13",
        "initial_le_2025_11_30",
        [e for e in a_initial if e["date"] <= pd.Timestamp("2025-11-30")],
        with_median=True,
    )
    add_row("a_initial_0_13", "all_window_observed", a_initial, with_median=False)
    stats_out = {
        "same_day_initial_reinspection": int(same_day),
        "poor_initial_total": len(poor),
        "a_initial_total": len(a_initial),
    }
    return pd.DataFrame(rows), stats_out


def closures_summary(inspections: pd.DataFrame) -> pd.DataFrame:
    """Closure-action inspections by month and by type group (sample)."""
    frame = inspections.copy()
    frame["month"] = frame["inspection_date"].astype(str).str.slice(0, 7)
    rows: list[dict[str, Any]] = []

    def add(slice_type: str, month: str, group: str, subset: pd.DataFrame) -> None:
        total = len(subset)
        closed = int((subset["action_category"] == "closed_by_dohmh").sum())
        reclosed = int((subset["action_category"] == "reclosed").sum())
        reopened = int((subset["action_category"] == "reopened").sum())
        action_n = closed + reclosed + reopened
        rows.append(
            {
                "slice_type": slice_type,
                "month": month,
                "inspection_type_group": group,
                "sample_inspections": total,
                "closed_by_dohmh_n": closed,
                "reclosed_n": reclosed,
                "reopened_n": reopened,
                "closure_action_n": action_n,
                "closure_action_share": suppressed_share(action_n, total),
                "suppression_flag": "n<30" if total < SUPPRESSION_N else "",
            }
        )

    for month in MONTHS:
        add("month", month, "all", frame[frame["month"] == month])
    for group in TYPE_GROUPS:
        add(
            "inspection_type_group",
            "all",
            group,
            frame[frame["inspection_type_group"] == group],
        )
    add("overall", "all", "all", frame)
    return pd.DataFrame(rows)


def group_sample_metrics(
    inspections: pd.DataFrame, group_column: str, display: Any
) -> pd.DataFrame:
    """Sample inspection metrics per display group (borough/cuisine).

    Median scores split cycle_initial vs cycle_reinspection, each
    n<30-suppressed on its own scored denominator; A share of graded
    and pending share of all, each with its denominator shown.
    """
    frame = inspections.copy()
    frame["_group"] = [display(v) for v in frame[group_column]]
    frame["score_num"] = pd.to_numeric(frame["score"], errors="coerce")
    rows: list[dict[str, Any]] = []
    for group, subset in frame.groupby("_group", sort=True):
        row: dict[str, Any] = {
            "group": group,
            "sample_inspections": len(subset),
            "sample_establishments": int(subset["camis"].nunique()),
        }
        for label, type_group in (
            ("cycle_initial", "cycle_initial"),
            ("cycle_reinspection", "cycle_reinspection"),
        ):
            scored = subset[
                (subset["inspection_type_group"] == type_group)
                & subset["score_num"].notna()
                & (subset["score_num"] >= 0)
            ]["score_num"]
            n = len(scored)
            row[f"{label}_scored_n"] = n
            row[f"{label}_median_score"] = (
                float(scored.median()) if n >= SUPPRESSION_N else float("nan")
            )
            row[f"{label}_median_suppressed"] = "n<30" if n < SUPPRESSION_N else ""
        labels = [_grade_label(v) for v in subset["grade"]]
        counts = Counter(labels)
        graded = int(sum(counts[g] for g in GRADED))
        total = len(subset)
        pending = int(total - graded)
        row["graded_inspections"] = graded
        row["grade_a_n"] = int(counts.get("A", 0))
        row["a_share_of_graded"] = suppressed_share(int(counts.get("A", 0)), graded)
        row["pending_ungraded_n"] = pending
        row["pending_ungraded_share"] = suppressed_share(pending, total)
        rows.append(row)
    return pd.DataFrame(rows)


def validation_rows(
    dimension: str,
    exact_counts: dict[str, int],
    sample_counts: dict[str, int],
    exact_total: int,
    sample_total: int,
) -> list[dict[str, Any]]:
    """Citation-row share comparison, sample vs exact, for one dimension."""
    rows: list[dict[str, Any]] = []
    for group in sorted(set(exact_counts) | set(sample_counts)):
        exact_n = int(exact_counts.get(group, 0))
        sample_n = int(sample_counts.get(group, 0))
        exact_share = exact_n / exact_total if exact_total else float("nan")
        sample_share = sample_n / sample_total if sample_total else float("nan")
        diff_pp = (sample_share - exact_share) * 100.0
        rows.append(
            {
                "dimension": dimension,
                "group": group,
                "exact_n": exact_n,
                "exact_share": exact_share,
                "sample_n": sample_n,
                "sample_share": sample_share,
                "diff_pp": diff_pp,
                "abs_diff_pp": abs(diff_pp),
            }
        )
    return rows


def max_abs_diff_pp(validation: pd.DataFrame) -> float:
    """Maximum absolute sample-vs-exact share difference, percentage points."""
    if validation.empty:
        return float("nan")
    return float(validation["abs_diff_pp"].max())


def grade_score_mismatches(inspections: pd.DataFrame) -> int:
    """Graded A/B/C inspections whose score band disagrees with the grade."""
    band_for_grade = {"A": "0-13", "B": "14-27", "C": "28+"}
    mismatches = 0
    for grade, score in zip(inspections["grade"], inspections["score"], strict=True):
        if grade in band_for_grade:
            band = score_band(score)
            if band is not None and band != band_for_grade[str(grade)]:
                mismatches += 1
    return int(mismatches)


def unexpected_grades(inspections: pd.DataFrame) -> int:
    """Sample inspections with a grade outside A/B/C/Z/P/N/null."""
    labels = [_grade_label(v) for v in inspections["grade"]]
    return int(sum(1 for label in labels if label not in GRADE_ORDER))


def safe_divide(numerator: float, denominator: float) -> float:
    """Division returning NaN on a zero denominator."""
    if denominator == 0:
        return float("nan")
    return float(numerator) / float(denominator)


def as_float_array(values: pd.Series) -> np.ndarray:
    """Numeric numpy array from a series (NaN for non-numeric)."""
    result: np.ndarray = pd.to_numeric(values, errors="coerce").to_numpy(dtype=float)
    return result
