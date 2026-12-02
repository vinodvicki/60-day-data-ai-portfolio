# Day 24 — Software Adoption Trend Dashboard: Build Plan

**Status:** FROZEN — planner, 2026-12-01.
**Source:** roadmap entry (Technology & Software, Phase 2, Days 16–30) +
`research_brief.md`. No extra web searches. Describe only what the
roadmap lists: compare public indicators of language/framework activity
while discussing sampling limitations; deliverable is a language and
framework trend explorer. Core skills per the roadmap: GitHub API, NLP,
clustering, data engineering. No models, features, or analyses beyond
the roadmap entry and the brief's definitions (§3.1).

## 0. Mandatory threshold sanity check (Day 23 lesson — read first)

**Rule decided by this plan: NO minimum-support / threshold rule
applies to items in this day. All 17 items are retained, unconditionally.**

Day 23's ≥50-example rule collapsed a 5-class model to one class
(bug only), which cannot train — the threshold was only survivable
after being lowered to ≥25. This plan therefore checks ANY
minimum-support rule against the researcher's per-item probe counts
BEFORE the coder starts, as instructed. The check was done against
**every** candidate's smallest probed count — the 2025 new-repo count
from brief §1.3:

| Item | 2025 new repos | vs ≥50 | vs ≥25 | vs ≥20 |
|---|---|---|---|---|
| JavaScript | 7,322,585 | pass | pass | pass |
| Python | 6,865,435 | pass | pass | pass |
| TypeScript | 4,500,458 | pass | pass | pass |
| Java | 2,630,674 | pass | pass | pass |
| C# | 1,080,086 | pass | pass | pass |
| Go | 389,466 | pass | pass | pass |
| Kotlin | 355,777 | pass | pass | pass |
| Rust | 243,503 | pass | pass | pass |
| Swift | 152,988 | pass | pass | pass |
| React | 65,704 | pass | pass | pass |
| Next.js | 35,361 | pass | pass | pass |
| Spring Boot | 13,765 | pass | pass | pass |
| Flask | 12,056 | pass | pass | pass |
| Django | 8,364 | pass | pass | pass |
| Laravel | 6,748 | pass | pass | pass |
| Angular | 5,887 | pass | pass | pass |
| Vue | **4,322** (smallest) | pass, 86× | pass, 173× | pass, 216× |

**Check result: PASS — no item is excluded by any threshold.**
The smallest count in the whole set is Vue at 4,322 — 86× the Day 23
≥50 collapse threshold, 173× the amended ≥25 rule, and 216× the Day 23
≥20 danger threshold. A ≥50 rule, a ≥25 rule, or a ≥20 rule would each
exclude **zero** items. No threshold is therefore imposed: the coder
must NOT apply a minimum-support rule to drop an item, and must NOT
invent a threshold of its own. If a fetched 2023/2024 window for any
item came back at zero (it should not — see §9), that is recorded as a
data fact in `data/README.md`, not used to drop the item.

Two related guards, also frozen here (they are NOT item-exclusion
rules):

- **Vue is flagged, not rejected** (brief §1.3): its topic count
  (4,322) is an order of magnitude below React (65,704) in a way that
  contradicts the known ecosystem — `topic:vue` demonstrably
  undercounts (many Vue repos tag `vuejs`, `vue3`, or no topic at
  all), so Vue's count is a **lower bound** and its trend must be read
  with its flagship repo (`vuejs/vue`) alongside it (§7, brief §5.4).
- **Missing flagship ≠ dropped item** (brief §2.3, §3): if a flagship
  repo returns 404 / is unresolved, that item's health indicators are
  dropped and its momentum score is reported as **not computed** with
  the reason — never imputed, never substituted with a different repo
  without a plan change. The item's new-repo counts still stand.

## 1. Problem

Which programming languages and frameworks are gaining (or losing)
public activity on GitHub — measured with transparent, reproducible
indicators — and what do those indicators *not* prove about real-world
adoption? The roadmap's problem is explicitly comparative *and*
explicitly limited: the dashboard compares public indicators of
language/framework activity while discussing sampling limitations.
The questions this day answers:

1. How many new public repositories were created per language /
   framework in each of 2023, 2024, and 2025, and how fast is each
   item growing year over year (including 3-year CAGR)?
2. Within each group (languages, frameworks — never mixed), which
   items hold the largest share of new-repo creation, and how does a
   composite adoption-momentum score rank them?
3. Do the 17 items fall into interpretable groups when clustered on
   their indicator profiles — and how strongly separated are those
   groups?
4. What do each flagship project's recent release notes actually talk
   about (descriptive word frequencies only)?
5. What can none of the above prove — where does the sampling break
   down, and what must a reader not conclude?

## 2. Audience / decision-maker

A developer, engineering manager, or data analyst choosing what to
learn or build with next, and any reader who wants a plain, sourced
picture of how far public GitHub indicators go. This is an educational
analytics prototype, not a market-share report: every chart is labelled
"new repos created per year", never "total repos" or "market share";
the momentum score is a relative ranking inside this dashboard, not an
absolute measure of adoption; and the sampling limitations (§7) are
disclosed on every surface.

## 3. Data

- Source: GitHub REST API, `https://api.github.com`, no key required
  (brief §1). Optional `GITHUB_TOKEN` env var (personal access token,
  never committed, never written to any file) raises core 60 → 5,000
  req/hr and search 10 → 30 req/min. The fetch must work
  unauthenticated; the token is a fallback only.
- Reference date for all windows: **2026-12-01** (probe/fetch date).
  Trend windows: full calendar years **2023, 2024, 2025**. 2026 is a
  partial year — **excluded** from the trend windows; a 2026-to-date
  count may be shown in the dashboard only if labelled "partial year
  (to 2026-12-01)".
- **Scope — FROZEN: 9 languages + 8 frameworks = 17 items, no more,
  no fewer.** Languages: JavaScript, Python, TypeScript, Java, C#,
  Go, Kotlin, Rust, Swift. Frameworks: React, Next.js, Spring Boot,
  Flask, Django, Laravel, Angular, Vue. Flagship repo per item
  (brief §1.4, canonical — no search needed to find them):

  | Item | Flagship repo | Item | Flagship repo |
  |---|---|---|---|
  | Python | `python/cpython` (verified) | React | `react/react` (verified) |
  | JavaScript | `nodejs/node` | Next.js | `vercel/next.js` |
  | TypeScript | `microsoft/TypeScript` | Spring Boot | `spring-projects/spring-boot` |
  | Java | `openjdk/jdk` | Flask | `pallets/flask` |
  | C# | `dotnet/runtime` | Django | `django/django` |
  | Go | `golang/go` | Laravel | `laravel/laravel` |
  | Rust | `rust-lang/rust` | Angular | `angular/angular` |
  | Kotlin | `JetBrains/kotlin` | Vue | `vuejs/vue` |
  | Swift | `swiftlang/swift` | | |

  Only 2/17 flagships were probe-verified (`python/cpython`,
  `react/react` — brief §1.3). The coder verifies the other 15 on
  first fetch per the brief's skip rule (§3, below): if a flagship
  returns 404, record it, try the redirect target from the API
  response once, and if still unresolved drop that flagship's health
  indicators and report momentum as not computed — do not substitute
  a different repo without a plan change.
- **Fetch plan — DECIDED (§0 of the task): the 51-search-call plan.
  The ≤30 search-call cut is REJECTED.** Search is a *rate* limit
  (10/min), not an hourly total, so 51 calls is ~6 minutes of paced
  fetching, not a quota breach (brief §3 budget note). The only
  honest ≤30 cut would drop the 2023 window (17 × 2 years = 34 calls
  — still over 30) or drop to 2 years × 15 items = 30 calls by
  dropping Swift + Vue, the two smallest counts — that cut loses the
  3-year CAGR (§3.1) and is not recommended. Do not "save" search
  calls by skipping a year for some items — every item needs all
  three windows for the CAGR and the clustering features.

  | Call | Count | Bucket |
  |---|---|---|
  | `GET /rate_limit` (before + after) | 2, free | — |
  | `GET /repos/{owner}/{repo}` — 17 flagships | 17 | core |
  | `GET /repos/{owner}/{repo}/releases?per_page=100` — 17 flagships | 17 | core |
  | **Core subtotal** | **34 (+ 2 free)** | 26 spare of 60/hr |
  | `GET /search/repositories?q=language:{lang}+created:{y}..` — 9 × 3 years | 27 | search |
  | `GET /search/repositories?q=topic:{fw}+created:{y}..` — 8 × 3 years | 24 | search |
  | **Search subtotal** | **51 calls at ≥ 7 s spacing ≈ 6 min** | rate 10/min |
  | **Total** | **34 core + 51 search** | |

- **Quota / pacing rules (brief §1.2, §3 — the coder follows this
  order, no improvisation):** (1) check `GET /rate_limit` first and
  fetch only when core `remaining` ≥ 40 (the §3 budget is 34 core
  calls); if core `remaining` is 0, wait until the `reset` epoch
  before fetching — do not hammer retries. The probe started at core
  `remaining 25` on a shared egress IP, so never assume a full 60.
  (2) Pace core calls ~1–2 s apart, search calls ≥ 7 s apart
  (10/min = 1 per 6 s; 7 s leaves margin). (3) On HTTP 403 with
  `X-RateLimit-Remaining: 0`, or HTTP 429, stop and resume after
  `X-RateLimit-Reset`, picking up from the per-item cache files —
  never hammer retries; back off 60 s on a 429. (4) `GITHUB_TOKEN`
  fallback if waiting is impractical. (5) Synthetic fallback (§3.2)
  only if both fail. Fetch once, write the trimmed raw JSONs;
  pipeline supports `--live | --offline | --use-cache`.
- **Search queries (brief §2.1):** languages
  `GET /search/repositories?q=language:{lang}+created:{y}-01-01..{y}-12-31&per_page=1`;
  frameworks
  `GET /search/repositories?q=topic:{fw}+created:{y}-01-01..{y}-12-31&per_page=1`.
  C# must be URL-encoded as `language:c%23`. Always `per_page=1` —
  counts only, never pages beyond the first; `total_count` is the
  true total, not capped at the 1,000-result pagination cap.
- **Fields kept per flagship, trimmed at fetch time (Day 22 lesson —
  release bodies cost 10.7 MB before trimming):**
  `full_name`, `description`, `topics`, `stargazers_count`,
  `forks_count`, `open_issues_count`, `pushed_at`, `language`,
  `archived`, `html_url`. Per release: `tag_name`, `name`,
  `published_at`, `body` (truncated to **2,000 chars**), `draft`,
  `prerelease` (drop draft/prerelease releases from the cadence
  count and the NLP corpus). **Drop everything else** — in
  particular the full `owner`/`author` objects (keep `login` only),
  `assets`, `reactions`. One raw JSON per item:
  `data/raw/<item-slug>_meta.json` (e.g. `python_meta.json`,
  `react_meta.json`), expected < 100 KB each, total < 2 MB — inside
  the portfolio data rule (< 1 MB/file, < 5 MB/day folder).
- **Counts file:** one `data/raw/search_counts.json` with every query
  string, `total_count`, `incomplete_results`, and fetch timestamp —
  the frozen record of the volume indicators.
- **Cache / offline fallback:** fetch once, write the trimmed raw
  JSONs; pipeline supports `--offline` / `--use-cache` to rebuild
  processed data from committed raw files with no network.
  `data_source.json` records fetch date, endpoint list, items,
  per-item kept counts, and `synthetic: false`. An offline run must
  NOT clobber an existing `data_source.json` (Days 2/6 lesson) and
  must reproduce the processed files byte-identically from the
  committed raws.
- **Synthetic fallback (brief §4, seed 42) ONLY to clearly-marked
  synthetic files, never overwriting real data:** trigger is core
  quota still exhausted after waiting for `X-RateLimit-Reset` AND no
  `GITHUB_TOKEN` available, or the API returns 403/429 on every
  attempt. Parameters: 17 items × 3 years of synthetic new-repo
  counts, mirroring the probed magnitudes and growth shapes
  (languages 150k–7.3M/year, frameworks 4k–66k/year; growth rates
  from the probed ranges, Python/TypeScript-style fast growth for
  2–3 items, near-flat for the rest); flagship metadata (stars,
  forks, issues, `pushed_at` within 2026, release counts 4–40/year)
  from plausible ranges around the two verified flagships (cpython
  78,505★ / react 253,006★). Counts must be internally consistent
  (shares sum to 100%, CAGR matches the three yearly counts).
  Files `data/raw/*_synthetic.json`, same schema as the real raw
  files; `data_source.json` records `synthetic: true` + `seed: 42`;
  README + dashboard carry a visible "synthetic fallback data"
  label. The probe proved the API reachable (all 200s, zero 403s),
  so this is a contingency only.
- **Known API limitations, stated in the README (brief §1.5):**
  search caps pagination at 1,000 but `total_count` is the true
  total; `total_count` is an estimate for large result sets and can
  shift slightly between identical queries — record the fetched value
  and the fetch date, never present counts as exact censuses; language
  is GitHub's Linguist heuristic (primary language per repo), not a
  ground-truth label; framework identity is self-reported topics —
  inconsistent tagging; the 2025 language counts are in the millions
  (creation volume is dominated by forks, mirrors, student/homework
  and auto-generated repos, not production projects); release bodies
  vary wildly in length (React's are 144-char boilerplate) — the NLP
  step must tolerate near-empty documents; no private-repo, traffic,
  or clone data is available via the public REST API.
- **Attribution everywhere:** "Data: GitHub REST API
  (https://api.github.com), fetched 2026-12-01. Repository metadata ©
  the respective project owners; GitHub and the GitHub logo are
  trademarks of GitHub, Inc."
- **Known gaps from the researcher (carried, not repaired here):**
  only 2/17 flagships verified; 2023/2024 windows probed only for
  Python/JavaScript (+ 2024 TypeScript) — the coder fetches the rest
  on first run per §3. The probe's 3-year shape (Python +70.1%,
  JavaScript +19.2% YoY 2024→2025) is the sanity reference for the
  fetched windows.

### 3.1 Definitions (copied from brief §2 — the coder implements these exactly)

Reference date: **2026-12-01**. Trend windows: **2023, 2024, 2025**.

**Volume indicators (from search `total_count`, `per_page=1`).**
For each item *i* and year *y* ∈ {2023, 2024, 2025}:

- **New-repo count** `N(i, y)` = `total_count` from the search call
  for that item and year-window (§3).
- **Year-over-year growth** `g(i, y) = (N(i, y) − N(i, y−1)) /
  N(i, y−1)`, reported as a percentage with 1 decimal. 2023 has no
  growth value (no 2022 window in scope).
- **Cohort share** `s(i, y) = N(i, y) / Σ_j N(j, y)`, computed
  **separately within each group** (languages cohort = 9 languages;
  frameworks cohort = 8 frameworks). **Never mix the two cohorts in
  one share** — language counts and topic counts are measured on
  different bases (brief §5.4). Shares are computed from the
  **fetched** counts at build time, not copied from the brief's
  printed shares — see §12 item 5 for the one arithmetic discrepancy
  in the brief's printed language total.
- **3-year compound growth** `CAGR(i) = (N(i, 2025) / N(i, 2023))^(1/2)
  − 1`, reported only for items with all three windows fetched (all
  items, §3).

**Flagship-repo health indicators (from `GET /repos/{owner}/{repo}` +
`GET /repos/{owner}/{repo}/releases?per_page=100`).** Per flagship
repo, fetched once at build time:

- **Stars** `stars(i)` = `stargazers_count`; **forks** `forks(i)` =
  `forks_count`; **open issues** `issues(i)` = `open_issues_count`
  (labelled in the dashboard as "open issues + PRs" — `open_issues_count`
  counts open pull requests too, brief §1.1).
- **Recency** `days_since_push(i)` = (reference date 2026-12-01 −
  `pushed_at`) in whole days. A flagship pushed within the last 30
  days is "active"; 30–180 days "quiet"; >180 days "stale" — record
  the band, and always show the raw day count beside it.
- **Release cadence** `releases_365(i)` = count of releases with
  `published_at` in [2025-12-01, 2026-12-01]. If the releases call
  returns exactly 100 items, record `releases_365` as a **lower bound**
  (`≥100` in the window) — do not page further (core budget, §3).
- **Issues per 1k stars** `ips(i) = 1000 × issues(i) / stars(i)` — a
  scale-free maintenance-load proxy. (Verified examples: cpython
  9,380/78,505 → 119.5; react 1,652/253,006 → 6.5 — the spread itself
  is a finding, not an error.)
- **Group medians** (dashboard context, not per-item): median flagship
  stars and median flagship forks **within each group** (9 languages,
  8 frameworks). Per-item top-10-repo medians are **out of scope** —
  they would need 17 extra search calls (brief §5.8).

**Adoption-momentum score (the headline composite — exact formula).**
Computed **separately within each group** (languages, frameworks), so
a framework is never ranked against a language. All four components
are min–max normalised to [0, 1] within the group, then weighted:

| Component | Raw value | Normalisation (within group) | Weight |
|---|---|---|---|
| Growth | `g(i, 2025)` (YoY 2024→2025), **clipped to [−0.50, +2.00]** before normalising (TypeScript's probed +99.9% and Python's +70.1% are inside the clip) | min–max over the group | 0.40 |
| Scale | `log10(N(i, 2025))` | min–max over the group | 0.25 |
| Release cadence | `releases_365(i)` | min–max over the group | 0.20 |
| Recency | `a(i) = 1 − min(days_since_push(i), 365) / 365` | already in [0, 1]; no further normalisation | 0.15 |

**Formula:** `momentum(i) = 100 × (0.40·growth_norm +
0.25·scale_norm + 0.20·cadence_norm + 0.15·recency)`, reported 0–100
with 1 decimal. **Ranking is within-group only.** The score is a
*relative ranking inside this dashboard*, not an absolute measure of
adoption — the dashboard and README must say so next to the score,
with the weights shown. If a component is missing for an item (e.g. a
flagship returns 404 or has no releases), that item's score is
reported as **not computed** with the reason — never impute a
component value.

**Clustering (roadmap core skill: clustering).**

- **Method:** k-means on the 17 items' indicator profiles. Features
  per item (all from §3.1, no new fetching): `log10(N(i,2025))`,
  `g(i,2025)` (clipped [−0.50, +2.00]), cohort share `s(i,2025)`,
  `log10(stars(i))`, `log10(forks(i))`, `releases_365(i)`,
  `days_since_push(i)`. Standardise each feature with
  `StandardScaler` (z-scores) before clustering — the raw scales
  differ by orders of magnitude.
- **Parameters:** `KMeans(n_clusters=3, random_state=42, n_init=10)`
  (scikit-learn). **k = 3 is fixed** — with n = 17, k = 3 gives
  interpretable groups (expected shapes: high-volume incumbents /
  fast risers / steady niche) without over-splitting. Report the
  **silhouette score**; if it is < 0.25, report the clusters as
  "weakly separated" in `insights_summary.md` — do not raise k to
  chase separation.
- **Interpretation rule:** cluster labels are assigned **after**
  inspecting the centroids (e.g. "high volume, slow growth" vs
  "small base, fast growth") — never pre-assigned. The notebook shows
  the centroid table and a 2-D PCA scatter (first 2 components, for
  display only — clustering itself runs on the full standardised
  features).
- **Small-n caveat (state in README):** 17 items is a small clustering
  sample; the clusters describe *this set*, not a general taxonomy of
  languages/frameworks.

**NLP (roadmap core skill: NLP — descriptive only).**

- **Corpus (no new fetching — reuses §3 data):** per item, the
  flagship repo's `description` + `topics` + the `name` and `body` of
  every release in the last 365 days (from the already-fetched
  releases call). Bodies truncated to 2,000 chars each at fetch time.
- **Method (simple, documented, no external model):** lowercase →
  tokenise on non-letters → drop tokens < 3 chars → remove English
  stopwords (scikit-learn `ENGLISH_STOP_WORDS`) **plus** a documented
  project stopword list for changelog boilerplate (`release`,
  `version`, `fix`, `fixed`, `fixes`, `update`, `updated`, `change`,
  `changes`, `add`, `added`, `remove`, `removed`, `support`,
  `improve`, `improved`, `patch`, `minor`, `major`, `breaking`,
  `deps`, `dependency`, `dependencies`, `bump`, `chore`, `merge`,
  `pull`, `request`, `commit`, `github`, `readme`, `docs`, `test`,
  `tests`, `ci`) → count unigrams and bigrams → report the **top 10
  terms per item** and the **top 15 terms across all items**. The full
  stopword list lives in the code and is reproduced in
  `data/README.md`.
- **What it answers (descriptive only):** which words dominate each
  ecosystem's recent release notes — e.g. whether an item's releases
  talk about performance, security, or new APIs. It is **not** a topic
  model and **not** sentiment analysis; the README must not present it
  as either. Items whose release bodies are near-empty (React's
  144-char boilerplate, brief §1.1) will show few terms — report the
  corpus size (documents, tokens) per item alongside the top terms so
  thin results are visible, not hidden.

**Evaluation / validation (no ML model to score — validate the numbers
instead).**

- **Manual validation (tester, mandatory):** recompute one indicator
  by hand from the committed CSVs — e.g. Python's YoY 2024→2025
  growth from the two stored counts — and confirm it matches the
  dashboard to 0.1 pp. Record the check in `test_report.md`.
- **Consistency checks (notebook):** cohort shares sum to 100% within
  each group and year (±0.1 pp rounding); momentum scores lie in
  [0, 100]; every item has all three year-windows; flagship
  `pushed_at` is on/before the reference date.
- **Stability note:** re-fetching search `total_count` on a different
  day can shift counts slightly (brief §1.5.2) — the committed CSVs
  are the frozen record; the dashboard reads the CSVs, never the live
  API.

## 4. File tree (exact)

```
day-24-software-adoption-trend-dashboard/
├── README.md  requirements.txt  .gitignore  LICENSE  pyproject.toml
├── .pre-commit-config.yaml
├── research_brief.md  plan.md
├── checkpoint-stage1-researcher.md  checkpoint-stage2-planner.md
├── checkpoint-stage3-coder.md  checkpoint-stage4-tester.md
├── checkpoint-stage5-optimizer.md  checkpoint-stage6-publisher.md
├── coder_handoff.md  test_report.md  optimizer_handoff.md
├── publisher_handoff.md
├── data/
│   ├── README.md
│   ├── data_source.json
│   ├── raw/
│   │   ├── <item-slug>_meta.json  (×17, one per item,
│   │   │   e.g. python_meta.json, react_meta.json)
│   │   ├── search_counts.json
│   │   └── (only if API unreachable: <item-slug>_synthetic.json,
│   │        git-ignored, seed 42, clearly labelled)
│   └── processed/
│       ├── new_repo_counts.csv
│       ├── indicators.csv
│       ├── flagship_health.csv
│       ├── clusters.csv
│       ├── nlp_terms.csv
│       └── (data_source.json lives at data/ — see §12 item 8)
├── notebooks/analysis.ipynb
├── src/
│   ├── __init__.py
│   ├── data_pipeline.py
│   ├── indicators.py
│   ├── clustering.py
│   ├── nlp.py
│   ├── make_charts.py
│   └── app.py
├── outputs/
│   ├── insights_summary.md
│   └── charts/
│       ├── 01_trend_new_repos.png
│       ├── 02_momentum_ranking.png
│       ├── 03_cluster_scatter.png
│       └── 04_nlp_top_terms.png
├── screenshots/dashboard.png
└── tests/
    ├── conftest.py
    ├── test_pipeline.py
    ├── test_indicators.py
    ├── test_clustering.py
    ├── test_nlp.py
    ├── test_make_charts.py
    └── test_smoke.py
```

**FROZEN processed-file list (Day 19/20 lesson):** the 5 CSVs above
plus `data/data_source.json` are the complete processed set. No file
is added after the first pipeline run — if a chart or the app needs a
number, it reads one of these files. The pipeline writes exactly
these 5 CSVs (+ `data_source.json`) and nothing else.

- `data/processed/new_repo_counts.csv` — 51 rows: one per item × year
  (17 × 3). Columns: `item, group, year, new_repos, query,
  fetched_at`. `new_repos` is the frozen `total_count`.
- `data/processed/indicators.csv` — 17 rows, one per item. Columns:
  `item, group, n_2023, n_2024, n_2025, yoy_2024, yoy_2025,
  cagr_3y, share_2023, share_2024, share_2025, momentum,
  momentum_rank_within_group`. `momentum` is blank (not computed)
  with the reason recorded in `flagship_health.csv` if a component
  is missing.
- `data/processed/flagship_health.csv` — 17 rows, one per flagship.
  Columns: `item, group, flagship_repo, stars, forks, open_issues,
  issues_per_1k_stars, pushed_at, days_since_push, recency_band,
  releases_365, releases_365_lower_bound, flagship_status`
  (`verified` / `redirected` / `unresolved — health indicators
  dropped`).
- `data/processed/clusters.csv` — 17 rows, one per item. Columns:
  `item, group, cluster, cluster_label, silhouette_score`
  (same value on every row — the single overall score),
  plus the 7 standardised feature values used (`z_log_new_repos`,
  `z_growth_clipped`, `z_share`, `z_log_stars`, `z_log_forks`,
  `z_releases_365`, `z_days_since_push`).
- `data/processed/nlp_terms.csv` — top 10 terms per item (≤170 rows)
  plus the top 15 terms across all items (15 rows, `item = ALL`).
  Columns: `item, group, term, term_type (unigram/bigram), count,
  corpus_documents, corpus_tokens`. Corpus size is on every row so a
  thin corpus is visible.
- `data/data_source.json` — fetch date, endpoint list, items,
  per-item kept counts, `synthetic: false` (or `synthetic: true` +
  `seed: 42` when the synthetic fallback is used), quota state at
  fetch time (`/rate_limit` readings before/after).

**No SQLite DB this day** (see §12.2): the roadmap asks for a trend
explorer, not a trends database, and this plan's §8 has no SQL item,
so no `*.sqlite` file is built; the notebook and the app read the
CSVs. **No serialized model file** is committed: clustering is
recomputed in-memory from the CSVs (k-means is deterministic at
`random_state=42`), so the clusters are always reproducible from the
committed data.

## 5. Per-file responsibilities

- `src/data_pipeline.py` — live fetch (34 core + 51 search calls,
  paced per §3; quota order: `/rate_limit` first, fetch only when
  core `remaining` ≥ 40, else wait for `reset`; 429 → back off 60 s;
  403 with `X-RateLimit-Remaining: 0` → stop and resume after
  `X-RateLimit-Reset` from the per-item cache files; `GITHUB_TOKEN`
  fallback; synthetic only if both fail); trim fields at fetch time
  (§3) and write the 17 per-item raw JSONs + `search_counts.json`;
  build the 5 frozen processed CSVs + `data_source.json` from the
  raws; verify the 15 unverified flagships on first fetch per the
  §3 skip rule and record each outcome in `flagship_health.csv`.
  CLI: `--live | --offline | --use-cache`. No network in
  `--offline`. Offline run must not rewrite `data_source.json` when
  a live record exists (Days 2/6 lesson) and must reproduce the
  processed files byte-identically from the committed raws.
  Synthetic fallback writes `data/raw/*_synthetic.json` only, never
  overwriting real raws.
  `def fetch_flagship(item: str, repo: str) -> dict`
  `def fetch_search_count(qualifier: str, year: int) -> dict`
  `def trim_flagship(raw: dict) -> dict`
  `def build_processed(raw_dir: Path) -> None`
  `def main() -> None` (argparse for the three modes).
- `src/indicators.py` — pure functions reused by pipeline, notebook,
  app, and tests; no I/O except through explicit arguments:
  `def yoy_growth(current: int, previous: int) -> float`
  `def cagr(n_2023: int, n_2025: int) -> float`
  `def cohort_share(counts: dict[str, int]) -> dict[str, float]`
  (shares within one group only; raises on a mixed-group input);
  `def clip_growth(g: float) -> float` (clip to [−0.50, +2.00]);
  `def momentum_score(components: dict) -> float | None`
  (the §3.1 formula; `None` — never imputed — when any component is
  missing);
  `def recency_score(days_since_push: int) -> float`
  (`1 − min(days, 365) / 365`);
  `def recency_band(days_since_push: int) -> str`
  ("active" < 30 / "quiet" 30–180 / "stale" > 180);
  `def issues_per_1k_stars(issues: int, stars: int) -> float`.
  Every function returns `None`/empty on missing input, never raises
  on a single bad row (except the mixed-group guard in
  `cohort_share`, which is a programmer error).
- `src/clustering.py` — pure functions; no I/O except through
  explicit arguments:
  `def build_features(indicators: pd.DataFrame, health: pd.DataFrame) -> pd.DataFrame`
  (the 7 §3.1 features, growth clipped);
  `def run_kmeans(features: pd.DataFrame) -> tuple[np.ndarray, float, pd.DataFrame]`
  (`KMeans(n_clusters=3, random_state=42, n_init=10)` on
  `StandardScaler` z-scores; returns labels, silhouette score, and
  the centroid table in original feature units);
  `def pca_2d(features: pd.DataFrame) -> pd.DataFrame`
  (first 2 PCA components, display only).
  Cluster labels are assigned only after inspecting the centroids —
  the function returns cluster ids; the human-readable label lives in
  `clusters.csv` and is set by the pipeline after the centroid table
  is printed, never pre-assigned in code.
- `src/nlp.py` — pure functions; no I/O except through explicit
  arguments:
  `PROJECT_STOPWORDS: frozenset[str]` (the §3.1 changelog-boilerplate
  list, reproduced in `data/README.md`);
  `def tokenize(text: str) -> list[str]`
  (lowercase, tokenise on non-letters, drop tokens < 3 chars,
  drop English + project stopwords);
  `def top_terms(documents: list[str], n: int = 10) -> list[tuple[str, int]]`
  (unigram + bigram frequencies);
  `def build_corpus(description: str, topics: list[str], releases: list[dict]) -> list[str]`
  (description + topics + release `name` + `body`, draft/prerelease
  releases excluded).
  Returns empty lists (not an exception) for near-empty corpora such
  as React's 144-char release bodies.
- `src/make_charts.py` — draws the 4 charts from processed CSVs only,
  to scale, legible, 1280 px wide. `def main() -> None`.
- `src/app.py` — Streamlit language/framework trend explorer: reads
  processed CSVs + charts only — never the live API. Layout (§5.1):
  group toggle (Languages / Frameworks), item multi-select, metric
  selector (new repos / YoY growth / cohort share / momentum),
  KPI row, trend panel, momentum ranking table, cluster panel,
  flagship-health table, NLP panel, limitations panel, footer
  attribution; visible "synthetic fallback data" label if
  `data_source.json` says so.
- `notebooks/analysis.ipynb` — reads processed CSVs only; reproduces
  the headline numbers and the 4 charts inline; shows the centroid
  table and the PCA scatter; runs the §3.1 consistency checks
  (shares sum to 100% ±0.1 pp, momentum in [0, 100], all three
  windows present, `pushed_at` ≤ reference date); `_find_root()`
  from the notebook file location (Day 1 lesson); also executable
  from a copy without `data/raw/` (it never touches raw).
- `tests/conftest.py` — sys.path bootstrap (Day 17 fix: adds the day
  folder to `sys.path` so `src.*` imports resolve) + a small seeded
  synthetic fixture (test-only, clearly labelled; never written to
  `data/`).
- `tests/test_pipeline.py` — raw-file shape/constants (10 flagship
  fields kept, release body ≤ 2,000 chars, draft/prerelease releases
  dropped from cadence), processed-file existence/shape (51 rows in
  `new_repo_counts.csv`, 17 rows in `indicators.csv` /
  `flagship_health.csv` / `clusters.csv`), offline reproducibility
  (byte-identical processed files from committed raws), the §0
  threshold check (all 17 items present in the processed files —
  no item dropped by any support rule), flagship skip rule (an
  unresolved flagship yields blank momentum, not an exception).
- `tests/test_indicators.py` — indicator formulas vs. hand-computed
  values (YoY, CAGR, cohort share within one group only and summing
  to 1, growth clip at −0.50/+2.00, momentum formula on a hand-worked
  fixture incl. the 0.40/0.25/0.20/0.15 weights, recency score and
  band boundaries, issues-per-1k-stars incl. the verified cpython
  119.5 and react 6.5 examples), edge cases (missing component →
  momentum `None`, not imputed; 2023 has no YoY value).
- `tests/test_clustering.py` — k-means runs deterministically
  (`random_state=42`, same labels on repeat), k = 3, silhouette
  reported in [−1, 1], features are standardised (mean ≈ 0, std ≈ 1)
  before clustering, PCA output is 2-D for display only.
- `tests/test_nlp.py` — tokenisation (lowercase, non-letter split,
  < 3-char tokens dropped, English + project stopwords removed —
  incl. `release`/`fix`/`bump`), unigram/bigram counting on a
  fixture, near-empty corpus returns an empty term list (not an
  exception), corpus sizes reported per item.
- `tests/test_make_charts.py` — charts render from the processed
  CSVs (files exist, non-empty, PNG headers valid).
- `tests/test_smoke.py` — README embeds the 4 charts + dashboard
  preview, all referenced files exist, no secrets in tree.
- `requirements.txt` — pinned at optimizer time to the venv-verified
  versions (pandas, numpy, matplotlib, scikit-learn, streamlit,
  requests, pytest, pytest-cov, jupyter, nbformat). No new runtime
  dependency without a plan change. `src/requirements.txt` already
  forwards to it for Streamlit Cloud; do not list versions twice.

### 5.1 Streamlit dashboard layout (language/framework trend explorer)

- **Header:** title, reference date (2026-12-01), one-line scope
  statement ("New public repositories created per year on GitHub,
  2023–2025 — a flow indicator, not total repos or market share").
- **Controls (sidebar):** group toggle — Languages / Frameworks
  (default Languages); item multi-select (default: all 9 languages
  or all 8 frameworks in the chosen group); metric selector — new
  repos / YoY growth / cohort share / momentum; year display is
  fixed to 2023–2025 (no 2026 partial-year toggle unless labelled
  "partial year (to 2026-12-01)").
- **KPI row (for the selected group):** total new repos 2025,
  fastest YoY growth item (with %), top momentum item (with score),
  median flagship stars.
- **Trend panel:** line chart of the selected metric over 2023–2025
  for the selected items (languages and frameworks are never plotted
  on one shared axis or one shared share — separate panels per
  group); a toggle switches the trend view between absolute counts
  and cohort share.
- **Momentum panel:** within-group momentum ranking table (score,
  rank, and the four weighted components with the weights shown) +
  the "relative ranking inside this dashboard, not an absolute
  measure of adoption" note directly beside the score.
- **Cluster panel:** PCA scatter of the 17 items coloured by cluster,
  with the cluster label (assigned after inspecting centroids) and
  the silhouette score shown; the small-n caveat ("17 items — the
  clusters describe this set, not a general taxonomy") beside it.
- **Flagship-health table:** per selected item — flagship repo, stars,
  forks, open issues + PRs, issues per 1k stars, days since push
  with recency band, releases in the last 365 days (with the ≥100
  lower-bound flag where it applies). Group medians for stars/forks
  shown as context.
- **NLP panel:** top 10 terms per selected item (with corpus size —
  documents and tokens — beside the terms) and the top 15 terms
  across all items; labelled "descriptive word frequencies from
  release notes — not a topic model, not sentiment analysis".
- **Limitations panel:** the §7 limitations in short form, always
  visible (not behind a collapsed section), with the Vue lower-bound
  flag and the survivorship-bias note.
- **Footer:** the §3 attribution line; visible "synthetic fallback
  data" label if `data_source.json` says so.

### 5.2 Notebook structure (`notebooks/analysis.ipynb`)

1. Setup + `_find_root()` (Day 1 lesson) + load the 5 processed
   CSVs (never raw, never the live API).
2. Volume: new-repo counts per item/year; YoY + CAGR tables;
   cohort-share check (sums to 100% ±0.1 pp).
3. Momentum: component table, the §3.1 formula applied, within-group
   ranking; momentum-in-[0, 100] check.
4. Flagship health: stars/forks/issues, issues per 1k stars,
   recency bands, release cadence (incl. the ≥100 lower-bound flag);
   group medians.
5. Clustering: the 7 standardised features, k-means k = 3
   (`random_state=42`), silhouette score (+ the < 0.25 "weakly
   separated" flag), centroid table, cluster labels assigned after
   inspecting centroids, PCA scatter (display only), small-n caveat.
6. NLP: corpus sizes per item, top 10 terms per item, top 15 overall;
   the descriptive-only framing.
7. Consistency checks + limitations (§7) + findings (carried into
   `outputs/insights_summary.md`).

## 6. Charts (4, all embedded in the day README Visuals section at build time)

1. `01_trend_new_repos.png` — new repos created per year, 2023–2025,
   one line per item, **two panels** (languages / frameworks — never
   one shared axis or share, brief §5.4); annotated with the 2025
   value per item; caption states the counts are new-repo creation
   flow, not total repos.
2. `02_momentum_ranking.png` — horizontal bar chart of the
   adoption-momentum score (0–100, 1 decimal) ranked within group,
   **two panels** (languages / frameworks); weights (0.40/0.25/0.20/
   0.15) in the caption; items with momentum not computed named in
   the caption with the reason, not silently omitted.
3. `03_cluster_scatter.png` — 2-D PCA scatter of the 17 items
   coloured by cluster, labelled with item names and the cluster
   labels assigned after inspecting centroids; silhouette score
   annotated; caption carries the small-n caveat.
4. `04_nlp_top_terms.png` — top 15 terms across all items (horizontal
   bars, counts annotated), with a footnote giving the per-item corpus
   sizes and the descriptive-only framing ("word frequencies from
   release notes — not a topic model, not sentiment analysis").

## 7. Insights brief (outputs/insights_summary.md + README findings)

One short brief: the 17 items and their 2025 new-repo counts; headline
YoY growth and CAGR per item (fastest/slowest within each group);
within-group momentum ranking with the score and its weights; the
3 clusters with their centroid-derived labels and the silhouette
score (and the "weakly separated" flag if < 0.25); flagship-health
highlights (stars/forks extremes, issues-per-1k-stars spread, recency
bands, release cadence); NLP top terms per item and overall, with
corpus sizes; plus **3 findings** (e.g. which items are rising on
flow vs on momentum, what the clusters say, what the release notes
talk about) and **1 actionable recommendation** (e.g. what a reader
choosing a stack should check next, given what these indicators cannot
prove). Every number traceable to `new_repo_counts.csv` /
`indicators.csv` / `flagship_health.csv` / `clusters.csv` /
`nlp_terms.csv`. One line notes the Vue lower-bound flag, and one line
notes any flagship unresolved at fetch time (brief §3 skip rule).

**Sampling limitations (§5 of the brief — carried verbatim in
substance, and disclosed on every surface):** (1) search caps
pagination at 1,000; `total_count` is an estimate — counts are a
black-box total, never a sampled list; (2) unauthenticated rate limits
(60 core/hr, 10 search/min) and a shared egress IP — the committed
CSVs are the frozen record; (3) language is GitHub's Linguist
heuristic — primary-language counts, not uses-language counts;
(4) framework identity via self-reported topics is inconsistent —
framework counts are lower bounds with uneven coverage (Vue) and are
**not comparable in level to language counts**; (5) survivorship bias
— deleted repos are invisible, so historical windows undercount and
YoY growth rates are **upper bounds on true creation growth**;
(6) stars are a popularity proxy, not adoption; (7) 2023–2025 windows
describe recent creation *flow*, not the installed base — charts are
labelled "new repos created per year", never "total repos" or "market
share"; (8) per-item top-10-repo medians are out of scope — flagship
health is a single-repo view per item; (9) the NLP corpus is release
notes, not code or discussion — top terms describe what maintainers
*announce*, and corpus sizes are shown beside the terms.

**Where each limitation is disclosed:** README (Limitations section,
full text); `outputs/insights_summary.md` (short form, all 9);
`notebooks/analysis.ipynb` (section 7, all 9); the dashboard
(Limitations panel, short form, always visible — §5.1). The Vue
lower-bound flag appears additionally in chart 01's caption and in
the flagship-health table. No surface may present a count, a share,
a momentum score, or an NLP term list without its limitation context
within one screen/section of it.

## 8. Success criteria checklist (from the roadmap — all must pass)

- [ ] Problem statement + audience written (README)
- [ ] Data provenance documented (data/README.md, incl. the 17-item
      list, fetch budget, quota state, per-item kept counts, and the
      flagship-verification outcomes)
- [ ] 2+ labelled charts produced (4 produced)
- [ ] 3 findings + 1 actionable recommendation
      (outputs/insights_summary.md)
- [ ] README with setup instructions, sample outputs, limitations
- [ ] No credentials in the repo; no huge files committed (raw JSONs
      under 1 MB each, day total under 5 MB, per plan §3)
- [ ] One metric manually validated and recorded (tester hand-checks
      one indicator — e.g. Python's YoY 2024→2025 growth — from the
      committed CSVs, recomputed by hand and recorded in
      `test_report.md`)
- [ ] Pipeline runs end-to-end from a clean checkout (`--live`
      re-downloads; `--offline` replays from cache, byte-identical)
- [ ] Notebook runs top-to-bottom without errors (reads processed
      CSVs only; also executable from a copy without `data/raw/`)
- [ ] Momentum formula implemented exactly as specified (§3.1:
      0.40/0.25/0.20/0.15 weights, growth clipped [−0.50, +2.00],
      min–max normalised within group, ranking within-group only);
      clustering k = 3, `random_state=42`, silhouette score reported;
      NLP descriptive-only (no topic-model / sentiment claims)
- [ ] Sampling limitations disclosed on every surface (README,
      insights summary, notebook, dashboard — §7)

## 9. Risks & mitigations

- Core quota may already be partly consumed at build time (probe
  started at `remaining 25`) → follow the §3 order strictly: check
  `/rate_limit` first, fetch only when remaining ≥ 40, wait for
  `reset` if 0, `GITHUB_TOKEN` second, synthetic third. Fetch once,
  cache per item, resume from cache; never retry in a loop.
- Search is 10/min — the 51-call plan takes ~6 min paced, not a quota
  breach (§3 decision). If a search call 429s, back off 60 s and
  resume from the per-item cache; do not shorten the pacing to
  "catch up".
- 15/17 flagships were never probe-verified → coder verifies each on
  first fetch per the §3 skip rule; an unresolved flagship drops its
  health indicators and its momentum (not computed, reason recorded),
  not the item.
- 2023/2024 windows for 7 languages and all 8 frameworks were never
  probe-measured → coder fetches them per §3; the probe's 3-year
  shape (Python +70.1%, JavaScript +19.2% YoY 2024→2025) is the sanity
  reference — a fetched window wildly off that shape is re-checked
  once against the raw `search_counts.json` before being trusted.
- `total_count` is an estimate and can shift slightly between
  identical queries → the committed CSVs are the frozen record; the
  dashboard reads the CSVs, never the live API.
- Vue's topic count undercounts (brief §1.3) → flagged as a lower
  bound everywhere (§0, §7), never "corrected" by inventing a count.
- React's release bodies are 144-char boilerplate → the NLP step
  must tolerate near-empty corpora and show corpus sizes (§3.1);
  a thin term list is a finding, not a failure.
- A flagship returning exactly 100 releases makes `releases_365` a
  lower bound → record `≥100`, do not page further (core budget).
- Live fetch may be killed by a service restart (Day 20 lesson) →
  complete from the verbatim downloads via `--offline` and document
  it.
- Validate counts `data/` on disk → the 17 raw JSONs +
  `search_counts.json` are committed, so the validator's data-size
  check reads them directly; note any false FAIL, do not weaken the
  scanner.

## 10. Build order

researcher (done) → planner (this file) → coder (venv, pipeline,
indicators, clustering, NLP, charts, app, notebook, tests, gates) →
tester (independent re-verification + smoke + hand-validation) →
optimizer (gaps only, re-run gates) → publisher (stage PNGs first,
then text push — STAGING ONLY in this run, no GitHub writes).

## 11. Quality gates the coder must pass (before handoff)

- `black --check` + `ruff check` clean (from inside the day folder).
- `mypy src tests` clean — run from inside the day folder,
  strict-by-default (`disallow_untyped_defs = true` in
  `pyproject.toml`); do NOT run mypy from inside `src/` and do NOT set
  `mypy_path = "src"` (AGENTS.md mypy rule).
- `pytest --cov=src` passes with coverage at/above the threshold of
  **30** (CHANGELOG.md "Coverage" section: lowest published day, Day 08,
  measures 34.94%, rounded down to the nearest 5 → 30; a floor, not a
  target). Invoke as `--cov=src --cov-fail-under=30`. Run from the day
  folder **AND** from the repo root (Day 17 lesson: the orchestrator's
  `validate` re-runs pytest from the repo root).
- Notebook runs top-to-bottom with `nbconvert` exit 0, 0 error cells —
  and also from a copy without `data/raw/` (it never touches raw).
- Streamlit smoke: fresh port **8502+** (never 8501), HTTP 200 on `/`
  and on `/_stcore/health`, real full-page screenshot to
  `screenshots/dashboard.png`, server killed + port verified free.
- Orchestrator `validate` **11/11** from inside the day folder.
- `tests/conftest.py` adds the day folder to `sys.path` (Day 17 fix).
- Chart images must be EMBEDDED in the README Visuals section at build
  time (not linked to an external host).
- `.gitignore` must NOT exclude `data/` — only
  `data/raw/*_synthetic.json` is git-ignored (already in the scaffold
  `.gitignore`); diff it against this plan before sign-off (Day 1
  lesson).

## 12. Brief-vs-plan differences (plan wins)

1. **Threshold rule decided: none.** The brief (§1.3) says any support
   rule "must be checked against these counts" without setting one.
   The plan sets it explicitly in §0: no minimum-support rule applies
   to items; all 17 are retained. The check result (smallest count
   Vue 4,322 — 86× the Day 23 ≥50 threshold) is recorded in §0 and in
   `checkpoint-stage2-planner.md`.
2. **Call plan decided: 51 search calls.** The brief (§3) presents the
   51-call plan as the default and the ≤30 cut as not recommended
   without formally deciding. The plan decides: the 51-call plan is
   adopted, the ≤30 cut is rejected (§3), with the pacing rule (≥ 7 s
   between search calls, back off 60 s on 429, stop and wait for the
   reset time in headers on core 403).
3. **No SQLite DB.** Day 22's plan added a SQLite DB because that day's
   §8 checklist required SQL queries. This day's roadmap entry asks
   for a trend explorer, not a database, and this plan's §8 has no SQL
   item, so no `*.sqlite` file is built and the notebook/app read the
   CSVs. Storage format only — no analysis is lost.
4. **No serialized model file.** The brief does not specify how the
   clustering is persisted. The plan fixes it: no `*.joblib` / `*.pkl`
   is committed; clustering is recomputed in-memory from the CSVs at
   `random_state=42`. Storage format only — the features, k, and seed
   are exactly the brief's (§3.1).
5. **Brief's printed 9-language 2025 total does not sum — recompute
   from fetched counts.** Brief §1.3 prints a 9-language cohort total
   of 23,297,469 for 2025, but the nine listed 2025 counts sum to
   23,540,972 (difference 243,503 — exactly the Rust count). The
   brief's printed shares (e.g. JavaScript 31.4%, Python 29.5%) are
   consistent with its printed total, not with the sum of its listed
   counts. The plan therefore fixes the rule: cohort shares are
   computed at build time from the **fetched** counts in
   `new_repo_counts.csv` (sum of the nine fetched N(i,2025)), and the
   brief's printed total/shares are not copied. The tester verifies
   shares sum to 100% (±0.1 pp) from the committed CSVs. The
   framework cohort total (152,207) does sum correctly and is
   unaffected.
6. **Frozen processed files fixed as 5 CSVs + `data_source.json`.**
   The brief defines the metrics but not their on-disk form. The plan
   fixes the frozen set (§4): `new_repo_counts.csv`,
   `indicators.csv`, `flagship_health.csv`, `clusters.csv`,
   `nlp_terms.csv`, plus `data/data_source.json`. The momentum
   components, cluster features, and NLP corpus sizes are files, not
   just notebook values, so the tester can hand-validate from them.
7. **Chart set fixed to 4 named charts.** The brief requires the PCA
   scatter and the NLP top terms reported; the plan names all four
   charts (§6), requires two-panel (per-group) rendering on charts 01
   and 02, and requires the Vue lower-bound flag and the
   not-computed momentum reasons named in captions, not silently
   omitted.
8. **`data_source.json` location fixed at `data/`.** The brief (§3)
   describes the file without fixing its path; the Day 23 plan put it
   in `data/processed/`. This plan puts it at `data/data_source.json`
   (the Day 1 convention in `AGENTS.md`), so the offline rule ("must
   not clobber an existing `data_source.json`") and the app's
   synthetic-label check both read one canonical path.

## 13. Token note

One verification, reused everywhere: the researcher's probe (30
requests, brief §1) is the only live API verification this day — the
coder fetches, the tester verifies the coder's run, nobody re-probes.
The optimizer and publisher reuse the tester's verified figures
verbatim (counts, YoY/CAGR, momentum scores, silhouette score, row
counts); nobody recomputes a finding from scratch — a spot-check from
the committed CSVs is the most that is ever needed. Each handoff
carries its own output + the one upstream file the next role must read
(brief + plan for the coder, report for the optimizer), not the whole
history. Minimal edits: fix clear gaps only; do not refactor working
code; do not add dependencies; do not re-run a live API fetch when the
data is already verified in the tree.
