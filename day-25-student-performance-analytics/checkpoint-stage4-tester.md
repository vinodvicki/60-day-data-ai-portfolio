# Checkpoint — Stage 4: Tester (Day 25)

**Stage:** tester — COMPLETE, 2026-12-02. No code edited (per role rules).
**Files changed:** `test_report.md` only.
**Gate result:** MOSTLY PASS with 2 defects for the optimizer —
`py_compile` OK; black clean; **ruff FAIL (1 error, D-1)**; mypy clean;
**pytest 51 passed, coverage 81.02%** (threshold 30); pipeline
`--offline` byte-identical (6 CSVs + SQLite + data_source.json);
notebook nbconvert exit 0, 20 cells, 0 errors; Streamlit smoke port
8503 HTTP 200 on `/` and `/_stcore/health`, screenshot 1280×4637,
643,221 bytes, md5 `3b9eb789…` — **byte-identical to the committed
screenshot**; server killed, port verified free; all 4 charts + dashboard
viewed and legible.
**Hand validation:** 55 independent checks from the raw CSVs, 53 pass,
2 fail — both are D-2. Hand-validated metric: combined pass rate
**77.97% (814/1,044)**.
**Defects:** D-1 ruff F401 unused `pandas` import in
`tests/test_smoke.py:35` (coder's last edit left it); D-2 "382
overlapping students" is the inner-merge row count — distinct shared
students are **366** (mat 391 distinct keys, por 637; 8 shared keys have
multiplicity > 1); unique 662 is correct under both methods. D-3
cosmetic: p-values show "0.00e+00"; D-4 minor: Streamlit
`use_container_width` deprecation warning; D-5 cosmetic (known): at-risk
table cut at right edge in the static screenshot, scrollable live.
**Next role's first step:** optimizer fixes D-1, then D-2 (reword 382 →
366 distinct / 382 merged rows in app.py, README, data/README,
insights, brief, plan, notebook, data_source.json; add a 366 test),
then D-3/D-4 if `width="stretch"` exists in pinned Streamlit 1.67.0.
Re-run pytest + mypy after any change; re-capture the screenshot on a
fresh port if app.py changes.
