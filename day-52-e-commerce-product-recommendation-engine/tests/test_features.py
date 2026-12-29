"""Cleaning, baskets, matrices and leakage guards."""

from __future__ import annotations

import pandas as pd
import pytest

from src import features


def test_cleaning_funnel(workbook_frame: pd.DataFrame) -> None:
    cleaned, funnel = features.clean_workbook(workbook_frame)
    counts = dict(funnel)
    assert counts["sheet_year_2009_2010_rows"] == 10
    assert counts["invoice_date_before_2010_12_01"] == 9
    assert counts["exact_duplicates_dropped"] == 8
    assert counts["cancellation_invoices_dropped"] == 7
    assert counts["quantity_positive"] == 6
    assert counts["price_positive"] == 5
    assert counts["customer_id_present"] == 4
    assert counts["product_stock_codes_only"] == 3
    assert set(cleaned["StockCode"]) == {"85123A", "71053", "22423"}


def test_interactions_dedupe_and_sort(workbook_frame: pd.DataFrame) -> None:
    cleaned, _ = features.clean_workbook(workbook_frame)
    interactions = features.interactions_from_cleaned(cleaned)
    assert len(interactions) == 3
    assert interactions["invoice_date"].max() < features.COHORT_END


def test_first_baskets_and_eligibility(interactions: pd.DataFrame) -> None:
    train, window = features.split_train_window(
        interactions, features.TEST_CUTOFF, features.COHORT_END
    )
    relevant = features.first_baskets(window)
    assert relevant[1] == {"200B", "999Z"}
    assert features.eligible_customers(train, relevant) == [1, 2]
    segments = features.history_segments(train)
    assert segments[1] == "2-3"
    assert segments[3] == "1"


def test_matrix_id_ordering(interactions: pd.DataFrame) -> None:
    train, _ = features.split_train_window(
        interactions, features.TEST_CUTOFF, features.COHORT_END
    )
    binary, customer_ids, stock_codes, counts = features.customer_item_matrix(train)
    assert customer_ids == [1, 2, 3]
    assert stock_codes == ["100A", "200B", "300C", "400D"]
    assert binary[0, 0] == 1.0
    assert counts[0, 0] == 2.0  # bought in two invoices


def test_modal_description_tie_break() -> None:
    counts = pd.DataFrame(
        {
            "quarter": ["2010Q1", "2010Q1", "2010Q1", "2010Q3"],
            "stock_code": ["100A", "100A", "100A", "100A"],
            "description": ["BETA", "ALPHA", "", "FUTURE ONLY"],
            "line_count": [5, 5, 99, 1000],
        }
    )
    result = features.modal_descriptions(counts, ["2010Q1"])
    assert result["100A"] == "ALPHA"


def test_leakage_guards(interactions: pd.DataFrame) -> None:
    with pytest.raises(ValueError):
        features.assert_train_before_cutoff(interactions, features.TEST_CUTOFF)
    bad = interactions.copy()
    bad.loc[0, "invoice_date"] = pd.Timestamp("2010-12-01")
    with pytest.raises(ValueError):
        features.assert_extract_disjoint(bad)


def test_post_cutoff_item_not_in_train_catalogue(interactions: pd.DataFrame) -> None:
    train, _ = features.split_train_window(
        interactions, features.TEST_CUTOFF, features.COHORT_END
    )
    _, _, stock_codes, _ = features.customer_item_matrix(train)
    assert "999Z" not in stock_codes
    assert features.quarters_before(features.VALIDATION_CUTOFF) == [
        "2009Q4",
        "2010Q1",
        "2010Q2",
    ]
