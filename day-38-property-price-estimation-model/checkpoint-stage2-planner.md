# Day 38 — Checkpoint Stage 2: Planner

**Date:** 2026-12-15. **Role:** planner only. No code built, nothing
pushed to GitHub, no endpoint re-searched or re-probed.

## 1. What was produced

- `day-38-property-price-estimation-model/plan.md` — source of truth:
  problem/audience/questions with caveat-first historical framing,
  frozen modelling protocol (§4), exact 56-file tree with per-file
  responsibilities and processed-CSV schemas (§5), 5 charts + notebook
  outline + dashboard/what-if spec (§6), quality gates (§7), §8 success
  checklist (11 items) + §8.1 caveats, staging groups (§9), risks (§10),
  six planner decisions (§11), headline-findings placeholders (bracketed
  fill tokens, no invented numbers).
- `day-38-property-price-estimation-model/checkpoint-stage2-planner.md`
  (this file).
- Read first: portfolio `AGENTS.md`, Day 38 `research_brief.md` +
  `checkpoint-stage1-researcher.md`, Day 37 `plan.md` /
  `checkpoint-stage2-planner.md` / `pyproject.toml` / `requirements.txt`
  / file tree / `.gitignore` / `publisher_handoff.md`, Day 35
  `requirements.txt` / `pyproject.toml` / plan structure,
  `agents/orchestrator.py` `validate()` (all 11 checks),
  `~/workspace/day-37-push/browser-upload-list.txt` (staging groups),
  CI coverage floor in `.github/workflows/ci.yml`.

## 2. Decisions fixed (brief §11, plan §11)

1. **Raw file: commit a slimmed extract, not verbatim, not git-ignored.**
   `data/raw/ames_housing_slim.txt` = all 2,930 rows in source order,
   tab-delimited, every column except `Order` and `PID`, values
   otherwise verbatim (≈914 KB estimated, asserted < 1,000,000 B;
   committed `data/` ≈ 1.4 MB < 5 MB; `.gitignore` excludes only the
   exact-path transient `data/raw/ames_housing_source.txt`, which the
   pipeline deletes after slimming — never `data/` generally).
   Rationale: portfolio rule commits small raw data as provenance and
   offline refit of the what-if model needs the feature data in-tree,
   but verbatim commit would commit the `PID` parcel identifier the
   brief requires dropping from committed outputs. Source URL/bytes/
   SHA-256 (`6cfe6cb5…cfcc`, 960,807 B) and slim bytes/SHA-256 are both
   recorded in `data/data_source.json`; live mode re-verifies the
   source hash before slimming, so provenance survives the
   transformation. Licence mitigation is the exact §3 wording
   (freely-available-with-attribution, no CC/public-domain claim, no
   endorsement, no sublicensing); `DataDocumentation.txt` is linked and
   hash-recorded but not committed.
2. **Headline population: all sale conditions minus the 5 documented
   `Gr Liv Area > 4000` outliers (n = 2,925).** Normal-only is a
   sensitivity + subgroup diagnostic, not the headline.
3. **Encoding: one-hot every categorical** (nominal and ordinal; no
   ordinal scores, no target encoding), one identical feature matrix
   for all models; **part-whole columns kept** (Ridge regularisation,
   coefficients not interpreted); **age rule:** fixed 2010 reference —
   `house_age_2010`/`years_since_remod_2010` replace `Year Built`/
   `Year Remod/Add`, plus `total_bathrooms` and `total_sf` derived
   (76 model features from 74 raw). Structural NA → `"None"` category;
   `Lot Frontage` etc. median-imputed training-fold-only.
4. **Models: median + $/sq-ft baselines; Ridge(alpha=10) /
   RandomForest(300, leaf=2, sqrt) / HistGradientBoosting(lr=0.05,
   500 iters) on log1p target; raw-target HGB as non-selectable
   comparator. No hyperparameter tuning, no separate holdout** —
   5-fold shuffled seed-42 OOF is the sole headline evaluation, winner
   = lowest OOF MAE (tie-breaks fixed); **no smearing correction**,
   back-transform bias shown in the band table.
5. **Sensitivities FIXED:** temporal split (train ≤2009, test 2010
   n = 341), neighbourhood `GroupKFold`, Normal-only (subgroup +
   refit), include-outliers refit. `Misc Val` in/out **out**; quantile
   bands **out** (fixed bands headline; predicted-price bands serve
   the calculator).
6. **Calculator/charts/tree FIXED:** 10 bounded inputs clamped to
   observed primary-sample ranges, median/mode defaults, fixed-features
   disclosure, predicted-band OOF error + empirical actual/predicted
   ratio interval (not a confidence interval), historical labelling;
   5 charts (distribution+bands, actual-vs-predicted OOF, error by
   band, residuals vs actual, permutation importance); notebook =
   roadmap deliverable with error diagnostics as headline section;
   SQL Q1–Q6 included with pandas parity, Power BI omitted
   (non-additive band metrics); coverage gate `--cov-fail-under=30`
   (CI floor; Day 37 measured 82.57%, materially below ~70% must be
   explained), ONE final coverage figure quoted everywhere.

Further fixed choices: sector **Housing**, **Phase 3 — Domain analytics
+ risk (Days 31–45)**; leakage deny-list (`Order`, `PID`, `SalePrice`,
`Sale Type`, `Sale Condition`, `Mo Sold`, `Yr Sold`, `Misc Val`)
asserted in code/tests; preprocessing fit on training folds only inside
sklearn pipelines; permutation importance split-based (80/20 stratified
by band, original columns through the full pipeline, MAE-increase $,
not causal); app refits the winner deterministically from the slim
extract (no pickle committed); Day 37 pins + `scikit-learn==1.9.1` +
`scipy==1.18.1`, no new dependency.

**Validate design (no exemption):** `validate()` walks `data/` via
`rglob` without honouring `.gitignore`, exemptions hard-coded for
Days 4/6/28/31/32 only. Committed `data/` (slim extract < 1 MB + 10
processed CSVs + provenance) is designed at ≈1.4 MB total, every file
< 1 MB; the git-ignored source download must be deleted from disk
before validate (it would also reintroduce `PID`). Other 10 checks
designed in (README/insights placeholder-free, `data/README.md`,
5 charts, 8 test files, `==` pins, no broad `data/` ignore, no secrets,
screenshot, pytest in day venv). Offline mode rebuilds processed CSVs
byte-identical from the slim extract and does not touch
`data/data_source.json`. Staging: 58 files in 13 groups (56 day + 2
root), binaries first, Day 37 pattern (plan §9).

## 3. Known gaps / defects

- None in the plan itself. Inherited from brief: licence is
  "freely available with attribution", not an explicit open licence —
  the day's residual risk, mitigated per decision 1; zero-ambiguity
  alternative (UCI CC BY 4.0) would be a scope change, not a swap.
- Slim-extract size (≈914 KB) is an estimate from the verified source
  size minus the two identifier columns; coder asserts < 1,000,000 B
  on first live run and reports the measured value.
- No model has been trained yet, so no error figures exist; headline
  findings are placeholders by design, filled by coder/tester from
  committed CSVs. Bracketed tokens must not reach README/insights
  (validate rejects placeholder text there).
- Local root README may lag the Day 37 push (planned range still
  37–60 locally); publisher must build root docs from the verified
  remote head and set the planned range to 39–60.

## 4. Next role's first step

Coder: build exactly the 56-file tree in plan §5 — venv with the §7
pins, live fetch with anchor/hash asserts and slim-extract write +
source deletion (plan §3), frozen modelling protocol (§4: leakage
deny-list, one-hot, 5-fold OOF, baselines + 3 log models + raw-HGB
comparator, band diagnostics, sensitivities), 10 processed CSVs,
5 charts, notebook, dashboard with bounded what-if, SQL Q1–Q6, tests —
then run the §7 gates (black/ruff, `mypy src tests` from the day
folder, pytest + coverage, offline byte-identical check, source
download absent) before handoff to the tester. No extra web searches.
