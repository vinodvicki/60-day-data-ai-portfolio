"""Shared fixtures: tiny synthetic frames with known structure."""

from __future__ import annotations

import pandas as pd
import pytest


@pytest.fixture()
def workbook_frame() -> pd.DataFrame:
    """Rows exercising every cleaning rule."""
    rows = [
        # invoice, code, desc, qty, date, price, customer, country
        ("100", "85123A", "RED MUG", 2, "2010-01-05", 2.5, 1.0, "UK"),
        ("100", "85123A", "RED MUG", 2, "2010-01-05", 2.5, 1.0, "UK"),  # exact dup
        ("100", "71053", "BLUE PLATE", 1, "2010-01-05", 3.0, 1.0, "UK"),
        ("C101", "71053", "BLUE PLATE", -1, "2010-01-06", 3.0, 1.0, "UK"),
        ("102", "71053", "BLUE PLATE", 0, "2010-01-07", 3.0, 1.0, "UK"),
        ("103", "71053", "BLUE PLATE", 1, "2010-01-08", 0.0, 1.0, "UK"),
        ("104", "71053", "BLUE PLATE", 1, "2010-01-09", 3.0, None, "UK"),
        ("105", "POST", "POSTAGE", 1, "2010-01-10", 3.0, 1.0, "UK"),
        ("106", "71053", "BLUE PLATE", 1, "2010-12-05", 3.0, 1.0, "UK"),
        ("107", "22423", "GREEN BOWL", 1, "2010-02-01", 4.0, 2.0, "UK"),
    ]
    return pd.DataFrame(
        rows,
        columns=[
            "Invoice",
            "StockCode",
            "Description",
            "Quantity",
            "InvoiceDate",
            "Price",
            "Customer ID",
            "Country",
        ],
    )


@pytest.fixture()
def interactions() -> pd.DataFrame:
    """Known baskets: customers 1-3, items A-D across two periods."""
    rows = [
        (1, "10", "2010-01-01", "100A"),
        (1, "10", "2010-01-01", "200B"),
        (1, "11", "2010-03-01", "100A"),
        (1, "11", "2010-03-01", "300C"),
        (2, "20", "2010-01-15", "100A"),
        (2, "20", "2010-01-15", "200B"),
        (3, "30", "2010-02-01", "400D"),
        (1, "12", "2010-10-05", "200B"),
        (1, "12", "2010-10-05", "999Z"),
        (2, "21", "2010-10-06", "300C"),
        (9, "90", "2010-10-07", "100A"),
    ]
    frame = pd.DataFrame(
        rows, columns=["customer_id", "invoice", "invoice_date", "stock_code"]
    )
    frame["invoice_date"] = pd.to_datetime(frame["invoice_date"])
    return frame
