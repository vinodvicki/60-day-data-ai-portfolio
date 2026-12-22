"""Causal per-user history features, region tables and reason codes.

Day 45 protocol (plan.md section 4): every feature at time ``t`` uses
only events strictly prior in sorted order (timestamp, then
``event_id`` tie-break); windows are half-open ``[t-w, t)`` over prior
events. The current event's own ``auth_result`` is never a feature --
it is part of the label definition. Raw IDs, labels, archetype and
absolute timestamp are deny-listed. Synthetic data only.
"""

from __future__ import annotations

import math
from collections import deque
from typing import Any

import numpy as np
import pandas as pd

SEED = 42
REGIONS = tuple(f"region_{letter}" for letter in "abcdefgh")
REGION_COORDS: dict[str, tuple[float, float]] = {
    "region_a": (0.0, 0.0),
    "region_b": (600.0, 200.0),
    "region_c": (1200.0, -300.0),
    "region_d": (2000.0, 400.0),
    "region_e": (3000.0, -600.0),
    "region_f": (4500.0, 800.0),
    "region_g": (6500.0, -1000.0),
    "region_h": (9000.0, 1500.0),
}
# RFC 5737 TEST-NET slices per region (plan.md section 2): each region
# owns a 64-address primary slice plus a 32-address egress slice, so
# region is a deterministic function of IP (as GeoIP is in production).
_PRIMARY: dict[str, tuple[str, int, int]] = {
    "region_a": ("192.0.2", 0, 63),
    "region_b": ("192.0.2", 64, 127),
    "region_c": ("192.0.2", 128, 191),
    "region_d": ("192.0.2", 192, 255),
    "region_e": ("198.51.100", 0, 63),
    "region_f": ("198.51.100", 64, 127),
    "region_g": ("198.51.100", 128, 191),
    "region_h": ("198.51.100", 192, 255),
}
_EGRESS: dict[str, tuple[str, int, int]] = {
    "region_a": ("203.0.113", 0, 31),
    "region_b": ("203.0.113", 32, 63),
    "region_c": ("203.0.113", 64, 95),
    "region_d": ("203.0.113", 96, 127),
    "region_e": ("203.0.113", 128, 159),
    "region_f": ("203.0.113", 160, 191),
    "region_g": ("203.0.113", 192, 223),
    "region_h": ("203.0.113", 224, 255),
}
TEST_NET_PREFIXES = ("192.0.2.", "198.51.100.", "203.0.113.")


def _pool(spec: tuple[str, int, int]) -> list[str]:
    prefix, low, high = spec
    # Never emit a .0 / .255 boundary address (plan.md section 2).
    return [f"{prefix}.{host}" for host in range(low, high + 1) if host not in (0, 255)]


PRIMARY_IPS: dict[str, list[str]] = {r: _pool(_PRIMARY[r]) for r in REGIONS}
EGRESS_IPS: dict[str, list[str]] = {r: _pool(_EGRESS[r]) for r in REGIONS}
IP_REGION: dict[str, str] = {}
for _region in REGIONS:
    for _ip in PRIMARY_IPS[_region] + EGRESS_IPS[_region]:
        IP_REGION[_ip] = _region


def region_of_ip(ip_address: str) -> str:
    """Region owning a TEST-NET address (deterministic GeoIP analogue)."""
    return IP_REGION[ip_address]


def distance_km(region_a: str, region_b: str) -> int:
    """Invented inter-region distance, Euclidean km rounded (plan s.2)."""
    ax, ay = REGION_COORDS[region_a]
    bx, by = REGION_COORDS[region_b]
    return round(math.hypot(ax - bx, ay - by))


DISTANCES: dict[tuple[str, str], int] = {
    (a, b): distance_km(a, b) for a in REGIONS for b in REGIONS
}


def neighbouring_regions(region: str, max_km: float = 1500.0) -> list[str]:
    """Regions within ``max_km``, nearest first (ties alphabetical).

    Regions f/g/h have no region within 1500 km in the invented
    geometry; callers needing a neighbour fall back to the nearest
    region(s) via :func:`nearest_regions` (disclosed in methods doc).
    """
    others = [r for r in REGIONS if r != region]
    others.sort(key=lambda r: (DISTANCES[(region, r)], r))
    return [r for r in others if DISTANCES[(region, r)] < max_km]


def nearest_regions(region: str) -> list[str]:
    """All other regions sorted by invented distance, nearest first."""
    others = [r for r in REGIONS if r != region]
    others.sort(key=lambda r: (DISTANCES[(region, r)], r))
    return others


NUMERIC_FEATURES: tuple[str, ...] = (
    # History depth
    "log1p_prior_user_events",
    "days_since_first_seen_user",
    "has_prior_user_event",
    # Recency
    "log1p_minutes_since_last_user_event",
    "log1p_minutes_since_last_success",
    "log1p_minutes_since_last_failure",
    "has_prior_failure",
    # Velocity
    "user_events_prior_10m",
    "user_events_prior_1h",
    "user_events_prior_24h",
    "user_events_prior_7d",
    "user_failures_prior_10m",
    "user_failures_prior_1h",
    "user_failures_prior_24h",
    "user_failures_prior_7d",
    "user_failure_rate_prior_24h",
    "user_failure_rate_prior_7d",
    "consecutive_prior_failures",
    # Novelty vs prior seen-set
    "is_new_ip",
    "is_new_device",
    "is_new_region",
    "is_new_device_type",
    "is_new_os_family",
    "distinct_ips_prior_7d",
    "distinct_devices_prior_30d",
    "distinct_regions_prior_30d",
    "days_since_ip_last_seen",
    "days_since_device_last_seen",
    # Hour (per-user, circular)
    "hour_sin",
    "hour_cos",
    "is_weekend",
    "circular_hour_distance_from_user_mean",
    "user_hour_deviation_z",
    "user_prior_hour_bucket_freq",
    "user_prior_weekend_rate",
    # Travel
    "region_changed_since_last",
    "log1p_distance_from_last_region_km",
    "log1p_implied_speed_kmh",
    "same_region_new_ip",
    "is_modal_region",
    "log1p_distance_from_modal_region_km",
    # Cross-user IP/device
    "ip_distinct_users_prior_1h",
    "ip_distinct_users_prior_24h",
    "ip_failures_prior_1h",
    "ip_failures_prior_24h",
    "ip_events_prior_24h",
    "ip_failure_rate_prior_24h",
    "log1p_ip_prior_events",
    "device_distinct_users_prior_24h",
)
CATEGORICAL_FEATURES: tuple[str, ...] = ("device_type", "os_family")
FEATURE_COLUMNS: tuple[str, ...] = NUMERIC_FEATURES + CATEGORICAL_FEATURES
DENY_COLUMNS: tuple[str, ...] = (
    "is_anomaly",
    "anomaly_type",
    "episode_id",
    "user_id",
    "ip_address",
    "device_id",
    "timestamp",
    "auth_result",
    "archetype",
    "hard_negative",
)
# Causal feature values published with predictions so the dashboard
# alert explorer can show the numbers behind each reason code.
KEY_FEATURES: tuple[str, ...] = (
    "user_failures_prior_10m",
    "user_failures_prior_1h",
    "consecutive_prior_failures",
    "is_new_ip",
    "is_new_device",
    "is_new_region",
    "region_changed_since_last",
    "log1p_implied_speed_kmh",
    "user_hour_deviation_z",
    "circular_hour_distance_from_user_mean",
    "user_prior_hour_bucket_freq",
    "ip_distinct_users_prior_1h",
    "ip_failures_prior_1h",
)

REASON_CODES: tuple[str, ...] = (
    "FAILURE_BURST",
    "NEW_REGION_FAST_TRAVEL",
    "NEW_REGION",
    "NEW_DEVICE",
    "NEW_IP",
    "UNUSUAL_HOUR_FOR_USER",
    "FAILURE_RUN_BEFORE_EVENT",
    "IP_FANOUT_HIGH",
)


class _UserState:
    """Mutable prior-history state for one user."""

    __slots__ = (
        "consec_failures",
        "count",
        "device_last_seen",
        "events_7d",
        "first_ts",
        "history_30d",
        "hour_counts",
        "ip_last_seen",
        "last_failure_ts",
        "last_region",
        "last_success_ts",
        "last_ts",
        "region_counts",
        "seen_device_types",
        "seen_devices",
        "seen_ips",
        "seen_os",
        "seen_regions",
        "sum_cos",
        "sum_sin",
        "weekend_count",
    )

    def __init__(self) -> None:
        self.count = 0
        self.first_ts: float | None = None
        self.last_ts: float | None = None
        self.last_success_ts: float | None = None
        self.last_failure_ts: float | None = None
        self.consec_failures = 0
        self.last_region: str | None = None
        self.seen_ips: set[str] = set()
        self.seen_devices: set[str] = set()
        self.seen_regions: set[str] = set()
        self.seen_device_types: set[str] = set()
        self.seen_os: set[str] = set()
        self.ip_last_seen: dict[str, float] = {}
        self.device_last_seen: dict[str, float] = {}
        self.region_counts: dict[str, int] = {}
        self.hour_counts: list[int] = [0] * 24
        self.weekend_count = 0
        self.sum_sin = 0.0
        self.sum_cos = 0.0
        self.events_7d: deque[tuple[float, int]] = deque()
        self.history_30d: deque[tuple[float, str, str, str]] = deque()


def _log1p_minutes(now: float, then: float | None) -> float:
    if then is None:
        return float(math.log1p(10080.0))
    minutes = min(max((now - then) / 60.0, 0.0), 10080.0)
    return float(math.log1p(minutes))


def build_features(events: pd.DataFrame) -> pd.DataFrame:
    """Causal features for every event, in chronological sorted order.

    Input columns: ``timestamp``, ``user_id``, ``ip_address``,
    ``region``, ``device_id``, ``device_type``, ``os_family``,
    ``auth_result`` and optionally ``event_id`` (tie-break). Output
    carries ``event_id`` (if present) plus the 49 numeric and 2
    categorical features. State is per-user / per-IP / per-device
    deques, so cost is O(n * window), never full-history scans.
    """
    frame = events.copy()
    frame["timestamp"] = pd.to_datetime(frame["timestamp"])
    sort_cols = ["timestamp"] + (["event_id"] if "event_id" in frame else [])
    frame = frame.sort_values(sort_cols, kind="stable").reset_index(drop=True)

    epoch = frame["timestamp"].astype("int64").to_numpy(dtype=float) / 1e9
    hours = (
        frame["timestamp"].dt.hour.to_numpy(dtype=float)
        + frame["timestamp"].dt.minute.to_numpy(dtype=float) / 60.0
        + frame["timestamp"].dt.second.to_numpy(dtype=float) / 3600.0
    )
    hour_bucket = frame["timestamp"].dt.hour.to_numpy(dtype=int)
    is_weekend = (frame["timestamp"].dt.day_of_week.to_numpy(dtype=int) >= 5).astype(
        int
    )
    users = frame["user_id"].astype(str).tolist()
    ips = frame["ip_address"].astype(str).tolist()
    regions = frame["region"].astype(str).tolist()
    devices = frame["device_id"].astype(str).tolist()
    device_types = frame["device_type"].astype(str).tolist()
    os_families = frame["os_family"].astype(str).tolist()
    is_failure = (frame["auth_result"].astype(str) == "failure").to_numpy(dtype=int)

    n = len(frame)
    out: dict[str, np.ndarray] = {
        name: np.zeros(n, dtype=float) for name in NUMERIC_FEATURES
    }
    user_state: dict[str, _UserState] = {}
    ip_history: dict[str, deque[tuple[float, str, int]]] = {}
    ip_total: dict[str, int] = {}
    device_history: dict[str, deque[tuple[float, str]]] = {}

    for i in range(n):
        now = float(epoch[i])
        user = users[i]
        ip = ips[i]
        region = regions[i]
        device = devices[i]
        state = user_state.get(user)
        if state is None:
            state = _UserState()
            user_state[user] = state
        # Evict out-of-window prior events (half-open windows).
        while state.events_7d and state.events_7d[0][0] < now - 7 * 86400:
            state.events_7d.popleft()
        while state.history_30d and state.history_30d[0][0] < now - 30 * 86400:
            state.history_30d.popleft()
        ip_hist = ip_history.setdefault(ip, deque())
        while ip_hist and ip_hist[0][0] < now - 86400:
            ip_hist.popleft()
        dev_hist = device_history.setdefault(device, deque())
        while dev_hist and dev_hist[0][0] < now - 86400:
            dev_hist.popleft()

        prior = state.count
        out["log1p_prior_user_events"][i] = math.log1p(prior)
        out["days_since_first_seen_user"][i] = (
            min((now - state.first_ts) / 86400.0, 140.0)
            if state.first_ts is not None
            else 0.0
        )
        out["has_prior_user_event"][i] = 1.0 if prior else 0.0
        out["log1p_minutes_since_last_user_event"][i] = _log1p_minutes(
            now, state.last_ts
        )
        out["log1p_minutes_since_last_success"][i] = _log1p_minutes(
            now, state.last_success_ts
        )
        out["log1p_minutes_since_last_failure"][i] = _log1p_minutes(
            now, state.last_failure_ts
        )
        out["has_prior_failure"][i] = 1.0 if state.last_failure_ts is not None else 0.0

        c10 = c1h = c24 = c7d = f10 = f1h = f24 = f7d = 0
        for ts, failed in state.events_7d:
            age = now - ts
            c7d += 1
            f7d += failed
            if age <= 86400:
                c24 += 1
                f24 += failed
                if age <= 3600:
                    c1h += 1
                    f1h += failed
                    if age <= 600:
                        c10 += 1
                        f10 += failed
        out["user_events_prior_10m"][i] = c10
        out["user_events_prior_1h"][i] = c1h
        out["user_events_prior_24h"][i] = c24
        out["user_events_prior_7d"][i] = c7d
        out["user_failures_prior_10m"][i] = f10
        out["user_failures_prior_1h"][i] = f1h
        out["user_failures_prior_24h"][i] = f24
        out["user_failures_prior_7d"][i] = f7d
        out["user_failure_rate_prior_24h"][i] = f24 / max(1, c24)
        out["user_failure_rate_prior_7d"][i] = f7d / max(1, c7d)
        out["consecutive_prior_failures"][i] = min(state.consec_failures, 20)

        is_new_ip = 0.0 if ip in state.seen_ips else 1.0
        out["is_new_ip"][i] = is_new_ip
        out["is_new_device"][i] = 0.0 if device in state.seen_devices else 1.0
        out["is_new_region"][i] = 0.0 if region in state.seen_regions else 1.0
        out["is_new_device_type"][i] = (
            0.0 if device_types[i] in state.seen_device_types else 1.0
        )
        out["is_new_os_family"][i] = 0.0 if os_families[i] in state.seen_os else 1.0
        history = state.history_30d
        out["distinct_ips_prior_7d"][i] = len(
            {past_ip for ts, past_ip, _, _ in history if now - ts <= 7 * 86400}
        )
        out["distinct_devices_prior_30d"][i] = len(
            {past_device for _, _, past_device, _ in history}
        )
        out["distinct_regions_prior_30d"][i] = len(
            {past_region for _, _, _, past_region in history}
        )
        out["days_since_ip_last_seen"][i] = (
            min((now - state.ip_last_seen[ip]) / 86400.0, 30.0)
            if ip in state.ip_last_seen
            else 30.0
        )
        out["days_since_device_last_seen"][i] = (
            min((now - state.device_last_seen[device]) / 86400.0, 30.0)
            if device in state.device_last_seen
            else 30.0
        )

        angle = 2.0 * math.pi * float(hours[i]) / 24.0
        out["hour_sin"][i] = math.sin(angle)
        out["hour_cos"][i] = math.cos(angle)
        out["is_weekend"][i] = float(is_weekend[i])
        if prior:
            mean_angle = math.atan2(state.sum_sin, state.sum_cos)
            diff = abs((angle - mean_angle + math.pi) % (2.0 * math.pi) - math.pi)
            distance_hours = diff * 24.0 / (2.0 * math.pi)
            resultant = math.hypot(state.sum_sin, state.sum_cos) / prior
            if resultant >= 1.0:
                circ_sd = 0.0
            elif resultant <= 0.0:
                circ_sd = 12.0
            else:
                circ_sd = math.sqrt(-2.0 * math.log(resultant)) * 24.0 / (2.0 * math.pi)
            out["circular_hour_distance_from_user_mean"][i] = distance_hours
            out["user_hour_deviation_z"][i] = min(
                distance_hours / max(circ_sd, 0.5), 6.0
            )
            out["user_prior_hour_bucket_freq"][i] = (
                state.hour_counts[int(hour_bucket[i])] / prior
            )
            out["user_prior_weekend_rate"][i] = state.weekend_count / prior

        region_changed = (
            1.0
            if state.last_region is not None and region != state.last_region
            else 0.0
        )
        out["region_changed_since_last"][i] = region_changed
        last_distance = (
            DISTANCES[(state.last_region, region)] if state.last_region else 0
        )
        out["log1p_distance_from_last_region_km"][i] = math.log1p(last_distance)
        if state.last_ts is None or last_distance == 0:
            speed = 0.0
        else:
            dt_hours = (now - state.last_ts) / 3600.0
            speed = last_distance / dt_hours if dt_hours > 0 else 20000.0
            speed = min(speed, 20000.0)
        out["log1p_implied_speed_kmh"][i] = math.log1p(speed)
        out["same_region_new_ip"][i] = (
            1.0 if is_new_ip and state.last_region == region else 0.0
        )
        if state.region_counts:
            top = max(state.region_counts.values())
            modal = min(r for r, c in state.region_counts.items() if c == top)
            out["is_modal_region"][i] = 1.0 if region == modal else 0.0
            out["log1p_distance_from_modal_region_km"][i] = math.log1p(
                DISTANCES[(modal, region)]
            )

        ip_users_1h: set[str] = set()
        ip_users_24h: set[str] = set()
        ip_fail_1h = 0
        ip_fail_24h = 0
        for ts, past_user, failed in ip_hist:
            ip_users_24h.add(past_user)
            ip_fail_24h += failed
            if now - ts <= 3600:
                ip_users_1h.add(past_user)
                ip_fail_1h += failed
        out["ip_distinct_users_prior_1h"][i] = len(ip_users_1h)
        out["ip_distinct_users_prior_24h"][i] = len(ip_users_24h)
        out["ip_failures_prior_1h"][i] = ip_fail_1h
        out["ip_failures_prior_24h"][i] = ip_fail_24h
        out["ip_events_prior_24h"][i] = len(ip_hist)
        out["ip_failure_rate_prior_24h"][i] = ip_fail_24h / max(1, len(ip_hist))
        out["log1p_ip_prior_events"][i] = math.log1p(ip_total.get(ip, 0))
        out["device_distinct_users_prior_24h"][i] = len({u for _, u in dev_hist})

        # Update state with the current event only after scoring it.
        failed_now = int(is_failure[i])
        state.count += 1
        if state.first_ts is None:
            state.first_ts = now
        state.last_ts = now
        if failed_now:
            state.last_failure_ts = now
            state.consec_failures += 1
        else:
            state.last_success_ts = now
            state.consec_failures = 0
        state.last_region = region
        state.seen_ips.add(ip)
        state.seen_devices.add(device)
        state.seen_regions.add(region)
        state.seen_device_types.add(device_types[i])
        state.seen_os.add(os_families[i])
        state.ip_last_seen[ip] = now
        state.device_last_seen[device] = now
        state.region_counts[region] = state.region_counts.get(region, 0) + 1
        state.hour_counts[int(hour_bucket[i])] += 1
        state.weekend_count += int(is_weekend[i])
        state.sum_sin += math.sin(angle)
        state.sum_cos += math.cos(angle)
        state.events_7d.append((now, failed_now))
        state.history_30d.append((now, ip, device, region))
        ip_hist.append((now, user, failed_now))
        ip_total[ip] = ip_total.get(ip, 0) + 1
        dev_hist.append((now, user))

    result = pd.DataFrame(out)
    result["device_type"] = device_types
    result["os_family"] = os_families
    if "event_id" in frame:
        result.insert(0, "event_id", frame["event_id"].to_numpy())
    return result


def reason_codes_for_row(row: dict[str, Any]) -> list[str]:
    """Deterministic outcome-free reason codes (plan.md section 7).

    Explainability only -- login logs have no free text and this is
    not NLP. Codes describe causal features, not correctness.
    """
    codes: list[str] = []
    speed = float(np.expm1(float(row["log1p_implied_speed_kmh"])))
    if float(row["user_failures_prior_10m"]) >= 3:
        codes.append("FAILURE_BURST")
    if float(row["region_changed_since_last"]) == 1 and speed > 500:
        codes.append("NEW_REGION_FAST_TRAVEL")
    if float(row["is_new_region"]) == 1:
        codes.append("NEW_REGION")
    if float(row["is_new_device"]) == 1:
        codes.append("NEW_DEVICE")
    if float(row["is_new_ip"]) == 1:
        codes.append("NEW_IP")
    if float(row["user_hour_deviation_z"]) >= 2.5 or (
        float(row["circular_hour_distance_from_user_mean"]) >= 4
        and float(row["user_prior_hour_bucket_freq"]) <= 0.01
    ):
        codes.append("UNUSUAL_HOUR_FOR_USER")
    if float(row["consecutive_prior_failures"]) >= 3:
        codes.append("FAILURE_RUN_BEFORE_EVENT")
    if float(row["ip_distinct_users_prior_1h"]) >= 5:
        codes.append("IP_FANOUT_HIGH")
    return codes


def reason_codes(frame: pd.DataFrame) -> list[str]:
    """Semicolon-joined reason codes per feature row ('' if none)."""
    needed = [
        "user_failures_prior_10m",
        "region_changed_since_last",
        "log1p_implied_speed_kmh",
        "is_new_region",
        "is_new_device",
        "is_new_ip",
        "user_hour_deviation_z",
        "circular_hour_distance_from_user_mean",
        "user_prior_hour_bucket_freq",
        "consecutive_prior_failures",
        "ip_distinct_users_prior_1h",
    ]
    columns = {name: frame[name].to_numpy(dtype=float) for name in needed}
    joined: list[str] = []
    for i in range(len(frame)):
        row = {name: float(values[i]) for name, values in columns.items()}
        joined.append(";".join(reason_codes_for_row(row)))
    return joined
