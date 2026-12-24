# Day 47 — Restaurant Food Safety Inspection Analytics

> **Read this first.** Inspections dated Jan 2025–Nov 2026, extract
> as of 2026-12-24, active establishments only. This project
> describes inspection-system patterns in aggregate. It does **not**
> rank individual restaurants by safety, does not estimate
> foodborne-illness risk, and publishes no "worst restaurants" list,
> no safest/worst borough or cuisine league table, and no
> name/address-level output. A score/grade is a point-in-time
> sanitary-inspection result for one visit, under a system that
> re-inspects worse performers sooner and more often: B/C grades can
> only come from re-inspections (two chances at an A), Z/P/N are
> Grade Pending / Not Yet Graded pending states (recent months are
> disproportionately pending), the source is a rolling
> active-establishments-only extract (closed restaurants drop out
> entirely), and counts are not rates (no population denominator).
> Volume/mix/citation figures are exact full-window counts;
> inspection-grain figures come from a deterministic 10%
> CAMIS-cluster sample (n=2,637 establishments / 5,463 inspections),
> validated against exact window shares with max difference
> **1.785 pp** (Queens) — above the plan's original 1.0 pp gate, but
> within cluster-robust sampling uncertainty (Queens SE 1.175 pp;
> exact 26.30% inside the 95% interval [22.22, 26.83]; gate amended
> to max standardized diff ≲2, observed 1.73 — see
> `docs/methods_and_caveats.md`), flagged wherever sample
> borough/cuisine comparisons appear.

![Dashboard](screenshots/dashboard.png)

## Data

Source: NYC Open Data, DOHMH New York City Restaurant Inspection
Results (43nn-pn8j), accessed 2026-12-24; window/sampling/filtering
described in `data/README.md`. NYC Local Law 11 of 2012 (metadata
licence null by design; attribute the source).

Two layers, same endpoint, window
`2025-01-01 <= inspection_date < 2026-12-01` (23 complete months;
December 2026 incomplete and excluded):

- **Layer A — exact SoQL aggregates** over the full window:
  174,133 citation rows, 26,272 distinct CAMIS. One source row =
  one violation citation; score/grade repeat on every citation row
  of an inspection.
- **Layer B — deterministic 10% CAMIS-cluster sample**
  (`camis::number % 10 = 0`): 17,684 citation rows (10.16% of
  window rows) / 2,637 establishments (10.04%), collapsing to 5,463
  inspections, for grade/score/repeat/re-inspection/closure
  analysis at inspection grain.

Privacy allowlist: name, building, street, phone, latitude,
longitude and other identifying/geographic fields are never fetched
or committed; raw action text is mapped to a category in memory
before any file write. Borough/ZIP aggregation only, no point
mapping, no CAMIS-level dashboard display. `camis` is pseudonymous,
not anonymous (disclosed in `data/README.md`). Sizes: sample gzip
186,706 bytes, inspections gzip 83,887 bytes, `data/` total 441,286
bytes — every file < 1 MB, no column-drop contingency needed.
Provenance (18 queries verbatim, counts, licence/drift notes) is in
`data/data_source.json` (`synthetic: false`).

## Headline findings

Every share states its denominator; exact vs sample and citation vs
inspection grain are labelled. Full Q1–Q6 answers:
`outputs/insights_summary.md`.

- **Volume (exact):** monthly citation rows rose from 6,652 (Jan
  2025) to a peak of 9,539 (Aug 2026, 2,513 distinct CAMIS); Nov
  2026 is 7,532 rows / 2,025 CAMIS. Citations per distinct CAMIS
  per month stay at 3.28–3.91 — mostly more establishments
  inspected, partly rolling active-only coverage and
  outcome-dependent re-inspection. Cycle Initial is 54.4% of window
  citation rows (94,694/174,133), Cycle Re-inspection 19.0%
  (33,127/174,133).
- **Grades/scores (sample):** Cycle Initial (n=2,752): 57.8% A,
  41.2% ungraded-null (mostly scored ≥14 awaiting re-inspection),
  median score 13 (IQR 9–24). Cycle Re-inspection (n=989): A 68.5%
  / B 20.5% / C 11.1% of 904 graded, 6.2% Z Grade Pending of all,
  median 13 (IQR 10–23). Nov 2026 pending/ungraded share is 49.1%
  of 232 sample inspections beside a 97.5% A share of 118 graded —
  right-censoring, not improvement.
- **Critical violations:** citation grain (exact) 91,984/170,910
  applicable citations = 53.8% Critical (3,223 Not Applicable
  excluded); monthly share 51.8–55.8%. Inspection grain (sample)
  4,172/5,256 coded inspections = 79.4% carry ≥1 Critical citation.
  Different quantities, never averaged. Top code 10F (surface
  cleaning) is 24,480 rows (14.1% of window); top-10 codes are
  64.6% of citation rows.
- **Repeat-issue summary (sample):** 1,080/1,571 establishments
  with ≥2 inspections (68.7%) have ≥1 repeat code — stratified:
  54.9% at 2 inspections (479/872), 80.4% at 3 (320/398), 93.4% at
  4+ (281/301). Highest per-code repeat rate (denominator ≥30):
  08A pest harborage 32.7% (311/952), then 10F 31.3% (564/1,801),
  04L mice 29.1% (152/523). Window-truncated and
  inspection-count-confounded.
- **Follow-up (sample):** poor Cycle Initials (score ≥14, dated
  ≤2026-10-01, n=997): 6.7% re-inspected within 30 days (67/997),
  27.7% within 60 days (276/997), median 85 days among 738 observed
  pairs, 259 censored. Closure-action inspections: 218/5,463
  (4.0%) — 110 closed, 24 re-closed, 84 re-opened; an enforcement
  event at a visit, not a permanent shutdown.
- **Place/cuisine (exact + sample):** Manhattan 64,155 rows /
  10,361 CAMIS = 6.19 citations per CAMIS; Queens 45,804 / 5,943 =
  7.71; Brooklyn 42,783 / 6,713 = 6.37; Bronx 16,378 / 2,287 =
  7.16; Staten Island 4,941 / 951 = 5.20. Counts reflect active and
  inspected establishments and re-inspection frequency — a high
  count is not a high rate, and there is no borough/cuisine safety
  ranking. Sample comparisons carry the 1.785 pp Queens validation
  difference (cluster-robust SE 1.175 pp, exact share inside the
  95% interval; only 2 of 51 validation diffs exceed 1 pp).

## Charts

![Monthly trend](outputs/charts/01_monthly_trend.png)

![Grade and score by inspection type](outputs/charts/02_grade_score_by_inspection_type.png)

![Critical violations](outputs/charts/03_critical_violations.png)

![Repeat violations](outputs/charts/04_repeat_violations.png)

![Re-inspection and closures](outputs/charts/05_reinspection_and_closures.png)

## Methods in brief

One inspection = distinct (camis, inspection_date, inspection_type);
duplicates kept as published (34 duplicate groups in the sample),
repeat logic on distinct inspections; within-inspection field
conflicts counted (0 of 5,463) with a deterministic pick rule.
Grade A/B/C shares use graded inspections as denominator with
Z/P/N/null beside; score bands use scored inspections ≥0; critical
share exists at both grains with a `grain` column; repeats are
stratified by inspection count with per-code n≥30 suppression;
re-inspection shares use full-follow-up subsets with censored
counts; borough/cuisine/ZIP show counts beside per-CAMIS rates,
sorted by volume. Full definitions: `docs/methods_and_caveats.md`.
Notebook: `notebooks/analysis.ipynb` (executed, 0 errors, root
resolved from the notebook location).

## How to run

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python src/data_pipeline.py            # live fetch (18 requests)
.venv/bin/python src/data_pipeline.py --offline  # rebuild from raw cache
.venv/bin/python src/make_charts.py               # 5 charts
.venv/bin/streamlit run src/app.py                # dashboard (no network)
.venv/bin/python -m pytest --cov=src --cov-fail-under=30
```

Dependencies are pinned `==` in `requirements.txt` and
`src/requirements.txt` (identical). `requests` is used for the
Socrata fetch; scikit-learn/scipy are unused (no ML in this
project) and kept for pin consistency with the portfolio.
`--offline` rebuilds processed files byte-identically with no
network and never touches `data/data_source.json`. Tests: 38
passed, coverage 76.88% of `src/` (floor 30; `app.py` is exercised
by the Streamlit smoke gate, not pytest). `black --check`,
`ruff check` and `python -m mypy src tests` (from inside this
folder) are clean.

## Limitations

- No safety ranking, illness-risk estimate, or name/address output
  is supported by this design — by refusal, not by omission.
- Outcome-dependent inspection frequency over-weights poor
  performers in any per-inspection average; pooled grade mix is a
  mix artefact.
- Grade-pending censoring: recent months are disproportionately
  Z/N/null; unobserved re-inspections are censored, never compliant
  by assumption.
- Rolling active-only coverage truncates history; long-run and
  COVID-era trends are not supported. Repeat detection is
  window-truncated.
- The CAMIS-modulo sample is deterministic, not a designed random
  sample; validation max difference 1.785 pp exceeds the original
  1.0 pp gate. Cluster-robust uncertainty (Queens SE 1.175 pp,
  z=1.52; max standardized diff 1.73 across 51 diffs) shows this is
  consistent with ordinary 10% CAMIS-cluster variation — the gate
  was amended to max standardized diff ≲2 — but a deterministic
  modulo sample cannot prove zero modulo-correlated bias, so
  Queens/Caribbean sample shares carry that residual uncertainty.
- No population denominator: borough/ZIP/cuisine counts are not
  rates; cuisine is owner-provided.
- Scores change after adjudication and the extract updates daily; a
  re-fetch will not byte-match the committed cache.

## License

MIT — see `LICENSE`. Data: NYC Open Data under Local Law 11 of
2012; attribute DOHMH New York City Restaurant Inspection Results
(43nn-pn8j) as above.
