"""Day 45 pipeline: synthetic login-log generator + processed build.

Synthetic data only (plan.md sections 2-3): 400 pseudonymous users,
RFC 5737 TEST-NET IPs only, fictional regions, seed 42, no network
code at all. Default mode generates the raw log/labels (gzip parts,
15,000 rows each) plus the S1 password-spraying files, records
provenance in ``data/data_source.json`` and builds every processed
CSV. ``--offline`` rebuilds processed CSVs from the committed raw
files (S1 read from disk, S2 regenerated in-memory from seed 1042),
byte-identically, and never touches ``data_source.json``.

Protocol: chronological burn-in/train/validation/test, causal
features, winner + threshold from validation only (val-A Platt
calibration, val-B FPR <= 1% threshold), test scored once.
"""

from __future__ import annotations

import os

# Single-threaded BLAS/OpenMP: multithreaded reductions can make model
# scores vary run-to-run, breaking byte-identical offline rebuilds
# (Day 44 tester defect). Must precede numpy/sklearn imports.
for _var in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[_var] = "1"

import argparse
import gzip
import hashlib
import io
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance

try:
    from src.features import (
        CATEGORICAL_FEATURES,
        EGRESS_IPS,
        KEY_FEATURES,
        NUMERIC_FEATURES,
        PRIMARY_IPS,
        REASON_CODES,
        REGIONS,
        build_features,
        distance_km,
        nearest_regions,
        neighbouring_regions,
        reason_codes,
    )
    from src.model import (
        HISTGB_GRID,
        LOGISTIC_GRID,
        ML_MODELS,
        PROBABILISTIC_MODELS,
        PlattCalibrator,
        brier,
        calibration_table,
        choose_threshold,
        confusion_at,
        expected_calibration_error,
        make_model,
        pr_auc,
        rates,
        raw_scores,
        roc_auc,
        rule_scores,
        scenario_metrics,
        select_winner,
        wilson_interval,
    )
except ImportError:  # pragma: no cover - direct script execution
    from features import (  # type: ignore[no-redef]
        CATEGORICAL_FEATURES,
        EGRESS_IPS,
        KEY_FEATURES,
        NUMERIC_FEATURES,
        PRIMARY_IPS,
        REASON_CODES,
        REGIONS,
        build_features,
        distance_km,
        nearest_regions,
        neighbouring_regions,
        reason_codes,
    )
    from model import (  # type: ignore[no-redef]
        HISTGB_GRID,
        LOGISTIC_GRID,
        ML_MODELS,
        PROBABILISTIC_MODELS,
        PlattCalibrator,
        brier,
        calibration_table,
        choose_threshold,
        confusion_at,
        expected_calibration_error,
        make_model,
        pr_auc,
        rates,
        raw_scores,
        roc_auc,
        rule_scores,
        scenario_metrics,
        select_winner,
        wilson_interval,
    )

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
PROCESSED = ROOT / "data" / "processed"
GENERATOR_VERSION = "1.0.0"
SEED = 42
START = pd.Timestamp("2025-09-01")
END_EXCLUSIVE = pd.Timestamp("2026-01-19")
N_DAYS = 140
SCORED_START_DAY = 14
ROWS_PER_PART = 15000
ARCHETYPES = ("office", "shift", "night_owl", "traveller")
ANOMALY_TYPES = (
    "brute_force_burst",
    "impossible_travel",
    "unusual_hour",
    "new_device_new_ip",
    "success_after_failures",
)
HARD_NEGATIVE_TAGS = (
    "legit_travel",
    "device_replacement",
    "vpn_egress",
    "vpn_neighbour",
    "dhcp_change",
    "late_night",
    "typo_retry",
)
EVENT_COLUMNS = [
    "event_id",
    "timestamp",
    "user_id",
    "ip_address",
    "region",
    "device_id",
    "device_type",
    "os_family",
    "auth_result",
]
LABEL_COLUMNS = [
    "event_id",
    "is_anomaly",
    "anomaly_type",
    "episode_id",
    "archetype",
    "hard_negative",
]
SPLIT_DATES = {
    "burn_in": ("2025-09-01", "2025-09-14"),
    "train": ("2025-09-15", "2025-11-23"),
    "validation": ("2025-11-24", "2025-12-21"),
    "validation_a": ("2025-11-24", "2025-12-07"),
    "validation_b": ("2025-12-08", "2025-12-21"),
    "test": ("2025-12-22", "2026-01-18"),
}


def assign_split(timestamps: pd.Series) -> pd.Series:
    """Chronological split label per timestamp (plan.md section 2.1)."""
    dates = pd.to_datetime(timestamps).dt.normalize()
    split = pd.Series("outside", index=timestamps.index, dtype=object)
    split[(dates >= "2025-09-01") & (dates <= "2025-09-14")] = "burn_in"
    split[(dates >= "2025-09-15") & (dates <= "2025-11-23")] = "train"
    split[(dates >= "2025-11-24") & (dates <= "2025-12-21")] = "validation"
    split[(dates >= "2025-12-22") & (dates <= "2026-01-18")] = "test"
    return split


@dataclass
class Profile:
    """Latent synthetic user profile (generator parameter, not a person)."""

    user_id: str
    archetype: str
    home_region: str
    home_ip: str
    current_home_ip: str
    known_devices: list[int]
    centre: float
    shift_phase: int
    typo_p: float
    replacement_ts: pd.Timestamp | None
    replacement_device: int | None


@dataclass
class DeviceRegistry:
    """Internal device IDs with coarse type/OS; relabelled at the end."""

    info: dict[int, tuple[str, str]] = field(default_factory=dict)
    next_id: int = 1

    def new_device(self, rng: np.random.Generator, kind: str = "primary") -> int:
        if kind == "secondary":
            device_type = str(
                rng.choice(["mobile", "tablet", "laptop"], p=[0.80, 0.15, 0.05])
            )
        else:
            device_type = str(
                rng.choice(["laptop", "mobile", "tablet"], p=[0.70, 0.25, 0.05])
            )
        os_options: dict[str, tuple[list[str], list[float]]] = {
            "laptop": (["windows", "macos", "linux"], [0.55, 0.35, 0.10]),
            "mobile": (["android", "ios"], [0.55, 0.45]),
            "tablet": (["android", "ios"], [0.50, 0.50]),
        }
        options, probs = os_options[device_type]
        os_family = str(rng.choice(options, p=probs))
        device_id = self.next_id
        self.next_id += 1
        self.info[device_id] = (device_type, os_family)
        return device_id


def _choice(rng: np.random.Generator, options: list[str]) -> str:
    return options[int(rng.integers(0, len(options)))]


def generate_profiles(
    rng: np.random.Generator, registry: DeviceRegistry
) -> list[Profile]:
    """400 profiles with exact archetype/region/device counts (s.3.1)."""
    archetypes = np.array(
        ["office"] * 220 + ["shift"] * 80 + ["night_owl"] * 40 + ["traveller"] * 60
    )
    rng.shuffle(archetypes)
    region_counts = [88, 72, 64, 56, 48, 32, 24, 16]
    homes = np.array(
        [region for region, count in zip(REGIONS, region_counts) for _ in range(count)]
    )
    rng.shuffle(homes)
    device_counts = np.array([1] * 260 + [2] * 140)
    rng.shuffle(device_counts)

    profiles: list[Profile] = []
    for index in range(400):
        archetype = str(archetypes[index])
        home_region = str(homes[index])
        known = [registry.new_device(rng, "primary")]
        if int(device_counts[index]) == 2:
            known.append(registry.new_device(rng, "secondary"))
        home_ip = _choice(rng, PRIMARY_IPS[home_region])
        if archetype == "office":
            centre = float(rng.normal(9.5, 0.7))
            shift_phase = 0
        elif archetype == "night_owl":
            centre = float(rng.normal(1.0, 0.8))
            shift_phase = 0
        elif archetype == "traveller":
            centre = float(rng.normal(10.0, 1.2))
            shift_phase = 0
        else:
            centre = float([6.0, 14.0, 22.0][int(rng.integers(0, 3))])
            shift_phase = int(rng.integers(0, 14))
        typo_p = float(rng.uniform(0.01, 0.06))
        replacement_ts: pd.Timestamp | None = None
        replacement_device: int | None = None
        if float(rng.random()) < 0.25:
            replacement_day = int(rng.integers(0, N_DAYS))
            replacement_ts = START + pd.Timedelta(days=replacement_day)
            replacement_device = registry.new_device(rng, "primary")
        profiles.append(
            Profile(
                user_id=f"user_{index + 1:03d}",
                archetype=archetype,
                home_region=home_region,
                home_ip=home_ip,
                current_home_ip=home_ip,
                known_devices=known,
                centre=centre,
                shift_phase=shift_phase,
                typo_p=typo_p,
                replacement_ts=replacement_ts,
                replacement_device=replacement_device,
            )
        )
    return profiles


def centre_for_day(profile: Profile, day_index: int) -> float:
    """Active-hour centre, with shift rotation +8h every 14 days."""
    if profile.archetype == "shift":
        rotations = (day_index + profile.shift_phase) // 14
        return (profile.centre + 8.0 * rotations) % 24.0
    return profile.centre % 24.0


_HOUR_SD = {"office": 1.6, "shift": 1.4, "night_owl": 1.8, "traveller": 2.4}
_DAILY_RATE = {
    "office": (1.85, 0.35),
    "shift": (1.70, 1.10),
    "night_owl": (1.60, 0.90),
    "traveller": (1.70, 0.80),
}


def sample_hour(rng: np.random.Generator, profile: Profile, day_index: int) -> float:
    centre = centre_for_day(profile, day_index)
    return float(rng.normal(centre, _HOUR_SD[profile.archetype]) % 24.0)


def _timestamp(day_index: int, hour: float) -> pd.Timestamp:
    seconds = round((hour % 24.0) * 3600.0) % 86400
    return START + pd.Timedelta(days=day_index, seconds=seconds)


def _known_device(rng: np.random.Generator, profile: Profile, ts: pd.Timestamp) -> int:
    primary = profile.known_devices[0]
    if (
        profile.replacement_device is not None
        and profile.replacement_ts is not None
        and ts >= profile.replacement_ts
    ):
        primary = profile.replacement_device
    if len(profile.known_devices) == 2 and float(rng.random()) >= 0.85:
        return profile.known_devices[1]
    return primary


@dataclass
class _EventSink:
    records: list[dict[str, Any]] = field(default_factory=list)
    seq: int = 0

    def add(
        self,
        ts: pd.Timestamp,
        profile: Profile,
        ip_address: str,
        region: str,
        device: int,
        success: bool,
        anomaly_type: str = "normal",
        episode_id: str = "",
        hard_negative: str = "",
    ) -> None:
        self.seq += 1
        self.records.append(
            {
                "timestamp": ts,
                "user_id": profile.user_id,
                "ip_address": ip_address,
                "region": region,
                "device_internal": device,
                "auth_result": "success" if success else "failure",
                "is_anomaly": 0 if anomaly_type == "normal" else 1,
                "anomaly_type": anomaly_type,
                "episode_id": episode_id,
                "archetype": profile.archetype,
                "hard_negative": hard_negative,
                "gen_seq": self.seq,
            }
        )


def _generate_normal(
    rng: np.random.Generator,
    profiles: list[Profile],
    registry: DeviceRegistry,
    sink: _EventSink,
    hard_negative_multiplier: float = 1.0,
) -> None:
    """Normal events user by user, chronological within user (s.3.1-3.2)."""
    for profile in profiles:
        travel_until = -1
        travel_region = profile.home_region
        travel_ip = profile.home_ip
        travel_device: int | None = None
        replacement_seen = False
        for day in range(N_DAYS):
            date = START + pd.Timedelta(days=day)
            travelling = day <= travel_until
            if not travelling:
                start_p = 0.012 if profile.archetype == "traveller" else 0.0015
                if float(rng.random()) < start_p * hard_negative_multiplier:
                    if profile.archetype == "traveller":
                        duration = int(rng.integers(2, 6))
                    else:
                        duration = int(rng.integers(1, 4))
                    travel_until = day + duration - 1
                    travelling = True
                    within = [
                        r
                        for r in REGIONS
                        if r != profile.home_region
                        and distance_km(profile.home_region, r) <= 2500
                    ]
                    if within and float(rng.random()) < 0.70:
                        travel_region = _choice(rng, within)
                    else:
                        travel_region = _choice(
                            rng, [r for r in REGIONS if r != profile.home_region]
                        )
                    travel_ip = _choice(rng, PRIMARY_IPS[travel_region])
                    travel_device = (
                        registry.new_device(rng, "primary")
                        if float(rng.random()) >= 0.85
                        else None
                    )
            weekday_rate, weekend_rate = _DAILY_RATE[profile.archetype]
            lam = weekend_rate if date.day_of_week >= 5 else weekday_rate
            n_attempts = int(rng.poisson(lam))
            attempts: list[tuple[pd.Timestamp, bool]] = []
            for _ in range(n_attempts):
                late_night = False
                if profile.archetype == "office" and float(rng.random()) < 0.02:
                    hour = float(rng.uniform(19.0, 23.0))
                    late_night = True
                else:
                    hour = sample_hour(rng, profile, day)
                attempts.append((_timestamp(day, hour), late_night))
            attempts.sort(key=lambda item: item[0])
            for ts, late_night in attempts:
                tag = ""
                if travelling:
                    ip_address, region = travel_ip, travel_region
                    device = (
                        travel_device
                        if travel_device is not None
                        else _known_device(rng, profile, ts)
                    )
                    tag = "legit_travel"
                else:
                    region = profile.home_region
                    ip_address = profile.current_home_ip
                    vpn_draw = float(rng.random())
                    if vpn_draw < 0.008 * hard_negative_multiplier:
                        ip_address = _choice(rng, EGRESS_IPS[region])
                        tag = "vpn_egress"
                    elif vpn_draw < 0.010 * hard_negative_multiplier:
                        neighbours = (
                            neighbouring_regions(region) or nearest_regions(region)[:1]
                        )
                        region = _choice(rng, neighbours)
                        ip_address = _choice(rng, EGRESS_IPS[region])
                        tag = "vpn_neighbour"
                    if float(rng.random()) < 0.003 * hard_negative_multiplier:
                        profile.current_home_ip = _choice(
                            rng, PRIMARY_IPS[profile.home_region]
                        )
                        if not tag:
                            ip_address = profile.current_home_ip
                            tag = "dhcp_change"
                    device = _known_device(rng, profile, ts)
                if (
                    not replacement_seen
                    and profile.replacement_device is not None
                    and device == profile.replacement_device
                ):
                    replacement_seen = True
                    tag = "device_replacement"
                elif late_night and not tag:
                    tag = "late_night"
                failed = float(rng.random()) < profile.typo_p
                sink.add(
                    ts,
                    profile,
                    ip_address,
                    region,
                    device,
                    not failed,
                    hard_negative=tag,
                )
                retries = 0
                current_ts = ts
                while failed and retries < 2 and float(rng.random()) < 0.70:
                    delay_minutes = float(rng.uniform(1.0, 6.0))
                    current_ts = current_ts + pd.Timedelta(
                        seconds=round(delay_minutes * 60.0)
                    )
                    if current_ts >= END_EXCLUSIVE:
                        break
                    retries += 1
                    failed = float(rng.random()) < profile.typo_p / 2.0
                    sink.add(
                        current_ts,
                        profile,
                        ip_address,
                        region,
                        device,
                        not failed,
                        hard_negative="typo_retry",
                    )


def _foreign_region(rng: np.random.Generator, home_region: str) -> str:
    return _choice(rng, [r for r in REGIONS if r != home_region])


def _new_ip(rng: np.random.Generator, region: str, prior_ips: set[str]) -> str:
    ip_address = _choice(rng, PRIMARY_IPS[region])
    for _ in range(10):
        if ip_address not in prior_ips:
            break
        ip_address = _choice(rng, PRIMARY_IPS[region])
    return ip_address


def _generate_anomalies(
    rng: np.random.Generator,
    profiles: list[Profile],
    registry: DeviceRegistry,
    sink: _EventSink,
    variant: str = "primary",
) -> None:
    """Primary anomaly episodes by calendar day, then type T1-T5 (s.3.3)."""
    by_user = {p.user_id: p for p in profiles}
    normal_by_user_day: dict[tuple[str, int], list[pd.Timestamp]] = {}
    user_prior_ips: dict[str, set[str]] = {p.user_id: set() for p in profiles}
    for record in sink.records:
        user_prior_ips[str(record["user_id"])].add(str(record["ip_address"]))
        day = int((record["timestamp"] - START).days)
        normal_by_user_day.setdefault((str(record["user_id"]), day), []).append(
            record["timestamp"]
        )
    lambdas = {
        "brute_force_burst": 0.35,
        "impossible_travel": 3.0,
        "unusual_hour": 3.0,
        "new_device_new_ip": 2.2,
        "success_after_failures": 0.32,
    }
    episode_number = 0
    for day in range(SCORED_START_DAY, N_DAYS):
        for anomaly_type in ANOMALY_TYPES:
            for _ in range(int(rng.poisson(lambdas[anomaly_type]))):
                episode_number += 1
                episode_id = f"ep_{episode_number:06d}"
                profile = profiles[int(rng.integers(0, len(profiles)))]
                if anomaly_type == "brute_force_burst":
                    mixture = float(rng.random())
                    if mixture < 0.50:
                        size = int(rng.integers(6, 11))
                    elif mixture < 0.85:
                        size = int(rng.integers(11, 21))
                    else:
                        size = int(rng.integers(21, 31))
                    if variant == "s2":
                        size = int(np.ceil(size / 2))
                    duration = float(rng.uniform(2.0, 20.0))
                    start = _timestamp(day, float(rng.uniform(0.0, 24.0)))
                    region = _foreign_region(rng, profile.home_region)
                    if float(rng.random()) < 0.85:
                        ips = [_choice(rng, PRIMARY_IPS[region])]
                    else:
                        ips = [
                            _choice(rng, PRIMARY_IPS[region])
                            for _ in range(int(rng.integers(2, 4)))
                        ]
                    device = (
                        registry.new_device(rng, "primary")
                        if float(rng.random()) < 0.90
                        else _known_device(rng, profile, start)
                    )
                    offsets = np.sort(rng.uniform(0.0, duration, size=size))
                    final_success = float(rng.random()) < 0.08
                    for position, offset in enumerate(offsets):
                        ts = start + pd.Timedelta(seconds=round(float(offset) * 60))
                        if ts >= END_EXCLUSIVE:
                            continue
                        success = final_success and position == size - 1
                        ip_address = ips[position % len(ips)]
                        sink.add(
                            ts,
                            profile,
                            ip_address,
                            region,
                            device,
                            success,
                            anomaly_type,
                            episode_id,
                        )
                        user_prior_ips[profile.user_id].add(ip_address)
                elif anomaly_type == "impossible_travel":
                    attempts = 0
                    while (profile.user_id, day) not in normal_by_user_day:
                        profile = profiles[int(rng.integers(0, len(profiles)))]
                        attempts += 1
                        if attempts > 1000:  # pragma: no cover - defensive
                            break
                    anchors = normal_by_user_day.get((profile.user_id, day), [])
                    if not anchors:
                        continue
                    anchor = anchors[int(rng.integers(0, len(anchors)))]
                    if variant == "s2":
                        delta_minutes = float(rng.uniform(60.0, 360.0))
                        candidates = [
                            r
                            for r in REGIONS
                            if 800 <= distance_km(profile.home_region, r) <= 3000
                        ]
                    else:
                        if float(rng.random()) < 0.80:
                            delta_minutes = float(rng.uniform(10.0, 180.0))
                            candidates = [
                                r
                                for r in REGIONS
                                if distance_km(profile.home_region, r) > 2500
                            ]
                        else:
                            delta_minutes = float(rng.uniform(180.0, 480.0))
                            candidates = [
                                r
                                for r in REGIONS
                                if 800 <= distance_km(profile.home_region, r) <= 2500
                            ]
                    ts = anchor + pd.Timedelta(seconds=round(delta_minutes * 60.0))
                    if ts >= END_EXCLUSIVE or ts < START + pd.Timedelta(
                        days=SCORED_START_DAY
                    ):
                        continue
                    if not candidates:
                        candidates = nearest_regions(profile.home_region)[-1:]
                    region = _choice(rng, candidates)
                    ip_address = _choice(rng, PRIMARY_IPS[region])
                    device = (
                        registry.new_device(rng, "primary")
                        if float(rng.random()) < 0.70
                        else _known_device(rng, profile, ts)
                    )
                    sink.add(
                        ts,
                        profile,
                        ip_address,
                        region,
                        device,
                        float(rng.random()) < 0.90,
                        anomaly_type,
                        episode_id,
                    )
                    user_prior_ips[profile.user_id].add(ip_address)
                elif anomaly_type == "unusual_hour":
                    centre = centre_for_day(profile, day)
                    if variant == "s2":
                        magnitude = float(rng.uniform(3.0, 6.0))
                    elif float(rng.random()) < 0.80:
                        magnitude = float(rng.uniform(5.0, 9.0))
                    else:
                        magnitude = float(rng.uniform(3.5, 5.0))
                    sign = 1.0 if float(rng.random()) < 0.5 else -1.0
                    jitter = float(rng.uniform(-30.0, 30.0)) / 60.0
                    ts = _timestamp(day, centre + sign * magnitude + jitter)
                    if float(rng.random()) < 0.85:
                        region, ip_address = profile.home_region, profile.home_ip
                    else:
                        neighbours = (
                            neighbouring_regions(profile.home_region)
                            or nearest_regions(profile.home_region)[:1]
                        )
                        region = _choice(rng, [profile.home_region, *neighbours])
                        ip_address = _new_ip(
                            rng, region, user_prior_ips[profile.user_id]
                        )
                    device = (
                        _known_device(rng, profile, ts)
                        if float(rng.random()) < 0.90
                        else registry.new_device(rng, "primary")
                    )
                    sink.add(
                        ts,
                        profile,
                        ip_address,
                        region,
                        device,
                        float(rng.random()) < 0.80,
                        anomaly_type,
                        episode_id,
                    )
                    user_prior_ips[profile.user_id].add(ip_address)
                elif anomaly_type == "new_device_new_ip":
                    ts = _timestamp(day, sample_hour(rng, profile, day))
                    if float(rng.random()) < 0.60:
                        region = profile.home_region
                    else:
                        neighbours = (
                            neighbouring_regions(profile.home_region)
                            or nearest_regions(profile.home_region)[:1]
                        )
                        region = _choice(rng, neighbours)
                    ip_address = _new_ip(rng, region, user_prior_ips[profile.user_id])
                    known_p = 0.30 if variant == "s2" else 0.0
                    device = (
                        _known_device(rng, profile, ts)
                        if float(rng.random()) < known_p
                        else registry.new_device(rng, "primary")
                    )
                    sink.add(
                        ts,
                        profile,
                        ip_address,
                        region,
                        device,
                        float(rng.random()) < 0.90,
                        anomaly_type,
                        episode_id,
                    )
                    user_prior_ips[profile.user_id].add(ip_address)
                else:  # success_after_failures
                    if variant == "s2":
                        n_failures = int(rng.integers(3, 6))
                    else:
                        n_failures = int(rng.integers(4, 9))
                    duration = float(rng.uniform(5.0, 45.0))
                    start = _timestamp(day, float(rng.uniform(0.0, 24.0)))
                    if float(rng.random()) < 0.70:
                        region = _foreign_region(rng, profile.home_region)
                        ip_address = _choice(rng, PRIMARY_IPS[region])
                    else:
                        region = profile.home_region
                        ip_address = _new_ip(
                            rng, region, user_prior_ips[profile.user_id]
                        )
                    device = (
                        registry.new_device(rng, "primary")
                        if float(rng.random()) < 0.85
                        else _known_device(rng, profile, start)
                    )
                    offsets = np.sort(rng.uniform(0.0, duration, size=n_failures))
                    for offset in offsets:
                        ts = start + pd.Timedelta(seconds=round(float(offset) * 60))
                        if ts < END_EXCLUSIVE:
                            sink.add(
                                ts,
                                profile,
                                ip_address,
                                region,
                                device,
                                False,
                                anomaly_type,
                                episode_id,
                            )
                    success_ts = (
                        start
                        + pd.Timedelta(seconds=round(float(offsets[-1]) * 60))
                        + pd.Timedelta(
                            seconds=round(float(rng.uniform(2.0, 15.0)) * 60)
                        )
                    )
                    if success_ts < END_EXCLUSIVE:
                        sink.add(
                            success_ts,
                            profile,
                            ip_address,
                            region,
                            device,
                            True,
                            anomaly_type,
                            episode_id,
                        )
                    user_prior_ips[profile.user_id].add(ip_address)
    _ = by_user


def _finalize(
    sink: _EventSink, registry: DeviceRegistry
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Sort chronologically, assign event IDs, relabel devices.

    Device IDs are relabelled by first-seen chronological order so ID
    magnitude cannot leak normal-vs-anomaly origin (plan.md s.2).
    """
    frame = pd.DataFrame(sink.records)
    frame = frame.sort_values(["timestamp", "gen_seq"], kind="stable").reset_index(
        drop=True
    )
    device_labels: dict[int, str] = {}
    labels: list[str] = []
    for internal in frame["device_internal"].tolist():
        key = int(internal)
        if key not in device_labels:
            device_labels[key] = f"device_{len(device_labels) + 1:04d}"
        labels.append(device_labels[key])
    frame["device_id"] = labels
    frame["device_type"] = [
        registry.info[int(d)][0] for d in frame["device_internal"].tolist()
    ]
    frame["os_family"] = [
        registry.info[int(d)][1] for d in frame["device_internal"].tolist()
    ]
    frame["event_id"] = np.arange(1, len(frame) + 1)
    events = frame[EVENT_COLUMNS].copy()
    labels_frame = frame[LABEL_COLUMNS].copy()
    return events, labels_frame


def generate_s1(
    rng: np.random.Generator,
    profiles: list[Profile],
    registry: DeviceRegistry,
    device_number_offset: int,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """S1 password spraying, test window only (plan.md section 8).

    Stored separately and never merged into the primary log. Device
    numbering continues after the primary log so merged scoring sees
    genuinely new devices.
    """
    sink = _EventSink()
    test_start_day = 112
    episode_number = 0
    for day in range(test_start_day, N_DAYS):
        for _ in range(int(rng.poisson(0.18))):
            episode_number += 1
            episode_id = f"s1_ep_{episode_number:03d}"
            region = _choice(rng, list(REGIONS))
            ip_address = _choice(rng, PRIMARY_IPS[region])
            device = registry.new_device(rng, "primary")
            n_users = int(rng.integers(40, 121))
            chosen = rng.choice(len(profiles), size=n_users, replace=False)
            duration_hours = float(rng.uniform(2.0, 8.0))
            start = _timestamp(day, float(rng.uniform(0.0, 16.0)))
            attempts: list[tuple[pd.Timestamp, Profile]] = []
            for user_index in sorted(int(i) for i in chosen):
                profile = profiles[user_index]
                for _ in range(int(rng.integers(1, 3))):
                    offset = float(rng.uniform(0.0, duration_hours * 60.0))
                    ts = start + pd.Timedelta(seconds=round(offset * 60.0))
                    if ts < END_EXCLUSIVE:
                        attempts.append((ts, profile))
            attempts.sort(key=lambda item: (item[0], item[1].user_id))
            success_used = False
            for ts, profile in attempts:
                success = False
                if not success_used and float(rng.random()) < 0.005:
                    success = True
                    success_used = True
                sink.add(
                    ts,
                    profile,
                    ip_address,
                    region,
                    device,
                    success,
                    "password_spraying",
                    episode_id,
                )
    frame = pd.DataFrame(sink.records)
    if frame.empty:  # pragma: no cover - lambda makes this near-impossible
        return (
            pd.DataFrame(columns=EVENT_COLUMNS),
            pd.DataFrame(columns=LABEL_COLUMNS),
        )
    frame = frame.sort_values(["timestamp", "gen_seq"], kind="stable").reset_index(
        drop=True
    )
    device_labels: dict[int, str] = {}
    labels: list[str] = []
    for internal in frame["device_internal"].tolist():
        key = int(internal)
        if key not in device_labels:
            number = device_number_offset + len(device_labels) + 1
            device_labels[key] = f"device_{number:04d}"
        labels.append(device_labels[key])
    frame["device_id"] = labels
    frame["device_type"] = [
        registry.info[int(d)][0] for d in frame["device_internal"].tolist()
    ]
    frame["os_family"] = [
        registry.info[int(d)][1] for d in frame["device_internal"].tolist()
    ]
    frame["event_id"] = np.arange(1, len(frame) + 1)
    return frame[EVENT_COLUMNS].copy(), frame[LABEL_COLUMNS].copy()


def generate_dataset(
    seed: int = SEED, variant: str = "primary"
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Generate (events, labels, s1_events, s1_labels) deterministically.

    One RNG stream consumed in plan order: profiles -> normal ->
    primary anomalies -> S1 -> relabelling/sorting. ``variant='s2'``
    is the milder parameter-shift set (seed 1042, no S1).
    """
    rng = np.random.default_rng(seed)
    registry = DeviceRegistry()
    profiles = generate_profiles(rng, registry)
    sink = _EventSink()
    multiplier = 1.5 if variant == "s2" else 1.0
    _generate_normal(rng, profiles, registry, sink, multiplier)
    _generate_anomalies(rng, profiles, registry, sink, variant)
    events, labels = _finalize(sink, registry)
    if variant == "s2":
        empty_events = pd.DataFrame(columns=EVENT_COLUMNS)
        empty_labels = pd.DataFrame(columns=LABEL_COLUMNS)
        return events, labels, empty_events, empty_labels
    n_primary_devices = int(events["device_id"].nunique())
    s1_events, s1_labels = generate_s1(rng, profiles, registry, n_primary_devices)
    return events, labels, s1_events, s1_labels


def generator_gate_summary(
    events: pd.DataFrame, labels: pd.DataFrame
) -> dict[str, Any]:
    """Pre-modelling gates (plan.md s.2.1); raises outside the gates."""
    merged = events[["event_id", "timestamp"]].merge(labels, on="event_id")
    merged["split"] = assign_split(merged["timestamp"])
    normal_total = int((merged["is_anomaly"] == 0).sum())
    scored = merged[merged["split"].isin(["train", "validation", "test"])]
    prevalence = float(scored["is_anomaly"].mean())
    test = merged[merged["split"] == "test"]
    type_counts = {
        anomaly_type: int((test["anomaly_type"] == anomaly_type).sum())
        for anomaly_type in ANOMALY_TYPES
    }
    summary: dict[str, Any] = {
        "normal_total": normal_total,
        "scored_prevalence": prevalence,
        "test_type_counts": type_counts,
        "split_counts": {
            split: int((merged["split"] == split).sum())
            for split in ("burn_in", "train", "validation", "test")
        },
        "split_anomalies": {
            split: int(merged.loc[merged["split"] == split, "is_anomaly"].sum())
            for split in ("burn_in", "train", "validation", "test")
        },
    }
    problems: list[str] = []
    if not 78000 <= normal_total <= 86000:
        problems.append(f"normal total {normal_total} outside 78k-86k")
    if not 0.022 <= prevalence <= 0.028:
        problems.append(f"scored prevalence {prevalence:.4f} outside 2.2-2.8%")
    for anomaly_type, count in type_counts.items():
        if count < 40:
            problems.append(f"test {anomaly_type} count {count} < 40")
    if problems:
        raise ValueError("generator gates failed: " + "; ".join(problems))
    return summary


def write_gzip_csv(frame: pd.DataFrame, path: Path) -> Path:
    """Deterministic gzip CSV (mtime=0, second-precision timestamps)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    buffer = io.StringIO()
    frame.to_csv(buffer, index=False, date_format="%Y-%m-%d %H:%M:%S")
    with open(path, "wb") as handle, gzip.GzipFile(
        filename="", mode="wb", fileobj=handle, mtime=0, compresslevel=9
    ) as gz:
        gz.write(buffer.getvalue().encode("utf-8"))
    return path


def _part_number(path: Path) -> int:
    digits = "".join(ch for ch in path.name.split("part")[-1] if ch.isdigit())
    return int(digits) if digits else 0


def write_raw(
    events: pd.DataFrame,
    labels: pd.DataFrame,
    s1_events: pd.DataFrame,
    s1_labels: pd.DataFrame,
    raw_dir: Path = RAW,
) -> list[Path]:
    """Write raw log/labels as 15,000-row gzip parts plus S1 files."""
    raw_dir.mkdir(parents=True, exist_ok=True)
    for pattern in ("login_events_part*.csv.gz", "login_labels_part*.csv.gz"):
        for old in raw_dir.glob(pattern):
            old.unlink()
    paths: list[Path] = []
    for start in range(0, len(events), ROWS_PER_PART):
        part = start // ROWS_PER_PART + 1
        paths.append(
            write_gzip_csv(
                events.iloc[start : start + ROWS_PER_PART],
                raw_dir / f"login_events_part{part}.csv.gz",
            )
        )
        paths.append(
            write_gzip_csv(
                labels.iloc[start : start + ROWS_PER_PART],
                raw_dir / f"login_labels_part{part}.csv.gz",
            )
        )
    paths.append(write_gzip_csv(s1_events, raw_dir / "s1_events.csv.gz"))
    paths.append(write_gzip_csv(s1_labels, raw_dir / "s1_labels.csv.gz"))
    return paths


def _read_parts(raw_dir: Path, pattern: str) -> pd.DataFrame:
    parts = sorted(raw_dir.glob(pattern), key=_part_number)
    if not parts:
        raise FileNotFoundError(f"no raw parts matching {pattern} in {raw_dir}")
    return pd.concat([pd.read_csv(part) for part in parts], ignore_index=True)


def _normalise_loaded(
    events: pd.DataFrame, labels: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame]:
    events = events.copy()
    labels = labels.copy()
    events["timestamp"] = pd.to_datetime(events["timestamp"])
    for column in ("episode_id", "hard_negative"):
        labels[column] = labels[column].astype(object).fillna("")
    return events[EVENT_COLUMNS], labels[LABEL_COLUMNS]


def load_raw(
    raw_dir: Path = RAW,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Read committed raw parts + S1 files back into frames."""
    events, labels = _normalise_loaded(
        _read_parts(raw_dir, "login_events_part*.csv.gz"),
        _read_parts(raw_dir, "login_labels_part*.csv.gz"),
    )
    s1_events, s1_labels = _normalise_loaded(
        pd.read_csv(raw_dir / "s1_events.csv.gz"),
        pd.read_csv(raw_dir / "s1_labels.csv.gz"),
    )
    return events, labels, s1_events, s1_labels


def data_source_dict(
    events: pd.DataFrame,
    labels: pd.DataFrame,
    s1_events: pd.DataFrame,
    raw_paths: list[Path],
) -> dict[str, Any]:
    """Provenance record: synthetic, seed, parameters, counts, splits."""
    merged = events[["event_id", "timestamp"]].merge(labels, on="event_id")
    merged["split"] = assign_split(merged["timestamp"])
    counts: dict[str, Any] = {}
    for split in ("burn_in", "train", "validation", "test"):
        part = merged[merged["split"] == split]
        counts[split] = {
            "n": len(part),
            "normal": int((part["is_anomaly"] == 0).sum()),
            "anomalies": int(part["is_anomaly"].sum()),
            "by_type": {
                anomaly_type: int((part["anomaly_type"] == anomaly_type).sum())
                for anomaly_type in ANOMALY_TYPES
            },
        }
    return {
        "synthetic": True,
        "seed": SEED,
        "generator_version": GENERATOR_VERSION,
        "generator": "src/data_pipeline.py (NumPy PCG64 Generator, seed 42)",
        "network_fetch": False,
        "test_net_statement": (
            "All IP addresses are from RFC 5737 documentation blocks "
            "192.0.2.0/24 (TEST-NET-1), 198.51.100.0/24 (TEST-NET-2) and "
            "203.0.113.0/24 (TEST-NET-3); no .0/.255 address is emitted. "
            "Users are user_001..user_400, regions region_a..region_h "
            "are fictional, timestamps are simulated naive UTC."
        ),
        "split_dates": SPLIT_DATES,
        "row_counts": counts,
        "s1_password_spraying_events": len(s1_events),
        "parameters": {
            "users": 400,
            "archetypes": {
                "office": 220,
                "shift": 80,
                "night_owl": 40,
                "traveller": 60,
            },
            "home_regions": {
                "region_a": 88,
                "region_b": 72,
                "region_c": 64,
                "region_d": 56,
                "region_e": 48,
                "region_f": 32,
                "region_g": 24,
                "region_h": 16,
            },
            "known_devices": {"one_device_users": 260, "two_device_users": 140},
            "daily_rate_weekday_weekend": {
                "office": [1.85, 0.35],
                "shift": [1.70, 1.10],
                "night_owl": [1.60, 0.90],
                "traveller": [1.70, 0.80],
            },
            "typo_failure_p": "Uniform(0.01, 0.06) per user, retry 70%, max 2",
            "hard_negatives": {
                "legit_travel_start_p_per_user_day": {
                    "traveller": 0.012,
                    "others": 0.0015,
                },
                "device_replacement_p_per_user": 0.25,
                "vpn_home_egress_p": 0.008,
                "vpn_neighbour_egress_p": 0.002,
                "dhcp_change_p": 0.003,
                "office_late_night_p": 0.02,
            },
            "anomaly_episodes_per_day": {
                "brute_force_burst": 0.35,
                "impossible_travel": 3.0,
                "unusual_hour": 3.0,
                "new_device_new_ip": 2.2,
                "success_after_failures": 0.32,
                "s1_password_spraying_test_only": 0.18,
            },
            "s2_seed": 1042,
            "s3_holdout_seed": 1045,
            "s3_holdout_users": 80,
        },
        "raw_files": [
            {
                "path": f"data/raw/{path.name}",
                "bytes": int(path.stat().st_size),
                "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            }
            for path in sorted(raw_paths, key=lambda p: p.name)
        ],
    }


def _round(frame: pd.DataFrame, digits: int = 6) -> pd.DataFrame:
    out = frame.copy()
    float_cols = out.select_dtypes(include=["float"]).columns
    out[float_cols] = out[float_cols].round(digits)
    return out


def _write(frame: pd.DataFrame, name: str, out_dir: Path) -> None:
    _round(frame).to_csv(out_dir / name, index=False)


def _write_gz(frame: pd.DataFrame, name: str, out_dir: Path) -> None:
    write_gzip_csv(_round(frame), out_dir / name)


def _calibrated_scores(
    name: str,
    pipeline: Any,
    calibrator: PlattCalibrator | None,
    frame: pd.DataFrame,
) -> np.ndarray:
    raw = raw_scores(pipeline, name, frame)
    if calibrator is not None:
        return calibrator.predict(raw)
    return raw


def build_processed(
    events: pd.DataFrame,
    labels: pd.DataFrame,
    s1_events: pd.DataFrame,
    s1_labels: pd.DataFrame,
    out_dir: Path = PROCESSED,
) -> dict[str, Any]:
    """Build every processed CSV; winner/threshold from validation only."""
    gates = generator_gate_summary(events, labels)
    out_dir.mkdir(parents=True, exist_ok=True)
    features = build_features(events)
    data = events.merge(labels, on="event_id").merge(
        features.drop(columns=list(CATEGORICAL_FEATURES)), on="event_id"
    )
    data["split"] = assign_split(data["timestamp"])
    data["reason_codes"] = reason_codes(data)
    train = data[data["split"] == "train"]
    validation = data[data["split"] == "validation"]
    test = data[data["split"] == "test"]
    val_a = validation[validation["timestamp"] < "2025-12-08"]
    val_b = validation[validation["timestamp"] >= "2025-12-08"]
    numeric = [c for c in NUMERIC_FEATURES if train[c].nunique(dropna=False) > 1]
    categorical = [
        c for c in CATEGORICAL_FEATURES if train[c].nunique(dropna=False) > 1
    ]
    columns = numeric + categorical
    train_y = train["is_anomaly"].to_numpy(dtype=int)
    val_y = validation["is_anomaly"].to_numpy(dtype=int)
    val_a_y = val_a["is_anomaly"].to_numpy(dtype=int)
    val_b_y = val_b["is_anomaly"].to_numpy(dtype=int)
    test_y = test["is_anomaly"].to_numpy(dtype=int)
    prevalence = float(train_y.mean())

    # Fit each ML family (small grids by full-validation PR-AUC).
    families: dict[str, dict[str, Any]] = {}
    grid_results: list[dict[str, Any]] = []
    grids: dict[str, tuple[dict[str, Any], ...]] = {
        "isolation_forest": ({},),
        "logistic": LOGISTIC_GRID,
        "histgb": HISTGB_GRID,
    }
    for name in ML_MODELS:
        best: dict[str, Any] | None = None
        for params in grids[name]:
            pipeline = make_model(
                name,
                numeric,
                categorical,
                params,
                n_normal_train=int((train_y == 0).sum()),
            )
            fit_frame = train[train_y == 0] if name == "isolation_forest" else train
            fit_y = train_y[train_y == 0] if name == "isolation_forest" else train_y
            pipeline.fit(fit_frame[columns], fit_y)
            val_raw = raw_scores(pipeline, name, validation[columns])
            val_pr = pr_auc(val_y, val_raw)
            grid_results.append(
                {
                    "model": name,
                    "params": json.dumps(params, sort_keys=True),
                    "validation_pr_auc": val_pr,
                }
            )
            if best is None or val_pr > float(best["validation_pr_auc"]):
                best = {
                    "model": name,
                    "params": params,
                    "pipeline": pipeline,
                    "validation_pr_auc": val_pr,
                    "val_raw": val_raw,
                }
        assert best is not None
        # Platt calibration on val-A only (probabilistic models).
        calibrator: PlattCalibrator | None = None
        if name in PROBABILISTIC_MODELS:
            val_a_raw = raw_scores(best["pipeline"], name, val_a[columns])
            calibrator = PlattCalibrator().fit(val_a_raw, val_a_y)
            best["val_scores"] = calibrator.predict(best["val_raw"])
            best["brier"] = brier(val_y, best["val_scores"])
        else:
            best["val_scores"] = best["val_raw"]
            best["brier"] = float("inf")
        best["calibrator"] = calibrator
        val_b_scores = _calibrated_scores(
            name, best["pipeline"], calibrator, val_b[columns]
        )
        best["threshold"] = choose_threshold(val_b_y, val_b_scores, 0.01)
        families[name] = best

    winner = select_winner(
        [
            {
                "model": name,
                "pr_auc": families[name]["validation_pr_auc"],
                "brier": families[name]["brier"],
            }
            for name in ML_MODELS
        ]
    )
    winner_name = str(winner["model"])
    if float(winner["pr_auc"]) >= 0.98:
        raise RuntimeError(
            "trivial-separability guard: winner validation PR-AUC "
            f"{float(winner['pr_auc']):.6f} >= 0.98; stop before test "
            "scoring and report to the orchestrator (plan.md section 8)"
        )
    winner_family = families[winner_name]
    threshold = float(winner_family["threshold"])

    # Test scored once, threshold frozen. Rules + prevalence alongside.
    rule_val_score, _ = rule_scores(validation)
    rule_test_score, _ = rule_scores(test)
    scores: dict[str, dict[str, np.ndarray]] = {
        "prevalence": {
            "validation": np.full(len(validation), prevalence),
            "test": np.full(len(test), prevalence),
        },
        "rules": {"validation": rule_val_score, "test": rule_test_score},
    }
    thresholds: dict[str, float] = {"prevalence": float("nan"), "rules": 1.0}
    for name in ML_MODELS:
        family = families[name]
        scores[name] = {
            "validation": family["val_scores"],
            "test": _calibrated_scores(
                name, family["pipeline"], family["calibrator"], test[columns]
            ),
        }
        thresholds[name] = float(family["threshold"])

    metric_rows: list[dict[str, Any]] = []
    for name in ("prevalence", "rules", *ML_MODELS):
        for split_name, part, y in (
            ("validation", validation, val_y),
            ("test", test, test_y),
        ):
            part_scores = scores[name][split_name]
            if name == "prevalence":
                conf = {
                    "tp": 0,
                    "fp": 0,
                    "tn": int((y == 0).sum()),
                    "fn": int((y == 1).sum()),
                }
            else:
                conf = confusion_at(y, part_scores, thresholds[name])
            probabilistic = name in PROBABILISTIC_MODELS or name == "prevalence"
            calib = calibration_table(y, part_scores) if probabilistic else None
            metric_rows.append(
                {
                    "model": name,
                    "split": split_name,
                    "is_winner": int(name == winner_name),
                    "params": (
                        json.dumps(families[name]["params"], sort_keys=True)
                        if name in families
                        else ""
                    ),
                    "n": len(part),
                    "prevalence": float(y.mean()),
                    "threshold": thresholds[name],
                    "pr_auc": pr_auc(y, part_scores),
                    "roc_auc": roc_auc(y, part_scores),
                    "brier": brier(y, part_scores) if probabilistic else np.nan,
                    "ece": (
                        expected_calibration_error(calib)
                        if calib is not None
                        else np.nan
                    ),
                    **conf,
                    **rates(conf),
                }
            )
    metrics = pd.DataFrame(metric_rows)
    winner_val_scores = scores[winner_name]["validation"]
    winner_test_scores = scores[winner_name]["test"]
    winner_test_alert = winner_test_scores >= threshold
    winner_val_alert = winner_val_scores >= threshold
    test_conf = confusion_at(test_y, winner_test_scores, threshold)
    test_rates = rates(test_conf)

    # Split summary with hard-negative shares.
    split_rows: list[dict[str, Any]] = []
    for split_name in ("burn_in", "train", "validation", "test"):
        part = data[data["split"] == split_name]
        normal = part[part["is_anomaly"] == 0]
        row: dict[str, Any] = {
            "split": split_name,
            "start": SPLIT_DATES[split_name][0],
            "end": SPLIT_DATES[split_name][1],
            "n": len(part),
            "normal": len(normal),
            "anomalies": int(part["is_anomaly"].sum()),
            "prevalence": float(part["is_anomaly"].mean()),
        }
        for anomaly_type in ANOMALY_TYPES:
            row[anomaly_type] = int((part["anomaly_type"] == anomaly_type).sum())
        for tag in HARD_NEGATIVE_TAGS:
            count = int((normal["hard_negative"] == tag).sum())
            row[f"hardneg_{tag}_n"] = count
            row[f"hardneg_{tag}_share_normal"] = (
                count / len(normal) if len(normal) else 0.0
            )
        split_rows.append(row)
    split_summary = pd.DataFrame(split_rows)

    # Feature summary (train medians by class).
    feature_rows: list[dict[str, Any]] = []
    for column in numeric:
        feature_rows.append(
            {
                "feature": column,
                "kind": "numeric",
                "train_median_normal": float(train.loc[train_y == 0, column].median()),
                "train_median_anomaly": float(train.loc[train_y == 1, column].median()),
                "train_nunique": int(train[column].nunique(dropna=False)),
                "used": 1,
            }
        )
    for column in NUMERIC_FEATURES:
        if column not in numeric:
            feature_rows.append(
                {
                    "feature": column,
                    "kind": "numeric",
                    "train_median_normal": float(
                        train.loc[train_y == 0, column].median()
                    ),
                    "train_median_anomaly": float(
                        train.loc[train_y == 1, column].median()
                    ),
                    "train_nunique": int(train[column].nunique(dropna=False)),
                    "used": 0,
                }
            )
    for column in categorical:
        feature_rows.append(
            {
                "feature": column,
                "kind": "categorical",
                "train_median_normal": np.nan,
                "train_median_anomaly": np.nan,
                "train_nunique": int(train[column].nunique(dropna=False)),
                "used": 1,
            }
        )
    feature_summary = pd.DataFrame(feature_rows)

    # Threshold sweep: winner FPR budgets (val-B thresholds, test
    # outcomes) plus rule_score operating points for context.
    sweep_rows: list[dict[str, Any]] = []
    winner_val_b = _calibrated_scores(
        winner_name,
        winner_family["pipeline"],
        winner_family["calibrator"],
        val_b[columns],
    )
    for budget in (0.001, 0.005, 0.01, 0.02):
        budget_threshold = choose_threshold(val_b_y, winner_val_b, budget)
        val_b_conf = confusion_at(val_b_y, winner_val_b, budget_threshold)
        test_budget_conf = confusion_at(test_y, winner_test_scores, budget_threshold)
        sweep_rows.append(
            {
                "model": winner_name,
                "operating_point": f"fpr_budget_{budget}",
                "fpr_budget": budget,
                "threshold": budget_threshold,
                "val_b_fpr": rates(val_b_conf)["fpr"],
                "val_b_recall": rates(val_b_conf)["recall"],
                "val_b_precision": rates(val_b_conf)["precision"],
                "test_precision": rates(test_budget_conf)["precision"],
                "test_recall": rates(test_budget_conf)["recall"],
                "test_fpr": rates(test_budget_conf)["fpr"],
                "test_alerts_per_10000": rates(test_budget_conf)["alerts_per_10000"],
                **{f"test_{k}": v for k, v in test_budget_conf.items()},
            }
        )
    rule_val_b_score, _ = rule_scores(val_b)
    for rule_threshold in (1.0, 2.0, 3.0):
        val_b_conf = confusion_at(val_b_y, rule_val_b_score, rule_threshold)
        test_rule_conf = confusion_at(test_y, rule_test_score, rule_threshold)
        sweep_rows.append(
            {
                "model": "rules",
                "operating_point": f"rule_score>={int(rule_threshold)}",
                "fpr_budget": np.nan,
                "threshold": rule_threshold,
                "val_b_fpr": rates(val_b_conf)["fpr"],
                "val_b_recall": rates(val_b_conf)["recall"],
                "val_b_precision": rates(val_b_conf)["precision"],
                "test_precision": rates(test_rule_conf)["precision"],
                "test_recall": rates(test_rule_conf)["recall"],
                "test_fpr": rates(test_rule_conf)["fpr"],
                "test_alerts_per_10000": rates(test_rule_conf)["alerts_per_10000"],
                **{f"test_{k}": v for k, v in test_rule_conf.items()},
            }
        )
    threshold_sweep = pd.DataFrame(sweep_rows)

    # Calibration bins (winner, or logistic if IsolationForest won).
    calibration_model = (
        winner_name if winner_name in PROBABILISTIC_MODELS else "logistic"
    )
    calibration = calibration_table(test_y, scores[calibration_model]["test"])
    calibration.insert(0, "model", calibration_model)

    # Per-type recall, archetype slices, episode detection (test).
    type_rows: list[dict[str, Any]] = []
    for anomaly_type in (*ANOMALY_TYPES, "all_anomalies"):
        if anomaly_type == "all_anomalies":
            mask = test_y == 1
        else:
            mask = (test["anomaly_type"] == anomaly_type).to_numpy()
        n_type = int(mask.sum())
        flagged = int(winner_test_alert[mask].sum())
        low, high = wilson_interval(flagged, n_type)
        type_rows.append(
            {
                "anomaly_type": anomaly_type,
                "n_test": n_type,
                "flagged": flagged,
                "recall": flagged / n_type if n_type else 0.0,
                "wilson_low": low,
                "wilson_high": high,
            }
        )
    type_metrics = pd.DataFrame(type_rows)

    slice_rows: list[dict[str, Any]] = []
    for archetype in ARCHETYPES:
        mask = (test["archetype"] == archetype).to_numpy()
        normal_mask = mask & (test_y == 0)
        anomaly_mask = mask & (test_y == 1)
        fp = int(winner_test_alert[normal_mask].sum())
        tp = int(winner_test_alert[anomaly_mask].sum())
        low, high = wilson_interval(fp, int(normal_mask.sum()))
        slice_rows.append(
            {
                "archetype": archetype,
                "n_normal": int(normal_mask.sum()),
                "fp": fp,
                "fpr": fp / normal_mask.sum() if normal_mask.sum() else 0.0,
                "wilson_low": low,
                "wilson_high": high,
                "n_anomaly": int(anomaly_mask.sum()),
                "tp": tp,
                "recall": tp / anomaly_mask.sum() if anomaly_mask.sum() else 0.0,
            }
        )
    slice_metrics = pd.DataFrame(slice_rows)

    episode_rows: list[dict[str, Any]] = []
    test_alert_frame = test.assign(alert=winner_test_alert.astype(int))
    for anomaly_type in (*ANOMALY_TYPES, "all_anomalies"):
        part = test_alert_frame[test_alert_frame["is_anomaly"] == 1]
        if anomaly_type != "all_anomalies":
            part = part[part["anomaly_type"] == anomaly_type]
        detected = 0
        events_to_first: list[int] = []
        minutes_to_first: list[float] = []
        episode_ids = sorted(part["episode_id"].unique())
        for episode_id in episode_ids:
            episode = part[part["episode_id"] == episode_id].sort_values(
                ["timestamp", "event_id"]
            )
            alert_positions = np.flatnonzero(episode["alert"].to_numpy() == 1)
            if len(alert_positions):
                detected += 1
                first = int(alert_positions[0])
                events_to_first.append(first + 1)
                delta = episode["timestamp"].iloc[first] - episode["timestamp"].iloc[0]
                minutes_to_first.append(float(delta.total_seconds()) / 60.0)
        low, high = wilson_interval(detected, len(episode_ids))
        episode_rows.append(
            {
                "anomaly_type": anomaly_type,
                "episodes": len(episode_ids),
                "detected": detected,
                "detection_rate": detected / len(episode_ids) if episode_ids else 0.0,
                "wilson_low": low,
                "wilson_high": high,
                "median_events_to_first_alert": (
                    float(np.median(events_to_first)) if events_to_first else np.nan
                ),
                "median_minutes_to_first_alert": (
                    float(np.median(minutes_to_first)) if minutes_to_first else np.nan
                ),
            }
        )
    episode_metrics = pd.DataFrame(episode_rows)

    # Prevalence scenarios from measured test sensitivity/FPR.
    prevalence_scenarios = pd.DataFrame(
        [
            scenario_metrics(test_rates["recall"], test_rates["fpr"], p)
            for p in (0.025, 0.005, 0.001, 0.0001)
        ]
    )

    # Permutation importance (winner, full validation, PR-AUC, 5 repeats).
    def _pr_scorer(estimator: Any, x_frame: pd.DataFrame, y_true: np.ndarray) -> float:
        return pr_auc(
            np.asarray(y_true),
            _calibrated_scores(
                winner_name, estimator, winner_family["calibrator"], x_frame
            ),
        )

    permutation = permutation_importance(
        winner_family["pipeline"],
        validation[columns],
        val_y,
        scoring=_pr_scorer,
        n_repeats=5,
        random_state=SEED,
        n_jobs=-1,
    )
    permutation_importance_frame = pd.DataFrame(
        {
            "feature": columns,
            "importance_mean": permutation.importances_mean,
            "importance_std": permutation.importances_std,
        }
    ).sort_values("importance_mean", ascending=False, kind="stable")

    # Logistic coefficients (published regardless of winner).
    logistic_pipeline = families["logistic"]["pipeline"]
    coef_names = list(logistic_pipeline.named_steps["prep"].get_feature_names_out())
    coef_values = logistic_pipeline.named_steps["clf"].coef_[0]
    logistic_coefficients = pd.DataFrame(
        {
            "feature": coef_names,
            "coefficient": coef_values,
            "abs_coefficient": np.abs(coef_values),
        }
    ).sort_values("abs_coefficient", ascending=False, kind="stable")

    # Reason-code coverage/distribution on test alerts.
    test_codes = test["reason_codes"].tolist()
    tp_alerts = int((winner_test_alert & (test_y == 1)).sum())
    fp_alerts = int((winner_test_alert & (test_y == 0)).sum())
    reason_rows: list[dict[str, Any]] = []
    for code in (*REASON_CODES, "ANY", "NONE"):

        def _has(codes: str, wanted: str = code) -> bool:
            if wanted == "ANY":
                return bool(codes)
            if wanted == "NONE":
                return not codes
            return wanted in codes.split(";")

        tp_with = sum(
            1
            for i, codes in enumerate(test_codes)
            if winner_test_alert[i] and test_y[i] == 1 and _has(codes)
        )
        fp_with = sum(
            1
            for i, codes in enumerate(test_codes)
            if winner_test_alert[i] and test_y[i] == 0 and _has(codes)
        )
        reason_rows.append(
            {
                "reason_code": code,
                "tp_alerts_with_code": tp_with,
                "fp_alerts_with_code": fp_with,
                "share_tp_alerts": tp_with / tp_alerts if tp_alerts else 0.0,
                "share_fp_alerts": fp_with / fp_alerts if fp_alerts else 0.0,
            }
        )
    reason_code_summary = pd.DataFrame(reason_rows)

    # Predictions (validation + test, gzipped, key causal features).
    def _predictions(
        part: pd.DataFrame, y: np.ndarray, alert: np.ndarray, split_name: str
    ) -> pd.DataFrame:
        frame = pd.DataFrame(
            {
                "event_id": part["event_id"].to_numpy(),
                "timestamp": part["timestamp"].to_numpy(),
                "user_id": part["user_id"].to_numpy(),
                "archetype": part["archetype"].to_numpy(),
                "is_anomaly": y,
                "anomaly_type": part["anomaly_type"].to_numpy(),
                "episode_id": part["episode_id"].to_numpy(),
                "score_rules": scores["rules"][split_name],
                "score_isolation_forest": scores["isolation_forest"][split_name],
                "score_logistic": scores["logistic"][split_name],
                "score_histgb": scores["histgb"][split_name],
                "score_winner": scores[winner_name][split_name],
                "winner_alert": alert.astype(int),
                "reason_codes": part["reason_codes"].to_numpy(),
            }
        )
        for column in KEY_FEATURES:
            frame[column] = part[column].to_numpy()
        return frame

    validation_predictions = _predictions(
        validation, val_y, winner_val_alert, "validation"
    )
    test_predictions = _predictions(test, test_y, winner_test_alert, "test")

    # Error cases: up to 50 FP + 50 FN sampled seed 42, full features.
    rng_errors = np.random.default_rng(SEED)
    error_parts: list[pd.DataFrame] = []
    for error_name, mask in (
        ("false_positive", winner_test_alert & (test_y == 0)),
        ("false_negative", ~winner_test_alert & (test_y == 1)),
    ):
        indices = np.flatnonzero(mask)
        if len(indices) > 50:
            indices = np.sort(rng_errors.choice(indices, size=50, replace=False))
        part = test.iloc[indices].copy()
        part["error"] = error_name
        part["score"] = winner_test_scores[indices]
        error_parts.append(part)
    errors = pd.concat(error_parts, ignore_index=True) if error_parts else test.iloc[:0]
    error_columns = [
        "event_id",
        "timestamp",
        "user_id",
        "archetype",
        "anomaly_type",
        "episode_id",
        "error",
        "score",
        "reason_codes",
        *NUMERIC_FEATURES,
        *CATEGORICAL_FEATURES,
    ]
    error_cases = errors[error_columns].sort_values(
        ["error", "event_id"], kind="stable"
    )

    # Sensitivities S1/S2/S3 (reported even if unflattering; none select).
    sensitivity_rows: list[dict[str, Any]] = []

    s1_merged_events = pd.concat(
        [events, s1_events.assign(event_id=s1_events["event_id"] + 1_000_000)],
        ignore_index=True,
    )
    s1_features = build_features(s1_merged_events)
    s1_rows = s1_features[s1_features["event_id"] > 1_000_000].copy()
    s1_rows["event_id"] = s1_rows["event_id"] - 1_000_000
    s1_scored = s1_rows.merge(s1_labels, on="event_id")
    s1_y = s1_scored["is_anomaly"].to_numpy(dtype=int)
    s1_scores = _calibrated_scores(
        winner_name,
        winner_family["pipeline"],
        winner_family["calibrator"],
        s1_scored[columns],
    )
    s1_conf = confusion_at(s1_y, s1_scores, threshold)
    s1_alert = s1_scores >= threshold
    s1_episodes = sorted(s1_scored["episode_id"].unique())
    s1_detected = sum(
        1
        for episode_id in s1_episodes
        if s1_alert[(s1_scored["episode_id"] == episode_id).to_numpy()].any()
    )
    sensitivity_rows.append(
        {
            "sensitivity": "S1_password_spraying_held_out_type",
            "n": len(s1_scored),
            "prevalence": float(s1_y.mean()),
            "threshold": threshold,
            "pr_auc": np.nan,
            "roc_auc": np.nan,
            **s1_conf,
            **rates(s1_conf),
            "fpr": np.nan,
            "episodes": len(s1_episodes),
            "episodes_detected": int(s1_detected),
        }
    )

    s2_events, s2_labels, _, _ = generate_dataset(seed=1042, variant="s2")
    s2_features = build_features(s2_events)
    s2_data = s2_events.merge(s2_labels, on="event_id").merge(
        s2_features.drop(columns=list(CATEGORICAL_FEATURES)), on="event_id"
    )
    s2_data["split"] = assign_split(s2_data["timestamp"])
    s2_test = s2_data[s2_data["split"] == "test"]
    s2_y = s2_test["is_anomaly"].to_numpy(dtype=int)
    s2_scores = _calibrated_scores(
        winner_name,
        winner_family["pipeline"],
        winner_family["calibrator"],
        s2_test[columns],
    )
    s2_conf = confusion_at(s2_y, s2_scores, threshold)
    sensitivity_rows.append(
        {
            "sensitivity": "S2_parameter_shift_seed1042",
            "n": len(s2_test),
            "prevalence": float(s2_y.mean()),
            "threshold": threshold,
            "pr_auc": pr_auc(s2_y, s2_scores),
            "roc_auc": roc_auc(s2_y, s2_scores),
            **s2_conf,
            **rates(s2_conf),
            "episodes": np.nan,
            "episodes_detected": np.nan,
        }
    )

    holdout_rng = np.random.default_rng(1045)
    all_users = sorted(data["user_id"].unique())
    holdout_users = set(holdout_rng.choice(all_users, size=80, replace=False).tolist())
    s3_train = train[~train["user_id"].isin(holdout_users)]
    s3_train_y = s3_train["is_anomaly"].to_numpy(dtype=int)
    s3_pipeline = make_model(
        winner_name,
        numeric,
        categorical,
        winner_family["params"],
        n_normal_train=int((s3_train_y == 0).sum()),
    )
    if winner_name == "isolation_forest":
        s3_pipeline.fit(s3_train[s3_train_y == 0][columns], s3_train_y[s3_train_y == 0])
    else:
        s3_pipeline.fit(s3_train[columns], s3_train_y)
    s3_calibrator: PlattCalibrator | None = None
    if winner_name in PROBABILISTIC_MODELS:
        s3_val_a = val_a[~val_a["user_id"].isin(holdout_users)]
        s3_calibrator = PlattCalibrator().fit(
            raw_scores(s3_pipeline, winner_name, s3_val_a[columns]),
            s3_val_a["is_anomaly"].to_numpy(dtype=int),
        )
    s3_val_b = val_b[~val_b["user_id"].isin(holdout_users)]
    s3_threshold = choose_threshold(
        s3_val_b["is_anomaly"].to_numpy(dtype=int),
        _calibrated_scores(winner_name, s3_pipeline, s3_calibrator, s3_val_b[columns]),
        0.01,
    )
    s3_test = test[test["user_id"].isin(holdout_users)]
    s3_y = s3_test["is_anomaly"].to_numpy(dtype=int)
    s3_scores = _calibrated_scores(
        winner_name, s3_pipeline, s3_calibrator, s3_test[columns]
    )
    s3_conf = confusion_at(s3_y, s3_scores, s3_threshold)
    sensitivity_rows.append(
        {
            "sensitivity": "S3_grouped_by_user_holdout80",
            "n": len(s3_test),
            "prevalence": float(s3_y.mean()),
            "threshold": s3_threshold,
            "pr_auc": pr_auc(s3_y, s3_scores),
            "roc_auc": roc_auc(s3_y, s3_scores),
            **s3_conf,
            **rates(s3_conf),
            "episodes": np.nan,
            "episodes_detected": np.nan,
        }
    )
    sensitivity_metrics = pd.DataFrame(sensitivity_rows)

    _write(split_summary, "split_summary.csv", out_dir)
    _write(metrics, "model_metrics.csv", out_dir)
    _write(threshold_sweep, "threshold_sweep.csv", out_dir)
    _write(calibration, "calibration_bins.csv", out_dir)
    _write(type_metrics, "type_metrics.csv", out_dir)
    _write(slice_metrics, "slice_metrics.csv", out_dir)
    _write(episode_metrics, "episode_metrics.csv", out_dir)
    _write(sensitivity_metrics, "sensitivity_metrics.csv", out_dir)
    _write(prevalence_scenarios, "prevalence_scenarios.csv", out_dir)
    _write(permutation_importance_frame, "permutation_importance.csv", out_dir)
    _write(logistic_coefficients, "logistic_coefficients.csv", out_dir)
    _write(feature_summary, "feature_summary.csv", out_dir)
    _write(reason_code_summary, "reason_code_summary.csv", out_dir)
    _write_gz(validation_predictions, "validation_predictions.csv.gz", out_dir)
    _write_gz(test_predictions, "test_predictions.csv.gz", out_dir)
    _write(error_cases, "error_cases.csv", out_dir)

    return {
        "gates": gates,
        "winner": winner_name,
        "winner_params": winner_family["params"],
        "threshold": threshold,
        "validation_pr_auc": float(winner_family["validation_pr_auc"]),
        "grid_results": grid_results,
        "test_confusion": test_conf,
        "test_rates": test_rates,
        "numeric_features_used": len(numeric),
        "sensitivity": sensitivity_rows,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--offline",
        action="store_true",
        help="rebuild processed CSVs from committed raw files only",
    )
    args = parser.parse_args(argv)
    if args.offline:
        events, labels, s1_events, s1_labels = load_raw()
    else:
        events, labels, s1_events, s1_labels = generate_dataset()
        raw_paths = write_raw(events, labels, s1_events, s1_labels)
        source = data_source_dict(events, labels, s1_events, raw_paths)
        (ROOT / "data" / "data_source.json").write_text(
            json.dumps(source, indent=2, sort_keys=True) + "\n"
        )
    summary = build_processed(events, labels, s1_events, s1_labels)
    print(json.dumps(summary, indent=2, sort_keys=True, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
