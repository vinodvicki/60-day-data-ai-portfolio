import json

import pandas as pd
from conftest import ROOT

ATTRIBUTION = "Job listings data: Jobicy (https://jobicy.com)"


def test_committed_schemas_and_counts() -> None:
    processed = ROOT / "data" / "processed"
    assert len(pd.read_csv(processed / "skill_summary.csv")) == 300
    assert len(pd.read_csv(processed / "skill_cooccurrence.csv")) == 435
    assert len(pd.read_csv(processed / "gap_briefing.csv")) == 30
    assert len(pd.read_csv(processed / "role_summary.csv")) == 10
    assert len(pd.read_csv(ROOT / "data" / "lexicon.csv")) == 30
    assert len(pd.read_csv(ROOT / "data" / "reference_profile.csv")) == 30
    postings = pd.read_csv(processed / "postings.csv")
    assert "description" not in " ".join(postings.columns).lower().replace(
        "description_chars", ""
    )


def test_data_source_pin() -> None:
    source = json.loads((ROOT / "data" / "data_source.json").read_text())
    for field in (
        "dataset",
        "source",
        "documentation_url",
        "endpoint",
        "query_params",
        "retrieved_at_utc",
        "snapshot_date_utc",
        "api_version",
        "friendly_notice",
        "page_count",
        "raw_records_s0",
        "analysis_n_s2",
        "skill_denominator_n_s3",
        "pub_date_min_utc",
        "pub_date_max_utc",
        "raw_path",
        "raw_bytes",
        "raw_sha256",
        "licence_terms_summary",
        "attribution",
        "synthetic",
    ):
        assert field in source
    assert source["synthetic"] is False


def test_attribution_and_app_import() -> None:
    assert ATTRIBUTION in (ROOT / "README.md").read_text(encoding="utf-8")
    assert ATTRIBUTION in (ROOT / "src" / "app.py").read_text(encoding="utf-8")
    from src import app

    assert callable(app.main)


def test_overview_role_table_formats_thin_scopes() -> None:
    from src.app import overview_role_table

    roles = pd.read_csv(ROOT / "data" / "processed" / "role_summary.csv")
    table = overview_role_table(roles)
    assert "salary_disclosure_rate" not in table.columns
    by_role = table.set_index("Role / scope")["Salary disclosed"]
    # Thin scopes: counts + CI only, never a bare percentage.
    assert by_role["Analytics Engineer"].startswith("1 of 1 (95% CI")
    assert by_role["Data Analyst"].startswith("3 of 4 (95% CI")
    assert "thin" in by_role["Analytics Engineer"]
    assert by_role["BI Analyst"] == "not shown (n=0)"
    assert by_role["Universe (all snapshot postings)"].startswith("38/72, 53%")
