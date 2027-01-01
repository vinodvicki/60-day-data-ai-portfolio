"""Frozen 30-skill lexicon, reference profile, and text extraction.

The lexicon is committed data (``data/lexicon.csv``, lexicon v1 frozen
2027-01-01 in plan section 4.2 before the snapshot fetch); this module
reads and validates it, never rewrites it. Skills are matched on the
HTML-stripped description only — title text is the role classifier's
input and reusing it for skills would be circular.
"""

from __future__ import annotations

import csv
import html
import re
from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path

PROFILE_LEVELS: frozenset[str] = frozenset({"have", "learning", "none"})


@dataclass(frozen=True)
class LexiconEntry:
    """One frozen skill: order, name, category, compiled pattern."""

    skill_order: int
    skill: str
    category: str
    pattern: re.Pattern[str]
    pattern_text: str
    flags: str
    notes: str


@dataclass(frozen=True)
class ProfileEntry:
    """One illustrative reference-profile row."""

    skill: str
    profile_level: str
    profile_note: str


def load_lexicon(path: Path) -> list[LexiconEntry]:
    """Load and validate the frozen lexicon CSV (exactly 30 skills)."""
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    if len(rows) != 30:
        raise ValueError(f"lexicon must have exactly 30 rows, got {len(rows)}")
    entries: list[LexiconEntry] = []
    seen: set[str] = set()
    for row in rows:
        skill = (row.get("skill") or "").strip()
        if not skill or skill in seen:
            raise ValueError(f"duplicate or blank skill in lexicon: {skill!r}")
        seen.add(skill)
        flags = (row.get("flags") or "").strip()
        if flags not in ("", "i"):
            raise ValueError(f"unsupported lexicon flags {flags!r} for {skill}")
        pattern_text = row.get("pattern") or ""
        try:
            compiled = re.compile(pattern_text, re.IGNORECASE if flags == "i" else 0)
        except re.error as exc:
            raise ValueError(f"bad regex for skill {skill}: {exc}") from exc
        entries.append(
            LexiconEntry(
                skill_order=int(row["skill_order"]),
                skill=skill,
                category=(row.get("category") or "").strip(),
                pattern=compiled,
                pattern_text=pattern_text,
                flags=flags,
                notes=(row.get("notes") or "").strip(),
            )
        )
    entries.sort(key=lambda entry: entry.skill_order)
    if [entry.skill_order for entry in entries] != list(range(1, 31)):
        raise ValueError("lexicon skill_order must be 1..30")
    return entries


def load_reference_profile(
    path: Path, lexicon: list[LexiconEntry]
) -> list[ProfileEntry]:
    """Load the illustrative profile; skills must equal the lexicon's."""
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    profile: list[ProfileEntry] = []
    seen: set[str] = set()
    for row in rows:
        skill = (row.get("skill") or "").strip()
        level = (row.get("profile_level") or "").strip()
        if skill in seen:
            raise ValueError(f"duplicate profile skill: {skill!r}")
        seen.add(skill)
        if level not in PROFILE_LEVELS:
            raise ValueError(f"bad profile_level {level!r} for {skill}")
        profile.append(
            ProfileEntry(
                skill=skill,
                profile_level=level,
                profile_note=(row.get("profile_note") or "").strip(),
            )
        )
    lexicon_skills = [entry.skill for entry in lexicon]
    if seen != set(lexicon_skills):
        raise ValueError("reference profile skills must equal lexicon skills")
    order = {skill: index for index, skill in enumerate(lexicon_skills)}
    profile.sort(key=lambda entry: order[entry.skill])
    return profile


class _TextExtractor(HTMLParser):
    """Collect visible text, separating block elements with spaces."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []

    def handle_data(self, data: str) -> None:
        self.parts.append(data)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"p", "br", "li", "div", "h1", "h2", "h3", "h4", "tr"}:
            self.parts.append(" ")


def strip_html(raw: str) -> str:
    """Strip HTML tags, unescape entities, collapse whitespace."""
    if not raw:
        return ""
    parser = _TextExtractor()
    parser.feed(raw)
    parser.close()
    text = html.unescape(" ".join(parser.parts))
    return " ".join(text.split())


def extract_mentions(text: str, lexicon: list[LexiconEntry]) -> dict[str, bool]:
    """Return {skill: mentioned} for stripped description text only."""
    return {entry.skill: bool(entry.pattern.search(text)) for entry in lexicon}
