# Checkpoint — Stage 2 (Planner) — Day 33 Weather Impact On Business Sales

**Stage:** 2 of 6 — Planner
**Date:** 2026-12-10 (Thu, ~06:10 PST)
**Status:** PLANNER COMPLETE — gate passed (plan written, no blockers).

## Files changed

- `plan.md` — OVERWRITTEN (scaffold placeholder replaced with the full build
  plan, ~68 KB, modelled on the Day 32 plan: §§1–11).
- `checkpoint-stage2-planner.md` — this file (new).

No other file was edited. `research_brief.md` was read, not modified.

## Gate result

- Plan covers all required items: problem/audience/questions (§1–2),
  exact file tree (§4), per-file responsibilities + function signatures
  (§5), metric definitions with plan-fixed decisions (§2.2–2.4), 5-chart
  list (§6), quality gates (§7), success checklist (§8, 19 items),
  risks (§9), build order (§10), plan-vs-brief differences (§11, 16 items).
- Roadmap entry quoted verbatim in the plan header; descriptive /
  associational scope only, no causal claims, no ML model; seasonal-naive
  baseline allowed only as a labelled benchmark.
- Sector label for the root README row: **"Climate & Environment"**.

## Key decisions for the coder (also in plan §11)

1. **Raw-data decision (§3.5):** the five nClimDiv state files (~1.25 MB
   each) are NOT committed — git-ignored local build cache. Committed
   instead: the extracted national + California weather subset
   (`data/processed/weather_monthly.csv`, < 100 KB) and the four small
   FRED CSVs under `data/raw/` (each < 10 KB). Total committed data
   < 1 MB. **No named Day-33 exemption in `agents/orchestrator.py` is
   needed** — the design avoids it.
2. **No-pooling rule (§2.4):** national and California pairs are never
   combined into one number; dedicated test in `test_pipeline.py`.
3. **Pandemic handling (§2.3–2.4):** 2020-01 – 2021-12 flagged; every
   headline figure reported full + ex-pandemic; decision chart uses
   ex-pandemic numbers.
4. **Signal bar (§2.3):** |r| ≥ 0.3 AND 95% CI excludes 0, ex-pandemic
   window; printed on the decision chart; null result is a valid finding.
5. **Primary measures (§2.3):** national = RSXFS MoM % vs tmax/pcpn
   anomaly (1991–2020 normals); California = MSRSCATOTAL YoY % vs YoY
   change in weather (anomaly as robustness). Subsectors: MSRSCA445 +
   MSRSCA448.
6. **No map, no SQL module** (§11.10–11.11): two geographies only; GIS
   skill satisfied by area-matched nClimDiv codes 110/004.

## Gaps / open items for the coder

- **Normals filename:** the brief saw `climdiv-norm-tmaxst` /
  `climdiv-norm-pcpnst` in the directory listing but the exact filename
  must be verified from the listing at build time; fallback (analysis-
  window calendar-month mean) is specified in plan §2.3 if a normals
  file is missing.
- **procdate vintage:** `20261207` is a snapshot from the 2026-12-10
  probe, not a constant — the coder must read `procdate.txt` at build
  time and build filenames from it (plan §3.2).
- **No other gaps.** All endpoints, sizes, row counts and metric
  definitions are copied verbatim from the verified brief; no re-search
  is needed or allowed.

## Next role's first step (Coder, stage 3)

Create the venv with the pinned deps (plan §5.15), then build
`src/data_pipeline.py`: read `procdate.txt`, download the nClimDiv state
files via the NEW base URL (old base 301-redirects), parse with the
STATE layout (element chars 5–6, year chars 7–10 — NOT the Day 32 county
layout), fetch the four FRED series, and verify the committed-data
budget (§3.6) before moving to charts.
