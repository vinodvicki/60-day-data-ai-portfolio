"""Engineered quantities, rule boundaries and the leakage guard."""

from __future__ import annotations

import math

import pandas as pd
import pytest
from conftest import make_row

from src import features


def one(**overrides: object) -> pd.DataFrame:
    return pd.DataFrame([make_row(**overrides)])


def test_engineered_quantities_known_row() -> None:
    eng = features.add_engineered(one())
    assert eng.loc[0, "temp_diff_K"] == pytest.approx(10.0)
    assert eng.loc[0, "power_W"] == pytest.approx(40.0 * 1500 * 2 * math.pi / 60)
    assert eng.loc[0, "overstrain_ratio"] == pytest.approx(100 * 40 / 11000)


def test_overstrain_thresholds_per_type() -> None:
    assert features.overstrain_threshold("L") == 11000
    assert features.overstrain_threshold("M") == 12000
    assert features.overstrain_threshold("H") == 13000
    with pytest.raises(ValueError):
        features.overstrain_threshold("X")
    for product_type, threshold in (("L", 11000), ("M", 12000), ("H", 13000)):
        eng = features.add_engineered(
            one(Type=product_type, **{"Tool wear [min]": 200, "Torque [Nm]": 55.0})
        )
        assert eng.loc[0, "overstrain_ratio"] == pytest.approx(11000 / threshold)


def test_hdf_boundaries() -> None:
    base = {"Air temperature [K]": 300.0, "Rotational speed [rpm]": 1379}
    at = one(**base, **{"Process temperature [K]": 308.6})
    assert features.rule_flags(at).loc[0, "hdf_rule"] == 0  # diff = 8.6 not HDF
    below = one(**base, **{"Process temperature [K]": 308.599})
    assert features.rule_flags(below).loc[0, "hdf_rule"] == 1
    fast = one(
        **{
            "Air temperature [K]": 300.0,
            "Process temperature [K]": 305.0,
            "Rotational speed [rpm]": 1380,
        }
    )
    assert features.rule_flags(fast).loc[0, "hdf_rule"] == 0  # speed = 1380 not HDF


def test_pwf_boundaries() -> None:
    def frame_for_power(power: float) -> pd.DataFrame:
        torque = power / (1000 * 2 * math.pi / 60)
        return one(**{"Rotational speed [rpm]": 1000, "Torque [Nm]": torque})

    assert features.rule_flags(frame_for_power(3500)).loc[0, "pwf_rule"] == 0
    assert features.rule_flags(frame_for_power(3499)).loc[0, "pwf_rule"] == 1
    assert features.rule_flags(frame_for_power(9000)).loc[0, "pwf_rule"] == 0
    assert features.rule_flags(frame_for_power(9001)).loc[0, "pwf_rule"] == 1


def test_osf_and_twf_boundaries() -> None:
    exact = one(**{"Tool wear [min]": 200, "Torque [Nm]": 55.0})  # 11000 = L limit
    flags = features.rule_flags(exact)
    assert flags.loc[0, "osf_rule"] == 0
    assert flags.loc[0, "twf_window"] == 1  # wear 200 inclusive
    above = one(**{"Tool wear [min]": 201, "Torque [Nm]": 55.0})
    assert features.rule_flags(above).loc[0, "osf_rule"] == 1
    below_window = one(**{"Tool wear [min]": 199})
    assert features.rule_flags(below_window).loc[0, "twf_window"] == 0
    for product_type, wear in (("M", 240), ("H", 260)):
        at_limit = one(
            Type=product_type, **{"Tool wear [min]": wear, "Torque [Nm]": 50.0}
        )
        assert features.rule_flags(at_limit).loc[0, "osf_rule"] == 0


def test_feature_frames_and_leakage_guard() -> None:
    frame = pd.DataFrame([make_row()])
    raw = features.build_feature_frame(frame, engineered=False)
    assert list(raw.columns) == features.RAW_FEATURE_COLUMNS
    eng = features.build_feature_frame(frame, engineered=True)
    assert list(eng.columns) == features.ENGINEERED_FEATURE_COLUMNS
    for forbidden in ("UDI", "Product ID", "Machine failure", "TWF", "RNF"):
        with pytest.raises(ValueError):
            features.assert_no_leakage(["Type", forbidden])
    features.assert_no_leakage(features.ENGINEERED_FEATURE_COLUMNS)
