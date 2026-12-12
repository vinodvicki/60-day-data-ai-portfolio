"""Day 35 — Hotel Reservation Cancellation Predictor: data pipeline.

Downloads the Hotel Booking Demand data (Antonio, de Almeida & Nunes 2019,
CC BY 4.0) via the TidyTuesday mirror, asserts the documented anchors,
writes a committed slim gzip extract split by arrival year, then computes
every processed output FROM THE SLIM EXTRACT RE-READ FROM DISK, so live and
offline builds are identical by construction.

Leakage discipline (plan section 2): ``country`` / ``agent`` / ``company``
(fairness/identity) and ``assigned_room_type`` (post-arrival) are dropped
from the slim extract; ``reservation_status`` is kept for the
Canceled-vs-No-Show audit only and can never be a feature (allow-list in
src/features.py, test-enforced).

CLI:
    python src/data_pipeline.py              # live download -> slim -> CSVs
    python src/data_pipeline.py --offline    # rebuild from committed slim
    python src/data_pipeline.py --use-cache  # alias of --offline
    python src/data_pipeline.py --synthetic  # labelled fallback, seed 42
        (refuses to clobber live outputs unless --output-dir is given)
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import requests

try:
    from src import features, model, sql_queries
except ImportError:  # pragma: no cover - direct script execution
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from src import features, model, sql_queries

SOURCE_URL: str = (
    "https://raw.githubusercontent.com/rfordatascience/tidytuesday/main/"
    "data/2020/2020-02-11/hotels.csv"
)
EXPECTED_ROWS: int = 119_390
EXPECTED_COLS: int = 32
EXPECTED_BY_HOTEL: dict[str, int] = {"Resort Hotel": 40_060, "City Hotel": 79_330}
EXPECTED_CANCELED_TOTAL: int = 44_224
EXPECTED_STATUS: dict[str, int] = {
    "Check-Out": 75_166,
    "Canceled": 43_017,
    "No-Show": 1_207,
}
MONTHS: dict[str, int] = {
    name: i + 1
    for i, name in enumerate(
        [
            "January",
            "February",
            "March",
            "April",
            "May",
            "June",
            "July",
            "August",
            "September",
            "October",
            "November",
            "December",
        ]
    )
}
SLIM_COLUMNS: list[str] = [
    "booking_id",
    "hotel",
    "is_canceled",
    "lead_time",
    "arrival_date",
    "stays_in_weekend_nights",
    "stays_in_week_nights",
    "adults",
    "children",
    "babies",
    "meal",
    "market_segment",
    "distribution_channel",
    "is_repeated_guest",
    "previous_cancellations",
    "previous_bookings_not_canceled",
    "reserved_room_type",
    "booking_changes",
    "deposit_type",
    "days_in_waiting_list",
    "customer_type",
    "adr",
    "required_car_parking_spaces",
    "total_of_special_requests",
    "reservation_status",
]
DROPPED_COLUMNS: list[str] = [
    "arrival_date_year",
    "arrival_date_month",
    "arrival_date_week_number",
    "arrival_date_day_of_month",
    "country",
    "agent",
    "company",
    "assigned_room_type",
    "reservation_status_date",
]
ROOT: Path = Path(__file__).resolve().parents[1]


def fetch_live(retries: int = 3) -> bytes:
    """Download the raw CSV with backoff; raise after ``retries`` attempts."""
    last_error: Exception | None = None
    for attempt in range(retries):
        try:
            response = requests.get(SOURCE_URL, timeout=120)
            response.raise_for_status()
            return response.content
        except requests.RequestException as error:  # pragma: no cover - network
            last_error = error
            time.sleep(2**attempt)
    raise RuntimeError(f"live fetch failed after {retries} attempts: {last_error}")


def assert_anchors(frame: pd.DataFrame) -> None:
    """Assert the documented dataset anchors (research brief section 1)."""
    assert len(frame) == EXPECTED_ROWS, f"rows {len(frame)} != {EXPECTED_ROWS}"
    assert frame.shape[1] == EXPECTED_COLS, f"cols {frame.shape[1]}"
    by_hotel = frame["hotel"].value_counts().to_dict()
    assert by_hotel == EXPECTED_BY_HOTEL, f"by hotel {by_hotel}"
    canceled = int(frame["is_canceled"].sum())
    assert canceled == EXPECTED_CANCELED_TOTAL, f"is_canceled {canceled}"
    status = frame["reservation_status"].value_counts().to_dict()
    assert status == EXPECTED_STATUS, f"status {status}"


def to_slim(frame: pd.DataFrame) -> pd.DataFrame:
    """Build the committed slim extract (leakage/fairness drops applied)."""
    out = frame.copy()
    out["arrival_date"] = pd.to_datetime(
        {
            "year": out["arrival_date_year"],
            "month": out["arrival_date_month"].map(MONTHS),
            "day": out["arrival_date_day_of_month"],
        }
    ).dt.date.astype(str)
    out.insert(0, "booking_id", range(1, len(out) + 1))
    return out[SLIM_COLUMNS]


def _write_gzip_csv(frame: pd.DataFrame, path: Path) -> dict[str, Any]:
    buffer = io.BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=buffer, mtime=0) as gz:
        gz.write(frame.to_csv(index=False).encode("utf-8"))
    payload = buffer.getvalue()
    path.write_bytes(payload)
    return {
        "name": path.name,
        "rows": len(frame),
        "bytes": len(payload),
        "sha256": hashlib.sha256(payload).hexdigest(),
    }


def write_slim_parts(slim: pd.DataFrame, raw_dir: Path) -> list[dict[str, Any]]:
    """Write slim gzip parts split by arrival year (deterministic bytes)."""
    raw_dir.mkdir(parents=True, exist_ok=True)
    years = pd.to_datetime(slim["arrival_date"]).dt.year
    parts = []
    for year in sorted(years.unique()):
        part = slim[years == year]
        parts.append(
            _write_gzip_csv(part, raw_dir / f"bookings_slim_{int(year)}.csv.gz")
        )
    return parts


def read_slim(raw_dir: Path) -> pd.DataFrame:
    """Read the committed slim parts back from disk (offline source)."""
    paths = sorted(raw_dir.glob("bookings_slim_*.csv.gz"))
    if not paths:
        raise FileNotFoundError(f"no slim parts in {raw_dir}")
    return pd.concat([pd.read_csv(path) for path in paths], ignore_index=True)


def _round(frame: pd.DataFrame) -> pd.DataFrame:
    out = frame.copy()
    for column in out.select_dtypes(include=["float"]).columns:
        out[column] = out[column].round(6)
    return out


def build_processed(slim: pd.DataFrame, processed_dir: Path) -> dict[str, Any]:
    """Compute every processed CSV from the slim frame; return key results."""
    processed_dir.mkdir(parents=True, exist_ok=True)
    featured = features.add_features(slim)
    train, test = model.split_temporal(featured)
    y_test = test[features.TARGET].to_numpy()
    train_prevalence = float(train[features.TARGET].mean())

    fitted = model.fit_models(train)
    fitted_booking = model.fit_models(train, booking_time=True)

    metric_rows: list[dict[str, object]] = [
        model.metric_row(
            "prevalence_baseline",
            "test_2017_jan_aug",
            y_test,
            np.full(len(y_test), train_prevalence),
        )
    ]
    confusion_rows: list[dict[str, object]] = []
    calibration_parts: list[pd.DataFrame] = []
    risks: dict[str, np.ndarray] = {}
    for name, fitted_model in fitted.items():
        risk = fitted_model.predict_risk(test)
        risks[name] = risk
        metric_rows.append(model.metric_row(name, "test_2017_jan_aug", y_test, risk))
        confusion_rows.append(
            model.confusion_row(
                name, "frozen_validation_f1", fitted_model.threshold, y_test, risk
            )
        )
        confusion_rows.append(
            model.confusion_row(name, "fixed_0.50", 0.5, y_test, risk)
        )
        calibration_parts.append(model.calibration_table(name, y_test, risk))
    for name, fitted_model in fitted_booking.items():
        risk = fitted_model.predict_risk(test)
        metric_rows.append(
            model.metric_row(f"{name}_booking_time", "test_2017_jan_aug", y_test, risk)
        )

    metrics = pd.DataFrame(metric_rows)
    headline = str(
        metrics[metrics["model"].isin(list(fitted))]
        .sort_values("roc_auc", ascending=False)
        .iloc[0]["model"]
    )
    headline_risk = risks[headline]

    outputs: dict[str, pd.DataFrame] = {
        "model_metrics.csv": metrics,
        "calibration_deciles.csv": pd.concat(calibration_parts, ignore_index=True),
        "confusion_thresholds.csv": pd.DataFrame(confusion_rows),
        "risk_tiers.csv": model.risk_tier_table(headline, y_test, headline_risk),
        "segment_performance.csv": model.segment_table(headline, test, headline_risk),
        "feature_importance.csv": model.permutation_importance_table(
            fitted["hist_gradient_boosting"], test
        ),
        "logistic_coefficients.csv": model.logistic_coefficients(
            fitted["logistic_regression"]
        ),
        "cancellation_rates.csv": sql_queries.cancellation_rates_sql(featured),
        "cleaning_audit.csv": features.cleaning_audit(slim),
    }

    daily = featured.copy()
    daily["period"] = np.where(
        pd.to_datetime(daily["arrival_date"]) >= model.TRAIN_END,
        "test",
        "train",
    )
    daily["predicted_risk"] = np.nan
    daily.loc[daily["period"] == "test", "predicted_risk"] = headline_risk
    fact = (
        daily.groupby(["arrival_date", "hotel", "period"], sort=True)
        .agg(
            bookings=("is_canceled", "size"),
            did_not_stay=("is_canceled", "sum"),
            mean_predicted_risk=("predicted_risk", "mean"),
        )
        .reset_index()
    )
    fact["observed_rate"] = fact["did_not_stay"] / fact["bookings"]
    outputs["powerbi_fact_risk_daily.csv"] = fact

    for filename, table in outputs.items():
        _round(table).to_csv(processed_dir / filename, index=False)

    return {
        "headline_model": headline,
        "train_n": len(train),
        "test_n": len(test),
        "train_prevalence": train_prevalence,
        "test_prevalence": float(np.mean(y_test)),
        "thresholds": {n: m.threshold for n, m in fitted.items()},
        "metrics": metrics,
    }


def synthetic_slim(seed: int = 42, rows: int = 4000) -> pd.DataFrame:
    """Labelled synthetic fallback with the slim schema (never findings)."""
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2015-07-01", "2017-08-31", freq="D")
    lead = rng.integers(0, 365, rows)
    risk = 1.0 / (1.0 + np.exp(-(-1.2 + lead / 180.0)))
    canceled = (rng.random(rows) < risk).astype(int)
    frame = pd.DataFrame(
        {
            "booking_id": range(1, rows + 1),
            "hotel": rng.choice(["Resort Hotel", "City Hotel"], rows),
            "is_canceled": canceled,
            "lead_time": lead,
            "arrival_date": rng.choice(dates, rows).astype(str),
            "stays_in_weekend_nights": rng.integers(0, 3, rows),
            "stays_in_week_nights": rng.integers(0, 6, rows),
            "adults": rng.integers(1, 4, rows),
            "children": rng.integers(0, 2, rows).astype(float),
            "babies": np.zeros(rows, dtype=int),
            "meal": rng.choice(["BB", "HB", "SC"], rows),
            "market_segment": rng.choice(["Online TA", "Direct", "Groups"], rows),
            "distribution_channel": rng.choice(["TA/TO", "Direct"], rows),
            "is_repeated_guest": rng.integers(0, 2, rows),
            "previous_cancellations": np.zeros(rows, dtype=int),
            "previous_bookings_not_canceled": np.zeros(rows, dtype=int),
            "reserved_room_type": rng.choice(["A", "B", "C"], rows),
            "booking_changes": rng.integers(0, 3, rows),
            "deposit_type": rng.choice(["No Deposit", "Non Refund"], rows),
            "days_in_waiting_list": np.zeros(rows, dtype=int),
            "customer_type": rng.choice(["Transient", "Group"], rows),
            "adr": rng.normal(100, 30, rows).round(2),
            "required_car_parking_spaces": np.zeros(rows, dtype=int),
            "total_of_special_requests": rng.integers(0, 3, rows),
            "reservation_status": np.where(canceled == 1, "Canceled", "Check-Out"),
        }
    )
    return frame[SLIM_COLUMNS]


def main(argv: list[str] | None = None) -> int:
    """CLI entry point (live / offline / synthetic)."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--use-cache", action="store_true")
    parser.add_argument("--synthetic", action="store_true")
    parser.add_argument("--output-dir", type=Path, default=None)
    args = parser.parse_args(argv)
    root = args.output_dir or ROOT
    raw_dir = root / "data" / "raw"
    processed_dir = root / "data" / "processed"
    data_dir = root / "data"
    data_dir.mkdir(parents=True, exist_ok=True)

    source_info: dict[str, Any] = {
        "source": "Hotel Booking Demand (Antonio, de Almeida & Nunes 2019)",
        "source_url": SOURCE_URL,
        "attribution": (
            "Data: Antonio, N., de Almeida, A. & Nunes, L. (2019). Hotel "
            "booking demand datasets. Data in Brief, 22, 41-49. "
            "DOI 10.1016/j.dib.2018.11.126 (CC BY 4.0), via the TidyTuesday "
            "mirror (2020-02-11)."
        ),
        "access_date": "2026-12-12",
        "slim_columns": SLIM_COLUMNS,
        "dropped_columns": DROPPED_COLUMNS,
        "raw_data_decision": (
            "Raw hotels.csv is git-ignored by exact path and deleted from "
            "data/ before validate; committed slim gzip parts are the "
            "offline source of truth (plan section 3)."
        ),
    }

    if args.synthetic:
        if args.output_dir is None:
            raise SystemExit(
                "synthetic fallback refuses to clobber live outputs; "
                "pass --output-dir"
            )
        slim = synthetic_slim()
        parts = write_slim_parts(slim, raw_dir)
        source_info.update(
            {
                "synthetic": True,
                "seed": 42,
                "fallback_route": "synthetic",
                "rows": len(slim),
                "slim_parts": parts,
            }
        )
    elif args.offline or args.use_cache:
        slim = read_slim(raw_dir)
        existing = data_dir / "data_source.json"
        if existing.exists():
            source_info = json.loads(existing.read_text(encoding="utf-8"))
        source_info.setdefault("fallback_route", "offline_slim")
        source_info["last_rebuild"] = "offline_from_committed_slim"
    else:
        started = time.time()
        payload = fetch_live()
        raw_path = raw_dir / "hotels.csv"
        raw_dir.mkdir(parents=True, exist_ok=True)
        raw_path.write_bytes(payload)
        frame = pd.read_csv(io.BytesIO(payload), keep_default_na=True)
        assert_anchors(frame)
        slim = to_slim(frame)
        parts = write_slim_parts(slim, raw_dir)
        source_info.update(
            {
                "synthetic": False,
                "seed": None,
                "fallback_route": "live",
                "raw_bytes": len(payload),
                "raw_sha256": hashlib.sha256(payload).hexdigest(),
                "fetch": {
                    "mode": "live",
                    "attempts": 1,
                    "duration_seconds": round(time.time() - started, 2),
                },
                "rows": len(frame),
                "columns": int(frame.shape[1]),
                "rows_by_hotel": EXPECTED_BY_HOTEL,
                "anchors": {
                    "rows": EXPECTED_ROWS,
                    "columns": EXPECTED_COLS,
                    "is_canceled_total": EXPECTED_CANCELED_TOTAL,
                    "status_Check-Out": EXPECTED_STATUS["Check-Out"],
                    "status_Canceled": EXPECTED_STATUS["Canceled"],
                    "status_No-Show": EXPECTED_STATUS["No-Show"],
                },
                "arrival_window": ["2015-07-01", "2017-08-31"],
                "slim_parts": parts,
            }
        )

    slim = read_slim(raw_dir) if not args.synthetic else slim
    results = build_processed(slim, processed_dir)
    source_info["headline_model"] = results["headline_model"]
    source_info["train_n"] = results["train_n"]
    source_info["test_n"] = results["test_n"]
    (data_dir / "data_source.json").write_text(
        json.dumps(source_info, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(
        f"headline={results['headline_model']} train={results['train_n']} "
        f"test={results['test_n']}"
    )
    print(results["metrics"].to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
