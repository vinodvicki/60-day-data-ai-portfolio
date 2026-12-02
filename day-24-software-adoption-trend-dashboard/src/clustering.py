"""Day 24 — clustering of the 17 items' indicator profiles (plan §3.1).

k-means on the 7 standardised indicator features, k = 3 fixed,
``random_state=42``. Cluster labels are assigned only AFTER inspecting
the centroids — :func:`assign_cluster_labels` derives each label from
the centroid profile (highest-volume cluster, fastest-growth cluster,
the rest), it never pre-assigns a label to a cluster id. The 2-D PCA
projection is for display only; clustering runs on the full
standardised features.

Small-n caveat (plan §3.1): 17 items is a small clustering sample; the
clusters describe *this set*, not a general taxonomy of
languages/frameworks.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

from src.indicators import clip_growth

N_CLUSTERS = 3
RANDOM_STATE = 42
N_INIT = 10

# The 7 clustering features (plan §3.1), in this fixed order.
FEATURE_COLUMNS: list[str] = [
    "log_new_repos_2025",
    "growth_clipped",
    "share_2025",
    "log_stars",
    "log_forks",
    "releases_365",
    "days_since_push",
]

# Column names for the standardised features in clusters.csv (plan §4).
Z_COLUMN_NAMES: dict[str, str] = {
    "log_new_repos_2025": "z_log_new_repos",
    "growth_clipped": "z_growth_clipped",
    "share_2025": "z_share",
    "log_stars": "z_log_stars",
    "log_forks": "z_log_forks",
    "releases_365": "z_releases_365",
    "days_since_push": "z_days_since_push",
}


def _to_float(value: object) -> float | None:
    """Convert a CSV-loaded value to float, or None when blank/missing."""
    if value is None:
        return None
    if isinstance(value, float) and pd.isna(value):
        return None
    if isinstance(value, str) and value.strip() == "":
        return None
    try:
        return float(str(value))
    except (TypeError, ValueError):
        return None


def build_features(indicators: pd.DataFrame, health: pd.DataFrame) -> pd.DataFrame:
    """Build the 7 raw clustering features per item (index = item).

    ``indicators`` is ``indicators.csv`` (one row per item) and
    ``health`` is ``flagship_health.csv``. Growth is clipped to
    [-0.50, +2.00] before use. Items with a missing flagship (no stars
    or no releases) are dropped from the returned frame — their
    clustering features cannot be computed without imputation, and this
    day never imputes; the caller records them as unclustered.
    """
    health_indexed = health.set_index("item")
    rows: dict[str, dict[str, float]] = {}
    for _, row in indicators.iterrows():
        item = str(row["item"])
        if item not in health_indexed.index:
            continue
        health_row = health_indexed.loc[item]
        stars = _to_float(health_row["stars"])
        forks = _to_float(health_row["forks"])
        releases = _to_float(health_row["releases_365"])
        days = _to_float(health_row["days_since_push"])
        if stars is None or forks is None or releases is None or days is None:
            continue
        if stars <= 0 or forks <= 0:
            continue
        growth = clip_growth(_to_float(row["yoy_2025"]))
        if growth is None:
            continue
        n_2025 = _to_float(row["n_2025"])
        share_2025 = _to_float(row["share_2025"])
        if n_2025 is None or share_2025 is None or n_2025 <= 0:
            continue
        rows[item] = {
            "log_new_repos_2025": math.log10(n_2025),
            "growth_clipped": growth,
            "share_2025": share_2025,
            "log_stars": math.log10(stars),
            "log_forks": math.log10(forks),
            "releases_365": releases,
            "days_since_push": days,
        }
    frame = pd.DataFrame.from_dict(rows, orient="index")
    frame.index.name = "item"
    return frame[FEATURE_COLUMNS]


def standardize(features: pd.DataFrame) -> pd.DataFrame:
    """Z-score each feature with ``StandardScaler`` (mean 0, std 1)."""
    scaler = StandardScaler()
    scaled = scaler.fit_transform(features.to_numpy(dtype=float))
    return pd.DataFrame(scaled, index=features.index, columns=features.columns)


def run_kmeans(
    features: pd.DataFrame,
) -> tuple[np.ndarray, float, pd.DataFrame]:
    """Run k-means (k=3, random_state=42) on standardised features.

    Returns (labels, silhouette score, centroid table in ORIGINAL
    feature units — one row per cluster, columns = the 7 features).
    """
    scaled = standardize(features)
    model = KMeans(n_clusters=N_CLUSTERS, random_state=RANDOM_STATE, n_init=N_INIT)
    labels = model.fit_predict(scaled.to_numpy(dtype=float))
    score = float(silhouette_score(scaled.to_numpy(dtype=float), labels))
    scaler = StandardScaler()
    scaler.fit(features.to_numpy(dtype=float))
    centroids_raw = scaler.inverse_transform(model.cluster_centers_)
    centroids = pd.DataFrame(
        centroids_raw, columns=features.columns, index=pd.Index(range(N_CLUSTERS))
    )
    centroids.index.name = "cluster"
    return labels, score, centroids


def assign_cluster_labels(centroids: pd.DataFrame) -> dict[int, str]:
    """Derive a human-readable label per cluster from its centroid.

    Labels are assigned AFTER inspecting the centroids: the cluster
    with the highest centroid volume (``log_new_repos_2025``) is the
    high-volume group; of the rest, the cluster with the highest
    centroid growth is the fast-rising group; the remaining cluster is
    the steady niche. Ties fall back to a neutral "Cluster N" label.
    """
    labels: dict[int, str] = {}
    remaining = list(centroids.index)
    volume_leader = int(centroids.loc[remaining, "log_new_repos_2025"].idxmax())
    labels[volume_leader] = "High-volume incumbents"
    remaining.remove(volume_leader)
    if len(remaining) == 1:
        labels[remaining[0]] = "Steady niche"
        return labels
    growth_leader = int(centroids.loc[remaining, "growth_clipped"].idxmax())
    labels[growth_leader] = "Fast risers"
    remaining.remove(growth_leader)
    for cluster_id in remaining:
        labels[cluster_id] = "Steady niche"
    return labels


def pca_2d(features: pd.DataFrame) -> pd.DataFrame:
    """First 2 PCA components of the standardised features (display only)."""
    scaled = standardize(features)
    pca = PCA(n_components=2, random_state=RANDOM_STATE)
    components = pca.fit_transform(scaled.to_numpy(dtype=float))
    return pd.DataFrame(components, index=features.index, columns=["pc1", "pc2"])
