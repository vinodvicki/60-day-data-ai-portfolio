"""Shared fixtures: tiny synthetic review frame, never the real data."""

from __future__ import annotations

import pandas as pd
import pytest

from src.data_pipeline import PipelineConfig

_POSITIVE = [
    "I love this dress, beautiful and flattering, soft fabric",
    "Great jeans, comfortable perfect fit, love the color",
    "Lovely sweater, soft and gorgeous, very comfortable",
    "Beautiful top, elegant and stylish, pleased with quality",
]
_NEGATIVE = [
    "Poor quality, cheap and flimsy, very disappointing",
    "Uncomfortable and unflattering, ugly fabric, terrible fit",
    "Cheap material, stiff and scratchy, disappointed",
    "Awful dress, baggy and shapeless, poor quality",
]
_MIXED = [
    "Nice color but the size runs small, ordered medium",
    "Soft fabric, size large fits, quality is fine",
    "Pretty dress, ordered small, length is long",
    "Comfortable shirt, medium size, fabric is thin",
]
_DEPARTMENTS = ["Tops", "Dresses", "Bottoms", "Initmates"]
_CLASSES = ["Blouses", "Dresses", "Jeans", "Lounge"]


@pytest.fixture()
def synthetic_df() -> pd.DataFrame:
    """120-row frame: empty text, duplicates, Initmates, missing category."""
    rows: list[dict[str, object]] = []
    templates = _POSITIVE + _NEGATIVE + _MIXED
    for i in range(120):
        template = templates[i % len(templates)]
        rating = [5, 4, 1, 2, 3][i % 5]
        rows.append(
            {
                "Unnamed: 0": i,
                "Clothing ID": 1000 + (i % 17),
                "Age": 20 + (i % 45),
                "Title": f"Review title {i % 9}",
                "Review Text": f"{template} number {i % 7}",
                "Rating": rating,
                "Recommended IND": 1 if rating >= 4 else 0,
                "Positive Feedback Count": i % 5,
                "Division Name": "General",
                "Department Name": _DEPARTMENTS[i % len(_DEPARTMENTS)],
                "Class Name": _CLASSES[i % len(_CLASSES)],
            }
        )
    frame = pd.DataFrame(rows)
    # Empty text (one title-only), missing category, exact duplicates
    # including a conflicting-band duplicate group.
    frame.loc[0, "Review Text"] = ""
    frame.loc[1, "Review Text"] = "   "
    frame.loc[2, "Department Name"] = None
    frame.loc[3, "Division Name"] = None
    frame.loc[4, "Class Name"] = None
    frame.loc[10, "Review Text"] = frame.loc[11, "Review Text"]
    frame.loc[10, "Rating"] = 5
    frame.loc[11, "Rating"] = 1
    frame.loc[12, "Review Text"] = frame.loc[13, "Review Text"]
    return frame


@pytest.fixture()
def small_config() -> PipelineConfig:
    """Shrunk locked parameters so tiny fixtures can fit themes."""
    return PipelineConfig(
        k=3,
        sweep_ks=(2, 3),
        tfidf_min_df=2,
        tfidf_max_df=0.9,
        tfidf_max_features=200,
        contrast_min_df=3,
        contrast_top_n=5,
        silhouette_subsample=50,
        expected_rows=None,
        priority_min_n=5,
        allow_unlabelled_themes=True,
    )
