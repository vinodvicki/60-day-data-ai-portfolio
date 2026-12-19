"""Day 42 domain logic: GIS assignment, coverage metrics, priority
composite and EV forecast models. Pure functions, no I/O, no network.

All methods are frozen in plan.md section 4 and implemented from
scratch with numpy only (no geopandas/shapely, no sklearn models):
ray-casting point-in-polygon, haversine nearest-county assignment,
median-benchmark shortfall, equal-weight percentile priority composite,
and naive / seasonal-naive / log-trend / ridge-Fourier forecasts with
recursive rules that never read test actuals.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import numpy as np

EARTH_RADIUS_KM = 6371.0088
NEAREST_CAP_KM = 5.0
MODEL_ORDER = ("naive", "seasonal_naive", "log_trend", "ridge_fourier")
RIDGE_ALPHA = 1.0

Ring = list[tuple[float, float]]
Polygon = list[Ring]  # exterior ring first, then holes


@dataclass(frozen=True)
class CountyGeometry:
    """One county boundary from the committed TIGERweb GeoJSON."""

    name: str  # without the " County" suffix, e.g. "King"
    geoid: str
    geometry: dict[str, Any]


@dataclass(frozen=True)
class Assignment:
    """County assignment result for one station."""

    county: str | None
    assigned_by_nearest: bool
    polygon_hits: int
    nearest_km: float | None


def haversine_km(lon1: float, lat1: float, lon2: float, lat2: float) -> float:
    """Great-circle distance in km between two lon/lat points."""
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * (
        math.sin(dlambda / 2) ** 2
    )
    return 2 * EARTH_RADIUS_KM * math.asin(min(1.0, math.sqrt(a)))


def _ring_from_coords(coords: list[Any]) -> Ring:
    return [(float(point[0]), float(point[1])) for point in coords]


def geometry_polygons(geometry: dict[str, Any]) -> list[Polygon]:
    """Normalise a GeoJSON Polygon/MultiPolygon to a list of polygons."""
    coords = geometry["coordinates"]
    if geometry["type"] == "Polygon":
        return [[_ring_from_coords(ring) for ring in coords]]
    if geometry["type"] == "MultiPolygon":
        return [[_ring_from_coords(ring) for ring in poly] for poly in coords]
    raise ValueError(f"unsupported geometry type: {geometry['type']!r}")


def geometry_vertices(geometry: dict[str, Any]) -> list[tuple[float, float]]:
    """Every vertex of every ring (for nearest-county distance)."""
    vertices: list[tuple[float, float]] = []
    for polygon in geometry_polygons(geometry):
        for ring in polygon:
            vertices.extend(ring)
    return vertices


def point_in_ring(lon: float, lat: float, ring: Ring) -> bool:
    """Ray-casting point-in-ring test (ring need not repeat its start)."""
    inside = False
    n = len(ring)
    for i in range(n):
        x1, y1 = ring[i]
        x2, y2 = ring[(i + 1) % n]
        if (y1 > lat) != (y2 > lat):
            x_cross = x1 + (lat - y1) * (x2 - x1) / (y2 - y1)
            if lon < x_cross:
                inside = not inside
    return inside


def point_in_polygon(lon: float, lat: float, polygon: Polygon) -> bool:
    """Inside the exterior ring and outside every hole."""
    if not polygon or not point_in_ring(lon, lat, polygon[0]):
        return False
    return not any(point_in_ring(lon, lat, hole) for hole in polygon[1:])


def point_in_geometry(lon: float, lat: float, geometry: dict[str, Any]) -> bool:
    return any(
        point_in_polygon(lon, lat, polygon) for polygon in geometry_polygons(geometry)
    )


def assign_county(
    lon: float,
    lat: float,
    counties: list[CountyGeometry],
    nearest_cap_km: float = NEAREST_CAP_KM,
) -> Assignment:
    """Assign a station to a county per plan section 4.1.

    Exactly one polygon hit -> that county. Multiple hits (shared
    border artefact) -> first by GEOID order, hit count disclosed.
    Zero hits -> nearest county by vertex haversine, only within the
    cap and flagged; beyond the cap the station stays unassigned.
    """
    hits = [
        county
        for county in sorted(counties, key=lambda c: c.geoid)
        if point_in_geometry(lon, lat, county.geometry)
    ]
    if hits:
        return Assignment(hits[0].name, False, len(hits), None)
    best_county: str | None = None
    best_km = math.inf
    for county in counties:
        for vlon, vlat in geometry_vertices(county.geometry):
            dist = haversine_km(lon, lat, vlon, vlat)
            if dist < best_km:
                best_km = dist
                best_county = county.name
    if best_county is not None and best_km <= nearest_cap_km:
        return Assignment(best_county, True, 0, best_km)
    return Assignment(None, False, 0, best_km if math.isfinite(best_km) else None)


def ratio_per(numerator: float, denominator: float, scale: float) -> float | None:
    """scale * numerator / denominator, or None for a zero denominator."""
    if denominator == 0:
        return None
    return scale * numerator / denominator


def shortfall_ports(
    ev_total: float, public_ports: float, benchmark_per_1000_ev: float
) -> int:
    """Ports to reach the benchmark coverage: max(0, ceil(...))."""
    needed = ev_total * benchmark_per_1000_ev / 1000.0 - public_ports
    return max(0, math.ceil(needed))


def ev_cagr(latest: float, earlier: float, years: float = 3.0) -> float | None:
    """Compound annual growth rate; None when the base is not positive."""
    if earlier <= 0 or latest < 0 or years <= 0:
        return None
    return float((latest / earlier) ** (1.0 / years) - 1.0)


def _average_ranks(values: list[float]) -> list[float]:
    """Ascending ranks (1 = smallest) with ties getting average ranks."""
    order = sorted(range(len(values)), key=lambda i: values[i])
    ranks = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        average = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            ranks[order[k]] = average
        i = j + 1
    return ranks


def percentile_ranks(values: list[float | None]) -> list[float]:
    """Percentile per plan section 4.2: 100*(avg_rank-1)/(n-1).

    Higher value -> higher percentile. Ties get average ranks. A
    missing component gets percentile 50 (and is flagged upstream);
    percentiles for present values are computed among present values,
    which is identical to the frozen formula when nothing is missing.
    """
    present = [(i, v) for i, v in enumerate(values) if v is not None]
    result = [50.0] * len(values)
    if len(present) <= 1:
        return result
    ranks = _average_ranks([float(v) for _, v in present])
    for (index, _), rank in zip(present, ranks, strict=True):
        result[index] = 100.0 * (rank - 1.0) / (len(present) - 1)
    return result


def _ranks_descending(scores: list[float], names: list[str]) -> list[int]:
    """Rank 1 = highest score; ties broken by name for determinism."""
    order = sorted(range(len(scores)), key=lambda i: (-scores[i], names[i]))
    ranks = [0] * len(scores)
    for position, index in enumerate(order):
        ranks[index] = position + 1
    return ranks


def spearman_rho(x: list[float], y: list[float]) -> float:
    """Spearman rank correlation via Pearson on average ranks."""
    rx = np.array(_average_ranks(x), dtype=float)
    ry = np.array(_average_ranks(y), dtype=float)
    if rx.std() == 0 or ry.std() == 0:
        return 0.0
    return float(np.corrcoef(rx, ry)[0, 1])


@dataclass(frozen=True)
class PriorityResult:
    """Equal-weight percentile composite and its no-CAGR sensitivity."""

    pct_shortfall: list[float]
    pct_inverse_coverage: list[float]
    pct_ev_cagr_36m: list[float]
    pct_inverse_dcfc_coverage: list[float]
    scores: list[float]
    ranks: list[int]
    ranks_no_cagr: list[int]
    spearman_no_cagr: float
    top10_overlap_no_cagr: int


def priority_composite(
    names: list[str],
    shortfalls: list[float],
    ports_per_1000_ev: list[float | None],
    ev_cagrs: list[float | None],
    dcfc_per_1000_bev: list[float | None],
) -> PriorityResult:
    """Pre-registered equal-weight composite (plan section 4.2).

    Components, higher = higher priority: shortfall ports, inverse
    coverage, 36-month EV CAGR, inverse DCFC coverage. Sensitivity:
    drop the CAGR component, equal thirds over the rest.
    """
    pct_shortfall = percentile_ranks([float(v) for v in shortfalls])
    pct_inverse = percentile_ranks(
        [None if v is None else -v for v in ports_per_1000_ev]
    )
    pct_cagr = percentile_ranks(ev_cagrs)
    pct_inverse_dcfc = percentile_ranks(
        [None if v is None else -v for v in dcfc_per_1000_bev]
    )
    scores = [
        0.25 * (a + b + c + d)
        for a, b, c, d in zip(
            pct_shortfall, pct_inverse, pct_cagr, pct_inverse_dcfc, strict=True
        )
    ]
    scores_no_cagr = [
        (a + b + d) / 3.0
        for a, b, d in zip(pct_shortfall, pct_inverse, pct_inverse_dcfc, strict=True)
    ]
    ranks = _ranks_descending(scores, names)
    ranks_no_cagr = _ranks_descending(scores_no_cagr, names)
    top10 = {names[i] for i in range(len(names)) if ranks[i] <= 10}
    top10_no = {names[i] for i in range(len(names)) if ranks_no_cagr[i] <= 10}
    return PriorityResult(
        pct_shortfall=pct_shortfall,
        pct_inverse_coverage=pct_inverse,
        pct_ev_cagr_36m=pct_cagr,
        pct_inverse_dcfc_coverage=pct_inverse_dcfc,
        scores=scores,
        ranks=ranks,
        ranks_no_cagr=ranks_no_cagr,
        spearman_no_cagr=spearman_rho(
            [float(r) for r in ranks], [float(r) for r in ranks_no_cagr]
        ),
        top10_overlap_no_cagr=len(top10 & top10_no),
    )


# ---------------------------------------------------------------------------
# Forecast models (plan section 4.3). y is a monthly series whose first
# point is month `start_month` (1-12); indices t count months from 0.
# Recursive models extend the series with their own predictions and
# never read actuals beyond the training window.
# ---------------------------------------------------------------------------


def _month_of(t: int, start_month: int) -> int:
    return (start_month - 1 + t) % 12 + 1


def naive_forecast(y_train: np.ndarray, horizon: int) -> np.ndarray:
    return np.full(horizon, float(y_train[-1]))


def seasonal_naive_forecast(y_train: np.ndarray, horizon: int) -> np.ndarray:
    """y[t-12] + mean YoY increment, recursive beyond the train end."""
    y = [float(v) for v in y_train]
    increments = [y[s] - y[s - 12] for s in range(12, len(y))]
    mean_increment = float(np.mean(increments)) if increments else 0.0
    for _ in range(horizon):
        y.append(y[-12] + mean_increment)
    return np.array(y[len(y_train) :], dtype=float)


def log_trend_forecast(y_train: np.ndarray, horizon: int) -> np.ndarray:
    """OLS of log y on 1 + t_years, exponentiated."""
    n = len(y_train)
    t_years = np.arange(n, dtype=float) / 12.0
    design = np.column_stack([np.ones(n), t_years])
    coef, *_ = np.linalg.lstsq(design, np.log(y_train), rcond=None)
    future_t = np.arange(n, n + horizon, dtype=float) / 12.0
    return np.asarray(np.exp(coef[0] + coef[1] * future_t), dtype=float)


def _ridge_features(t: int, start_month: int, extended: list[float]) -> list[float]:
    month = _month_of(t, start_month)
    features = [t / 12.0]
    for k in (1, 2):
        angle = 2.0 * math.pi * k * month / 12.0
        features.extend([math.sin(angle), math.cos(angle)])
    features.append(math.log(extended[t - 12] / extended[t - 24]))
    return features


def ridge_fourier_forecast(
    y_train: np.ndarray,
    horizon: int,
    start_month: int,
    alpha: float = RIDGE_ALPHA,
) -> np.ndarray:
    """Ridge on log y: trend + Fourier K=2 + recursive lag-12 log-growth.

    Features standardised on train rows only (population std);
    intercept unpenalised; closed-form solve; alpha frozen at 1.0.
    """
    y = [float(v) for v in y_train]
    rows = [_ridge_features(t, start_month, y) for t in range(24, len(y))]
    x = np.array(rows, dtype=float)
    target = np.log(np.array(y[24:], dtype=float))
    means = x.mean(axis=0)
    stds = x.std(axis=0)
    stds = np.where(stds == 0.0, 1.0, stds)
    x_std = (x - means) / stds
    design = np.column_stack([np.ones(len(x_std)), x_std])
    penalty = np.diag([0.0] + [alpha] * x.shape[1])
    coef = np.linalg.solve(design.T @ design + penalty, design.T @ target)
    predictions: list[float] = []
    for step in range(horizon):
        t = len(y_train) + step
        features = np.array(_ridge_features(t, start_month, y), dtype=float)
        row = np.concatenate([[1.0], (features - means) / stds])
        prediction = float(math.exp(float(row @ coef)))
        predictions.append(prediction)
        y.append(prediction)
    return np.array(predictions, dtype=float)


def forecast_model(
    model: str, y_train: np.ndarray, horizon: int, start_month: int
) -> np.ndarray:
    if model == "naive":
        return naive_forecast(y_train, horizon)
    if model == "seasonal_naive":
        return seasonal_naive_forecast(y_train, horizon)
    if model == "log_trend":
        return log_trend_forecast(y_train, horizon)
    if model == "ridge_fourier":
        return ridge_fourier_forecast(y_train, horizon, start_month)
    raise ValueError(f"unknown model: {model!r}")


def regression_metrics(actual: np.ndarray, predicted: np.ndarray) -> dict[str, float]:
    """MAE, RMSE, WAPE %, R2 and bias (mean predicted - actual)."""
    errors = predicted - actual
    ss_res = float(np.sum(errors**2))
    ss_tot = float(np.sum((actual - actual.mean()) ** 2))
    return {
        "mae": float(np.mean(np.abs(errors))),
        "rmse": float(np.sqrt(np.mean(errors**2))),
        "wape_pct": float(100.0 * np.sum(np.abs(errors)) / np.sum(np.abs(actual))),
        "r2": 1.0 - ss_res / ss_tot if ss_tot > 0 else 0.0,
        "bias": float(np.mean(errors)),
    }


def pick_winner(wape_by_model: dict[str, float]) -> str:
    """Lowest WAPE; within 0.05 pp of the best, the simpler model wins."""
    best = min(wape_by_model.values())
    for model in MODEL_ORDER:
        if model in wape_by_model and wape_by_model[model] <= best + 0.05:
            return model
    raise ValueError("no models supplied")


def interval_half_widths(sigma: float, horizon: int, z: float) -> np.ndarray:
    """Approximate half-width z * sigma * sqrt(h/18), h = 1..horizon."""
    h = np.arange(1, horizon + 1, dtype=float)
    return z * sigma * np.sqrt(h / 18.0)


def ports_needed(ev_forecast: float, ports_per_ev: float) -> int:
    """Ports required to hold today's aggregate ports-per-EV ratio."""
    return math.ceil(ev_forecast * ports_per_ev)
