"""Pipeline tests: parsing, derivation, processed inventory."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Self

import pandas as pd
import pytest

from src import data_pipeline


def test_parse_and_build_rates() -> None:
    payload = b"observation_date,MORTGAGE30US\n2026-12-03,7.21\n2026-12-10,7.23\n"
    frame = data_pipeline.parse_series(payload, "MORTGAGE30US")
    assert frame["MORTGAGE30US"].tolist() == [7.21, 7.23]
    rows = "\n".join(f"2024-01-{d:02d},{6.0 + d / 100:.2f}" for d in range(1, 29))
    big30 = ("observation_date,MORTGAGE30US\n" + rows + "\n").encode()
    big15 = big30.replace(b"MORTGAGE30US", b"MORTGAGE15US")
    # Only 28 rows: below the 100-row anchor, must refuse.
    with pytest.raises(ValueError):
        data_pipeline.build_rates(big30, big15)


def test_derive_state_inputs_requires_51() -> None:
    fake = pd.DataFrame(
        {
            "year": [2025],
            "state": ["X"],
            "state_abbr": ["XX"],
            "zhvi_dec_usd": [1.0],
            "acs_median_hh_income_usd": [2.0],
            "acs_income_moe_usd": [3.0],
        }
    )
    with pytest.raises(ValueError):
        data_pipeline.derive_state_inputs(fake)


def test_processed_inventory(processed: dict[str, pd.DataFrame]) -> None:
    expected = {
        "state_scenarios",
        "sensitivity_grid",
        "tornado_sensitivity",
        "stress_scenarios",
        "amortisation_reference",
        "elasticity_regression",
        "rate_history_summary",
        "scenario_comparison",
        "max_price_by_income",
        "assumptions",
    }
    assert set(processed) == expected
    assert len(processed["state_scenarios"]) == 51
    assert len(processed["sensitivity_grid"]) == 54


def test_data_source_provenance(root: Path) -> None:
    provenance = json.loads((root / "data" / "data_source.json").read_text())
    assert provenance["synthetic"] is False
    assert provenance["latest_rate_30yr_pct"] == pytest.approx(7.23)
    assert provenance["latest_rate_15yr_pct"] == pytest.approx(6.51)
    for rel in provenance["committed_extracts"]:
        assert (root / rel).exists()


def test_raw_sizes_within_rule(root: Path) -> None:
    total = 0
    for path in (root / "data").rglob("*"):
        if path.is_file():
            assert path.stat().st_size < 1_000_000, path
            total += path.stat().st_size
    assert total < 5_000_000


def test_build_processed_deterministic(
    rates: pd.DataFrame, states: pd.DataFrame
) -> None:
    first = data_pipeline.build_processed(rates, states)
    second = data_pipeline.build_processed(rates, states)
    for name in first:
        pd.testing.assert_frame_equal(first[name], second[name])


def test_run_live_with_stubbed_fetch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, rates: pd.DataFrame
) -> None:
    """Live path with FRED stubbed by the committed extract (no network)."""
    payloads = {
        "MORTGAGE30US": (
            "observation_date,MORTGAGE30US\n"
            + "\n".join(
                f"{d},{v}" for d, v in zip(rates["date"], rates["rate_30yr_pct"])
            )
            + "\n"
        ).encode(),
        "MORTGAGE15US": (
            "observation_date,MORTGAGE15US\n"
            + "\n".join(
                f"{d},{v}" for d, v in zip(rates["date"], rates["rate_15yr_pct"])
            )
            + "\n"
        ).encode(),
    }
    monkeypatch.setattr(
        data_pipeline, "fetch_series", lambda series, attempts=3: payloads[series]
    )
    monkeypatch.setattr(data_pipeline, "RATES_PATH", tmp_path / "rates.csv")
    monkeypatch.setattr(data_pipeline, "PROCESSED_DIR", tmp_path / "processed")
    monkeypatch.setattr(data_pipeline, "DATA_SOURCE_PATH", tmp_path / "ds.json")
    provenance = data_pipeline.run_live()
    assert provenance["latest_rate_30yr_pct"] == pytest.approx(7.23)
    assert (tmp_path / "processed" / "state_scenarios.csv").exists()
    assert json.loads((tmp_path / "ds.json").read_text())["synthetic"] is False


def test_main_offline_exit_code() -> None:
    assert data_pipeline.main(["--offline"]) == 0


def test_fetch_series_uses_urllib(monkeypatch: pytest.MonkeyPatch) -> None:
    import urllib.request

    class FakeResponse:
        def __enter__(self) -> Self:
            return self

        def __exit__(self, *args: object) -> None:
            return None

        def read(self) -> bytes:
            return b"observation_date,MORTGAGE30US\n2026-12-10,7.23\n"

    monkeypatch.setattr(
        urllib.request, "urlopen", lambda request, timeout=60: FakeResponse()
    )
    payload = data_pipeline.fetch_series("MORTGAGE30US")
    assert b"7.23" in payload


def test_main_live_branch(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        data_pipeline,
        "run_live",
        lambda: {
            "rates_window": ["2024-01-04", "2026-12-10"],
            "latest_rate_30yr_pct": 7.23,
            "latest_rate_15yr_pct": 6.51,
        },
    )
    assert data_pipeline.main([]) == 0
