# Checkpoint — Stage 2 Planner (Day 27)

- **Stage:** 2 — Planner
- **Day / project:** Day 27 — Education Inequality Dashboard (`day-27-education-inequality-dashboard`)
- **Date:** 2026-12-04 (America/Los_Angeles)

## Files changed

- `plan.md` — filled in from the scaffold placeholder (frozen geography, minimum-n check, frozen processed-file list, methodology, file tree, §8 checklist, §11 gates incl. Day 26 CI lessons, §12 brief-vs-plan differences).
- `checkpoint-stage2-planner.md` — this file.

## Gate result: PASS

Plan is frozen and is the source of truth. No brief re-verification was done; the researcher's probe numbers are reused verbatim.

## Frozen decisions

- **Geography: 6 states × 2015–2019.** California (06), Texas (48), New York (36), Florida (12), Massachusetts (25), Wyoming (56). Mix of sizes (CA verified 2,153 finance LEAs; WY verified 48 SAIPE districts), regions (West, South, Northeast, Mountain West), poverty (TX/FL higher, MA/WY lower), governance (FL county-wide vs MA town-based). Expected panel ≈ 11,000 district-years.
- **Minimum-n rules (§0), checked against the researcher's counts** (CA finance 2020: 2,153; WY enrolment 2022: 58, SAIPE 2022: 48, grad-rates 2019: 393 rows): D1 enrolment ≥ 100 + sentinel/suppression handling; D2 state-year ≥ 30 complete district-years; D3 gap cohort ≥ 30 both slices; D4 poverty-band pooling at n < 30; D5 test-year fairness band n ≥ 30. All SAFE; the only thin margin is WY's post-filter count, whose failure mode is a quintile-chart-only exclusion with n stated. No threshold touches OLS/classifier inputs.
- **Frozen processed files (§4):** 6 per-state panel CSVs (20 columns, exact order frozen) + `equity_gaps.csv`, `summaries.csv`, `inference.csv`, `ols_results.csv`, `classifier_metrics.csv`, `fairness.csv` + `district_panel.sqlite` (one table, 19 columns, integer-scaled: dollars as INTEGER, rates as INTEGER hundredths of a percent) + `data/data_source.json`. No raw full responses are committed; `data/raw/` holds no committed files on the live path. Synthetic fallback is `data/raw/panel_synthetic.csv` (git-ignored, seed 42).
- **Methodology frozen (§3.1/§3.2):** funding per pupil on finance enrolment (grade-99 enrolment as fallback only); cohort-weighted graduation rates; econ gap (all − econ=1, both cohorts ≥ 30); race gap as max–min across published race slices (no unverified code mapping); quintiles within state-year; poverty bands Low <10 / Medium 10–20 / High >20; OLS cohort-weighted with HC1 robust SEs + state/year fixed effects (statsmodels, new this day); classification LR + depth-≤3 tree, variants full vs funding_only, split by year (train 2015–2018, test 2019), fairness across poverty bands on the test year only.
- **Day 26 CI lessons applied as §11 test rules:** sqlite by content (never md5); model-derived CSVs tolerance-based (micro-unit rule); version-stamp regression test must stamp a version DIFFERENT from the committed file's own; stable sorts with explicit tie-breakers.
- **Brief-vs-plan differences (§12, 13 items):** geography named; free-lunch roll-up dropped; race gap as max–min; D2/D4/D5 rules added and checked; enrolment role fixed; variants/split fixed; OLS spec fixed; processed files frozen with no raw committed; integer-scaled SQLite; UCI supplement and Scorecard/IPEDS layer excluded; statsmodels added; synthetic gap/instruction fields added.

## Known gaps / defects

- None blocking. Two advisories for later roles: (a) per-state counts for TX, NY, FL, MA were not probed by the researcher — the coder verifies them at fetch and records them, and checks WY 2015 first (rule D2 thin margin, §0); (b) the ≈ 11,000 district-year panel size is an estimate from the verified CA/WY counts — the pipeline asserts every committed file stays under 1 MB and records actual counts.
- Day 26 untouched. Day 25 coverage mismatch not bundled in (per instructions).

## Next role's first step (Coder)

Read `research_brief.md` + this `plan.md`, set up the venv with the §5 dependency set (pandas, numpy, matplotlib, scikit-learn, scipy, **statsmodels**, streamlit, requests, pytest, pytest-cov, jupyter, nbformat), then fetch **Wyoming 2015 first** and record its complete-district count against rule D2 (§0) before fetching the remaining states — and build only what the plan lists.
