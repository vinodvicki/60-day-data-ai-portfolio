"""Chart tests: five PNGs from fixture processed CSVs."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from src import make_charts

EXPECTED = [
    "01_monthly_trend.png",
    "02_grade_score_by_inspection_type.png",
    "03_critical_violations.png",
    "04_repeat_violations.png",
    "05_reinspection_and_closures.png",
]


def _fixture_processed(directory: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(
        {
            "month": ["2025-01", "2025-02"],
            "citation_rows": [100, 120],
            "distinct_camis": [30, 35],
            "citations_per_camis": [3.333333, 3.428571],
            "trailing_3m_mean_rows": [100.0, 110.0],
            "sample_inspections": [10, 12],
        }
    ).to_csv(directory / "monthly_trend.csv", index=False)
    groups = [
        "cycle_initial",
        "cycle_reinspection",
        "prepermit_initial",
        "prepermit_reinspection",
        "other",
    ]
    grade_rows = []
    for group in groups:
        for grade, share in [
            ("A", 0.5),
            ("B", 0.1),
            ("C", 0.05),
            ("Z", 0.05),
            ("P", 0.0),
            ("N", 0.05),
            ("null", 0.25),
        ]:
            grade_rows.append(
                {
                    "inspection_type_group": group,
                    "grade": grade,
                    "inspections": int(share * 100),
                    "denominator_all": 100,
                    "share_of_all": share,
                    "denominator_graded": 65,
                    "share_of_graded": share,
                }
            )
    pd.DataFrame(grade_rows).to_csv(directory / "grade_distribution.csv", index=False)
    pd.DataFrame(
        {
            "inspection_type_group": ["cycle_initial", "cycle_reinspection"],
            "denominator_bands": [100, 80],
            "median_score": [13.0, 12.0],
            "band_0_13_share": [0.6, 0.65],
            "band_14_27_share": [0.25, 0.2],
            "band_28_plus_share": [0.15, 0.15],
        }
    ).to_csv(directory / "score_distribution.csv", index=False)
    pd.DataFrame(
        {
            "grain": ["citation_exact"] * 3,
            "slice_type": ["overall", "month", "month"],
            "slice": ["overall", "2025-01", "2025-02"],
            "critical_n": [55, 27, 28],
            "not_critical_n": [45, 23, 22],
            "not_applicable_n": [3, 1, 2],
            "denominator": [100, 50, 50],
            "critical_share": [0.55, 0.54, 0.56],
        }
    ).to_csv(directory / "critical_summary.csv", index=False)
    pd.DataFrame(
        {
            "rank": [1, 2],
            "violation_code": ["10F", "06C"],
            "violation_description": ["Surface not clean", "Food not protected"],
            "citation_rows": [60, 40],
            "share_of_window_rows": [0.6, 0.4],
            "modal_critical_flag": ["Not Critical", "Critical"],
        }
    ).to_csv(directory / "violation_summary.csv", index=False)
    pd.DataFrame(
        {
            "scope": ["all_types"] * 3,
            "stratum": ["2", "3", "4+"],
            "establishments_denominator": [100, 50, 25],
            "establishments_with_repeat": [55, 40, 23],
            "repeat_share": [0.55, 0.8, 0.92],
        }
    ).to_csv(directory / "repeat_summary.csv", index=False)
    pd.DataFrame(
        {
            "violation_code": ["08A", "10F"],
            "sample_establishments_with_code": [100, 90],
            "sample_establishments_repeat": [33, 28],
            "repeat_rate": [0.33, 0.31],
        }
    ).to_csv(directory / "repeat_by_code.csv", index=False)
    pd.DataFrame(
        {
            "cohort": ["poor_initial_ge14"],
            "subset": ["initial_le_2026_10_01"],
            "index_inspections": [100],
            "observed_pairs": [75],
            "censored_n": [25],
            "within_30d_n": [7],
            "within_30d_share": [0.07],
            "within_60d_n": [28],
            "within_60d_share": [0.28],
            "days_le7_n": [0],
            "days_8_14_n": [2],
            "days_15_30_n": [5],
            "days_31_60_n": [21],
            "days_61_90_n": [11],
            "days_91_plus_n": [36],
        }
    ).to_csv(directory / "reinspection_intervals.csv", index=False)
    pd.DataFrame(
        {
            "slice_type": ["month", "month"],
            "month": ["2025-01", "2025-02"],
            "inspection_type_group": ["all", "all"],
            "sample_inspections": [100, 110],
            "closed_by_dohmh_n": [2, 3],
            "reclosed_n": [0, 1],
            "reopened_n": [1, 2],
            "closure_action_n": [3, 6],
            "closure_action_share": [0.03, 0.054545],
            "suppression_flag": ["", ""],
        }
    ).to_csv(directory / "closures_summary.csv", index=False)
    return directory


def test_five_charts_from_fixtures(tmp_path: Path) -> None:
    processed = _fixture_processed(tmp_path / "processed")
    out = tmp_path / "charts"
    paths = make_charts.make_all_charts(processed, out, label="2026-12-24")
    assert [path.name for path in paths] == EXPECTED
    for path in paths:
        assert path.exists() and path.stat().st_size > 0
        assert path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
