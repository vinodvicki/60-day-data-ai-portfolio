# Test Report — Day 34 Hotel Revenue Performance Dashboard

**Role:** 4 Tester · **Date:** 2026-12-11 · **Verdict: CONDITIONAL PASS**
(all functional/numeric gates pass exactly as claimed; 3 chart-content
deviations from plan §6 and 1 wrong published byte total must be fixed
or explicitly accepted by the optimizer/publisher — see Defects).
No code was edited. Only this report, `checkpoint-stage4-tester.md`, and
`screenshots/dashboard.png` (tester smoke capture, per plan §7) were written.
Coder's venv used as-is; nothing installed (Python 3.12.3).

## Gate results (independently reproduced)

| Gate | Command / method | Result |
|---|---|---|
| Compile | `python -m py_compile src/*.py tests/*.py` | OK |
| Tests + coverage (run 1) | `pytest --cov=src --cov-fail-under=30 -q` | **42 passed** in 48.28s, **coverage 78.36%** (threshold 30) — app.py 0% (118 stmts, smoke-tested), data_pipeline 90%, make_charts 97%, sql_queries 100% |
| Tests determinism (run 2, CI sequence) | same, then orchestrator validate | **42 passed** in 48.36s, **78.36%** again |
| Format | `black --check src tests` | clean, 11 files unchanged |
| Lint | `ruff check src tests` | All checks passed |
| Types | `python -m mypy src tests` (inside day folder) | Success, 11 files, no issues |
| Orchestrator | `python ../agents/orchestrator.py --day 34 validate` (inside day folder, after pytest run 2) | **11/11 PASS** (data/ = 1668 KB, pytest 42 inside validate, screenshot 1,386,702 B) |
| Offline rebuild | md5 of 15 `data/processed/*.csv` + `data/data_source.json` before/after `python src/data_pipeline.py --offline` | **all 16 md5 OK, byte-identical**; `data_source.json` untouched; raw `hotels.csv` absent |
| Notebook | `jupyter nbconvert --to notebook --execute notebooks/analysis.ipynb --output /tmp/...` | exit 0, **20 cells, 0 error cells** |
| Notebook copy w/o data | copy to `/tmp/d34-nb-copy/`, execute | fails clearly: `FileNotFoundError: Could not find data/processed/kpi_summary.csv above the notebook` (exit 1) — Day 1 lesson (e) satisfied |
| Streamlit smoke | fresh port **8503**, `streamlit run src/app.py --server.headless true` | GET `/` **200**, GET `/_stcore/health` **200 "ok"**; real full-page screenshot captured and viewed (below); server killed (`fuser -k 8503/tcp`), port verified free (`ss` no listener, curl fails) |
| File count | tree excl. `.venv`/caches/`.coverage` | **53 files** = 52 planned + `checkpoint-stage3-coder.md` |
| Data sizes | `find data -type f` | largest file **655,550 B** (`bookings_slim_2016.csv.gz`) < 1,000,000; `data/` file-sum **1,667,920 B** < 5,000,000 (see Defect 4) |
| .gitignore | read | does not exclude `data/`; ignores only exact `data/raw/hotels.csv`, `data/raw/*_synthetic.json`, caches, `.venv/`, secrets — per plan |
| Frozen references | every Markdown link in README/data/README/docs/insights resolved | **0 missing** (5 charts, screenshot, both docs all exist) |
| Honesty grep | `occupancy %` / `% occupancy` / `RevPAR` over README, docs/, insights, `src/app.py` | no observed occupancy/RevPAR claim; every hit is "not observed" negation or labelled scenario/index form |
| Currency / causal grep | `$`/`€` attached to money; `caused/causes/drives cancellations` | none; association language throughout |
| KPI definitions | `docs/kpi_definitions.md` + dashboard section | present: honesty core, two grains, cleaning rules, full KPI table; `docs/power_bi_measures.md` DAX + no-`.pbix` statement |

## Hand validation (independent method: awk over slim gzip parts, no pipeline code)

- Anchors: rows **119,390** (Resort 40,060 / City 79,330),
  is_canceled = **44,224 (0.3704)**, Check-Out **75,166** / Canceled
  **43,017** / No-Show **1,207** — exact.
- **Resort Hotel, night-dates 2016-08-01–07** (awk night expansion from
  slim rows): occupied **1,269**, ADR-eligible **1,269**, revenue proxy
  **227,648.97**, ADR **179.39**. Sums from `daily_night_kpis.csv`:
  1,269 / 1,269 / 227,648.97 / 179.39. **Diff = 0 / 0 / 0.00 / 0.00.**
- Occupancy-index references recomputed from `daily_night_kpis.csv`
  (95th percentile, linear interpolation, 762 days/hotel,
  2015-08-01–2017-08-31): **Resort 183.0** (max 187), **City 224.0**
  (max 226) — exact.

## Published numbers spot-checked vs processed CSVs

`kpi_summary.csv` vs README/insights headline: Resort **119,887**
occupied room-nights, ADR **97.60** (118,873 eligible), revenue
11,601,914.03, cancellation **27.8%**; City **135,153**, ADR **107.92**
(133,386), 14,394,410.18, **41.7%**; combined 255,040 / 103.05 / 37.0%
— all exact. Cancelled 154,217 room-nights / 16,727,237.12, TA/TO
72.2% Resort / 86.9% City booking share, forecast summary rows
(Resort MAE 109.60 MAPE 11.6% vs 79.23/9.4%; City 218.13/18.2% vs
104.17/9.9%, 52 weeks) — all match CSVs.

## Charts (all 5 viewed)

All legible, titles name grain + window, axes carry units, source line
present, no clipped labels, references 183/224 printed on charts 01/04,
overall 27.8%/41.7% annotated on 02, MAE/MAPE printed on 05 with
"benchmark, not a forecasting model". Content deviations from plan §6
are Defects 1–3 below.

## Streamlit screenshot

Tester capture replaces coder's per plan §7: **1,578,208 B,
md5 `a3a96af75240d391aed9623ce2a890ac` → 1,386,702 B,
md5 `46ee272264e222a446058decd6faa61a`** (1440×9200 both). Content
viewed and matches coder's description: honesty banner, KPI tiles
(Resort selected period 114,411 room-nights, ADR 96.13, revenue proxy
10,901,720, cancellation 27.9%, index 82.0), weekly trend, cancellation,
mix, weekday, scenario slider (190 rooms → scenario occupancy 79.0%,
scenario RevPAR 75.30, max daily 187), benchmark, KPI definitions,
cleaning audit, methodology. Playwright's bundled browser was absent in
this venv; the existing cached Chromium headless-shell was used via
`executable_path` — nothing installed. Server log: no app errors; one
environment `inotify watch limit reached` traceback from Streamlit's
file watcher (app rendered and served 200s regardless) plus repeated
`use_container_width` deprecation warnings (Defect 5).

## Defects (numbered; no code edited by tester)

1. **Chart 02 omits plan §6 content** — `src/make_charts.py:96`
   `chart_cancellation_leakage`: §6 requires weekly rate "with Canceled
   vs No-Show split, plus cancelled room-nights"; shipped chart shows
   combined rate + lead-time-bucket panel instead (split exists in
   tables/dashboard, not the chart).
2. **Chart 03 omits plan §6 content** — `src/make_charts.py:175`
   `chart_channel_segment_mix`: §6 requires "shares (bookings vs
   room-nights vs revenue proxy) with cancellation rate by
   segment/channel (n printed)"; shipped chart shows booking share
   only (other shares in CSV/dashboard, cancellation-by-slice in
   dashboard table).
3. **Chart 04 omits occupancy index series** — `src/make_charts.py:227`
   `chart_weekday_profile`: §6 requires "mean daily occupied
   room-nights + ADR + occupancy index by weekday"; shipped chart plots
   room-nights + ADR with only the reference value (183/224) in panel
   titles (index values exist in `weekday_profile.csv`/insights).
4. **Published `data/` total understated by 6,479 B** —
   `README.md:126` and `data/README.md:116` (and coder checkpoint)
   claim 1,661,441 B; measured file-sum is **1,667,920 B** (difference
   = `data/README.md` itself, 6,479 B, apparently excluded). Still far
   inside caps; fix the number.
5. **Deprecation warnings (non-blocking)** — `use_container_width=True`
   at `src/app.py:206,227,238,248,303,330`; Streamlit 1.67.0 warns it
   "will be removed after 2025-12-31" (already past). Renders correctly
   on the pinned version; optimizer should switch to `width="stretch"`.
   (Coder already flagged this.)

Known plan discrepancy already noted by coder (not a new defect):
plan §3.3 says 28 slim columns, its list has 27; 27 implemented.

## Verdict

**CONDITIONAL PASS** — proceed to optimizer. Conditions: fix Defects
1–4 (chart content per §6 or record an explicit plan deviation;
correct the byte total) and Defect 5 if convenient, then re-run
pytest + validate. Every numeric claim by the coder reproduced exactly.

## Optimizer addendum (stage 5, 2026-12-11 — verdict above unchanged)

Defects 1–5 fixed by the optimizer (see `checkpoint-stage5-optimizer.md`):
chart 02 now shows the Canceled vs No-Show split + cancelled
room-nights, chart 03 the three shares + cancellation by
channel/segment with n, chart 04 the occupancy index by weekday,
the published `data/` total is corrected to **1,667,920 bytes**, and
`use_container_width` is replaced by `width="stretch"` (pinned
streamlit 1.67.0). Final gates after the fixes: **42 passed,
coverage 79.67%** (supersedes the 78.36% measured above, before the
chart-code change), orchestrator validate 11/11, new screenshot
1,696,062 B md5 `deb79475d4239461480764244679ed5a`.
