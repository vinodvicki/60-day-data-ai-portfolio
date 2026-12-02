# Day 24 — Software Adoption Trend Dashboard

> **60-Day Data Analytics + AI Portfolio, Day 24.**
> Which programming languages and frameworks are gaining (or losing) public
> activity on GitHub — measured with transparent, reproducible indicators —
> and what do those indicators *not* prove about real-world adoption?

## Problem

A developer, engineering manager, or data analyst choosing what to learn or
build with next needs a plain, sourced picture of where public GitHub
activity is moving — and an honest account of how far those public
indicators go. This project compares public indicators of language/framework
activity (new public repositories created per year, flagship-repo health,
a composite adoption-momentum score, k-means clusters, and descriptive word
frequencies from release notes) while discussing sampling limitations. It is
an educational analytics prototype, not a market-share report: every chart
is labelled "new repos created per year", never "total repos" or "market
share", and the momentum score is a relative ranking inside this dashboard,
not an absolute measure of adoption.

## Dataset

- **Source:** GitHub REST API (`https://api.github.com`), fetched
  **2026-12-01**, unauthenticated. Reference date for all windows:
  2026-12-01. Trend windows: full calendar years **2023, 2024, 2025**
  (2026 is a partial year and is excluded).
- **Scope (frozen):** 9 languages (JavaScript, Python, TypeScript, Java,
  C#, Go, Kotlin, Rust, Swift) + 8 frameworks (React, Next.js, Spring Boot,
  Flask, Django, Laravel, Angular, Vue) = **17 items**, one flagship repo
  each (see `data/README.md` for the full list).
- **Fetch:** 34 core calls (17 flagship metadata + 17 releases) + 51
  search count calls (one per item × year, `per_page=1`, `total_count`
  only). Core quota at fetch time: 59 remaining before, 55 after (the
  hourly window rolled over mid-fetch); search 10/min, paced ≥ 7 s apart.
  All 17 flagships verified on first fetch; none unresolved.
- **Files:** `data/raw/` holds one trimmed JSON per item (17 files,
  largest 215 KB) + `search_counts.json`; `data/processed/` holds the 5
  frozen CSVs (51 count rows; 17 indicator rows; 17 flagship-health rows;
  17 cluster rows; 174 NLP term rows); `data/data_source.json` records the
  fetch date, endpoints, items, per-item kept counts, and quota state.
  Total `data/` size: 1.54 MB (limit: 1 MB/file, 5 MB/day folder).
- **Attribution:** Data: GitHub REST API (https://api.github.com), fetched
  2026-12-01. Repository metadata © the respective project owners; GitHub
  and the GitHub logo are trademarks of GitHub, Inc.
- **Note on the research brief's printed total:** the brief printed a
  9-language 2025 total of 23,297,469, but its own listed counts sum to
  23,540,972. Cohort shares here are computed at build time from the
  **fetched** counts (2025 language total 23,540,867; framework total
  152,211) — the brief's printed total/shares are not copied.

## Tools

- Python 3.12.3; pandas 3.1.1, numpy 2.5.5, scikit-learn 1.9.1,
  matplotlib 3.11.2, streamlit 1.67.0, requests 2.34.2 (see
  `requirements.txt` for the full pinned list).
- Dev tooling (shared `requirements-dev.txt`): ruff 0.17.4, black 26.10.1,
  mypy 2.4.1, pytest 9.2.0, pytest-cov 7.1.0.

## Method

1. **Volume indicators** — new-repo counts `N(i, y)` from search
   `total_count` per item/year; YoY growth `g = (N(y) − N(y−1)) / N(y−1)`;
   3-year CAGR `(N(2025)/N(2023))^(1/2) − 1`; cohort shares computed
   separately within each group (languages / frameworks — never mixed).
2. **Flagship health** — stars, forks, open issues (+ PRs), days since
   last push with recency band (active < 30 d, quiet 30–180 d, stale
   > 180 d), releases in the last 365 days (a lower bound, ≥100, when
   exactly 100 releases were returned), issues per 1k stars.
3. **Adoption-momentum score** — 100 × (0.40·growth_norm + 0.25·scale_norm
   + 0.20·cadence_norm + 0.15·recency), each component min–max normalised
   within its group; growth clipped to [−0.50, +2.00] before normalising.
   Ranking is within-group only. A missing component means the score is
   **not computed**, never imputed (none missing in this build).
4. **Clustering** — k-means (k = 3, `random_state=42`) on 7 standardised
   indicator features; silhouette score reported; labels assigned after
   inspecting the centroids; PCA scatter is display only.
5. **NLP (descriptive only)** — per item, the flagship's description +
   topics + release names/bodies from the last 365 days; lowercase,
   tokenise on non-letters, drop < 3-char tokens and English + project
   stopwords; unigram/bigram frequencies; top 10 terms per item, top 15
   overall. Not a topic model, not sentiment analysis.

## Key insights

- **Volume:** 23,540,867 new language repos and 152,211 new framework
  repos were created in 2025. JavaScript (7,322,546; 31.1% of the language
  cohort) and Python (6,865,420; 29.2%) dominate language flow; React
  (65,705; 43.2%) and Next.js (35,362; 23.2%) dominate framework flow.
- **Growth:** TypeScript grew fastest among languages (+99.9% YoY
  2024→2025; 3-year CAGR +65.8%), followed by Python (+70.1%; CAGR
  +46.2%). Flask grew fastest among frameworks (+44.7%; CAGR +24.1%).
  Django (−6.4%), Angular (−5.3%), and Vue (−12.6% CAGR) shrank on flow —
  though survivorship bias makes all YoY rates upper bounds (see
  Limitations).
- **Momentum:** TypeScript leads languages (78.4), React leads frameworks
  (74.4). Vue scores lowest (10.8) — its flagship is the legacy Vue 2
  repo, last pushed 782 days before the reference date, so its recency
  component is 0.
- **Clusters (silhouette 0.239 — weakly separated):** High-volume
  incumbents (JavaScript, Python, TypeScript, React); Fast risers (Go,
  Rust, Next.js, Spring Boot, Flask, Django, Laravel, Angular, Vue);
  Steady niche (Java, C#, Kotlin, Swift). The clusters describe this
  17-item set, not a general taxonomy.
- **Flagship health:** React has the most stars (253,006); C# has the
  fewest (18,478). Issues per 1k stars spans 0.1 (Flask) to 460.4
  (dotnet/runtime) — the spread itself is a finding. Four flagships
  publish no GitHub Releases at all (Python, Java, Go, Django — the API
  returns an empty release list), so their cadence is 0 and their NLP
  corpora are description + topics only.
- **Release-note language:** the pooled top terms are dominated by URL
  fragments (`https` 7,034; `com` 6,422) from links inside release
  bodies — a corpus artefact, disclosed here rather than cleaned away by
  changing the frozen stopword list. Below that, project names dominate
  (`rust` 2,182; `spring` 1,937). Corpus sizes vary wildly: JavaScript
  108 docs / 14,598 tokens vs Python 1 doc / 3 tokens.

## Visuals

![New repos created per year, 2023–2025](outputs/charts/01_trend_new_repos.png)

![Adoption-momentum ranking within group](outputs/charts/02_momentum_ranking.png)

![Cluster scatter (PCA, display only)](outputs/charts/03_cluster_scatter.png)

![Top 15 terms in flagship release notes](outputs/charts/04_nlp_top_terms.png)

![Dashboard preview](screenshots/dashboard.png)

## How to run

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Rebuild the processed files from the committed raw cache (no network):
python -m src.data_pipeline --offline

# Re-fetch live from the GitHub REST API (34 core + 51 search calls):
python -m src.data_pipeline --live

# Draw the 4 charts:
python -m src.make_charts

# Run the tests (coverage threshold 30):
pytest --cov=src --cov-fail-under=30

# Launch the dashboard:
streamlit run src/app.py
```

Verified 2026-12-01: **65 tests passed, coverage 57.50%** (threshold 30);
black, ruff, and mypy clean; orchestrator validate 11/11; notebook
executes with 0 error cells.

The notebook (`notebooks/analysis.ipynb`) reads the processed CSVs only
and runs top-to-bottom with `jupyter nbconvert --to notebook --execute`.

## Limitations

1. Search caps pagination at 1,000 per query; total_count is an estimate —
   counts are a black-box total, never a sampled list.
2. Unauthenticated rate limits (60 core/hr, 10 search/min) and a shared
   egress IP — the committed CSVs are the frozen record.
3. Language is GitHub's Linguist heuristic — primary-language counts,
   not uses-language counts.
4. Framework identity via self-reported topics is inconsistent —
   framework counts are lower bounds with uneven coverage (Vue's 4,321
   in 2025 is a lower bound: many Vue repos tag `vuejs`, `vue3`, or no
   topic at all) and are **not comparable in level to language counts**.
   Vue's flagship (`vuejs/vue`) is the legacy Vue 2 repo — its
   description says "This is the repo for Vue 2. For Vue 3, go to
   https://github.com/vuejs/core" — last pushed 2024-10-10, 782 days
   before the reference date, so read Vue's trend with both caveats.
5. Survivorship bias — deleted repos are invisible, so historical windows
   undercount and YoY growth rates are **upper bounds on true creation
   growth**.
6. Stars are a popularity proxy, not adoption.
7. 2023–2025 windows describe recent creation *flow*, not the installed
   base — charts are labelled "new repos created per year", never "total
   repos" or "market share".
8. Per-item top-10-repo medians are out of scope — flagship health is a
   single-repo view per item.
9. The NLP corpus is release notes, not code or discussion — top terms
   describe what maintainers *announce*, and corpus sizes are shown
   beside the terms. The pooled top terms are dominated by URL fragments
   (`https`, `com`) from links in release bodies.

## License

MIT — see [LICENSE](LICENSE). Copyright (c) 2026 Victor.
