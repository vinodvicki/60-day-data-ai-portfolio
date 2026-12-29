"""Cohort constants, cleaning, baskets, matrices and leakage guards.

Day 52 cohort (plan.md section 2): Online Retail II (UCI 502) sheet
``Year 2009-2010`` only, ``InvoiceDate < 2010-12-01`` — fully disjoint
from the 2010-2011 transactions Days 10-12 used via UCI 352.
"""

from __future__ import annotations

import gzip
import hashlib
import io
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import sparse

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"

COHORT_END = pd.Timestamp("2010-12-01")
VALIDATION_CUTOFF = pd.Timestamp("2010-08-01")
TEST_CUTOFF = pd.Timestamp("2010-10-01")
QUARTERS = ["2009Q4", "2010Q1", "2010Q2", "2010Q3", "2010Q4"]
SEED = 42

WORKBOOK_COLUMNS = [
    "Invoice",
    "StockCode",
    "Description",
    "Quantity",
    "InvoiceDate",
    "Price",
    "Customer ID",
    "Country",
]


def clean_workbook(frame: pd.DataFrame) -> tuple[pd.DataFrame, list[tuple[str, int]]]:
    """Apply the locked cleaning funnel (plan section 2.2) in order.

    Returns the cleaned frame and ``(step, lines_after_step)`` records.
    Cancellations are excluded, never treated as negative feedback.
    """
    funnel: list[tuple[str, int]] = [("sheet_year_2009_2010_rows", len(frame))]
    out = frame.copy()
    out["InvoiceDate"] = pd.to_datetime(out["InvoiceDate"])
    out = out[out["InvoiceDate"] < COHORT_END]
    funnel.append(("invoice_date_before_2010_12_01", len(out)))
    out = out.drop_duplicates()
    funnel.append(("exact_duplicates_dropped", len(out)))
    out = out[~out["Invoice"].astype(str).str.startswith("C")]
    funnel.append(("cancellation_invoices_dropped", len(out)))
    out = out[out["Quantity"] > 0]
    funnel.append(("quantity_positive", len(out)))
    out = out[out["Price"] > 0]
    funnel.append(("price_positive", len(out)))
    out = out[out["Customer ID"].notna()]
    funnel.append(("customer_id_present", len(out)))
    out = out[out["StockCode"].astype(str).str[0].str.isdigit()]
    funnel.append(("product_stock_codes_only", len(out)))
    return out.reset_index(drop=True), funnel


def interactions_from_cleaned(cleaned: pd.DataFrame) -> pd.DataFrame:
    """Distinct (customer, invoice, item) basket lines, sorted."""
    frame = pd.DataFrame(
        {
            "customer_id": cleaned["Customer ID"].astype(int),
            "invoice": cleaned["Invoice"].astype(str),
            "invoice_date": pd.to_datetime(cleaned["InvoiceDate"]),
            "stock_code": cleaned["StockCode"].astype(str),
        }
    )
    frame = frame.drop_duplicates()
    return frame.sort_values(
        ["invoice_date", "invoice", "stock_code", "customer_id"]
    ).reset_index(drop=True)


def description_counts_from_cleaned(cleaned: pd.DataFrame) -> pd.DataFrame:
    """Per-quarter (stock_code, description) line counts, sorted."""
    frame = pd.DataFrame(
        {
            "stock_code": cleaned["StockCode"].astype(str),
            "description": cleaned["Description"].astype("string").fillna(""),
            "invoice_date": pd.to_datetime(cleaned["InvoiceDate"]),
        }
    )
    frame["quarter"] = frame["invoice_date"].dt.to_period("Q").astype(str)
    counts = (
        frame.groupby(["quarter", "stock_code", "description"], observed=True)
        .size()
        .reset_index(name="line_count")
        .sort_values(["quarter", "stock_code", "description"])
        .reset_index(drop=True)
    )
    return counts


def quarter_of(timestamp: pd.Timestamp) -> str:
    """Calendar-quarter label such as ``2010Q3``."""
    return str(timestamp.to_period("Q"))


def write_deterministic_gzip_csv(frame: pd.DataFrame, path: Path) -> None:
    """Write CSV gzip with mtime=0 so rebuilds are byte-identical."""
    buffer = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=buffer, mtime=0) as gz:
        gz.write(frame.to_csv(index=False).encode("utf-8"))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(buffer.getvalue())


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_extracts(raw_dir: Path = RAW_DIR) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load committed interaction + description-count extracts."""
    interactions = pd.concat(
        [
            pd.read_csv(
                raw_dir / f"interactions_{q}.csv.gz",
                dtype={"invoice": str, "stock_code": str},
                parse_dates=["invoice_date"],
            )
            for q in QUARTERS
        ],
        ignore_index=True,
    )
    descriptions = pd.concat(
        [
            pd.read_csv(
                raw_dir / f"item_description_counts_{q}.csv.gz",
                dtype={"stock_code": str, "description": str},
                keep_default_na=False,
            ).assign(quarter=q)
            for q in QUARTERS
        ],
        ignore_index=True,
    )
    assert_extract_disjoint(interactions)
    return interactions, descriptions


def assert_extract_disjoint(interactions: pd.DataFrame) -> None:
    """Cohort guard: no transaction on/after 2010-12-01 (Days 10-12)."""
    if len(interactions) and interactions["invoice_date"].max() >= COHORT_END:
        raise ValueError("extract contains dates >= 2010-12-01; cohort overlap")


def assert_train_before_cutoff(train: pd.DataFrame, cutoff: pd.Timestamp) -> None:
    """Leakage guard: every fitted artefact sees train dates < cutoff."""
    if len(train) and train["invoice_date"].max() >= cutoff:
        raise ValueError(f"train frame contains dates >= cutoff {cutoff.date()}")


def split_train_window(
    interactions: pd.DataFrame, cutoff: pd.Timestamp, window_end: pd.Timestamp
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Train (< cutoff) and evaluation-window frames."""
    train = interactions[interactions["invoice_date"] < cutoff].copy()
    window = interactions[
        (interactions["invoice_date"] >= cutoff)
        & (interactions["invoice_date"] < window_end)
    ].copy()
    assert_train_before_cutoff(train, cutoff)
    return train, window


def first_baskets(window: pd.DataFrame) -> dict[int, set[str]]:
    """Relevant set per customer: items in their first window basket.

    First basket = earliest invoice_date; ties broken by smallest
    invoice id for determinism. All lines of that invoice count.
    """
    relevant: dict[int, set[str]] = {}
    ordered = window.sort_values(["customer_id", "invoice_date", "invoice"])
    for customer_id, group in ordered.groupby("customer_id", sort=True):
        first_invoice = group.iloc[0]["invoice"]
        items = group[group["invoice"] == first_invoice]["stock_code"]
        relevant[int(customer_id)] = set(items.astype(str))
    return relevant


def eligible_customers(train: pd.DataFrame, relevant: dict[int, set[str]]) -> list[int]:
    """Customers with train history and a first basket in the window."""
    history = set(train["customer_id"].astype(int))
    return sorted(c for c in relevant if c in history)


def history_segments(train: pd.DataFrame) -> dict[int, str]:
    """Segment by distinct train baskets: ``1`` / ``2-3`` / ``4+``."""
    counts = train.groupby("customer_id")["invoice"].nunique()
    segments: dict[int, str] = {}
    for customer_id, n in counts.items():
        segments[int(customer_id)] = "1" if n == 1 else ("2-3" if n <= 3 else "4+")
    return segments


def customer_item_matrix(
    train: pd.DataFrame,
) -> tuple[sparse.csr_matrix, list[int], list[str], sparse.csr_matrix]:
    """Binary customer-item matrix + invoice-count matrix, stable IDs.

    Rows = sorted customer IDs, columns = sorted stock codes.
    Returns (binary, customer_ids, stock_codes, counts).
    """
    customer_ids = sorted(train["customer_id"].astype(int).unique().tolist())
    stock_codes = sorted(train["stock_code"].astype(str).unique().tolist())
    cust_index = {c: i for i, c in enumerate(customer_ids)}
    item_index = {s: i for i, s in enumerate(stock_codes)}
    pair_counts = (
        train.groupby(["customer_id", "stock_code"])["invoice"]
        .nunique()
        .reset_index(name="n_invoices")
    )
    rows = pair_counts["customer_id"].astype(int).map(cust_index).to_numpy()
    cols = pair_counts["stock_code"].astype(str).map(item_index).to_numpy()
    counts = sparse.csr_matrix(
        (pair_counts["n_invoices"].to_numpy(dtype=np.float64), (rows, cols)),
        shape=(len(customer_ids), len(stock_codes)),
    )
    binary = counts.copy()
    binary.data[:] = 1.0
    return binary, customer_ids, stock_codes, counts


def modal_descriptions(
    description_counts: pd.DataFrame, quarters: list[str]
) -> dict[str, str]:
    """Modal description per stock code from the given quarters only.

    Ties break to the lexicographically smallest description. Empty
    descriptions are ignored unless an item has nothing else.
    """
    frame = description_counts[description_counts["quarter"].isin(quarters)]
    totals = (
        frame.groupby(["stock_code", "description"], observed=True)["line_count"]
        .sum()
        .reset_index()
    )
    result: dict[str, str] = {}
    for stock_code, group in totals.groupby("stock_code", sort=True):
        non_empty = group[group["description"] != ""]
        pool = non_empty if len(non_empty) else group
        best = pool.sort_values(
            ["line_count", "description"], ascending=[False, True]
        ).iloc[0]
        result[str(stock_code)] = str(best["description"])
    return result


def quarters_before(cutoff: pd.Timestamp) -> list[str]:
    """Extract quarters fully or partly before a cutoff (train window).

    Description counts are quarterly, so a mid-quarter cutoff would
    leak; our cutoffs (2010-08-01, 2010-10-01) need care: 2010Q3 spans
    Jul-Sep, so for the 2010-08-01 validation cutoff only quarters up
    to 2010Q2 are leakage-free for descriptions. For 2010-10-01 the
    2010Q3 file is entirely before the cutoff.
    """
    if cutoff <= pd.Timestamp("2010-08-01"):
        return ["2009Q4", "2010Q1", "2010Q2"]
    return ["2009Q4", "2010Q1", "2010Q2", "2010Q3"]
