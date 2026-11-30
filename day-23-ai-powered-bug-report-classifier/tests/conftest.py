"""Pytest bootstrap for Day 23: make `src` importable from any cwd.

The orchestrator's `validate` re-runs pytest from the repo root, so the
day folder is not on sys.path there and `from src import ...` fails at
collection. Insert the day folder here, the way Days 15/17/18/19/20/21/22
do, so the tests pass from any working directory.
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest

# Small seeded synthetic fixture (test-only, clearly labelled; never
# written to data/). Distinctive vocab per class so a tiny model can
# separate the classes.
TINY_TEXTS: list[str] = [
    "crash error exception stack trace fails on startup",
    "crash null pointer exception when opening file",
    "error thrown regression broken after update",
    "application crashes freezes hangs on large input",
    "bug report crash failure unexpected shutdown",
    "exception error crash when saving document",
    "add support new feature request implement export",
    "feature request add dark mode toggle setting",
    "please add support for keyboard shortcuts feature",
    "new feature enhancement improve workflow automation",
    "add feature request support offline mode sync",
    "enhancement request add export csv feature",
    "docs documentation missing example guide outdated",
    "documentation incorrect readme install steps wrong",
    "docs page missing example configuration guide",
    "documentation typo wrong parameter docs reference",
    "docs outdated tutorial guide needs update",
    "readme documentation missing section example",
]

TINY_LABELS: list[str] = ["bug"] * 6 + ["feature"] * 6 + ["documentation"] * 6


@pytest.fixture
def tiny_texts_labels() -> tuple[list[str], list[str]]:
    """Seeded tiny (texts, labels) fixture: 3 classes x 6 examples."""
    return list(TINY_TEXTS), list(TINY_LABELS)


@pytest.fixture
def tiny_issues() -> list[dict]:
    """Seeded tiny trimmed-issue fixtures in the raw-file shape."""
    return [
        {
            "number": 1,
            "title": "Crash on startup",
            "body": "The app crashes with a null pointer exception.",
            "labels": ["bug"],
            "state": "open",
            "created_at": "2026-11-30T00:00:00Z",
            "closed_at": None,
            "comments": 2,
            "repo": "react/react",
            "html_url": "https://github.com/react/react/issues/1",
            "user_login": "tester",
        },
        {
            "number": 2,
            "title": "Add dark mode",
            "body": "Please add a dark mode toggle to settings.",
            "labels": ["enhancement"],
            "state": "open",
            "created_at": "2026-11-30T00:00:00Z",
            "closed_at": None,
            "comments": 0,
            "repo": "react/react",
            "html_url": "https://github.com/react/react/issues/2",
            "user_login": "tester",
        },
    ]
