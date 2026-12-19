"""Unit tests for GIS, coverage, composite and forecast logic."""

from __future__ import annotations

import math

import numpy as np
import pytest

from src.gap_model import (
    CountyGeometry,
    assign_county,
    ev_cagr,
    forecast_model,
    haversine_km,
    interval_half_widths,
    percentile_ranks,
    pick_winner,
    point_in_geometry,
    point_in_polygon,
    point_in_ring,
    ports_needed,
    priority_composite,
    ratio_per,
    regression_metrics,
    seasonal_naive_forecast,
    shortfall_ports,
    spearman_rho,
)


def square_geometry(lon0: float, lat0: float, lon1: float, lat1: float) -> dict:
    return {
        "type": "Polygon",
        "coordinates": [
            [[lon0, lat0], [lon1, lat0], [lon1, lat1], [lon0, lat1], [lon0, lat0]]
        ],
    }


SQUARE = [(-122.0, 47.0), (-121.0, 47.0), (-121.0, 48.0), (-122.0, 48.0)]


def test_point_in_ring_inside_outside() -> None:
    assert point_in_ring(-121.5, 47.5, SQUARE)
    assert not point_in_ring(-120.5, 47.5, SQUARE)
    assert not point_in_ring(-121.5, 48.5, SQUARE)


def test_point_in_polygon_respects_hole() -> None:
    hole = [(-121.6, 47.4), (-121.4, 47.4), (-121.4, 47.6), (-121.6, 47.6)]
    assert point_in_polygon(-121.2, 47.5, [SQUARE, hole])
    assert not point_in_polygon(-121.5, 47.5, [SQUARE, hole])


def test_point_in_multipolygon() -> None:
    geometry = {
        "type": "MultiPolygon",
        "coordinates": [
            [[[-122.0, 47.0], [-121.0, 47.0], [-121.0, 48.0], [-122.0, 48.0]]],
            [[[-120.0, 47.0], [-119.0, 47.0], [-119.0, 48.0], [-120.0, 48.0]]],
        ],
    }
    assert point_in_geometry(-121.5, 47.5, geometry)
    assert point_in_geometry(-119.5, 47.5, geometry)
    assert not point_in_geometry(-120.5, 47.5, geometry)


def test_haversine_known_distance() -> None:
    # Seattle to Spokane is about 369 km great-circle.
    dist = haversine_km(-122.3321, 47.6062, -117.4260, 47.6588)
    assert 360.0 < dist < 380.0
    assert haversine_km(-122.0, 47.0, -122.0, 47.0) == pytest.approx(0.0)


def _counties() -> list[CountyGeometry]:
    return [
        CountyGeometry("Alpha", "53001", square_geometry(-122.0, 47.0, -121.0, 48.0)),
        CountyGeometry("Beta", "53003", square_geometry(-121.0, 47.0, -120.0, 48.0)),
    ]


def test_assign_county_inside() -> None:
    result = assign_county(-121.5, 47.5, _counties())
    assert result.county == "Alpha"
    assert result.assigned_by_nearest is False
    assert result.polygon_hits == 1


def test_assign_county_nearest_within_cap_flagged() -> None:
    # ~2.2 km west of Alpha's west edge vertex line.
    result = assign_county(-122.02, 47.0, _counties())
    assert result.county == "Alpha"
    assert result.assigned_by_nearest is True
    assert result.nearest_km is not None and result.nearest_km <= 5.0


def test_assign_county_beyond_cap_unassigned() -> None:
    result = assign_county(-123.0, 47.5, _counties())
    assert result.county is None
    assert result.assigned_by_nearest is False
    assert result.nearest_km is not None and result.nearest_km > 5.0


def test_ratio_and_shortfall_guards() -> None:
    assert ratio_per(10, 0, 1000.0) is None
    assert ratio_per(50, 1000, 1000.0) == pytest.approx(50.0)
    assert shortfall_ports(1000, 30, 49.4382) == 20  # ceil(49.4382-30)
    assert shortfall_ports(1000, 60, 49.4382) == 0
    assert shortfall_ports(0, 0, 49.4382) == 0


def test_ev_cagr() -> None:
    assert ev_cagr(1331.0, 1000.0, years=3.0) == pytest.approx(0.10)
    assert ev_cagr(10.0, 0.0) is None


def test_percentile_ranks_ties_and_missing() -> None:
    result = percentile_ranks([10.0, 20.0, 20.0, 40.0])
    assert result[0] == pytest.approx(0.0)
    assert result[1] == result[2] == pytest.approx(50.0)
    assert result[3] == pytest.approx(100.0)
    with_missing = percentile_ranks([10.0, None, 30.0])
    assert with_missing[1] == pytest.approx(50.0)
    assert with_missing[0] == pytest.approx(0.0)
    assert with_missing[2] == pytest.approx(100.0)


def test_priority_composite_equal_weights_and_sensitivity() -> None:
    result = priority_composite(
        names=["A", "B", "C"],
        shortfalls=[100.0, 50.0, 0.0],
        ports_per_1000_ev=[10.0, 20.0, 30.0],
        ev_cagrs=[0.30, 0.20, 0.10],
        dcfc_per_1000_bev=[1.0, 2.0, 3.0],
    )
    assert result.ranks == [1, 2, 3]
    assert result.scores[0] == pytest.approx(100.0)
    assert result.scores[2] == pytest.approx(0.0)
    assert result.ranks_no_cagr == [1, 2, 3]
    assert result.spearman_no_cagr == pytest.approx(1.0)
    assert result.top10_overlap_no_cagr == 3


def test_spearman_rho() -> None:
    assert spearman_rho([1.0, 2.0, 3.0], [1.0, 2.0, 3.0]) == pytest.approx(1.0)
    assert spearman_rho([1.0, 2.0, 3.0], [3.0, 2.0, 1.0]) == pytest.approx(-1.0)


def test_naive_and_seasonal_naive_recursion() -> None:
    y = np.arange(1.0, 37.0)  # 36 months, +1 each month
    naive = forecast_model("naive", y, 3, start_month=1)
    assert list(naive) == [36.0, 36.0, 36.0]
    seasonal = seasonal_naive_forecast(y, 14)
    # Mean YoY increment is 12; first forecast = y[-12] + 12 = 37,
    # and month 13 recurses on its own prediction: 37 + 12 = 49.
    assert seasonal[0] == pytest.approx(37.0)
    assert seasonal[12] == pytest.approx(49.0)


def test_log_trend_recovers_exponential() -> None:
    t = np.arange(60, dtype=float)
    y = 100.0 * np.exp(0.02 * t)
    predicted = forecast_model("log_trend", y, 12, start_month=1)
    expected = 100.0 * np.exp(0.02 * np.arange(60, 72, dtype=float))
    assert np.allclose(predicted, expected, rtol=1e-6)


def test_ridge_forecast_finite_and_growing_on_trend() -> None:
    t = np.arange(84, dtype=float)
    y = 5000.0 + 200.0 * t + 3.0 * t**1.5
    predicted = forecast_model("ridge_fourier", y, 24, start_month=1)
    assert len(predicted) == 24
    assert np.all(np.isfinite(predicted))
    assert predicted[-1] > predicted[0] > 0


def test_regression_metrics_hand_computed() -> None:
    actual = np.array([100.0, 200.0, 300.0])
    predicted = np.array([110.0, 190.0, 300.0])
    metrics = regression_metrics(actual, predicted)
    assert metrics["mae"] == pytest.approx(20.0 / 3.0)
    assert metrics["rmse"] == pytest.approx(math.sqrt(200.0 / 3.0))
    assert metrics["wape_pct"] == pytest.approx(100.0 * 20.0 / 600.0)
    assert metrics["bias"] == pytest.approx(0.0)
    assert metrics["r2"] == pytest.approx(1.0 - 200.0 / 20000.0)


def test_pick_winner_tie_prefers_simpler() -> None:
    assert pick_winner({"naive": 10.0, "ridge_fourier": 9.0}) == "ridge_fourier"
    assert pick_winner({"naive": 9.04, "ridge_fourier": 9.0}) == "naive"
    assert pick_winner({"log_trend": 9.03, "ridge_fourier": 9.0}) == "log_trend"


def test_interval_widens_with_horizon() -> None:
    widths = interval_half_widths(sigma=100.0, horizon=24, z=1.96)
    assert np.all(np.diff(widths) > 0)
    assert widths[17] == pytest.approx(196.0)  # h=18 matches holdout scale


def test_ports_needed_ceils() -> None:
    assert ports_needed(1000.0, 0.0302) == 31
    assert ports_needed(0.0, 0.0302) == 0
