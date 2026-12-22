# Checkpoint — Stage 2 Planner (Day 45, 2026-12-22)

## What was produced
- `plan.md`: problem/Q1–Q5, frozen synthetic-only data (seed 42,
  TEST-NET regions/egress slices, invented distance coordinates,
  burn-in/train/val/test calendar), exact generator parameters
  (archetype/region/device counts, hour/rate/typo parameters,
  hard-negative rates, per-type λ and ranges), exact 49 numeric +
  2 categorical causal features with deny-list and decision-point
  paragraph, pre-registered outcome-free rule set R1–R7, model
  hyperparameters/small grids, val-A Platt calibration + val-B
  FPR≤1% threshold route with 0.1/0.5/1/2% sweep, reason codes,
  sensitivities S1–S3, exact Day-44-mirroring file tree, 5 chart
  specs, README outline, dashboard spec, success checklist.
  Stage only; no GitHub push.

## Verified numbers
- Brief inputs reused verbatim (RFC 5737 blocks, Day 44 pins,
  prevalence maths); no new searches. Calendar weekdays checked:
  2025-09-01 Mon … 2026-01-18 Sun, splits align Mon–Sun.
- Generator arithmetic checked: weighted normal rate ≈1.44/
  user/day (≈81k total); anomaly λ sums to ≈14.9 events/day vs
  ≈578 normal/day in scored splits ≈2.5% prevalence
  (≈1,046/418/418 train/val/test anomaly events).

## Researcher check — defects found, fixed in plan (plan §11)
- Minor, no send-back: brief left TEST-NET-3 (256 addresses)
  unassigned — anomaly use would leak perfectly; plan assigns it
  as per-region egress slices. Brief rule/reason examples
  conditioned on current `auth_result`; plan makes both
  outcome-free. Calibration route, IsolationForest tie-break and
  winner-vs-rules status were open; plan freezes them. S4
  ablation dropped for scope; legit-travel hard-negative share
  raised to ≈0.85% to match T2 prevalence. Otherwise brief
  passed: synthetic-only rationale, hard negatives, causal
  discipline, circularity mitigations all sound.

## Known gaps / decisions for coder
- Pre-modelling gates (plan §2.1) and trivial-separability guard
  (validation PR-AUC ≥0.98 → stop before test, report) are hard
  stops, not tuning invitations. Generator lives in
  `src/data_pipeline.py` to mirror the Day 44 tree exactly.
- Coverage gate `--cov-fail-under=75`; single final coverage
  figure everywhere. Gzip mtime=0; byte-identical offline rebuild
  and seed-42 regeneration under any `PYTHONHASHSEED`.

## Next role's first step
Coder: config + venv with pinned deps, generator + causal
features + models per plan §§3–6, processed CSVs, 5 charts,
notebook, app, tests, draft README/insights/data docs; report
generator gate numbers before model selection.
