"""Headless app data-loading and filter checks (server smoke is §7)."""

from __future__ import annotations

from src.app import (
    TABLES,
    load_data_source,
    load_tables,
    theme_examples,
    themes_for_category,
)


def test_app_loads_committed_tables() -> None:
    tables = load_tables()
    assert sorted(tables) == sorted(TABLES)
    assert len(tables["theme_summary"]) == 10
    source = load_data_source()
    assert source["synthetic"] is False
    assert source["licence"] == "CC0: Public Domain"


def test_theme_filter_returns_only_selected_category() -> None:
    tables = load_tables()
    ranked = themes_for_category(tables, "department", "Dresses")
    assert len(ranked) > 0
    assert (ranked["category"] == "Dresses").all()
    assert (ranked["category_type"] == "department").all()
    shares = ranked["share_within_category"].tolist()
    assert shares == sorted(shares, reverse=True)


def test_example_text_lengths_within_caps() -> None:
    tables = load_tables()
    examples = theme_examples(tables, 1)
    assert 1 <= len(examples) <= 3
    assert (examples["theme_id"] == 1).all()
    all_examples = tables["example_reviews"]
    assert len(all_examples) <= 36
    assert all_examples["review_text_truncated"].str.len().max() <= 240
    assert all_examples["title_truncated"].str.len().max() <= 80
