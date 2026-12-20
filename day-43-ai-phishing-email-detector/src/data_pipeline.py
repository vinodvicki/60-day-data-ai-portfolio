"""Day 43 pipeline: fetch public corpora, build redacted extracts, train.

Live mode downloads the Nazario phishing mboxes (CC BY 4.0) and the
SpamAssassin ham/spam tarballs (no licence; copyright remains with
senders) into git-ignored cache files, writes redacted truncated
extracts under data/raw/, records provenance in data/data_source.json,
then builds every processed CSV. ``--offline`` rebuilds the processed
CSVs byte-identically from the committed extracts, no network.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import mailbox
import re
import tarfile
from datetime import UTC, datetime
from email import policy
from email.parser import BytesParser
from html import unescape
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import requests
from scipy import sparse
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.preprocessing import StandardScaler

try:
    from src.features import (
        FEATURE_NAMES,
        dedupe_hash,
        engineered_features,
        group_hash,
        lexicon_score,
        redact,
    )
    from src.model import (
        calibration_bins,
        choose_threshold,
        expected_calibration_error,
        metrics_at_threshold,
        ranking_metrics,
    )
except ImportError:  # pragma: no cover - direct script execution
    from features import (  # type: ignore[no-redef]
        FEATURE_NAMES,
        dedupe_hash,
        engineered_features,
        group_hash,
        lexicon_score,
        redact,
    )
    from model import (  # type: ignore[no-redef]
        calibration_bins,
        choose_threshold,
        expected_calibration_error,
        metrics_at_threshold,
        ranking_metrics,
    )

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
SEED = 42
MAX_FPR = 0.01

SOURCES: dict[str, dict[str, str]] = {
    "nazario_2023": {
        "url": "https://monkey.org/~jose/phishing/phishing-2023",
        "cache": "cache_phishing-2023.mbox",
        "label": "1",
        "source": "nazario_phishing_2023",
        "year": "2023",
    },
    "nazario_2024": {
        "url": "https://monkey.org/~jose/phishing/phishing-2024",
        "cache": "cache_phishing-2024.mbox",
        "label": "1",
        "source": "nazario_phishing_2024",
        "year": "2024",
    },
    "easy_ham": {
        "url": (
            "https://spamassassin.apache.org/old/publiccorpus/"
            "20030228_easy_ham.tar.bz2"
        ),
        "cache": "cache_easy_ham.tar.bz2",
        "label": "0",
        "source": "spamassassin_easy_ham",
        "year": "2003",
    },
    "hard_ham": {
        "url": (
            "https://spamassassin.apache.org/old/publiccorpus/"
            "20030228_hard_ham.tar.bz2"
        ),
        "cache": "cache_hard_ham.tar.bz2",
        "label": "0",
        "source": "spamassassin_hard_ham",
        "year": "2003",
    },
    "spam": {
        "url": (
            "https://spamassassin.apache.org/old/publiccorpus/" "20030228_spam.tar.bz2"
        ),
        "cache": "cache_spam.tar.bz2",
        "label": "1",
        "source": "spamassassin_spam_transfer",
        "year": "2003",
    },
}

TAG_RE = re.compile(r"<[^>]+>")
DOMAIN_RE = re.compile(r"@([\w.-]+)")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def download(url: str, dest: Path) -> None:
    if dest.exists() and dest.stat().st_size > 0:
        return
    response = requests.get(
        url,
        timeout=120,
        headers={"User-Agent": "60-day-portfolio day-43 research fetch"},
    )
    response.raise_for_status()
    dest.write_bytes(response.content)


def _body_text(message: Any) -> tuple[str, int, int]:
    """Return (plain text, has_html, has_attachment) from an e-mail."""
    plain: list[str] = []
    html: list[str] = []
    has_attachment = 0
    parts = message.walk() if message.is_multipart() else [message]
    for part in parts:
        disposition = str(part.get("Content-Disposition") or "")
        if "attachment" in disposition:
            has_attachment = 1
            continue
        ctype = part.get_content_type()
        if ctype not in ("text/plain", "text/html"):
            continue
        try:
            content = part.get_content()
        except Exception:  # noqa: BLE001 - malformed MIME part
            payload = part.get_payload(decode=True) or b""
            content = payload.decode("utf-8", errors="replace")
        if not isinstance(content, str):
            content = str(content)
        if ctype == "text/plain":
            plain.append(content)
        else:
            html.append(unescape(TAG_RE.sub(" ", content)))
    text = "\n".join(plain) if plain else "\n".join(html)
    return text, int(bool(html)), has_attachment


def parse_message(raw: bytes) -> dict[str, Any] | None:
    try:
        message = BytesParser(policy=policy.default).parsebytes(raw)
    except Exception:  # noqa: BLE001 - unparseable message
        return None
    subject = str(message.get("Subject") or "")
    if "FOLDER INTERNAL DATA" in subject:
        return None
    sender = str(message.get("From") or "")
    match = DOMAIN_RE.search(sender)
    domain = match.group(1).lower() if match else "unknown"
    body, has_html, has_attachment = _body_text(message)
    return {
        "subject": redact(subject)[:160],
        "text": redact(body)[:1200],
        "sender_domain_hash": hashlib.sha256(domain.encode()).hexdigest()[:12],
        "has_html": has_html,
        "has_attachment": has_attachment,
    }


def extract_source(key: str, cache_path: Path) -> tuple[pd.DataFrame, dict[str, int]]:
    meta = SOURCES[key]
    rows: list[dict[str, Any]] = []
    seen: set[str] = set()
    stats = {
        "parsed": 0,
        "dropped_placeholder_or_unparseable": 0,
        "dropped_empty": 0,
        "dropped_duplicate": 0,
        "kept": 0,
    }
    raw_messages: list[bytes] = []
    if cache_path.suffix == ".mbox":
        box = mailbox.mbox(str(cache_path))
        raw_messages = [msg.as_bytes() for msg in box]
    else:
        with tarfile.open(cache_path) as tar:
            for member in tar.getmembers():
                if not member.isfile() or member.name.endswith("/cmds"):
                    continue
                handle = tar.extractfile(member)
                if handle is not None:
                    raw_messages.append(handle.read())
    for raw in raw_messages:
        stats["parsed"] += 1
        parsed = parse_message(raw)
        if parsed is None:
            stats["dropped_placeholder_or_unparseable"] += 1
            continue
        if len(str(parsed["text"]).strip()) < 10 and not str(parsed["subject"]).strip():
            stats["dropped_empty"] += 1
            continue
        digest = dedupe_hash(str(parsed["subject"]), str(parsed["text"]))
        if digest in seen:
            stats["dropped_duplicate"] += 1
            continue
        seen.add(digest)
        rows.append(
            {
                "msg_id": f"{meta['source']}-{len(rows):04d}",
                "label": int(meta["label"]),
                "source": meta["source"],
                "year": int(meta["year"]),
                **parsed,
            }
        )
    stats["kept"] = len(rows)
    return pd.DataFrame(rows), stats


def build_extracts() -> dict[str, Any]:
    RAW.mkdir(parents=True, exist_ok=True)
    frames: dict[str, pd.DataFrame] = {}
    provenance: dict[str, Any] = {}
    for key, meta in SOURCES.items():
        cache = RAW / meta["cache"]
        download(meta["url"], cache)
        frame, stats = extract_source(key, cache)
        frames[key] = frame
        provenance[key] = {
            "url": meta["url"],
            "cache_file": meta["cache"],
            "sha256": sha256_file(cache),
            "bytes": cache.stat().st_size,
            **stats,
        }
        print(key, stats)
    phishing = pd.concat([frames["nazario_2023"], frames["nazario_2024"]])
    ham = pd.concat([frames["easy_ham"], frames["hard_ham"]])
    # Global dedupe across the two phishing years / ham subsets.
    for name, frame in (("phishing", phishing), ("ham", ham)):
        digests = [
            dedupe_hash(str(s), str(t))
            for s, t in zip(frame["subject"], frame["text"], strict=True)
        ]
        keep = ~pd.Series(digests, index=frame.index).duplicated()
        provenance[f"{name}_global_duplicates_removed"] = int((~keep).sum())
        frame = frame[keep].reset_index(drop=True)
        if name == "phishing":
            phishing = frame
        else:
            ham = frame
    phishing.to_csv(RAW / "nazario_phishing_extract.csv", index=False)
    # Split ham extract into thirds so every committed file is <1 MB.
    bounds = [0, len(ham) // 3, 2 * len(ham) // 3, len(ham)]
    for i in range(3):
        ham.iloc[bounds[i] : bounds[i + 1]].to_csv(
            RAW / f"spamassassin_ham_extract_part{i + 1}.csv", index=False
        )
    frames["spam"].to_csv(RAW / "spamassassin_spam_extract.csv", index=False)
    return provenance


def load_extracts() -> tuple[pd.DataFrame, pd.DataFrame]:
    phishing = pd.read_csv(RAW / "nazario_phishing_extract.csv").fillna(
        {"subject": "", "text": ""}
    )
    ham = pd.concat(
        [pd.read_csv(RAW / f"spamassassin_ham_extract_part{i}.csv") for i in (1, 2, 3)],
        ignore_index=True,
    ).fillna({"subject": "", "text": ""})
    spam = pd.read_csv(RAW / "spamassassin_spam_extract.csv").fillna(
        {"subject": "", "text": ""}
    )
    main = pd.concat([phishing, ham], ignore_index=True)
    return main, spam


def assign_splits(frame: pd.DataFrame) -> pd.DataFrame:
    frame = frame.copy()
    frame["group"] = [
        group_hash(str(s), str(d))
        for s, d in zip(frame["subject"], frame["sender_domain_hash"], strict=True)
    ]
    y = frame["label"].to_numpy(dtype=int)
    groups = frame["group"].to_numpy()
    splitter = StratifiedGroupKFold(5, shuffle=True, random_state=SEED)
    rest_idx, test_idx = next(splitter.split(frame, y, groups))
    splitter2 = StratifiedGroupKFold(4, shuffle=True, random_state=SEED)
    train_rel, val_rel = next(
        splitter2.split(frame.iloc[rest_idx], y[rest_idx], groups[rest_idx])
    )
    split = np.array(["train"] * len(frame), dtype=object)
    split[test_idx] = "test"
    split[rest_idx[val_rel]] = "validation"
    split[rest_idx[train_rel]] = "train"
    frame["split"] = split
    for a, b in (("train", "validation"), ("train", "test"), ("validation", "test")):
        overlap = set(frame.loc[frame.split == a, "group"]) & set(
            frame.loc[frame.split == b, "group"]
        )
        assert not overlap, f"group leakage {a}/{b}: {len(overlap)}"
    return frame


def feature_matrix(frame: pd.DataFrame) -> np.ndarray:
    rows = [
        engineered_features(
            str(r.subject), str(r.text), int(r.has_html), int(r.has_attachment)
        )
        for r in frame.itertuples()
    ]
    return np.array([[row[name] for name in FEATURE_NAMES] for row in rows])


def fit_model(
    train: pd.DataFrame, use_engineered: bool
) -> tuple[TfidfVectorizer, StandardScaler | None, LogisticRegression]:
    vectorizer = TfidfVectorizer(
        ngram_range=(1, 2), min_df=2, max_features=5000, sublinear_tf=True
    )
    x_text = vectorizer.fit_transform(train["subject"] + " " + train["text"])
    scaler: StandardScaler | None = None
    x: Any = x_text
    if use_engineered:
        scaler = StandardScaler()
        x_eng = scaler.fit_transform(feature_matrix(train))
        x = sparse.hstack([x_text, sparse.csr_matrix(x_eng)]).tocsr()
    clf = LogisticRegression(
        C=1.0, class_weight="balanced", max_iter=1000, random_state=SEED
    )
    clf.fit(x, train["label"].to_numpy(dtype=int))
    return vectorizer, scaler, clf


def predict_scores(
    frame: pd.DataFrame,
    vectorizer: TfidfVectorizer,
    scaler: StandardScaler | None,
    clf: LogisticRegression,
) -> np.ndarray:
    x_text = vectorizer.transform(frame["subject"] + " " + frame["text"])
    x: Any = x_text
    if scaler is not None:
        x_eng = scaler.transform(feature_matrix(frame))
        x = sparse.hstack([x_text, sparse.csr_matrix(x_eng)]).tocsr()
    scores: np.ndarray = clf.predict_proba(x)[:, 1]
    return scores


def _round(frame: pd.DataFrame, digits: int = 6) -> pd.DataFrame:
    out = frame.copy()
    for col in out.select_dtypes(include=["float"]).columns:
        out[col] = out[col].round(digits)
    return out


def build_processed() -> dict[str, Any]:
    PROCESSED.mkdir(parents=True, exist_ok=True)
    main, spam = load_extracts()
    frame = assign_splits(main)
    train = frame[frame.split == "train"].reset_index(drop=True)
    val = frame[frame.split == "validation"].reset_index(drop=True)
    test = frame[frame.split == "test"].reset_index(drop=True)

    prevalence = float(train["label"].mean())
    lex_val = np.array(
        [
            lexicon_score(str(r.subject), str(r.text), int(r.has_html))
            for r in val.itertuples()
        ]
    )
    lex_test = np.array(
        [
            lexicon_score(str(r.subject), str(r.text), int(r.has_html))
            for r in test.itertuples()
        ]
    )
    lex_threshold = choose_threshold(val["label"].tolist(), lex_val.tolist())

    candidates: dict[str, dict[str, Any]] = {}
    for name, use_eng in (("tfidf_logreg", False), ("tfidf_engineered_logreg", True)):
        vec, scaler, clf = fit_model(train, use_eng)
        val_scores = predict_scores(val, vec, scaler, clf)
        candidates[name] = {
            "vec": vec,
            "scaler": scaler,
            "clf": clf,
            "val_scores": val_scores,
            "val_pr_auc": ranking_metrics(val["label"].tolist(), val_scores.tolist())[
                "pr_auc"
            ],
        }
    winner_name = max(candidates, key=lambda k: candidates[k]["val_pr_auc"])
    # Pre-registered complexity rule: engineered must win outright.
    if (
        candidates["tfidf_engineered_logreg"]["val_pr_auc"]
        <= candidates["tfidf_logreg"]["val_pr_auc"]
    ):
        winner_name = "tfidf_logreg"
    winner = candidates[winner_name]
    threshold = choose_threshold(
        val["label"].tolist(), winner["val_scores"].tolist(), MAX_FPR
    )
    test_scores = predict_scores(test, winner["vec"], winner["scaler"], winner["clf"])
    val_scores = winner["val_scores"]

    metric_rows: list[dict[str, Any]] = []

    def add_metrics(
        model: str, split: str, y: pd.Series, scores: np.ndarray, thr: float
    ) -> None:
        row: dict[str, Any] = {"model": model, "split": split}
        row.update(ranking_metrics(y.tolist(), scores.tolist()))
        row.update(metrics_at_threshold(y.tolist(), scores.tolist(), thr))
        metric_rows.append(row)

    add_metrics(
        "prevalence_baseline",
        "test",
        test["label"],
        np.full(len(test), prevalence),
        0.5,
    )
    add_metrics("lexicon_baseline", "validation", val["label"], lex_val, lex_threshold)
    add_metrics("lexicon_baseline", "test", test["label"], lex_test, lex_threshold)
    for name, cand in candidates.items():
        cand_thr = choose_threshold(
            val["label"].tolist(), cand["val_scores"].tolist(), MAX_FPR
        )
        cand_test = predict_scores(test, cand["vec"], cand["scaler"], cand["clf"])
        add_metrics(name, "validation", val["label"], cand["val_scores"], cand_thr)
        add_metrics(name, "test", test["label"], cand_test, cand_thr)
        cand["test_scores"] = cand_test
        cand["threshold"] = cand_thr
    add_metrics(winner_name + "_at_0.50", "test", test["label"], test_scores, 0.5)
    metrics = _round(pd.DataFrame(metric_rows))
    metrics.to_csv(PROCESSED / "model_metrics.csv", index=False)

    for split_name, part, scores in (
        ("validation", val, val_scores),
        ("test", test, test_scores),
    ):
        pred = part[["msg_id", "label", "source", "year"]].copy()
        pred["score"] = np.round(scores, 6)
        pred["predicted"] = (scores >= threshold).astype(int)
        pred.to_csv(PROCESSED / f"{split_name}_predictions.csv", index=False)

    sweep_rows = []
    for thr in np.arange(0.01, 1.0, 0.01):
        row = metrics_at_threshold(
            val["label"].tolist(), val_scores.tolist(), float(thr)
        )
        row_v: dict[str, Any] = {**row, "split": "validation"}
        sweep_rows.append(row_v)
        row_t = metrics_at_threshold(
            test["label"].tolist(), test_scores.tolist(), float(thr)
        )
        row_tt: dict[str, Any] = {**row_t, "split": "test"}
        sweep_rows.append(row_tt)
    _round(pd.DataFrame(sweep_rows)).to_csv(
        PROCESSED / "threshold_sweep.csv", index=False
    )

    bins = calibration_bins(test["label"].tolist(), test_scores.tolist())
    _round(bins).to_csv(PROCESSED / "calibration_bins.csv", index=False)
    ece = expected_calibration_error(bins)

    # Subgroups at the frozen threshold.
    sub_rows: list[dict[str, Any]] = []
    test_pred = (test_scores >= threshold).astype(int)
    for source, part in test.groupby("source"):
        mask = (test["source"] == source).to_numpy()
        y_part = test.loc[mask, "label"]
        rate = float(test_pred[mask].mean())
        sub_rows.append(
            {
                "slice": str(source),
                "n": int(mask.sum()),
                "label_rate": float(y_part.mean()),
                "flag_rate": rate,
                "error_rate": float((test_pred[mask] != y_part.to_numpy()).mean()),
            }
        )
    _round(pd.DataFrame(sub_rows)).to_csv(
        PROCESSED / "subgroup_metrics.csv", index=False
    )

    # Error cases (redacted subject only).
    errors = test.assign(score=test_scores, predicted=test_pred)
    errors = errors[errors["predicted"] != errors["label"]].copy()
    errors["error_type"] = np.where(errors["label"] == 1, "FN", "FP")
    errors = errors.sort_values(["error_type", "score"], ascending=[True, False])
    errors[
        ["msg_id", "error_type", "label", "source", "year", "score", "subject"]
    ].fillna({"subject": "(no subject)"}).assign(
        score=lambda d: d["score"].round(6)
    ).to_csv(
        PROCESSED / "error_cases.csv", index=False
    )

    # Vocabulary / coefficients for dashboard + explanations.
    vec_w: TfidfVectorizer = winner["vec"]
    clf_w: LogisticRegression = winner["clf"]
    terms = vec_w.get_feature_names_out()
    coefs = clf_w.coef_[0][: len(terms)]
    vocab = (
        pd.DataFrame(
            {
                "term": terms,
                "idf": vec.idf_,
                "coefficient": coefs,
            }
        )
        .sort_values("term")
        .reset_index(drop=True)
    )
    _round(vocab).to_csv(PROCESSED / "model_vocab.csv", index=False)
    top = pd.concat(
        [
            vocab.nlargest(25, "coefficient").assign(direction="phishing"),
            vocab.nsmallest(25, "coefficient").assign(direction="legitimate"),
        ]
    )
    _round(top).to_csv(PROCESSED / "top_terms.csv", index=False)

    eng_rows: list[dict[str, Any]] = []
    scaler = winner["scaler"]
    for i, name in enumerate(FEATURE_NAMES):
        eng_rows.append(
            {
                "feature": name,
                "scaler_mean": float(scaler.mean_[i]) if scaler else 0.0,
                "scaler_scale": float(scaler.scale_[i]) if scaler else 1.0,
                "coefficient": (
                    float(clf_w.coef_[0][len(terms) + i]) if scaler else 0.0
                ),
                "intercept": float(clf_w.intercept_[0]),
                "threshold": float(threshold),
                "winner": winner_name,
            }
        )
    _round(pd.DataFrame(eng_rows)).to_csv(
        PROCESSED / "engineered_model.csv", index=False
    )

    feat = pd.DataFrame(feature_matrix(frame), columns=FEATURE_NAMES)
    feat["label"] = frame["label"].to_numpy()
    summary = (
        feat.groupby("label")
        .mean()
        .T.reset_index()
        .rename(columns={"index": "feature", 0: "legitimate_mean", 1: "phishing_mean"})
    )
    _round(summary).to_csv(PROCESSED / "feature_summary.csv", index=False)

    frame[["msg_id", "label", "source", "year", "group", "split"]].to_csv(
        PROCESSED / "split_assignments.csv", index=False
    )

    # Sensitivities: temporal 2023->2024 and spam transfer.
    sens_rows: list[dict[str, Any]] = []
    train_2023 = train[train["source"] != "nazario_phishing_2024"]
    vec_t, scaler_t, clf_t = fit_model(
        train_2023.reset_index(drop=True), winner_name.endswith("engineered_logreg")
    )
    test_2024 = test[test["source"] != "nazario_phishing_2023"]
    scores_t = predict_scores(test_2024.reset_index(drop=True), vec_t, scaler_t, clf_t)
    sens_t: dict[str, Any] = {
        "sensitivity": "temporal_2023_to_2024",
        "n": len(test_2024),
    }
    sens_t.update(ranking_metrics(test_2024["label"].tolist(), scores_t.tolist()))
    sens_t.update(
        metrics_at_threshold(test_2024["label"].tolist(), scores_t.tolist(), threshold)
    )
    sens_rows.append(sens_t)

    spam_scores = predict_scores(spam, winner["vec"], winner["scaler"], winner["clf"])
    sens_rows.append(
        {
            "sensitivity": "spamassassin_spam_transfer",
            "n": len(spam),
            "pr_auc": float("nan"),
            "roc_auc": float("nan"),
            "brier": float(np.mean((spam_scores - 1) ** 2)),
            "threshold": float(threshold),
            "precision": float("nan"),
            "recall": float((spam_scores >= threshold).mean()),
            "fpr": float("nan"),
            "f1": float("nan"),
            "tp": float((spam_scores >= threshold).sum()),
            "fp": 0.0,
            "tn": 0.0,
            "fn": float((spam_scores < threshold).sum()),
        }
    )
    _round(pd.DataFrame(sens_rows)).to_csv(
        PROCESSED / "sensitivity_metrics.csv", index=False
    )

    summary_info: dict[str, Any] = {
        "winner": winner_name,
        "threshold": float(threshold),
        "lexicon_threshold": float(lex_threshold),
        "prevalence_train": prevalence,
        "ece_test": ece,
        "counts": {
            "total": len(frame),
            "phishing": int((frame.label == 1).sum()),
            "legitimate": int((frame.label == 0).sum()),
            "train": len(train),
            "validation": len(val),
            "test": len(test),
            "groups": int(frame["group"].nunique()),
            "spam_transfer": len(spam),
        },
    }
    print(json.dumps(summary_info, indent=2))
    return summary_info


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--offline",
        action="store_true",
        help="rebuild processed CSVs from committed extracts",
    )
    parser.add_argument(
        "--use-cache",
        action="store_true",
        help="alias: reuse cache downloads if present",
    )
    args = parser.parse_args()
    if args.offline:
        build_processed()
        return
    provenance = build_extracts()
    info = build_processed()
    source_doc = {
        "day": 43,
        "title": "AI Phishing Email Detector",
        "fetched_at_utc": datetime.now(UTC).isoformat(),
        "synthetic": False,
        "licences": {
            "nazario": "CC BY 4.0 (attribution: Jose Nazario), verified "
            "in source README.txt and LICENSE.txt",
            "spamassassin": "No licence granted; copyright remains with "
            "original senders (corpus readme.html). "
            "Offered for spam-filter testing; never send "
            "into a live system.",
        },
        "sources": provenance,
        "model_summary": info,
        "redaction": "URLs->urltoken, e-mail addresses->emailtoken, "
        "4+ digit runs->numtoken; subject<=160 chars, "
        "body<=1200 chars; recipient headers dropped; "
        "sender domain stored as SHA-256 prefix only.",
    }
    (ROOT / "data" / "data_source.json").write_text(
        json.dumps(source_doc, indent=2) + "\n"
    )


if __name__ == "__main__":
    main()
