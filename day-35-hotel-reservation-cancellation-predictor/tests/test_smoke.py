"""Documentation/language smoke: honesty rules present, no causal claims."""

from __future__ import annotations

import re
from pathlib import Path

ROOT: Path = Path(__file__).resolve().parents[1]
DOCS = ["README.md", "outputs/insights_summary.md", "docs/model_card.md"]


def _read(relative: str) -> str:
    return (ROOT / relative).read_text(encoding="utf-8")


def test_docs_exist_with_attribution() -> None:
    for relative in DOCS:
        text = _read(relative)
        assert "Antonio" in text, relative
        assert "CC BY 4.0" in text, relative


def test_no_causal_language() -> None:
    banned = re.compile(
        r"\b(causes|caused by|drives cancellations|leads to cancellation)\b",
        re.IGNORECASE,
    )
    for relative in DOCS:
        assert not banned.search(_read(relative)), relative


def test_leakage_and_nonuse_statements_present() -> None:
    readme = _read("README.md").lower()
    assert "leakage" in readme
    assert "never" in readme and "refuse" in readme
    card = _read("docs/model_card.md").lower()
    assert "reservation_status" in card
    assert "assigned_room_type" in card


def test_no_currency_symbol_for_adr() -> None:
    for relative in DOCS:
        text = _read(relative)
        assert "€" not in text, relative
