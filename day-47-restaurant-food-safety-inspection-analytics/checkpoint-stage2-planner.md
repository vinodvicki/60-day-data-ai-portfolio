# Checkpoint — Stage 2 Planner (Day 47, 2026-12-24)

## What was produced
- `plan.md` in this folder: problem/audience, Q1–Q6, frozen
  Jan 2025–Nov 2026 window (23 complete months) + two-layer design
  copied from the brief, 18-request pipeline spec with assertions and
  `--offline` byte-identical rebuild, exact metric formulas with
  denominators (§4), exact file tree mirroring Day 46 (§5), 5 chart
  specs + Streamlit dashboard spec (§6), test list with coverage
  floor 30 (§7), §8 success checklist (roadmap deliverable:
  inspection trend dashboard + repeat-issue summary), brief
  differences/defects (§9), verbatim caveat wording (§10). Plus this
  checkpoint. No code, no data, no fetch, no root README/CHANGELOG
  edits, nothing pushed to GitHub.

## Verified numbers / inputs reused
- Brief inputs verbatim, no re-search: window 174,133 citation rows /
  26,272 CAMIS (probe 2026-12-24), sample rule
  `camis::number % 10 = 0` → 17,684 rows / 2,637 CAMIS (10.2% rows,
  10.0% establishments), critical share of applicable citations
  53.8%, grade row-grain null 49.8% / A 56,783 / B 10,086 / C 7,005 /
  N 8,582 / Z 4,648 / P 308, sentinel 1900-01-01 rows 4,164,
  `boro='0'` 72 window rows, 141 violation codes, 90 cuisines, score
  max 214.
- Day 46 precedent inspected
  (`day-46-city-complaint-intelligence-dashboard`): tree shape,
  `pyproject.toml` (ruff/black 88, mypy strict-by-default, run from
  inside day folder), `.gitignore` (no `data/` pattern),
  `.pre-commit-config.yaml`, `data/data_source.json`,
  `docs/methods_and_caveats.md`, 5 charts, checkpoint naming
  stage1–stage5, README shape, coverage gate 30 (Day 46 measured
  70.14%). Pins reused verbatim (pandas 3.1.1 … scipy 1.18.1; dev
  ruff 0.17.4 / black 26.10.1 / mypy 2.4.1); per-day `.venv` via
  hardlink-copy of Day 46 venv or fresh venv + pins.

## Key decisions
- File tree (70 files final): 14 raw files (13 Layer A aggregate
  CSVs A1–A12 incl. A8b lookup + sample csv.gz), 18 processed files
  (17 CSVs + `inspections_sample.csv.gz` inspection-grain sample),
  `src/` = data_pipeline + metrics + make_charts + app (no ML),
  tests = conftest + 5 files, exactly 5 charts, docs/, notebook,
  screenshot, checkpoints stage1–5, test_report, publisher_handoff.
  Only pre-authorised deviations: drop `grade_date` then `zipcode`
  from committed sample (and `zipcode`/`grade_date` from
  inspections file) if a gzip exceeds 1 MB; never shrink the sample.
- Caveat-first framing frozen: NO safety ranking / worst list /
  borough-cuisine league table; banner before any metric in README,
  dashboard, insights; verbatim caveats plan §10 (selection /
  outcome-dependent re-inspection, grade-pending censoring, rolling
  active-only coverage truncation, citation-vs-inspection grain,
  counts≠rates).
- Metrics frozen with exact denominators: inspection =
  (camis, inspection_date, inspection_type) with type-group mapping
  and within-group conflict counting + deterministic pick (never
  silent `first`); duplicates kept as published, repeat on distinct
  inspections; grade A/B/C shares denominator = graded inspections,
  Z/P/N/null beside, split initial vs re-inspection; score median/
  IQR/bands denominator = scored ≥0, no mean headline; critical
  share citation-exact (Critical/(Critical+Not Critical)) vs
  inspection-sample (≥1 Critical / inspections with ≥1 coded row),
  `grain` column, never conflated; repeats same CAMIS+code ≥2
  distinct inspections, scopes all-types + cycle-only, stratified
  by inspection count 2/3/4+, per-code rate denominator ≥30 sampled
  establishments; time-to-reinspection paired strictly-after and
  before next initial, within-30/60-day shares on full-follow-up
  subsets (initial ≤2026-11-01 / ≤2026-10-01), median/IQR on 60-day
  subset observed pairs, censored counted; A-initial next-cycle
  365-day subset ≤2025-11-30; borough/cuisine exact citations per
  distinct CAMIS + critical share, sample median scores split
  initial/re-inspection + A share + pending share, n<30 suppression,
  sorted by volume; closures as sample inspection-grain events;
  data-quality panel itemised; sample-vs-exact validation (borough,
  inspection_type, critical_flag, cuisine top-10 citation-row
  shares) with max abs difference published and >1.0 pp escalation
  gate.
- Charts: 01 monthly trend (exact), 02 grade/score by inspection
  type (sample), 03 critical violations (exact), 04 repeat
  violations (sample), 05 re-inspection + closures (sample) —
  denominators and layer labelled on-chart, share axes from 0.
- Determinism: `source_row` fetch-order index committed and used as
  final sort tie-break, stable sorts, 6-dp floats, gzip mtime=0,
  single-threaded pipeline; `--offline` byte-identical and never
  touches `data_source.json`. Size rules <1 MB/file, <5 MB/day;
  `.gitignore` excludes no part of `data/`.
- Quality gates: venv pinned, black+ruff, mypy from inside day
  folder, pytest `--cov=src --cov-fail-under=30`, orchestrator
  validate 11/11, notebook 0 errors (root from notebook location),
  Streamlit smoke fresh port 8502+ HTTP 200 + `/_stcore/health` +
  real screenshot, one metric hand-validated by tester.

## Researcher check — defects flagged (plan §9, no send-back)
1. No choropleth: brief allowed borough/ZIP choropleth-style
   aggregation but no boundary geometry was verified and lat/long is
   never fetched — plan freezes borough/cuisine/ZIP bars + tables.
2. Duplicate-row rule was required but unpicked — frozen: keep as
   published, distinct-inspection repeat logic, disclose counts.
3. Raw `action` text mapped in memory to `action_category`, only
   category committed in sample; `source_row` committed as derived
   column; inspection-grain `inspections_sample.csv.gz` added for
   dashboard aggregation (aggregates only, no CAMIS display).
4. Two provenance queries added (sentinel count, `max(record_date)`;
   18 total <20); `max(record_date)` and A4 `count(score)`/
   `count(grade)` not individually probed — first live run verifies,
   fallback is null/sample-labelled with error reported, no invented
   values or new query shapes.
5. No official violation-code taxonomy (dictionary unopened) — codes
   shown individually with lookup descriptions. Cuisine top-12 by
   exact rows; repeat scopes and borough/cuisine sample grade metric
   frozen where brief was silent. Sample gzip size estimate
   unverified — actuals + column-drop contingency frozen.
   Otherwise brief passed: source, window, two-layer design, grade
   semantics, privacy allowlist, caveats sound.

## Known gaps
- Actual sample/inspections gzip sizes, fetch-time drifted counts,
  field-conflict/duplicate counts, and the two unprobed SoQL forms
  resolve only at coder fetch; plan specifies handling for each.
- Headline findings cannot be drafted until fetch (daily updates +
  adjudication drift); README/insights numbers come from committed
  CSVs only.

## Next role's first step
Coder: create `.venv` (hardlink Day 46 or fresh + pins, verify
versions), then `src/data_pipeline.py` + `src/metrics.py` per plan
§§2–4, run the 18-request live fetch with all assertions, and report
window/sample counts, validation max difference and actual file
sizes in the stage-3 checkpoint before charts/app.
