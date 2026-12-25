"""Day 48 pipeline: NYC Socrata fetch + processed coverage tables.

Live mode runs the six frozen requests from plan.md section 3
(FacDB ji82-xba5 stations, MODZCTA pri4-ifjk population areas, FDNY
listing hc8x-tcnd cross-check aggregates only), writes the raw cache
and builds every processed table. ``--offline`` rebuilds processed
output byte-identically from the committed raw cache with no network
and never touches ``data/data_source.json`` or the raw files.

Every distance produced is a straight-line centroid proxy, not a
travel distance or response time (see docs/methods_and_caveats.md).
No street-address fields are fetched or committed.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import os
import time
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd
import requests

try:
    from src import metrics
except ImportError:  # running as `python src/data_pipeline.py`
    import metrics  # type: ignore[no-redef]

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
RAW = DATA / "raw"
PROCESSED = DATA / "processed"

ENDPOINT = "https://data.cityofnewyork.us/resource/{dataset}.json"
USER_AGENT = "day48-emergency-service-coverage-analyzer/1.0 (portfolio project)"
FACTYPES = [
    "FIREHOUSE",
    "AMBULANCE STATION",
    "EMERGENCY MEDICAL STATION",
    "EMERGENCY MEDICL STN",
]
STATION_FIELDS = [
    "uid",
    "facname",
    "factype",
    "facsubgrp",
    "boro",
    "zipcode",
    "latitude",
    "longitude",
    "nta2020",
    "opabbrev",
    "opname",
]
AREA_FIELDS = ["modzcta", "label", "zcta", "pop_est", "the_geom"]
EXCLUDED_FIELDS = ["address", "addressnum", "streetname", "capacity"]
# Sanity bbox: S3 coordinate ranges from the brief (lat
# 40.512739-40.893028, lon -74.238950--73.716081) widened by 0.01
# degrees (~1 km) per side. The exact S3 range excludes a real FacDB
# station at lat 40.893045 (1.9 m beyond the S3 maximum; the brief
# notes ~9 m geocoding-vintage differences between S1 and S3), so the
# exact range cannot be a hard assertion on S1 coordinates. The widened
# box still catches gross errors (swapped lat/lon, null island);
# coordinates are reported, never clipped.
NYC_BBOX = (40.502739, 40.903028, -74.248950, -73.706081)  # lat lo/hi, lon lo/hi
PROBE_EXPECTED = {
    "superset": 285,
    "fire": 219,
    "ems": 35,
    "areas": 178,
    "pop_total": 8_443_636,
}
GEOMETRY_GZ_MAX_BYTES = 950_000


def build_queries() -> list[dict[str, Any]]:
    """The six frozen Socrata requests (plan.md section 3)."""
    where = "factype in(" + ",".join(f"'{f}'" for f in FACTYPES) + ")"
    return [
        {
            "name": "s1_station_count",
            "dataset": "ji82-xba5",
            "params": {"$select": "count(*)", "$where": where, "$limit": "50000"},
        },
        {
            "name": "s1_station_rows",
            "dataset": "ji82-xba5",
            "params": {
                "$select": ",".join(STATION_FIELDS),
                "$where": where,
                "$order": "uid ASC",
                "$limit": "50000",
            },
        },
        {
            "name": "s2_area_count",
            "dataset": "pri4-ifjk",
            "params": {"$select": "count(*)", "$limit": "50000"},
        },
        {
            "name": "s2_area_rows",
            "dataset": "pri4-ifjk",
            "params": {
                "$select": ",".join(AREA_FIELDS),
                "$order": "modzcta ASC",
                "$limit": "50000",
            },
        },
        {
            "name": "s3_fdny_borough_counts",
            "dataset": "hc8x-tcnd",
            "params": {
                "$select": "borough,count(*) as n",
                "$group": "borough",
                "$order": "borough ASC",
                "$limit": "50000",
            },
        },
        {
            "name": "s3_fdny_count",
            "dataset": "hc8x-tcnd",
            "params": {"$select": "count(*)", "$limit": "50000"},
        },
    ]


def fetch_json(
    session: requests.Session, dataset: str, params: dict[str, str]
) -> list[dict[str, Any]]:
    """GET one Socrata query; retry 429/5xx up to 3 times (1/2/4 s)."""
    url = ENDPOINT.format(dataset=dataset)
    last_error: Exception | None = None
    for attempt, backoff in enumerate([1.0, 2.0, 4.0, 0.0]):
        try:
            response = session.get(url, params=params, timeout=30)
            if response.status_code == 429 or response.status_code >= 500:
                last_error = requests.HTTPError(
                    f"HTTP {response.status_code} for {dataset}"
                )
            else:
                response.raise_for_status()
                result: list[dict[str, Any]] = response.json()
                return result
        except requests.RequestException as error:
            last_error = error
        if attempt < 3:
            time.sleep(backoff)
    raise RuntimeError(f"fetch failed for {dataset}: {last_error}")


def build_records(
    rows: list[dict[str, Any]], schema: list[str]
) -> list[dict[str, Any]]:
    """Build records against a fixed schema (null fields are omitted
    from Socrata JSON rows, so missing keys become None)."""
    return [{field: row.get(field) for field in schema} for row in rows]


def classify_layer(factype: str) -> str:
    """Map a FacDB factype to fire / ems / excluded (frozen)."""
    if factype == "FIREHOUSE":
        return "fire"
    if factype == "AMBULANCE STATION":
        return "ems"
    if factype in ("EMERGENCY MEDICAL STATION", "EMERGENCY MEDICL STN"):
        return "excluded"
    raise ValueError(f"unexpected factype: {factype!r}")


def geometry_branch(gz_bytes: int) -> str:
    """Branch A commits the geometry cache; B records its hash only."""
    return "A" if gz_bytes < GEOMETRY_GZ_MAX_BYTES else "B"


def assert_count_match(fetched: int, counted: int, label: str) -> None:
    if fetched != counted:
        raise ValueError(f"{label}: fetched {fetched} rows, count(*) {counted}")


def assert_distinct(values: list[Any], label: str) -> None:
    if any(v is None or str(v) == "" for v in values):
        raise ValueError(f"{label}: null/empty key present")
    if len(set(values)) != len(values):
        raise ValueError(f"{label}: duplicate keys present")


def assert_in_bbox(lat: float, lon: float, label: str) -> None:
    lat_lo, lat_hi, lon_lo, lon_hi = NYC_BBOX
    if not (lat_lo <= lat <= lat_hi and lon_lo <= lon <= lon_hi):
        raise ValueError(f"{label}: ({lat}, {lon}) outside NYC sanity bbox")


def parse_population(value: Any, label: str) -> int:
    number = float(value)
    if number < 0 or number != int(number):
        raise ValueError(f"{label}: pop_est {value!r} is not a non-negative integer")
    return int(number)


def prepare_stations(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Validate and normalise station records (text keys, 6-dp coords)."""
    records = build_records(rows, STATION_FIELDS)
    assert_distinct([r["uid"] for r in records], "station uid")
    prepared: list[dict[str, Any]] = []
    for record in records:
        if record["latitude"] is None or record["longitude"] is None:
            raise ValueError(f"station {record['uid']}: missing coordinates")
        lat = round(float(record["latitude"]), 6)
        lon = round(float(record["longitude"]), 6)
        assert_in_bbox(lat, lon, f"station {record['uid']}")
        prepared.append(
            {
                "uid": str(record["uid"]),
                "facname": record["facname"],
                "factype": record["factype"],
                "facsubgrp": record["facsubgrp"],
                "boro": record["boro"],
                "zipcode": (
                    None if record["zipcode"] is None else str(record["zipcode"])
                ),
                "latitude": lat,
                "longitude": lon,
                "nta2020": record["nta2020"],
                "opabbrev": record["opabbrev"],
                "opname": record["opname"],
                "layer": classify_layer(str(record["factype"])),
            }
        )
    prepared.sort(key=lambda r: r["uid"])
    for layer in metrics.LAYERS:
        if not any(r["layer"] == layer for r in prepared):
            raise ValueError(f"station layer {layer} is empty")
    return prepared


def prepare_areas(
    rows: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[tuple[str, dict[str, Any]]], list[str]]:
    """Validate areas; compute rounded centroids + outside flags.

    Returns (area records, sorted (modzcta, geometry) pairs,
    degenerate-centroid modzcta list).
    """
    records = build_records(rows, AREA_FIELDS)
    assert_distinct([r["modzcta"] for r in records], "modzcta")
    if len(records) < 100:
        raise ValueError(f"only {len(records)} MODZCTA areas (floor is 100)")
    areas: list[dict[str, Any]] = []
    geometries: list[tuple[str, dict[str, Any]]] = []
    degenerate: list[str] = []
    for record in sorted(records, key=lambda r: str(r["modzcta"])):
        modzcta = str(record["modzcta"])
        geometry = record["the_geom"]
        if not isinstance(geometry, dict):
            raise TypeError(f"area {modzcta}: missing the_geom")
        lat, lon, is_degenerate = metrics.multipolygon_centroid(geometry)
        centroid_lat = round(lat, 6)
        centroid_lon = round(lon, 6)
        assert_in_bbox(centroid_lat, centroid_lon, f"area {modzcta} centroid")
        if is_degenerate:
            degenerate.append(modzcta)
        areas.append(
            {
                "modzcta": modzcta,
                "label": record["label"],
                "zcta": None if record["zcta"] is None else str(record["zcta"]),
                "pop_est": parse_population(record["pop_est"], f"area {modzcta}"),
                "centroid_lat": centroid_lat,
                "centroid_lon": centroid_lon,
                "centroid_outside_polygon": metrics.centroid_outside_polygon(
                    geometry, centroid_lat, centroid_lon
                ),
            }
        )
        geometries.append((modzcta, geometry))
    return areas, geometries, degenerate


def fdny_validation_result(
    borough_rows: list[dict[str, Any]] | None,
    total: int | None,
    stations: list[dict[str, Any]],
    error: str | None = None,
) -> dict[str, Any]:
    """Compare S3 aggregates with the FacDB fire layer (never fatal)."""
    if borough_rows is None or total is None:
        return {
            "status": "unavailable",
            "total": None,
            "borough_counts": {},
            "match": None,
            "error": error,
        }
    borough_counts = {
        str(row["borough"]).upper(): int(row["n"]) for row in borough_rows
    }
    if sum(borough_counts.values()) != total:
        return {
            "status": "unavailable",
            "total": total,
            "borough_counts": borough_counts,
            "match": None,
            "error": "borough group sum != count(*)",
        }
    fire_boroughs = Counter(
        str(s["boro"]).upper() for s in stations if s["layer"] == "fire"
    )
    match = total == sum(fire_boroughs.values()) and dict(fire_boroughs) == (
        borough_counts
    )
    return {
        "status": "match" if match else "mismatch",
        "total": total,
        "borough_counts": borough_counts,
        "facdb_fire_borough_counts": dict(sorted(fire_boroughs.items())),
        "match": match,
        "error": None,
    }


def data_quality_rows(
    stations: list[dict[str, Any]],
    areas: list[dict[str, Any]],
    coverage: list[dict[str, Any]],
    validation: dict[str, Any],
    geometry_meta: dict[str, Any],
    degenerate: list[str],
) -> list[dict[str, str]]:
    """Data-quality panel rows in fixed check order (plan section 4)."""
    rows: list[dict[str, str]] = []

    def add(check: str, value: Any, detail: str = "") -> None:
        rows.append({"check": check, "value": str(value), "detail": detail})

    fire = [s for s in stations if s["layer"] == "fire"]
    ems = [s for s in stations if s["layer"] == "ems"]
    excluded = [s for s in stations if s["layer"] == "excluded"]
    total_population = sum(int(a["pop_est"]) for a in areas)
    add("superset_rows", len(stations), "all four factypes, auditable exclusion")
    add("fire_stations", len(fire), "FIREHOUSE, analysed as the fire layer")
    add("ems_stations", len(ems), "AMBULANCE STATION, analysed as the EMS layer")
    for factype in FACTYPES:
        members = [s for s in stations if s["factype"] == factype]
        operators = Counter(str(s["opabbrev"]) for s in members)
        detail = "; ".join(f"{op}={operators[op]}" for op in sorted(operators))
        add(f"factype_{factype}", len(members), f"operators: {detail}")
    add("excluded_total", len(excluded), "counted, never in a primary layer")
    add("areas", len(areas), "MODZCTAs")
    add("population_total", total_population, "2018 ACS pop_est sum")
    add(
        "fdny_validation_status",
        validation.get("status"),
        f"total={validation.get('total')}; "
        f"boroughs={validation.get('borough_counts')}; "
        f"error={validation.get('error')}",
    )
    marine = [s for s in stations if str(s["facname"]).strip().upper() == "MARINE 1"]
    add(
        "marine_1_present",
        bool(marine),
        "; ".join(
            f"uid={s['uid']} zipcode={s['zipcode']} nta2020={s['nta2020']}"
            for s in marine
        )
        or "not present in fetch",
    )
    add(
        "missing_zipcode_rows",
        sum(1 for s in stations if not s["zipcode"]),
        "; ".join(str(s["uid"]) for s in stations if not s["zipcode"]),
    )
    add(
        "missing_nta2020_rows",
        sum(1 for s in stations if not s["nta2020"]),
        "; ".join(str(s["uid"]) for s in stations if not s["nta2020"]),
    )
    zero_pop = [str(a["modzcta"]) for a in areas if int(a["pop_est"]) == 0]
    add("pop_est_zero_areas", len(zero_pop), "; ".join(zero_pop))
    outside = [str(a["modzcta"]) for a in areas if a["centroid_outside_polygon"]]
    add(
        "centroid_outside_polygon_areas",
        len(outside),
        "; ".join(outside),
    )
    add("degenerate_centroid_areas", len(degenerate), "; ".join(degenerate))
    for label, members in (
        ("fire", fire),
        ("ems", ems),
        ("superset", stations),
    ):
        groups = metrics.duplicate_coordinate_groups(members)
        add(
            f"duplicate_coordinate_groups_{label}",
            len(groups),
            "; ".join(f"{lat},{lon}:{'/'.join(uids)}" for (lat, lon), uids in groups),
        )
    for layer in metrics.LAYERS:
        ties = [str(a["modzcta"]) for a in coverage if a[f"{layer}_exact_tie"]]
        add(
            f"exact_nearest_ties_{layer}",
            len(ties),
            "lowest uid wins; " + "; ".join(ties),
        )
    add("geometry_branch", geometry_meta.get("branch"), "A=cache committed")
    add(
        "simplification_tolerance_degrees",
        geometry_meta.get("simplification_tolerance_degrees"),
        "display polygons only",
    )
    add("geometry_vertices_before", geometry_meta.get("vertices_before"))
    add("geometry_vertices_after", geometry_meta.get("vertices_after"))
    actual = {
        "superset": len(stations),
        "fire": len(fire),
        "ems": len(ems),
        "areas": len(areas),
        "pop_total": total_population,
    }
    add(
        "probe_expected_vs_actual",
        "match" if actual == PROBE_EXPECTED else "differs",
        "; ".join(
            f"{key}: expected {PROBE_EXPECTED[key]}, actual {actual[key]}"
            for key in sorted(PROBE_EXPECTED)
        ),
    )
    return rows


def build_processed(
    stations: list[dict[str, Any]],
    areas: list[dict[str, Any]],
    validation: dict[str, Any],
    geometry_meta: dict[str, Any],
    degenerate: list[str],
) -> dict[str, pd.DataFrame]:
    """All processed tables from validated records (pure, offline-safe)."""
    total_population = sum(int(a["pop_est"]) for a in areas)
    coverage = metrics.compute_area_coverage(areas, stations)
    assigned = metrics.assigned_population_rows(coverage, stations, total_population)
    coverage_columns = [
        "modzcta",
        "label",
        "pop_est",
        "centroid_lat",
        "centroid_lon",
        "centroid_outside_polygon",
    ]
    for layer in metrics.LAYERS:
        coverage_columns += [
            f"{layer}_nearest_km",
            f"{layer}_nearest_station_uid",
            f"{layer}_nearest_station_name",
            f"{layer}_second_nearest_km",
            f"{layer}_stations_within_1km",
            f"{layer}_stations_within_2km",
            f"{layer}_band",
        ]
    return {
        "area_coverage.csv": pd.DataFrame(coverage, columns=coverage_columns),
        "station_assigned_population.csv": pd.DataFrame(assigned),
        "band_summary.csv": pd.DataFrame(
            metrics.band_summary_rows(coverage, total_population)
        ),
        "layer_summary.csv": pd.DataFrame(
            metrics.layer_summary_rows(coverage, stations, assigned, total_population)
        ),
        "borough_summary.csv": pd.DataFrame(
            metrics.borough_summary_rows(coverage, stations, total_population)
        ),
        "redundancy_summary.csv": pd.DataFrame(
            metrics.redundancy_summary_rows(coverage, total_population)
        ),
        "sensitivity_summary.csv": pd.DataFrame(
            metrics.sensitivity_rows(areas, stations, total_population)
        ),
        "data_quality.csv": pd.DataFrame(
            data_quality_rows(
                stations, areas, coverage, validation, geometry_meta, degenerate
            )
        ),
    }


def write_csv(frame: pd.DataFrame, path: Path) -> None:
    frame.to_csv(path, index=False, float_format="%.6f", lineterminator="\n")


def stations_frame(stations: list[dict[str, Any]]) -> pd.DataFrame:
    rows = [{field: s[field] for field in STATION_FIELDS} for s in stations]
    return pd.DataFrame(rows, columns=STATION_FIELDS)


def areas_frame(areas: list[dict[str, Any]]) -> pd.DataFrame:
    columns = [
        "modzcta",
        "label",
        "zcta",
        "pop_est",
        "centroid_lat",
        "centroid_lon",
        "centroid_outside_polygon",
    ]
    rows = []
    for area in areas:
        row = {column: area[column] for column in columns}
        row["centroid_outside_polygon"] = (
            "true" if area["centroid_outside_polygon"] else "false"
        )
        rows.append(row)
    return pd.DataFrame(rows, columns=columns)


def coverage_bool_strings(frame: pd.DataFrame) -> pd.DataFrame:
    result = frame.copy()
    result["centroid_outside_polygon"] = [
        "true" if bool(value) else "false"
        for value in result["centroid_outside_polygon"]
    ]
    return result


def write_processed(frames: dict[str, pd.DataFrame], processed_dir: Path) -> None:
    processed_dir.mkdir(parents=True, exist_ok=True)
    for name, frame in frames.items():
        if name == "area_coverage.csv":
            frame = coverage_bool_strings(frame)
        write_csv(frame, processed_dir / name)


def geometry_cache_bytes(
    geometries: list[tuple[str, dict[str, Any]]],
) -> tuple[bytes, bytes]:
    """(raw compact JSON bytes, gzip bytes with mtime=0)."""
    payload = [
        {"modzcta": modzcta, "the_geom": geometry} for modzcta, geometry in geometries
    ]
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()
    return raw, gzip.compress(raw, mtime=0)


def run_live() -> dict[str, Any]:
    """Six-request live fetch, then write raw + processed + provenance."""
    queries = build_queries()
    session = requests.Session()
    headers = {"User-Agent": USER_AGENT}
    token = os.environ.get("SOCRATA_APP_TOKEN")
    if token:
        headers["X-App-Token"] = token
    session.headers.update(headers)

    def run_query(index: int) -> list[dict[str, Any]]:
        query = queries[index]
        return fetch_json(session, str(query["dataset"]), dict(query["params"]))

    station_count = int(run_query(0)[0]["count"])
    station_rows = run_query(1)
    assert_count_match(len(station_rows), station_count, "S1 stations")
    area_count = int(run_query(2)[0]["count"])
    area_rows = run_query(3)
    assert_count_match(len(area_rows), area_count, "S2 areas")
    stations = prepare_stations(station_rows)
    areas, geometries, degenerate = prepare_areas(area_rows)

    validation: dict[str, Any]
    fdny_rows: list[dict[str, Any]] = []
    try:
        borough_rows = run_query(4)
        fdny_total = int(run_query(5)[0]["count"])
        validation = fdny_validation_result(borough_rows, fdny_total, stations)
        if validation["status"] != "unavailable":
            fdny_rows = sorted(
                (
                    {"borough": row["borough"], "n": int(row["n"])}
                    for row in borough_rows
                ),
                key=lambda r: str(r["borough"]),
            )
    except Exception as error:  # noqa: BLE001 - S3 validation only, never fatal
        validation = fdny_validation_result(None, None, stations, str(error))

    raw_geometry, gz_geometry = geometry_cache_bytes(geometries)
    branch = geometry_branch(len(gz_geometry))
    geojson_bytes, tolerance, vertices_before, vertices_after = (
        metrics.build_simplified_geojson(geometries)
    )
    geometry_meta: dict[str, Any] = {
        "branch": branch,
        "raw_json_bytes": len(raw_geometry),
        "gz_bytes": len(gz_geometry),
        "sha256": hashlib.sha256(gz_geometry).hexdigest(),
        "simplification_tolerance_degrees": tolerance,
        "simplified_geojson_bytes": len(geojson_bytes),
        "vertices_before": vertices_before,
        "vertices_after": vertices_after,
    }
    frames = build_processed(stations, areas, validation, geometry_meta, degenerate)

    RAW.mkdir(parents=True, exist_ok=True)
    write_csv(stations_frame(stations), RAW / "stations_superset.csv")
    write_csv(areas_frame(areas), RAW / "modzcta_areas.csv")
    write_csv(
        pd.DataFrame(fdny_rows, columns=["borough", "n"]),
        RAW / "fdny_validation.csv",
    )
    cache_path = RAW / "modzcta_geometry.json.gz"
    if branch == "A":
        cache_path.write_bytes(gz_geometry)
    elif cache_path.exists():
        cache_path.unlink()
    write_processed(frames, PROCESSED)
    (PROCESSED / "modzcta_simplified.geojson").write_bytes(geojson_bytes)

    total_population = sum(int(a["pop_est"]) for a in areas)
    counts = {
        "superset": len(stations),
        "fire": sum(1 for s in stations if s["layer"] == "fire"),
        "ems": sum(1 for s in stations if s["layer"] == "ems"),
        "excluded_by_factype": dict(
            sorted(
                Counter(
                    str(s["factype"]) for s in stations if s["layer"] == "excluded"
                ).items()
            )
        ),
        "areas": len(areas),
        "pop_total": total_population,
        "probe_expected": PROBE_EXPECTED,
    }
    source = {
        "datasets": [
            {
                "name": "Facilities Database (DCP FacDB)",
                "id": "ji82-xba5",
                "endpoint": ENDPOINT.format(dataset="ji82-xba5"),
                "attribution": "NYC Department of City Planning via NYC Open Data",
                "vintage": "listed Jul 2026",
            },
            {
                "name": "Modified Zip Code Tabulation Areas (DOHMH)",
                "id": "pri4-ifjk",
                "endpoint": ENDPOINT.format(dataset="pri4-ifjk"),
                "attribution": "NYC Department of Health and Mental Hygiene "
                "via NYC Open Data",
                "vintage": "2018 ACS 5-year population, 2010 ZCTA boundaries",
            },
            {
                "name": "FDNY Firehouse Listing",
                "id": "hc8x-tcnd",
                "endpoint": ENDPOINT.format(dataset="hc8x-tcnd"),
                "attribution": "FDNY via NYC Open Data (validation only)",
                "vintage": "Apr 2022",
            },
        ],
        "fetched_at_utc": datetime.now(UTC).isoformat(),
        "queries": queries,
        "counts": counts,
        "fdny_validation": validation,
        "geometry": geometry_meta,
        "centroid_method": {
            "formula": "area-weighted shoelace centroid, outer rings "
            "+|area|, holes -|area|, equirectangular projection",
            "reference_latitude_degrees": metrics.REFERENCE_LATITUDE_DEG,
            "rounding": "centroid rounded to 6 dp; rounded value is the "
            "canonical metric input live and offline",
        },
        "fields_fetched": {"stations": STATION_FIELDS, "areas": AREA_FIELDS},
        "fields_committed": {
            "stations": STATION_FIELDS,
            "areas": [
                "modzcta",
                "label",
                "zcta",
                "pop_est",
                "centroid_lat",
                "centroid_lon",
                "centroid_outside_polygon",
            ],
        },
        "fields_excluded": EXCLUDED_FIELDS
        + ["S3 rows (aggregates only, never committed)"],
        "synthetic": False,
        "licence_note": "NYC Open Data under Local Law 11 of 2012; "
        "metadata licence is null by portal design; attribute name, "
        "dataset ID and access date.",
        "known_drift_note": "FacDB updates every six months; a re-fetch "
        "will not byte-match the committed cache. --offline reproduces "
        "every processed figure from the cache.",
    }
    (DATA / "data_source.json").write_text(
        json.dumps(source, indent=2, sort_keys=True) + "\n"
    )
    return {"counts": counts, "validation": validation, "geometry": geometry_meta}


def _read_text_csv(path: Path) -> list[dict[str, Any]]:
    frame = pd.read_csv(path, dtype=str, keep_default_na=False)
    records: list[dict[str, Any]] = frame.to_dict("records")
    return records


def load_cached(
    data_dir: Path,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    """Load stations/areas/validation from the committed raw cache."""
    raw = data_dir / "raw"
    station_rows = _read_text_csv(raw / "stations_superset.csv")
    stations: list[dict[str, Any]] = []
    for row in station_rows:
        record: dict[str, Any] = {
            field: (row[field] if row[field] != "" else None)
            for field in STATION_FIELDS
        }
        record["latitude"] = round(float(row["latitude"]), 6)
        record["longitude"] = round(float(row["longitude"]), 6)
        record["layer"] = classify_layer(str(record["factype"]))
        stations.append(record)
    stations.sort(key=lambda r: r["uid"])
    areas: list[dict[str, Any]] = []
    for row in _read_text_csv(raw / "modzcta_areas.csv"):
        areas.append(
            {
                "modzcta": row["modzcta"],
                "label": row["label"],
                "zcta": row["zcta"] or None,
                "pop_est": int(row["pop_est"]),
                "centroid_lat": round(float(row["centroid_lat"]), 6),
                "centroid_lon": round(float(row["centroid_lon"]), 6),
                "centroid_outside_polygon": row["centroid_outside_polygon"] == "true",
            }
        )
    areas.sort(key=lambda r: r["modzcta"])
    source = json.loads((data_dir / "data_source.json").read_text())
    validation: dict[str, Any] = source["fdny_validation"]
    return stations, areas, validation


def run_offline(data_dir: Path = DATA) -> dict[str, Any]:
    """Rebuild processed output from cache; no network, raw untouched."""
    stations, areas, validation = load_cached(data_dir)
    source = json.loads((data_dir / "data_source.json").read_text())
    geometry_meta: dict[str, Any] = dict(source["geometry"])
    cache_path = data_dir / "raw" / "modzcta_geometry.json.gz"
    degenerate: list[str] = []
    geojson_bytes: bytes | None = None
    if cache_path.exists():
        payload = json.loads(gzip.decompress(cache_path.read_bytes()))
        geometries = [
            (str(item["modzcta"]), item["the_geom"])
            for item in sorted(payload, key=lambda i: str(i["modzcta"]))
        ]
        committed = {str(a["modzcta"]): a for a in areas}
        for modzcta, geometry in geometries:
            lat, lon, is_degenerate = metrics.multipolygon_centroid(geometry)
            if is_degenerate:
                degenerate.append(modzcta)
            area = committed[modzcta]
            if (round(lat, 6), round(lon, 6)) != (
                area["centroid_lat"],
                area["centroid_lon"],
            ):
                raise ValueError(f"centroid mismatch for {modzcta}")
            outside = metrics.centroid_outside_polygon(
                geometry, area["centroid_lat"], area["centroid_lon"]
            )
            if outside != area["centroid_outside_polygon"]:
                raise ValueError(f"centroid-outside mismatch for {modzcta}")
        geojson_bytes, tolerance, vertices_before, vertices_after = (
            metrics.build_simplified_geojson(geometries)
        )
        if tolerance != geometry_meta["simplification_tolerance_degrees"]:
            raise ValueError("simplification tolerance drifted offline")
        geometry_meta["vertices_before"] = vertices_before
        geometry_meta["vertices_after"] = vertices_after
    else:
        # Branch B: simplified GeoJSON is retained as committed; the
        # degenerate list is recovered from the committed DQ panel.
        dq_path = data_dir / "processed" / "data_quality.csv"
        if dq_path.exists():
            for row in _read_text_csv(dq_path):
                if row["check"] == "degenerate_centroid_areas" and row["detail"]:
                    degenerate = row["detail"].split("; ")
    frames = build_processed(stations, areas, validation, geometry_meta, degenerate)
    processed_dir = data_dir / "processed"
    write_processed(frames, processed_dir)
    if geojson_bytes is not None:
        (processed_dir / "modzcta_simplified.geojson").write_bytes(geojson_bytes)
    return {"areas": len(areas), "stations": len(stations)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--offline",
        action="store_true",
        help="rebuild processed output from the committed raw cache",
    )
    args = parser.parse_args()
    result = run_offline() if args.offline else run_live()
    print(json.dumps(result, indent=2, sort_keys=True, default=str))


if __name__ == "__main__":
    main()
