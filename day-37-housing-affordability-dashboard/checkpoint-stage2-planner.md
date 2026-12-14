# Day 37 — Checkpoint Stage 2: Planner

**Date:** 2026-12-14. **Role:** planner only. No code built, nothing
pushed to GitHub, no endpoint re-searched or re-probed.

## 1. What was produced

- `day-37-housing-affordability-dashboard/plan.md` — source of truth:
  problem/audience/questions, fixed definitions, data plan, exact
  54-file tree, per-file responsibilities, processed-CSV schemas,
  5 charts + dashboard tabs, quality gates, §8 success checklist
  (11 numbered items) + §8.1 caveats, headline-findings placeholders
  (bracketed fill tokens, no invented numbers).
- `day-37-housing-affordability-dashboard/checkpoint-stage2-planner.md`
  (this file).
- Read first: portfolio `AGENTS.md`, Day 37 `research_brief.md` +
  `checkpoint-stage1-researcher.md`, Day 36 `plan.md` structure / file
  tree / `.gitignore` / `requirements.txt` / `pyproject.toml` /
  `.pre-commit-config.yaml`, root `README.md` planned + phase rows,
  `agents/orchestrator.py` `validate()` data-size logic.

## 2. Decisions fixed (brief §9, plan §11)

1. **ZHVI annual aggregation: annual mean** of 12 monthly values
   (matches ACS past-12-months income); December only as sensitivity
   column `zhvi_dec_usd`, never headlined. Partial 2026 excluded from
   the 255-row annual panel.
2. **Metro set: top 25 by ZHVI `SizeRank`** present in both metro
   files + U.S. aggregate unranked; join on `RegionID` only, unmatched
   count in `join_audit.csv`, no fuzzy matching.
3. **FHFA: purchase-only primary + all-transactions sensitivity**,
   state quarterly, slim from 2000Q1; `index_sa` if provided for state
   rows else `index_nsa`, basis recorded, never mixed within a series;
   annual-mean growth windows 2021→2025 and 2015→2025 vs ZHVI.
4. **CPS H-8: excluded entirely** (no context chart either) — different
   survey/splice risk, large state SEs, would add `openpyxl`.
5. **Map: matplotlib tile-grid only** (51 tiles, original coordinates
   in `src/tile_map.py`, shared by chart 01 and app); **no plotly
   choropleth** (topojson network risk in the gating screenshot);
   plotly only for scatter/line interactivity.
6. **FRED: omitted entirely, no retry** — `fredgraph` timed out
   15/20/50 s in probe, nothing verified, design must not depend on it;
   mortgage-rate context would invite forbidden scope creep.

Further fixed choices: sector label **Housing**, **Phase 3 — Domain
analytics + risk (Days 31–45)** per root README phase table (brief's
"Real Estate phase" is not the published label; planned row is
"37–60 … Planned"); SQL Q1–Q6 included (Day 36 pattern, pandas parity)
with **Power BI omitted** (ratios of medians are non-additive; fact/DAX
pack would duplicate CSVs or invite slicer-wrong ratios); Day 36 pins
reused verbatim, no new dependency; coverage gate `--cov-fail-under=30`
with ONE final figure quoted everywhere.

**Validate design (no exemption):** `orchestrator.py validate()` walks
`data/` via `rglob` **without honouring `.gitignore`** and
`data_size_exempt` is hard-coded for Days 4/6/28/31/32 only. So the 13
large downloads (ZHVI metro 4,474,324 B, ZORI metro 1,091,287 B, FHFA
master 17,265,646 B, 10 ACS `.dat`) are git-ignored by exact path
**and must be deleted from disk before validate/staging**; committed
`data/` (ZHVI state 303,775 B + 3 slim extracts + 7 processed CSVs)
designed at every file < 1 MB, total ≈ 1.5–2 MB < 5 MB. Offline mode
rebuilds processed CSVs byte-identical from committed extracts and
does not touch `data/data_source.json`.

## 3. Known gaps / defects

- None in the plan itself. Inherited from brief: no FRED context
  (by decision), ACS state panel starts 2021 (5 annual points),
  Zillow anchors will drift with monthly revision (coder reports,
  never forces), metro `RegionID` join to be verified by coder with
  unmatched count reported.
- Headline findings are placeholders by design; coder/tester fill
  them from committed CSVs. Bracketed tokens must not reach
  README/insights (validate rejects placeholder text there).

## 4. Next role's first step

Coder: build exactly the 54-file tree in plan §5 — venv with Day 36
pins, live fetch with anchor asserts (plan §4), slim extracts,
processed CSVs, 5 charts, dashboard, tests — then delete the 13
download files and run the §7 gates (black/ruff, `mypy src tests` from
the day folder, pytest + coverage, offline byte-identical check)
before handoff to the tester. No extra web searches.
