"""Day 24 — clustering tests (plan §3.1: k-means k=3, random_state=42)."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from src.clustering import (
    FEATURE_COLUMNS,
    assign_cluster_labels,
    build_features,
    pca_2d,
    run_kmeans,
    standardize,
)

ROOT = Path(__file__).resolve().parents[1]
PROCESSED_DIR = ROOT / "data" / "processed"


def _real_features() -> pd.DataFrame:
    """The 7 features built from the committed 17-item CSVs.

    k-means + silhouette need more samples than clusters (silhouette
    requires 2 <= n_labels <= n_samples - 1), so the determinism and
    silhouette tests run on the real 17-item set, not the 3-item fixture.
    """
    indicators = pd.read_csv(PROCESSED_DIR / "indicators.csv")
    health = pd.read_csv(PROCESSED_DIR / "flagship_health.csv")
    return build_features(indicators, health)


def test_build_features_seven_columns(
    tiny_indicators: pd.DataFrame, tiny_health: pd.DataFrame
) -> None:
    """build_features returns the 7 §3.1 features, one row per item."""
    features = build_features(tiny_indicators, tiny_health)
    assert list(features.columns) == FEATURE_COLUMNS
    assert len(features) == 3
    assert set(features.index.tolist()) == {"Alpha", "Beta", "Gamma"}


def test_build_features_growth_clipped(
    tiny_indicators: pd.DataFrame, tiny_health: pd.DataFrame
) -> None:
    """The growth feature is the clipped YoY 2024→2025 value."""
    features = build_features(tiny_indicators, tiny_health)
    assert features.loc["Alpha", "growth_clipped"] == pytest.approx(0.5)
    assert features.loc["Alpha", "log_new_repos_2025"] == pytest.approx(np.log10(1800))
    assert features.loc["Alpha", "log_stars"] == pytest.approx(np.log10(10000))


def test_build_features_drops_unresolved_flagship(
    tiny_indicators: pd.DataFrame, tiny_health: pd.DataFrame
) -> None:
    """An item with no stars/forks is dropped, never imputed."""
    health = tiny_health.copy()
    health.loc[health["item"] == "Gamma", "stars"] = None
    features = build_features(tiny_indicators, health)
    assert "Gamma" not in features.index
    assert len(features) == 2


def test_standardize_mean_zero_std_one(
    tiny_indicators: pd.DataFrame, tiny_health: pd.DataFrame
) -> None:
    """StandardScaler z-scores have mean ≈ 0 and std ≈ 1 per feature."""
    features = build_features(tiny_indicators, tiny_health)
    scaled = standardize(features)
    assert np.allclose(scaled.mean().to_numpy(), 0.0, atol=1e-9)
    assert np.allclose(scaled.std(ddof=0).to_numpy(), 1.0, atol=1e-9)


def test_run_kmeans_deterministic() -> None:
    """k-means with random_state=42 gives the same labels on repeat."""
    features = _real_features()
    labels_a, score_a, _ = run_kmeans(features)
    labels_b, score_b, _ = run_kmeans(features)
    assert list(labels_a) == list(labels_b)
    assert score_a == score_b
    assert set(labels_a.tolist()) <= {0, 1, 2}


def test_run_kmeans_k_is_three_and_silhouette_in_range() -> None:
    """k = 3 clusters; silhouette score lies in [−1, 1]."""
    features = _real_features()
    labels, score, centroids = run_kmeans(features)
    assert len(set(labels.tolist())) == 3
    assert -1.0 <= score <= 1.0
    assert list(centroids.columns) == FEATURE_COLUMNS
    assert len(centroids) == 3


def test_assign_cluster_labels_from_centroids() -> None:
    """Labels follow the centroid profile: highest-volume cluster is the
    high-volume group; of the rest, the fastest-growth cluster is the
    fast-rising group; the remainder is the steady niche."""
    centroids = pd.DataFrame(
        {
            "log_new_repos_2025": [6.0, 3.0, 4.0],
            "growth_clipped": [0.1, 0.9, 0.2],
            "share_2025": [0.3, 0.05, 0.1],
            "log_stars": [5.0, 3.0, 4.0],
            "log_forks": [4.0, 2.0, 3.0],
            "releases_365": [20.0, 5.0, 8.0],
            "days_since_push": [1.0, 10.0, 30.0],
        },
        index=pd.Index([0, 1, 2], name="cluster"),
    )
    labels = assign_cluster_labels(centroids)
    assert labels[0] == "High-volume incumbents"
    assert labels[1] == "Fast risers"
    assert labels[2] == "Steady niche"


def test_pca_2d_shape(tiny_indicators: pd.DataFrame, tiny_health: pd.DataFrame) -> None:
    """PCA output is 2-D (pc1, pc2) — display only, one row per item."""
    features = build_features(tiny_indicators, tiny_health)
    projected = pca_2d(features)
    assert list(projected.columns) == ["pc1", "pc2"]
    assert len(projected) == 3
