"""Pipeline anchors, schemas, sizes and provenance (plan §4, §8.1-8.6)."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest

from src import data_pipeline as dp


def test_panel_shape_and_pr_dropped(panel: pd.DataFrame) -> None:
    assert len(panel) == 255
    assert panel["state_abbr"].nunique() == 51
    assert sorted(panel["year"].unique()) == [2021, 2022, 2023, 2024, 2025]
    assert "PR" not in set(panel["state_abbr"])
    assert panel.groupby("year").size().eq(51).all()
    assert panel[["acs_income_moe_usd", "acs_gross_rent_moe_usd"]].notna().all().all()


def test_trend_partial_years(
    processed: dict[str, pd.DataFrame],
) -> None:
    trend = processed["state_zhvi_trend_annual"]
    assert trend["state_abbr"].nunique() == 51
    # 2000 (Mar-Dec) and 2026 (Jan-Oct) are partial for every state;
    # a few early state-years also miss a month in the source file.
    for year in (2000, 2026):
        sub = trend[trend["year"] == year]
        assert sub["is_partial_year"].all()
    # MT/ND/NM/WY have no ZHVI values in 2000 (coverage starts later),
    # so their 2000-base index is blank; 2026 has 10 months for all.
    y2000 = trend[trend["year"] == 2000]
    assert sorted(y2000[y2000["months_in_year"] == 0]["state_abbr"]) == [
        "MT",
        "ND",
        "NM",
        "WY",
    ]
    assert trend[trend["year"] == 2026]["months_in_year"].eq(10).all()
    panel_years = trend[trend["year"].between(2021, 2025)]
    assert not panel_years["is_partial_year"].any()
    assert panel_years["months_in_year"].eq(12).all()


def test_metro_outputs(processed: dict[str, pd.DataFrame]) -> None:
    monthly = processed["metro_price_to_rent_monthly"]
    assert len(monthly) == 26 * 142
    assert monthly["metro"].nunique() == 26
    assert monthly["month"].min() == "2015-01"
    assert monthly["month"].max() == "2026-10"
    latest = processed["metro_price_to_rent_latest"]
    assert len(latest) == 26
    ranked = latest[latest["rank"].notna()]
    assert len(ranked) == 25
    us = latest[latest["metro"] == "United States"].iloc[0]
    assert pd.isna(us["rank"])
    assert ranked.iloc[0]["metro"] == "San Francisco, CA"


def test_fhfa_crosscheck(processed: dict[str, pd.DataFrame]) -> None:
    crosscheck = processed["fhfa_growth_crosscheck"]
    assert len(crosscheck) == 102
    bases = crosscheck.groupby("flavour")["index_basis"].unique()
    assert list(bases["purchase-only"]) == ["SA"]
    assert list(bases["all-transactions"]) == ["NSA"]


def test_join_audit(processed: dict[str, pd.DataFrame]) -> None:
    audit = processed["join_audit"].set_index("step")
    assert audit.loc["acs_puerto_rico_dropped", "rows_dropped"] == 5
    assert audit.loc["metro_region_id_join", "rows_out"] == 739
    assert audit.loc["metro_region_id_join", "rows_dropped"] == 156
    assert audit.loc["metro_zori_only_ids", "rows_dropped"] == 15


def test_data_source_and_sizes(root: Path) -> None:
    source = json.loads((root / "data" / "data_source.json").read_text())
    assert source["synthetic"] is False
    assert len(source["sources"]) == 14
    assert all(len(s["sha256"]) == 64 for s in source["sources"])
    data_files = [p for p in (root / "data").rglob("*") if p.is_file()]
    # The 13 downloads must be deleted before validate (plan §7).
    present = {p.name for p in data_files}
    assert not (present & set(dp.DOWNLOAD_FILES)), present & set(dp.DOWNLOAD_FILES)
    assert all(p.stat().st_size < 1_000_000 for p in data_files)
    assert sum(p.stat().st_size for p in data_files) < 5_000_000


def test_gitignore_exact_paths(root: Path) -> None:
    lines = (root / ".gitignore").read_text().splitlines()
    for name in dp.DOWNLOAD_FILES:
        assert f"data/raw/{name}" in lines
    assert "data/" not in lines
    assert "data/raw/*" not in lines
    assert "data/raw/*.csv" not in lines


def test_synthetic_refuses_to_clobber(root: Path, tmp_path: Path) -> None:
    with pytest.raises(RuntimeError, match="refusing to clobber"):
        dp.run_synthetic(root)
    out = dp.run_synthetic(root, output_dir=tmp_path)
    payload = json.loads(out.read_text())
    assert payload["synthetic"] is True
    assert payload["seed"] == 42


def test_pipeline_helpers(root: Path, tmp_path: Path) -> None:
    payload = (root / "data" / "raw" / "zhvi_state_monthly.csv").read_bytes()
    frame = dp.assert_zhvi_state(payload)
    assert len(frame) == 51
    meta = dp.read_audit_header(root / "data" / "raw" / "metro_zhvi_zori_slim.csv")
    assert meta["region_ids_in_both"] == 739
    assert dp.read_audit_header(root / "data" / "raw" / "zhvi_state_monthly.csv") == {}
    extracts = dp.read_extracts(root)
    assert sorted(extracts) == ["acs", "fhfa", "metro", "zhvi_state"]
    assert dp.main(["--offline"]) == 0
    assert dp.main(["--synthetic", "--output-dir", str(tmp_path)]) == 0
