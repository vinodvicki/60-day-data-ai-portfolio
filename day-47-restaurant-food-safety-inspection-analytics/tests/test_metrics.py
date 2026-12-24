"""Metric definition tests on synthetic fixtures (plan.md section 7)."""

from __future__ import annotations

import math
from typing import Any

import pandas as pd
import pytest
from conftest import make_sample

from src import metrics


def inspections_from(rows: list[dict[str, Any]]) -> pd.DataFrame:
    frame, _conflicts = metrics.derive_inspections(make_sample(rows))
    return frame


def test_type_group_mapping() -> None:
    assert (
        metrics.inspection_type_group("Cycle Inspection / Initial Inspection")
        == "cycle_initial"
    )
    assert (
        metrics.inspection_type_group("Cycle Inspection / Initial") == "cycle_initial"
    )
    assert (
        metrics.inspection_type_group("Cycle Inspection / Re-inspection")
        == "cycle_reinspection"
    )
    assert (
        metrics.inspection_type_group("Pre-permit (Operational) / Initial Inspection")
        == "prepermit_initial"
    )
    assert (
        metrics.inspection_type_group("Pre-permit (Non-operational) / Re-inspection")
        == "prepermit_reinspection"
    )
    assert (
        metrics.inspection_type_group(
            "Administrative Miscellaneous / Initial Inspection"
        )
        == "other"
    )
    assert (
        metrics.inspection_type_group("Smoke-Free Air Act / Initial Inspection")
        == "other"
    )
    assert metrics.inspection_type_group(None) == "other"
    assert metrics.inspection_type_group("") == "other"


def test_action_mapping() -> None:
    assert (
        metrics.action_category("Violations were cited in the following area(s).")
        == "violations_cited"
    )
    assert (
        metrics.action_category("Establishment Closed by DOHMH. Violations...")
        == "closed_by_dohmh"
    )
    assert (
        metrics.action_category(
            "No violations were recorded at the time of this inspection."
        )
        == "no_violations"
    )
    assert metrics.action_category("Establishment re-opened by DOHMH") == "reopened"
    assert metrics.action_category("Establishment re-closed by DOHMH") == "reclosed"
    assert metrics.action_category(None) == "other"
    assert metrics.action_category("Something else") == "other"


def test_inspection_grain_multi_type_same_day() -> None:
    frame = inspections_from(
        [
            {"violation_code": "06C"},
            {
                "inspection_type": "Smoke-Free Air Act / Initial Inspection",
                "violation_code": "22A",
                "critical_flag": "Not Critical",
                "score": None,
            },
        ]
    )
    assert len(frame) == 2  # same CAMIS+date, two types = two inspections


def test_no_violation_and_code_null_coexistence() -> None:
    frame = inspections_from(
        [
            {
                "violation_code": None,
                "critical_flag": "Not Applicable",
                "action_category": "no_violations",
                "score": 0.0,
                "grade": "A",
            },
            {
                "camis": "50000020",
                "violation_code": None,
                "critical_flag": "Not Applicable",
            },
            {
                "camis": "50000020",
                "violation_code": "10F",
                "critical_flag": "Not Critical",
            },
        ]
    )
    by_camis = {row.camis: row for row in frame.itertuples()}
    assert bool(by_camis["50000010"].is_no_violation)
    assert int(by_camis["50000010"].n_citation_rows) == 0
    assert not bool(by_camis["50000020"].is_no_violation)
    assert int(by_camis["50000020"].n_citation_rows) == 1


def test_field_conflict_counting_and_deterministic_pick() -> None:
    sample = make_sample(
        [
            {"score": 20.0, "grade": "B", "boro": "Queens"},
            {"score": 20.0, "grade": "C", "boro": "Brooklyn", "violation_code": "10F"},
            {"score": 30.0, "grade": "C", "boro": "Brooklyn", "violation_code": "08A"},
        ]
    )
    frame, conflicts = metrics.derive_inspections(sample)
    assert conflicts["score"] == 1
    assert conflicts["grade"] == 1
    assert conflicts["boro"] == 1
    row = frame.iloc[0]
    assert float(row["score"]) == 20.0  # most frequent
    assert row["grade"] == "C"  # most frequent
    assert row["boro"] == "Brooklyn"
    assert bool(row["has_field_conflict"])


def test_duplicate_counting_kept() -> None:
    sample = make_sample([{}, {}, {"violation_code": "10F"}, {"violation_code": None}])
    groups, extra = metrics.duplicate_stats(sample)
    assert groups == 1
    assert extra == 1
    frame, _ = metrics.derive_inspections(sample)
    assert int(frame.iloc[0]["n_citation_rows"]) == 3  # duplicates kept


def test_grade_shares_denominators() -> None:
    rows = (
        [{"camis": f"500000{i}0", "grade": "A", "score": 5.0} for i in range(1, 4)]
        + [{"camis": "50000040", "grade": "B", "score": 20.0}]
        + [{"camis": "50000050", "grade": "Z", "score": 20.0}]
        + [{"camis": "50000060", "grade": None, "score": 20.0}]
    )
    dist = metrics.grade_distribution(inspections_from(rows))
    overall = dist[dist["inspection_type_group"] == "overall"].set_index("grade")
    assert int(overall.loc["A", "denominator_all"]) == 6
    assert int(overall.loc["A", "denominator_graded"]) == 4
    assert float(overall.loc["A", "share_of_graded"]) == pytest.approx(0.75)
    assert float(overall.loc["Z", "share_of_all"]) == pytest.approx(1 / 6)
    assert math.isnan(float(overall.loc["Z", "share_of_graded"]))
    assert int(overall.loc["null", "inspections"]) == 1


def test_score_bands_median_negative_exclusion() -> None:
    rows = [
        {"camis": f"500000{i}0", "score": score}
        for i, score in enumerate([0.0, 13.0, 14.0, 27.0, 28.0, -5.0, None], 1)
    ]
    dist = metrics.score_distribution(inspections_from(rows))
    overall = dist[dist["inspection_type_group"] == "overall"].iloc[0]
    assert int(overall["denominator_bands"]) == 5
    assert int(overall["negative_scores"]) == 1
    assert int(overall["unscored_inspections"]) == 1
    assert float(overall["median_score"]) == pytest.approx(14.0)
    assert float(overall["band_0_13_share"]) == pytest.approx(0.4)
    assert metrics.score_band(-1) is None
    assert metrics.score_band(None) is None


def test_critical_inspection_grain_denominator() -> None:
    rows: list[dict[str, Any]] = [
        {"camis": "50000010", "critical_flag": "Critical"},
        {"camis": "50000020", "critical_flag": "Not Critical", "violation_code": "10F"},
        {
            "camis": "50000030",
            "violation_code": None,
            "critical_flag": "Not Applicable",
        },
    ]
    result = metrics.critical_inspection_rows(inspections_from(rows))
    overall = next(r for r in result if r["slice_type"] == "overall")
    assert overall["grain"] == "inspection_sample"
    assert overall["denominator"] == 2  # coded inspections only
    assert overall["critical_share"] == pytest.approx(0.5)
    assert overall["not_applicable_n"] == 1


def test_repeat_distinct_inspection_rule_and_strata() -> None:
    rows = [
        # Establishment 1: same code twice in ONE inspection -> no repeat.
        {"camis": "50000010", "inspection_date": "2025-03-01"},
        {"camis": "50000010", "inspection_date": "2025-03-01"},
        {
            "camis": "50000010",
            "inspection_date": "2025-09-01",
            "violation_code": "10F",
            "critical_flag": "Not Critical",
        },
        # Establishment 2: same code in two inspections -> repeat.
        {"camis": "50000020", "inspection_date": "2025-03-01"},
        {"camis": "50000020", "inspection_date": "2025-09-01"},
        # Establishment 3: one inspection only -> outside denominator.
        {"camis": "50000030", "inspection_date": "2025-03-01"},
    ]
    sample = make_sample(rows)
    inspections, _ = metrics.derive_inspections(sample)
    summary, by_code = metrics.repeat_analysis(sample, inspections)
    pooled = summary[
        (summary["scope"] == "all_types") & (summary["stratum"] == "all_ge2")
    ].iloc[0]
    assert int(pooled["establishments_denominator"]) == 2
    assert int(pooled["establishments_with_repeat"]) == 1
    assert float(pooled["repeat_share"]) == pytest.approx(0.5)
    stratum2 = summary[
        (summary["scope"] == "all_types") & (summary["stratum"] == "2")
    ].iloc[0]
    assert int(stratum2["establishments_denominator"]) == 2
    code = by_code[by_code["violation_code"] == "06C"].iloc[0]
    assert int(code["sample_establishments_with_code"]) == 3
    assert int(code["sample_establishments_repeat"]) == 1
    assert code["suppression_flag"] == "n<30"  # rate withheld below 30
    assert math.isnan(float(code["repeat_rate"]))


def test_repeat_per_code_threshold_30() -> None:
    rows = []
    for i in range(30):
        camis = f"5000{i:03d}0"
        rows.append({"camis": camis, "inspection_date": "2025-03-01"})
        rows.append({"camis": camis, "inspection_date": "2025-09-01"})
    sample = make_sample(rows)
    inspections, _ = metrics.derive_inspections(sample)
    _summary, by_code = metrics.repeat_analysis(sample, inspections)
    code = by_code[by_code["violation_code"] == "06C"].iloc[0]
    assert int(code["sample_establishments_with_code"]) == 30
    assert float(code["repeat_rate"]) == pytest.approx(1.0)
    assert code["suppression_flag"] == ""


def _cycle_rows() -> list[dict[str, Any]]:
    initial = "Cycle Inspection / Initial Inspection"
    reinspection = "Cycle Inspection / Re-inspection"
    return [
        # Poor initial paired at 30 days.
        {
            "camis": "50000010",
            "inspection_date": "2026-10-01",
            "inspection_type": initial,
            "score": 20.0,
        },
        {
            "camis": "50000010",
            "inspection_date": "2026-10-31",
            "inspection_type": reinspection,
            "score": 10.0,
            "grade": "A",
        },
        # Poor initial, next initial comes before any re-inspection.
        {
            "camis": "50000020",
            "inspection_date": "2025-03-01",
            "inspection_type": initial,
            "score": 30.0,
        },
        {
            "camis": "50000020",
            "inspection_date": "2025-06-01",
            "inspection_type": initial,
            "score": 5.0,
            "grade": "A",
        },
        {
            "camis": "50000020",
            "inspection_date": "2025-07-01",
            "inspection_type": reinspection,
            "score": 10.0,
            "grade": "A",
        },
        # Poor initial with same-day re-inspection only -> censored.
        {
            "camis": "50000030",
            "inspection_date": "2025-03-01",
            "inspection_type": initial,
            "score": 30.0,
        },
        {
            "camis": "50000030",
            "inspection_date": "2025-03-01",
            "inspection_type": reinspection,
            "score": 10.0,
            "grade": "A",
        },
        # A-earning initial with next initial 365 days later.
        {
            "camis": "50000040",
            "inspection_date": "2025-11-30",
            "inspection_type": initial,
            "score": 5.0,
            "grade": "A",
        },
        {
            "camis": "50000040",
            "inspection_date": "2026-11-30",
            "inspection_type": initial,
            "score": 5.0,
            "grade": "A",
        },
    ]


def test_reinspection_pairing_and_subsets() -> None:
    intervals, stats = metrics.reinspection_intervals(inspections_from(_cycle_rows()))
    poor60 = intervals[
        (intervals["cohort"] == "poor_initial_ge14")
        & (intervals["subset"] == "initial_le_2026_10_01")
    ].iloc[0]
    # Initials on/before 2026-10-01 (boundary inclusive): all three.
    assert int(poor60["index_inspections"]) == 3
    assert int(poor60["observed_pairs"]) == 1
    assert int(poor60["censored_n"]) == 2
    assert int(poor60["within_30d_n"]) == 1
    assert float(poor60["within_60d_share"]) == pytest.approx(1 / 3)
    assert float(poor60["median_days"]) == pytest.approx(30.0)
    assert stats["same_day_initial_reinspection"] == 1
    a_row = intervals[
        (intervals["cohort"] == "a_initial_0_13")
        & (intervals["subset"] == "initial_le_2025_11_30")
    ].iloc[0]
    # A initials <=2025-11-30: 50000020 second initial + 50000040 first.
    assert int(a_row["index_inspections"]) == 2
    assert int(a_row["within_365d_n"]) == 1


def test_closures_share_denominator_and_suppression() -> None:
    rows = [
        {"camis": f"5000{i:03d}0", "action_category": "closed_by_dohmh"}
        for i in range(10)
    ] + [
        {"camis": f"5001{i:03d}0", "action_category": "violations_cited"}
        for i in range(30)
    ]
    summary = metrics.closures_summary(inspections_from(rows))
    overall = summary[summary["slice_type"] == "overall"].iloc[0]
    assert int(overall["sample_inspections"]) == 40
    assert float(overall["closure_action_share"]) == pytest.approx(0.25)
    small = metrics.closures_summary(inspections_from(rows[:5]))
    small_overall = small[small["slice_type"] == "overall"].iloc[0]
    assert math.isnan(float(small_overall["closure_action_share"]))
    assert small_overall["suppression_flag"] == "n<30"


def test_boro_zero_and_null_categories() -> None:
    assert metrics.display_boro("0") == "Unknown (coded 0)"
    assert metrics.display_boro(None) == "Unknown (null)"
    assert metrics.display_boro("") == "Unknown (null)"
    assert metrics.display_boro("Queens") == "Queens"
    assert metrics.display_unknown(None) == "Unknown (null)"


def test_suppression_and_se_floor() -> None:
    assert math.isnan(metrics.suppressed_share(5, 29))
    assert metrics.suppressed_share(15, 30) == pytest.approx(0.5)
    assert metrics.binomial_se(0.5, 100) == pytest.approx(0.05)
    assert math.isnan(metrics.binomial_se(0.5, 0))


def test_validation_max_diff() -> None:
    rows = metrics.validation_rows(
        "borough",
        {"Queens": 50, "Bronx": 50},
        {"Queens": 40, "Bronx": 60},
        100,
        100,
    )
    frame = pd.DataFrame(rows)
    assert metrics.max_abs_diff_pp(frame) == pytest.approx(10.0)
    queens = frame[frame["group"] == "Queens"].iloc[0]
    assert float(queens["diff_pp"]) == pytest.approx(-10.0)


def test_grade_score_mismatch_and_unexpected() -> None:
    rows = [
        {"camis": "50000010", "grade": "B", "score": 7.0},  # mismatch
        {"camis": "50000020", "grade": "A", "score": 7.0},
        {"camis": "50000030", "grade": "Q", "score": 7.0},
    ]
    frame = inspections_from(rows)
    assert metrics.grade_score_mismatches(frame) == 1
    assert metrics.unexpected_grades(frame) == 1
    dist = metrics.grade_distribution(frame)
    assert "Q" in set(dist["grade"])


def test_group_sample_metrics_suppression() -> None:
    rows = [
        {"camis": f"5000{i:03d}0", "boro": "Queens", "score": 10.0, "grade": "A"}
        for i in range(10)
    ]
    result = metrics.group_sample_metrics(
        inspections_from(rows), "boro", metrics.display_boro
    )
    queens = result.iloc[0]
    assert int(queens["cycle_initial_scored_n"]) == 10
    assert math.isnan(float(queens["cycle_initial_median_score"]))
    assert queens["cycle_initial_median_suppressed"] == "n<30"
    assert math.isnan(float(queens["a_share_of_graded"]))
