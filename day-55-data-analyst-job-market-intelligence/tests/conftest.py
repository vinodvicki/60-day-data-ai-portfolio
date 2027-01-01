"""Synthetic fixtures only — labelled test data, never findings."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from src.lexicon import LexiconEntry, ProfileEntry, load_lexicon, load_reference_profile

ROOT = Path(__file__).resolve().parent.parent
LONG = (
    "We use SQL and Python every day. Build dashboards in Tableau and "
    "Power BI for stakeholders. Strong communication and statistics. "
    "Experience with Snowflake, dbt and Git. " * 4
)


@pytest.fixture(scope="session")
def lexicon() -> list[LexiconEntry]:
    return load_lexicon(ROOT / "data" / "lexicon.csv")


@pytest.fixture(scope="session")
def profile(lexicon: list[LexiconEntry]) -> list[ProfileEntry]:
    return load_reference_profile(ROOT / "data" / "reference_profile.csv", lexicon)


def make_job(job_id: int, title: str, **overrides: Any) -> dict[str, Any]:
    job: dict[str, Any] = {
        "id": job_id,
        "url": f"https://jobicy.com/jobs/{job_id}",
        "jobTitle": title,
        "companyName": f"Company {job_id}",
        "companySlug": f"company-{job_id}",
        "companyLogo": "https://example.invalid/logo.png",
        "jobIndustry": ["Data Science & Analytics"],
        "jobType": ["Full-Time"],
        "jobTypeSlugs": ["full-time"],
        "jobLevel": "Senior",
        "jobLevelSlugs": ["senior"],
        "jobGeo": "USA",
        "jobExcerpt": "Excerpt",
        "jobDescription": f"<p>{LONG}</p>",
        "jobSlug": f"job-{job_id}",
        "pubDate": "2026-12-30T10:00:00+00:00",
        "expiryDate": "2027-01-30T10:00:00+00:00",
        "salaryMin": 100000,
        "salaryMax": 140000,
        "salaryCurrency": "USD",
        "salaryPeriod": "yearly",
    }
    job.update(overrides)
    return job


@pytest.fixture()
def fixture_jobs() -> list[dict[str, Any]]:
    """Hand-built Jobicy-shaped synthetic postings incl. edge cases."""
    jobs = [make_job(index, "Senior Data Analyst") for index in range(1, 13)]
    jobs += [make_job(index, "Data Scientist") for index in range(101, 113)]
    jobs.append(make_job(201, "BI Analyst", jobGeo="UK, Europe"))
    jobs.append(make_job(202, "Analytics Engineer"))
    # Duplicate id (dropped, keep first), duplicate title+company pair.
    jobs.append(make_job(1, "Senior Data Analyst"))
    jobs.append(
        make_job(
            301,
            "Product Analyst",
            companyName="Dup Co",
            pubDate="2026-12-29T10:00:00+00:00",
        )
    )
    jobs.append(
        make_job(
            302,
            "Product Analyst",
            companyName="Dup Co",
            pubDate="2026-12-31T10:00:00+00:00",
            jobGeo="Canada, USA",
        )
    )
    # Missing title, missing description, short description.
    jobs.append(make_job(401, ""))
    jobs.append(make_job(402, "Data Analyst", jobDescription=""))
    jobs.append(make_job(403, "Data Analyst", jobDescription="<p>SQL</p>"))
    # Invalid / single-sided salary, multi-role title.
    jobs.append(make_job(404, "Data Analyst / Data Scientist", salaryMax=90000))
    jobs.append(make_job(405, "Marketing Analyst", salaryMax=None))
    return jobs
