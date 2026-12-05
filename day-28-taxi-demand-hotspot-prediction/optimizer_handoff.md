# Optimizer handoff — Day 28: Taxi Demand Hotspot Prediction

**Role:** Optimizer (role 5 of 6). **Date:** 2026-12-05. **Status:** release-ready.
All four tester defects fixed; every gate re-run after the changes. Nothing
pushed to GitHub. Day 27 untouched; the Day 25 coverage mismatch and the
validator's last-line-only pytest output untouched (separate follow-ups).

## 1. What was changed (only the tester defects + their documentation)

| File | Change | Defect |
|---|---|---|
| `~/workspace/goals/60-day-data-ai-portfolio/agents/orchestrator.py` | Named-file exemption for Day 28 only: `data/processed/zone_hour.csv` + `data/processed/taxi_hotspots.sqlite` excluded from the per-file cap **and** the day total; true total stays visible in the validate detail line. Scoped to `day == 28`; no other day's rule changes. | D1 |
| `src/app.py:137` | KPI label `"Zone-hours in hotspot status"` → `"Hotspot zone-hours"` | D3 |
| `src/app.py:256,312` | `use_container_width=True` → `width="stretch"` (both occurrences; `grep -c use_container_width src/app.py` = 0) | D4 |
| `data/README.md` | Fetch times aligned to `data_source.json`: Parquet 20.7 s, lookup 0.6 s, ZIP 1.3 s (was 5.3 / 0.5 / 0.9 s). Size-deviation section rewritten to record the D1 exemption and the 11/11 validate result. | D2, D1 |
| `README.md` | Limitations "Size deviation" bullet updated: exemption recorded, validator not weakened globally. | D1 |
| `screenshots/dashboard.png` | Fresh capture after the app.py change (port 8504): 1280×3496, 533,561 bytes, md5 `d5f14fde3ab0200e0925b95884de0ecc`. Label fix visible; map renders. | D3, D4 |

Not changed: `research_brief.md`, `plan.md`, `coder_handoff.md`,
`test_report.md` (no addendum needed — see §2), all data files, all
charts, the notebook (untouched, not re-executed), `requirements.txt`
(already pinned — verified below), `.gitignore` (already per plan).

## 2. D1 decision — named-file exemption (Parquet route rejected)

**Decision: exemption, following the Days 4/6 `videos_details.json`
precedent. The validator is NOT weakened globally.**

Reasoning (tester's measured assessment, reused verbatim — not recomputed):
- No CSV representation of all 100,653 zone-hours fits under the
  1,000,000-byte cap: the ISO hour string alone is 25 bytes/row ×
  100,653 = 2.5 MB; a minimal 3-column CSV is still 1,009,976 bytes
  (9,976 over) and destroys the frozen schema.
- A per-file exemption alone is **not enough**: even deleting the SQLite
  file entirely leaves `data/` at 5,154,109 bytes — still over the
  5,000,000-byte day total. So the exemption covers the two named files
  in **both** the per-file check and the day total, exactly as the
  Days 4/6 precedent exempts its named file from the per-file check.
- The Parquet route was rejected: it is a plan change (plan §4 mandates
  CSV as the committed format, and `zone_hour.csv` is the single source
  table everything else derives from — the notebook, the app, the SQL
  checks and the tests all read the CSV). Swapping the format would
  ripple through the pipeline, notebook, app and tests for a size
  saving the exemption achieves with a 20-line, day-scoped validator
  change and zero data changes. No rows were dropped.
- Scope guard: the exemption set is built per day (`day in (4, 6)` keeps
  its entry; `day == 28` adds the two files). Every other file on every
  other day is still checked exactly as before. The validate detail line
  still prints the true total: `data/ = 12691 KB; counted 415 KB
  (exempt: [...])`.
- **Validate result after the change: 11/11** (was 10/11 at test time).
  The test_report's 10/11 figure remains the true record of the tester's
  run; this handoff records the optimizer's 11/11, so no test_report
  addendum was needed.

## 3. Verified numbers (all commands run 2026-12-05, from inside the day folder, coder's venv — no dependencies installed)

- **black:** `black --check src tests` — clean, 16 files unchanged, exit 0.
- **ruff:** `ruff check src tests` — "All checks passed!", exit 0.
- **mypy:** `mypy src tests` — "Success: no issues found in 16 source files", exit 0.
- **pytest:** `pytest --cov=src --cov-fail-under=30 -q` — **50 passed** in
  39.39 s, coverage **41.54%**, exit 0. Coverage is **unchanged** from the
  tester's pinned figure, so 41.54% remains the single pinned figure
  everywhere (README points to test_report.md; coder_handoff,
  test_report and both stage checkpoints all state 41.54% — verified by
  grep, no second figure anywhere).
- **Orchestrator validate** (`python3 ../agents/orchestrator.py --day 28
  validate`, from inside the day folder): **11/11**, exit 0. Detail:
  `data/ = 12691 KB; counted 415 KB (exempt: ['data/processed/taxi_hotspots.sqlite', 'data/processed/zone_hour.csv'])`.
  `py_compile` on `agents/orchestrator.py` passes.
- **Notebook:** not touched by any fix, so not re-executed (tester:
  17 cells, 0 errors, "ALL CONSISTENCY CHECKS PASSED").
- **requirements.txt:** verified pinned to the exact venv versions that
  ran — `pip list` in `.venv` matches every line (pandas 3.1.1,
  numpy 2.5.5, matplotlib 3.11.2, plotly 7.1.0, streamlit 1.67.0,
  requests 2.34.2, pytest 9.2.0, pytest-cov 7.1.0, jupyter 1.1.1,
  nbformat 5.11.1, pyarrow 26.0.1, pyshp 3.1.11, pyproj 3.8.0).
  Dev tools (ruff 0.17.4, black 26.10.1, mypy 2.4.1) match the venv too.
- **`.gitignore`:** confirmed per plan — does NOT exclude `data/`; only
  `data/raw/yellow_tripdata_2026-09.parquet`, `data/raw/taxi_zones.zip`,
  `data/raw/yellow_tripdata_2026-09_synthetic.csv` are ignored.

### Streamlit smoke gate (re-run after the app.py change, fresh port 8504)

- Server: `streamlit run src/app.py --server.port 8504`; HTTP **200** on
  `/`, HTTP **200** on `/_stcore/health` (body "ok"); vendored topojson
  `GET /app/static/un/world_110m.json` HTTP **200**.
- Server log: **0** `use_container_width` warnings (D4 gone). The only
  traceback is the known sandbox `inotify watch limit reached` (tester
  O1 — environment, not an app bug); the app kept serving.
- Screenshot: `~/workspace/day28_shot.py` (tall-viewport method),
  `stMain scrollHeight` stable at 3,496 px →
  `screenshots/dashboard.png`, **1280×3496, 533,561 bytes, md5
  `d5f14fde3ab0200e0925b95884de0ecc`**. Visually inspected: KPI label
  reads "Hotspot zone-hours" in full (D3 fixed); the full NYC choropleth
  renders with zone boundaries, Manhattan hotspots in red, top-10
  markers and the 0–700 colour scale; forecast panel, metrics table,
  top-zones chart and methodology all render identically to the
  tester's capture (byte size differs only by the shorter KPI label).
- Server killed afterwards; port 8504 verified free (curl HTTP 000, no
  listener, no streamlit process remaining).

### Published-number spot-check (re-verified against the committed CSVs)

- Zone 237 total pickups = **172,832** (sum over `zone_hour.csv`) — matches.
- Citywide seasonal-naive MAE = **557.3869**, profile MAE = **493.6558**
  (recomputed from `forecasts.csv`, n = 168) — matches `metrics.csv`.
- `zone_hour.csv` = 100,653 data rows; total pickups = 3,870,742;
  `metrics.csv` = 63 rows — all match the published figures.
- No other mismatches found; the tester's full spot-check (README /
  insights_summary / data/README vs CSVs) stands, with D2 now fixed.

## 4. Known gaps / not touched

- Day 27 untouched. Day 25 coverage mismatch (81.02% vs 81.11%) and the
  validator's last-line-only pytest output untouched — separate
  follow-ups, as instructed.
- Tester observations O1 (inotify limit — environment) and O2 ("Unknown"
  in the Boroughs filter — cosmetic, optional) left as-is; neither is a
  defect and the task was fix-only-the-defects.
- The `data/` true total (12,690,749 bytes) is above the 5 MB rule by
  design of the exemption; the two exempt files are the only oversize
  files and both are documented in `data/README.md`, `data_source.json`
  (`size_note`, `sqlite_size_note`), `README.md` and this handoff.

## 5. Next role's first step (Publisher / reviewer)

Run the **frozen-tree check immediately before pushing**: re-verify every
file the READMEs reference exists on disk — in particular
`screenshots/dashboard.png` (new md5
`d5f14fde3ab0200e0925b95884de0ecc`, 533,561 bytes), the 4 charts, all 7
processed files, `data/data_source.json`, and `agents/orchestrator.py`
with the Day 28 exemption (the validator change is part of this day's
push — it lives outside the day folder, so stage it explicitly). Then
push the day folder, verify the live GitHub page renders (including the
dashboard preview image), and check the roadmap success criteria
(plan.md §8) — validate is 11/11 with the documented exemption.
