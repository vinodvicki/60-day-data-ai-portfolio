# SQL queries — Day 55

Three named queries in `src/sql_queries.py`, documented verbatim.
They run against in-memory stdlib `sqlite3` loaded from the committed
CSVs (processed tables plus `lexicon.csv` / `reference_profile.csv`)
and reproduce headline tables as a cross-check — SQL is not a second
source of truth. Executed in `notebooks/analysis.ipynb` and unit-tested
in `tests/test_sql_queries.py`.

Job listings data: Jobicy (https://jobicy.com) via its public Jobs API
(https://jobicy.com/jobs-rss-feed). Listings are a dated historical
snapshot and may be expired — check Jobicy for current status.

## How to run

```python
from pathlib import Path
from src.sql_queries import load_tables_to_sqlite, run_named_query

conn = load_tables_to_sqlite(Path("data/processed"))
print(run_named_query(conn, "top_universe_skills"))
```

## `top_universe_skills` — Top-15 universe skills by share

Reproduces the head of `skill_summary.csv` for scope `universe` (Q1 headline table).

```sql
SELECT skill, CAST(mentions AS INTEGER) AS mentions,
       CAST(denominator AS INTEGER) AS denominator,
       CAST(share AS REAL) AS share,
       CAST(ci_low AS REAL) AS ci_low,
       CAST(ci_high AS REAL) AS ci_high
FROM skill_summary
WHERE scope = 'universe'
ORDER BY CAST(share AS REAL) DESC, CAST(mentions AS INTEGER) DESC, skill ASC
LIMIT 15
```

## `analyst_family_gap_ranking` — Analyst-family gap ranking joined to reference profile

Reproduces `gap_briefing.csv` gap rows in rank order, joined to `reference_profile.csv` to prove the profile level (Q5).

```sql
SELECT CAST(g.gap_rank AS INTEGER) AS gap_rank, g.skill,
       p.profile_level,
       CAST(g.analyst_family_mentions AS INTEGER) AS mentions,
       CAST(g.analyst_family_denominator AS INTEGER) AS denominator,
       CAST(g.analyst_family_share AS REAL) AS share,
       CAST(g.analyst_family_ci_low AS REAL) AS ci_low,
       CAST(g.analyst_family_ci_high AS REAL) AS ci_high
FROM gap_briefing AS g
JOIN reference_profile AS p ON p.skill = g.skill
WHERE g.gap_rank <> ''
ORDER BY CAST(g.gap_rank AS INTEGER) ASC
```

## `geo_eligibility_shares` — Geo eligibility shares

Reproduces `geo_summary.csv` in display order (Q3; multi-label, shares can sum >100%).

```sql
SELECT geo_token, CAST(n_postings AS INTEGER) AS n_postings,
       CAST(denominator AS INTEGER) AS denominator,
       CAST(share AS REAL) AS share,
       CAST(ci_low AS REAL) AS ci_low,
       CAST(ci_high AS REAL) AS ci_high
FROM geo_summary
ORDER BY CAST(n_postings AS INTEGER) DESC, geo_token ASC
```
