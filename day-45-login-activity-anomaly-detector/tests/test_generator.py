"""Synthetic generator: gates, TEST-NET, determinism, S1 isolation."""

from __future__ import annotations

import hashlib

import numpy as np
import pandas as pd
import pytest

from src.data_pipeline import (
    DeviceRegistry,
    assign_split,
    generate_dataset,
    generate_profiles,
    generator_gate_summary,
)
from src.features import IP_REGION, TEST_NET_PREFIXES, region_of_ip


@pytest.fixture(scope="module")
def dataset() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    return generate_dataset()


def test_generator_gates(dataset: tuple[pd.DataFrame, ...]) -> None:
    events, labels, _, _ = dataset
    summary = generator_gate_summary(events, labels)
    assert summary["normal_total"] == 82762
    assert 0.022 <= summary["scored_prevalence"] <= 0.028
    assert summary["split_counts"] == {
        "burn_in": 8326,
        "train": 42461,
        "validation": 16719,
        "test": 17099,
    }
    assert summary["split_anomalies"]["burn_in"] == 0
    assert all(count >= 40 for count in summary["test_type_counts"].values())


def test_test_net_only_and_region_mapping(dataset: tuple[pd.DataFrame, ...]) -> None:
    events, _, s1_events, _ = dataset
    for frame in (events, s1_events):
        ips = frame["ip_address"].astype(str)
        assert ips.str.startswith(TEST_NET_PREFIXES).all()
        last_octet = ips.str.rsplit(".", n=1).str[-1].astype(int)
        assert not last_octet.isin([0, 255]).any()
        assert (frame["region"] == ips.map(region_of_ip)).all()
    assert len(IP_REGION) == 762  # 768 addresses minus .0/.255 boundaries


def test_users_archetypes_and_burn_in(dataset: tuple[pd.DataFrame, ...]) -> None:
    events, labels, _, _ = dataset
    merged = events.merge(labels, on="event_id")
    assert events["user_id"].nunique() == 400
    assert set(events["user_id"]) == {f"user_{i:03d}" for i in range(1, 401)}
    archetype_counts = merged.groupby("archetype")["user_id"].nunique()
    assert archetype_counts.to_dict() == {
        "night_owl": 40,
        "office": 220,
        "shift": 80,
        "traveller": 60,
    }
    merged["split"] = assign_split(merged["timestamp"])
    assert merged.loc[merged["split"] == "burn_in", "is_anomaly"].sum() == 0
    assert merged["timestamp"].min() >= pd.Timestamp("2025-09-01")
    assert merged["timestamp"].max() < pd.Timestamp("2026-01-19")


def test_profile_exact_counts() -> None:
    rng = np.random.default_rng(42)
    profiles = generate_profiles(rng, DeviceRegistry())
    assert len(profiles) == 400
    assert sum(len(p.known_devices) == 1 for p in profiles) == 260
    assert sum(len(p.known_devices) == 2 for p in profiles) == 140
    home_counts: dict[str, int] = {}
    for profile in profiles:
        home_counts[profile.home_region] = home_counts.get(profile.home_region, 0) + 1
    assert [home_counts[f"region_{c}"] for c in "abcdefgh"] == [
        88,
        72,
        64,
        56,
        48,
        32,
        24,
        16,
    ]


def test_s1_test_window_only_and_separate(dataset: tuple[pd.DataFrame, ...]) -> None:
    events, _, s1_events, s1_labels = dataset
    assert set(s1_labels["anomaly_type"]) == {"password_spraying"}
    assert s1_events["timestamp"].min() >= pd.Timestamp("2025-12-22")
    assert s1_events["timestamp"].max() < pd.Timestamp("2026-01-19")
    # S1 devices continue numbering after the primary log: no collision.
    assert not set(s1_events["device_id"]) & set(events["device_id"])
    assert s1_labels["episode_id"].nunique() == 5


def test_device_relabel_first_seen_order(dataset: tuple[pd.DataFrame, ...]) -> None:
    events, _, _, _ = dataset
    first_seen: list[str] = []
    for device in events.sort_values("event_id")["device_id"]:
        if device not in first_seen:
            first_seen.append(device)
    assert first_seen == [f"device_{i:04d}" for i in range(1, len(first_seen) + 1)]


def test_generator_deterministic(dataset: tuple[pd.DataFrame, ...]) -> None:
    events, labels, s1_events, s1_labels = dataset
    again = generate_dataset()
    for original, regenerated in zip((events, labels, s1_events, s1_labels), again):
        left = hashlib.sha256(original.to_csv(index=False).encode("utf-8")).hexdigest()
        right = hashlib.sha256(
            regenerated.to_csv(index=False).encode("utf-8")
        ).hexdigest()
        assert left == right
