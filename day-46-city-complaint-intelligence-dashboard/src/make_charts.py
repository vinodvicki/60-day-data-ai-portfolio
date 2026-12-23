"""Exactly five matplotlib charts from processed CSVs (plan.md section 6).

Every chart is titled with the November 2026 cohort, the fetch date and
its exact/sample layer. Log scales are disclosed on-axis; counts are
annotated; no truncated axes.
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
PROCESSED = ROOT / "data" / "processed"
CHARTS = ROOT / "outputs" / "charts"
SOURCE_NOTE = (
    "Source: NYC Open Data, 311 Service Requests from 2020 to Present " "(erm2-nwe9)."
)


def fetch_label(root: Path = ROOT) -> str:
    """Fetch date (America/New_York) recorded in data_source.json."""
    path = root / "data" / "data_source.json"
    if path.exists():
        source = json.loads(path.read_text())
        return str(source["fetched_at_america_new_york"])[:10]
    return "fetch date in data/data_source.json"


def _save(fig: plt.Figure, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return path


def chart_agency_volume(processed: Path, out: Path, label: str) -> Path:
    """01: exact agency volume (log) paired with exact % still open."""
    frame = pd.read_csv(processed / "agency_summary.csv").sort_values(
        "cohort_n", ascending=True
    )
    fig, (ax_vol, ax_open) = plt.subplots(
        1,
        2,
        figsize=(11, 6.5),
        sharey=True,
        gridspec_kw={"width_ratios": [1.6, 1.0]},
    )
    ax_vol.barh(frame["agency"], frame["cohort_n"], color="#2c6fbb")
    ax_vol.set_xscale("log")
    ax_vol.set_xlabel("Requests created Nov 2026 (exact count, log scale)")
    ax_vol.set_title("Volume by agency (exact)")
    for agency, count in zip(frame["agency"], frame["cohort_n"], strict=True):
        ax_vol.annotate(
            f"{count:,}",
            (count, agency),
            xytext=(4, 0),
            textcoords="offset points",
            va="center",
            fontsize=8,
        )
    ax_vol.set_xlim(10, frame["cohort_n"].max() * 3)
    pct = frame["pct_still_open"] * 100
    ax_open.barh(frame["agency"], pct, color="#c0392b")
    ax_open.set_xlabel("% still open at fetch (exact)")
    ax_open.set_title("Backlog share by agency (exact)")
    ax_open.set_xlim(0, 112)
    for agency, value in zip(frame["agency"], pct, strict=True):
        ax_open.annotate(
            f"{value:.1f}%",
            (value, agency),
            xytext=(3, 0),
            textcoords="offset points",
            va="center",
            fontsize=8,
        )
    fig.suptitle(
        f"Agency load and backlog — November 2026 cohort, status as of "
        f"{label} (exact, full cohort)",
        fontsize=12,
    )
    fig.text(
        0.01, -0.01, SOURCE_NOTE + " Log scale disclosed: NYPD vs OTI.", fontsize=8
    )
    fig.tight_layout()
    return _save(fig, out / "01_agency_volume_open.png")


def chart_complaint_mix(processed: Path, out: Path, label: str) -> Path:
    """02: exact top-12 normalised complaint types."""
    frame = (
        pd.read_csv(processed / "complaint_summary.csv")
        .head(12)
        .sort_values("cohort_n", ascending=True)
    )
    fig, ax = plt.subplots(figsize=(11, 6.5))
    ax.barh(frame["complaint_type"], frame["cohort_n"], color="#2c6fbb")
    ax.set_xlabel("Requests created Nov 2026 (exact count)")
    for _, row in frame.iterrows():
        ax.annotate(
            f"{int(row['cohort_n']):,} ({row['share'] * 100:.1f}%)",
            (row["cohort_n"], row["complaint_type"]),
            xytext=(4, 0),
            textcoords="offset points",
            va="center",
            fontsize=9,
        )
    ax.set_xlim(0, frame["cohort_n"].max() * 1.28)
    ax.set_title(
        f"Top 12 complaint types — November 2026 cohort, status as of "
        f"{label} (exact, case-normalised)"
    )
    fig.text(
        0.01,
        -0.01,
        "Case variants merged (e.g. HEAT/HOT WATER 38,635 + Heat/Hot Water "
        "5,887 = 44,522). " + SOURCE_NOTE,
        fontsize=8,
    )
    fig.tight_layout()
    return _save(fig, out / "02_complaint_mix.png")


def chart_response_time(processed: Path, out: Path, label: str) -> Path:
    """03: sample median/p90 response by agency + exact % still open."""
    sample = pd.read_csv(processed / "agency_sample_metrics.csv")
    exact = pd.read_csv(processed / "agency_summary.csv")[["agency", "pct_still_open"]]
    frame = sample.merge(exact, on="agency", how="left")
    frame = frame[frame["response_suppressed_n_lt_30"] == 0].sort_values(
        "median_response_days", ascending=True
    )
    fig, ax = plt.subplots(figsize=(11, 6.5))
    y = range(len(frame))
    ax.hlines(
        y,
        frame["median_response_days"],
        frame["p90_response_days"],
        color="#7fb3d5",
        linewidth=3,
    )
    ax.plot(
        frame["median_response_days"],
        y,
        "o",
        color="#1a5276",
        markersize=8,
        label="Median (valid closed)",
    )
    ax.plot(
        frame["p90_response_days"],
        y,
        "|",
        color="#c0392b",
        markersize=16,
        markeredgewidth=2.5,
        label="p90 (valid closed)",
    )
    ax.set_yticks(list(y))
    ax.set_yticklabels(
        [
            f"{row.agency} (n={int(row.valid_closed_n):,}, "
            f"{row.pct_still_open * 100:.1f}% still open exact)"
            for row in frame.itertuples()
        ]
    )
    ax.set_xscale("log")
    ax.set_xlabel("Days from created to closed (log scale, 5% sample)")
    ax.set_title(
        f"Response time by agency — November 2026 cohort, status as of "
        f"{label}\n(5% sample, valid closed only; read beside % still open)"
    )
    for i, row in enumerate(frame.itertuples()):
        ax.annotate(
            f"med {row.median_response_days:.2f}d / p90 "
            f"{row.p90_response_days:.1f}d",
            (row.p90_response_days, i),
            xytext=(5, 0),
            textcoords="offset points",
            va="center",
            fontsize=8,
        )
    # Wide right margin on the log axis so the slowest agency's
    # "med … / p90 …" annotation is not clipped at the figure edge.
    ax.set_xlim(0.02, frame["p90_response_days"].max() * 12)
    ax.legend(loc="lower right", fontsize=9)
    ax.grid(axis="x", which="both", alpha=0.25)
    fig.text(
        0.01,
        -0.01,
        "Censoring: still-open requests have no response time yet, so "
        "median-among-closed flatters slow agencies. " + SOURCE_NOTE,
        fontsize=8,
    )
    fig.tight_layout()
    return _save(fig, out / "03_response_time_by_agency.png")


def chart_backlog_age(processed: Path, out: Path, label: str) -> Path:
    """04: sample backlog-age buckets + exact backlog counts."""
    frame = pd.read_csv(processed / "backlog_age_by_agency.csv")
    shown = frame[frame["suppressed_n_lt_30"] == 0].sort_values(
        "exact_backlog_n", ascending=True
    )
    hidden = frame[frame["suppressed_n_lt_30"] == 1]
    fig, ax = plt.subplots(figsize=(11, 6.5))
    left = pd.Series(0.0, index=shown.index)
    for column, colour, legend in [
        ("bucket_le30_share", "#27ae60", "<=30 days old"),
        ("bucket_31_45_share", "#f39c12", "31-45 days old"),
        ("bucket_gt45_share", "#c0392b", ">45 days old"),
    ]:
        values = shown[column] * 100
        ax.barh(shown["agency"], values, left=left, color=colour, label=legend)
        for agency, value, start in zip(shown["agency"], values, left, strict=True):
            if value >= 7:
                ax.annotate(
                    f"{value:.0f}%",
                    (start + value / 2, agency),
                    ha="center",
                    va="center",
                    fontsize=8,
                    color="white",
                )
        left = left + values
    for row in shown.itertuples():
        ax.annotate(
            f"exact backlog {int(row.exact_backlog_n):,} "
            f"(sampled n={int(row.sampled_backlog_n)})",
            (101, row.agency),
            va="center",
            fontsize=8,
        )
    ax.set_xlim(0, 138)
    ax.set_xlabel("Share of sampled backlog by age at fetch (%)")
    ax.set_title(
        f"Backlog age by agency — November 2026 cohort, status as of "
        f"{label}\n(sample age buckets; exact backlog counts at bar end)"
    )
    ax.legend(loc="upper center", bbox_to_anchor=(0.42, -0.09), ncol=3, fontsize=9)
    hidden_text = ", ".join(
        f"{row.agency} exact backlog {int(row.exact_backlog_n):,} "
        f"(sampled n={int(row.sampled_backlog_n)})"
        for row in hidden.itertuples()
    )
    fig.text(
        0.01,
        -0.02,
        f"Below sampled-n=30 threshold, exact counts only: {hidden_text}. "
        + SOURCE_NOTE,
        fontsize=7.5,
        wrap=True,
    )
    fig.tight_layout()
    return _save(fig, out / "04_backlog_age.png")


def chart_grid_hotspots(processed: Path, out: Path, label: str) -> Path:
    """05: sample 0.01-degree grid-cell counts, no basemap tiles."""
    frame = pd.read_csv(processed / "grid_cells.csv")
    quality = pd.read_csv(processed / "data_quality.csv")
    null_coords = int(
        quality.loc[quality["check"] == "sample_null_coordinates", "count"].iloc[0]
    )
    sample_n = int(
        quality.loc[quality["check"] == "sample_valid_closed", "count"].iloc[0]
        + quality.loc[quality["check"] == "sample_not_closed", "count"].iloc[0]
        + quality.loc[quality["check"] == "sample_not_closed_with_date", "count"].iloc[
            0
        ]
        + quality.loc[quality["check"] == "sample_closed_before_created", "count"].iloc[
            0
        ]
    )
    fig, ax = plt.subplots(figsize=(9.5, 8))
    scatter = ax.scatter(
        frame["lon_cell"] + 0.005,
        frame["lat_cell"] + 0.005,
        c=frame["sampled_n"],
        s=18 + frame["sampled_n"] * 1.6,
        cmap="YlOrRd",
        alpha=0.85,
        edgecolors="none",
    )
    colourbar = fig.colorbar(scatter, ax=ax)
    colourbar.set_label("Sampled requests per 0.01-degree cell (5% sample)")
    ax.set_xlabel("Longitude (degrees, cell centre)")
    ax.set_ylabel("Latitude (degrees, cell centre)")
    ax.set_aspect(1.32)  # latitude-corrected: 1/cos(40.7 degrees)
    ax.set_title(
        f"Where requests cluster — November 2026 cohort, status as of "
        f"{label}\n(5% sample grid counts, cells with sampled count <5 "
        f"suppressed; counts are not rates)"
    )
    top = frame.nlargest(1, "sampled_n").iloc[0]
    ax.annotate(
        f"hottest cell {top['lat_cell']:.2f}, {top['lon_cell']:.2f}: "
        f"{int(top['sampled_n'])} sampled",
        (top["lon_cell"] + 0.005, top["lat_cell"] + 0.005),
        xytext=(10, 10),
        textcoords="offset points",
        fontsize=9,
        arrowprops={"arrowstyle": "->", "lw": 1},
    )
    fig.text(
        0.01,
        -0.01,
        f"No population denominator: high count is not high rate. "
        f"Sample n={sample_n:,}; {null_coords:,} sampled requests had "
        f"null coordinates and are excluded. No basemap (offline). " + SOURCE_NOTE,
        fontsize=8,
    )
    fig.tight_layout()
    return _save(fig, out / "05_grid_hotspots.png")


def make_all(
    processed: Path = PROCESSED, out: Path = CHARTS, label: str | None = None
) -> list[Path]:
    """Build exactly the five plan charts; returns their paths."""
    date_label = label if label is not None else fetch_label()
    return [
        chart_agency_volume(processed, out, date_label),
        chart_complaint_mix(processed, out, date_label),
        chart_response_time(processed, out, date_label),
        chart_backlog_age(processed, out, date_label),
        chart_grid_hotspots(processed, out, date_label),
    ]


def main() -> int:
    paths = make_all()
    for path in paths:
        print(f"wrote {path} ({path.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
