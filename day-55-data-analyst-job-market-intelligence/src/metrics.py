"""Pure metric/table builders over posting DataFrames (plan sections
4.4-4.7 and 6.1). Every share carries a Wilson 95% interval and its
denominator; thin cells (scope n < 10) are counts + intervals only.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd

try:
    from src.lexicon import LexiconEntry, ProfileEntry
    from src.roles import ROLE_ORDER, ROLE_TO_SCOPE, SCOPE_LABELS, SCOPE_ORDER
except ImportError:  # pragma: no cover - bare-import fallback
    from lexicon import LexiconEntry, ProfileEntry  # type: ignore[no-redef]
    from roles import (  # type: ignore[no-redef]
        ROLE_ORDER,
        ROLE_TO_SCOPE,
        SCOPE_LABELS,
        SCOPE_ORDER,
    )

WILSON_Z = 1.959963984540054

REGION_TOKENS: frozenset[str] = frozenset(
    {"Europe", "APAC", "EMEA", "LATAM", "Americas", "Worldwide"}
)

_GEO_ALIASES: dict[str, str] = {
    "usa": "USA",
    "us": "USA",
    "united states": "USA",
    "united states of america": "USA",
    "uk": "UK",
    "united kingdom": "UK",
    "great britain": "UK",
    "worldwide": "Worldwide",
    "global": "Worldwide",
    "anywhere": "Worldwide",
    "remote": "Worldwide",
    "europe": "Europe",
    "apac": "APAC",
    "emea": "EMEA",
    "latam": "LATAM",
    "americas": "Americas",
}


def wilson_interval(k: int, n: int) -> tuple[float | None, float | None, float | None]:
    """Wilson 95% score interval: (share, low, high); blank when n=0."""
    if n <= 0:
        return (None, None, None)
    share = k / n
    z2 = WILSON_Z * WILSON_Z
    denominator = 1.0 + z2 / n
    centre = (share + z2 / (2 * n)) / denominator
    margin = (
        WILSON_Z * math.sqrt(share * (1 - share) / n + z2 / (4 * n * n)) / denominator
    )
    low = 0.0 if k == 0 else max(0.0, centre - margin)
    high = 1.0 if k == n else min(1.0, centre + margin)
    return (share, low, high)


def thin_small_status(n: int) -> tuple[bool, bool, str]:
    """(thin, small, status) per plan section 4.7 thresholds."""
    if n <= 0:
        return (False, False, "no_postings")
    if n < 10:
        return (True, False, "thin")
    if n < 20:
        return (False, True, "small")
    return (False, False, "ok")


def normalize_geo_tokens(raw: str | None) -> list[str]:
    """Split jobGeo into deduped eligibility tokens (multi-label)."""
    if raw is None or not str(raw).strip():
        return ["Unknown"]
    tokens: list[str] = []
    for part in str(raw).split(","):
        token = " ".join(part.split())
        if not token:
            continue
        normalised = _GEO_ALIASES.get(token.lower(), token.title())
        # Preserve given casing for acronyms title() would mangle only
        # when the alias map does not cover them (e.g. "UAE" -> "Uae"
        # is avoided by keeping all-caps tokens as given).
        if token.isupper() and len(token) <= 4:
            normalised = _GEO_ALIASES.get(token.lower(), token)
        if normalised not in tokens:
            tokens.append(normalised)
    return tokens or ["Unknown"]


def salary_flags(
    salary_min: float | None, salary_max: float | None
) -> tuple[bool, bool]:
    """(disclosed, complete) per plan section 4.5 validity rules."""
    disclosed = (salary_min is not None and salary_min > 0) or (
        salary_max is not None and salary_max > 0
    )
    complete = (
        salary_min is not None
        and salary_max is not None
        and salary_min > 0
        and salary_max > 0
        and salary_max >= salary_min
    )
    return (bool(disclosed), bool(complete))


def scope_mask(postings: pd.DataFrame, scope: str) -> pd.Series:
    """Boolean mask selecting a scope's postings from the S2 frame."""
    if scope == "universe":
        return pd.Series(True, index=postings.index)
    if scope == "analyst_family":
        return postings["is_analyst_family"].astype(bool)
    role = next(role for role, name in ROLE_TO_SCOPE.items() if name == scope)
    return postings["role"] == role


def _skill_scope_mask(posting_skills: pd.DataFrame, scope: str) -> pd.Series:
    if scope == "universe":
        return pd.Series(True, index=posting_skills.index)
    if scope == "analyst_family":
        return posting_skills["is_analyst_family"].astype(bool)
    role = next(role for role, name in ROLE_TO_SCOPE.items() if name == scope)
    return posting_skills["role"] == role


def build_role_summary(postings: pd.DataFrame) -> pd.DataFrame:
    """10 rows always: 8 roles (priority order), family, universe."""
    universe_n = len(postings)
    scopes = [ROLE_TO_SCOPE[role] for role in ROLE_ORDER] + [
        "analyst_family",
        "universe",
    ]
    rows: list[dict[str, Any]] = []
    for scope in scopes:
        subset = postings[scope_mask(postings, scope)]
        n = len(subset)
        share, low, high = wilson_interval(n, universe_n)
        disclosed = int(subset["salary_disclosed"].astype(bool).sum())
        rate, rate_low, rate_high = wilson_interval(disclosed, n)
        thin, small, status = thin_small_status(n)
        rows.append(
            {
                "scope": scope,
                "scope_label": SCOPE_LABELS[scope],
                "n_postings": n,
                "share_of_universe": share,
                "share_ci_low": low,
                "share_ci_high": high,
                "n_skill_denominator": int(
                    subset["in_skill_denominator"].astype(bool).sum()
                ),
                "n_salary_disclosed": disclosed,
                "salary_disclosure_rate": rate,
                "disclosure_ci_low": rate_low,
                "disclosure_ci_high": rate_high,
                "n_senior_or_director": int(
                    subset["level_group"].isin(["Senior", "Director"]).sum()
                ),
                "thin": thin,
                "small": small,
                "status": status,
            }
        )
    return pd.DataFrame(rows)


def build_skill_summary(
    postings: pd.DataFrame,
    posting_skills: pd.DataFrame,
    lexicon: list[LexiconEntry],
) -> pd.DataFrame:
    """300 rows: 30 skills x 10 scopes, stable sort per plan 6.1."""
    rows: list[dict[str, Any]] = []
    for scope in SCOPE_ORDER:
        denominator = int(
            postings.loc[scope_mask(postings, scope), "in_skill_denominator"]
            .astype(bool)
            .sum()
        )
        scoped = posting_skills[_skill_scope_mask(posting_skills, scope)]
        mentions_by_skill = scoped.groupby("skill")["mentioned"].sum().to_dict()
        thin, small, status = thin_small_status(denominator)
        scope_rows: list[dict[str, Any]] = []
        for entry in lexicon:
            mentions = int(mentions_by_skill.get(entry.skill, 0))
            share, low, high = wilson_interval(mentions, denominator)
            scope_rows.append(
                {
                    "scope": scope,
                    "skill_order": entry.skill_order,
                    "skill": entry.skill,
                    "category": entry.category,
                    "mentions": mentions,
                    "denominator": denominator,
                    "share": share,
                    "ci_low": low,
                    "ci_high": high,
                    "thin": thin,
                    "small": small,
                    "status": status,
                }
            )
        scope_rows.sort(
            key=lambda row: (
                row["share"] is None,
                -(row["share"] or 0.0),
                -row["mentions"],
                row["skill"],
            )
        )
        rows.extend(scope_rows)
    return pd.DataFrame(rows)


def build_cooccurrence(
    posting_skills: pd.DataFrame, lexicon: list[LexiconEntry]
) -> pd.DataFrame:
    """All 435 universe skill pairs with Jaccard (descriptive only)."""
    skills = [entry.skill for entry in lexicon]
    denominator = int(posting_skills["posting_id"].nunique())
    mentioned: dict[str, set[Any]] = {}
    for skill in skills:
        subset = posting_skills[
            (posting_skills["skill"] == skill) & (posting_skills["mentioned"] == 1)
        ]
        mentioned[skill] = set(subset["posting_id"].tolist())
    rows: list[dict[str, Any]] = []
    for index_a, skill_a in enumerate(skills):
        for skill_b in skills[index_a + 1 :]:
            both = len(mentioned[skill_a] & mentioned[skill_b])
            union = len(mentioned[skill_a] | mentioned[skill_b])
            rows.append(
                {
                    "skill_a": skill_a,
                    "skill_b": skill_b,
                    "mentions_a": len(mentioned[skill_a]),
                    "mentions_b": len(mentioned[skill_b]),
                    "both": both,
                    "denominator": denominator,
                    "jaccard": (both / union) if union else 0.0,
                }
            )
    rows.sort(key=lambda row: (-row["both"], row["skill_a"], row["skill_b"]))
    return pd.DataFrame(rows)


def build_geo_summary(postings: pd.DataFrame) -> pd.DataFrame:
    """One row per eligibility token; shares may sum to >100%."""
    denominator = len(postings)
    counts: dict[str, int] = {}
    for tokens in postings["geo_tokens"].tolist():
        for token in str(tokens).split(";"):
            if token:
                counts[token] = counts.get(token, 0) + 1
    thin, small, _status = thin_small_status(denominator)
    rows: list[dict[str, Any]] = []
    for token, n in counts.items():
        share, low, high = wilson_interval(n, denominator)
        rows.append(
            {
                "geo_token": token,
                "n_postings": n,
                "denominator": denominator,
                "share": share,
                "ci_low": low,
                "ci_high": high,
                "is_region_token": token in REGION_TOKENS,
                "thin": thin,
                "small": small,
            }
        )
    rows.sort(key=lambda row: (-row["n_postings"], row["geo_token"]))
    return pd.DataFrame(rows)


def _quantile(values: list[float], q: float) -> float:
    return float(np.quantile(np.array(values, dtype=float), q, method="linear"))


def build_salary_summary(postings: pd.DataFrame) -> pd.DataFrame:
    """Currency x period counts + USD-yearly stats (suppressed n<8)."""
    rows: list[dict[str, Any]] = []
    disclosed = postings[postings["salary_disclosed"].astype(bool)]
    groups: dict[tuple[str, str], pd.DataFrame] = {}
    for (currency, period), subset in disclosed.groupby(
        ["salary_currency", "salary_period"], dropna=False
    ):
        groups[(str(currency), str(period))] = subset
    currency_rows: list[dict[str, Any]] = []
    for (currency, period), subset in groups.items():
        currency_rows.append(
            {
                "row_type": "currency_period",
                "scope": "",
                "currency": currency,
                "period": period,
                "n_disclosed": len(subset),
                "n_complete": int(subset["salary_complete"].astype(bool).sum()),
                "median_midpoint": None,
                "q1_midpoint": None,
                "q3_midpoint": None,
                "iqr_midpoint": None,
                "min_midpoint": None,
                "max_midpoint": None,
                "median_min": None,
                "median_max": None,
                "status": "ok",
            }
        )
    currency_rows.sort(
        key=lambda row: (-row["n_disclosed"], row["currency"], row["period"])
    )
    rows.extend(currency_rows)

    scopes = ["universe", "analyst_family"] + [
        ROLE_TO_SCOPE[role] for role in ROLE_ORDER
    ]
    for scope in scopes:
        subset = postings[scope_mask(postings, scope)]
        usd = subset[
            subset["salary_complete"].astype(bool)
            & (subset["salary_currency"] == "USD")
            & (subset["salary_period"] == "yearly")
        ]
        n_complete = len(usd)
        n_disclosed = int(
            (
                subset["salary_disclosed"].astype(bool)
                & (subset["salary_currency"] == "USD")
                & (subset["salary_period"] == "yearly")
            ).sum()
        )
        row: dict[str, Any] = {
            "row_type": "usd_yearly_stats",
            "scope": scope,
            "currency": "USD",
            "period": "yearly",
            "n_disclosed": n_disclosed,
            "n_complete": n_complete,
            "median_midpoint": None,
            "q1_midpoint": None,
            "q3_midpoint": None,
            "iqr_midpoint": None,
            "min_midpoint": None,
            "max_midpoint": None,
            "median_min": None,
            "median_max": None,
            "status": "no_postings" if n_complete == 0 else "suppressed_thin",
        }
        if n_complete >= 8:
            mins = [float(value) for value in usd["salary_min"].tolist()]
            maxs = [float(value) for value in usd["salary_max"].tolist()]
            midpoints = [(lo + hi) / 2 for lo, hi in zip(mins, maxs, strict=True)]
            q1 = _quantile(midpoints, 0.25)
            q3 = _quantile(midpoints, 0.75)
            row.update(
                {
                    "median_midpoint": _quantile(midpoints, 0.5),
                    "q1_midpoint": q1,
                    "q3_midpoint": q3,
                    "iqr_midpoint": q3 - q1,
                    "min_midpoint": min(midpoints),
                    "max_midpoint": max(midpoints),
                    "median_min": _quantile(mins, 0.5),
                    "median_max": _quantile(maxs, 0.5),
                    "status": "ok",
                }
            )
        rows.append(row)
    return pd.DataFrame(rows)


def build_gap_briefing(
    skill_summary: pd.DataFrame,
    lexicon: list[LexiconEntry],
    profile: list[ProfileEntry],
) -> pd.DataFrame:
    """30 rows; gap set ranked by Analyst-family Wilson lower bound."""
    by_scope_skill = {
        (str(row["scope"]), str(row["skill"])): row
        for row in skill_summary.to_dict("records")
    }
    profile_by_skill = {entry.skill: entry.profile_level for entry in profile}
    rows: list[dict[str, Any]] = []
    for entry in lexicon:
        family = by_scope_skill[("analyst_family", entry.skill)]
        scientist = by_scope_skill[("data_scientist", entry.skill)]
        pooled_mentions = int(family["mentions"]) + int(scientist["mentions"])
        pooled_denominator = int(family["denominator"]) + int(scientist["denominator"])
        pooled_share, _low, _high = wilson_interval(pooled_mentions, pooled_denominator)
        thin, small, _status = thin_small_status(int(family["denominator"]))
        rows.append(
            {
                "skill_order": entry.skill_order,
                "skill": entry.skill,
                "category": entry.category,
                "profile_level": profile_by_skill[entry.skill],
                "gap_rank": None,
                "analyst_family_mentions": int(family["mentions"]),
                "analyst_family_denominator": int(family["denominator"]),
                "analyst_family_share": family["share"],
                "analyst_family_ci_low": family["ci_low"],
                "analyst_family_ci_high": family["ci_high"],
                "data_scientist_share": scientist["share"],
                "data_scientist_ci_low": scientist["ci_low"],
                "data_scientist_ci_high": scientist["ci_high"],
                "pooled_share": pooled_share,
                "pooled_denominator": pooled_denominator,
                "thin": thin,
                "small": small,
            }
        )
    gap_rows = [row for row in rows if row["profile_level"] != "have"]
    gap_rows.sort(
        key=lambda row: (
            row["analyst_family_ci_low"] is None
            or (
                isinstance(row["analyst_family_ci_low"], float)
                and math.isnan(row["analyst_family_ci_low"])
            ),
            (
                -(row["analyst_family_ci_low"] or 0.0)
                if not (
                    isinstance(row["analyst_family_ci_low"], float)
                    and math.isnan(row["analyst_family_ci_low"])
                )
                else 0.0
            ),
            (
                -(row["analyst_family_share"] or 0.0)
                if not (
                    isinstance(row["analyst_family_share"], float)
                    and math.isnan(row["analyst_family_share"])
                )
                else 0.0
            ),
            row["skill"],
        )
    )
    for rank, row in enumerate(gap_rows, start=1):
        row["gap_rank"] = rank
    rows.sort(
        key=lambda row: (
            row["gap_rank"] is None,
            row["gap_rank"] or 0,
            (
                -(row["analyst_family_share"] or 0.0)
                if not (
                    isinstance(row["analyst_family_share"], float)
                    and math.isnan(row["analyst_family_share"])
                )
                else 0.0
            ),
            row["skill"],
        )
    )
    return pd.DataFrame(rows)


# 21 API fields in brief order, for completeness rows.
API_FIELDS: list[str] = [
    "id",
    "url",
    "jobTitle",
    "companyName",
    "companySlug",
    "companyLogo",
    "jobIndustry",
    "jobType",
    "jobTypeSlugs",
    "jobLevel",
    "jobLevelSlugs",
    "jobGeo",
    "jobExcerpt",
    "jobDescription",
    "jobSlug",
    "pubDate",
    "expiryDate",
    "salaryMin",
    "salaryMax",
    "salaryCurrency",
    "salaryPeriod",
]


def build_data_quality(info: dict[str, Any]) -> pd.DataFrame:
    """Long metric table in fixed row order (plan section 6.1.9).

    ``info`` carries funnel counts, completeness counts, salary counts,
    description-char stats, publication window, and the collapsed-
    duplicate sensitivity value, all computed by the pipeline.
    """
    rows: list[tuple[str, str, str]] = [
        ("funnel_s0_raw_records", str(info["s0"]), "Records across all pages"),
        (
            "funnel_s1_duplicate_ids_dropped",
            str(info["s1_dropped"]),
            "Exact duplicate id, keep first",
        ),
        (
            "funnel_s2_excluded_missing_title",
            str(info["excluded_missing_title"]),
            "Missing or blank jobTitle",
        ),
        (
            "funnel_s2_excluded_missing_description",
            str(info["excluded_missing_description"]),
            "Missing or blank stripped description",
        ),
        ("funnel_s2_analysis_universe", str(info["s2"]), "Role geo salary denominator"),
        (
            "funnel_s3_excluded_short_description",
            str(info["excluded_short"]),
            "Stripped description under 200 chars",
        ),
        ("funnel_s3_skill_denominator", str(info["s3"]), "Skill share denominator"),
        ("unique_ids", str(info["unique_ids"]), "Distinct id in raw records"),
        (
            "unique_title_company_pairs",
            str(info["unique_title_company_pairs"]),
            "Normalised pairs in analysis universe",
        ),
        (
            "duplicate_title_company_postings",
            str(info["duplicate_title_company_postings"]),
            "Flagged, kept as separate postings",
        ),
        (
            "multi_role_titles",
            str(info["multi_role_titles"]),
            "Titles matching multiple role patterns",
        ),
    ]
    completeness: dict[str, int] = info["completeness"]
    for field in API_FIELDS:
        rows.append(
            (
                f"complete_{field}",
                str(completeness.get(field, 0)),
                "Non-empty in unique-id records",
            )
        )
    rows.extend(
        [
            (
                "salary_disclosed",
                str(info["salary_disclosed"]),
                "Min or max present positive",
            ),
            (
                "salary_complete",
                str(info["salary_complete"]),
                "Both positive, max at least min",
            ),
            (
                "salary_disclosed_incomplete_or_invalid",
                str(info["salary_disclosed"] - info["salary_complete"]),
                "Single-sided zero negative or inverted",
            ),
            (
                "description_chars_min",
                str(info["description_chars_min"]),
                "Stripped description chars, universe",
            ),
            (
                "description_chars_median",
                str(info["description_chars_median"]),
                "Stripped description chars, universe",
            ),
            (
                "description_chars_max",
                str(info["description_chars_max"]),
                "Stripped description chars, universe",
            ),
            (
                "pub_date_min_utc",
                str(info["pub_date_min"]),
                "Earliest publication, universe",
            ),
            (
                "pub_date_max_utc",
                str(info["pub_date_max"]),
                "Latest publication, universe",
            ),
            (
                "sensitivity_max_abs_share_diff_collapsed",
                f"{float(info['sensitivity']):.6f}",
                "Duplicate pairs collapsed, universe skills",
            ),
        ]
    )
    return pd.DataFrame(rows, columns=["metric", "value", "notes"])
