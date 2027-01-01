# Data — provenance, terms, funnel, inventory

Job listings data: Jobicy (https://jobicy.com) via its public Jobs API
(https://jobicy.com/jobs-rss-feed). Listings are a dated historical
snapshot and may be expired — check Jobicy for current status.

## Source and snapshot pin

- Source: Jobicy public Jobs API, `GET https://jobicy.com/api/jobs`
  with `count=100&industry=data-science` ("Data Science & Analytics",
  industryID 3037), no key or account. Docs:
  https://jobicy.com/jobs-rss-feed.
- One pass, 1 page, retrieved **2027-01-01T14:32:02Z** (snapshot date
  2027-01-01 UTC), API version 2.4.1. The API returns listings
  published in the last 7 days only; there is no archive, so this
  snapshot cannot be re-fetched later — a later fetch is a new
  snapshot with new dates and numbers.
- Publication window in the snapshot:
  2026-12-25T20:21:08Z–2027-01-01T06:17:18Z (Christmas–New Year
  week).
- Raw snapshot: `data/raw/jobicy_snapshot.json`, 670,245 bytes,
  SHA-256 `4ba1f442c90fb22ad4031ccf74f7cb129d4d4b219fe395fcd6618340e5022639`,
  pinned in `data_source.json` with retrieval time, query params,
  funnel counts, and the API `friendlyNotice` verbatim.
- **Raw-gitignore rationale:** the raw file is gitignored by exact
  path only (`.gitignore`: `data/raw/jobicy_snapshot.json`). The
  Jobicy terms *permit* redistribution with credit (below); not
  committing ~670 KB of employer-authored HTML is a project choice.
  The committed minimal extract (`processed/postings.csv`, no
  description text) plus aggregates and the SHA-256 pin are the
  provenance record. `--offline` rebuilds the processed tables from
  the pinned cache byte-identically where the cache exists.

## Terms evidence (verbatim, Jobicy docs read 2027-01-01)

From https://jobicy.com/jobs-rss-feed ("Fair use" and FAQ):

1. "You may use Jobicy listings in your own products and user
   experiences without requesting individual permission."
2. "Clearly credit Jobicy as the original source when displaying
   listings."
3. "You may create your own interfaces, summaries, categories, search
   experiences, and additional context around listings."
4. "Do not present Jobicy listings as your own original job postings
   or remove source attribution."
7. "You may store, cache, process, and retain Jobicy API data without
   a fixed retention period. Saved jobs and application histories may
   be kept indefinitely, provided closed or expired positions are
   clearly marked as unavailable and excluded from active listings."
8. "You may use AI models to analyze job data and generate derived
   outputs, including extracted requirements, skills, summaries,
   matching scores, and explanations. These outputs may be stored and
   reused without a separate retention limit."

FAQ: "Can I store, cache, or redistribute job listings? Absolutely.
You can store, cache, process, and redistribute job data as needed,
keeping Jobicy credited as the source." And: "keep apply links from
the free API pointing to the original job pages on Jobicy."

Rate limit / fair use, verbatim: "The Jobs API rate limit is **30
requests per second per IP address**, with a limited burst
allowance… On HTTP `429`, follow `Retry-After` when provided";
"Start a new automated pass no more than once per hour and follow
its cursor pages sequentially". This build made exactly one pass
(1 request). Per-listing links use the API `url` unchanged; listings
are labelled a historical snapshot with `expiryDate` shown, never
presented as currently open.

The live `friendlyNotice` matched the researcher record (no material
drift): "Thanks for using Jobicy API! Please ensure Jobicy is clearly
credited with a direct link to the source, and all application
buttons redirect to the original job URL provided in this feed.
That's all! You might be building something amazing, we wish you the
best of luck!"

## Bias, in one place

Remote-only board; one board's employer mix; senior-heavy
(Senior+Director 51/72, entry-level 2/72); holiday-week window;
7-day publication window (long-open earlier roles absent); English-
language Jobicy-listed employers; geo is applicant eligibility, not
employer location; salary shown only for the 38/72 who disclose;
skill mention ≠ requirement; analyst titles thin (Data Analyst 4,
BI Analyst 0, Analytics Engineer 1 of 72). Full caveats in
`../docs/methods_and_caveats.md`.

## Funnel

| Stage | n | Rule |
|---|---:|---|
| S0 raw records | 72 | Sum of `len(jobs)` over pages |
| S1 unique `id` | 72 | 0 exact duplicates dropped |
| S2 analysis universe | 72 | 0 missing title, 0 missing description |
| S3 skill denominator | 72 | 0 stripped descriptions <200 chars |

## File inventory (committed)

| File | Rows | Size | What |
|---|---:|---:|---|
| `lexicon.csv` | 30 skills | 2.9 KB | INPUT: frozen 30-skill lexicon v1 |
| `reference_profile.csv` | 30 skills | 3.5 KB | INPUT: illustrative profile (not a CV) |
| `data_source.json` | — | 1.7 KB | Snapshot pin (SHA-256, dates, funnel) |
| `processed/postings.csv` | 72 | 21 KB | Minimal extract, no description text |
| `processed/posting_skills.csv` | 2,160 | 121 KB | S3 postings × 30 skills, mentioned 0/1 |
| `processed/role_summary.csv` | 10 | 1.3 KB | 8 roles + Analyst family + universe |
| `processed/skill_summary.csv` | 300 | 26 KB | 30 skills × 10 scopes, Wilson CIs |
| `processed/skill_cooccurrence.csv` | 435 | 16 KB | Universe pairs + Jaccard |
| `processed/geo_summary.csv` | 25 tokens | 1.5 KB | Eligibility tokens (multi-label) |
| `processed/salary_summary.csv` | 17 | 1.3 KB | Currency×period counts + USD-yearly stats |
| `processed/gap_briefing.csv` | 30 | 3.8 KB | Gap ranking vs illustrative profile |
| `processed/data_quality.csv` | 41 metrics | 2.4 KB | Funnel, completeness, sensitivity |

Every committed `data/` file is <1 MB; committed data total ≈210 KB.
`data/raw/jobicy_snapshot.json` (670,245 bytes, gitignored) is the
only uncommitted data file. No synthetic data in any finding;
synthetic rows exist only as labelled test fixtures under `tests/`.
