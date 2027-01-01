# Methods and caveats — Day 55

Job listings data: Jobicy (https://jobicy.com) via its public Jobs API
(https://jobicy.com/jobs-rss-feed). Listings are a dated historical
snapshot and may be expired — check Jobicy for current status.

## Universe and funnel

One pass over `GET https://jobicy.com/api/jobs?count=100&industry=data-science`,
following `nextCursor` sequentially (1 page returned), descriptive
User-Agent, 30 s timeout, one retry on 429/5xx/network error honouring
`Retry-After` (capped 120 s). Retrieved 2027-01-01T14:32:02Z; snapshot
date 2027-01-01 (UTC); API version 2.4.1. Publication window
2026-12-25T20:21:08Z–2027-01-01T06:17:18Z (the API's 7-day window,
Christmas–New Year week).

Funnel (all stages in `data/processed/data_quality.csv`): S0 raw
records 72; S1 unique `id` 72 (0 exact duplicates dropped); S2
analysis universe 72 (0 excluded for missing/blank title, 0 for
missing/blank stripped description); S3 skill denominator 72 (0
excluded for stripped description <200 chars; description chars min
2,097, median 6,210.5, max 15,895). No other exclusions: no filtering
by level, type, geo, salary presence, company, or title keywords.
Duplicate normalised (title, company) pairs: 0, so the collapsed-pair
sensitivity is exactly 0.000000 maximum absolute share difference
across the 30 universe skills. Multi-role titles: 5 (see
`title_role_matches`). Field completeness over unique-id records:
every field 72/72 except `jobLevelSlugs` 53/72 and the four salary
fields 38/72. Nothing is imputed.

## Role classification (title only)

Priority order: Analytics Engineer, BI Analyst, Data Scientist, Data
Analyst, Data Engineer, ML/AI Engineer, Other Analyst (`analyst`),
Other data role. Word-boundary regex on the whitespace-normalised
title; all matches recorded in `title_role_matches`; `role` is the
first match. Management guard: titles containing "head of",
"director", "vp", "vice president" or "chief" cannot match the six
practitioner patterns (e.g. "Director, Data Science" and "Head of
Analytics Engineering" are Other data role; "Business Intelligence
Data Architect" is not BI Analyst). Analyst family = Data Analyst +
BI Analyst + Other Analyst (4 + 0 + 7 = 11). Counts: Other data role
33, Data Engineer 11, Data Scientist 10, Other Analyst 7, ML/AI
Engineer 6, Data Analyst 4, Analytics Engineer 1, BI Analyst 0.

## Skill lexicon (frozen, description only)

`data/lexicon.csv`: lexicon v1, frozen 2027-01-01 in plan section 4.2
*before* the snapshot was fetched; exactly 30 skills with committed
regex patterns. Matching text is the HTML-stripped, entity-unescaped
description only — title text is never skill-matched (it is the role
classifier's input; reusing it would be circular, e.g. an "ML
Engineer" title auto-counting Machine learning). A posting mentions a
skill if the pattern matches at least once; frequency is not weighted.
Mention ≠ required/preferred/boilerplate; negation ("no SQL required")
is not modelled; hybrid titles and non-English descriptions undercount.

Traps designed in: Excel excludes "excellent" (word boundary) and the
verb "excel at/in/as" (lookahead); SAS is uppercase-only; Spark
requires Apache/PySpark/Spark SQL, a governing verb, or a tool-list
lookahead (generic "spark innovation" does not count); Power BI
spacing variants; SQL dialects (MySQL/PostgreSQL/Postgres/T-SQL/PL/SQL)
count as SQL; ML abbreviation is uppercase-only; R matches only
capital-R contexts (RStudio, "R programming", "in/using/with R",
Python/R, list contexts). Explicitly excluded: Go (verb trap, low
analyst relevance — undercounted by design), Java/JavaScript/C/C++
(engineering signal), generic "analytics"/"data" (category-defining).
Adding or removing a skill after the fetch would require a plan change
and a lexicon version note; none was made.

### Hand validation (coder; patterns not retuned)

Every hit for the four trap skills was eyeballed against the raw
description (no description text committed):

- **R: 4 hits, 1 true positive, 3 false positives.** The true hit is
  "Proficiency with Python/R". All three false positives are the same
  employer boilerplate phrase "with R&D hubs across Europe…" — the
  `with\s+R\b` alternative matches "with R" before the ampersand.
  Reported as-is per plan: the frozen pattern was not retuned against
  the snapshot. Universe R demand (4/72) is therefore overstated;
  Analyst-family R is 0/11 either way, so no headline or gap claim
  depends on it. A v2 lexicon should add a negative lookahead for
  `&D`.
- **SAS: 1 hit, 1 true positive** ("developing SAS programs",
  biostatistician posting), 0 false positives.
- **Spark: 8 hits, 8 true positives** (PySpark / Spark SQL / tool
  lists), 0 false positives.
- **Excel: 6 hits, 6 true positives** (Microsoft Excel / Excel skills),
  0 false positives.
- Snowflake (17 hits) contexts checked: all are warehouse/stack
  mentions, several in "such as Snowflake, Databricks…" lists —
  counted as mentions per the locked definition, boilerplate caveat
  applies.

Hand recomputation from the committed CSVs matched exactly: Analyst
family SQL 9/11 = 0.818182, Wilson 95% CI 0.523019–0.948632; universe
SQL 50/72 = 0.694444, CI 0.580458–0.788734; USD-yearly midpoint median
$166,185 (n=26, middle pair $162,370/$170,000).

## Intervals, thin cells, difference claims

Wilson 95% score interval (z = 1.959963984540054) for every share;
k=0 → lower 0, k=n → upper 1, n=0 → blank share/CI with
`status=no_postings`. Thin: 1≤n<10 (count + share + CI in tables,
"x of n" + interval in prose, never a bare %, ranking, or difference
claim). Small: 10≤n<20 (share + CI, flagged). A role difference is
claimed only where both scopes have n≥10 *and* Wilson intervals do
not overlap; otherwise "indistinguishable at this n". No p-values.
Only three Analyst-family (n=11) vs Data Scientist (n=10) differences
clear the bar: Dashboards & reporting higher in the family; Python and
Machine learning higher in Data Scientist postings.

## Geography, salary, gap definitions

Geo: split `jobGeo` on commas, normalise aliases (US/United States →
USA; United Kingdom/Great Britain → UK; Global/Anywhere/Remote →
Worldwide; Europe/APAC/EMEA/LATAM/Americas kept as region tokens),
dedupe within posting, blank → Unknown (none in this snapshot).
Multi-label: a posting counts once per token, denominator S2=72,
shares can sum >100%. Wording is always "eligible in X".

Salary: disclosed = min or max present and >0 (38/72); complete =
both present, both >0, max≥min (38/38 disclosed; 0 invalid).
Currency uppercased, period lowercased; no FX conversion, no
annualising hourly, no pooling across currency/period. Headline =
complete USD-yearly (n=26): midpoint (min+max)/2, median/Q1/Q3/IQR by
linear-interpolation quantiles. Role/family stats suppressed below
subset n=8 (Analyst family n=4, Data Scientist n=6 suppressed; Other
data role n=10 is shown in the table but not headlined).

Gap: primary demand Analyst family, Data Scientist and pooled shares
secondary. Gap set = profile level learning/none (20 skills), ranked
by Analyst-family Wilson lower bound desc, tie-break share desc, then
skill A→Z; have-skills unranked. No composite score. The profile is
the labelled illustrative early-career analyst reference profile — not
Victor's CV, not any real person's skills.

## SQL cross-check

`src/sql_queries.py` holds three named queries (documented verbatim in
`docs/sql_queries.md`), executed in the notebook against in-memory
stdlib `sqlite3` loaded from the committed CSVs and unit-tested to
reproduce the CSV-derived answers: top-15 universe skills,
Analyst-family gap ranking joined to the reference profile, and geo
eligibility shares. SQL is a reproducibility cross-check, not a second
source of truth.

## Reproducibility

`python src/data_pipeline.py` uses the raw cache when its SHA-256
matches the `data_source.json` pin, else fetches once; `--offline` /
`--use-cache` never networks and never writes `data_source.json`;
`--fetch` stops if the new hash differs from the pin unless
`--accept-new-snapshot` is passed (a re-fetch is a new dated snapshot,
never a silent overwrite). Offline rebuild from the pinned cache
regenerates all 9 processed CSVs byte-identical (stable sorts, 6-dp
shares/CIs, 2-dp money, lowercase booleans, UTF-8, LF, no
environment/timestamp rows). Tests run offline on labelled synthetic
fixtures; CI never calls Jobicy. Dashboard and charts read processed
CSVs only.

## Full caveats

- **One board, one week, remote only.** 72 postings published
  2026-12-25–2027-01-01 in Jobicy's "Data Science & Analytics"
  category, retrieved 2027-01-01. A census of that category-window,
  not a sample of the job market; on-site/hybrid hiring, other
  boards, and earlier-published open roles are invisible. Absence
  from this feed ≠ closed.
- **Senior-heavy, holiday-week mix.** Senior+Director 51 of 72;
  entry-level 2 of 72; window includes Christmas–New Year week.
- **Analyst titles are thin.** Data Analyst 4 of 72; BI Analyst 0,
  Analytics Engineer 1. Headline demand is Analyst family (n=11,
  composition shown); DA-only figures are counts + intervals.
- **Mention ≠ requirement** (see lexicon section; R false positives
  documented above).
- **Geo is eligibility, not location.** Multi-label shares can sum
  to more than 100%.
- **Salary is disclosed-only.** 38 of 72 disclose; headline stats use
  complete USD-yearly postings (n=26); no conversion, annualising, or
  external benchmark. Not a market salary estimate.
- **Small n, wide intervals.** Thin cells (n<10) are counts +
  intervals only, never bare percentages or rankings.
- **Historical snapshot.** Listings may be expired; links go to the
  original Jobicy pages. No live vacancy list, hiring forecast, or
  personal career advice; gap profile is illustrative.
