"""Fetch/verify the workbook, write extracts, build processed tables.

Default run: download Online Retail II (UCI 502) with retry, verify
SHA-256, clean the disjoint 2009-2010 cohort, write deterministic
quarterly extracts and all 13 processed CSVs. ``--offline`` /
``--use-cache`` rebuilds processed tables from committed extracts with
no network, byte-identical. No environment versions, runtimes or
timestamps enter byte-compared tables.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import time
import urllib.error
import urllib.request
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy import sparse

try:
    from src import features, metrics, model
except ImportError:  # pragma: no cover - script-mode fallback
    import features  # type: ignore[no-redef]
    import metrics  # type: ignore[no-redef]
    import model  # type: ignore[no-redef]

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"

DOWNLOAD_URL = "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"
EXPECTED_ZIP_SHA256 = "572e36277c2390fbfde10664750731e0a86f55e33470d91919085f0408e67bfb"
EXPECTED_XLSX_SHA256 = (
    "bcbe73b35f5b7babf197fb0cb983a11f5d9ff929078d4aa53d171b1f2df2e980"
)
# Plan expected 391,850 lines before exact-duplicate removal (step 2);
# after the locked dedupe step the verified count is 385,427 (difference
# 6,423 exact duplicates). Customers/items/invoices match plan exactly.
EXPECTED_COHORT = {"lines": 385427, "customers": 4239, "items": 3998, "invoices": 18192}
ITEM_ITEM_GRID = [(beta, n) for beta in (0.0, 25.0, 100.0) for n in (10, 20, 50)]
ALS_GRID = [(16, 5.0, 0.1), (32, 5.0, 0.1), (32, 20.0, 0.1), (32, 5.0, 1.0)]
MODEL_ORDER = ["popularity", "item_item", "als"]


def fetch_workbook(raw_dir: Path = RAW_DIR, attempts: int = 4) -> Path:
    """Download zip with retry/backoff, verify hashes, extract xlsx."""
    raw_dir.mkdir(parents=True, exist_ok=True)
    zip_path = raw_dir / "online_retail_ii.zip"
    xlsx_path = raw_dir / "online_retail_II.xlsx"
    last_error: Exception | None = None
    payload: bytes | None = None
    for attempt in range(attempts):
        try:
            request = urllib.request.Request(
                DOWNLOAD_URL, headers={"User-Agent": "day52-portfolio/1.0"}
            )
            with urllib.request.urlopen(request, timeout=120) as response:
                payload = response.read()
            break
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last_error = exc
            time.sleep(2**attempt)
    if payload is None:
        raise RuntimeError(f"download failed after {attempts} attempts: {last_error}")
    digest = hashlib.sha256(payload).hexdigest()
    if digest != EXPECTED_ZIP_SHA256:
        raise ValueError(f"zip SHA-256 mismatch: {digest} != {EXPECTED_ZIP_SHA256}")
    zip_path.write_bytes(payload)
    with zipfile.ZipFile(io.BytesIO(payload)) as archive:
        names = archive.namelist()
        if names != ["online_retail_II.xlsx"]:
            raise ValueError(f"unexpected zip members: {names}")
        xlsx_bytes = archive.read(names[0])
    xlsx_digest = hashlib.sha256(xlsx_bytes).hexdigest()
    if xlsx_digest != EXPECTED_XLSX_SHA256:
        raise ValueError(
            f"xlsx SHA-256 mismatch: {xlsx_digest} != {EXPECTED_XLSX_SHA256}"
        )
    xlsx_path.write_bytes(xlsx_bytes)
    return xlsx_path


def read_workbook_cohort(
    xlsx_path: Path,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """Read sheet Year 2009-2010 only; sheet 2 is never read as data."""
    import openpyxl

    workbook = openpyxl.load_workbook(xlsx_path, read_only=True, data_only=True)
    sheet_rows = {name: int(workbook[name].max_row) - 1 for name in workbook.sheetnames}
    workbook.close()
    frame = pd.read_excel(
        xlsx_path,
        sheet_name="Year 2009-2010",
        dtype={"Invoice": str, "StockCode": str, "Description": str, "Country": str},
    )
    meta: dict[str, Any] = {
        "sheet_rows": sheet_rows,
        "customer_id_missing_sheet_2009_2010": int(frame["Customer ID"].isna().sum()),
        "description_missing_sheet_2009_2010": int(frame["Description"].isna().sum()),
    }
    cleaned, funnel = features.clean_workbook(frame)
    meta["funnel"] = funnel
    interactions = features.interactions_from_cleaned(cleaned)
    description_counts = features.description_counts_from_cleaned(cleaned)
    cohort = {
        "lines": len(cleaned),
        "customers": int(cleaned["Customer ID"].nunique()),
        "items": int(cleaned["StockCode"].nunique()),
        "invoices": int(cleaned["Invoice"].nunique()),
    }
    if cohort != EXPECTED_COHORT:
        raise ValueError(f"cohort counts {cohort} != expected {EXPECTED_COHORT}")
    meta["cohort"] = cohort
    meta["basket_lines"] = len(interactions)
    return interactions, description_counts, meta


def write_extracts(
    interactions: pd.DataFrame, description_counts: pd.DataFrame, raw_dir: Path
) -> list[dict[str, Any]]:
    """Write the 10 quarterly deterministic-gzip extracts; return inventory."""
    inventory: list[dict[str, Any]] = []
    dated = interactions.copy()
    dated["quarter"] = dated["invoice_date"].dt.to_period("Q").astype(str)
    for quarter in features.QUARTERS:
        part = dated[dated["quarter"] == quarter].drop(columns=["quarter"]).copy()
        part["invoice_date"] = part["invoice_date"].dt.strftime("%Y-%m-%d %H:%M:%S")
        path = raw_dir / f"interactions_{quarter}.csv.gz"
        features.write_deterministic_gzip_csv(part, path)
        inventory.append(
            {"file": path.name, "rows": len(part), "bytes": path.stat().st_size}
        )
    for quarter in features.QUARTERS:
        part = description_counts[description_counts["quarter"] == quarter][
            ["stock_code", "description", "line_count"]
        ]
        path = raw_dir / f"item_description_counts_{quarter}.csv.gz"
        features.write_deterministic_gzip_csv(part, path)
        inventory.append(
            {"file": path.name, "rows": len(part), "bytes": path.stat().st_size}
        )
    return inventory


@dataclass
class SplitData:
    """Everything one temporal cutoff needs, fitted artefacts excluded."""

    name: str
    cutoff: pd.Timestamp
    window_end: pd.Timestamp
    train: pd.DataFrame
    window: pd.DataFrame
    relevant: dict[int, set[str]]
    eligible: list[int]
    cold_customers: list[int]
    history: dict[int, set[str]]
    segments: dict[int, str]
    binary: sparse.csr_matrix
    counts: sparse.csr_matrix
    customer_ids: list[int]
    stock_codes: list[str]

    @property
    def eligible_rows(self) -> list[int]:
        index = {c: i for i, c in enumerate(self.customer_ids)}
        return [index[c] for c in self.eligible]

    @property
    def relevant_new(self) -> dict[int, set[str]]:
        return {
            c: self.relevant[c] - self.history[c]
            for c in self.eligible
            if self.relevant[c] - self.history[c]
        }


def prepare_split(
    interactions: pd.DataFrame,
    name: str,
    cutoff: pd.Timestamp,
    window_end: pd.Timestamp,
) -> SplitData:
    train, window = features.split_train_window(interactions, cutoff, window_end)
    relevant_all = features.first_baskets(window)
    eligible = features.eligible_customers(train, relevant_all)
    train_customers = set(train["customer_id"].astype(int))
    cold = sorted(c for c in relevant_all if c not in train_customers)
    history_frame = train[train["customer_id"].isin(eligible)]
    history = {
        int(c): set(group["stock_code"].astype(str))
        for c, group in history_frame.groupby("customer_id")
    }
    binary, customer_ids, stock_codes, counts = features.customer_item_matrix(train)
    return SplitData(
        name=name,
        cutoff=cutoff,
        window_end=window_end,
        train=train,
        window=window,
        relevant={c: relevant_all[c] for c in eligible},
        eligible=eligible,
        cold_customers=cold,
        history=history,
        segments=features.history_segments(train),
        binary=binary,
        counts=counts,
        customer_ids=customer_ids,
        stock_codes=stock_codes,
    )


def recommendations_for(
    split: SplitData, scores: np.ndarray, slice_name: str
) -> dict[int, list[str]]:
    if slice_name == "primary":
        return model.rank_from_scores(scores, split.eligible, split.stock_codes, n=10)
    new_customers = sorted(split.relevant_new)
    rows = [split.eligible.index(c) for c in new_customers]
    return model.rank_from_scores(
        scores[rows],
        new_customers,
        split.stock_codes,
        n=10,
        exclude={c: split.history[c] for c in new_customers},
    )


def metrics_rows(
    split: SplitData, model_name: str, scores: np.ndarray
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for slice_name, relevant in (
        ("primary", split.relevant),
        ("new_item", split.relevant_new),
    ):
        recs = recommendations_for(split, scores, slice_name)
        evaluated = metrics.evaluate_rankings(recs, relevant, len(split.stock_codes))
        for k in (5, 10):
            rows.append(
                {
                    "split": split.name,
                    "model": model_name,
                    "slice": slice_name,
                    "k": k,
                    "precision_at_k": evaluated[f"precision_at_{k}"],
                    "recall_at_k": evaluated[f"recall_at_{k}"],
                    "ndcg_at_k": evaluated[f"ndcg_at_{k}"],
                    "hit_rate_at_k": evaluated[f"hit_rate_at_{k}"],
                    "catalog_coverage_at_k": evaluated[f"catalog_coverage_at_{k}"],
                    "eligible_n": int(evaluated["n_customers"]),
                }
            )
    return rows


def tuning_row(
    family: str,
    config_id: str,
    params: dict[str, Any],
    split: SplitData,
    scores: np.ndarray,
) -> dict[str, Any]:
    recs = recommendations_for(split, scores, "primary")
    evaluated = metrics.evaluate_rankings(recs, split.relevant, len(split.stock_codes))
    row: dict[str, Any] = {
        "family": family,
        "config_id": config_id,
        "beta": params.get("beta", np.nan),
        "n_neighbours": params.get("n_neighbours", np.nan),
        "factors": params.get("factors", np.nan),
        "alpha": params.get("alpha", np.nan),
        "regularisation": params.get("regularisation", np.nan),
        "precision_at_5": evaluated["precision_at_5"],
        "precision_at_10": evaluated["precision_at_10"],
        "recall_at_10": evaluated["recall_at_10"],
        "ndcg_at_10": evaluated["ndcg_at_10"],
        "catalog_coverage_at_10": evaluated["catalog_coverage_at_10"],
        "selected": 0,
    }
    return row


def build_processed(
    interactions: pd.DataFrame,
    description_counts: pd.DataFrame,
    source_meta: dict[str, Any],
) -> dict[str, pd.DataFrame]:
    """All 13 processed tables from extracts + provenance constants."""
    validation = prepare_split(
        interactions, "validation", features.VALIDATION_CUTOFF, features.TEST_CUTOFF
    )
    test = prepare_split(
        interactions, "test", features.TEST_CUTOFF, features.COHORT_END
    )

    # --- Validation tuning (P@10 primary only; test untouched) ---
    tuning: list[dict[str, Any]] = []
    val_pop_scores = model.popularity_scores(
        validation.binary, len(validation.eligible)
    )
    tuning.append(
        tuning_row("popularity", "popularity", {}, validation, val_pop_scores)
    )

    val_similarities: dict[float, sparse.csr_matrix] = {}
    item_rows: list[dict[str, Any]] = []
    for beta, n_neighbours in ITEM_ITEM_GRID:
        if beta not in val_similarities:
            val_similarities[beta] = model.item_item_similarity(validation.binary, beta)
        similarity = model.truncate_neighbours(val_similarities[beta], n_neighbours)
        scores = model.item_item_scores(
            validation.binary, similarity, validation.eligible_rows
        )
        item_rows.append(
            tuning_row(
                "item_item",
                f"beta{beta:g}_n{n_neighbours}",
                {"beta": beta, "n_neighbours": n_neighbours},
                validation,
                scores,
            )
        )
    # Simplicity order for tie-break: larger beta, fewer neighbours first.
    item_frame = pd.DataFrame(item_rows).sort_values(
        ["beta", "n_neighbours"], ascending=[False, True], kind="stable"
    )
    best_item_idx = model.select_best_config(item_frame)
    locked_beta = float(item_frame.loc[best_item_idx, "beta"])
    locked_neighbours = int(item_frame.loc[best_item_idx, "n_neighbours"])
    for row in item_rows:
        if row["beta"] == locked_beta and row["n_neighbours"] == locked_neighbours:
            row["selected"] = 1
    tuning.extend(item_rows)

    als_rows: list[dict[str, Any]] = []
    als_label = "als"
    for factors, alpha, regularisation in ALS_GRID:
        try:
            user_factors, item_factors = model.fit_als(
                validation.counts,
                factors=factors,
                alpha=alpha,
                regularisation=regularisation,
            )
            scores = model.als_scores(
                user_factors, item_factors, validation.eligible_rows
            )
        except FloatingPointError:
            scores = np.zeros((len(validation.eligible), len(validation.stock_codes)))
        als_rows.append(
            tuning_row(
                "als",
                f"f{factors}_a{alpha:g}_l{regularisation:g}",
                {"factors": factors, "alpha": alpha, "regularisation": regularisation},
                validation,
                scores,
            )
        )
    als_frame = pd.DataFrame(als_rows).sort_values(
        ["factors", "alpha", "regularisation"], kind="stable"
    )
    best_als_idx = model.select_best_config(als_frame)
    locked_factors = int(als_frame.loc[best_als_idx, "factors"])
    locked_alpha = float(als_frame.loc[best_als_idx, "alpha"])
    locked_lambda = float(als_frame.loc[best_als_idx, "regularisation"])
    if float(als_frame.loc[best_als_idx, "precision_at_10"]) == 0.0:
        als_label = "svd_fallback"
    for row in als_rows:
        if (
            row["factors"] == locked_factors
            and row["alpha"] == locked_alpha
            and row["regularisation"] == locked_lambda
        ):
            row["selected"] = 1
    tuning.extend(als_rows)
    validation_tuning = pd.DataFrame(tuning)

    # --- Locked configs: validation metrics + single test evaluation ---
    def locked_scores(split: SplitData) -> dict[str, np.ndarray]:
        similarity = model.truncate_neighbours(
            model.item_item_similarity(split.binary, locked_beta), locked_neighbours
        )
        if als_label == "svd_fallback":
            user_factors, item_factors = model.fit_svd_fallback(split.binary)
        else:
            user_factors, item_factors = model.fit_als(
                split.counts,
                factors=locked_factors,
                alpha=locked_alpha,
                regularisation=locked_lambda,
            )
        return {
            "popularity": model.popularity_scores(split.binary, len(split.eligible)),
            "item_item": model.item_item_scores(
                split.binary, similarity, split.eligible_rows
            ),
            als_label: model.als_scores(
                user_factors, item_factors, split.eligible_rows
            ),
        }

    val_scores = locked_scores(validation)
    test_scores = locked_scores(test)
    model_names = ["popularity", "item_item", als_label]

    metric_table_rows: list[dict[str, Any]] = []
    for split, scores_by_model in ((validation, val_scores), (test, test_scores)):
        for name in model_names:
            metric_table_rows.extend(metrics_rows(split, name, scores_by_model[name]))
    model_metrics = pd.DataFrame(metric_table_rows)

    # --- Per-customer test metrics, segments, bootstrap ---
    per_customer_parts = []
    for name in model_names:
        recs = recommendations_for(test, test_scores[name], "primary")
        per_customer_parts.append(
            metrics.per_customer_frame(recs, test.relevant, test.segments, name)
        )
    per_customer = pd.concat(per_customer_parts, ignore_index=True)
    per_customer["model_order"] = per_customer["model"].map(
        {name: i for i, name in enumerate(model_names)}
    )
    per_customer = (
        per_customer.sort_values(["customer_id", "model_order"], kind="stable")
        .drop(columns=["model_order"])
        .reset_index(drop=True)
    )
    segment_metrics = metrics.segment_summary(per_customer)
    segment_metrics["split"] = "test"
    segment_metrics["slice"] = "primary"
    segment_metrics["k"] = 10
    segment_metrics = segment_metrics[
        [
            "split",
            "slice",
            "k",
            "history_segment",
            "model",
            "n_customers",
            "precision_at_10",
            "recall_at_10",
            "ndcg_at_10",
        ]
    ].sort_values(["history_segment", "model"], kind="stable")

    bootstrap_rows: list[dict[str, Any]] = []
    baseline = per_customer[per_customer["model"] == "popularity"].sort_values(
        "customer_id"
    )
    for name in model_names[1:]:
        challenger = per_customer[per_customer["model"] == name].sort_values(
            "customer_id"
        )
        for metric_name in ("precision_at_10", "ndcg_at_10"):
            mean_diff, low, high = metrics.bootstrap_paired_difference(
                challenger[metric_name].to_numpy(),
                baseline[metric_name].to_numpy(),
                resamples=1000,
                seed=features.SEED,
            )
            bootstrap_rows.append(
                {
                    "model": name,
                    "metric": metric_name,
                    "mean_difference_vs_popularity": mean_diff,
                    "ci_low": low,
                    "ci_high": high,
                    "resamples": 1000,
                    "seed": features.SEED,
                }
            )
    bootstrap_ci = pd.DataFrame(bootstrap_rows)

    # --- Catalogue, descriptions, TF-IDF (test-train window only) ---
    descriptions = features.modal_descriptions(
        description_counts, features.quarters_before(features.TEST_CUTOFF)
    )
    popularity = model.popularity_ranking(test.binary, test.stock_codes)
    rank_of = {code: i + 1 for i, code in enumerate(popularity)}
    distinct_customers = np.asarray(test.binary.sum(axis=0)).ravel()
    basket_lines = test.train.groupby("stock_code").size()
    catalogue = pd.DataFrame(
        {
            "stock_code": test.stock_codes,
            "description": [descriptions.get(c, "") for c in test.stock_codes],
            "distinct_train_customers": distinct_customers.astype(int),
            "train_basket_lines": [
                int(basket_lines.get(c, 0)) for c in test.stock_codes
            ],
            "popularity_rank": [rank_of[c] for c in test.stock_codes],
        }
    ).sort_values("popularity_rank", kind="stable")

    tfidf = model.TfidfRelated(
        test.stock_codes, [descriptions.get(c, "") for c in test.stock_codes]
    )
    test_similarity = model.item_item_similarity(test.binary, locked_beta)
    related_rows: list[dict[str, Any]] = []
    for code in popularity[:50]:
        cf_neighbours = model.related_items(test_similarity, test.stock_codes, code)
        tfidf_neighbours = tfidf.neighbours(code)
        cf_set = {c for c, _ in cf_neighbours}
        tfidf_set = {c for c, _ in tfidf_neighbours}
        union = cf_set | tfidf_set
        jaccard = len(cf_set & tfidf_set) / len(union) if union else 0.0
        for method, neighbours in (
            ("item_item_cf", cf_neighbours),
            ("tfidf_content", tfidf_neighbours),
        ):
            for rank, (neighbour, similarity_value) in enumerate(neighbours, start=1):
                related_rows.append(
                    {
                        "source_stock_code": code,
                        "source_description": descriptions.get(code, ""),
                        "method": method,
                        "rank": rank,
                        "stock_code": neighbour,
                        "description": descriptions.get(neighbour, ""),
                        "similarity": similarity_value,
                        "jaccard_at_10": jaccard,
                    }
                )
        related_rows.append(
            {
                "source_stock_code": code,
                "source_description": descriptions.get(code, ""),
                "method": "jaccard_summary",
                "rank": 0,
                "stock_code": "",
                "description": "",
                "similarity": jaccard,
                "jaccard_at_10": jaccard,
            }
        )
    related_items = pd.DataFrame(related_rows)

    # --- Demo recommendations: seed-42 sample of 100 + cold fallback ---
    rng = np.random.default_rng(features.SEED)
    sample = sorted(
        rng.choice(np.asarray(test.eligible), size=100, replace=False).tolist()
    )
    demo_rows: list[dict[str, Any]] = []
    for name in model_names:
        scores = test_scores[name]
        for customer_id in sample:
            demo_row = test.eligible.index(int(customer_id))
            order = np.argsort(-scores[demo_row], kind="stable")[:10]
            for rank, col in enumerate(order, start=1):
                code = test.stock_codes[int(col)]
                demo_rows.append(
                    {
                        "customer_id": str(int(customer_id)),
                        "model": name,
                        "rank": rank,
                        "stock_code": code,
                        "description": descriptions.get(code, ""),
                        "score": float(scores[demo_row, int(col)]),
                    }
                )
    for rank, code in enumerate(popularity[:10], start=1):
        demo_rows.append(
            {
                "customer_id": "cold_start",
                "model": "popularity",
                "rank": rank,
                "stock_code": code,
                "description": descriptions.get(code, ""),
                "score": float(distinct_customers[test.stock_codes.index(code)]),
            }
        )
    demo_recommendations = pd.DataFrame(demo_rows)

    tables: dict[str, pd.DataFrame] = {
        "validation_tuning.csv": validation_tuning,
        "model_metrics.csv": model_metrics,
        "segment_metrics.csv": segment_metrics.reset_index(drop=True),
        "per_customer_test_metrics.csv": per_customer,
        "bootstrap_ci.csv": bootstrap_ci,
        "item_catalogue.csv": catalogue.reset_index(drop=True),
        "related_items.csv": related_items,
        "demo_recommendations.csv": demo_recommendations,
    }
    tables.update(
        summary_tables(
            interactions, validation, test, source_meta, descriptions, tfidf, popularity
        )
    )
    tables["model_meta.csv"] = pd.DataFrame(
        [
            {"key": "validation_cutoff", "value": "2010-08-01"},
            {"key": "validation_window", "value": "[2010-08-01, 2010-10-01)"},
            {"key": "test_cutoff", "value": "2010-10-01"},
            {"key": "test_window", "value": "[2010-10-01, 2010-12-01)"},
            {"key": "cohort_end_exclusive", "value": "2010-12-01"},
            {"key": "seed", "value": str(features.SEED)},
            {"key": "selection_metric", "value": "validation precision_at_10 primary"},
            {
                "key": "selection_source",
                "value": "validation only; test evaluated once",
            },
            {"key": "candidate_pool", "value": "items present in train window"},
            {"key": "primary_slice", "value": "repeats included"},
            {"key": "secondary_slice", "value": "new_item only, owned excluded"},
            {"key": "item_item_beta", "value": f"{locked_beta:g}"},
            {"key": "item_item_n_neighbours", "value": str(locked_neighbours)},
            {"key": "item_item_neighbours_stored", "value": "50"},
            {"key": "als_label", "value": als_label},
            {"key": "als_factors", "value": str(locked_factors)},
            {"key": "als_alpha", "value": f"{locked_alpha:g}"},
            {"key": "als_regularisation", "value": f"{locked_lambda:g}"},
            {"key": "als_iterations", "value": "10"},
            {"key": "als_confidence", "value": "1 + alpha * min(invoice_count, 5)"},
            {"key": "runtime_ladder_step", "value": "0"},
            {"key": "demo_fit_cutoff", "value": "2010-10-01 (test-train models)"},
        ]
    )
    return tables


def split_row(split: SplitData) -> dict[str, Any]:
    relevant_sizes = [len(split.relevant[c]) for c in split.eligible]
    total_relevant = sum(relevant_sizes)
    repeat_instances = sum(
        len(split.relevant[c] & split.history[c]) for c in split.eligible
    )
    catalog = set(split.stock_codes)
    unseen_instances = sum(len(split.relevant[c] - catalog) for c in split.eligible)
    window_customers = len(split.eligible) + len(split.cold_customers)
    return {
        "split": split.name,
        "cutoff": split.cutoff.strftime("%Y-%m-%d"),
        "window_end_exclusive": split.window_end.strftime("%Y-%m-%d"),
        "train_basket_lines": len(split.train),
        "train_customers": int(split.train["customer_id"].nunique()),
        "train_items": int(split.train["stock_code"].nunique()),
        "train_invoices": int(split.train["invoice"].nunique()),
        "eligible_customers": len(split.eligible),
        "cold_customers": len(split.cold_customers),
        "window_customers": window_customers,
        "mean_relevant_basket_size": float(np.mean(relevant_sizes)),
        "median_relevant_basket_size": float(np.median(relevant_sizes)),
        "repeat_share_of_relevant": repeat_instances / total_relevant,
        "unseen_item_share_of_relevant": unseen_instances / total_relevant,
        "new_item_slice_eligible": len(split.relevant_new),
    }


def summary_tables(
    interactions: pd.DataFrame,
    validation: SplitData,
    test: SplitData,
    source_meta: dict[str, Any],
    descriptions: dict[str, str],
    tfidf: model.TfidfRelated,
    popularity: list[str],
) -> dict[str, pd.DataFrame]:
    """data_quality, basket_summary, split_summary, cold_start tables."""
    funnel = source_meta["funnel"]
    quality_rows: list[dict[str, Any]] = [
        {"metric": f"funnel_{step}", "value": int(count), "detail": ""}
        for step, count in funnel
    ]
    sheet_rows = source_meta["sheet_rows"]
    quality_rows += [
        {
            "metric": "sheet_year_2010_2011_rows_excluded",
            "value": int(sheet_rows.get("Year 2010-2011", 0)),
            "detail": "never read into cohort; overlaps Days 10-12",
        },
        {
            "metric": "dec_2010_rows_excluded",
            "value": int(funnel[0][1] - funnel[1][1]),
            "detail": "InvoiceDate >= 2010-12-01 in sheet Year 2009-2010",
        },
        {
            "metric": "customer_id_missing_sheet",
            "value": int(source_meta["customer_id_missing_sheet_2009_2010"]),
            "detail": "before cleaning",
        },
        {
            "metric": "description_missing_sheet",
            "value": int(source_meta["description_missing_sheet_2009_2010"]),
            "detail": "before cleaning",
        },
        {
            "metric": "cohort_lines",
            "value": int(source_meta["cohort"]["lines"]),
            "detail": "",
        },
        {
            "metric": "cohort_customers",
            "value": int(source_meta["cohort"]["customers"]),
            "detail": "",
        },
        {
            "metric": "cohort_items",
            "value": int(source_meta["cohort"]["items"]),
            "detail": "",
        },
        {
            "metric": "cohort_invoices",
            "value": int(source_meta["cohort"]["invoices"]),
            "detail": "",
        },
        {
            "metric": "cohort_basket_lines",
            "value": int(source_meta["basket_lines"]),
            "detail": "distinct customer-invoice-item",
        },
        {
            "metric": "extract_max_date_before_2010_12_01",
            "value": 1,
            "detail": f"max {interactions['invoice_date'].max()}",
        },
        {
            "metric": "cancellations_treated_as_negative_feedback",
            "value": 0,
            "detail": "excluded, never negative feedback",
        },
    ]
    data_quality = pd.DataFrame(quality_rows)

    basket_sizes = interactions.groupby("invoice")["stock_code"].nunique()
    baskets_per_customer = interactions.groupby("customer_id")["invoice"].nunique()
    items_per_customer = interactions.groupby("customer_id")["stock_code"].nunique()
    pair_counts = np.sort(
        np.asarray(test.binary.sum(axis=0)).ravel().astype(np.float64)
    )[::-1]
    total_pairs = pair_counts.sum()
    basket_rows: list[dict[str, Any]] = []
    for label, series in (
        ("basket_distinct_items", basket_sizes),
        ("baskets_per_customer", baskets_per_customer),
        ("items_per_customer", items_per_customer),
    ):
        for stat, value in (
            ("mean", series.mean()),
            ("median", series.median()),
            ("p90", series.quantile(0.9)),
            ("max", series.max()),
        ):
            basket_rows.append(
                {"metric": f"{label}_{stat}", "value": float(value), "detail": ""}
            )
    bins = [
        (1, 1),
        (2, 5),
        (6, 10),
        (11, 15),
        (16, 20),
        (21, 30),
        (31, 50),
        (51, 10**9),
    ]
    for low, high in bins:
        label = f"basket_size_bin_{low}_{high if high < 10**9 else 'plus'}"
        count = int(((basket_sizes >= low) & (basket_sizes <= high)).sum())
        basket_rows.append(
            {"metric": label, "value": float(count), "detail": "invoices"}
        )
    for top in (1, 5, 10, 20, 50, 100, 200, 500, 1000, 2000):
        basket_rows.append(
            {
                "metric": f"cumulative_pair_share_top_{top}",
                "value": float(pair_counts[:top].sum() / total_pairs),
                "detail": "test-train customer-item pairs",
            }
        )
    basket_rows.append(
        {
            "metric": "top_item_customer_share_test_train",
            "value": float(pair_counts[0] / len(test.customer_ids)),
            "detail": popularity[0],
        }
    )
    basket_rows.append(
        {
            "metric": "single_item_basket_share",
            "value": float((basket_sizes == 1).mean()),
            "detail": "",
        }
    )
    basket_summary = pd.DataFrame(basket_rows)

    split_summary = pd.DataFrame([split_row(validation), split_row(test)])

    catalog = set(test.stock_codes)
    unseen_distinct: set[str] = set()
    unseen_instances = 0
    total_relevant = 0
    for customer_id in test.eligible:
        rel = test.relevant[customer_id]
        total_relevant += len(rel)
        unseen = rel - catalog
        unseen_distinct |= unseen
        unseen_instances += len(unseen)
    window_customers = len(test.eligible) + len(test.cold_customers)
    cold_rows: list[dict[str, Any]] = [
        {
            "metric": "cold_customers_test_window",
            "value": len(test.cold_customers),
            "detail": "no train history; excluded from eligible metrics",
        },
        {
            "metric": "cold_share_of_window_customers",
            "value": len(test.cold_customers) / window_customers,
            "detail": "",
        },
        {
            "metric": "unseen_relevant_item_instances",
            "value": unseen_instances,
            "detail": "unreachable by every model",
        },
        {
            "metric": "unseen_share_of_relevant",
            "value": unseen_instances / total_relevant,
            "detail": "recall ceiling",
        },
        {
            "metric": "unseen_distinct_items",
            "value": len(unseen_distinct),
            "detail": "",
        },
        {
            "metric": "catalogue_items_without_description",
            "value": sum(1 for c in test.stock_codes if not descriptions.get(c, "")),
            "detail": "test-train modal description empty",
        },
        {
            "metric": "tfidf_catalogue_coverage",
            "value": tfidf.coverage(),
            "detail": "share with TF-IDF vector",
        },
    ]
    for rank, code in enumerate(popularity[:10], start=1):
        cold_rows.append(
            {
                "metric": f"popularity_fallback_rank_{rank}",
                "value": rank,
                "detail": f"{code} {descriptions.get(code, '')}".strip(),
            }
        )
    cold_start = pd.DataFrame(cold_rows)
    return {
        "data_quality.csv": data_quality,
        "basket_summary.csv": basket_summary,
        "split_summary.csv": split_summary,
        "cold_start_summary.csv": cold_start,
    }


def write_processed(tables: dict[str, pd.DataFrame], processed_dir: Path) -> None:
    processed_dir.mkdir(parents=True, exist_ok=True)
    for name, frame in tables.items():
        frame.to_csv(processed_dir / name, index=False, float_format="%.6f")


def write_data_source(
    source_meta: dict[str, Any], inventory: list[dict[str, Any]], download_date: str
) -> None:
    payload = {
        "dataset": "Online Retail II",
        "uci_id": 502,
        "creator": "Daqing Chen",
        "citation": (
            "Chen, D. (2012). Online Retail II [Dataset]. "
            "UCI Machine Learning Repository. https://doi.org/10.24432/C5CG6D"
        ),
        "doi": "10.24432/C5CG6D",
        "licence": "CC BY 4.0",
        "download_url": DOWNLOAD_URL,
        "download_date": download_date,
        "zip_bytes": 45622418,
        "zip_sha256": EXPECTED_ZIP_SHA256,
        "xlsx_file": "online_retail_II.xlsx",
        "xlsx_bytes": 45622278,
        "xlsx_sha256": EXPECTED_XLSX_SHA256,
        "synthetic": False,
        "cohort_restriction": (
            "Sheet Year 2009-2010 only, InvoiceDate < 2010-12-01; "
            "zero transaction overlap with Days 10-12 (UCI 352)."
        ),
        "sheet_rows": source_meta["sheet_rows"],
        "customer_id_missing_sheet_2009_2010": source_meta[
            "customer_id_missing_sheet_2009_2010"
        ],
        "description_missing_sheet_2009_2010": source_meta[
            "description_missing_sheet_2009_2010"
        ],
        "funnel": [[step, int(count)] for step, count in source_meta["funnel"]],
        "cohort": source_meta["cohort"],
        "basket_lines": source_meta["basket_lines"],
        "extract_inventory": inventory,
        "extract_note": (
            "Committed quarterly csv.gz files are a derived extract "
            "(offline cache), not the raw workbook; the 45.6 MB "
            "workbook is gitignored and SHA-verified on fetch."
        ),
    }
    (DATA_DIR / "data_source.json").write_text(
        json.dumps(payload, indent=2) + "\n", encoding="utf-8"
    )


def load_source_meta() -> dict[str, Any]:
    payload = json.loads((DATA_DIR / "data_source.json").read_text(encoding="utf-8"))
    return {
        "sheet_rows": payload["sheet_rows"],
        "customer_id_missing_sheet_2009_2010": payload[
            "customer_id_missing_sheet_2009_2010"
        ],
        "description_missing_sheet_2009_2010": payload[
            "description_missing_sheet_2009_2010"
        ],
        "funnel": [(step, int(count)) for step, count in payload["funnel"]],
        "cohort": payload["cohort"],
        "basket_lines": payload["basket_lines"],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true", help="rebuild from extracts")
    parser.add_argument("--use-cache", action="store_true", help="alias for --offline")
    parser.add_argument(
        "--download-date", default="2026-12-29", help="recorded in data_source.json"
    )
    args = parser.parse_args()
    if args.offline or args.use_cache:
        interactions, description_counts = features.load_extracts(RAW_DIR)
        source_meta = load_source_meta()
    else:
        xlsx_path = fetch_workbook(RAW_DIR)
        interactions, description_counts, source_meta = read_workbook_cohort(xlsx_path)
        inventory = write_extracts(interactions, description_counts, RAW_DIR)
        write_data_source(source_meta, inventory, args.download_date)
    tables = build_processed(interactions, description_counts, source_meta)
    write_processed(tables, PROCESSED_DIR)
    print(f"wrote {len(tables)} processed tables to {PROCESSED_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
