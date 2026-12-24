"""Exactly five matplotlib charts from processed CSVs (plan.md section 6).

Every chart is titled with the Jan 2025-Nov 2026 window, the fetch
date and its exact/sample layer; denominators are labelled on-chart;
share axes start at 0. No chart ranks restaurants, boroughs or
cuisines by safety.
"""

from __future__ import annotations

import json
import textwrap
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
PROCESSED = ROOT / "data" / "processed"
CHARTS = ROOT / "outputs" / "charts"
SOURCE_NOTE = (
    "Source: NYC Open Data, DOHMH New York City Restaurant Inspection "
    "Results (43nn-pn8j). Inspections dated Jan 2025-Nov 2026, active "
    "establishments only."
)
WINDOW = "Jan 2025-Nov 2026"


def fetch_label(root: Path = ROOT) -> str:
    """Fetch date recorded in data_source.json."""
    path = root / "data" / "data_source.json"
    if path.exists():
        source = json.loads(path.read_text())
        return str(source["fetched_at_utc"])[:10]
    return "fetch date in data/data_source.json"


def _read(processed: Path, name: str) -> pd.DataFrame:
    return pd.read_csv(processed / name, keep_default_na=False, na_values=[""])


def _save(fig: plt.Figure, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return path


def _caption(fig: plt.Figure, text: str) -> None:
    fig.text(0.01, -0.08, textwrap.fill(SOURCE_NOTE + " " + text, 150), fontsize=8)


def chart_monthly_trend(processed: Path, out: Path, label: str) -> Path:
    """01: exact monthly citation rows + distinct CAMIS (Q1)."""
    frame = _read(processed, "monthly_trend.csv")
    months = frame["month"].astype(str)
    fig, (ax_rows, ax_camis) = plt.subplots(2, 1, figsize=(11, 6.5), sharex=True)
    ax_rows.bar(months, frame["citation_rows"], color="#2c6fbb")
    ax_rows.plot(
        months,
        frame["trailing_3m_mean_rows"],
        color="#c0392b",
        linewidth=2,
        label="3-month trailing mean",
    )
    ax_rows.set_ylabel("Citation rows")
    ax_rows.set_title("Citation rows per month (exact; one row = one citation)")
    ax_rows.legend(loc="upper left", fontsize=9)
    ax_rows.set_ylim(0, float(frame["citation_rows"].max()) * 1.15)
    ax_camis.plot(
        months,
        frame["distinct_camis"],
        color="#287233",
        marker="o",
        markersize=3,
        linewidth=2,
    )
    ax_camis.set_ylabel("Distinct CAMIS")
    ax_camis.set_title("Distinct establishments inspected per month (exact)")
    ax_camis.set_ylim(0, float(frame["distinct_camis"].max()) * 1.2)
    plt.setp(ax_camis.get_xticklabels(), rotation=45, ha="right", fontsize=8)
    fig.suptitle(
        f"Inspection volume trend — {WINDOW}, extract as of {label} "
        "(exact, full window)",
        fontsize=12,
    )
    _caption(
        fig,
        "Rising counts partly reflect rolling active-only coverage and "
        "outcome-dependent re-inspection, not necessarily more "
        "restaurants or worse conditions. December 2026 excluded "
        "(incomplete month).",
    )
    fig.tight_layout()
    return _save(fig, out / "01_monthly_trend.png")


def chart_grade_score(processed: Path, out: Path, label: str) -> Path:
    """02: sample grade mix by type group + score bands (Q2)."""
    grades = _read(processed, "grade_distribution.csv")
    scores = _read(processed, "score_distribution.csv")
    groups = [
        "cycle_initial",
        "cycle_reinspection",
        "prepermit_initial",
        "prepermit_reinspection",
        "other",
    ]
    group_labels = {
        "cycle_initial": "Cycle\nInitial",
        "cycle_reinspection": "Cycle\nRe-inspection",
        "prepermit_initial": "Pre-permit\nInitial",
        "prepermit_reinspection": "Pre-permit\nRe-inspection",
        "other": "Other\ntypes",
    }
    grade_colors = {
        "A": "#287233",
        "B": "#e6a817",
        "C": "#c0392b",
        "Z": "#7d3c98",
        "P": "#b07cc6",
        "N": "#5d6d7e",
        "null": "#d5d8dc",
    }
    fig, (ax_grade, ax_band) = plt.subplots(1, 2, figsize=(11, 6.5))
    bottoms = [0.0] * len(groups)
    for grade in ["A", "B", "C", "Z", "P", "N", "null"]:
        shares: list[float] = []
        for group in groups:
            match = grades[
                (grades["inspection_type_group"] == group) & (grades["grade"] == grade)
            ]
            shares.append(
                float(match["share_of_all"].iloc[0]) * 100 if len(match) else 0.0
            )
        ax_grade.bar(
            [group_labels[g] for g in groups],
            shares,
            bottom=bottoms,
            color=grade_colors[grade],
            label="null (ungraded)" if grade == "null" else grade,
        )
        bottoms = [b + s for b, s in zip(bottoms, shares, strict=True)]
    for idx, group in enumerate(groups):
        match = grades[grades["inspection_type_group"] == group]
        total = int(match["denominator_all"].iloc[0]) if len(match) else 0
        ax_grade.annotate(f"n={total:,}", (idx, 101), ha="center", fontsize=8)
    ax_grade.set_ylim(0, 112)
    ax_grade.set_ylabel("% of sample inspections in group")
    ax_grade.set_title("Grade mix by inspection type group")
    ax_grade.legend(ncol=4, fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.14))

    band_groups = ["cycle_initial", "cycle_reinspection"]
    band_labels = ["Cycle Initial", "Cycle Re-inspection"]
    band_specs = [
        ("band_0_13_share", "0-13", "#287233"),
        ("band_14_27_share", "14-27", "#e6a817"),
        ("band_28_plus_share", "28+", "#c0392b"),
    ]
    bottoms = [0.0, 0.0]
    for column, band_label, color in band_specs:
        shares = []
        for group in band_groups:
            match = scores[scores["inspection_type_group"] == group]
            shares.append(float(match[column].iloc[0]) * 100 if len(match) else 0.0)
        ax_band.bar(band_labels, shares, bottom=bottoms, color=color, label=band_label)
        for idx, (share, bottom) in enumerate(zip(shares, bottoms, strict=True)):
            if share > 4:
                ax_band.annotate(
                    f"{share:.1f}%",
                    (idx, bottom + share / 2),
                    ha="center",
                    va="center",
                    fontsize=9,
                    color="white",
                )
        bottoms = [b + s for b, s in zip(bottoms, shares, strict=True)]
    for idx, group in enumerate(band_groups):
        match = scores[scores["inspection_type_group"] == group]
        if len(match):
            ax_band.annotate(
                f"n={int(match['denominator_bands'].iloc[0]):,} scored, "
                f"median {float(match['median_score'].iloc[0]):.0f}",
                (idx, 101),
                ha="center",
                fontsize=8,
            )
    ax_band.set_ylim(0, 112)
    ax_band.set_ylabel("% of scored sample inspections")
    ax_band.set_title("Score bands: Cycle Initial vs Re-inspection")
    ax_band.legend(
        title="Score band", fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.14)
    )
    fig.suptitle(
        f"Grades and scores by inspection type — {WINDOW}, extract as of "
        f"{label} (10% CAMIS-cluster sample, inspection grain)",
        fontsize=12,
    )
    _caption(
        fig,
        "Denominators: grade mix = all sample inspections in the group; "
        "score bands = scored inspections. Two chances at an A: B/C can "
        "only come from re-inspections; Z/P/N are Grade Pending / Not "
        "Yet Graded pending states, not grades.",
    )
    fig.tight_layout()
    return _save(fig, out / "02_grade_score_by_inspection_type.png")


def chart_critical(processed: Path, out: Path, label: str) -> Path:
    """03: exact monthly critical share + top violation codes (Q3)."""
    critical = _read(processed, "critical_summary.csv")
    monthly = critical[
        (critical["grain"] == "citation_exact") & (critical["slice_type"] == "month")
    ]
    overall = critical[
        (critical["grain"] == "citation_exact") & (critical["slice_type"] == "overall")
    ].iloc[0]
    violations = _read(processed, "violation_summary.csv").head(10)
    violations = violations.sort_values("citation_rows", ascending=True)
    fig, (ax_share, ax_codes) = plt.subplots(1, 2, figsize=(11, 6.5))
    ax_share.plot(
        monthly["slice"].astype(str),
        monthly["critical_share"] * 100,
        color="#c0392b",
        marker="o",
        markersize=3,
        linewidth=2,
    )
    ax_share.set_ylim(0, 70)
    ax_share.set_ylabel("Critical % of applicable citations")
    ax_share.set_title("Monthly critical share (exact, citation grain)")
    plt.setp(ax_share.get_xticklabels(), rotation=45, ha="right", fontsize=7)
    colors = [
        "#c0392b" if flag == "Critical" else "#2c6fbb"
        for flag in violations["modal_critical_flag"]
    ]
    labels = [
        textwrap.fill(
            f"{code}: {textwrap.shorten(str(desc), width=66, placeholder='…')}",
            width=38,
        )
        for code, desc in zip(
            violations["violation_code"],
            violations["violation_description"],
            strict=True,
        )
    ]
    ax_codes.barh(labels, violations["citation_rows"], color=colors)
    for idx, (_, row) in enumerate(violations.iterrows()):
        ax_codes.annotate(
            f"{int(row['citation_rows']):,} "
            f"({float(row['share_of_window_rows']) * 100:.1f}%)",
            (float(row["citation_rows"]), idx),
            xytext=(4, 0),
            textcoords="offset points",
            va="center",
            fontsize=8,
        )
    ax_codes.set_xlim(0, float(violations["citation_rows"].max()) * 1.35)
    ax_codes.set_xlabel("Citation rows in window (exact)")
    ax_codes.set_title("Top 10 violation codes (red = modal Critical)")
    ax_codes.tick_params(axis="y", labelsize=7)
    fig.suptitle(
        f"Critical violations — {WINDOW}, extract as of {label} "
        "(exact, citation grain)",
        fontsize=12,
    )
    _caption(
        fig,
        f"Critical share denominator = Critical + Not Critical citations "
        f"({int(overall['denominator']):,} in window); "
        f"{int(overall['not_applicable_n']):,} Not Applicable rows "
        "excluded and counted here. Citation grain: an inspection with "
        "8 violations contributes 8 rows; the inspection-grain critical "
        "share is in the dashboard/insights, not this chart.",
    )
    fig.tight_layout()
    return _save(fig, out / "03_critical_violations.png")


def chart_repeats(processed: Path, out: Path, label: str) -> Path:
    """04: sample repeat share by stratum + per-code repeat rates (Q4)."""
    summary = _read(processed, "repeat_summary.csv")
    strata = summary[
        (summary["scope"] == "all_types") & (summary["stratum"].isin(["2", "3", "4+"]))
    ]
    order = {"2": 0, "3": 1, "4+": 2}
    strata = strata.assign(_order=[order[str(s)] for s in strata["stratum"]])
    strata = strata.sort_values("_order")
    by_code = _read(processed, "repeat_by_code.csv")
    eligible = by_code[by_code["sample_establishments_with_code"] >= 30]
    top = eligible.nlargest(10, "repeat_rate").sort_values("repeat_rate")
    fig, (ax_strata, ax_codes) = plt.subplots(1, 2, figsize=(11, 6.5))
    labels = [f"{s} inspections" for s in strata["stratum"].astype(str)]
    ax_strata.bar(labels, strata["repeat_share"] * 100, color="#7d3c98")
    for idx, (_, row) in enumerate(strata.iterrows()):
        ax_strata.annotate(
            f"{float(row['repeat_share']) * 100:.1f}%\n"
            f"({int(row['establishments_with_repeat']):,}/"
            f"{int(row['establishments_denominator']):,} est.)",
            (idx, float(row["repeat_share"]) * 100),
            xytext=(0, 4),
            textcoords="offset points",
            ha="center",
            fontsize=9,
        )
    ax_strata.set_ylim(0, 112)
    ax_strata.set_ylabel("% with >=1 repeat code")
    ax_strata.set_title("Repeat share by inspection-count stratum")
    code_labels = [
        f"{code} (n={int(n):,} est.)"
        for code, n in zip(
            top["violation_code"],
            top["sample_establishments_with_code"],
            strict=True,
        )
    ]
    ax_codes.barh(code_labels, top["repeat_rate"] * 100, color="#287233")
    for idx, (_, row) in enumerate(top.iterrows()):
        ax_codes.annotate(
            f"{float(row['repeat_rate']) * 100:.1f}%",
            (float(row["repeat_rate"]) * 100, idx),
            xytext=(4, 0),
            textcoords="offset points",
            va="center",
            fontsize=9,
        )
    ax_codes.set_xlim(0, float(top["repeat_rate"].max()) * 100 * 1.25)
    ax_codes.set_xlabel("Repeat rate % (denominator >=30 sampled establishments)")
    ax_codes.set_title("Top 10 codes by repeat rate")
    fig.suptitle(
        f"Repeat violations — {WINDOW}, extract as of {label} "
        "(10% CAMIS-cluster sample)",
        fontsize=12,
    )
    _caption(
        fig,
        "Repeat = same establishment cited for the same code in >=2 "
        "distinct inspections (all inspection types). Window-truncated; "
        "more inspections = more chances to repeat, so strata are shown "
        "instead of only the pooled share; a repeat citation is not "
        "proof the condition persisted continuously.",
    )
    fig.tight_layout()
    return _save(fig, out / "04_repeat_violations.png")


def chart_reinspection_closures(processed: Path, out: Path, label: str) -> Path:
    """05: sample time-to-re-inspection bins + monthly closures (Q5)."""
    intervals = _read(processed, "reinspection_intervals.csv")
    row = intervals[
        (intervals["cohort"] == "poor_initial_ge14")
        & (intervals["subset"] == "initial_le_2026_10_01")
    ].iloc[0]
    closures = _read(processed, "closures_summary.csv")
    monthly = closures[closures["slice_type"] == "month"]
    bins = [
        ("<=7", "days_le7_n"),
        ("8-14", "days_8_14_n"),
        ("15-30", "days_15_30_n"),
        ("31-60", "days_31_60_n"),
        ("61-90", "days_61_90_n"),
        ("91+", "days_91_plus_n"),
    ]
    observed = int(row["observed_pairs"])
    shares = [
        (int(row[column]) / observed * 100 if observed else 0.0)
        for _bin, column in bins
    ]
    fig, (ax_bins, ax_closures) = plt.subplots(1, 2, figsize=(11, 6.5))
    ax_bins.bar([b for b, _c in bins], shares, color="#2c6fbb")
    for idx, ((_bin, column), share) in enumerate(zip(bins, shares, strict=True)):
        ax_bins.annotate(
            f"{share:.1f}%\n({int(row[column]):,})",
            (idx, share),
            xytext=(0, 3),
            textcoords="offset points",
            ha="center",
            fontsize=8,
        )
    ax_bins.set_ylim(0, max(shares) * 1.3 if shares else 1)
    ax_bins.set_xlabel("Days from Cycle Initial (score >=14) to re-inspection")
    ax_bins.set_ylabel("% of observed pairs")
    ax_bins.set_title(
        "Time to re-inspection (initials <=2026-10-01,\n"
        f"{observed:,} observed pairs of {int(row['index_inspections']):,} "
        f"initials; {int(row['censored_n']):,} censored)"
    )
    months = monthly["month"].astype(str)
    bottom = [0] * len(monthly)
    for column, legend, color in [
        ("closed_by_dohmh_n", "Closed by DOHMH", "#c0392b"),
        ("reclosed_n", "Re-closed", "#7d3c98"),
        ("reopened_n", "Re-opened", "#287233"),
    ]:
        values = [int(v) for v in monthly[column]]
        ax_closures.bar(months, values, bottom=bottom, label=legend, color=color)
        bottom = [b + v for b, v in zip(bottom, values, strict=True)]
    ax_closures.set_ylabel("Sample inspections")
    ax_closures.set_title("Monthly closure-action inspections (sample)")
    ax_closures.legend(fontsize=8)
    plt.setp(ax_closures.get_xticklabels(), rotation=45, ha="right", fontsize=7)
    fig.suptitle(
        f"Re-inspection timing and closures — {WINDOW}, extract as of "
        f"{label} (10% CAMIS-cluster sample)",
        fontsize=12,
    )
    _caption(
        fig,
        f"Within 30 days: {int(row['within_30d_n']):,}/"
        f"{int(row['index_inspections']):,} "
        f"({float(row['within_30d_share']) * 100:.1f}% of the "
        f"full-follow-up subset); within 60 days: "
        f"{int(row['within_60d_n']):,}/{int(row['index_inspections']):,} "
        f"({float(row['within_60d_share']) * 100:.1f}%). Censored "
        "initials are never assumed compliant. Closure = enforcement "
        "event at a visit, not a permanent shutdown; monthly "
        "denominator = sample inspections that month "
        "(closures_summary.csv).",
    )
    fig.tight_layout()
    return _save(fig, out / "05_reinspection_and_closures.png")


def make_all_charts(
    processed: Path = PROCESSED,
    out: Path = CHARTS,
    label: str | None = None,
) -> list[Path]:
    """Build exactly the five planned charts from processed CSVs."""
    fetch = label if label is not None else fetch_label()
    return [
        chart_monthly_trend(processed, out, fetch),
        chart_grade_score(processed, out, fetch),
        chart_critical(processed, out, fetch),
        chart_repeats(processed, out, fetch),
        chart_reinspection_closures(processed, out, fetch),
    ]


def main() -> int:
    paths = make_all_charts()
    for path in paths:
        print(f"chart: {path.name} ({path.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
