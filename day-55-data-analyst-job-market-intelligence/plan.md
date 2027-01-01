# Day 55 — Build plan (Stage 2: Planner)

Project: **Data Analyst Job Market Intelligence** — skill frequency,
geographic-eligibility demand, salary disclosure, and role differences
in one dated snapshot of public remote data-role postings, delivered as
a job-skills dashboard + skills-gap briefing.
Folder: `day-55-data-analyst-job-market-intelligence/` (mirrors the
Day 54 shape). Source of truth for the build: this plan. Inputs:
`research_brief.md` (Stage 1, 2027-01-01) + `docs/probe-summary.json`.
Where brief and plan disagree, **the plan wins**; every difference is
listed below. No code, fetch, or push is done by this stage; the
planner has scaffolded only the empty directory tree + `.gitignore`
(§3) so the coder's single snapshot traversal lands in a ready tree
with the raw-gitignore rule already in place. Do **not** run
`orchestrator.py scaffold` over this folder (it already carries the
brief/probe record); the coder creates the remaining files per §3.

Roadmap entry (exact): "DAY 55 | Data Analyst Job Market Intelligence
— Measure skill frequency, regional demand, and role differences using
dated public postings or open datasets. GitHub deliverable: Job skills
dashboard and skills gap briefing." Core skills: NLP, SQL, text
extraction, BI, public salary datasets; BLS, O*NET, public job
postings where permitted.

## Brief-vs-plan differences (plan wins)

1. **Analyst family redefined.** Brief: Data Analyst + Other Analyst.
   Plan: **Data Analyst + BI Analyst + Other Analyst** (a BI Analyst
   *is* an analyst; excluding it would be indefensible in the
   headline). Composition is always printed beside the family figure,
   and DA-only / BI-only / Other-Analyst-only rows are always in the
   tables, so the brief's probe n=11 (4+7, BI tightened to 0) stays
   reconstructable. Analytics Engineer stays outside the family
   (engineering-leaning) and is reported separately.
2. **Skill matching on description only, not title+description.**
   Brief §5 matched title+description. Title text is the role
   classifier's input; reusing it for skills is circular (an
   "ML Engineer" title would auto-count Machine learning, a
   "BI Analyst" title would inflate BI-adjacent reads). Plan: skills
   from the HTML-stripped description only; title used only for role
   classification. Consequence: coder skill counts will **not** match
   the brief's probe hits (title+description) — that is expected, not
   a defect, and methods must say so.
3. **Gap ranking is analyst-family-first.** Brief ranked the gap on
   pooled Analyst-family + Data Scientist demand. Plan: primary
   demand = Analyst family; Data Scientist and pooled shares are
   secondary columns. Rationale: a DS-driven ranking would tell an
   early-career analyst to learn ML first because scientists are
   asked for it — exactly the over-read the briefing must avoid.
4. **BLS/O*NET context table dropped.** Brief §2 figures were a
   secondary read and required coder re-verification on bls.gov; the
   coder does no extra web searches (workflow rule), and an
   unverified benchmark beside posting salary invites a "vs market"
   claim the brief itself forbids. Plan: no BLS/O*NET numbers
   anywhere; salary context = disclosure rate + USD-yearly subset
   only. (Roadmap's "public salary datasets" is honoured via the
   structured salary fields in the postings themselves.)
5. **Lexicon frozen at exactly 30 skills** (§4.2), including **SAS**
   (legacy-analyst signal the brief's ~28 list omitted) and with
   **Go explicitly excluded** (verb trap; §4.2). R / Spark / Excel
   patterns are tightened beyond the brief's examples *now, before
   the snapshot is fetched*, so hand validation later is an audit,
   never post-hoc tuning against the snapshot.
6. **Salary validity rules added** (brief was silent): zero/negative,
   single-sided, and `max < min` salaries are counted as invalid and
   excluded from statistics (§4.5); only complete USD-yearly
   postings enter headline salary stats.
7. **Snapshot date = actual retrieval date (UTC)**, even if the coder
   fetches on 2027-01-01, the probe date. The 7-day window rolls
   continuously; probe n=72 and every probe count are
   researcher-day observations and must never appear as findings.
8. **SQL honoured with stdlib `sqlite3`**, no DuckDB/new dependency:
   three documented queries over the committed CSVs (§4.6), executed
   in the notebook and unit-tested.
9. **Geo probe counts are exact-string counts, not token counts**
   (e.g. "USA 31" counts postings whose whole `jobGeo` is `USA`;
   multi-country strings mentioning USA are extra). Coder token
   counts (§4.4) will therefore differ from the probe — expected.
10. **Chart 03/05 have locked thin-data fallbacks** (§6.2) so a small
    coder snapshot cannot force an improvised chart mid-build.
11. **Multi-role titles audited**: `postings.csv` carries
    `title_role_matches` (all roles whose pattern matched, priority
    order) so priority-rule assignments are inspectable, and
    `data_quality.csv` counts them.
12. **Raw-size validator rule handled conditionally**: raw JSON is
    gitignored by exact path; *only if* it exceeds 1 MB locally does
    the coder add a Day-55-only named-file exemption in
    `agents/orchestrator.py` (Day 31/32 precedent — the validator
    walks `data/` ignoring `.gitignore`). Expected size is under
    1 MB (72 × ~6.5k-char descriptions), so probably no edit.

No researcher defect blocks the build; the items above are the
planner's resolutions, recorded here rather than sent back.

## 1. Problem, audience, questions

**Problem.** "What skills do data analyst jobs ask for?" is usually
answered with scraped, undated, licence-grey aggregates and bare
percentages. This project answers it honestly at small scale: one
dated, licence-clean snapshot of a public remote-jobs feed, a frozen
transparent skill lexicon, interval estimates on every share, and a
gap briefing that states what the feed cannot support.

**Audience.** (a) Victor / early-career analysts deciding what to
learn next; (b) hiring-side readers checking whether their posting
mix matches the feed; (c) portfolio reviewers assessing method
honesty at small n. The dashboard and briefing serve (a) first.

**Questions (locked; insights/README answer Q1–Q5 in order).**

- Q1. Which skills are mentioned most across the snapshot universe
  and within the Analyst family — with counts and Wilson intervals,
  never bare percentages?
- Q2. How do Analyst-family postings differ from Data Scientist
  postings (and any other role with n ≥ 10) in skill mentions, and
  where are differences indistinguishable at this n?
- Q3. Where are applicants eligible to be (`jobGeo`), and what is the
  seniority / job-type mix — i.e. whose demand is this, exactly?
- Q4. How often is salary disclosed, and what does the USD-yearly
  subset look like (median/IQR of midpoint), with n always shown?
- Q5. Against a labelled illustrative early-career reference profile,
  which not-yet-have skills are most demanded by Analyst-family
  postings, what should be learned first, and what does this feed
  over-weight so the advice is not over-read?

### 1.1 Headline framing (locked decision tree — the DA-n problem)

Probe: DA titles 4/72, DS 11, BI (tightened) possibly 0, AE 1. The
project title stays "Data Analyst Job Market Intelligence" (roadmap),
but the **headline claim is never a DA-only percentage**. Locked
framing, applied mechanically to the coder's snapshot counts:

- **Primary headline** = skill demand in the **Analyst family**
  (DA + BI Analyst + Other Analyst, composition printed) contrasted
  with **Data Scientist** where both scopes have n ≥ 10; plus the
  role-composition finding itself (how few postings in a
  "Data Science & Analytics" feed actually carry analyst titles).
- **DA-only figures** are a descriptive inset: "x of n DA-titled
  postings mentioned SQL (Wilson 95% CI …)" — counts + interval,
  never a bare %, while DA n < 20; no DA-vs-anyone difference claim
  while DA n < 10.
- **BI Analyst / Analytics Engineer** at n ≤ 2: reported as
  "present in feed (n=…), not measurable this week" with their
  titles visible in the posting table. Absence/thinness is a
  reported finding, not hidden and not padded by widening the
  universe.
- **Fallback if Analyst family n < 10** in the coder snapshot:
  headline becomes universe skill frequency + role composition; the
  gap briefing is labelled exploratory and ranked on counts with
  intervals. **Fallback if universe n < 30:** stop and report to the
  coordinator before writing findings (do not widen the universe,
  add tag searches, or pool a second fetch to chase n).
- Every headline number carries its denominator scope name exactly
  ("Analyst family (n=…)", "all 72 snapshot postings" → coder's n),
  the snapshot window dates, and the word "mentioned" for skills
  (mention ≠ requirement, §4.2).

## 2. Data

### 2.1 Source, terms, attribution (locked; from brief §1, not re-searched)

- **Source:** Jobicy public Jobs API,
  `GET https://jobicy.com/api/jobs?count=100&industry=data-science`
  ("Data Science & Analytics", industryID 3037), no key/account,
  API v2.4.1 at probe. Docs: https://jobicy.com/jobs-rss-feed.
  Window: listings published in the last 7 days only; no archive.
- **Terms evidence** (brief §1, verbatim quotes go into
  `data/README.md`): store/cache/process/redistribute and AI skill
  extraction expressly permitted with Jobicy credit and per-listing
  links to the original Jobicy URL; do not present listings as own
  postings. Rate limit 30 req/s/IP, ≤1 automated pass/hour, follow
  `Retry-After` on 429. This build makes exactly one pass.
- **Attribution (exact wording, used in README, `data/README.md`,
  dashboard banner + footer, insights, methods, notebook, and chart
  footnotes):** "Job listings data: Jobicy (https://jobicy.com) via
  its public Jobs API (https://jobicy.com/jobs-rss-feed). Listings
  are a dated historical snapshot and may be expired — check Jobicy
  for current status." Per-listing links use the API `url` unchanged
  (no referral parameter, no direct-ATS substitution). Dashboard
  link text: "View on Jobicy (snapshot listing, may be expired)" —
  never "Apply now", never present a listing as currently open;
  `expiryDate` is shown in the posting table.
- **No other source is pooled.** No LinkedIn/Indeed/Glassdoor
  scraping, no USAJobs/Himalayas/Arbeitnow/Remote OK/The Muse/
  Kaggle/BLS/O*NET data in any table (brief §2 verdicts stand).
  Synthetic data is **not** pre-authorised for findings; synthetic
  rows exist only as labelled test fixtures under `tests/`.

### 2.2 Universe, fetch, inclusion, dedupe (locked)

**Universe:** every page of the §2.1 query, following `nextCursor`
sequentially (filters unchanged) until `hasMore` is false /
`nextCursor` null. One pass, descriptive User-Agent
(`60-day-data-ai-portfolio Day55 job-market snapshot (github.com/vinodvicki)`,
no personal email), timeout 30 s, max 10 pages as a safety stop.
Retry policy: on HTTP 429 or 5xx or network error, **one** retry
(honour `Retry-After` if present, capped at 120 s; else wait 5 s);
second failure = stop and report, leaving any previous snapshot
untouched. Validate each envelope: `success` true, `jobs` a list of
objects; malformed envelope = stop, no partial snapshot written.

**Filter funnel (every stage counted in `data_quality.csv` and
printed by the pipeline; n reported at each stage in README/
insights/methods):**

| Stage | Rule | Denominator for |
|---|---|---|
| S0 raw records | sum of `len(jobs)` over pages | — |
| S1 unique `id` | drop exact duplicate `id`, keep first occurrence in page order; count dropped | — |
| S2 analysis universe | exclude postings with missing/blank `jobTitle` or missing/blank `jobDescription` (after HTML strip); count each exclusion reason separately | role, geo, level/type, salary disclosure |
| S3 skill denominator | S2 postings whose stripped description ≥ 200 chars; count excluded-short | all skill shares / co-occurrence / gap demand |

No other exclusions. In particular: no filtering by level, type,
geo, salary presence, company, or title keywords beyond role
classification; "Other data role" postings stay in the universe
(they are what the category actually contains).

**Dedupe:** primary key `id` (S1). Secondary: normalised
(lowercased, whitespace-collapsed) `(jobTitle, companyName)` pairs
with distinct ids are **kept** (multi-region reposts are separate
postings) but flagged in `postings.csv`
(`duplicate_title_company` boolean) and counted in
`data_quality.csv`. Sensitivity: skill shares recomputed with such
pairs collapsed (keep earliest `pubDate`, tie-break smallest `id`)
and the maximum absolute share difference across the 30 universe
skills reported in `data_quality.csv`
(`sensitivity_max_abs_share_diff_collapsed`) + one sentence in
methods. No silent collapsing in headline tables.

**Field handling:** the 21 API fields in brief §1. `jobDescription`
is HTML: strip tags + unescape entities with stdlib
(`html.parser`/`html.unescape`/`re`) — no BeautifulSoup. Stripped
text is used for skill matching and char counts and is **never
committed** (only `description_chars` per posting). `pubDate`/
`expiryDate` parsed as ISO 8601 UTC, re-emitted as
`YYYY-MM-DDTHH:MM:SSZ`. `jobLevel` kept raw (`level_raw`) plus
`level_group` ∈ {Senior, Director, Any, Entry-Level/Junior,
Other/Unknown} by exact-string mapping of the probe values
(`"Entry-Level, Junior"` → `Entry-Level/Junior`; never split level
on commas). `jobType` array joined with `;` (`type_raw`) plus
`type_group` = first element or `Unknown`. Missing optional fields
→ empty string / null in CSV, counted in `data_quality.csv`
completeness rows; never imputed.

### 2.3 Raw-commit strategy, provenance, size budget

- Raw snapshot: `data/raw/jobicy_snapshot.json`, **gitignored by
  exact path** (already scaffolded in `.gitignore`; do not broaden).
  Content: one JSON object `{retrieved_at_utc, request_query,
  page_count, pages: [<envelopes as returned>]}` written with
  `json.dump(..., indent=2, sort_keys=True)` + trailing newline.
  Rationale stated plainly in `data/README.md`: the licence
  *permits* redistribution with credit; not committing multi-hundred-KB
  of employer HTML is a project choice — the committed minimal
  extract is the provenance record. (Deviation from the portfolio
  small-raw rule by purpose, Day 54 precedent.)
- `data/data_source.json` (committed) pins: `dataset`, `source`,
  `documentation_url`, `endpoint`, `query_params`,
  `retrieved_at_utc`, `snapshot_date_utc`, `api_version`,
  `friendly_notice`, `page_count`, `raw_records_s0`,
  `analysis_n_s2`, `skill_denominator_n_s3`, `pub_date_min_utc`,
  `pub_date_max_utc`, `raw_path`, `raw_bytes`, `raw_sha256`,
  `licence_terms_summary`, `attribution`, `synthetic: false`.
  Written **only** by a fetch/first build; `--offline` never writes
  it. Cursor values are not recorded (24 h validity, no provenance
  value); query params are.
- Committed data budget: every committed `data/` file < 1 MB,
  `data/` total < 5 MB (target ≤ 1 MB; expected ~200–400 KB:
  `posting_skills.csv` full cross-join is ~72×30 rows). Raw file
  exempt only via §Brief-vs-plan item 12 if it exceeds 1 MB locally.
- A later re-fetch is a **new snapshot**: it must bump
  `snapshot_date_utc` and every artefact's dates/numbers together,
  never silently overwrite under the old label (§5 CLI guard).

### 2.4 Honesty caveats (verbatim template; fill bracketed values)

Copy into README ("Caveats, front and centre", before findings),
`outputs/insights_summary.md`, `docs/methods_and_caveats.md`,
dashboard Methods tab, and notebook §1, adapting only the bracketed
values:

> - **One board, one week, remote only.** [n] postings published
>   [pub_min date]–[pub_max date] in Jobicy's "Data Science &
>   Analytics" category, retrieved [snapshot date]. This is a census
>   of that category-window, not a sample of the job market:
>   on-site/hybrid hiring, other boards, and roles published earlier
>   but still open are invisible. Absence from this feed ≠ closed.
> - **Senior-heavy, holiday-week mix.** Senior+Director postings are
>   [x] of [n]; entry-level inference is not supported. The window
>   [does/does not] include the Christmas–New Year week; posting
>   volume and mix are seasonal either way.
> - **Analyst titles are thin.** Data Analyst titles: [n_da] of [n];
>   BI Analyst [n_bi], Analytics Engineer [n_ae]. Headline skill
>   demand is therefore reported for the Analyst family
>   (DA + BI Analyst + Other Analyst, n=[n_family], composition
>   shown) with DA-only figures as counts + intervals. Role
>   differences are claimed only where both roles have n ≥ 10 and
>   Wilson 95% intervals do not overlap.
> - **Mention ≠ requirement.** A skill counts if the frozen lexicon
>   (§4.2) matches the description text. Required vs preferred vs
>   company-stack boilerplate cannot be distinguished; generic
>   practice terms (communication, stakeholder) inflate accordingly.
> - **Geo is eligibility, not location.** `jobGeo` says where
>   applicants may be, not where the employer or the work is.
>   Multi-label shares can sum to more than 100%.
> - **Salary is disclosed-only.** [n_sal] of [n] postings disclose
>   salary; headline stats use the complete USD-yearly subset
>   (n=[n_usd]) with no currency conversion and no annualising.
>   Disclosers differ from non-disclosers; this is not a market
>   salary estimate and no external benchmark is pooled.
> - **Small n, wide intervals.** Every share carries a Wilson 95%
>   interval and its denominator. Thin cells (scope n < 10) are
>   counts + intervals only, never bare percentages or rankings.
> - **Historical snapshot.** Listings may be expired; links go to
>   the original Jobicy pages. Nothing here is a live vacancy list,
>   a hiring forecast, or career advice for a specific person; the
>   gap briefing uses a labelled illustrative profile, not a CV.

## 3. File tree (exact, mirroring Day 54)

```
day-55-data-analyst-job-market-intelligence/
  research_brief.md            (Stage 1, present)
  plan.md                      (this file, Stage 2)
  checkpoint-stage1-researcher.md  checkpoint-stage2-planner.md
  checkpoint-stage3-coder.md    checkpoint-stage4-tester.md
  checkpoint-stage5-optimizer.md
  test_report.md               (Stage 4)
  publisher_handoff.md         (Stage 6)
  README.md                    LICENSE (MIT, code only; data terms §2.1)
  pyproject.toml               (Day 54 strict config, Day 55 header)
  requirements.txt             (pinned, §7; identical copy in src/)
  .gitignore                   (planner-scaffolded; diff at handoff)
  .pre-commit-config.yaml      (copy of portfolio-root file)
  data/
    README.md                  (provenance, terms quotes, bias, funnel)
    data_source.json           (snapshot pin, §2.3)
    lexicon.csv                (INPUT: frozen 30-skill lexicon, §4.2)
    reference_profile.csv      (INPUT: illustrative profile, §4.3)
    raw/jobicy_snapshot.json   (gitignored exact path, SHA-pinned)
    processed/                 (9 committed tables, §6.1)
      postings.csv  posting_skills.csv  role_summary.csv
      skill_summary.csv  skill_cooccurrence.csv  geo_summary.csv
      salary_summary.csv  gap_briefing.csv  data_quality.csv
  src/
    __init__.py  roles.py  lexicon.py  metrics.py  sql_queries.py
    data_pipeline.py  make_charts.py  app.py  requirements.txt
  notebooks/analysis.ipynb     (executed, 0 errors, §6.3)
  outputs/
    charts/01_role_composition.png  02_skill_frequency.png
    charts/03_role_skill_heatmap.png  (or locked fallback, §6.2)
    charts/04_geo_eligibility.png   05_salary_usd_yearly.png
    insights_summary.md        (Q1–Q5, gap briefing, caveats)
  docs/
    probe-summary.json         (researcher record, present)
    methods_and_caveats.md     (method, lexicon traps, validation)
    sql_queries.md             (the 3 documented SQL queries, §4.6)
  screenshots/dashboard.png    (real Streamlit capture, §7)
  tests/
    conftest.py  test_roles.py  test_lexicon.py  test_metrics.py
    test_pipeline.py  test_sql_queries.py  test_make_charts.py
    test_offline.py  test_smoke.py
```

Planner-scaffolded already: the directories above (empty) +
`.gitignore`. Everything else is coder-created. No other files; in
particular no committed raw description text, no `data/raw/*.json`
broad ignore, no extra dependency files. Root `README.md` /
`CHANGELOG.md` updates and any conditional `agents/orchestrator.py`
exemption (item 12) are the only planned changes outside the day
folder, by optimizer/publisher (exemption by coder if triggered).

## 4. Analysis design (locked)

### 4.1 Role classification (title only, priority order)

Normalise title for matching: strip, collapse internal whitespace,
case-insensitive word-boundary regex. A title is tested against all
patterns; `role` = first match in priority order;
`title_role_matches` = all matches in priority order (`;`-joined,
empty if none → Other data role). Management guard: if the title
contains `head of`, `director`, `vp`, `vice president`, or `chief`,
Analytics Engineer / BI Analyst / Data Analyst / Data Scientist /
Data Engineer / ML-AI patterns do not match (a "Head of Analytics
Engineering" or "Director, Data Science" is Other data role, not a
practitioner posting); Senior/Lead/Staff/Principal still match.

1. **Analytics Engineer** — `\banalytics\s+engineer\b`
   (not "analytics engineering", not team names).
2. **BI Analyst** — `\bbi\s+(?:data\s+)?analyst\b` or
   `\bbusiness\s+intelligence\s+analyst\b`.
   "Business Intelligence Data Architect" is **not** BI Analyst
   (→ Other data role; this was the probe's loose-BI n=1).
3. **Data Scientist** — `\bdata\s+scientist\b`
   ("Applied Scientist" → Other data role; no assumed equivalence).
4. **Data Analyst** — `\bdata\s+analyst\b`.
5. **Data Engineer** — `\bdata\s+engineer\b` (context role).
6. **ML/AI Engineer** — `\bmachine\s+learning\s+engineer\b` or
   `\bml\s+engineer\b` or `\bai\s+engineer\b` (context role;
   "AI/ML Engineer" matches via `ml engineer`).
7. **Other Analyst** — `\banalyst\b`
   (product/marketing/business/reporting/financial…).
8. **Other data role** — everything else in the category
   (architects, managers, heads, applied scientists, raters…).

**Analyst family** = {Data Analyst, BI Analyst, Other Analyst}.
Role order for tables/charts is the priority order above, with
Analyst family and Universe as separate scope rows where §6.1 says
so. Thin-cell rules (§4.7) govern every claim; classification itself
never suppresses a posting.

### 4.2 Skill lexicon (frozen: 30 skills, committed as data)

`data/lexicon.csv` is a committed **input**, authored by the coder
exactly from this section before the fetch, read (never rewritten)
by the pipeline. Columns: `skill_order,skill,category,pattern,flags,notes`.
`flags` is `i` (re.IGNORECASE) or empty. Matching text = stripped
description only (§Brief-vs-plan 2). A posting "mentions" a skill if
the pattern matches ≥1 time; mention counts per posting are not
weighted by frequency. Patterns below are exact; `notes` in the CSV
carry the trap text. Known limitation, stated in methods: mention ≠
required/preferred/boilerplate; negation ("no SQL required") is not
modelled; hybrid titles and non-English descriptions undercount.

Languages & query (flags `i` unless stated):
1. **SQL** — `\bSQL\b|\bMySQL\b|\bPostgreSQL\b|\bPostgres\b|\bT-SQL\b|\bPL/SQL\b`
   (dialect mentions count as SQL; `\bSQL\b` alone would miss them).
2. **Python** — `\bPython\b`.
3. **R** — flags empty (capital-R contexts only):
   `(?i:\bRStudio\b)|\bR\s+programming\b|\b(?:in|using|with)\s+R\b|\bexperience\s+in\s+R\b|\bPython\s*/\s*R\b|\bR\s*/\s*Python\b|\bR\s*,\s*(?:Python|SQL)\b|\b(?:Python|SQL)\s*,\s*R\b`
   Traps avoided: `R&D`, grades, single-letter lists. Recall is
   deliberately sacrificed for precision; hand-validate all hits (§7).
4. **SAS** — flags empty: `\bSAS\b` (uppercase only; "Sas" names and
   lowercase text do not count).

Spreadsheet & BI (`i`):
5. **Excel** — `\bMicrosoft\s+Excel\b|\bExcel\b(?!\s+(?:at|in|as)\b)`
   ("excellent" excluded by word boundary; verb "excel at/in"
   excluded by lookahead; "proficiency in Excel" still counts).
6. **Tableau** — `\bTableau\b` (not "table").
7. **Power BI** — `\bPower\s*BI\b|\bPowerBI\b` (spacing variants).
8. **Looker** — `\bLooker\b` (incl. Looker Studio; not "look").

Warehouse & cloud (`i`):
9. **Snowflake** — `\bSnowflake\b` (employer-boilerplate mentions
   possible; hand-validate).
10. **BigQuery** — `\bBigQuery\b|\bBig\s+Query\b`.
11. **Redshift** — `\b(?:Amazon\s+)?Redshift\b`.
12. **AWS** — `\bAWS\b|\bAmazon\s+Web\s+Services\b`.
13. **Azure** — `\b(?:Microsoft\s+)?Azure\b`.
14. **GCP** — `\bGCP\b|\bGoogle\s+Cloud(?:\s+Platform)?\b`.

Pipelines & engineering (`i`):
15. **dbt** — `\bdbt\b` (lowercase tool name; case-insensitive).
16. **Airflow** — `\b(?:Apache\s+)?Airflow\b` (HVAC sense impossible
    in this category; still hand-checked if hits are few).
17. **Spark** — `\bApache\s+Spark\b|\bPySpark\b|\bSpark\s+SQL\b|\b(?:experience|proficiency|knowledge|using|with)\s+(?:in\s+|with\s+)?Spark\b|\bSpark\b(?=\s*(?:,|/|and|or)\s*(?:Airflow|Kafka|Hadoop|Scala|Python|SQL|dbt|Snowflake|Databricks)\b)`
    (generic verb "spark innovation/curiosity" does not count;
    standalone list mentions are caught by the lookahead; recall
    loss documented, all hits hand-validated).
18. **ETL/ELT** — `\bETL\b|\bELT\b|\bextract[,\s]+transform[,\s]+load\b`.
19. **Kafka** — `\b(?:Apache\s+)?Kafka\b`.

Methods (`i`):
20. **Statistics** — `\bstatistic\w*\b` (statistics/statistical).
21. **A/B testing** — `\bA\s*/\s*B\s+test\w*\b|\bAB\s+test\w*\b`.
22. **Machine learning** — `\bmachine\s+learning\b|(?-i:\bML\b)`
    (abbreviation uppercase-only; title text excluded so ML/AI
    Engineer titles do not auto-count).
23. **Forecasting** — `\bforecast\w*\b`.
24. **Experimentation** — `\bexperiment\w*\b` (distinct from A/B
    testing; overlap counted in both, co-occurrence shows it).

Practice (`i`):
25. **Git** — `\bGit\b|\bGitHub\b|\bGitLab\b`.
26. **Dashboards & reporting** — `\bdashboard\w*\b|\bBI\s+reporting\b|\breporting\s+(?:tools|dashboards|solutions)\b`
    (bare "reporting to the manager" does not count).
27. **Stakeholder** — `\bstakeholder\w*\b` (generic; interpret as
    practice language, not a tool).
28. **Communication** — `\bcommunication\w*\b|\bcommunicate\b`
    (generic; same caution).
29. **Data modelling** — `\bdata\s+model\w*\b|\bdimensional\s+model\w*\b`
    (US/UK spelling via `model\w*`).
30. **Data quality** — `\bdata\s+quality\b`.

**Explicitly excluded, with reasons in methods:** Go (verb trap,
low analyst relevance — Go mentions are undercounted by design),
Java/JavaScript/C/C++ (engineering signal, not analyst headline),
generic "analytics"/"data" (category-defining, uninformative).
Adding/removing a skill after the fetch requires a plan change and
a lexicon version note; `lexicon.csv` carries `skill_order` 1–30
and methods records "lexicon v1, frozen 2027-01-01 in plan §4.2".

### 4.3 Reference profile (illustrative, committed as data)

`data/reference_profile.csv` columns: `skill,profile_level,profile_note`.
Exactly the 30 lexicon skills, one row each. Header note + every
artefact label it: **"Illustrative early-career analyst reference
profile — not Victor's CV, not any real person's skills."** If
Victor later supplies his own list, that is a plan change, not a
silent edit. Locked rows:

- **have (10):** SQL, Python, Excel, Tableau, Power BI, Git,
  Statistics, Dashboards & reporting, Stakeholder, Communication.
- **learning (9):** R, Looker, Snowflake, BigQuery, AWS, dbt,
  A/B testing, Data modelling, Data quality.
- **none (11):** SAS, Redshift, Azure, GCP, Airflow, Spark,
  ETL/ELT, Kafka, Machine learning, Forecasting, Experimentation.

### 4.4 Geography (eligibility, multi-label)

Split `jobGeo` on commas, trim, drop empties, normalise each token:
{USA, US, United States, United States of America} → `USA`;
{UK, United Kingdom, Great Britain} → `UK`;
{Worldwide, Global, Anywhere, Remote} → `Worldwide`;
Europe/APAC/EMEA/LATAM/Americas kept as region tokens; country
names title-cased as given. Dedupe tokens within a posting.
Blank/missing → single token `Unknown`. A posting counts once in
each of its tokens; shares use S2 postings as denominator and can
sum > 100% (labelled everywhere). Region tokens are never expanded
into countries and country tokens never rolled into regions (Europe
+ Spain in one posting counts in both, as listed). Wording is
always "eligible in X", never "jobs in X" / employer location /
regional headcount demand. Roadmap "regional demand" is answered as
eligibility demand with that label.

### 4.5 Salary (disclosed-only, USD-yearly headline)

- `salary_disclosed`: `salaryMin` or `salaryMax` present and > 0.
- `salary_complete`: both present, both > 0, `salaryMax ≥ salaryMin`.
  Disclosed-but-incomplete/invalid (single-sided, zero/negative,
  max<min) counted in `data_quality.csv`, excluded from stats.
- Currency normalised uppercase-trim; period lowercase-trim
  (`yearly`/`hourly`/other as given). **No FX conversion, no
  annualising hourly, no pooling across currency/period.**
- Headline subset: complete + `USD` + `yearly`. Midpoint =
  (min+max)/2 per posting. Stats: n, median/Q1/Q3/IQR of midpoint
  (linear-interpolation quantiles, numpy default, locked), min/max
  midpoint, median of min, median of max. Universe row always;
  Analyst-family / Data Scientist / each role rows only as
  statistics if subset n ≥ 8, else a suppressed row showing n and
  `status=suppressed_thin` with blank stats.
- Disclosure rate (disclosed / S2) is itself a headline metric with
  Wilson CI, overall and by role (thin rules apply).
- Currency×period counts for all disclosed postings are listed so
  the excluded-from-headline salary data is visible, not dropped.

### 4.6 Metrics, intervals, SQL

- **Wilson 95% interval** for every share: z = 1.959963984540054,
  standard score interval; k=0 → lower 0, k=n → upper 1, n=0 →
  share/CI blank with `status=no_postings`. Shares/CIs stored to
  6 dp (§6.1); prose rounds to whole % only beside counts + CI.
- **Skill frequency** per scope (§6.1 scopes): mentions / S3
  denominator for that scope. **Co-occurrence:** universe pairs,
  count of postings mentioning both + Jaccard; descriptive only.
- **Role difference claim rule:** both scopes n ≥ 10 **and**
  Wilson intervals non-overlapping → "higher/lower in this
  snapshot"; otherwise the exact phrase "indistinguishable at this
  n" (or thin-cell wording). No p-values, no significance stars —
  intervals only, at this n.
- **Gap briefing:** for each skill, Analyst-family demand share +
  CI (primary), Data Scientist share + CI and pooled
  (family+DS) share (secondary), profile level. Gap set =
  profile_level ∈ {learning, none}. Rank gap set by Analyst-family
  Wilson **lower bound** desc, tie-break share desc, then skill
  A→Z. `have` skills listed unranked with demand shown (maintain
  vs learn distinction). No composite weighted score is invented;
  briefing separates "finish learning" (learning) from "start"
  (none) within the ranking and states the senior/remote/tech
  over-weight beside every recommendation.
- **SQL (roadmap core skill):** `src/sql_queries.py` holds three
  named queries, documented verbatim in `docs/sql_queries.md`,
  executed in the notebook against in-memory stdlib `sqlite3`
  loaded from the committed CSVs, unit-tested to reproduce the
  CSV-derived answers: (1) top-15 universe skills by share;
  (2) Analyst-family gap ranking joined to reference profile;
  (3) geo eligibility shares. SQL is a reproducibility cross-check
  of the pandas tables, not a second source of truth.

### 4.7 Thin-cell and claim rules (apply to every artefact)

- Scope n = 0: counts only (0), no share, `status=no_postings`.
- 1 ≤ n < 10: **thin** — tables show count + share + CI with
  `thin=true`; prose/charts use "x of n" + interval, never a bare
  %, never a ranking claim, never a difference claim.
- 10 ≤ n < 20: **small** — share + CI allowed, flagged
  `small=true`; difference claims only per §4.6 rule.
- n ≥ 20: share + CI normal, snapshot caveats still attached.
- Salary stats suppressed below subset n=8 (§4.5) regardless.
- Heatmap/chart inclusion per §6.2 fallbacks; suppressed cells are
  annotated, never silently omitted from tables.

## 5. Determinism, runtime, reproducibility

- **CLI:** `python src/data_pipeline.py` (default: use raw cache if
  present and SHA-256 matches `data_source.json` pin, else fetch
  once and pin); `--offline` / `--use-cache` (cache only, never
  network, never writes `data_source.json`, error if cache absent
  or hash mismatches); `--fetch` (force new snapshot; if the new
  raw hash differs from an existing pin, stop and report unless
  `--accept-new-snapshot` is also passed — a deliberate, dated
  re-snapshot, §2.3). `python -m src.make_charts` regenerates
  charts from committed CSVs only. Dashboard reads processed CSVs +
  `data_source.json` + the two input CSVs only — no raw text, no
  network, no refit.
- **Byte-identical offline rebuild:** from the pinned raw cache,
  `--offline` must regenerate all 9 processed CSVs byte-identical
  (SHA-256 compared before/after; coder + tester both run it where
  raw exists). Guarantees: stable sorts with explicit tie-breaks
  (§6.1), fixed float formatting (shares/CIs/Jaccard 6 dp, salary
  stats 2 dp, `true`/`false` lowercase booleans, UTF-8, `\n` line
  endings, header row, no index column), no dict/set iteration
  order dependence (sort before writing), no randomness anywhere
  (no seed needed; if any sampling appears it is a plan change).
- **No environment/version/timestamp rows in byte-compared tables:**
  processed CSVs contain no retrieval timestamp, Python/library
  versions, hostname, or run date. Retrieval metadata lives only in
  `data_source.json`; chart titles use the data-derived publication
  window (pub min–max dates), not retrieval time. PNG bytes are
  not byte-compared (metadata varies); charts are regenerated and
  legibility-checked instead.
- **CI never calls Jobicy.** Tests run offline on synthetic
  fixtures; the full offline-rebuild test is `skipif` raw cache
  absent (with reason string) so fresh CI passes on committed
  CSVs + fixtures, while fixture determinism always runs.
- Runtime is trivial (tens of postings); no performance work, no
  caching layers, no new dependencies for speed.

## 6. Processed tables, charts, notebook, dashboard

### 6.1 Processed tables (9, exact schemas)

Common: header row, UTF-8, `\n`, booleans `true`/`false`, shares/
CIs 6 dp, empty = blank field. Scopes for skill tables, in order:
`universe`, `analyst_family`, `data_analyst`, `bi_analyst`,
`other_analyst`, `data_scientist`, `analytics_engineer`,
`data_engineer`, `ml_ai_engineer`, `other_data_role`.

1. **`postings.csv`** — one row per S2 posting (minimal extract;
   no description text). Columns: `posting_id,title,company,role,
   title_role_matches,is_analyst_family,geo_raw,geo_tokens,
   geo_token_count,level_raw,level_group,type_raw,type_group,
   pub_date_utc,expiry_date_utc,salary_min,salary_max,
   salary_currency,salary_period,salary_disclosed,salary_complete,
   description_chars,in_skill_denominator,duplicate_title_company,url`.
   `geo_tokens` `;`-joined sorted A→Z. Salary raw values as given
   (blank if absent; integral values without decimal point).
   Sort: `pub_date_utc` asc, then `posting_id` asc.
2. **`posting_skills.csv`** — full cross-join, one row per
   S3 posting × 30 skills (queryable long table; short-description
   postings excluded and counted in data_quality). Columns:
   `posting_id,role,is_analyst_family,skill_order,skill,category,
   mentioned` (`mentioned` 0/1). Sort: `posting_id` asc, then
   `skill_order` asc.
3. **`role_summary.csv`** — 10 rows always (8 roles in §4.1 order,
   then `analyst_family`, then `universe`), even at n=0. Columns:
   `scope,scope_label,n_postings,share_of_universe,share_ci_low,
   share_ci_high,n_skill_denominator,n_salary_disclosed,
   salary_disclosure_rate,disclosure_ci_low,disclosure_ci_high,
   n_senior_or_director,thin,small,status`. Sort: fixed scope
   order above (not by n). `status` ∈ {ok, thin, small,
   no_postings} per §4.7 (thin/small flags mirror it).
4. **`skill_summary.csv`** — 30 skills × 10 scopes = 300 rows
   always. Columns: `scope,skill_order,skill,category,mentions,
   denominator,share,ci_low,ci_high,thin,small,status`. Sort:
   scope order (§6.1), then `share` desc (blank shares last),
   then `mentions` desc, then `skill` A→Z.
5. **`skill_cooccurrence.csv`** — all 435 universe skill pairs.
   Columns: `skill_a,skill_b,mentions_a,mentions_b,both,denominator,
   jaccard` (6 dp; `skill_a` before `skill_b` in lexicon order).
   Sort: `both` desc, then `skill_a` A→Z, then `skill_b` A→Z.
6. **`geo_summary.csv`** — one row per eligibility token. Columns:
   `geo_token,n_postings,denominator,share,ci_low,ci_high,
   is_region_token,thin,small`. Denominator = S2. Sort:
   `n_postings` desc, then `geo_token` A→Z. Multi-label note in
   every display; shares may sum > 100%.
7. **`salary_summary.csv`** — rows: `row_type=currency_period`
   (one per disclosed currency×period, n only) and
   `row_type=usd_yearly_stats` (universe, analyst_family,
   data_scientist, then each role). Columns: `row_type,scope,
   currency,period,n_disclosed,n_complete,median_midpoint,
   q1_midpoint,q3_midpoint,iqr_midpoint,min_midpoint,
   max_midpoint,median_min,median_max,status`. Money 2 dp.
   `status` ∈ {ok, suppressed_thin, no_postings}; suppressed rows
   keep n, blank stats (§4.5). Sort: currency_period rows by
   `n_disclosed` desc, currency A→Z, period A→Z; then stats rows
   in scope order.
8. **`gap_briefing.csv`** — 30 rows (one per skill). Columns:
   `skill_order,skill,category,profile_level,gap_rank,
   analyst_family_mentions,analyst_family_denominator,
   analyst_family_share,analyst_family_ci_low,
   analyst_family_ci_high,data_scientist_share,
   data_scientist_ci_low,data_scientist_ci_high,pooled_share,
   pooled_denominator,thin,small`. `gap_rank` 1..k for gap set
   (§4.6 ranking), blank for `have`. Sort: `gap_rank` asc (blanks
   last), then `analyst_family_share` desc, then `skill` A→Z.
9. **`data_quality.csv`** — long metric table. Columns:
   `metric,value,notes`. Rows (fixed order, no timestamps/versions):
   funnel S0/S1 dropped/S2 excluded-missing-title/
   excluded-missing-description/S2/S3 excluded-short/S3;
   unique ids, unique title+company pairs, duplicate
   title+company postings, multi-role titles; per-field
   completeness counts (21 fields, `complete_<field>`); salary
   disclosed/complete/invalid counts; description chars
   min/median/max; pub window min/max (data-derived);
   `sensitivity_max_abs_share_diff_collapsed` (6 dp). Values are
   integers except where noted; `notes` states the rule in ≤12
   words. Sort: fixed row order as listed (metric name is the key;
   no alphabetical re-sort).

Input tables (committed, not regenerated): `data/lexicon.csv`
(§4.2 columns, sort `skill_order` asc) and
`data/reference_profile.csv` (§4.3 columns, sort by lexicon
`skill_order` via join validation; file itself in lexicon order).

### 6.2 Charts (5, matplotlib, from processed CSVs only)

Style: figsize 10×6.25, dpi 160, colourblind-safe palette, count
labels on bars, Wilson whiskers where shares are shown, title
includes scope + n + publication window, footnote = §2.1
attribution short form. Alt-text captions in README/insights.

1. `01_role_composition.png` — horizontal bars, 8 roles, counts
   (sort n desc, role A→Z tie-break), Analyst-family bracket/
   annotation with composition, thin roles hatched + "thin" tag.
2. `02_skill_frequency.png` — top-15 universe skills by share,
   horizontal bars + Wilson whiskers + "x/n" labels; category
   colour legend.
3. `03_role_skill_heatmap.png` — scopes with S3 denominator ≥ 10
   (from {analyst_family, data_scientist, data_engineer,
   ml_ai_engineer, other_data_role}) × top-12 universe skills,
   cell = share % with count annotation. **Fallback if <2 scopes
   qualify:** analyst-family vs universe dumbbell for top-12
   skills with CI whiskers, same filename, title states fallback.
4. `04_geo_eligibility.png` — top-12 geo tokens, share + whiskers
   + counts, axis/title labelled "eligible in (multi-label, can
   sum >100%)".
5. `05_salary_usd_yearly.png` — USD-yearly midpoint strip plot
   (one dot per posting, jitter deterministic by posting_id order)
   + median/IQR band + disclosure-rate annotation with n.
   **Fallback if USD-yearly complete n < 8:** salary disclosure by
   currency×period bar (counts), same filename, title states
   fallback. No role salary bars below the §4.5 threshold, ever.

### 6.3 Notebook (`notebooks/analysis.ipynb`, executed, 0 errors)

Root resolved from the notebook file location via `_find_root()`
(checking for `data/processed/postings.csv`), never `Path.cwd()`
alone (Day 1 lesson). Sections: (1) title, snapshot banner,
caveats (§2.4); (2) load tables + funnel + role composition;
(3) Q1 skill frequency (universe + family, intervals); (4) Q2
role contrast + co-occurrence top pairs; (5) Q3 geo eligibility +
level/type mix; (6) Q4 salary disclosure + USD-yearly; (7) Q5 gap
briefing + the 3 SQL queries executed via sqlite3; (8) bias,
limitations, reproducibility (offline rebuild, lexicon freeze).
Reads committed CSVs only; no fetch, no raw text. ~14 cells.

### 6.4 Dashboard (`src/app.py`, Streamlit, processed CSVs only)

Banner on every view: snapshot window, retrieval date, n,
Analyst-family composition, §2.1 attribution + Jobicy link,
"historical snapshot — listings may be expired". Tabs:
**Overview** (role composition, level/type mix, funnel),
**Skills** (top skills with CIs, category filter, co-occurrence
top pairs), **Roles** (family vs DS contrast table with
indistinguishable-at-this-n wording, thin scopes as counts),
**Geography & salary** (eligibility bars, disclosure rate,
USD-yearly stats with n, currency×period counts),
**Gap briefing** (ranked gap table + Wilson-lower-bound bar,
illustrative-profile label, finish-learning vs start split),
**Postings** (filterable minimal-extract table: role/level/geo/
skill filters with filtered-n scope statement, per-listing Jobicy
link + expiry date, no description text), **Methods & caveats**
(§2.4 verbatim, lexicon summary, funnel, SQL note). Filters state
their scope; no filter silently changes a headline denominator.

### 6.5 Docs (Day 54 pattern)

- `README.md`: title + blockquote summary, dashboard screenshot,
  **Caveats front and centre** (§2.4) before findings, Dataset
  (source/terms/window/funnel n), Headline findings Q1–Q5 with
  charts 01/02/03 embedded, Method paragraph, How to run
  (venv → pipeline → `--offline` → charts → Streamlit 8502 →
  pytest with coverage), repo structure, licence/attribution
  (code MIT ≠ listing terms).
- `outputs/insights_summary.md`: Q1–Q5 evidence → implication →
  caveat findings, gap briefing (learn-first list with intervals),
  "what this feed cannot tell you" section, attribution.
- `docs/methods_and_caveats.md`: universe/funnel, role rules,
  lexicon traps + excluded skills, Wilson/thin rules, geo/salary/
  gap definitions, hand-validation results (§7), sensitivity
  result, reproducibility, full caveats.
- `data/README.md`: provenance, verbatim terms quotes, attribution,
  raw-gitignore rationale, funnel, file inventory + sizes.
- `docs/sql_queries.md`: the 3 queries verbatim + what each
  reproduces + how to run them.

## 7. Modules, tests, dependencies, quality gates

### 7.1 `src/` modules and functions (typed, strict mypy)

- `roles.py` — `ROLE_ORDER`, `ANALYST_FAMILY`, `normalize_title`,
  `classify_title(title) -> RoleMatch(role, matches,
  is_analyst_family)`.
- `lexicon.py` — `load_lexicon(path)`, `load_reference_profile(path,
  lexicon)` (validates 30 rows, unique skills, compilable patterns,
  profile skills == lexicon skills, levels ∈ {have, learning,
  none}), `strip_html(html) -> str`, `extract_mentions(text,
  lexicon) -> dict[str, bool]`.
- `metrics.py` — `wilson_interval(k, n)`, `thin_small_status(n)`,
  `normalize_geo_tokens(raw)`, `salary_flags(...)`,
  `build_role_summary`, `build_skill_summary`,
  `build_cooccurrence`, `build_geo_summary`,
  `build_salary_summary`, `build_gap_briefing`,
  `build_data_quality` (pure functions over DataFrames).
- `sql_queries.py` — `QUERIES: dict[str, str]` (3 named queries),
  `load_tables_to_sqlite(processed_dir) -> sqlite3.Connection`,
  `run_named_query(conn, name) -> DataFrame`.
- `data_pipeline.py` — `fetch_snapshot(...)` (sequential cursor,
  §2.2 retry/validation), `load_raw_snapshot(path)`,
  `build_postings(jobs, lexicon)`, `build_all_tables(...)`,
  `write_tables(...)` (formatting/sorts §6.1), `main(argv)` CLI
  (§5). Import fallback pattern per portfolio convention
  (`src.*` primary, bare fallback with `# type: ignore[no-redef]`).
- `make_charts.py` — one function per chart (§6.2, incl. fallback
  branches) + `main()`; reads processed CSVs only.
- `app.py` — Streamlit dashboard (§6.4); `main()` guarded so import
  in tests does not launch the server.

### 7.2 Tests (offline; synthetic fixtures labelled as fixtures)

- `conftest.py`: fixture postings (hand-built Jobicy-shaped dicts
  incl. duplicates, missing fields, short description, multi-geo,
  invalid salary, multi-role titles), tmp lexicon/profile, tmp
  processed dir.
- `test_roles.py`: priority order, BI-architect exclusion,
  Head-of-Analytics-Engineering exclusion, applied-scientist →
  Other, multi-role matches list, case/whitespace normalisation,
  analyst-family membership.
- `test_lexicon.py`: HTML strip + entity unescape; traps —
  excellent≠Excel, excel-at≠Excel, R&D≠R, R programming=R,
  lowercase sas≠SAS, spark-innovation≠Spark, Apache Spark=Spark,
  PowerBI/Power BI variants, MySQL counts SQL, ML uppercase-only,
  Go text yields no skill; loader validation failures (duplicate
  skill, bad regex, profile/lexicon mismatch, bad level).
- `test_metrics.py`: Wilson known values (k=0, k=n, mid, n=0
  blank), thin/small thresholds, geo multi-label + within-posting
  dedupe + Unknown, salary flags (single-sided/zero/max<min),
  median/IQR on known set, suppression below n=8, gap ranking +
  tie-breaks + have-unranked, co-occurrence counts/Jaccard,
  role summary always 10 rows incl. n=0.
- `test_pipeline.py`: funnel stages + exclusion counts, duplicate
  id keep-first, duplicate title+company flag + collapsed
  sensitivity, short-description denominator, fetch pagination +
  429-retry + malformed-envelope stop (mocked session, no network),
  hash-pin mismatch stop, `--offline` writes no `data_source.json`,
  deterministic write (sorts/formatting) on fixtures.
- `test_sql_queries.py`: 3 queries reproduce CSV-derived top
  skills / gap ranking / geo shares on fixtures.
- `test_make_charts.py`: 5 PNGs created non-empty from fixture
  tables; heatmap fallback branch; salary fallback branch.
- `test_offline.py`: fixture rebuild byte-identical always; real
  raw-cache rebuild byte-identical 9/9 tables, `skipif` raw absent
  with reason (fresh CI).
- `test_smoke.py`: committed schemas/row-count invariants
  (300 skill rows, 435 pairs, 30 gap rows, 10 role rows), lexicon/
  profile 30 rows, `data_source.json` required fields +
  `synthetic: false`, attribution string present in README/app
  source, app imports without launching.

### 7.3 Dependencies (pinned; Day 54 pins minus unused ML stack)

`requirements.txt` (identical copy in `src/requirements.txt`),
exact `==` pins verified in the coder venv, Python 3.12:
pandas, numpy, matplotlib, plotly, streamlit, requests, pytest,
pytest-cov, jupyter, nbformat — Day 54 versions verbatim
(pandas 3.1.1, numpy 2.5.5, matplotlib 3.11.2, plotly 7.1.0,
streamlit 1.67.0, requests 2.34.2, pytest 9.2.0, pytest-cov 7.1.0,
jupyter 1.1.1, nbformat 5.11.1) unless the venv proves otherwise,
in which case optimizer pins what actually ran. **No**
scikit-learn/scipy (no model), no BeautifulSoup, no DuckDB, no NLP
framework — stdlib HTML/regex/sqlite3 only. Dev tools from
portfolio-root `requirements-dev.txt` (ruff 0.17.4, black 26.10.1,
mypy 2.4.1, pytest-cov 7.1.0, pre-commit 4.7.0).

### 7.4 Quality gates (coder handoff → tester → optimizer → publisher)

1. Venv exists with pinned deps installed; coder hands off with it
   (tester provisions nothing; missing venv = "blocked: no venv").
2. `black --check src tests` + `ruff check src tests` clean.
3. `(cd day-55-... && python -m mypy src tests)` clean, strict
   (`disallow_untyped_defs`, Day 54 `pyproject.toml` pattern; mypy
   never run from inside `src/`, no `mypy_path`).
4. `pytest --cov=src --cov-fail-under=30` passes (CI floor);
   target coverage ≥ 70% (`app.py` is the expected uncovered share,
   exercised by smoke); exact single coverage figure recorded in
   every report/doc that cites it — never two different numbers.
5. `.gitignore` diffed against §3/§2.3 (exact raw path only, no
   broad data exclude); secret grep clean (no key/token/password
   values; no personal email in User-Agent or docs).
6. Offline rebuild byte-identical 9/9 processed tables (where raw
   exists) + input CSVs unchanged; fixture determinism in CI.
7. Streamlit smoke (mandatory, tester): fresh port **8502** (or
   higher if busy, never assume 8501), HTTP 200 on `/` and
   `/_stcore/health`, clean server log, **real full-page screenshot**
   to `screenshots/dashboard.png` (composite only if explicitly
   flagged), server killed + port verified free, port/statuses/
   screenshot bytes recorded.
8. Notebook executed end-to-end, 0 errors; charts legibility-checked
   (labels, whiskers, thin annotations, footnote attribution).
9. **Hand validation** (coder, re-checked by tester; results in
   methods + test report, no description text committed): every
   R / SAS / Spark / Excel hit if ≤ 20 hits each, else first 20 by
   posting_id — true/false positive counts reported, patterns
   **not** retuned post-fetch; first 5 hits + 5 misses for each
   top-5 universe skill eyeballed against raw descriptions;
   one Wilson interval, one Analyst-family skill share, and the
   USD-yearly median recomputed by hand from `postings.csv` /
   `posting_skills.csv` and matched exactly.
10. `python agents/orchestrator.py --day 55 validate` = **11/11**
    from portfolio root (README, data provenance, 2+ charts,
    insights, tests, pinned deps, gitignore rule, secrets,
    data-size, screenshot, pytest).
11. Every published number traced to a committed CSV cell (optimizer
    verifies; probe numbers appear only as labelled researcher-day
    observations, never as findings).
12. Publisher frozen-tree check: every file referenced by READMEs
    exists on disk before push; live GitHub page renders (README,
    charts, screenshot, dotfiles); root README/CHANGELOG synced;
    CI green on final head. Only publisher touches GitHub.

**Build order (coder):** venv + pins → `data/lexicon.csv` +
`data/reference_profile.csv` from §4.2/§4.3 → `src/roles.py`,
`lexicon.py`, `metrics.py`, `sql_queries.py` + unit tests →
`data_pipeline.py` → **single fetch** → verify funnel/role counts
against §1.1 decision tree (stop conditions §9) → processed tables
→ hand validation → charts → notebook → dashboard + screenshot →
README/data README/insights/methods/sql docs → gates 2–6, 10 →
handoff report (files, verified numbers, gaps, tester first step).

## 8. Success checklist (gate)

- [ ] One Jobicy snapshot fetched once, pinned (SHA-256, retrieval
      UTC, window, funnel S0→S3) in `data_source.json`; raw
      gitignored by exact path; committed extract + 9 tables.
- [ ] Role composition reported with DA/BI/AE thinness front centre;
      headline follows §1.1 decision tree; no DA-only bare %.
- [ ] Q1–Q5 answered in README + insights with counts, denominators,
      Wilson intervals; difference claims only per §4.6 rule.
- [ ] Frozen 30-skill lexicon + illustrative profile committed as
      data; traps documented; hand validation reported, no retuning.
- [ ] Geo labelled eligibility/multi-label; salary disclosed-only,
      USD-yearly headline with n, no conversion/annualising, no
      external benchmark pooled.
- [ ] Gap briefing ranked analyst-family-first with intervals,
      illustrative-profile label, over-weight warning beside advice.
- [ ] 5 charts (fallbacks only if triggered, titled as such),
      notebook 0 errors, dashboard tabs per §6.4, real screenshot.
- [ ] Attribution + historical-snapshot labelling in every artefact;
      per-listing Jobicy links unchanged, no "apply now" framing.
- [ ] black/ruff/mypy clean; pytest pass, coverage ≥ CI floor 30
      (target ≥70) single figure; offline rebuild byte-identical;
      Streamlit smoke 8502+ HTTP 200 + health + screenshot + port
      freed; orchestrator validate 11/11.
- [ ] Root README/CHANGELOG updated by optimizer/publisher; live
      page + CI verified by publisher; no synthetic findings, no
      probe numbers as findings, no secrets.

## 9. Risks and stop conditions

- **Universe n < 30 or fetch failure after retry:** stop, report
  exact counts/error; do not widen universe, add tag searches, pool
  fetches, or substitute another source without a new plan.
- **Analyst family n < 10:** §1.1 fallback framing (not a stop).
- **Raw > 1 MB locally:** conditional orchestrator exemption
  (item 12); committed data still under caps.
- **Hash-pin mismatch on cache/offline:** stop; a changed raw file
  is a new snapshot requiring `--accept-new-snapshot` + full
  artefact date/number update, never a silent overwrite.
- **Terms/attribution drift:** if the live `friendlyNotice` differs
  materially from brief §1, record it verbatim in
  `data_source.json`/`data/README.md` and flag to coordinator
  before publishing findings.
- **Lexicon false positives found in hand validation:** report
  counts in methods; do not retune patterns against the snapshot
  (a v2 lexicon is a future plan change with re-issue of tables).
