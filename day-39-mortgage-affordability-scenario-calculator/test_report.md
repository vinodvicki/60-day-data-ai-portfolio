# Day 39 — Test report (Stage 4 Tester, 2026-12-16)

Verdict: **PASS, no defects sent back.**

## Gates re-run independently in the coder's venv
- `py_compile src/*.py tests/*.py` — OK.
- `pytest --cov=src` — **41 passed**, coverage **81.99%**
  (mortgage.py 100%, scenarios.py 100%, make_charts.py 99%,
  data_pipeline.py 91%, app.py 0% — smoke-exercised, expected).
- `black --check src tests` clean; `ruff check src tests` clean;
  `mypy src tests` (inside day folder) clean, 13 files.
- Orchestrator `python agents/orchestrator.py --day 39 validate`
  from portfolio root — **11/11 PASS** (incl. pytest in day venv,
  data/ = 24 KB, screenshot 191,853 B, no secrets, pinned deps).
- Notebook: 18 cells executed, 0 error outputs.
- Offline rebuild byte-identical + `data_source.json` untouched
  (test_offline.py, in suite).

## Streamlit smoke (mandatory gate)
Fresh port **8531** (coder used 8529, verified free after kill):
HTTP 200 on `/`, `/_stcore/health` = ok, clean server log.
Playwright/Chromium render probe found "$2,269", "33.2%",
"above 28%", "not lending advice" in page text. Screenshot
`screenshots/dashboard.png` 191,853 B, real capture, legible
(sliders, metrics, breakdown, DTI gauge, amortisation chart).
Server killed, port 8531 verified free.

## Hand validation (no src imports)
- California PITI closed-form by hand: $5,055.52 vs CSV $5,055.52
  (diff -$0.0027, rounding); front DTI 59.3841% both.
- Reference loan schedule loop vs closed form: interest
  $395,600.26 both, diff -0.0, final balance 0.0.

## Chart legibility
01 ranked DTI (51 labels readable, 28% line), 02 heatmap (all 54
cells labelled, PMI cliff at 20% visible), 03 tornado (swing labels
inside frame after coder fix), 05 PMMS history (latest 7.23%/6.51%
annotated). All carry assumption/not-advice footnotes. 04 checked
via file + amortisation CSV endpoints in suite.

## Known limitations (documented, not defects)
FRED repeat-fetch stalls 2026-12-16 (extract from verified payloads,
disclosed in data_source.json); PMI full-term flat-rate overstatement
labelled in methods; app.py not pytest-covered.
