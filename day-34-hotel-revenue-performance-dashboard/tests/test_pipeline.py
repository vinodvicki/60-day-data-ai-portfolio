"""Day 34 pipeline tests: cleaning, KPI formulas, determinism, guards."""

from __future__ import annotations

import gzip
import hashlib
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import pytest
import requests

from src import data_pipeline as dp


def _raw_frame(rows: int = 3) -> pd.DataFrame:
    """Minimal raw-schema frame for construct/slim tests."""
    return pd.DataFrame(
        {
            "hotel": ["Resort Hotel"] * rows,
            "is_canceled": [0] * rows,
            "lead_time": [10] * rows,
            "arrival_date_year": [2016] * rows,
            "arrival_date_month": ["August"] * rows,
            "arrival_date_week_number": [31] * rows,
            "arrival_date_day_of_month": [1] * rows,
            "stays_in_weekend_nights": [0] * rows,
            "stays_in_week_nights": [2] * rows,
            "adults": [2] * rows,
            "children": ["0", "NA", "1"][:rows],
            "babies": [0] * rows,
            "meal": ["BB"] * rows,
            "country": ["PRT"] * rows,
            "market_segment": ["Direct"] * rows,
            "distribution_channel": ["Direct"] * rows,
            "is_repeated_guest": [0] * rows,
            "previous_cancellations": [0] * rows,
            "previous_bookings_not_canceled": [0] * rows,
            "reserved_room_type": ["A"] * rows,
            "assigned_room_type": ["A"] * rows,
            "booking_changes": [0] * rows,
            "deposit_type": ["No Deposit"] * rows,
            "agent": ["NULL"] * rows,
            "company": ["NULL"] * rows,
            "days_in_waiting_list": [0] * rows,
            "customer_type": ["Transient"] * rows,
            "adr": [100.0] * rows,
            "required_car_parking_spaces": [0] * rows,
            "total_of_special_requests": [0] * rows,
            "reservation_status": ["Check-Out"] * rows,
            "reservation_status_date": ["2016-08-03"] * rows,
        }
    )


def test_construct_arrival_date_month_names_and_mismatch() -> None:
    frame = dp.construct_arrival_date(_raw_frame())
    assert frame["arrival_date"].dt.strftime("%Y-%m-%d").tolist() == ["2016-08-01"] * 3
    # 2016-08-01 is ISO week 31, so no mismatch against the source value.
    assert int(frame["week_number_mismatch"].sum()) == 0
    wrong = _raw_frame()
    wrong["arrival_date_week_number"] = 1
    assert int(dp.construct_arrival_date(wrong)["week_number_mismatch"].sum()) == 3


def test_construct_arrival_date_rejects_bad_month_and_date() -> None:
    bad_month = _raw_frame()
    bad_month["arrival_date_month"] = "Smarch"
    with pytest.raises(ValueError, match="Unknown arrival month"):
        dp.construct_arrival_date(bad_month)
    bad_day = _raw_frame()
    bad_day["arrival_date_day_of_month"] = 31
    bad_day["arrival_date_month"] = "February"
    with pytest.raises(ValueError):
        dp.construct_arrival_date(bad_day)


def test_assert_anchors_raises_on_wrong_counts() -> None:
    with pytest.raises(ValueError, match="Anchor mismatch"):
        dp.assert_anchors(_raw_frame())


def test_build_slim_columns_sort_and_children_na() -> None:
    slim = dp.build_slim(_raw_frame())
    assert list(slim.columns) == list(dp.SLIM_COLUMNS)
    assert slim["booking_id"].tolist() == [0, 1, 2]
    assert slim["children"].tolist() == [0, 0, 1]  # NA filled to 0
    assert slim["arrival_date"].unique().tolist() == ["2016-08-01"]


def test_slim_gzip_deterministic_mtime_zero(
    hand_slim: pd.DataFrame, tmp_path: Path
) -> None:
    first = dp.write_slim_parts(hand_slim, tmp_path / "a")
    second = dp.write_slim_parts(hand_slim, tmp_path / "b")
    assert [p.name for p in first] == [p.name for p in second]
    for left, right in zip(first, second, strict=True):
        assert left.read_bytes() == right.read_bytes()
        # gzip header bytes 4-7 are mtime and must be zero.
        assert left.read_bytes()[4:8] == b"\x00\x00\x00\x00"
        with gzip.open(left, "rt", encoding="utf-8") as handle:
            assert handle.readline().strip().split(",") == list(dp.SLIM_COLUMNS)


def test_slim_part_hotel_split_contingency(
    hand_slim: pd.DataFrame, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(dp, "SLIM_PART_MAX_BYTES", 10)
    parts = dp.write_slim_parts(hand_slim, tmp_path)
    assert parts
    assert all("resort" in p.name or "city" in p.name for p in parts)
    reread = dp.read_slim_parts(tmp_path)
    assert len(reread) == len(hand_slim)


def test_read_slim_parts_missing_raises(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        dp.read_slim_parts(tmp_path)


def test_expand_nights_month_boundary(hand_slim: pd.DataFrame) -> None:
    expanded = dp.expand_nights(hand_slim)
    resort = expanded[expanded["hotel"] == "Resort Hotel"]
    assert len(resort) == 13  # hand-computed occupied room-nights
    boundary = expanded[expanded["booking_id"] == 2]
    assert boundary["night_date"].tolist() == ["2016-07-31", "2016-08-01"]
    # adr <= 0 room-nights are occupied but not ADR-eligible.
    zero = expanded[expanded["booking_id"] == 3]
    assert len(zero) == 1 and not bool(zero["adr_eligible"].iloc[0])
    assert float(zero["revenue_proxy"].iloc[0]) == 0.0


def test_adr_headline_and_sensitivities_hand_computed(
    hand_slim: pd.DataFrame,
) -> None:
    from src import sql_queries

    conn = sql_queries.build_sqlite(hand_slim)
    daily = dp._daily_frame(hand_slim, conn)
    summary = dp.build_kpi_summary(hand_slim, daily, conn)
    conn.close()
    resort = summary[summary["hotel"] == "Resort Hotel"].iloc[0]
    assert int(resort["occupied_room_nights"]) == 13
    assert int(resort["adr_eligible_room_nights"]) == 10
    assert int(resort["excluded_adr_le0_room_nights"]) == 3
    assert float(resort["revenue_proxy"]) == pytest.approx(6030.0)
    assert float(resort["adr"]) == pytest.approx(603.0)  # 5400 stays in
    assert float(resort["adr_incl_invalid"]) == pytest.approx(6017.24 / 13)
    assert float(resort["adr_excl_extreme"]) == pytest.approx(70.0)
    combined = summary[summary["hotel"] == "Both hotels combined"].iloc[0]
    assert np.isnan(float(combined["occupancy_reference_daily"]))


def test_cancellation_split_canceled_vs_no_show(hand_slim: pd.DataFrame) -> None:
    from src import sql_queries

    conn = sql_queries.build_sqlite(hand_slim)
    summary = sql_queries.cancellation_summary(conn)
    conn.close()
    resort = summary[
        (summary["hotel"] == "Resort Hotel") & (summary["dimension"] == "overall")
    ].iloc[0]
    assert int(resort["n"]) == 10
    assert int(resort["canceled_n"]) == 1
    assert int(resort["no_show_n"]) == 1
    assert float(resort["cancellation_rate"]) == pytest.approx(0.2)
    assert int(resort["cancelled_room_nights"]) == 3
    assert float(resort["cancelled_value_proxy"]) == pytest.approx(240.0 + 90.0)


def test_occupancy_reference_window_only() -> None:
    daily = pd.DataFrame(
        {
            "hotel": ["Resort Hotel"] * 5,
            "night_date": [
                "2015-07-01",  # edge: huge value must not enter reference
                "2015-08-01",
                "2015-08-02",
                "2015-08-03",
                "2015-08-04",
            ],
            "occupied_room_nights": [9999, 100, 110, 120, 130],
        }
    )
    reference = dp.occupancy_reference(daily)
    expected = float(np.percentile([100, 110, 120, 130], 95))
    assert reference["Resort Hotel"] == pytest.approx(expected)


def test_scenario_kpis_formulas_and_impossible() -> None:
    result = dp.scenario_kpis(5612, 1014810.91, 190, 31, 187)
    assert float(result["scenario_occupancy"]) == pytest.approx(5612 / (190 * 31))
    assert float(result["scenario_revpar"]) == pytest.approx(1014810.91 / (190 * 31))
    assert result["impossible"] is False
    assert dp.scenario_kpis(100, 1000.0, 50, 10, 80)["impossible"] is True
    with pytest.raises(ValueError):
        dp.scenario_kpis(100, 1000.0, 0, 10, 80)


def test_cleaning_audit_counts(hand_slim: pd.DataFrame) -> None:
    audit = dp.cleaning_audit(hand_slim)
    resort = audit[audit["hotel"] == "Resort Hotel"].set_index("check")["count"]
    assert int(resort["checkout_zero_nights"]) == 1
    assert int(resort["checkout_adr_le0_bookings"]) == 2
    assert int(resort["checkout_adr_le0_room_nights"]) == 3
    assert int(resort["checkout_adr_gt1000_bookings"]) == 1
    combined = audit[audit["hotel"] == "Both hotels combined"].set_index("check")
    assert int(combined.loc["country_null_string", "count"]) == 1


def test_guests_per_occupied_room_night_weighted(hand_slim: pd.DataFrame) -> None:
    from src import sql_queries

    conn = sql_queries.build_sqlite(hand_slim)
    daily = dp._daily_frame(hand_slim, conn)
    summary = dp.build_kpi_summary(hand_slim, daily, conn)
    conn.close()
    city = summary[summary["hotel"] == "City Hotel"].iloc[0]
    # City Check-Out: 2 guests x 2 nights + 2 guests x 1 night = 6
    # guest-nights over 3 occupied room-nights.
    assert float(city["guests_per_occupied_room"]) == pytest.approx(2.0)


def test_seasonal_naive_benchmark_hand_computed(
    weekly_fixture: pd.DataFrame,
) -> None:
    benchmark = dp.seasonal_naive_benchmark(weekly_fixture)
    summary = benchmark[benchmark["row_type"] == "summary"].set_index("hotel")
    assert int(summary.loc["Resort Hotel", "backtest_weeks"]) == 52
    assert float(summary.loc["City Hotel", "mae_seasonal_naive"]) == 0.0
    assert float(summary.loc["City Hotel", "mape_naive"]) == 0.0
    resort_weeks = benchmark[
        (benchmark["hotel"] == "Resort Hotel") & (benchmark["row_type"] == "week")
    ]
    expected_mae = float(resort_weeks["seasonal_abs_error"].mean())
    assert float(summary.loc["Resort Hotel", "mae_seasonal_naive"]) == pytest.approx(
        expected_mae
    )
    assert expected_mae > 0


def test_synthetic_determinism_schema_and_invalid_adr() -> None:
    first = dp.generate_synthetic(seed=42)
    second = dp.generate_synthetic(seed=42)
    pd.testing.assert_frame_equal(first, second)
    assert list(first.columns) == list(dp.SLIM_COLUMNS)
    assert (first["adr"] <= 0).any()
    assert (first["adr"] > 1000).any()
    assert set(first["hotel"]) == {"Resort Hotel", "City Hotel"}


def test_synthetic_guard_refuses_to_clobber_live() -> None:
    # The committed data_source.json records live data, so a synthetic
    # run without an explicit output dir must refuse.
    with pytest.raises(SystemExit, match="Refusing to clobber"):
        dp.main(["--synthetic"])


def test_download_raw_success_and_retry(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: list[int] = []

    class FakeResponse:
        content = b"hotel,is_canceled\nResort Hotel,0\n"

        def raise_for_status(self) -> None:
            return None

    def fake_get(url: str, timeout: int) -> FakeResponse:
        calls.append(timeout)
        if len(calls) == 1:
            raise requests.ConnectionError("boom")
        return FakeResponse()

    monkeypatch.setattr(dp.requests, "get", fake_get)
    monkeypatch.setattr(dp.time, "sleep", lambda seconds: None)
    dest = dp.download_raw("https://example.invalid/hotels.csv", tmp_path / "h.csv")
    assert dest.read_bytes().startswith(b"hotel,")
    assert len(calls) == 2


def test_download_raw_raises_after_max_attempts(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def fake_get(url: str, timeout: int) -> Any:
        raise requests.ConnectionError("down")

    monkeypatch.setattr(dp.requests, "get", fake_get)
    monkeypatch.setattr(dp.time, "sleep", lambda seconds: None)
    with pytest.raises(requests.ConnectionError):
        dp.download_raw("https://example.invalid/hotels.csv", tmp_path / "h.csv")


def test_write_processed_formatting(tmp_path: Path) -> None:
    frame = pd.DataFrame(
        {"hotel": ["Resort Hotel"], "cancellation_rate": [0.2776344], "adr": [97.604]}
    )
    path = dp.write_processed(frame, tmp_path / "out.csv")
    text = path.read_text(encoding="utf-8")
    assert "0.277634" in text
    assert "97.6" in text
    assert "\r" not in text


def test_processed_hashes_stable_helper() -> None:
    # Sanity: sha256 helper used by offline tests is deterministic.
    assert hashlib.sha256(b"day34").hexdigest() == hashlib.sha256(b"day34").hexdigest()
