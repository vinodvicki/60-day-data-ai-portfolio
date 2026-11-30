"""Day 23 — Streamlit bug-report classifier dashboard.

Reads the processed CSVs and chart PNGs only for its tables and
metrics, and retrains the classifier in-memory from
``data/processed/issues.csv`` (cached with ``st.cache_resource``) for
the live try-it box — no serialized model file.
Run: ``streamlit run src/app.py`` from the day folder.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

if __package__ in (None, ""):
    # Allow running as a script: ``streamlit run src/app.py`` from the
    # day folder (the script's own directory is on sys.path, not the
    # day folder, so ``src.*`` would otherwise fail to import).
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.classifier import (
    Model,
    predict_issue,
    suggest_team,
    train_classifier,
)

ATTRIBUTION = (
    "Data: GitHub REST API (https://api.github.com), fetched 2026-11-30. "
    "Issue text © the respective project owners and reporters; GitHub and "
    "the GitHub logo are trademarks of GitHub, Inc."
)


def project_root() -> Path:
    """Day folder root (parent of ``src/``)."""
    return Path(__file__).resolve().parent.parent


def _num(value: object, digits: int = 3) -> str:
    """Format a number, or 'n/a' when missing."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return "n/a"
    return f"{float(str(value)):.{digits}f}"


def _int(value: object) -> str:
    """Format an integer with thousands separators, or 'n/a' when missing."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return "n/a"
    return f"{int(float(str(value))):,}"


def _pct(value: object, digits: int = 1) -> str:
    """Format a 0–1 ratio as a percentage."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return "n/a"
    return f"{float(str(value)) * 100:.{digits}f}%"


@st.cache_resource
def _trained_model(texts: list[str], labels: list[str]) -> Model:
    """Train once per session from the committed issues (cached)."""
    return train_classifier(texts, labels)


def main() -> None:
    """Render the dashboard."""
    root = project_root()
    processed = root / "data" / "processed"
    issues = pd.read_csv(processed / "issues.csv")
    metrics = pd.read_csv(processed / "metrics.csv")
    calibration = pd.read_csv(processed / "calibration.csv")
    predictions = pd.read_csv(processed / "predictions.csv")
    data_source = json.loads(
        (processed / "data_source.json").read_text(encoding="utf-8")
    )
    macro_f1 = float(
        metrics[(metrics["metric"] == "macro_f1") & (metrics["class"] == "overall")][
            "value"
        ].iloc[0]
    )
    accuracy = float(
        metrics[(metrics["metric"] == "accuracy") & (metrics["class"] == "overall")][
            "value"
        ].iloc[0]
    )
    team_coverage = float(data_source["team_coverage"])
    classes = sorted(issues["category"].unique().tolist())

    st.set_page_config(page_title="AI-Powered Bug Report Classifier", layout="wide")
    st.title("AI-Powered Bug Report Classifier")
    st.markdown(
        "A simple ticket classifier trained on labeled GitHub issues from "
        "nine flagship open-source projects. Type a title and body and it "
        "suggests an issue category with a confidence score — and a "
        "rule-based owning-team suggestion. This is an educational "
        "analytics prototype, not a production triage system: every "
        "prediction below 50% confidence is flagged "
        '"uncertain — needs human triage".'
    )
    if data_source.get("synthetic"):
        st.warning(
            "Synthetic fallback data — the GitHub API was unreachable at "
            "build time. Predictions are illustrative only."
        )

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Macro-F1 (test set)", _num(macro_f1))
    col2.metric("Accuracy (test set)", _num(accuracy))
    col3.metric("Pooled labeled issues", _int(len(issues)))
    col4.metric("Team coverage", _pct(team_coverage))
    st.caption(
        "Team coverage = share of training issues carrying an area label "
        "(vs falling back to the repo default team). "
        f"Classes: {', '.join(classes)}. "
        f"Max calibration gap: {_num(data_source['max_calibration_gap'])}."
    )

    st.subheader("Try it — classify a new bug report")
    texts = [f"{t!s} {b!s}".strip() for t, b in zip(issues["title"], issues["body"])]
    model = _trained_model(texts, issues["category"].tolist())
    title = st.text_input(
        "Issue title",
        value="Crash when opening a large file",
    )
    body = st.text_area(
        "Issue body",
        value=(
            "The application crashes every time I open a file larger than "
            "50 MB. The error says out of memory and the window closes."
        ),
    )
    repo = st.selectbox(
        "Repository (for the team suggestion)",
        sorted(issues["repo"].unique().tolist()),
    )
    area_labels = st.text_input(
        "Area labels, comma-separated (optional, e.g. sig/scheduling)",
        value="",
    )
    if st.button("Classify"):
        result = predict_issue(model, title, body)
        labels = [part.strip() for part in area_labels.split(",") if part.strip()]
        team = suggest_team(str(repo), labels)
        st.markdown(
            f"**Predicted category:** {result['category']} — "
            f"confidence {_pct(result['confidence'])}"
        )
        st.markdown(
            "**Top 2:** "
            + ", ".join(
                f"{item['category']} ({_pct(item['confidence'])})"
                for item in result["top_2"]
            )
        )
        if result["uncertain"]:
            st.warning("Uncertain — needs human triage (confidence below 50%).")
        st.markdown(
            f"**Suggested owning team:** {team} — a transparent label rule, "
            "not a model output. (No area label given → the repo default team.)"
        )

    st.subheader("Per-class performance (held-out test set)")
    per_class = metrics[metrics["class"] != "overall"].pivot(
        index="class", columns="metric", values="value"
    )
    st.dataframe(per_class, width="stretch")
    st.caption(
        "Support (n) is the number of test issues per class. "
        "Macro-F1 is the headline metric — it punishes ignoring minority classes."
    )

    st.subheader("Repo breakdown")
    breakdown = issues.groupby(["repo", "category"]).size().unstack(fill_value=0)
    st.dataframe(breakdown, width="stretch")

    st.subheader("Charts")
    charts_dir = root / "outputs" / "charts"
    for name in [
        "01_class_distribution.png",
        "02_confusion_matrix.png",
        "03_calibration.png",
        "04_per_class_performance.png",
    ]:
        st.image(str(charts_dir / name))

    st.subheader("Calibration (test set)")
    st.dataframe(calibration, width="stretch")
    st.caption(
        "10 equal-width confidence bins: mean predicted confidence vs "
        "observed accuracy. Share of test predictions with confidence "
        f">=80%: {_pct(data_source['share_confidence_ge_080'])}; "
        f"below 50%: {_pct(data_source['share_confidence_lt_050'])}."
    )

    st.subheader("Sample predictions (held-out test set)")
    st.dataframe(
        predictions[
            [
                "repo",
                "title",
                "true_category",
                "predicted_category",
                "confidence",
                "uncertain",
                "correct",
                "team",
            ]
        ].head(25),
        width="stretch",
    )

    st.subheader("API limitations — read before interpreting")
    st.markdown(
        "- **The issues list mixes PRs and issues.** Items with a "
        "`pull_request` key are dropped before any metric.\n"
        "- **Labels are per-repo taxonomies.** There is no universal "
        '"bug" label — the category mapping is a per-repo rule, applied '
        "identically at train and predict time.\n"
        "- **Newest-5-pages sampling is a recency bias.** Training rows "
        "come from the newest pages only.\n"
        "- **Label inventories are capped at 100/page** — the final "
        "label→category counts come from the fetched issues themselves.\n"
        "- **Issue bodies can be very large** — trimmed to 2,000 chars at "
        "fetch time.\n"
        '- **"Owning team" is suggested from area/module/domain labels on '
        "the issue itself, not from GitHub teams — a documented "
        "heuristic, not a lookup."
    )
    st.caption(
        "Team suggestion is a transparent label rule, never presented as a "
        "model output. Team coverage and the repo default teams are listed "
        "in data/README.md."
    )
    st.caption(ATTRIBUTION)


if __name__ == "__main__":
    main()
