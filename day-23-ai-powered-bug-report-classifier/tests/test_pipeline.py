"""Day 23 — pipeline tests: raw-file shape, processed files, the
>=25-example rule, offline reproducibility, label priority, team rule."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pandas as pd

from src.classifier import label_to_category, suggest_team
from src.data_pipeline import (
    KEPT_FIELDS,
    apply_min_support,
    build_dataset,
    process,
)

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROCESSED_DIR = ROOT / "data" / "processed"


def _raw_files() -> list[Path]:
    """Committed real raw files (never the git-ignored synthetic ones)."""
    return sorted(RAW_DIR.glob("*_issues.json"))


def test_raw_files_shape_and_trim() -> None:
    """Raw files keep only the allowed fields, bodies <=2,000 chars,
    labels present, and no pull_request items (plan §3)."""
    files = _raw_files()
    assert len(files) >= 1, "no raw *_issues.json files committed"
    total = 0
    for path in files:
        assert path.stat().st_size < 1_000_000, f"{path} over 1 MB"
        items = json.loads(path.read_text(encoding="utf-8"))
        assert len(items) > 0, f"{path} is empty"
        for item in items:
            assert set(item.keys()) == set(KEPT_FIELDS), item.keys()
            assert "pull_request" not in item
            assert isinstance(item["labels"], list) and len(item["labels"]) > 0
            assert len(item["body"]) <= 2000, "body not trimmed to 2,000 chars"
            total += 1
    assert total >= 300, f"pooled labeled pool only {total} rows"


def test_processed_files_exist_and_shape() -> None:
    """The 6 frozen processed files exist with the expected columns."""
    expected = {
        "data_source.json",
        "issues.csv",
        "metrics.csv",
        "calibration.csv",
        "confusion_matrix.csv",
        "predictions.csv",
    }
    actual = {p.name for p in PROCESSED_DIR.iterdir() if p.is_file()}
    assert expected <= actual, f"missing processed files: {expected - actual}"
    issues = pd.read_csv(PROCESSED_DIR / "issues.csv")
    assert list(issues.columns) == [
        "repo",
        "number",
        "title",
        "body",
        "labels",
        "category",
        "team",
        "split",
    ]
    assert set(issues["split"].unique()) == {"train", "test"}
    metrics = pd.read_csv(PROCESSED_DIR / "metrics.csv")
    assert {"accuracy", "macro_f1"} <= set(metrics["metric"].unique())
    calibration = pd.read_csv(PROCESSED_DIR / "calibration.csv")
    assert len(calibration) == 10
    assert list(calibration.columns) == [
        "bin_lower",
        "bin_upper",
        "n",
        "mean_confidence",
        "accuracy",
        "gap",
    ]
    matrix = pd.read_csv(PROCESSED_DIR / "confusion_matrix.csv")
    classes = sorted(issues["category"].unique().tolist())
    assert matrix["true_class"].tolist() == sorted(classes)
    assert [c for c in matrix.columns if c != "true_class"] == sorted(classes)
    predictions = pd.read_csv(PROCESSED_DIR / "predictions.csv")
    assert predictions["confidence"].between(0, 1).all()
    assert (predictions["uncertain"] == (predictions["confidence"] < 0.50)).all()
    assert len(predictions) == int((issues["split"] == "test").sum())


def test_min_support_rule_drops_thin_classes() -> None:
    """A class under 25 examples is absent from the model, not invented."""
    frame = pd.DataFrame(
        {
            "repo": ["react/react"] * 84,
            "category": ["bug"] * 60 + ["question"] * 24,
        }
    )
    kept, dropped = apply_min_support(frame)
    assert dropped == {"question": 24}
    assert set(kept["category"].unique()) == {"bug"}
    assert len(kept) == 60


def test_final_class_set_obeys_min_support_rule() -> None:
    """Every class in the committed model has >=25 training examples."""
    issues = pd.read_csv(PROCESSED_DIR / "issues.csv")
    counts = issues["category"].value_counts()
    assert (counts >= 25).all(), counts.to_dict()
    data_source = json.loads(
        (PROCESSED_DIR / "data_source.json").read_text(encoding="utf-8")
    )
    assert data_source["final_classes"] == sorted(counts.index.tolist())
    assert data_source["synthetic"] is False


def test_offline_rebuild_reproduces_processed_files(tmp_path: Path) -> None:
    """process() from the committed raw cache reproduces issues.csv and
    metrics.csv exactly (deterministic seed 42) — and never rewrites an
    existing live data_source.json (tested via the record's fetch_date)."""
    work = tmp_path / "day23"
    (work / "data" / "raw").mkdir(parents=True)
    for path in _raw_files():
        shutil.copy(path, work / "data" / "raw" / path.name)
    live_source = json.loads(
        (PROCESSED_DIR / "data_source.json").read_text(encoding="utf-8")
    )
    summary = process(work, dict(live_source))
    assert summary["total_labeled"] == live_source["total_labeled"]
    assert summary["macro_f1"] == live_source["macro_f1"]
    rebuilt_issues = pd.read_csv(work / "data" / "processed" / "issues.csv")
    committed_issues = pd.read_csv(PROCESSED_DIR / "issues.csv")
    pd.testing.assert_frame_equal(rebuilt_issues, committed_issues)
    rebuilt_metrics = pd.read_csv(work / "data" / "processed" / "metrics.csv")
    committed_metrics = pd.read_csv(PROCESSED_DIR / "metrics.csv")
    pd.testing.assert_frame_equal(rebuilt_metrics, committed_metrics)
    rebuilt_source = json.loads(
        (work / "data" / "processed" / "data_source.json").read_text(encoding="utf-8")
    )
    assert rebuilt_source["fetch_date"] == live_source["fetch_date"]
    assert rebuilt_source["synthetic"] is False


def test_label_priority_and_team_rule_on_fixture(
    tiny_issues: list[dict],
) -> None:
    """Priority (bug beats performance) and team defaults on fixtures."""
    assert label_to_category(["Performance", "Bug"]) == "bug"
    assert label_to_category(tiny_issues[0]["labels"]) == "bug"
    assert label_to_category(tiny_issues[1]["labels"]) == "feature"
    assert suggest_team("react/react", ["Type: Bug"]) == "React Core"
    assert suggest_team("kubernetes/kubernetes", ["sig/node"]) == "Node SIG"


def test_build_dataset_excludes_unmatched_labels(tmp_path: Path) -> None:
    """Issues with no matching label are excluded from training."""
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    raw_dir.joinpath("react_issues.json").write_text(
        json.dumps(
            [
                {
                    "number": 1,
                    "title": "Crash",
                    "body": "crash",
                    "labels": ["bug"],
                    "state": "open",
                    "created_at": "2026-11-30T00:00:00Z",
                    "closed_at": None,
                    "comments": 0,
                    "repo": "react/react",
                    "html_url": "https://github.com/react/react/issues/1",
                    "user_login": "tester",
                },
                {
                    "number": 2,
                    "title": "Triaged",
                    "body": "triage only",
                    "labels": ["needs-triage"],
                    "state": "open",
                    "created_at": "2026-11-30T00:00:00Z",
                    "closed_at": None,
                    "comments": 0,
                    "repo": "react/react",
                    "html_url": "https://github.com/react/react/issues/2",
                    "user_login": "tester",
                },
            ]
        ),
        encoding="utf-8",
    )
    frame = build_dataset(raw_dir)
    assert len(frame) == 1
    assert frame.iloc[0]["category"] == "bug"
