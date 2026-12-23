# Insights summary — Day 46 City Complaint Intelligence Dashboard

November 2026 cohort, status as of 2026-12-23. Exact = full cohort
N=332,631. Sample = deterministic 5% sample, n=16,621, validated
against exact shares (max difference 0.363 pp). Source: NYC Open Data,
311 Service Requests from 2020 to Present (erm2-nwe9), accessed
2026-12-23; filtering/sampling described in `data/README.md`.

**Read first:** November is heating-season onset — this cohort
describes November, not a typical month or a year. Response times
cover only requests already Closed at 2026-12-23; still-open requests
have no response time yet, so median-among-closed flatters slow
agencies. Counts are not rates (no population denominator). Agencies
handle different work; this is not a best/worst league table.

## Q1 Agency load (exact)

Two agencies carry the month: NYPD 139,471 (41.9%) and HPD 97,225
(29.2%) — together 236,696, 71.2% of the cohort. Next are DSNY
22,174 (6.7%), DOT 19,613 (5.9%) and DEP 16,363 (4.9%); the smallest
are OOS 345, EDC 320 and OTI 29. Any citywide average is mostly an
NYPD+HPD average.

## Q2 Issue mix (exact, case-normalised; 180 raw → 167 types)

Illegal Parking leads at 57,299 (17.2%), then HEAT/HOT WATER 44,522
(13.4%; merged 38,635 + 5,887 case variants), Noise - Residential
31,456 (9.5%), Blocked Driveway 16,848 (5.1%) and UNSANITARY
CONDITION 12,851 (3.9%, merged). The top 12 types are 63.3% of the
cohort. Within agencies the mix is concentrated: Illegal Parking is
41.1% of NYPD, HEAT/HOT WATER 45.8% of HPD, Noise 37.7% of DEP,
Encampment 55.5% of DHS. By borough, HEAT/HOT WATER leads in the
Bronx (21.8% of Bronx) and Manhattan (14.9%); Illegal Parking leads
in Brooklyn (22.8%), Queens (21.5%) and Staten Island (13.3%).

## Q3 Response (sample, valid closed; read beside % still open)

Overall sampled median 0.29 days, p90 8.74 days (valid-closed
n=14,796); 54.2% of the sampled cohort closed within 1 day, 83.7%
within 14 days (descriptive benchmarks, not NYC SLA targets; 30-day
share 88.3% on the created-≤2026-11-23 subset, sampled n=12,469).
By agency (sample median / p90, exact % still open): NYPD 0.05d /
0.25d, 0.0% open (n=6,969); DHS 0.25d / 0.96d, 0.0% (n=379); DEP
1.76d / 8.69d, 4.8% (n=767); DSNY 1.91d / 5.98d, 2.4% (n=1,083);
DPR 2.04d / 20.78d, 43.6% (n=233); DOB 2.41d / 27.97d, 38.3%
(n=306); DOT 2.89d / 11.35d, 11.8% (n=869); HPD 3.20d / 17.52d,
20.3% (n=3,904); DOHMH 5.10d / 22.35d, 45.1% (n=201); DCWP 30.31d /
33.29d, 32.0% (n=61). TLC response is suppressed (valid-closed
n=21 <30) while 81.0% of its cohort is still open — exactly the
censoring trap: the slowest work has no response time yet.

## Q4 Backlog (exact counts; sample age)

37,295 requests (11.2%) were not Closed at fetch; 295,336 (88.8%)
were Closed. HPD alone holds 19,767 of the backlog (53.0% of all
backlog; 20.3% of HPD's cohort). Backlog share is highest where
volume is small or work is long-cycle: EDC 100% (320/320), TLC
81.0% (2,565/3,167), OOS 73.0% (252/345), DOHMH 45.1%
(3,122/6,924), DPR 43.6% (3,370/7,736), DOB 38.3% (3,686/9,624).
NYPD (5 open of 139,471) and DHS (0 of 7,814) are effectively fully
closed. Sampled backlog median age is 35.9 days overall (sampled
n=1,805); by agency medians run 32.4 days (DOT) to 37.9 days (DPR),
with 13–25% of sampled backlog older than 45 days where n≥30.

## Q5 Space (exact borough/ZIP; sample grid; counts, not rates)

Brooklyn 106,383 (32.0%), Queens 76,298 (22.9%), Manhattan 71,179
(21.4%), Bronx 67,495 (20.3%), Staten Island 10,926 (3.3%),
Unspecified 350 (0.1%) — exact. Still-open share is highest in
Manhattan (13.5%) among named boroughs. Top ZIP by count is 11226
(6,547, 2.0%), then a Bronx cluster (10467: 4,954; 10458: 4,889;
10468: 4,561). The hottest 0.01° grid cell (40.72, −73.99) holds
201 sampled requests (≈4,020 at cohort scale, approximation only);
570 cells pass the ≥5 suppression rule. No population denominator:
high count is not high rate, and reporting propensity shapes the map.

## Q6 Channels and daily pattern (exact)

ONLINE 184,305 (55.4%), MOBILE 62,170 (18.7%), PHONE 59,854
(18.0%), UNKNOWN 23,028 (6.9%), OTHER 3,274 (1.0%). Daily volume
averaged 11,088/day, peaking Monday 2026-11-16 (13,524) and lowest
Saturday 2026-11-28 (9,189, Thanksgiving weekend); weekday mean
11,443 vs weekend mean 10,258. No trend claim beyond the month.

## Data quality (exact unless labelled sample)

Closed-before-created (status Closed) 371; Closed without
closed_date 1; not-Closed with closed_date 4,241; closed after fetch
0; null latitude 4,723 (1.4%); null ZIP 3,113 (0.9%); due_date
present 978 (0.29% — no SLA analysis possible). Sample validation
max difference 0.363 pp, inside the 1.0 pp gate.
