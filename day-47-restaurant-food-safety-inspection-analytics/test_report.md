# Test report — Day 47 Restaurant Food Safety Inspection Analytics (Stage 4 Tester, 2026-12-24)

## Verdict: CONDITIONAL PASS — ship sample findings with published bias/uncertainty caveat + gate amendment (option a)

All code/data/dashboard gates pass exactly as claimed. The one
breach is the plan §4/§8 sample-validation gate (max 1.785 pp >
1.0 pp). Independent cluster-robust analysis below shows this
breach is **consistent with ordinary CAMIS-cluster sampling
variation at a 10% fraction — the 1.0 pp gate was mis-calibrated
for a cluster design, not evidence of a code or sampling defect.**
Recommendation: orchestrator amends the gate (rationale in
§"Escalation adjudication"), optimizer adds the SE/interval
quantification to methods/README/insights and fixes one stale
file-size figure (D2), then publish. No redesign, no re-fetch,
and absolutely no change of modulo digit (that would be
cherry-picking on the validation outcome).

Tester edited no code/docs. Only outputs: this report,
`checkpoint-stage4-tester.md`, and a fresh
`screenshots/dashboard.png` (smoke gate).

## Gate results (all re-run independently in coder's `.venv`, Python 3.12.3)

| Gate | Result |
|---|---|
| `py_compile src/*.py tests/*.py` | OK |
| `pytest --cov=src --cov-fail-under=30` | **38 passed** (59.62 s), **coverage 76.88%** (app.py 11.70%, data_pipeline 77.55%, make_charts 94.71%, metrics 97.78%) — matches coder claim exactly |
| `black --check src tests` | clean, 11 files unchanged |
| `ruff check src tests` | clean |
| `python -m mypy src tests` (from inside day folder) | clean, 11 source files |
| Offline rebuild | sha256 of all 18 processed files + `data/data_source.json` taken before, `PYTHONHASHSEED=12345 .venv/bin/python src/data_pipeline.py --offline` exit 0 ("18 processed files written"), **all 19 hashes OK after** — byte-identical, `data_source.json` untouched |
| Notebook | 32 cells (17 code, execution counts 1–17, 15 markdown), **0 error outputs** |
| Sizes | largest data file sample csv.gz 186,706 B; every data file <1 MB; `data/` file-byte total **441,286 B** (<5 MB) |
| Privacy | raw sample header exactly the 13-column allowlist (`camis, boro, zipcode, cuisine_description, inspection_date, inspection_type, action_category, violation_code, critical_flag, score, grade, grade_date, source_row`); all 31 committed CSV headers inspected — no name/address/phone/lat-long column anywhere; grep hits for those words are only the exclusion lists in `data_source.json`/`data/README.md`/README/methods and "street" inside a violation description. All sample `camis % 10 == 0`, 2,637 distinct CAMIS, 17,684 rows |
| Charts (5, inspected visually) | All legible, share/count axes from 0, denominators + exact/sample layer + window/extract labelling on-chart, source/caveat footnotes. 01 trend bars+trailing mean+distinct CAMIS; 02 grade mix (n per group) + score bands with % and medians; 03 monthly critical share (0–70 axis, not truncated) + top-10 codes with counts/shares; 04 repeat strata with n/N + per-code rates with denominators; 05 re-inspection timing (738/997, 259 censored on-chart) + monthly closures. One cosmetic defect D3 below |
| Caveat-first / no ranking | README banner, insights blockquote, methods blockquote and dashboard banner all precede any metric; no-ranking, selection, pending/censoring, coverage, counts≠rates and 1.785 pp validation bias all present; borough/cuisine sorted by volume with counts beside rates; no safety ranking anywhere |

## Streamlit smoke gate (mandatory)

- Port **8504** verified free before start (8502/8503 also free;
  coder's ports not reused). `streamlit run src/app.py
  --server.port 8504 --server.headless true`.
- `GET /` → **HTTP 200**; `GET /_stcore/health` → **HTTP 200**
  body `ok`. Server log clean (startup lines only, no errors/
  tracebacks through three screenshot captures).
- Real full-page screenshot via headless Chromium CDP (22 s real
  wait, 1400×12000 CSS viewport at 0.55 scale → 770×6600 PNG)
  overwrote `screenshots/dashboard.png`: **791,708 bytes**
  (<1 MB; replaces coder's 310,573 B top-of-page capture).
  Inspected visually end-to-end: caveat banner first (incl.
  "max difference 1.78 pp — above the plan's 1.0 pp gate"),
  KPIs 174,133 / 26,272 / 2,637 / 5,463 / 53.8% / 68.7% / 85,
  trend + type-mix, grades/scores, violations/repeats,
  follow-up/closures, borough/cuisine/ZIP, validation + DQ
  tables, sample explorer aggregates (5,463 / 2,637 / median 13
  / 88.0% A of graded / 46.8% pending / 79.4% critical) — all
  render, no crash, no CAMIS-level rows.
- Server killed (wrapper + child), **port 8504 verified free**
  afterwards (CDP port 9224 also free).

## Hand-validated metric (independent arithmetic from committed CSVs)

Exact critical share, from raw `data/raw/critical_flag_counts.csv`
(Critical 91,984; Not Critical 78,926; Not Applicable 3,223):

91,984 / (91,984 + 78,926) = 91,984 / 170,910 = **53.8201%**,
vs `critical_summary.csv` overall 0.538201 and README/insights
53.8% — diff 0. Denominator correctly excludes Not Applicable.

## Headline-number verification (README + insights vs committed CSVs)

Every headline figure spot-checked against the processed/raw
CSVs; all match (rounding only): window 174,133 rows / 26,272
CAMIS; monthly 6,652 (Jan 2025) → peak 9,539 (Aug 2026, 2,513
CAMIS), Nov 2026 7,532/2,025, citations-per-CAMIS range
3.28–3.91, 2025 total 83,684, Jan–Nov 2026 90,449; Cycle
Initial 94,694 (54.4%), Cycle Re-inspection 33,127 (19.0%),
Pre-permit Op. Initial 23,847 (13.7%), grade presence 38.8% /
96.0%; sample grades (Initial n=2,752: A 1,591 = 57.8%, N 26,
null 1,135 = 41.2%; Re-inspection n=989: A/B/C 619/185/100,
68.5% A of 904 graded, Z 61 = 6.2%); medians 13 (IQR 9–24) /
13 (IQR 10–23), score bands 59.8/20.5/19.7 and 62.9/22.8/14.4;
Nov 2026 pending 114/232 = 49.1%, A 115/118 = 97.5%; critical
53.8% exact (monthly 51.8–55.8%), 4,172/5,256 = 79.4% sample
inspection grain (88.8% / 91.3% / 14.5% by group); top codes
10F 24,480 (14.1%), 08A 14,127, 06C 12,060, 02G 11,651, 10B
11,384, 06D 10,857, top-10 112,432/174,133 = 64.6%; repeat
1,080/1,571 = 68.7% (479/872 = 54.9%, 320/398 = 80.4%,
281/301 = 93.4%), repeat citations 5,849/17,477 = 33.5%,
cycle-only 873/1,145 = 76.2%, per-code 08A 311/952 = 32.7%,
10F 564/1,801 = 31.3%, 04L 152/523 = 29.1%, 20-06 25.4%, 06C
23.4%, 02B 22.8%, 02G 22.7%; re-inspection 67/997 = 6.7%
(30 d), 276/997 = 27.7% (60 d), median 85 d (IQR 45–182, 738
pairs, 259 censored, 353/738 = 47.8% at 91+ d), A-initial
45/673 = 6.7% within 365 d, median 458 d; closures 218/5,463
= 4.0% (110/24/84), Other 135/912 = 14.8%, exact action rows
7,207/752/901; borough rows/CAMIS/per-CAMIS/critical shares
(Manhattan 64,155/10,361/6.19/53.1% … Staten Island
4,941/951/5.20/59.7%), sample A-share range 84.1% Queens
(550/654) to 90.3% Staten Island (84/93); cuisine exact
(American 24,833/4,375/5.68, Chinese 17,404/2,203/7.90,
Coffee/Tea 13,172/2,153/6.12, Pizza 9,982/1,563/6.39, Latin
American 9,737/1,084/8.98, Caribbean 6,478/704/9.20); ZIP top
11354 4,196/472/8.89, 10003, 10013; DQ sentinel 4,164,
duplicates 34 groups/34 extra, field conflicts 0/5,463,
grade↔band mismatches 11/2,905, code-null 2,174 vs Not
Applicable 3,223. `data_source.json`: synthetic false, 18
queries, record_date_max 2026-12-23, sentinel 4,164.

## Escalation adjudication: 1.785 pp validation breach

### Distribution of all 51 validation diffs (`sample_validation.csv`)

Only **2 of 51** diffs exceed 1.0 pp (Queens 1.785, Caribbean
1.081); 8 exceed 0.5 pp, 13 exceed 0.25 pp. By dimension:
borough (6 groups) max 1.785, median 0.523; cuisine top-10 max
1.081, median 0.459; inspection_type (32 groups) max 0.448,
median 0.014; critical_flag (3) max 0.077. The pattern is
exactly what cluster sampling predicts: **borough and cuisine
are constant within a CAMIS cluster** (verified: 0 sampled CAMIS
span >1 borough or >1 cuisine), so their shares inherit full
cluster-level variance; inspection type and critical flag vary
*within* establishments, so their diffs are an order of
magnitude smaller. Signs are mixed (Queens/Chinese/Coffee-Tea
low; Manhattan/Brooklyn/Caribbean/Italian/Pizza high) — no
one-directional bias signature. Queens' shortfall is a
*count* shortfall, not intensity: sampled Queens establishments
559/2,637 = 21.20% vs exact 5,943/26,272 = 22.62% CAMIS share,
while Queens rows per CAMIS match (sample 7.76 vs exact 7.71).

### Cluster-robust uncertainty (tester computation)

Ratio-estimator delta-method SEs treating CAMIS as clusters
(n=2,637 clusters, mean 6.71 rows/cluster, max 63), plus
CAMIS-level bootstrap (resample 2,637 CAMIS with replacement,
B=20,000, seed 47). Naive row-level binomial SEs are shown to
expose why a 1 pp gate *looked* reasonable but is not: design
effects are 12–20×.

| Group | Sample | Exact | Diff | Cluster SE (delta) | Bootstrap SE | 95% interval (bootstrap pct) | Exact inside? | z (delta, FPC-adj) | Naive row SE |
|---|---|---|---|---|---|---|---|---|---|
| Queens | 24.52% | 26.30% | −1.785 pp | 1.175 pp | 1.173 pp | [22.22, 26.83] | **yes** | 1.60 | 0.324 pp |
| Caribbean | 4.80% | 3.72% | +1.081 pp | 0.719 pp | 0.715 pp | [3.47, 6.28] | **yes** | 1.59 | 0.161 pp |
| Italian | 3.97% | 3.13% | +0.839 pp | 0.512 pp | 0.514 pp | [3.01, 5.02] | yes | 1.73 | 0.147 pp |
| Manhattan | 37.63% | 36.84% | +0.790 pp | 1.245 pp | 1.248 pp | [35.19, 40.09] | yes | 0.67 | 0.364 pp |
| Chinese | 9.24% | 9.99% | −0.755 pp | 0.783 pp | 0.785 pp | [7.75, 10.82] | yes | 1.02 | 0.218 pp |

(FPC = finite-population correction √(1−0.10); unadjusted z
for Queens is 1.52. Delta and bootstrap agree to ~0.01 pp.)

Joint max-statistic check (centered bootstrap — distribution
of max |diff| under resampling, vs observed): borough max
median 1.43 pp, **P(max > 1.0 pp) = 0.76**, P(max ≥ observed
1.785) = 0.31; cuisine-top10 max median 1.18 pp, P(max > 1.0)
= 0.70, P(max ≥ observed 1.081) = 0.61. Queens alone:
P(|diff| > 1.0 pp) ≈ 0.37–0.40 at this design. **In other
words, a correctly executed 10% CAMIS-cluster sample breaches
a 1.0 pp max-diff gate roughly three times out of four; the
observed 1.785 pp is an unremarkable draw (≈69th percentile of
the borough max distribution), not an anomaly.**

### Verdict and rationale

**(a) Ship with published bias/uncertainty caveat + gate
amendment.** Justification: (i) exact values lie inside every
cluster-robust 95% interval, z ≤ 1.73 for all five largest
diffs; (ii) the diff pattern matches the cluster-constant vs
within-cluster prediction; (iii) pooled sample findings
(grades, repeats, re-inspection, closures) are validated by
the within-cluster dimensions where diffs are ≤0.45 pp, so
they are not materially threatened — only borough/cuisine
*stratified* sample reads carry composition uncertainty of the
size quantified above, and those are already flagged at every
surface; (iv) exact Layer A findings are untouched either way.

Conditions for the optimizer (docs only, no data/code change):
publish the quantification — e.g. "Queens sample share 24.5%
(cluster-robust SE ≈1.2 pp; exact 26.3% inside the 95%
interval); Caribbean SE ≈0.7 pp" — in methods (and a short
form in README/insights), replacing the bare "bias" wording
with bias-plus-uncertainty; keep the 1.785 pp figure prominent.

Gate-amendment rationale for the orchestrator: a fixed pp
threshold on the *maximum* over cluster-constant dimensions
ignores design effect and multiplicity. A calibrated gate for
future cluster-sample days: report cluster-robust SEs and
require max standardized diff |diff|/SE ≲ 2 (here 1.73) or set
the pp threshold from the design (≈2.5–3 pp at 10% CAMIS
clusters for borough-scale shares).

On the alternatives: choosing a different modulo digit because
it passes validation is cherry-picking — it selects on the
validation statistic itself, invalidates the validation, and
breaks pre-registration; rejected outright. Increasing the
fraction is legitimate (a superset, e.g. `camis % 10 IN (0,1)`
= 20% keeps every current row) and sizes would still fit
(~2× sample gzip ≈ 373 KB <1 MB, data ≈ 0.63 MB), but it buys
less than intuition suggests: Queens SE falls only to ≈0.74 pp
at 20% (P(|Queens diff| > 1 pp) ≈ 0.18, borough-max breach
still likely), ≈0.57 pp at 30%, ≈0.37 pp at 50% — literal
1.0 pp max compliance is not reliably purchasable short of
~50%, and any fraction change forces a live re-fetch (new
provenance, every sample number changes, full re-test). Not
warranted for a statistically ordinary draw.

Residual caveat, stated honestly: the modulo sample is
deterministic; bootstrap/delta calculations treat CAMIS as
exchangeable w.r.t. the modulo digit. They show the diffs are
*consistent with* cluster sampling variation; they cannot
prove zero modulo-correlated bias (e.g. CAMIS assignment order
correlating with borough). The mixed signs, matching
rows-per-CAMIS, and tiny within-cluster diffs are evidence
against a systematic mechanism, and the published caveat
covers the residual risk.

## Defects

- **D1 (major, process/gate — adjudicated above, not a code
  defect):** sample-validation max diff 1.785 pp breaches plan
  §4/§8 1.0 pp gate (`data/processed/sample_validation.csv`
  Queens row; plan.md §4/§8). Ship conditional on orchestrator
  gate amendment + optimizer uncertainty quantification.
- **D2 (minor, docs):** stale file size — README.md:53 and
  data/README.md:93 state `inspections_sample.csv.gz` =
  83,205 bytes; actual file is **83,887 bytes** (hash-verified
  stable across offline rebuild; `data/` total 441,286 B is
  correct). Fix the two figures.
- **D3 (minor, cosmetic):** `outputs/charts/03_critical_violations.png`
  top-10 y-axis labels are truncated mid-word ("…made of
  unacce", "…not protected from pote"). Codes + counts/shares
  are legible and full descriptions are in
  `violation_summary.csv`; shorten labels or wrap if the
  optimizer touches charts — not a blocker.

No other defects found. Coder claims (38 passed, 76.88%,
black/ruff/mypy clean 11 files, offline byte-identity,
notebook 32 cells/0 errors, sizes, privacy, smoke) all
verified true; the only inaccurate coder figure is the
83,205 B in D2.
