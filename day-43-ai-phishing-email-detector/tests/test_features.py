"""Redaction, artefact scrub and engineered-feature tests."""

from __future__ import annotations

from src.features import (
    FEATURE_NAMES,
    dedupe_hash,
    engineered_features,
    group_hash,
    lexicon_score,
    normalise_template,
    redact,
)


def test_redact_url_email_digits() -> None:
    out = redact("Go to https://evil.example/x or mail a@b.com ref 123456")
    assert "urltoken" in out and "emailtoken" in out and "numtoken" in out
    assert "evil.example" not in out and "a@b.com" not in out


def test_redact_scrubs_corpus_artefacts() -> None:
    out = redact("From jose at monkey org via spamassassin taint")
    for token in ("jose", "monkey", "spamassassin", "taint", " org "):
        assert token not in f" {out.lower()} "


def test_normalise_template_strips_digits_and_punct() -> None:
    assert normalise_template("Verify NOW!! #123") == "verify now"


def test_group_hash_template_plus_domain() -> None:
    assert group_hash("Verify 123", "abc") == group_hash("verify 999", "abc")
    assert group_hash("Verify", "abc") != group_hash("Verify", "xyz")


def test_dedupe_hash_ignores_case_and_digits() -> None:
    assert dedupe_hash("Hi 123", "Body 456") == dedupe_hash("hi", "body")


def test_engineered_features_keys_and_counts() -> None:
    feats = engineered_features(
        "URGENT verify!", "password urltoken urltoken !!!", has_html=1
    )
    assert list(feats) == FEATURE_NAMES
    assert feats["url_count"] == 2
    assert feats["credential_hits"] >= 1
    assert feats["has_html"] == 1


def test_lexicon_score_range_and_ordering() -> None:
    phishy = lexicon_score(
        "URGENT verify your account",
        "password suspended immediately urltoken !!!",
        has_html=1,
    )
    calm = lexicon_score("Lunch tomorrow", "see you at noon, thanks")
    assert 0 <= calm < phishy < 1
