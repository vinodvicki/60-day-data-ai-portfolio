# Day 55 — Data Analyst Job Market Intelligence

> Skill frequency, geographic-eligibility demand, salary disclosure, and
> role differences in one dated snapshot of public remote data-role
> postings — a job-skills dashboard plus a skills-gap briefing, with
> Wilson intervals on every share and thin cells labelled, never hidden.
>
> Job listings data: Jobicy (https://jobicy.com) via its public Jobs API
> (https://jobicy.com/jobs-rss-feed). Listings are a dated historical
> snapshot and may be expired — check Jobicy for current status.

![Streamlit dashboard](screenshots/dashboard.png)

## Caveats, front and centre

- **One board, one week, remote only.** 72 postings published
  2026-12-25–2027-01-01 in Jobicy's "Data Science & Analytics"
  category, retrieved 2027-01-01. This is a census of that
  category-window, not a sample of the job market: on-site/hybrid
  hiring, other boards, and roles published earlier but still open are
  invisible. Absence from this feed ≠ closed.
- **Senior-heavy, holiday-week mix.** Senior+Director postings are 51
  of 72; entry-level inference is not supported (2 of 72). The window
  includes the Christmas–New Year week; posting volume and mix are
  seasonal either way.
- **Analyst titles are thin.** Data Analyst titles: 4 of 72; BI Analyst
  0, Analytics Engineer 1. Headline skill demand is therefore reported
  for the Analyst family (DA + BI Analyst + Other Analyst, n=11,
  composition 4 + 0 + 7) with DA-only figures as counts + intervals.
  Role differences are claimed only where both roles have n ≥ 10 and
  Wilson 95% intervals do not overlap.
- **Mention ≠ requirement.** A skill counts if the frozen lexicon
  (`data/lexicon.csv`, v1) matches the description text. Required vs
  preferred vs company-stack boilerplate cannot be distinguished;
  generic practice terms (communication, stakeholder) inflate
  accordingly.
- **Geo is eligibility, not location.** `jobGeo` says where applicants
  may be, not where the employer or the work is. Multi-label shares
  can sum to more than 100%.
- **Salary is disclosed-only.** 38 of 72 postings disclose salary;
  headline stats use the complete USD-yearly subset (n=26) with no
  currency conversion and no annualising. Disclosers differ from
  non-disclosers; this is not a market salary estimate and no external
  benchmark is pooled.
- **Small n, wide intervals.** Every share carries a Wilson 95%
  interval and its denominator. Thin cells (scope n < 10) are counts +
  intervals only, never bare percentages or rankings.
- **Historical snapshot.** Listings may be expired; links go to the
  original Jobicy pages. Nothing here is a live vacancy list, a hiring
  forecast, or career advice for a specific person; the gap briefing
  uses a labelled illustrative profile, not a CV.

## Dataset

One pass over `GET https://jobicy.com/api/jobs?count=100&industry=data-science`
("Data Science & Analytics"), retrieved 2027-01-01T14:32:02Z, API
version 2.4.1, 1 page. Jobicy's terms expressly permit storing,
processing, redistributing and AI-analysing listings to extract skills,
with Jobicy credited and per-listing links to the original Jobicy URL
(verbatim quotes in `data/README.md`). The raw snapshot JSON is
gitignored by exact path and SHA-256 pinned in `data/data_source.json`
(670,245 bytes; not committing employer HTML is a project choice, not
a licence restriction). The committed minimal extract plus 9 processed
tables under `data/processed/` are the provenance record; no
description text is committed.

Filter funnel: S0 raw records 72 → S1 unique `id` 72 (0 duplicates
dropped) → S2 analysis universe 72 (0 missing title/description) → S3
skill denominator 72 (0 descriptions under 200 chars; stripped
description median 6,210.5 chars). No duplicate title+company pairs;
5 titles matched multiple role patterns (auditable via
`title_role_matches` in `postings.csv`).

## Headline findings (Q1–Q5)

### Q1. Which skills are mentioned most?

Universe (S3 n=72): **SQL 50/72, 69% (Wilson 95% CI 58–79%)** and
**Python 49/72, 68% (57–78%)** lead, then Communication 41/72, 57%
(45–68%), Machine learning 32/72, 44% (34–56%), Stakeholder 27/72,
38% (27–49%), and Experimentation and Statistics at 26/72 each, 36%
(26–48%). Analyst family (n=11: Data Analyst 4 + BI Analyst 0 + Other
Analyst 7): **Dashboards & reporting and SQL are each mentioned in
9/11 postings, 82% (52–95%)**, then Communication and Stakeholder
6/11, 55% (28–79%), Statistics 5/11, 45% (21–72%), and Data quality
and Experimentation 4/11, 36% (15–65%). Python is mentioned in only
3/11 Analyst-family postings, 27% (10–57%) — the universe Python
figure is driven by scientist/engineer titles, not analyst titles.
DA-only inset (n=4, counts + intervals only): SQL and Dashboards &
reporting 4 of 4 (CI 51–100%); Python 2 of 4 (CI 15–85%).

![Top 15 skills mentioned in the universe, with Wilson whiskers and counts](outputs/charts/02_skill_frequency.png)

*Alt text: horizontal bars for the top 15 universe skills; SQL 50/72
and Python 49/72 lead with wide Wilson whiskers.*

### Q2. How do Analyst-family postings differ from Data Scientist postings?

Analyst family n=11 vs Data Scientist n=10 — both small, so only
three differences clear the locked bar (both n ≥ 10 and
non-overlapping Wilson intervals): **Dashboards & reporting is higher
in the Analyst family in this snapshot** (9/11, 82%, CI 52–95% vs
2/10, 20%, CI 6–51%); **Python is higher in Data Scientist postings**
(10/10, 100%, CI 72–100% vs 3/11, 27%, CI 10–57%); **Machine learning
is higher in Data Scientist postings** (7/10, 70%, CI 40–89% vs 0/11,
CI 0–26%). Every other skill is **indistinguishable at this n**,
including SQL (9/11 vs 10/10) and Statistics (5/11 vs 9/10). The
role-composition finding matters as much: of 72 postings in a "Data
Science & Analytics" feed, only 4 carry a Data Analyst title, 0 a BI
Analyst title (present in feed at n=0 — not measurable this week),
1 an Analytics Engineer title (n=1, not measurable this week), while
33 are Other data roles and 11 are Data Engineers.

![Role composition counts with thin roles hatched](outputs/charts/01_role_composition.png)

*Alt text: Other data role 33, Data Engineer 11, Data Scientist 10,
Other Analyst 7, ML/AI Engineer 6, Data Analyst 4, Analytics Engineer
1, BI Analyst 0; Analyst family n=11.*

![Skill-mention heatmap for scopes with S3 n at least 10](outputs/charts/03_role_skill_heatmap.png)

*Alt text: heatmap of top-12 universe skills across Analyst family
(n=11), Data Scientist (n=10), Data Engineer (n=11) and Other data
role (n=33); cells show share and count.*

### Q3. Where are applicants eligible to be, and whose demand is this?

Eligibility (multi-label, S2 n=72, shares can sum >100%): **eligible
in USA 36/72, 50% (39–61%)**, UK 12/72, 17% (10–27%), Canada 7/72,
10% (5–19%), then Europe, Portugal and Spain at 5/72 each, Ireland
and Poland at 4/72 each, APAC 3/72. This is where applicants may be,
not where employers or jobs are. Seniority mix: Senior 36, Any 19,
Director 15, Entry-Level/Junior 2 — Senior+Director 51/72, 71%. Job
type (first listed): Full-Time 59, Contract 11, Internship 2. Whose
demand is this? Mostly senior, remote, full-time, USA-eligible hiring
on one board in a holiday week.

### Q4. How often is salary disclosed, and what does USD-yearly look like?

Salary is disclosed in **38/72 postings, 53% (41–64%)**, and all 38
are complete (both bounds positive, max ≥ min; 0 invalid). By
currency×period: USD yearly 26, EUR yearly 4, USD hourly 3, GBP
yearly 2, CAD/PLN/SGD yearly 1 each — counted and listed, never
converted or pooled. Complete USD-yearly subset (n=26): **median
midpoint $166,185, Q1 $126,250, Q3 $224,488 (IQR $98,238), midpoint
range $72,000–$281,250**; median of minimum $145,000, median of
maximum $189,150. Analyst-family (n=4) and Data Scientist (n=6)
USD-yearly subsets are below the n≥8 threshold, so their salary stats
are suppressed in `salary_summary.csv` — no role salary claim is made.

### Q5. What should the illustrative profile learn first?

Against the labelled **illustrative early-career analyst reference
profile — not Victor's CV, not any real person's skills**
(`data/reference_profile.csv`: 10 have / 9 learning / 11 none), ranked
by Analyst-family Wilson lower bound: the top gap skills are **Data
quality (learning, 4/11, 36%, CI 15–65%)** and **Experimentation
(none, 4/11)**, then Data modelling and Looker (learning, 3/11 each),
then A/B testing, BigQuery and dbt (learning, 2/11 each) alongside
Forecasting and Redshift (none, 2/11 each). Everything else in the gap
set — including Machine learning, R, Snowflake, AWS and Spark — is
mentioned in **0/11** Analyst-family postings in this snapshot, so
this feed gives no analyst-family reason to learn ML first, however
loud the Data Scientist signal (7/10) is. Finish-learning advice:
data quality, data modelling, Looker, then A/B testing/BigQuery/dbt.
Caveat beside the advice: the family denominator is 11 senior-leaning
remote postings; ranks 1–9 are separated by one or two mentions, and
the feed over-weights senior/stack language. Full briefing in
`outputs/insights_summary.md`.

## Method in one paragraph

Titles are classified into 8 roles by priority-ordered regex with a
management guard (`src/roles.py`); skills are extracted from the
HTML-stripped description only (never the title, to avoid circularity)
with a frozen 30-skill lexicon committed as data before the fetch
(`data/lexicon.csv`); geography is multi-label eligibility; salary
stats use complete USD-yearly postings only; every share carries a
Wilson 95% interval; thin scopes (n<10) are counts + intervals only;
the gap ranking is Analyst-family-first by Wilson lower bound. Three
documented SQL queries (`docs/sql_queries.md`, stdlib `sqlite3`)
reproduce headline tables from the committed CSVs as a cross-check.
Hand validation, traps, and sensitivity (duplicate-collapse max share
difference 0.000000 — there were no duplicate pairs) are in
`docs/methods_and_caveats.md`.

## How to run

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python src/data_pipeline.py --offline   # rebuild from pinned raw cache
.venv/bin/python -m src.make_charts                # 5 charts from processed CSVs
.venv/bin/streamlit run src/app.py --server.port 8502
.venv/bin/python -m pytest --cov=src --cov-fail-under=30
```

`--offline`/`--use-cache` never calls the network and never rewrites
`data/data_source.json`; a fresh fetch is a new snapshot and requires
`--fetch --accept-new-snapshot` (see `docs/methods_and_caveats.md`).
Tests run offline on labelled synthetic fixtures; CI never calls
Jobicy. Final optimizer gate: **28 passed, coverage 81.11%** (single
figure; the Streamlit `app.py` is exercised by the smoke gate, not
only by pytest).

## Repository structure

```
data/            lexicon + reference profile (inputs), data_source.json pin,
                 processed/ (9 tables), raw/ (gitignored snapshot)
src/             roles, lexicon, metrics, sql_queries, data_pipeline,
                 make_charts, app (Streamlit, 7 tabs)
notebooks/       analysis.ipynb (executed, reads committed CSVs only)
outputs/         charts/ (5 PNGs), insights_summary.md (Q1–Q5 briefing)
docs/            methods_and_caveats.md, sql_queries.md, probe-summary.json
tests/           offline unit/fixture/smoke tests
screenshots/     dashboard.png (real Streamlit capture)
```

## Licence and attribution

Code is MIT (`LICENSE`, code only). Listing data terms are Jobicy's,
not MIT: Job listings data: Jobicy (https://jobicy.com) via its
public Jobs API (https://jobicy.com/jobs-rss-feed). Listings are a
dated historical snapshot and may be expired — check Jobicy for
current status. Per-listing links point to the original Jobicy URL,
unchanged.
