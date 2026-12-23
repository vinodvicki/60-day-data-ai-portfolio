# Checkpoint — Stage 2 Planner (Day 46, 2026-12-23)

## What was produced
- `plan.md` in this folder: problem/audience, Q1–Q6 (agency-level
  findings focus), frozen Nov-2026 cohort + two-layer design copied
  from the brief, 12-request pipeline spec with assertions and
  `--offline` byte-identical rebuild, exact metric formulas (§4),
  exact file tree mirroring Day 45 (§5), 5 chart specs + Streamlit
  dashboard spec (§6), test list with coverage floor 30 (§7), §8
  success checklist, brief differences/defects (§9), verbatim caveat
  wording (§10). Plus this checkpoint. No code, no data, no fetch.

## Verified numbers / inputs reused
- Brief inputs verbatim, no re-search: cohort 332,631 (probe
  2026-12-23), sample rule `unique_key::number % 20 = 0` → 16,621
  (5.00%), Closed 88.8%, backlog 37,295, 14 agencies, 180 raw
  complaint types, 243 ZIPs, NYPD+HPD ≈71%, DQ counts (418 / 1 /
  4,241), due_date 0.29%.
- Day 45 precedent inspected (`day-45-login-activity-anomaly-detector`):
  tree shape, `pyproject.toml` (ruff/black 88, mypy strict-by-default),
  `.gitignore` (no `data/` pattern), `data/data_source.json`,
  `docs/methods_and_caveats.md`, 5 charts, checkpoint naming
  stage1–stage5, README shape. Pins reused verbatim (pandas 3.1.1 …
  scipy 1.18.1; dev ruff 0.17.4 / black 26.10.1 / mypy 2.4.1).
- Weekdays checked: 2026-11-01 Sun, 2026-11-30 Mon, 2026-12-30 Wed
  (30-day full observation). Day 45 `.venv` exists, Python 3.12.3.

## Key decisions
- File tree: 9 raw files (8 aggregate CSVs + sample csv.gz), 15
  processed CSVs, `src/` = data_pipeline + metrics + make_charts +
  app (no features/model — no ML), 5 tests files, 5 charts, docs/,
  notebook, screenshot, checkpoints. Only pre-authorised deviation:
  half-month sample split if gzip >1 MB.
- Venv: per-day `.venv` created by coder (hardlink-copy Day 45 venv
  or fresh venv + pins), versions verified at handoff; tester uses
  the coder's venv, provisions nothing, "blocked: no venv" if absent.
- Metrics frozen: valid-closed rule `created ≤ closed ≤ fetch`;
  closure-within-1/3/7/14 d on full sampled group, 30 d subset-only
  labelled; backlog = not-Closed set, age buckets ≤30/31–45/>45 d;
  complaint normalisation upper/trim + most-frequent-raw display
  label + published mapping; n<30 sample suppression, grid <5
  suppression, 0.01° grid cells; sample-vs-exact validation with
  max-abs-difference published and >1.0 pp escalation gate.
- No population denominator (counts≠rates caveat instead); no SLA
  claims ("descriptive benchmarks, not NYC SLA targets" verbatim).
- Coverage gate `--cov-fail-under=30`; smoke on fresh port 8502+,
  HTTP 200 + `/_stcore/health`, real screenshot <1 MB.

## Researcher check — defects flagged (plan §9, no send-back)
1. Daily aggregation (`date_trunc_ymd`) and conditional-count DQ
   query were not probed — plan freezes the SoQL forms plus explicit
   fallbacks/blocker path; first live run is the verification.
2. ZIP group-by will return a null-ZIP row beyond the 243 distinct
   ZIPs — handled as `Unknown`, assertion on sum not row count.
3. Agency lookup may return >14 rows (name variants) — query carries
   counts, deterministic pick + disclosure.
4. `due_date` in brief's sample field list but unused/sparse —
   dropped from fetch (exact count kept in DQ).
5. ~100 m grid too sparse for a sample map — aggregate to 0.01°
   cells; backlog-age buckets anchored to fetch lag.
6. 30-day closure share not fully observed until 2026-12-30 —
   subset-only, labelled. Sample gzip size estimate unverified —
   coder reports actuals, split contingency pre-authorised.
7. Brief's "cap/flag absurd durations" had no rule — validity window
   fixed in plan §4. Otherwise brief passed: source, cohort,
   two-layer design, privacy allowlist, censoring treatment sound.

## Known gaps
- Actual sample gzip size, normalised complaint-type count, agency
  name variants, and the two unprobed SoQL forms resolve only at
  coder fetch; plan specifies handling for each outcome.
- Headline findings cannot be drafted until fetch (status drifts
  daily); README/insights numbers come from committed CSVs only.

## Next role's first step
Coder: create `.venv` (hardlink Day 45 or fresh + pins, verify
versions), then `src/data_pipeline.py` + `src/metrics.py` per plan
§§2–4, run the 12-request live fetch with all assertions, and report
cohort/sample counts, validation max difference and actual file
sizes in the stage-3 checkpoint before charts/app.
