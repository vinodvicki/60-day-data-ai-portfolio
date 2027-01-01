# Day 55 — Insights summary: Data Analyst Job Market Intelligence

Snapshot: 72 postings published 2026-12-25–2027-01-01 in Jobicy's
"Data Science & Analytics" category, retrieved 2027-01-01 (UTC).
Funnel S0=72 → S1=72 → S2=72 → S3=72. Analyst family n=11 (Data
Analyst 4 + BI Analyst 0 + Other Analyst 7); Data Scientist n=10.

Job listings data: Jobicy (https://jobicy.com) via its public Jobs API
(https://jobicy.com/jobs-rss-feed). Listings are a dated historical
snapshot and may be expired — check Jobicy for current status.

## Caveats (read before the findings)

- **One board, one week, remote only.** 72 postings published
  2026-12-25–2027-01-01, retrieved 2027-01-01. A census of that
  category-window, not a sample of the job market. Absence from this
  feed ≠ closed.
- **Senior-heavy, holiday-week mix.** Senior+Director 51 of 72;
  entry-level 2 of 72. The window includes Christmas–New Year week.
- **Analyst titles are thin.** Data Analyst 4 of 72; BI Analyst 0,
  Analytics Engineer 1. Headline demand is Analyst family (n=11,
  composition shown); DA-only figures are counts + intervals.
  Differences are claimed only where both n ≥ 10 and Wilson intervals
  do not overlap.
- **Mention ≠ requirement.** Frozen-lexicon match on description text;
  required vs preferred vs boilerplate cannot be distinguished.
- **Geo is eligibility, not location.** Multi-label shares can sum to
  more than 100%.
- **Salary is disclosed-only.** 38 of 72 disclose; headline stats use
  complete USD-yearly postings (n=26), no conversion or annualising,
  no external benchmark pooled.
- **Small n, wide intervals.** Every share has a Wilson 95% interval
  and denominator; thin cells (n<10) are counts + intervals only.
- **Historical snapshot.** Listings may be expired; the gap briefing
  uses a labelled illustrative profile, not a CV.

## Q1. Which skills are mentioned most?

**Evidence.** Universe (S3 n=72): SQL 50/72, 69% (58–79%); Python
49/72, 68% (57–78%); Communication 41/72, 57% (45–68%); Machine
learning 32/72, 44% (34–56%); Stakeholder 27/72, 38% (27–49%);
Experimentation 26/72 and Statistics 26/72, 36% (26–48%); Data
modelling 25/72, 35% (25–46%); Data quality 23/72, 32% (22–43%);
Dashboards & reporting 20/72, 28% (19–39%); AWS 18/72; Airflow,
Snowflake and dbt 17/72 each. Analyst family (n=11): Dashboards &
reporting 9/11 and SQL 9/11, 82% (52–95%); Communication 6/11 and
Stakeholder 6/11, 55% (28–79%); Statistics 5/11, 45% (21–72%); Data
quality 4/11 and Experimentation 4/11, 36% (15–65%); Python, Excel,
Looker and Data modelling 3/11 each, 27% (10–57%).

**Implication.** For analyst-titled demand in this feed, SQL plus
dashboard/reporting language is the core; Python's universe headline
is a scientist/engineer signal. Generic practice terms (communication,
stakeholder) rank high everywhere and should be read as posting
language, not tools to learn.

**Caveat.** Mention ≠ requirement; family n=11 means one posting is
9 percentage points and every family interval is wide. DA-only (n=4):
SQL and Dashboards & reporting 4 of 4 (CI 51–100%), Python 2 of 4
(CI 15–85%) — counts only, no ranking.

![Top 15 universe skills with Wilson whiskers](../outputs/charts/02_skill_frequency.png)

*Alt text: SQL 50/72 and Python 49/72 lead the universe; whiskers show
Wilson 95% intervals.*

## Q2. Analyst family vs Data Scientist — what actually differs?

**Evidence.** Only three skills clear the difference bar (both scopes
n≥10, non-overlapping Wilson intervals): Dashboards & reporting
higher in the Analyst family in this snapshot (9/11, 82%, CI 52–95%
vs 2/10, 20%, CI 6–51%); Python higher in Data Scientist postings
(10/10, 100%, CI 72–100% vs 3/11, 27%, CI 10–57%); Machine learning
higher in Data Scientist postings (7/10, 70%, CI 40–89% vs 0/11, CI
0–26%). All other 27 skills are indistinguishable at this n —
including SQL (9/11 vs 10/10), Statistics (5/11 vs 9/10) and
Communication (6/11 vs 8/10). Role composition: Other data role 33,
Data Engineer 11, Data Scientist 10, Other Analyst 7, ML/AI Engineer
6, Data Analyst 4, Analytics Engineer 1 (not measurable this week),
BI Analyst 0 (not measurable this week). SQL×Python co-occur in 41/72
postings (Jaccard 0.707), the strongest pair.

**Implication.** The analyst/scientist boundary in this feed is
dashboards vs Python/ML, not SQL or statistics. And a "Data Science &
Analytics" category is mostly not analyst-titled work at all — that
composition is itself the headline.

**Caveat.** Family n=11 and DS n=10 are both "small" (10≤n<20);
non-overlap is a conservative bar, so real differences below it are
labelled indistinguishable, not absent.

## Q3. Eligibility geography and whose demand this is

**Evidence.** Eligible in USA 36/72, 50% (39–61%); UK 12/72, 17%
(10–27%); Canada 7/72, 10% (5–19%); Europe 5/72, Portugal 5/72, Spain
5/72; Ireland 4/72, Poland 4/72; APAC 3/72; Brazil, Denmark, EMEA and
LATAM 2/72 each (multi-label; shares sum >100%). Level: Senior 36,
Any 19, Director 15, Entry-Level/Junior 2. Type: Full-Time 59,
Contract 11, Internship 2.

**Implication.** This is senior, remote, full-time, half-USA-eligible
demand from one board in a holiday week. It says nothing about
entry-level analyst hiring, on-site roles, or employer locations.

**Caveat.** Geo tokens are eligibility as listed; region tokens
(Europe/APAC/EMEA/LATAM) are never expanded into countries.

## Q4. Salary disclosure and the USD-yearly subset

**Evidence.** Disclosed 38/72, 53% (41–64%); all 38 complete, 0
invalid. Currency×period: USD yearly 26, EUR yearly 4, USD hourly 3,
GBP yearly 2, CAD/PLN/SGD yearly 1 each. USD-yearly complete (n=26):
median midpoint $166,185, Q1 $126,250, Q3 $224,488, IQR $98,238,
range $72,000–$281,250, median minimum $145,000, median maximum
$189,150. Analyst-family USD-yearly n=4 and Data Scientist n=6 are
suppressed (below n=8); no role salary figure is published for them.

**Implication.** Disclosure itself is the robust finding: about half
this feed prices the role, and the disclosed USD-yearly midpoints are
senior-level money, consistent with the seniority mix.

**Caveat.** Disclosers differ from non-disclosers; midpoint of a
posted range is not an offer; no FX conversion, no annualising
hourly, no external benchmark — this is not a market salary estimate.

## Q5. Skills-gap briefing (illustrative profile)

Profile: **illustrative early-career analyst reference profile — not
Victor's CV, not any real person's skills** (have: SQL, Python, Excel,
Tableau, Power BI, Git, Statistics, Dashboards & reporting,
Stakeholder, Communication; learning: R, Looker, Snowflake, BigQuery,
AWS, dbt, A/B testing, Data modelling, Data quality; none: the other
11). Gap set ranked by Analyst-family Wilson lower bound
(`gap_briefing.csv`):

| Rank | Skill | Profile | Analyst family | Data Scientist (secondary) |
|---:|---|---|---|---|
| 1 | Data quality | learning | 4/11, 36% (15–65%) | 0/10 |
| 2 | Experimentation | none | 4/11, 36% (15–65%) | 5/10 |
| 3 | Data modelling | learning | 3/11, 27% (10–57%) | 1/10 |
| 4 | Looker | learning | 3/11, 27% (10–57%) | 2/10 |
| 5 | A/B testing | learning | 2/11, 18% (5–48%) | 4/10 |
| 6 | BigQuery | learning | 2/11, 18% (5–48%) | 1/10 |
| 7 | Forecasting | none | 2/11, 18% (5–48%) | 3/10 |
| 8 | Redshift | none | 2/11, 18% (5–48%) | 0/10 |
| 9 | dbt | learning | 2/11, 18% (5–48%) | 1/10 |
| 10–20 | AWS, Airflow, Azure, ETL/ELT, GCP, Kafka, Machine learning, R, SAS, Snowflake, Spark | learning/none | 0/11 each (CI 0–26%) | ML 7/10; others ≤2/10 |

**Learn first.** Finish learning data quality and data modelling,
then Looker; A/B testing, BigQuery and dbt next. Experimentation is
the top "start" skill and bridges toward the scientist side.
Machine learning is deliberately *not* first for an analyst profile:
0/11 Analyst-family postings mention it, however strong the DS signal
(7/10) — ranking on pooled demand would have buried that distinction.
Maintain the have-set: SQL and Dashboards & reporting (9/11 each) are
the family's most-mentioned skills.

**Over-weight warning.** This feed over-weights senior, remote,
English-language, tech-leaning employers in a holiday week; family
n=11 separates ranks 1–9 by one or two mentions. Treat the order as
"finish the practice skills analysts are actually asked about here",
not as a curriculum.

## What this feed cannot tell you

- Entry-level analyst demand (2/72 entry-level postings).
- BI Analyst or Analytics Engineer demand this week (n=0 and n=1).
- On-site/hybrid hiring, other boards, or roles published before
  2026-12-25 that are still open.
- Whether a mentioned skill is required, preferred, or boilerplate.
- Employer location or regional headcount (geo is eligibility).
- Market salaries, offer salaries, or analyst-vs-scientist pay
  (disclosed-only; role subsets suppressed).
- Trends, forecasts, or whether any listing is still open.

Job listings data: Jobicy (https://jobicy.com) via its public Jobs API
(https://jobicy.com/jobs-rss-feed). Listings are a dated historical
snapshot and may be expired — check Jobicy for current status.
