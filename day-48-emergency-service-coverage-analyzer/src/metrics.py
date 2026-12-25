"""Pure geometry and coverage metrics for Day 48 (no I/O, no network).

Every distance here is a straight-line (haversine) distance from a
population area's geometric centroid to the nearest listed station
point. It is not a travel distance, not a response time, and not a
measure of service quality or safety. Formulas follow plan.md section 4
exactly: haversine R = 6,371 km, centroid in an equirectangular
projection at fixed reference latitude 40.70 degrees, descriptive
distance bands, lower population-weighted median, and station ordering
by (distance, uid).
"""

from __future__ import annotations

import json
import math
from collections import Counter
from typing import Any

import numpy as np

EARTH_RADIUS_KM = 6371.0
REFERENCE_LATITUDE_DEG = 40.70
COS_REFERENCE = math.cos(math.radians(REFERENCE_LATITUDE_DEG))
BAND_LABELS = ["≤0.5 km", ">0.5–1.0 km", ">1.0–1.5 km", ">1.5–2.0 km", ">2.0 km"]
BAND_CUT_KM = [0.5, 1.0, 1.5, 2.0]
BOROUGH_ORDER = ["BRONX", "BROOKLYN", "MANHATTAN", "QUEENS", "STATEN ISLAND"]
LAYERS = ["fire", "ems"]
TOLERANCE_LADDER = [0.0005, 0.001, 0.002, 0.004]
GEOJSON_MAX_BYTES = 950_000

Ring = list[tuple[float, float]]  # (lon, lat) vertices
Polygon = list[Ring]  # first ring outer, rest holes


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance in km between two lat/lon points."""
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = (
        math.sin(dphi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    )
    return 2.0 * EARTH_RADIUS_KM * math.asin(min(1.0, max(0.0, math.sqrt(a))))


def band_for(distance_km: float) -> str:
    """Descriptive distance band; cut points inclusive downward."""
    for cut, label in zip(BAND_CUT_KM, BAND_LABELS, strict=False):
        if distance_km <= cut:
            return label
    return BAND_LABELS[-1]


def parse_geometry(geometry: dict[str, Any]) -> list[Polygon]:
    """Return polygons (outer ring first) from a GeoJSON geometry dict.

    Asserts MultiPolygon; a Polygon is wrapped as one part; anything
    else fails loudly.
    """
    geom_type = geometry.get("type")
    coords: Any = geometry.get("coordinates")
    if geom_type == "Polygon":
        coords = [coords]
    elif geom_type != "MultiPolygon":
        raise ValueError(f"unsupported geometry type: {geom_type!r}")
    polygons: list[Polygon] = []
    for part in coords:
        rings: Polygon = []
        for ring in part:
            rings.append([(float(x), float(y)) for x, y in ring])
        polygons.append(rings)
    return polygons


def _project(lon: float, lat: float) -> tuple[float, float]:
    return (lon * COS_REFERENCE, lat)


def ring_signed_area_centroid(ring: Ring) -> tuple[float, float, float]:
    """Shoelace signed area and centroid in projected coordinates."""
    cross_sum = 0.0
    cx_sum = 0.0
    cy_sum = 0.0
    points = [_project(lon, lat) for lon, lat in ring]
    for (x1, y1), (x2, y2) in zip(points, points[1:] + points[:1], strict=False):
        cross = x1 * y2 - x2 * y1
        cross_sum += cross
        cx_sum += (x1 + x2) * cross
        cy_sum += (y1 + y2) * cross
    signed_area = 0.5 * cross_sum
    if abs(signed_area) < 1e-18:
        mean_x = math.fsum(p[0] for p in points) / len(points)
        mean_y = math.fsum(p[1] for p in points) / len(points)
        return signed_area, mean_x, mean_y
    factor = 1.0 / (6.0 * signed_area)
    return signed_area, cx_sum * factor, cy_sum * factor


def multipolygon_centroid(geometry: dict[str, Any]) -> tuple[float, float, bool]:
    """Geometric centroid (lat, lon, degenerate) of a (Multi)Polygon.

    Outer rings weigh +|area|, holes -|area| (orientation independent).
    Degenerate zero-area geometry falls back to the mean of outer-ring
    vertices and is flagged.
    """
    polygons = parse_geometry(geometry)
    weight_sum = 0.0
    x_sum = 0.0
    y_sum = 0.0
    outer_vertices: list[tuple[float, float]] = []
    for polygon in polygons:
        for index, ring in enumerate(polygon):
            area, cx, cy = ring_signed_area_centroid(ring)
            weight = abs(area) if index == 0 else -abs(area)
            weight_sum += weight
            x_sum += weight * cx
            y_sum += weight * cy
            if index == 0:
                outer_vertices.extend(ring)
    if abs(weight_sum) < 1e-12:
        mean_lon = math.fsum(v[0] for v in outer_vertices) / len(outer_vertices)
        mean_lat = math.fsum(v[1] for v in outer_vertices) / len(outer_vertices)
        return mean_lat, mean_lon, True
    centroid_x = x_sum / weight_sum
    centroid_y = y_sum / weight_sum
    return centroid_y, centroid_x / COS_REFERENCE, False


def point_in_ring(lon: float, lat: float, ring: Ring) -> bool:
    """Ray-casting point-in-polygon test in (lon, lat) space."""
    inside = False
    for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1], strict=False):
        if (y1 > lat) != (y2 > lat):
            x_cross = x1 + (lat - y1) * (x2 - x1) / (y2 - y1)
            if lon < x_cross:
                inside = not inside
    return inside


def centroid_outside_polygon(geometry: dict[str, Any], lat: float, lon: float) -> bool:
    """True when the point is in no part's outer ring clear of holes."""
    for polygon in parse_geometry(geometry):
        if not point_in_ring(lon, lat, polygon[0]):
            continue
        if any(point_in_ring(lon, lat, hole) for hole in polygon[1:]):
            continue
        return False
    return True


def _perpendicular_distance(
    point: tuple[float, float],
    start: tuple[float, float],
    end: tuple[float, float],
) -> float:
    dx = end[0] - start[0]
    dy = end[1] - start[1]
    if dx == 0.0 and dy == 0.0:
        return math.hypot(point[0] - start[0], point[1] - start[1])
    return abs(
        dy * point[0] - dx * point[1] + end[0] * start[1] - end[1] * start[0]
    ) / (math.hypot(dx, dy))


def douglas_peucker(points: list[tuple[float, float]], tolerance: float) -> list[int]:
    """Indices kept by iterative Douglas-Peucker (endpoints always kept)."""
    if len(points) <= 2:
        return list(range(len(points)))
    keep = {0, len(points) - 1}
    stack = [(0, len(points) - 1)]
    while stack:
        start, end = stack.pop()
        worst_index = -1
        worst_distance = tolerance
        for index in range(start + 1, end):
            distance = _perpendicular_distance(
                points[index], points[start], points[end]
            )
            if distance > worst_distance:
                worst_distance = distance
                worst_index = index
        if worst_index >= 0:
            keep.add(worst_index)
            stack.append((start, worst_index))
            stack.append((worst_index, end))
    return sorted(keep)


def simplify_ring(ring: Ring, tolerance: float, is_outer: bool) -> Ring | None:
    """Simplify one ring in projected coordinates; closure preserved.

    A simplified outer ring with < 4 points falls back to its original
    vertices; a hole ring simplifying to < 4 points is dropped (None).
    Display only.
    """
    projected = [_project(lon, lat) for lon, lat in ring]
    kept = douglas_peucker(projected, tolerance)
    simplified = [ring[index] for index in kept]
    if simplified and simplified[0] != simplified[-1]:
        simplified.append(simplified[0])
    if len(simplified) < 4:
        if is_outer:
            fallback = list(ring)
            if fallback and fallback[0] != fallback[-1]:
                fallback.append(fallback[0])
            return fallback
        return None
    return simplified


def simplify_geometry(geometry: dict[str, Any], tolerance: float) -> dict[str, Any]:
    """Simplified display geometry, coordinates rounded to 5 dp."""
    parts: list[list[list[list[float]]]] = []
    for polygon in parse_geometry(geometry):
        rings: list[list[list[float]]] = []
        for index, ring in enumerate(polygon):
            simplified = simplify_ring(ring, tolerance, index == 0)
            if simplified is None:
                continue
            rings.append([[round(lon, 5), round(lat, 5)] for lon, lat in simplified])
        parts.append(rings)
    return {"type": "MultiPolygon", "coordinates": parts}


def count_vertices(geometry: dict[str, Any]) -> int:
    """Total ring vertices in a (Multi)Polygon geometry dict."""
    return sum(len(ring) for polygon in parse_geometry(geometry) for ring in polygon)


def build_simplified_geojson(
    area_geometries: list[tuple[str, dict[str, Any]]],
    tolerances: list[float] | None = None,
    max_bytes: int = GEOJSON_MAX_BYTES,
) -> tuple[bytes, float, int, int]:
    """First tolerance whose GeoJSON is < max_bytes wins (ladder).

    Input is (modzcta, geometry) pairs already sorted by modzcta.
    Returns (geojson_bytes, tolerance, vertices_before, vertices_after).
    """
    ladder = tolerances if tolerances is not None else TOLERANCE_LADDER
    vertices_before = sum(count_vertices(geom) for _, geom in area_geometries)
    last: tuple[bytes, float, int, int] | None = None
    for tolerance in ladder:
        features = []
        vertices_after = 0
        for modzcta, geometry in area_geometries:
            simplified = simplify_geometry(geometry, tolerance)
            vertices_after += count_vertices(simplified)
            features.append(
                {
                    "type": "Feature",
                    "properties": {"modzcta": modzcta},
                    "geometry": simplified,
                }
            )
        payload = {"type": "FeatureCollection", "features": features}
        encoded = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode(
            "utf-8"
        )
        last = (encoded, tolerance, vertices_before, vertices_after)
        if len(encoded) < max_bytes:
            return last
    if last is None:  # pragma: no cover - ladder is never empty in practice
        raise ValueError("empty tolerance ladder")
    return last


def weighted_mean(values: list[float], weights: list[int]) -> float:
    """Population-weighted mean over positive weights (math.fsum)."""
    pairs = [(v, w) for v, w in zip(values, weights, strict=True) if w > 0]
    denominator = math.fsum(float(w) for _, w in pairs)
    if denominator == 0.0:
        return float("nan")
    return math.fsum(w * v for v, w in pairs) / denominator


def weighted_median(values: list[float], weights: list[int], keys: list[str]) -> float:
    """Lower weighted median: first value (sorted by value, key) whose
    cumulative weight reaches >= half the total. No interpolation."""
    order = sorted(range(len(values)), key=lambda i: (values[i], keys[i]))
    total = math.fsum(float(weights[i]) for i in order)
    if total == 0.0:
        return float("nan")
    cumulative = 0.0
    for index in order:
        cumulative += float(weights[index])
        if cumulative >= 0.5 * total:
            return values[index]
    return values[order[-1]]  # pragma: no cover


def quartiles(values: list[float]) -> tuple[float, float, float]:
    """(Q1, median, Q3) with numpy linear percentile method."""
    array = np.asarray(values, dtype=float)
    q1, median, q3 = np.percentile(array, [25, 50, 75], method="linear")
    return float(q1), float(median), float(q3)


def area_layer_metrics(
    centroid_lat: float,
    centroid_lon: float,
    stations: list[dict[str, Any]],
) -> dict[str, Any]:
    """Nearest/second-nearest/within-count metrics for one area/layer.

    Stations are dicts with uid, facname, latitude, longitude. Ordering
    is (distance, uid); the lowest uid wins exact ties.
    """
    ranked = sorted(
        (
            (
                haversine_km(
                    centroid_lat,
                    centroid_lon,
                    float(station["latitude"]),
                    float(station["longitude"]),
                ),
                str(station["uid"]),
                station,
            )
            for station in stations
        ),
        key=lambda item: (item[0], item[1]),
    )
    nearest_distance, nearest_uid, nearest_station = ranked[0]
    second_distance = ranked[1][0] if len(ranked) > 1 else float("nan")
    return {
        "nearest_km": nearest_distance,
        "nearest_station_uid": nearest_uid,
        "nearest_station_name": str(nearest_station["facname"]),
        "second_nearest_km": second_distance,
        "stations_within_1km": sum(1 for d, _, _ in ranked if d <= 1.0),
        "stations_within_2km": sum(1 for d, _, _ in ranked if d <= 2.0),
        "band": band_for(nearest_distance),
        "exact_tie": sum(1 for d, _, _ in ranked if d == nearest_distance) > 1,
    }


def layer_stations(stations: list[dict[str, Any]], layer: str) -> list[dict[str, Any]]:
    """Primary stations of one layer from classified station records."""
    return [s for s in stations if s.get("layer") == layer]


def compute_area_coverage(
    areas: list[dict[str, Any]], stations: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """One row per area with per-layer nearest-station proxy metrics."""
    by_layer = {layer: layer_stations(stations, layer) for layer in LAYERS}
    rows: list[dict[str, Any]] = []
    for area in sorted(areas, key=lambda a: str(a["modzcta"])):
        row: dict[str, Any] = {
            "modzcta": str(area["modzcta"]),
            "label": area["label"],
            "pop_est": int(area["pop_est"]),
            "centroid_lat": float(area["centroid_lat"]),
            "centroid_lon": float(area["centroid_lon"]),
            "centroid_outside_polygon": bool(area["centroid_outside_polygon"]),
        }
        for layer in LAYERS:
            result = area_layer_metrics(
                row["centroid_lat"], row["centroid_lon"], by_layer[layer]
            )
            for key in (
                "nearest_km",
                "nearest_station_uid",
                "nearest_station_name",
                "second_nearest_km",
                "stations_within_1km",
                "stations_within_2km",
                "band",
            ):
                row[f"{layer}_{key}"] = result[key]
            row[f"{layer}_exact_tie"] = result["exact_tie"]
        rows.append(row)
    return rows


def assigned_population_rows(
    coverage: list[dict[str, Any]],
    stations: list[dict[str, Any]],
    total_population: int,
) -> list[dict[str, Any]]:
    """Whole-area assignment to nearest station; zero-assigned kept."""
    rows: list[dict[str, Any]] = []
    for layer in LAYERS:
        counts: Counter[str] = Counter()
        populations: Counter[str] = Counter()
        for area in coverage:
            uid = str(area[f"{layer}_nearest_station_uid"])
            counts[uid] += 1
            populations[uid] += int(area["pop_est"])
        for station in sorted(
            layer_stations(stations, layer), key=lambda s: str(s["uid"])
        ):
            uid = str(station["uid"])
            assigned = populations.get(uid, 0)
            rows.append(
                {
                    "uid": uid,
                    "facname": station["facname"],
                    "layer": layer,
                    "boro": station["boro"],
                    "zipcode": station["zipcode"],
                    "nta2020": station["nta2020"],
                    "latitude": float(station["latitude"]),
                    "longitude": float(station["longitude"]),
                    "assigned_areas": counts.get(uid, 0),
                    "assigned_population": assigned,
                    "assigned_population_share": assigned / total_population,
                }
            )
    return rows


def band_summary_rows(
    coverage: list[dict[str, Any]], total_population: int
) -> list[dict[str, Any]]:
    """Layer x band area/population counts and shares (denominators
    stated: all areas, total population)."""
    rows: list[dict[str, Any]] = []
    n_areas = len(coverage)
    for layer in LAYERS:
        for band in BAND_LABELS:
            members = [a for a in coverage if a[f"{layer}_band"] == band]
            population = sum(int(a["pop_est"]) for a in members)
            rows.append(
                {
                    "layer": layer,
                    "band": band,
                    "areas": len(members),
                    "population": population,
                    "area_share": len(members) / n_areas,
                    "population_share": population / total_population,
                }
            )
    return rows


def redundancy_summary_rows(
    coverage: list[dict[str, Any]], total_population: int
) -> list[dict[str, Any]]:
    """Layer x radius x count-category (0/1/2/3+) partition rows."""
    rows: list[dict[str, Any]] = []
    for layer in LAYERS:
        for radius in (1, 2):
            field = f"{layer}_stations_within_{radius}km"
            for category in ("0", "1", "2", "3+"):
                if category == "3+":
                    members = [a for a in coverage if int(a[field]) >= 3]
                else:
                    members = [a for a in coverage if int(a[field]) == int(category)]
                population = sum(int(a["pop_est"]) for a in members)
                rows.append(
                    {
                        "layer": layer,
                        "radius_km": float(radius),
                        "category": category,
                        "areas": len(members),
                        "population": population,
                        "population_share": population / total_population,
                    }
                )
    return rows


def layer_summary_rows(
    coverage: list[dict[str, Any]],
    stations: list[dict[str, Any]],
    assigned: list[dict[str, Any]],
    total_population: int,
) -> list[dict[str, Any]]:
    """One summary row per layer; fire/EMS always side by side."""
    rows: list[dict[str, Any]] = []
    populations = [int(a["pop_est"]) for a in coverage]
    keys = [str(a["modzcta"]) for a in coverage]
    for layer in LAYERS:
        nearest = [float(a[f"{layer}_nearest_km"]) for a in coverage]
        second = [float(a[f"{layer}_second_nearest_km"]) for a in coverage]
        q1, median, q3 = quartiles(nearest)
        layer_assigned = [r for r in assigned if r["layer"] == layer]
        assigned_pops = [float(r["assigned_population"]) for r in layer_assigned]
        a_q1, a_median, a_q3 = quartiles(assigned_pops)
        n_stations = len(layer_stations(stations, layer))
        rows.append(
            {
                "layer": layer,
                "stations": n_stations,
                "total_population": total_population,
                "stations_per_100k": n_stations / total_population * 100_000,
                "pop_weighted_mean_nearest_km": weighted_mean(nearest, populations),
                "pop_weighted_median_nearest_km": weighted_median(
                    nearest, populations, keys
                ),
                "area_median_nearest_km": median,
                "area_q1_nearest_km": q1,
                "area_q3_nearest_km": q3,
                "pop_weighted_median_second_nearest_km": weighted_median(
                    second, populations, keys
                ),
                "pop_share_no_station_within_1km": sum(
                    int(a["pop_est"])
                    for a in coverage
                    if int(a[f"{layer}_stations_within_1km"]) == 0
                )
                / total_population,
                "pop_share_no_station_within_2km": sum(
                    int(a["pop_est"])
                    for a in coverage
                    if int(a[f"{layer}_stations_within_2km"]) == 0
                )
                / total_population,
                "assigned_population_median": a_median,
                "assigned_population_q1": a_q1,
                "assigned_population_q3": a_q3,
                "assigned_population_max": max(assigned_pops),
                "stations_assigned_zero_areas": sum(
                    1 for r in layer_assigned if int(r["assigned_areas"]) == 0
                ),
            }
        )
    return rows


def borough_summary_rows(
    coverage: list[dict[str, Any]],
    stations: list[dict[str, Any]],
    total_population: int,
) -> list[dict[str, Any]]:
    """Layer x borough rows by station borough, fixed borough order.

    Weighted nearest-distance figures are assignment-based (areas
    assigned to stations in the borough), never area-location-based.
    No borough population denominator exists, so no per-100k rate.
    """
    station_boro = {str(s["uid"]): str(s["boro"]) for s in stations}
    rows: list[dict[str, Any]] = []
    for layer in LAYERS:
        layer_station_list = layer_stations(stations, layer)
        extra = sorted(
            {str(s["boro"]) for s in layer_station_list} - set(BOROUGH_ORDER)
        )
        for borough in BOROUGH_ORDER + extra:
            members = [
                a
                for a in coverage
                if station_boro.get(str(a[f"{layer}_nearest_station_uid"])) == borough
            ]
            population = sum(int(a["pop_est"]) for a in members)
            nearest = [float(a[f"{layer}_nearest_km"]) for a in members]
            weights = [int(a["pop_est"]) for a in members]
            keys = [str(a["modzcta"]) for a in members]
            rows.append(
                {
                    "layer": layer,
                    "borough": borough,
                    "stations": sum(
                        1 for s in layer_station_list if str(s["boro"]) == borough
                    ),
                    "assigned_areas": len(members),
                    "assigned_population": population,
                    "assigned_population_share": population / total_population,
                    "pop_weighted_mean_nearest_km": (
                        weighted_mean(nearest, weights) if members else float("nan")
                    ),
                    "pop_weighted_median_nearest_km": (
                        weighted_median(nearest, weights, keys)
                        if members
                        else float("nan")
                    ),
                }
            )
    return rows


def deduplicate_stations(
    stations: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Deduplicate on 6-dp rounded coordinates, keeping lowest uid."""
    best: dict[tuple[float, float], dict[str, Any]] = {}
    for station in sorted(stations, key=lambda s: str(s["uid"])):
        key = (
            round(float(station["latitude"]), 6),
            round(float(station["longitude"]), 6),
        )
        if key not in best:
            best[key] = station
    return [best[key] for key in sorted(best)]


def sensitivity_rows(
    areas: list[dict[str, Any]],
    stations: list[dict[str, Any]],
    total_population: int,
) -> list[dict[str, Any]]:
    """EMS primary vs EMS+NYCHHC deduplicated (footnote table only)."""
    primary = layer_stations(stations, "ems")
    nychhc = [s for s in stations if s["factype"] == "EMERGENCY MEDICAL STATION"]
    scenarios = [
        ("ems_primary", primary),
        ("ems_plus_nychhc_dedup", deduplicate_stations(primary + nychhc)),
    ]
    band_fields = [
        "pop_share_band_le_0_5km",
        "pop_share_band_0_5_1_0km",
        "pop_share_band_1_0_1_5km",
        "pop_share_band_1_5_2_0km",
        "pop_share_band_gt_2_0km",
    ]
    rows: list[dict[str, Any]] = []
    ordered_areas = sorted(areas, key=lambda a: str(a["modzcta"]))
    populations = [int(a["pop_est"]) for a in ordered_areas]
    keys = [str(a["modzcta"]) for a in ordered_areas]
    for name, scenario_stations in scenarios:
        nearest = [
            area_layer_metrics(
                float(a["centroid_lat"]), float(a["centroid_lon"]), scenario_stations
            )["nearest_km"]
            for a in ordered_areas
        ]
        row: dict[str, Any] = {
            "scenario": name,
            "stations": len(scenario_stations),
            "pop_weighted_mean_nearest_km": weighted_mean(nearest, populations),
            "pop_weighted_median_nearest_km": weighted_median(
                nearest, populations, keys
            ),
        }
        for field, band in zip(band_fields, BAND_LABELS, strict=True):
            row[field] = (
                sum(
                    int(a["pop_est"])
                    for a, d in zip(ordered_areas, nearest, strict=True)
                    if band_for(float(d)) == band
                )
                / total_population
            )
        rows.append(row)
    return rows


def duplicate_coordinate_groups(
    stations: list[dict[str, Any]],
) -> list[tuple[tuple[float, float], list[str]]]:
    """Groups of uids sharing identical 6-dp coordinates, sorted."""
    groups: dict[tuple[float, float], list[str]] = {}
    for station in stations:
        key = (
            round(float(station["latitude"]), 6),
            round(float(station["longitude"]), 6),
        )
        groups.setdefault(key, []).append(str(station["uid"]))
    return sorted((key, sorted(uids)) for key, uids in groups.items() if len(uids) > 1)
