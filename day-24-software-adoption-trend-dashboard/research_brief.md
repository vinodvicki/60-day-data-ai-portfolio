# Day 24 — Software Adoption Trend Dashboard: Research Brief

**Status:** VERIFIED — researcher probe complete 2026-12-01 (Tuesday).
**Sector:** Technology & Software, Phase 2 (Days 16–30).
**Roadmap entry (verbatim, build only this):** "Day 24 — Software Adoption Trend Dashboard. Problem / analysis: Compare public indicators of language/framework activity while discussing sampling limitations. GitHub deliverable: Language and framework trend explorer." Section core skills: GitHub API, NLP, clustering, data engineering. Suggested data: GitHub REST API, publicly available repository metadata.
**Business question:** Which programming languages and frameworks are gaining (or losing) public activity on GitHub — measured with transparent, reproducible indicators — and what do those indicators *not* prove about real-world adoption?

## 1. Data source — verified by probe

- **Source:** GitHub REST API, base URL `https://api.github.com`.
- **Docs / attribution:** https://docs.github.com/en/rest — "GitHub REST API". No API key required for the unauthenticated tier used here. Attribute in README and `data/README.md` as: "Data: GitHub REST API (https://api.github.com), fetched 2026-12-01, unauthenticated."
- **Auth:** none. Optional override: `GITHUB_TOKEN` env var (personal access token, never committed, never written to any file) raises core limit 60 → 5,000 req/hr and search 10 → 30 req/min (documented standard; the probe itself ran unauthenticated). The coder's fetch must work unauthenticated; the token is a fallback only.
- **Probe:** one lean pass, 2026-12-01, unauthenticated, `Accept: application/vnd.github+json`, `User-Agent: day24-research-probe`. **Total probe: 30 requests — 3 core calls (2 repo metadata + 1 releases verification), 24 search calls, 3 free `rate_limit` calls.** No example solutions were fetched and nothing was copied; endpoints only. Probe script kept at `~/workspace/day24_probe.py`; raw probe log at `~/workspace/day24_probe_log.jsonl`.

### 1.1 Endpoints verified (all HTTP 200)

| Endpoint | Purpose | Verified behaviour |
|---|---|---|
| `GET /rate_limit` | Quota check | Free — does not consume quota. Returns `resources.core` and `resources.search` with `limit`, `remaining`, `reset` (epoch), `used`. |
| `GET /repos/{owner}/{repo}` | Flagship-repo metadata | Returns `stargazers_count`, `forks_count`, `open_issues_count`, `pushed_at`, `language`, `archived`, `description`, `topics`. Verified 200 for `python/cpython` and `react/react` (§1.3). **Caveat:** `open_issues_count` counts open pull requests too (Day 22 §1.3.2). |
| `GET /repos/{owner}/{repo}/releases?per_page=100` | Release cadence + NLP corpus | Returns releases newest-first with `tag_name`, `name`, `published_at`, `body`. Verified 200 for `react/react` (5 requested, 5 returned; e.g. `v19.3.1`, published 2026-10-14, body 144 chars). **Cap:** at most 100 releases per page — if exactly 100 are returned, the 365-day count is a lower bound; record that. Release bodies vary wildly in length (React's are 144-char boilerplate; others run to thousands of chars) — the NLP step must handle near-empty bodies (§2.5). |
| `GET /search/repositories?q=language:{lang}+created:{start}..{end}&per_page=1` | New-repo counts per language per year-window | Returns `total_count` (true total, not capped at the 1,000-result pagination cap) and `incomplete_results: false`. Date-range qualifier works (§1.3). Verified 200 for all 9 candidate languages × the probed windows. |
| `GET /search/repositories?q=topic:{fw}+created:{start}..{end}&per_page=1` | New-repo counts per framework per year-window | Same shape; `total_count` is the count of repos tagged with that topic and created in the window. Verified 200 for all 8 candidate frameworks (2025 window). **Topic is self-reported** — see §5. |

### 1.2 Rate limits — observed, not assumed

- **Core:** 60 req/hr unauthenticated. **Probe start already read `limit 60, remaining 25, used 35`** — the shared egress IP's hour was partly consumed before this probe began (window reset at epoch 1796133620 = 2026-12-01 06:00:20 PST). **No 403s in this probe** (contrast Day 23, which started at `remaining 0` and hit 18 core 403s). During the probe the hour rolled over: the closing `rate_limit` read showed `remaining 60, used 0`, reset 2026-12-01 07:00:20 PST. A later follow-up read (after the releases check) showed core `remaining 53, used 7`, reset 2026-12-01 06:33:03 PST — the shared IP consumes quota between our calls, so **never assume a full 60; always check `/rate_limit` first**.
- **Search:** separate bucket, **10 req/min unauthenticated** — confirmed in the `X-RateLimit-Limit: 10` response header and in `/rate_limit` (`search.limit 10`). After each search call the header read `remaining 9`. Search calls do **not** consume the 60/hr core quota. All 24 probe search calls returned 200. Closing read: search `remaining 10, used 0`, reset 2026-12-01 06:03:03 PST.
- **Rule for the coder:** check `/rate_limit` first; fetch only when core `remaining` ≥ 40 (the §3 budget is 34 core calls). If core `remaining` is 0, wait until the `reset` epoch before fetching — do not hammer retries. Pace core calls ~1–2 s apart, search calls ≥ 7 s apart (10/min = 1 per 6 s; 7 s leaves margin). On HTTP 403 with `X-RateLimit-Remaining: 0`, stop and resume after `X-RateLimit-Reset`, picking up from the per-item cache files. If the core quota is still exhausted at build time, use `GITHUB_TOKEN` (fallback only, never committed); synthetic fallback (§4) only if both fail.
- **Token override:** `GITHUB_TOKEN` env var → core 5,000/hr, search 30/min. Optional, never required, never committed.

### 1.3 Candidate coverage — per-item probe counts (the gate)

Windows are full calendar years (2023, 2024, 2025 are all complete as of the 2026-12-01 probe date). 2026 is a partial year — **excluded** from the trend windows (§2.1).

**Languages — `language:{lang} created:YYYY-01-01..YYYY-12-31`, `total_count`:**

| # | Language | 2023 | 2024 | 2025 | YoY 2023→2024 | YoY 2024→2025 | 2025 share of 9-lang cohort |
|---|---|---|---|---|---|---|---|
| 1 | JavaScript | 5,841,760 | 6,144,960 | 7,322,585 | +5.2% | +19.2% | 31.4% |
| 2 | Python | 3,213,664 | 4,035,345 | 6,865,435 | +25.6% | +70.1% | 29.5% |
| 3 | TypeScript | — (not probed) | 2,251,207 | 4,500,458 | — | +99.9% | 19.3% |
| 4 | Java | — (not probed) | — (not probed) | 2,630,674 | — | — | 11.3% |
| 5 | C# (`language:c%23` — URL-encoded `#`) | — | — | 1,080,086 | — | — | 4.6% |
| 6 | Go | — | — | 389,466 | — | — | 1.7% |
| 7 | Kotlin | — | — | 355,777 | — | — | 1.5% |
| 8 | Rust | — | — | 243,503 | — | — | 1.0% |
| 9 | Swift | — | — | 152,988 | — | — | 0.7% |
| **Total (9-lang cohort)** | | | | **23,297,469** | | | |

**Frameworks — `topic:{fw} created:2025-01-01..2025-12-31`, `total_count`:**

| # | Framework | 2025 new repos (topic-tagged) | Share of 8-framework cohort |
|---|---|---|---|
| 1 | React (`topic:react`) | 65,704 | 43.2% |
| 2 | Next.js (`topic:nextjs`) | 35,361 | 23.2% |
| 3 | Spring Boot (`topic:spring-boot`) | 13,765 | 9.0% |
| 4 | Flask (`topic:flask`) | 12,056 | 7.9% |
| 5 | Django (`topic:django`) | 8,364 | 5.5% |
| 6 | Laravel (`topic:laravel`) | 6,748 | 4.4% |
| 7 | Angular (`topic:angular`) | 5,887 | 3.9% |
| 8 | Vue (`topic:vue`) | 4,322 | 2.8% |
| **Total (8-framework cohort)** | | **152,207** | |

**Flagship repos verified (metadata, HTTP 200):**

| Repo | Stars | Forks | Open issues* | Last push | Primary language |
|---|---|---|---|---|---|
| `python/cpython` | 78,505 | 36,491 | 9,380 | 2026-12-01T13:50:54Z | Python |
| `react/react` | 253,006 | 51,900 | 1,652 | 2026-12-01T03:03:31Z | JavaScript |

\* `open_issues_count` includes open pull requests (§1.1).

**Reading the gate:** **no candidate is thin.** The smallest count in the whole set is Vue at 4,322 repos in 2025 — still 200× the Day 23 danger threshold (≥20) and 4,300× the Day 23 collapse threshold (≥50). The planner's minimum-support rule therefore cannot collapse the set the way Day 23's ≥50 rule collapsed a model to one class; any support rule the planner sets must be checked against *these* counts, and the counts say the full 9-language / 8-framework set is supportable. **Vue is flagged, not rejected:** its topic count (4,322) is an order of magnitude below React (65,704) in a way that contradicts the known ecosystem — the `topic:vue` qualifier demonstrably undercounts (many Vue repos tag `vuejs`, `vue3`, or no topic at all), so Vue's count is a lower bound and its trend must be read with its flagship repo (`vuejs/vue`) alongside it (§5.4). **Swift** is included as a 9th language (152,988 in 2025) so the set is not only the top 8 by volume; the coder fetches 2023/2024 windows for Swift too (§3).

### 1.4 Flagship repos per item (canonical — no search needed to find them)

One flagship repo per item, used for stars/forks/issues/recency/release-cadence/NLP (§2). All are the canonical, well-known home repos; the coder verifies each with one `GET /repos/{owner}/{repo}` call and records a 404/redirect (e.g. `apple/swift` → `swiftlang/swift`) if any name has moved:

| Item | Flagship repo |
|---|---|
| Python | `python/cpython` (verified §1.3) |
| JavaScript | `nodejs/node` (runtime — JavaScript has no single home repo) |
| TypeScript | `microsoft/TypeScript` |
| Java | `openjdk/jdk` |
| C# | `dotnet/runtime` |
| Go | `golang/go` |
| Rust | `rust-lang/rust` |
| Kotlin | `JetBrains/kotlin` |
| Swift | `swiftlang/swift` |
| React | `react/react` (verified §1.3) |
| Next.js | `vercel/next.js` |
| Spring Boot | `spring-projects/spring-boot` |
| Flask | `pallets/flask` |
| Django | `django/django` |
| Laravel | `laravel/laravel` |
| Angular | `angular/angular` |
| Vue | `vuejs/vue` |

### 1.5 Known API limitations (recorded, to be stated in the README — see §5 for the full discussion)

1. **Search returns at most 1,000 results for pagination, but `total_count` is the true total.** The coder needs counts only from search, never pages beyond the first — always `per_page=1`.
2. **`total_count` is an estimate** for large result sets and can shift slightly between identical queries; record the fetched value and the fetch date, and never present counts as exact censuses.
3. **Language is GitHub's Linguist heuristic** (primary language per repo), not a ground-truth label.
4. **Framework identity is self-reported topics** — inconsistent tagging (§1.3 Vue note).
5. **The 2025 language counts are in the millions** (JavaScript 7.3M, Python 6.9M) — creation volume is dominated by forks, mirrors, student/homework repos and auto-generated repos, not by production projects. The indicator measures *repository-creation volume*, not developers or production usage.
6. **Release bodies vary in length** (React's are 144-char boilerplate) — the NLP step must tolerate near-empty documents (§2.5).
7. **No private-repo, traffic, or clone data is available** via the public REST API — stars/forks/issues are the only public popularity signals.

## 2. Definitions (roadmap entry only — no models beyond what is defined here)

Reference date for all windows: **2026-12-01** (probe/fetch date). Trend windows: full calendar years **2023, 2024, 2025**. 2026 is partial — excluded from trend windows; a 2026-to-date count may be shown in the dashboard only if labelled "partial year (to 2026-12-01)".

### 2.1 Volume indicators (from search `total_count`, `per_page=1`)

For each item *i* and year *y* ∈ {2023, 2024, 2025}:

- **New-repo count** `N(i, y)` = `total_count` from `GET /search/repositories?q={qualifier(i)}+created:{y}-01-01..{y}-12-31&per_page=1`, where `qualifier(i)` is `language:{lang}` for languages and `topic:{fw}` for frameworks. C# must be URL-encoded as `language:c%23`.
- **Year-over-year growth** `g(i, y) = (N(i, y) − N(i, y−1)) / N(i, y−1)`, reported as a percentage with 1 decimal. 2023 has no growth value (no 2022 window in scope).
- **Cohort share** `s(i, y) = N(i, y) / Σ_j N(j, y)`, computed **separately within each group** (languages cohort = 9 languages; frameworks cohort = 8 frameworks). Never mix the two cohorts in one share — language counts and topic counts are measured on different bases (§5).
- **3-year compound growth** `CAGR(i) = (N(i, 2025) / N(i, 2023))^(1/2) − 1`, reported only for items with all three windows fetched (all items, §3).

### 2.2 Flagship-repo health indicators (from `GET /repos/{owner}/{repo}` + `GET /repos/{owner}/{repo}/releases?per_page=100`)

Per flagship repo, fetched once at build time:

- **Stars** `stars(i)` = `stargazers_count`; **forks** `forks(i)` = `forks_count`; **open issues** `issues(i)` = `open_issues_count` (labelled in the dashboard as "open issues + PRs" — see §1.1 caveat).
- **Recency** `days_since_push(i)` = (reference date 2026-12-01 − `pushed_at`) in whole days. A flagship pushed within the last 30 days is "active"; 30–180 days "quiet"; >180 days "stale" — record the band, and always show the raw day count beside it.
- **Release cadence** `releases_365(i)` = count of releases with `published_at` in [2025-12-01, 2026-12-01]. If the releases call returns exactly 100 items, record `releases_365` as a **lower bound** (`≥100` in the window) — do not page further (core budget, §3).
- **Issues per 1k stars** `ips(i) = 1000 × issues(i) / stars(i)` — a scale-free maintenance-load proxy. (Verified examples: cpython 9,380/78,505 → 119.5; react 1,652/253,006 → 6.5 — the spread itself is a finding, not an error.)
- **Group medians** (dashboard context, not per-item): median flagship stars and median flagship forks **within each group** (9 languages, 8 frameworks). Per-item top-10-repo medians are **out of scope** — they would need 17 extra search calls (§5.8).

### 2.3 Adoption-momentum score (the headline composite — exact formula)

Computed **separately within each group** (languages, frameworks), so a framework is never ranked against a language. All four components are min–max normalised to [0, 1] within the group, then weighted:

| Component | Raw value | Normalisation (within group) | Weight |
|---|---|---|---|
| Growth | `g(i, 2025)` (YoY 2024→2025), **clipped to [−0.50, +2.00]** before normalising (tames outliers — TypeScript's probed +99.9% is inside the clip; Python's +70.1% is inside) | min–max over the group | 0.40 |
| Scale | `log10(N(i, 2025))` | min–max over the group | 0.25 |
| Release cadence | `releases_365(i)` | min–max over the group | 0.20 |
| Recency | `a(i) = 1 − min(days_since_push(i), 365) / 365` | already in [0, 1]; no further normalisation | 0.15 |

**Formula:** `momentum(i) = 100 × (0.40·growth_norm + 0.25·scale_norm + 0.20·cadence_norm + 0.15·recency)`, reported 0–100 with 1 decimal. **Ranking is within-group only.** The score is a *relative ranking inside this dashboard*, not an absolute measure of adoption — the dashboard and README must say so next to the score, with the weights shown. If a component is missing for an item (e.g. a flagship returns 404 or has no releases), that item's score is reported as **not computed** with the reason — never impute a component value.

### 2.4 Clustering angle (roadmap core skill: clustering)

- **Method:** k-means on the 17 items' indicator profiles. Features per item (all from §2.1–§2.2, no new fetching): `log10(N(i,2025))`, `g(i,2025)` (clipped [−0.50, +2.00]), cohort share `s(i,2025)`, `log10(stars(i))`, `log10(forks(i))`, `releases_365(i)`, `days_since_push(i)`. Standardise each feature with `StandardScaler` (z-scores) before clustering — the raw scales differ by orders of magnitude.
- **Parameters:** `KMeans(n_clusters=3, random_state=42, n_init=10)` (scikit-learn). **k = 3** is fixed — with n = 17, k = 3 gives interpretable groups (expected shapes: high-volume incumbents / fast risers / steady niche) without over-splitting. Report the **silhouette score**; if it is < 0.25, report the clusters as "weakly separated" in `insights_summary.md` — do not raise k to chase separation.
- **Interpretation rule:** cluster labels are assigned **after** inspecting the centroids (e.g. "high volume, slow growth" vs "small base, fast growth") — never pre-assigned. The notebook shows the centroid table and a 2-D PCA scatter (first 2 components, for display only — clustering itself runs on the full standardised features).
- **Small-n caveat (state in README):** 17 items is a small clustering sample; the clusters describe *this set*, not a general taxonomy of languages/frameworks.

### 2.5 NLP angle (roadmap core skill: NLP)

- **Corpus (no new fetching — reuses §2.2 data):** per item, the flagship repo's `description` + `topics` + the `name` and `body` of every release in the last 365 days (from the already-fetched releases call). Bodies truncated to 2,000 chars each at fetch time.
- **Method (simple, documented, no external model):** lowercase → tokenise on non-letters → drop tokens < 3 chars → remove English stopwords (scikit-learn `ENGLISH_STOP_WORDS`) **plus** a documented project stopword list for changelog boilerplate (`release`, `version`, `fix`, `fixed`, `fixes`, `update`, `updated`, `change`, `changes`, `add`, `added`, `remove`, `removed`, `support`, `improve`, `improved`, `patch`, `minor`, `major`, `breaking`, `deps`, `dependency`, `dependencies`, `bump`, `chore`, `merge`, `pull`, `request`, `commit`, `github`, `readme`, `docs`, `test`, `tests`, `ci`) → count unigrams and bigrams → report the **top 10 terms per item** and the **top 15 terms across all items**. The full stopword list lives in the code and is reproduced in `data/README.md`.
- **What it answers (descriptive only):** which words dominate each ecosystem's recent release notes — e.g. whether an item's releases talk about performance, security, or new APIs. It is **not** a topic model and **not** sentiment analysis; the README must not present it as either. Items whose release bodies are near-empty (React's 144-char boilerplate, §1.1) will show few terms — report the corpus size (documents, tokens) per item alongside the top terms so thin results are visible, not hidden.

### 2.6 Evaluation / validation (no ML model to score — validate the numbers instead)

- **Manual validation (tester, mandatory):** recompute one indicator by hand from the committed CSVs — e.g. Python's YoY 2024→2025 growth from the two stored counts — and confirm it matches the dashboard to 0.1 pp. Record the check in `test_report.md`.
- **Consistency checks (notebook):** cohort shares sum to 100% within each group and year (±0.1 pp rounding); momentum scores lie in [0, 100]; every item has all three year-windows; flagship `pushed_at` is on/before the reference date.
- **Stability note:** re-fetching search `total_count` on a different day can shift counts slightly (§1.5.2) — the committed CSVs are the frozen record; the dashboard reads the CSVs, never the live API.

## 3. Fetch plan for the coder (fits unauthenticated)

Reference date 2026-12-01. All counts use `per_page=1` (counts only, no pagination).

| Call | Count | Bucket |
|---|---|---|
| `GET /rate_limit` (before + after) | 2, free | — |
| `GET /repos/{owner}/{repo}` — 17 flagships (§1.4) | 17 | core |
| `GET /repos/{owner}/{repo}/releases?per_page=100` — 17 flagships | 17 | core |
| **Core subtotal** | **34 (+ 2 free)** | (26 spare of the 60/hr budget) |
| `GET /search/repositories?q=language:{lang}+created:{y}..` — 9 languages × 3 years | 27 | search |
| `GET /search/repositories?q=topic:{fw}+created:{y}..` — 8 frameworks × 3 years | 24 | search |
| **Search subtotal** | **51 calls at ≥ 7 s spacing ≈ 6 min** | (rate 10/min, not a total cap — see note) |
| **Total** | **34 core + 51 search** | |

- **Budget note (read this before cutting scope):** the nominal target was ≤ 60 core + ≤ 30 search. Core fits comfortably (34 ≤ 60). Search needs 51 calls because a 3-year trend across 17 items is 51 count queries — **search is a rate limit (10/min), not an hourly total**, so 51 calls is ~6 minutes of paced fetching, not a quota breach. If the planner insists on a ≤ 30 search-call ceiling, the only honest cut is to drop the 2023 window (17 items × 2 years = 34 calls — still over 30) or drop to 2 years × 15 items = 30 calls (drop Swift + Vue, the two smallest counts) — that cut loses the 3-year CAGR (§2.1) and is **not recommended**; the 51-call plan is the default. Do not "save" search calls by skipping a year for some items — every item needs all three windows for the CAGR and the clustering features.
- **Stop/skip rule:** if a flagship repo returns 404 (renamed/moved), record it, try the redirect target from the API response once, and if still unresolved, drop that flagship's health indicators (counts still stand) and report the item's momentum as not computed (§2.3). Do not substitute a different repo without a plan change.
- **Fields to keep per flagship (trim at fetch time — Day 22 lesson):** `full_name`, `description`, `topics`, `stargazers_count`, `forks_count`, `open_issues_count`, `pushed_at`, `language`, `archived`, `html_url`. Per release: `tag_name`, `name`, `published_at`, `body` (truncated to **2,000 chars**), `draft`, `prerelease` (drop draft/prerelease releases from the cadence count and the NLP corpus). **Drop everything else** — in particular the full `owner`/`author` objects (keep `login` only), `assets`, `reactions`. One raw JSON per item: `data/raw/<item-slug>_meta.json` (e.g. `python_meta.json`, `react_meta.json`), expected < 100 KB each, total < 2 MB — inside the portfolio data rule (<1 MB/file, <5 MB/day folder).
- **Counts file:** one `data/raw/search_counts.json` with every query string, `total_count`, `incomplete_results`, and fetch timestamp — the frozen record of the volume indicators.
- **Cache / offline fallback:** fetch once, write the trimmed raw JSONs; pipeline supports `--offline` / `--use-cache` to rebuild processed data from committed raw files with no network. `data_source.json` records fetch date, endpoint list, items, per-item kept counts, and `synthetic: false`.
- **Pacing:** search calls ≥ 7 s apart; core calls ~1–2 s apart; on 403/429 stop and resume after `X-RateLimit-Reset` (§1.2).

## 4. Synthetic fallback (only if the API is unreachable at build time)

- **Trigger:** core quota still exhausted after waiting for `X-RateLimit-Reset` AND no `GITHUB_TOKEN` available, or the API returns 403/429 on every attempt. The probe proved the API reachable (all 24 search calls 200; all core calls 200; zero 403s), so this is a contingency only.
- **Parameters:** seed **42**; 17 items × 3 years of synthetic new-repo counts, generated to mirror the probed magnitudes and growth shapes (languages in the 150k–7.3M range per year, frameworks in the 4k–66k range; growth rates drawn from the probed ranges, Python/TS-style fast growth for 2–3 items, near-flat for the rest); flagship metadata (stars, forks, issues, `pushed_at` within 2026, release counts 4–40/year) drawn from plausible ranges around the two verified flagships (cpython 78,505★ / react 253,006★). Counts must be internally consistent (shares sum to 100%, CAGR matches the three yearly counts).
- **Labelling:** files `data/raw/*_synthetic.json`, same schema as the real raw files; `data_source.json` records `synthetic: true` + `seed: 42`; README + dashboard carry a visible "synthetic fallback data" label. Synthetic files must **never overwrite** real raw files.
- **Honesty rule:** synthetic counts are illustrative magnitudes for this project — no real GitHub counts are copied from any other source; the probed counts in §1.3 are the reference the synthetic values are calibrated against, and the README must say the numbers are synthetic.

## 5. Sampling limitations (the roadmap requires this discussion — each with its concrete consequence)

1. **Search caps paginated results at 1,000 per query; `total_count` is an estimate.** Consequence: the dashboard can report *how many* repos were created per window, but can never list or inspect more than the first 1,000 — the counts are a black-box total, and the coder must never claim to have sampled the repos behind a count.
2. **Unauthenticated rate limits (60 core/hr, 10 search/min) and a shared egress IP.** Consequence: the fetch window is narrow (34 core + 51 search, §3); a partly consumed hour (probe start: 25/60 remaining) can force a wait until the reset epoch. The committed CSVs are the frozen record because re-fetching later may hit a different quota window.
3. **Language detection is GitHub's Linguist heuristic** (primary language per repo, by bytes, with vendored/generated code rules). Consequence: a repo counted as "Python" may be mostly notebooks, config, or generated code; a polyglot repo counts once, under one language. Language counts are *primary-language* counts, not *uses-language* counts.
4. **Framework identification via topics is self-reported and inconsistent.** Consequence: counts are lower bounds with uneven coverage — Vue's 4,322 (vs React's 65,704) reflects tagging behaviour as much as usage; a repo using Vue without the `vue` topic is invisible to the framework count. Framework counts are **not comparable in level to language counts** (different measurement bases) — the dashboard must never put them on one shared axis or one shared share.
5. **Survivorship bias: deleted and archived repos are invisible.** Consequence: historical windows (2023, 2024) undercount creation relative to 2025, because repos created in 2023 and deleted since are gone from the index — part of the apparent YoY growth is repos surviving, not repos being created. Growth rates are therefore **upper bounds on true creation growth**, and the README must say so. (Archived repos still appear in search, but deleted ones do not.)
6. **Stars are a popularity proxy, not adoption.** Consequence: a flagship's 253,006 stars (react) measure attention and bookmarking, not installs, production usage, or developer headcount. The momentum score (§2.3) uses stars only inside the scale component at 25% weight and never as a standalone adoption claim.
7. **Date-range windows vs full history.** Consequence: the 2023–2025 windows describe *recent creation flow*, not the installed base — a language with a huge pre-2023 base (Java, C#) looks smaller on flow than on stock. The dashboard must label the charts "new repos created per year", never "total repos" or "market share".
8. **Per-item top-10-repo medians are out of scope** (would need 17 extra search calls; §2.2). Consequence: flagship health is a single-repo view per item — one repo's release cadence or issue load is not its ecosystem's. The clustering (§2.4) inherits this: it clusters *flagships + counts*, not ecosystems.
9. **NLP corpus is release notes, not code or discussion.** Consequence: the top terms (§2.5) describe what maintainers *announce*, not what users *do* — release-note boilerplate dominates unless the stopword list is applied, and thin corpora (React's 144-char notes) yield few terms. Corpus sizes must be shown beside the terms.

## 6. Data terms / attribution

- GitHub REST API: https://docs.github.com/en/rest — public repo metadata is public data; no key required at this volume. Rate limits: core 60 req/hr unauthenticated (5,000/hr with token); search 10 req/min unauthenticated (30/min with token). Quotas confirmed live 2026-12-01 (§1.2).
- GitHub API Terms of Service: https://docs.github.com/en/site-policy/github-terms/github-terms-of-service (API use is governed by the GitHub Terms of Service; public repository metadata is public data; do not use the data to misrepresent GitHub or the projects).
- Attribution line (README + `data/README.md` + dashboard footer): "Data: GitHub REST API (https://api.github.com), fetched 2026-12-01. Repository metadata © the respective project owners; GitHub and the GitHub logo are trademarks of GitHub, Inc."
- No personal data is fetched beyond public GitHub usernames (`login` only); no emails, no private repos. Release bodies are public text; the raw files keep them trimmed to 2,000 chars.

## 7. Verification status

- [x] Endpoints confirmed against the live API 2026-12-01 (probe: 30 requests — 3 core, 24 search, 3 free `rate_limit`; **all HTTP 200, zero 403s**).
- [x] Rate limits confirmed from live headers + `/rate_limit` (core 60/hr, search 10/min, separate buckets; probe start core `remaining 25`, search `remaining 10`; probe end core `remaining 60` after the hourly rollover).
- [x] `language:` + `created:` date-range qualifier verified (Python 2025 = 6,865,435; TypeScript 2024 = 2,251,207; `total_count` returned with `incomplete_results: false`).
- [x] Per-item probe counts measured for all 9 languages (2025) and all 8 frameworks (2025), plus 3-year windows for Python and JavaScript and a 2024 window for TypeScript (§1.3) — no item is thin; smallest count Vue 4,322.
- [x] Repo metadata fields verified for `python/cpython` and `react/react` (stars, forks, open issues, pushed_at, language).
- [x] `/releases` endpoint verified for `react/react` (200, `tag_name`/`name`/`published_at`/`body` present; short boilerplate bodies noted).
- [x] C# qualifier form verified (`language:c%23` URL-encoded, 200, 1,080,086).
- [ ] Flagship metadata for the other 15 flagships **not** probe-verified (only cpython + react were fetched) — coder to verify each on first fetch per the §3 skip rule.
- [ ] 2023/2024 windows for 7 languages and 2023/2024 windows for all 8 frameworks **not** probe-measured (only 2025 was probed for the full set) — coder fetches them per §3; the probe's 3-year shape (Python +70.1%, JavaScript +19.2% in 2025) is the sanity reference.
