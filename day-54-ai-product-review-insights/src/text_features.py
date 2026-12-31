"""Tokeniser, stopwords, original lexicon and lexicon scorer (plan §4.1–4.3).

This is the one auditable file for every word list in the project. The
positive/negative lexicon below was authored from general English
evaluative vocabulary *before* first validation against the rating
labels and is never tuned against those labels afterwards (plan §4.2).
It contains no topic nouns, no star/rating words and no ``recommend*``
word, so validation against ``Recommended IND`` is not inflated by the
explicit phrase "would recommend". Text features come from the review
body only; rating, recommend flag, title, age, clothing ID and
categories are never features (deny-list, plan §4.1).
"""

from __future__ import annotations

import re
from dataclasses import dataclass

# ---------------------------------------------------------------------------
# Tokeniser (shared by the lexicon scorer and TF-IDF, plan §4.3)
# ---------------------------------------------------------------------------

_TOKEN_RE = re.compile(r"[a-z]+(?:'[a-z]+)?")
_SUFFIXES = ("'s", "'re", "'ve", "'ll", "'d")


def tokenise(text: str) -> list[str]:
    """Lowercase tokenisation with ``n't`` split into its own token.

    Curly apostrophes become straight ones; tokens match
    ``[a-z]+(?:'[a-z]+)?``; ``don't`` -> ``["do", "n't"]`` and trailing
    ``'s/'re/'ve/'ll/'d`` suffixes are stripped. Numbers and punctuation
    are dropped.
    """
    lowered = text.replace("\u2019", "'").lower()
    tokens: list[str] = []
    for raw in _TOKEN_RE.findall(lowered):
        if raw.endswith("n't") and len(raw) > 3:
            tokens.append(raw[:-3])
            tokens.append("n't")
            continue
        for suffix in _SUFFIXES:
            if raw.endswith(suffix) and len(raw) > len(suffix):
                raw = raw[: -len(suffix)]
                break
        tokens.append(raw)
    return tokens


# ---------------------------------------------------------------------------
# Stopwords for TF-IDF (own-code list, plan §4.3). Negators are retained so
# bigrams like "not flattering" survive; intensifiers are stopwords here.
# ---------------------------------------------------------------------------

STOPWORDS: frozenset[str] = frozenset("""
    a about above after again against all am an and any are as at be because
    been before being below between both but by could did do does doing down
    during each few for from further had has have having he her here hers
    herself him himself his how i if in into is it its itself just me more
    most my of off on once only or other our ours ourselves out over own
    same she should some such than that the their theirs them themselves
    then there these they this those through to too under until up very was
    we were what when where which while who whom why will with would you
    your yours yourself yourselves
    really so extremely absolutely truly incredibly super
    retailer item product
    """.split())  # noqa: SIM905 - auditable word list

# ---------------------------------------------------------------------------
# Lexicon (original lists, >= 80 words per polarity, disjoint, plan §4.2).
# Only words whose polarity does not depend on a topic noun are kept:
# ambiguous size/fabric words (tight, loose, thin, sheer) are excluded.
# ---------------------------------------------------------------------------

POSITIVE_WORDS: frozenset[str] = frozenset("""
    adorable adore adored amazing awesome beautiful best breathable brilliant
    charming chic classy comfortable comfy compliment compliments cosy cozy cute
    dazzling delightful divine dreamy durable effortless elegant excellent
    fabulous fantastic fashionable favorite favourite feminine flattering fresh
    glamorous good gorgeous graceful grateful great happy impressed impressive
    incredible irresistible light lively love loved lovely loves loving
    luxurious magnificent marvelous nice outstanding perfect phenomenal playful
    pleased pretty quality radiant refined remarkable resilient rich satisfied
    sensational silky sleek slimming smart smooth soft sophisticated spectacular
    splendid splendidly stunning sturdy stylish superb superbly tasteful
    terrific timeless treasured unique valuable versatile vibrant vivid wearable
    whimsical wonderful worthy youthful yummy
    """.split())  # noqa: SIM905 - auditable word list

NEGATIVE_WORDS: frozenset[str] = frozenset("""
    annoying atrocious awful bad badly baggy blotchy boring bulky cheap clunky
    coarse cramped crumpled damaged dated defective dented dingy disappointed
    disappointing discolored discoloured disgusting drab dreadful droopy dull
    faded flimsy frayed frumpy garish gaudy grimy grubby hate hated hideous
    horrible inferior irritating itchy lackluster lumpy mediocre misshapen musty
    nasty nauseating obnoxious offensive outdated overpriced pathetic peeling
    pilled pilling poor poorly ragged ratty regret regrettable regretted
    repulsive revolting ridiculous ripped rough scratchy shabby shapeless shoddy
    shrank shrinking sloppy smelly stained stiff stretched tacky tasteless
    terrible threadbare torn ugly unappealing unbecoming uncomfortable
    unflattering unfortunate unfortunately unseemly unsightly unwearable useless
    vile waste worst wretched wrinkled
    """.split())  # noqa: SIM905 - auditable word list

NEGATORS: frozenset[str] = frozenset(
    {
        "not",
        "no",
        "never",
        "n't",
        "cannot",
        "can't",
        "don't",
        "didn't",
        "isn't",
        "wasn't",
        "aren't",
        "won't",
        "wouldn't",
        "couldn't",
        "shouldn't",
        "hardly",
        "barely",
    }
)

INTENSIFIERS: frozenset[str] = frozenset(
    {
        "very",
        "really",
        "so",
        "extremely",
        "absolutely",
        "truly",
        "incredibly",
        "super",
    }
)

DIMINISHERS: frozenset[str] = frozenset({"slightly", "somewhat", "kinda", "fairly"})

INTENSIFIER_WEIGHT = 1.5
DIMINISHER_WEIGHT = 0.5
NEGATION_WINDOW = 3
MODIFIER_WINDOW = 2


@dataclass(frozen=True)
class LexiconResult:
    """One review's lexicon score (plan §4.2 exact scorer)."""

    score: float
    normalised_score: float
    label: str  # "positive" | "negative" | "neutral"
    positive_hits: int
    negative_hits: int


def score_text(text: str) -> LexiconResult:
    """Score review text with the locked lexicon rules.

    Base weight 1.0 per hit. A negator flips the next lexicon hit within
    3 tokens (consumed on use; a second negator resets the window — no
    double-negation toggling). An intensifier/diminisher multiplies the
    next hit within 2 tokens by 1.5 / 0.5. Label is by sign; a tie or no
    hits is neutral. Hit counts are by final signed polarity.
    """
    tokens = tokenise(text)
    score = 0.0
    total_abs = 0.0
    positive_hits = 0
    negative_hits = 0
    negate_until = -1
    multiplier = 1.0
    multiplier_until = -1
    for index, token in enumerate(tokens):
        if token in NEGATORS:
            negate_until = index + NEGATION_WINDOW
            continue
        if token in INTENSIFIERS:
            multiplier = INTENSIFIER_WEIGHT
            multiplier_until = index + MODIFIER_WINDOW
            continue
        if token in DIMINISHERS:
            multiplier = DIMINISHER_WEIGHT
            multiplier_until = index + MODIFIER_WINDOW
            continue
        if token in POSITIVE_WORDS:
            sign = 1.0
        elif token in NEGATIVE_WORDS:
            sign = -1.0
        else:
            continue
        weight = multiplier if index <= multiplier_until else 1.0
        if index <= negate_until:
            sign = -sign
        signed = sign * weight
        score += signed
        total_abs += abs(signed)
        if signed > 0:
            positive_hits += 1
        else:
            negative_hits += 1
        negate_until = -1
        multiplier = 1.0
        multiplier_until = -1
    normalised = score / total_abs if total_abs > 0 else 0.0
    if score > 0:
        label = "positive"
    elif score < 0:
        label = "negative"
    else:
        label = "neutral"
    return LexiconResult(
        score=score,
        normalised_score=normalised,
        label=label,
        positive_hits=positive_hits,
        negative_hits=negative_hits,
    )


def rating_band(rating: int) -> str:
    """Locked rating bands: 1–2 negative, 3 mixed, 4–5 positive."""
    if rating in (1, 2):
        return "negative"
    if rating == 3:
        return "mixed"
    if rating in (4, 5):
        return "positive"
    raise ValueError(f"rating out of range 1-5: {rating!r}")
