"""Five matplotlib charts from the processed CSVs only (plan 6.2).

Job listings data: Jobicy (https://jobicy.com) via its public Jobs API
(https://jobicy.com/jobs-rss-feed). Listings are a dated historical
snapshot and may be expired — check Jobicy for current status.
"""

from __future__ import annotations

import json
import textwrap
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

FOOTNOTE = (
    "Job listings data: Jobicy (https://jobicy.com) via its public Jobs "
    "API. Dated historical snapshot; listings may be expired."
)
# Okabe-Ito colourblind-safe palette.
PALETTE = [
    "#0072B2",
    "#E69F00",
    "#009E73",
    "#CC79A7",
    "#56B4E9",
    "#D55E00",
    "#F0E442",
    "#000000",
]
SCOPE_LABELS = {
    "analytics_engineer": "Analytics Engineer",
    "bi_analyst": "BI Analyst",
    "data_scientist": "Data Scientist",
    "data_analyst": "Data Analyst",
    "data_engineer": "Data Engineer",
    "ml_ai_engineer": "ML/AI Engineer",
    "other_analyst": "Other Analyst",
    "other_data_role": "Other data role",
    "analyst_family": "Analyst family",
    "universe": "Universe",
}
CATEGORY_COLORS = {
    "Languages & query": "#0072B2",
    "Spreadsheet & BI": "#E69F00",
    "Warehouse & cloud": "#009E73",
    "Pipelines & engineering": "#CC79A7",
    "Methods": "#56B4E9",
    "Practice": "#D55E00",
}


def load_tables(root: Path) -> dict[str, pd.DataFrame]:
    """Read every processed table plus the snapshot pin."""
    processed = root / "data" / "processed"
    tables = {
        name: pd.read_csv(processed / f"{name}.csv")
        for name in (
            "postings",
            "posting_skills",
            "role_summary",
            "skill_summary",
            "skill_cooccurrence",
            "geo_summary",
            "salary_summary",
            "gap_briefing",
            "data_quality",
        )
    }
    return tables


def window_label(root: Path) -> str:
    """Publication-window label from data_source.json (data-derived)."""
    source = json.loads((root / "data" / "data_source.json").read_text())
    return (
        f"published {str(source['pub_date_min_utc'])[:10]} to "
        f"{str(source['pub_date_max_utc'])[:10]}, retrieved "
        f"{source['snapshot_date_utc']}"
    )


def _finish(fig: Any, path: Path) -> Path:
    fig.text(0.01, 0.005, FOOTNOTE, fontsize=7, color="#444444")
    fig.tight_layout(rect=(0, 0.03, 1, 1))
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=160)
    plt.close(fig)
    return path


def _true_mask(series: pd.Series) -> pd.Series:
    if series.dtype == bool:
        return series
    return series.astype(str).str.lower().eq("true")


def _title(ax: Any, text: str) -> None:
    ax.set_title("\n".join(textwrap.wrap(text, 78)), fontsize=12, loc="left")


def chart_role_composition(
    tables: dict[str, pd.DataFrame], out: Path, window: str
) -> Path:
    roles = tables["role_summary"]
    role_rows = roles[~roles["scope"].isin(["analyst_family", "universe"])].copy()
    role_rows = role_rows.sort_values(
        ["n_postings", "scope_label"], ascending=[False, True]
    )
    family = roles[roles["scope"] == "analyst_family"].iloc[0]
    universe_n = int(roles[roles["scope"] == "universe"].iloc[0]["n_postings"])
    fig, ax = plt.subplots(figsize=(10, 6.25))
    bars = ax.barh(
        role_rows["scope_label"],
        role_rows["n_postings"],
        color=PALETTE[0],
    )
    for bar, (_index, row) in zip(bars, role_rows.iterrows(), strict=True):
        n = int(row["n_postings"])
        label = f"{n}" + (" (thin)" if bool(row["thin"]) else "")
        if bool(row["thin"]):
            bar.set_hatch("///")
            bar.set_edgecolor("white")
        ax.text(n + 0.3, bar.get_y() + bar.get_height() / 2, label, va="center")
    ax.invert_yaxis()
    ax.set_xlabel("Postings (count)")
    composition = ", ".join(
        f"{row['scope_label']} {int(row['n_postings'])}"
        for _i, row in roles[
            roles["scope"].isin(["data_analyst", "bi_analyst", "other_analyst"])
        ].iterrows()
    )
    _title(
        ax,
        f"Role composition, all {universe_n} snapshot postings ({window}). "
        f"Analyst family n={int(family['n_postings'])} ({composition}). "
        "Hatched = thin (n<10).",
    )
    return _finish(fig, out)


def _share_bars(
    ax: Any,
    labels: list[str],
    shares: list[float],
    lows: list[float],
    highs: list[float],
    counts: list[str],
    colors: list[str],
) -> None:
    y = range(len(labels))
    ax.barh(list(y), [share * 100 for share in shares], color=colors)
    ax.errorbar(
        [share * 100 for share in shares],
        list(y),
        xerr=[
            [(share - low) * 100 for share, low in zip(shares, lows, strict=True)],
            [(high - share) * 100 for share, high in zip(shares, highs, strict=True)],
        ],
        fmt="none",
        ecolor="black",
        capsize=3,
        linewidth=1,
    )
    # Count labels sit beyond the Wilson whisker so the whisker never
    # strikes through them; the axis then only needs room for the
    # widest whisker plus its label (capped at 112 for a 100% CI).
    label_positions = [high * 100 + 1.5 for high in highs]
    for index, (position, count) in enumerate(
        zip(label_positions, counts, strict=True)
    ):
        ax.text(position, index, count, va="center", fontsize=9)
    ax.set_yticks(list(y))
    ax.set_yticklabels(labels)
    ax.invert_yaxis()
    needed = max(label_positions, default=0.0) + 8.0
    ax.set_xlim(0, min(112.0, max(20.0, -(-needed // 5) * 5)))


def chart_skill_frequency(
    tables: dict[str, pd.DataFrame], out: Path, window: str
) -> Path:
    skills = tables["skill_summary"]
    top = skills[skills["scope"] == "universe"].head(15)
    denominator = int(top.iloc[0]["denominator"]) if len(top) else 0
    fig, ax = plt.subplots(figsize=(10, 6.25))
    _share_bars(
        ax,
        top["skill"].tolist(),
        [float(value) for value in top["share"]],
        [float(value) for value in top["ci_low"]],
        [float(value) for value in top["ci_high"]],
        [
            f"{int(row['mentions'])}/{int(row['denominator'])}"
            for _i, row in top.iterrows()
        ],
        [CATEGORY_COLORS.get(str(cat), PALETTE[0]) for cat in top["category"]],
    )
    ax.set_xlabel("Postings mentioning skill (% of S3 denominator, Wilson 95% CI)")
    handles = [
        plt.Rectangle((0, 0), 1, 1, color=color) for color in CATEGORY_COLORS.values()
    ]
    ax.legend(handles, list(CATEGORY_COLORS), fontsize=8, loc="lower right")
    _title(
        ax,
        f"Top 15 skills mentioned, universe (S3 n={denominator}, {window}). "
        "Mention is not a requirement.",
    )
    return _finish(fig, out)


def chart_role_skill(tables: dict[str, pd.DataFrame], out: Path, window: str) -> Path:
    skills = tables["skill_summary"]
    universe_top = skills[skills["scope"] == "universe"].head(12)
    top_skills = universe_top["skill"].tolist()
    candidates = [
        "analyst_family",
        "data_scientist",
        "data_engineer",
        "ml_ai_engineer",
        "other_data_role",
    ]
    qualifying = [
        scope
        for scope in candidates
        if len(skills[skills["scope"] == scope])
        and int(skills[skills["scope"] == scope].iloc[0]["denominator"]) >= 10
    ]
    fig, ax = plt.subplots(figsize=(10, 6.25))
    if len(qualifying) < 2:
        # Locked fallback: analyst-family vs universe dumbbell.
        family = skills[skills["scope"] == "analyst_family"].set_index("skill")
        universe = universe_top.set_index("skill")
        y = list(range(len(top_skills)))
        for index, skill in enumerate(top_skills):
            fam = float(family.loc[skill, "share"]) * 100
            uni = float(universe.loc[skill, "share"]) * 100
            ax.plot([uni, fam], [index, index], color="#999999", linewidth=2)
            ax.scatter([uni], [index], color=PALETTE[1], zorder=3)
            ax.scatter([fam], [index], color=PALETTE[0], zorder=3)
        ax.set_yticks(y)
        ax.set_yticklabels(top_skills)
        ax.invert_yaxis()
        ax.set_xlabel("Share mentioning skill (%)")
        ax.legend(
            [
                plt.Line2D([], [], marker="o", linestyle="", color=PALETTE[1]),
                plt.Line2D([], [], marker="o", linestyle="", color=PALETTE[0]),
            ],
            ["Universe", "Analyst family"],
            loc="lower right",
        )
        _title(
            ax,
            f"Fallback chart (fewer than 2 scopes with S3 n>=10): Analyst "
            f"family vs universe, top 12 skills ({window}).",
        )
        return _finish(fig, out)
    role_labels = {
        str(row["scope"]): str(row["scope_label"])
        for _i, row in tables["role_summary"].iterrows()
    }
    matrix: list[list[float]] = []
    labels: list[str] = []
    for scope in qualifying:
        scoped = skills[skills["scope"] == scope].set_index("skill")
        denominator = int(scoped.iloc[0]["denominator"])
        human = role_labels.get(scope, SCOPE_LABELS.get(scope, scope))
        labels.append(f"{human} (n={denominator})")
        matrix.append([float(scoped.loc[skill, "share"]) * 100 for skill in top_skills])
    image = ax.imshow(matrix, cmap="Blues", vmin=0, vmax=100, aspect="auto")
    for row_index, scope in enumerate(qualifying):
        scoped = skills[skills["scope"] == scope].set_index("skill")
        for col_index, skill in enumerate(top_skills):
            mentions = int(scoped.loc[skill, "mentions"])
            denominator = int(scoped.loc[skill, "denominator"])
            share = matrix[row_index][col_index]
            ax.text(
                col_index,
                row_index,
                f"{share:.0f}%\n{mentions}/{denominator}",
                ha="center",
                va="center",
                fontsize=7,
                color="white" if share > 55 else "black",
            )
    ax.set_xticks(range(len(top_skills)))
    ax.set_xticklabels(
        [
            "\n".join(
                textwrap.wrap(skill, 12, break_long_words=False, break_on_hyphens=False)
            )
            for skill in top_skills
        ],
        rotation=45,
        ha="right",
        fontsize=8.5,
    )
    ax.set_yticks(range(len(labels)))
    ax.set_yticklabels(labels)
    fig.colorbar(image, ax=ax, label="Share mentioning skill (%)")
    _title(
        ax,
        f"Skill mentions by scope (S3 n>=10 scopes only) x top 12 universe "
        f"skills ({window}). Cells show share and count.",
    )
    return _finish(fig, out)


def chart_geo(tables: dict[str, pd.DataFrame], out: Path, window: str) -> Path:
    geo = tables["geo_summary"].head(12)
    denominator = int(geo.iloc[0]["denominator"]) if len(geo) else 0
    fig, ax = plt.subplots(figsize=(10, 6.25))
    _share_bars(
        ax,
        geo["geo_token"].tolist(),
        [float(value) for value in geo["share"]],
        [float(value) for value in geo["ci_low"]],
        [float(value) for value in geo["ci_high"]],
        [
            f"{int(row['n_postings'])}/{int(row['denominator'])}"
            for _i, row in geo.iterrows()
        ],
        [PALETTE[2]] * len(geo),
    )
    ax.set_xlabel(
        "Eligible in token (% of S2 postings, Wilson 95% CI; "
        "multi-label, can sum >100%)"
    )
    _title(
        ax,
        f"Geographic eligibility, top 12 tokens (S2 n={denominator}, "
        f"{window}). Eligibility is not employer location.",
    )
    return _finish(fig, out)


def chart_salary(tables: dict[str, pd.DataFrame], out: Path, window: str) -> Path:
    salary = tables["salary_summary"]
    stats = salary[
        (salary["row_type"] == "usd_yearly_stats") & (salary["scope"] == "universe")
    ].iloc[0]
    postings = tables["postings"]
    disclosed = int(_true_mask(postings["salary_disclosed"]).sum())
    fig, ax = plt.subplots(figsize=(10, 6.25))
    if int(stats["n_complete"]) < 8 or str(stats["status"]) != "ok":
        counts = salary[salary["row_type"] == "currency_period"].copy()
        counts["label"] = counts["currency"] + " " + counts["period"]
        ax.barh(counts["label"], counts["n_disclosed"], color=PALETTE[3])
        for index, value in enumerate(counts["n_disclosed"]):
            ax.text(int(value) + 0.2, index, str(int(value)), va="center")
        ax.invert_yaxis()
        ax.set_xlabel("Postings disclosing salary (count)")
        _title(
            ax,
            f"Fallback chart (USD-yearly complete n={int(stats['n_complete'])}"
            f" < 8): salary disclosure by currency x period ({window}). "
            f"Disclosed {disclosed}/{len(postings)} postings.",
        )
        return _finish(fig, out)
    usd = postings[
        _true_mask(postings["salary_complete"])
        & (postings["salary_currency"] == "USD")
        & (postings["salary_period"] == "yearly")
    ].sort_values("posting_id")
    midpoints = [
        (float(row["salary_min"]) + float(row["salary_max"])) / 2
        for _i, row in usd.iterrows()
    ]
    # Deterministic jitter by posting_id order (no randomness).
    y = [1 + ((index % 7) - 3) * 0.045 for index in range(len(midpoints))]
    ax.axvspan(
        float(stats["q1_midpoint"]),
        float(stats["q3_midpoint"]),
        color=PALETTE[4],
        alpha=0.35,
        label="IQR of midpoint",
    )
    ax.axvline(
        float(stats["median_midpoint"]),
        color=PALETTE[0],
        linewidth=2,
        label=f"Median midpoint ${float(stats['median_midpoint']):,.0f}",
    )
    ax.scatter(midpoints, y, color=PALETTE[0], edgecolors="white", zorder=3)
    ax.set_ylim(0.7, 1.3)
    ax.set_yticks([])
    ax.set_xlabel("USD yearly salary midpoint per posting ($)")
    ax.legend(loc="upper right", fontsize=9)
    _title(
        ax,
        f"USD-yearly disclosed salary midpoints (n={int(stats['n_complete'])} "
        f"complete of {len(postings)} postings; disclosed "
        f"{disclosed}/{len(postings)}; {window}). Disclosed-only, not a "
        "market estimate.",
    )
    return _finish(fig, out)


def make_all_charts(root: Path) -> list[Path]:
    tables = load_tables(root)
    window = window_label(root)
    charts_dir = root / "outputs" / "charts"
    return [
        chart_role_composition(tables, charts_dir / "01_role_composition.png", window),
        chart_skill_frequency(tables, charts_dir / "02_skill_frequency.png", window),
        chart_role_skill(tables, charts_dir / "03_role_skill_heatmap.png", window),
        chart_geo(tables, charts_dir / "04_geo_eligibility.png", window),
        chart_salary(tables, charts_dir / "05_salary_usd_yearly.png", window),
    ]


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    for path in make_all_charts(root):
        print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
