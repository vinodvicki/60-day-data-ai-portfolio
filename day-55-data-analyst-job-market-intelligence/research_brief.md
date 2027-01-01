# Day 55 — Research brief (Stage 1: Researcher)

Roadmap entry (exact, as handed to this stage): "DAY 55 | Data Analyst
Job Market Intelligence — Measure skill frequency, regional demand, and
role differences using dated public postings or open datasets. GitHub
deliverable: Job skills dashboard and skills gap briefing." Core skills:
NLP, SQL, text extraction, BI, public salary datasets; BLS, O*NET, public
job postings where permitted.

Snapshot date: **2027-01-01**. One verification pass on that date,
including small live probes of the candidate endpoints (counts and field
schema only; no raw posting text is committed by this stage — see
`docs/probe-summary.json` for the aggregate probe record). No scraping of
LinkedIn, Indeed or Glassdoor was done or is proposed. All work is
original; every candidate below is a documented public API or an open
dataset.

## Headline decision

**Selected source: Jobicy public Jobs API, `industry=data-science`
("Data Science & Analytics"), one 7-day snapshot traversal.**
It is the only candidate that simultaneously (a) needs no key or account,
(b) explicitly permits storing, redistributing and AI-analysing the
listings to extract skills — in writing, on its own documentation page,
(c) returns full description text, publication date, geographic
eligibility and structured salary in one JSON response, and (d) was
verified live on 2027-01-01 (HTTP 200, API version 2.4.1).

The price of that clean licence is sample size, and it must be front
centre in every published artefact: the probe traversal returned
**72 postings** published 2026-12-25 → 2027-01-01, of which only
**4 carry a "Data Analyst" title, 11 "Data Scientist", 1 BI and
1 Analytics Engineer** (title classification, §4). This is a
holiday-week, remote-only, senior-heavy slice of one job board — a
sample, not the job market. The project therefore measures skills
across the data-role family in that feed, reports role differences only
where n supports them, suppresses or interval-labels thin cells, and
treats "what this feed cannot tell you" as a finding, not a footnote.
If the planner/Victor prefers a large-n US-federal design instead, the
documented flip option is USAJobs Historic JOA (§2) — but that source
cannot answer the skills question well, which is why it was not chosen.

## 1. Selected source — Jobicy, verified

- Documentation: https://jobicy.com/jobs-rss-feed (read in full
  2027-01-01). Endpoint: `GET https://jobicy.com/api/jobs`, public, no
  key: "No token or account is required for the public Jobs API."
- Window: "The public and Commercial Jobs APIs return matching listings
  published in the last 7 days. New listings become available after a
  short delay following publication." FAQ: "Can I retrieve jobs older
  than 7 days? No. Both APIs limit the feed to publication dates within
  the last 7 days." There is no archive; the snapshot is whatever the
  coder's single traversal returns, and it cannot be re-fetched later —
  the committed derived extract (§6) is the provenance record.
- Pagination: `count` 1–100 (default 100), cursor via `nextCursor`
  (valid 24 hours, filters must stay unchanged), `hasMore` flag.
  Filters: `geo`, `industry`, `level`, `type`, `employer`, `tag`
  (keyword over title + description; quoted phrases supported),
  `order`. Taxonomies via `?get=locations` / `?get=industries`
  (probe confirmed slug `data-science` = "Data Science & Analytics",
  industryID 3037).
- Rate limit / fair use, verbatim from the docs: "The Jobs API rate
  limit is **30 requests per second per IP address**, with a limited
  burst allowance… On HTTP `429`, follow `Retry-After` when provided";
  "Start a new automated pass no more than once per hour and follow its
  cursor pages sequentially"; "Avoid scheduling cron jobs at minute 00
  of each hour." The coder needs exactly one pass of 1–2 requests for
  the chosen universe, so this is not a constraint in practice — but the
  pipeline must still implement sequential paging, a descriptive
  User-Agent, caching to disk, and 429/`Retry-After` handling.
- Response envelope: `apiVersion`, `documentationUrl`, `friendlyNotice`,
  `jobCount` (page size, not total), `lastUpdate`, `nextCursor`,
  `hasMore`, `appliedFilters`, `jobs[]`, `statusCode`, `success`.
  Job fields (docs + probe union, 21 fields): `id`, `url` (Jobicy
  listing URL on the public API), `jobTitle`, `companyName`,
  `companySlug`, `companyLogo`, `jobIndustry[]`, `jobType[]`,
  `jobTypeSlugs[]`, `jobLevel`, `jobLevelSlugs[]`, `jobGeo`,
  `jobExcerpt`, `jobDescription` (HTML — "Treat `jobDescription` as
  HTML and sanitize it"), `jobSlug`, `pubDate` (ISO 8601 UTC),
  `expiryDate`, `salaryMin`, `salaryMax`, `salaryCurrency`,
  `salaryPeriod` (e.g. `yearly`, `hourly`).
- The `friendlyNotice` returned in the live probe, verbatim: "Thanks
  for using Jobicy API! Please ensure Jobicy is clearly credited with a
  direct link to the source, and all application buttons redirect to
  the original job URL provided in this feed. That's all! You might be
  building something amazing, we wish you the best of luck!"

### Licence / terms evidence (Jobicy docs, "Fair use" §12 and FAQ)

Verbatim, from https://jobicy.com/jobs-rss-feed read 2027-01-01:

1. "You may use Jobicy listings in your own products and user
   experiences without requesting individual permission."
2. "Clearly credit Jobicy as the original source when displaying
   listings."
3. "You may create your own interfaces, summaries, categories, search
   experiences, and additional context around listings."
4. "Do not present Jobicy listings as your own original job postings or
   remove source attribution."
7. "You may store, cache, process, and retain Jobicy API data without a
   fixed retention period. Saved jobs and application histories may be
   kept indefinitely, provided closed or expired positions are clearly
   marked as unavailable and excluded from active listings."
8. "You may use AI models to analyze job data and generate derived
   outputs, including extracted requirements, skills, summaries,
   matching scores, and explanations. These outputs may be stored and
   reused without a separate retention limit."

FAQ: "Can I store, cache, or redistribute job listings? Absolutely. You
can store, cache, process, and redistribute job data as needed, keeping
Jobicy credited as the source." And: "keep apply links from the free
API pointing to the original job pages on Jobicy."

Consequences for this project: derived aggregates, a posting-level
minimal extract (id, title, company, geo, dates, salary, role, skill
flags, Jobicy URL) and the dashboard are all expressly permitted with
credit + per-listing links. Full description text is *also* permitted
to store/redistribute, but this brief still recommends gitignoring the
raw JSON (§6): it is multi-hundred-KB of employer-authored HTML that
the analysis does not need to republish, and the minimal extract plus a
SHA-256 pin is a cleaner provenance record. That is a project choice,
not a licence restriction — say so plainly in `data/README.md`. No
commercial key, no direct-ATS-URL purchase ($0.01/job), no referral
parameter: the public `url` is used unchanged. Expired/closed handling:
the snapshot is dated and labelled historical; the dashboard must not
present these as currently open roles, and any listing shown carries
its `expiryDate`/snapshot date.

## 2. Candidate evaluation (all probed or read 2027-01-01)

| Candidate | Terms / licence evidence | Live probe result | Verdict |
|---|---|---|---|
| **Jobicy** `GET https://jobicy.com/api/jobs` | Fair-use terms above: store/cache/redistribute + AI skill extraction expressly allowed with credit and Jobicy links; 30 req/s/IP, ≤1 automated pass/hour. | `industry=data-science`: HTTP 200, 1 page, **72 jobs**, pubDate 2026-12-25T20:21Z → 2027-01-01T06:17Z, salary on 38/72, all core fields 72/72. Role-phrase tag union across industries: 108 unique, Data Analyst titles only 5 — broadening adds noise, not DA n (§3). | **Selected.** Cleanest licence for a public GitHub repo; rich text + salary + geo; small holiday-week n disclosed and handled by design (§4–§5). |
| **USAJobs Historic JOA** `GET https://data.usajobs.gov/api/historicjoa` (Search API needs a requested key; Historic JOA + Announcement Text are anonymous) | Developer docs: "The Historic JOAs endpoint does not require authorization or authentication. The data returned by this endpoint is publicly consumable." API Terms: "Public Data may be copied, stored, reformatted, adapted, analyzed, published, redistributed, and used for lawful commercial or noncommercial purposes. Prior OPM approval is not required." Attribution encouraged, non-endorsement required. Best licence of all candidates. | 2026 open-date year, first page each: series 1560 Data Science **498 rows** (salary >0 on 489), 1530 Statistics **227** (210), 1515 Operations Research totalCount **737**, 0343 Management/Program Analysis totalCount **9,510**; pageSize 500, continuation token. But `positionLocations` returned empty in every probed row (regional demand not evidenced), a 2210 request returned **HTTP 503**, and skills require the separate bulk AnnouncementText endpoint (not probed; federal qualification boilerplate, tool names sparse). No BI Analyst / Analytics Engineer series exists; "Data Analyst" is not a federal series title. | **Documented flip option, not selected.** Large n and open licence, but federal-only selection bias, no DA/BI/AE role contrast, weak skills text, location field empty in probe. Revisit only if Victor wants a US-federal regional/salary project instead of a skills project. |
| **Himalayas** `GET https://himalayas.app/jobs/api/search` | Terms cl. 113 (https://himalayas.app/terms, updated Dec 2026): personal/commercial use incl. own job board allowed; conditions — Apply must use `applicationLink`, visible Himalayas credit/link, "(c) Show the jobs only on sites and apps you operate. Do not pass them on to third parties, such as other job boards, aggregators, job search engines, Google Jobs or LinkedIn Jobs", cache + remove expired. Keyed limit 60/min, 10,000/day; unkeyed shares a public allowance. | Browse totalCount **123,193**. Search is loose (OR-like): `q=data analyst` totalCount 4,309 but only ~1–3 of 20 titles per sampled page (pages 1/5/10/20/40) actually contain "Data Analyst"; `q=data scientist` 1,068 with ~3–9/20 DS titles. `pubDate` is defined in docs as "when the job was last updated", not first published. Duplicate same-title rows visible on page 1. | Rejected: to get DA n ≈ 50–80 needs ~40 unkeyed search pages of mostly off-title results, dates are last-updated not posted, and cl. 113(c) makes a committed listing-level extract in a public repo legally greyer than Jobicy. Aggregates-only would be defensible; not worth it vs Jobicy. |
| **Arbeitnow** `GET https://www.arbeitnow.com/api/job-board-api?page=N` | In-response `meta.terms`, verbatim: "This is a free public API for jobs, please do not abuse. I would appreciate linking back to the site. By using the API, you agree to the terms of service present on Arbeitnow.com. For commercial use, please get in touch and propose a monthly fee in €." Site terms reportedly restrict commercial use/public display/mirroring; whether that covers API data is not spelled out (secondary source; official terms page not located in this pass). `X-RateLimit-Limit: 50` header, window unstated. | Pages 1–3: 300/page but `meta.from` advances only 100/page (overlapping pages — dedupe by `slug` mandatory); dates 2026-12-25 → 2027-01-01; remote only 44/900; locations Europe-led (London 90, Paris 69, Berlin 49 in 900 rows incl. overlap); title roles in 900 rows: Data Analyst 3, Data Scientist 6, Analytics Engineer 3, BI 0. **No salary fields at all.** | Rejected: no salary, Europe/Germany + German-language skew, overlapping pagination, licence ambiguity for public display. |
| **Remote OK** `GET https://remoteok.com/api` | Element 0 legal notice, verbatim: "API Terms of Service: Please link back (with follow, and without nofollow!) to the URL on Remote OK and mention Remote OK as a source, so we get traffic back from your site. If you do not we'll have to suspend API access… Please don't use the Remote OK logo without written permission as it's a registered trademark, please DO use our name Remote OK though." | HTTP 200, 100 jobs (newest only, no pagination); `?tag=data` → 2 jobs (1 Data Analyst, 1 Data Scientist); salary_min >0 on 16/100; location nonempty 94/100. | Rejected: ~100 newest all-role postings cannot support role contrasts; tag slice is 2 postings. |
| **The Muse** `GET https://www.themuse.com/api/public/jobs` | API terms (2015, per secondary read): app registration required for use beyond testing, link back required, restrictions include not replicating/cloning Muse content; 500 req/h unregistered, 3,600 with key. | Not probed live (registration-gated for real use; terms restrict cloning content into a repo). | Rejected: registration + anti-clone terms; no advantage over Jobicy. |
| **Kaggle job-market datasets** (several found) | The visible 2026 sets are explicitly **synthetic** (e.g. "synthetically generated dataset designed to simulate real-world hiring patterns", CC BY-NC-SA 4.0; another "fully synthetic… Do not use them as evidence of actual 2026 salary levels"). | Search only. | Rejected: synthetic data cannot measure a real market; NC licences besides. |
| **BLS OEWS / O*NET** (context, not postings) | O*NET database CC BY 4.0: "the content of the O*NET 31.1 Database is licensed under a Creative Commons Attribution 4.0 International License… credit the O*NET 31.1 Database and the U.S. Department of Labor, Employment and Training Administration… link to the license… indicate where any changes were made" (https://www.onetcenter.org/license_db.html). BLS data is US federal public domain; cite vintage. | BLS OEWS May 2025 (secondary read of BLS profile): Data Scientists SOC 15-2051 employment 262,440, median $120,230, 10th $67,240, 90th $199,130. **BLS publishes no "Data Analyst" occupation** — the title sits inside several SOCs, so no BLS figure may be labelled a data-analyst salary. | **Use as labelled context only** (one small table in README/insights): occupation wage context + O*NET skill taxonomy reference. Never pooled with posting salary, never presented as DA pay. Coder must re-verify the exact BLS numbers from bls.gov before publishing, or drop the table. |

## 3. Probe numbers (2027-01-01, exact as observed)

Chosen universe probe — `GET /api/jobs?count=100&industry=data-science`:
HTTP 200, `apiVersion` 2.4.1, 1 page, `jobCount` 72, `hasMore` false,
`nextCursor` null, `lastUpdate` 2027-01-01T06:17:18+00:00.
Taxonomy probe `?get=industries`: HTTP 200, `data-science` confirmed.

- n = **72**; unique `id` 72/72; unique (title, company) 72/72 — no
  duplicates inside the industry slice on probe day (dedupe still
  mandatory in code, §4).
- `pubDate` range **2026-12-25T20:21:08Z → 2027-01-01T06:17:18Z**
  (the 7-day window, Christmas–New Year week).
- Field completeness: id/url/title/company/geo/pubDate/description/
  level/type/industry/expiryDate **72/72**; salary fields **38/72
  (52.8%)**.
- Salary coverage by currency/period (of 38): USD yearly 26, EUR yearly
  4, USD hourly 3, GBP yearly 2, CAD/PLN/SGD yearly 1 each. Only the
  USD-yearly subset (n=26 probe day) can support a median/IQR; other
  currencies/periods are counted and listed, never converted or pooled.
- `jobGeo` (eligibility string, top): USA 31, UK 6, Europe 4, APAC 3,
  Poland 3, Canada 2, Spain 2, Brazil 2, plus multi-country strings
  (e.g. "Denmark, Portugal, Spain, UK" ×2). Geo is *applicant
  eligibility*, not employer location or demand location — label it so.
- `jobLevel`: Senior 36, Any 19, Director 15, "Entry-Level, Junior" 2.
  Senior+Director = 51/72 (70.8%) — the seniority skew is a headline
  caveat; entry-level inference is impossible from this feed.
- `jobType`: Full-Time 59, Contract 11, Internship 2.
- Description length median ≈ 6,507 characters (title+description,
  HTML stripped) — ample text for lexicon extraction.
- Preliminary lexicon hits over 72 (title+description, regex §5):
  SQL 49, Python 49, communication 34, machine learning 27,
  stakeholder 27, statistics 26, AWS 18, dbt 17, Snowflake 17,
  Airflow 17, ETL 11, Spark 11, Tableau 10, BigQuery 9, R 9,
  Excel 7, Looker 7, A/B testing 7, Power BI 6, Azure 6, Git 6, GCP 4.
  These are probe counts to size the lexicon, **not findings** — the
  coder recounts from the committed snapshot.
- Broadening check (why the universe stays industry-only): union of
  industry slice + quoted tag searches `"data analyst"` (11),
  `"data scientist"` (33), `"business intelligence"` (16),
  `"analytics engineer"` (12) = 108 unique postings, but Data Analyst
  titles rise only 4 → 5 and 62/108 classify as "Other" (sales,
  legal, product roles mentioning the phrase in description text).
  Tag search matches description text, so it cannot define the sample.

## 4. Universe, inclusion, dedupe, role classification

- **Universe (coder, one pass):** all pages of
  `GET https://jobicy.com/api/jobs?count=100&industry=data-science`
  following `nextCursor` until null/`hasMore` false, on the build date.
  Record retrieval timestamp (UTC), request URLs (cursor values may be
  redacted in docs), `apiVersion`, `friendlyNotice`, page count and
  raw SHA-256 in `data/data_source.json`. Expect n in the tens, not
  hundreds; if n < 30 or any headline role n < 5, the thin-cell rules
  below bite harder — do not widen the universe mid-build to chase n.
- **Inclusion:** every returned posting is in the snapshot (it is a
  census of the category-window, not a sample of it). Exclusions only
  for: missing/blank title or description (count and disclose), exact
  duplicate `id` (keep first), and — for skill denominators — postings
  whose stripped description is < 200 characters (count and disclose;
  probe median was ~6.5k chars, so this should be rare/none).
- **Dedupe:** primary key `id`; secondary check normalised
  (title, company) pairs reported in data-quality table — same
  title+company with different ids/geo are *separate postings*
  (multi-region reposts) and stay, but are counted and flagged so
  skill shares can be sensitivity-checked with them collapsed.
- **Role classification from title only** (never description — a
  posting mentioning "data analyst" in body text is not a DA posting).
  Priority order, case-insensitive, word-boundary regex on the
  normalised title:
  1. Analytics Engineer — `analytics engineer` (not "analytics
     engineering" team names, not "Head of Analytics Engineering";
     probe union showed both false positives)
  2. BI Analyst — `bi analyst` | `business intelligence analyst`
     ("Business Intelligence Data Architect" is **not** BI Analyst;
     it falls to Other data role — probe n=1 was exactly this title)
  3. Data Scientist — `data scientist` (incl. Senior/Lead/Staff)
  4. Data Analyst — `data analyst`
  5. Data Engineer — `data engineer` (context role)
  6. ML/AI Engineer — `machine learning engineer` | `ml engineer` |
     `ai engineer` (context role)
  7. Other Analyst — `analyst` (product/marketing/business/reporting…)
  8. Other data role — everything else in the category (architects,
     managers, heads, applied scientists, raters…)
  Probe-day counts under the *looser* probe regex were DA 4, DS 11,
  BI 1, AE 1, DE 11, ML/AI 10, Other Analyst 7, Other 27; under the
  tightened rules above BI may be 0 — report the true count either way.
- **Analyst family** for headline skill demand = Data Analyst + Other
  Analyst (probe n = 11), always shown with its composition; DA-only
  figures are shown as counts with Wilson intervals, never as bare
  percentages, while n < 20. Role-difference claims require n ≥ 10 per
  role *and* non-overlapping Wilson 95% intervals or an explicit
  "indistinguishable at this n" statement. BI/AE at n ≤ 1 are reported
  as "present in feed, not measurable this week" — that absence is
  itself reported, not hidden.

## 5. Skills lexicon, metrics, salary, region, gap briefing

- **Lexicon (transparent, committed as data):** a versioned table
  (skill, category, regex pattern, notes) — proposed ~28 skills:
  languages/query (SQL, Python, R), spreadsheets/BI (Excel, Tableau,
  Power BI, Looker), warehouse/cloud (Snowflake, BigQuery, Redshift,
  AWS, Azure, GCP), pipelines (dbt, Airflow, Spark, ETL/ELT, Kafka),
  methods (statistics, A/B testing, machine learning, forecasting,
  experimentation), practice (Git, dashboards/reporting, stakeholder,
  communication, data modelling, data quality). Matching on
  title + HTML-stripped, entity-unescaped description; word boundaries;
  known traps documented: `R` (standalone capital only, expect false
  positives — validate manually on hits), `Excel` vs "excellent"
  (boundary handles it), `Spark` vs generic verb, `Go` excluded,
  "power bi" spacing variants, `dbt` lowercase. A mention = the skill
  is named in the posting; it is **not** proof it is required vs
  preferred vs company-stack boilerplate — say so. Validate: hand-check
  a small sample of hits/misses per headline skill and report the
  check in methods (Day 54 lexicon honesty precedent).
- **Skill frequency:** share = postings mentioning / role-or-universe
  denominator, with Wilson 95% CI; co-occurrence pairs (e.g. SQL×Python)
  as counts; skill-by-role heatmap only for roles with n ≥ 10, other
  roles as annotated counts. SQL in the roadmap's core skills is
  honoured twice: lexicon extraction is regex/text, and the processed
  tables must be queryable — include a small set of documented SQL
  queries (DuckDB or sqlite over the committed CSVs) reproducing
  headline tables, or state why not. Planner decides; no new heavy
  dependency without a plan note.
- **Regional demand:** split `jobGeo` on commas into eligibility
  tokens, normalise (USA/UK/Europe/APAC/EMEA/LATAM/country names),
  multi-label counts (a posting eligible in 4 places counts in each;
  percentages use postings as denominator and can sum > 100% — label
  it). Report "eligible-in-USA share" etc. Never call this employer
  location, headcount demand, or a map of where jobs "are".
- **Salary:** only where provided. Headline = USD yearly subset
  (probe n=26): median/IQR of midpoint ((min+max)/2) and of min/max
  separately, by role only if subset n ≥ 8, else universe-only.
  Hourly and non-USD counted/listed separately, no FX conversion, no
  annualising hourly. Salary-disclosure rate itself is a metric
  (38/72 probe). BLS OEWS context table (§2) sits beside, clearly
  labelled different population/period — no direct "vs market" claim.
- **Skills gap briefing:** against a **labelled reference profile**
  committed as data (e.g. `reference_profile.csv`: skill, level
  have/learning/none) — proposed as an illustrative early-career
  analyst profile (SQL, Python, Excel, Tableau/Power BI basics, Git =
  have; dbt, Snowflake, Airflow, A/B testing = learning/none — planner
  finalises the list and labels it illustrative, not Victor's CV,
  unless Victor supplies his own). Gap score per skill =
  demand share in Analyst-family + Data Scientist postings where
  profile level ≠ have, ranked with CIs; briefing = top gaps, what to
  learn first and why, and what the feed over-weights (senior,
  remote, English-language, tech) so the advice is not over-read.
- **Dashboard (Streamlit, per portfolio pattern):** snapshot banner
  (source, window, n, retrieval date, Jobicy credit + link), role
  composition, skill frequency with CIs, role×skill view, geo
  eligibility, salary (USD-yearly subset, n shown), gap briefing,
  methods/caveats page, posting-level table with per-listing Jobicy
  links (apply links point to Jobicy, per terms) and expiry/snapshot
  labelling. No listing presented as currently open.

## 6. Data-commit and reproducibility plan

- Raw API JSON: **gitignored by exact path** (e.g.
  `data/raw/jobicy_snapshot.json`), regenerated by the fetch step;
  SHA-256 + retrieval metadata pinned in `data/data_source.json`.
  Rationale stated plainly: licence *permits* redistribution with
  credit, but full employer HTML is not needed in the repo; the
  committed minimal extract is the provenance record. (This deviates
  from the portfolio small-raw rule by size/purpose, like Day 54 —
  planner records it in plan §data, .gitignore diffed at handoff.)
- Committed: `data/processed/postings.csv` (one row/posting: id,
  title, company, role, geo raw + tokens, level, type, pubDate,
  expiryDate, salary fields, url, description char count, skill flags
  or a long `posting_skills.csv`), skill/role/geo/salary/gap summary
  CSVs, `data/lexicon.csv`, `data/reference_profile.csv`,
  `data/README.md` (source, terms quotes, attribution, window, bias),
  `data/data_source.json`.
- Offline mode: pipeline `--offline`/`--use-cache` rebuilds processed
  tables from raw cache; tests run offline on fixtures; CI never calls
  Jobicy. A re-fetch on a later date is a *new snapshot* (different
  7-day window) and must bump the snapshot date everywhere — never
  silently overwrite numbers under the 2027-01-01 label. If the coder's
  build-day fetch lands after 2027-01-01, the snapshot date in every
  artefact is the actual retrieval date; this brief's probe numbers
  then stand as researcher-day observations only.
- Dependencies: portfolio-standard pinned set (pandas/numpy/matplotlib/
  plotly/streamlit/requests/pytest as Day 54); HTML stripping via
  stdlib (`html.parser`/`re`) — no BeautifulSoup/scraping library, no
  NLP framework; the lexicon is original regex, documented as such.

## 7. Selection bias — front centre (copy into README/insights)

1. Remote-only board: on-site/hybrid analyst hiring is invisible.
2. One board's employer mix: tech/startup/senior skew (Senior+Director
   70.8% probe day; entry-level 2/72) — not the analyst labour market.
3. Holiday week window (25 Dec–1 Jan): posting volume and mix are
   seasonal; a normal week would differ in size and probably mix.
4. 7-day publication window with a short delay: long-open roles
   published earlier are absent; absence ≠ closed.
5. English-language, Jobicy-listed employers only; geo = eligibility,
   not location; salary shown only for the 52.8% who disclose, and
   disclosers differ from non-disclosers.
6. Skill mention ≠ requirement; description boilerplate inflates
   stack/tool mentions; title-based roles miss hybrid-titled analysts.
7. n=72 (probe): every share has a wide interval; DA/BI/AE role
   estimates are thin or unmeasurable this week. Wilson CIs everywhere.

## 8. Proposed slug and file plan outline (planner to finalise)

Slug/folder: `day-55-data-analyst-job-market-intelligence/`
(follows Day 54 pattern; `research_brief.md` at day root, this file).

```
day-55-data-analyst-job-market-intelligence/
  research_brief.md  plan.md  README.md  LICENSE  pyproject.toml
  requirements.txt  .gitignore  .pre-commit-config.yaml
  data/README.md  data/data_source.json  data/lexicon.csv
  data/reference_profile.csv
  data/raw/jobicy_snapshot.json        (gitignored, SHA-pinned)
  data/processed/postings.csv  posting_skills.csv  skill_summary.csv
  data/processed/role_summary.csv  geo_summary.csv  salary_summary.csv
  data/processed/gap_briefing.csv  data_quality.csv
  src/__init__.py  data_pipeline.py  roles.py  lexicon.py
  src/metrics.py  make_charts.py  app.py  requirements.txt
  notebooks/analysis.ipynb
  outputs/charts/01_role_composition.png 02_skill_frequency.png
  outputs/charts/03_role_skill_heatmap.png 04_geo_eligibility.png
  outputs/charts/05_salary_usd_yearly.png
  outputs/insights_summary.md  docs/methods_and_caveats.md
  docs/probe-summary.json (researcher probe record, already present)
  screenshots/dashboard.png
  tests/conftest.py  test_roles.py  test_lexicon.py  test_metrics.py
  tests/test_pipeline.py  test_offline.py  test_make_charts.py
  tests/test_smoke.py
  test_report.md  checkpoint-stage*.md  publisher_handoff.md
```

## 9. Known gaps / defects in this brief

- Probe counts are 2027-01-01 observations; the coder's snapshot will
  differ (window rolls, 3-hour-ish delay). Every published number must
  come from the coder's committed extract, not from §3.
- BLS OEWS context figures were read via a secondary rendering of the
  BLS profile; coder re-verifies on bls.gov or drops the table.
- Arbeitnow official terms page was not located; its rejection rests
  on the in-response terms + no-salary + skew, which is sufficient.
- USAJobs AnnouncementText was not probed; the flip option would need
  a fresh researcher pass on that endpoint and the empty-locations
  observation before any build.
- The reference profile is proposed, not Victor-approved; planner
  labels it illustrative or asks Victor for his skill list.
- Lexicon regexes are specified by example/trap, not final patterns;
  coder writes them as data + tests, tester hand-validates hits.

## 10. Planner's first step

Write `plan.md` from this brief: lock the universe (industry-only,
one pass), the tightened title-role rules and thin-cell suppression
thresholds, the final lexicon skill list and reference-profile rows,
the exact processed-table schemas, and the chart/dashboard list —
then scaffold the day folder (orchestrator) before any coder fetch,
so the single snapshot traversal lands in a ready tree with the
raw-gitignore rule already in place.
