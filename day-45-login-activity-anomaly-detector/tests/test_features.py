"""Causal features: deny-list, causality, novelty, reason codes."""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.features import (
    CATEGORICAL_FEATURES,
    DENY_COLUMNS,
    FEATURE_COLUMNS,
    NUMERIC_FEATURES,
    build_features,
    distance_km,
    nearest_regions,
    neighbouring_regions,
    reason_codes,
    reason_codes_for_row,
    region_of_ip,
)


def _events(rows: list[tuple[str, str, str, str, str, str]]) -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "event_id": i + 1,
                "timestamp": ts,
                "user_id": user,
                "ip_address": ip,
                "region": region_of_ip(ip),
                "device_id": device,
                "device_type": "laptop",
                "os_family": "windows",
                "auth_result": result,
            }
            for i, (ts, user, ip, device, result, _tag) in enumerate(rows)
        ]
    )


def _sample() -> pd.DataFrame:
    rows = []
    for day in range(1, 21):
        rows.append(
            (
                f"2025-09-{day:02d} 09:00:00",
                "user_001",
                "192.0.2.10",
                "device_0001",
                "success",
                "",
            )
        )
        rows.append(
            (
                f"2025-09-{day:02d} 10:00:00",
                "user_002",
                "198.51.100.10",
                "device_0002",
                "success",
                "",
            )
        )
    rows.append(
        (
            "2025-09-21 03:00:00",
            "user_001",
            "203.0.113.200",
            "device_9999",
            "failure",
            "",
        )
    )
    rows.append(
        (
            "2025-09-21 03:05:00",
            "user_001",
            "203.0.113.200",
            "device_9999",
            "failure",
            "",
        )
    )
    return _events(rows)


def test_feature_list_and_deny_list() -> None:
    assert len(NUMERIC_FEATURES) == 49
    assert len(CATEGORICAL_FEATURES) == 2
    assert not set(FEATURE_COLUMNS) & set(DENY_COLUMNS)
    for denied in (
        "is_anomaly",
        "auth_result",
        "user_id",
        "ip_address",
        "device_id",
        "timestamp",
        "archetype",
        "episode_id",
    ):
        assert denied in DENY_COLUMNS


def test_causality_truncation_and_future_shuffle() -> None:
    events = _sample()
    full = build_features(events)
    truncated = build_features(events.iloc[:30])
    pd.testing.assert_frame_equal(
        full.iloc[:30].reset_index(drop=True),
        truncated.reset_index(drop=True),
    )
    shuffled_future = events.copy()
    future = shuffled_future.iloc[30:].sample(frac=1.0, random_state=7)
    shuffled_future = pd.concat([shuffled_future.iloc[:30], future])
    rebuilt = build_features(shuffled_future)
    pd.testing.assert_frame_equal(
        full.iloc[:30].reset_index(drop=True),
        rebuilt.iloc[:30].reset_index(drop=True),
    )


def test_novelty_velocity_and_travel_features() -> None:
    features = build_features(_sample())
    last = features.iloc[-1]
    previous = features.iloc[-2]
    assert previous["is_new_ip"] == 1
    assert previous["is_new_device"] == 1
    assert previous["is_new_region"] == 1
    assert previous["region_changed_since_last"] == 1
    assert last["is_new_ip"] == 0
    assert last["user_failures_prior_10m"] == 1
    assert last["consecutive_prior_failures"] == 1
    assert last["user_events_prior_24h"] >= 2
    assert features.iloc[0]["has_prior_user_event"] == 0
    assert features.iloc[2]["has_prior_user_event"] == 1


def test_region_tables() -> None:
    assert region_of_ip("192.0.2.10") == "region_a"
    assert region_of_ip("203.0.113.200") == "region_g"
    assert distance_km("region_a", "region_a") == 0
    assert distance_km("region_a", "region_h") == distance_km("region_h", "region_a")
    assert "region_b" in neighbouring_regions("region_a")
    assert neighbouring_regions("region_h") == []
    assert nearest_regions("region_h")[0] == "region_g"


def test_reason_codes_outcome_free() -> None:
    row = {
        "user_failures_prior_10m": 4.0,
        "region_changed_since_last": 1.0,
        "log1p_implied_speed_kmh": float(np.log1p(2000.0)),
        "is_new_region": 1.0,
        "is_new_device": 1.0,
        "is_new_ip": 1.0,
        "user_hour_deviation_z": 3.0,
        "circular_hour_distance_from_user_mean": 6.0,
        "user_prior_hour_bucket_freq": 0.0,
        "consecutive_prior_failures": 4.0,
        "ip_distinct_users_prior_1h": 7.0,
    }
    codes = reason_codes_for_row(row)
    assert codes == [
        "FAILURE_BURST",
        "NEW_REGION_FAST_TRAVEL",
        "NEW_REGION",
        "NEW_DEVICE",
        "NEW_IP",
        "UNUSUAL_HOUR_FOR_USER",
        "FAILURE_RUN_BEFORE_EVENT",
        "IP_FANOUT_HIGH",
    ]
    quiet = {key: 0.0 for key in row}
    assert reason_codes_for_row(quiet) == []
    frame = build_features(_sample())
    joined = reason_codes(frame)
    assert len(joined) == len(frame)
    assert "NEW_DEVICE" in joined[-2]
