"""Cleaning, deny-list and split discipline."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.features import (
    DENY_COLUMNS,
    assign_splits,
    binary_label,
    clean_frame,
    feature_columns,
    make_model,
)


def _toy() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "id": [1, 2, 3, 4, 5, 6],
            "id.orig_p": [1000, 1001, 1002, 1003, 1004, 1005],
            "id.resp_p": [80, 80, 53, 53, 22, 22],
            "proto": ["tcp", "tcp", "udp", "udp", "tcp", "tcp"],
            "service": ["http", "http", "dns", "dns", "ssh", "ssh"],
            "flow_duration": [1.0, 1.0, 0.1, 0.1, 2.0, 2.0],
            "Attack_type": [
                "Thing_Speak",
                "Thing_Speak",
                "NMAP_UDP_SCAN",
                "Thing_Speak",
                "Metasploit_Brute_Force_SSH",
                "Metasploit_Brute_Force_SSH",
            ],
        }
    )


def test_binary_label() -> None:
    labels = binary_label(_toy())
    assert labels.tolist() == [0, 0, 1, 0, 1, 1]


def test_clean_drops_deny_conflicts_and_duplicates() -> None:
    cleaned, stats = clean_frame(_toy())
    assert stats["rows_in"] == 6
    # Rows 3/4 share a feature vector with conflicting labels.
    assert stats["conflicting_groups"] == 1
    assert stats["conflicting_rows_dropped"] == 2
    assert stats["exact_duplicates_dropped"] == 2
    assert stats["rows_kept"] == 2
    assert stats["rows_represented"] == 4
    assert cleaned["multiplicity"].tolist() == [2, 2]
    for column in DENY_COLUMNS:
        assert column not in cleaned.columns


def test_feature_columns_exclude_label_and_multiplicity() -> None:
    cleaned, _ = clean_frame(_toy())
    cols = feature_columns(cleaned)
    assert "Attack_type" not in cols
    assert "multiplicity" not in cols
    assert "source_row" not in cols
    assert set(cols) == {"proto", "service", "flow_duration"}


def test_assign_splits_stratified_and_deterministic() -> None:
    frame = pd.DataFrame(
        {
            "Attack_type": ["Thing_Speak"] * 100 + ["DOS_SYN_Hping"] * 50,
            "x": np.arange(150),
        }
    )
    first = assign_splits(frame)
    second = assign_splits(frame)
    assert (first["split"] == second["split"]).all()
    counts = first.groupby(["Attack_type", "split"]).size().unstack()
    assert counts.loc["Thing_Speak", ["train", "validation", "test"]].tolist() == [
        60,
        20,
        20,
    ]
    assert counts.loc["DOS_SYN_Hping", ["train", "validation", "test"]].tolist() == [
        30,
        10,
        10,
    ]
    assert set(first["label"]) == {0, 1}


def test_make_model_unknown_raises() -> None:
    with pytest.raises(ValueError):
        make_model("nope", ["x"], [])
