# Checkpoint — Stage 3 Coder, Day 55

Built per `plan.md` exactly; no GitHub push, no root README/CHANGELOG
or day-log edits (publisher later).

## Produced

- Venv `.venv` (Python 3.12.3) with Day 54 pins minus
  scikit-learn/scipy; `requirements.txt` identical copy in `src/`.
- Frozen inputs authored before the fetch: `data/lexicon.csv` (30
  skills, plan §4.2 verbatim patterns) and
  `data/reference_profile.csv` (10 have / 9 learning / 11 none,
  illustrative label on every row).
- `src/roles.py`, `lexicon.py`, `metrics.py`, `sql_queries.py`,
  `data_pipeline.py`, `make_charts.py`, `app.py` (7-tab Streamlit);
  8 test files under `tests/` (synthetic fixtures labelled).
- Single Jobicy fetch 2027-01-01T14:32:02Z (1 page, no retry needed):
  funnel S0=72, S1 dropped 0, S2=72, S3=72; window
  2026-12-25T20:21:08Z–2027-01-01T06:17:18Z; raw
  `data/raw/jobicy_snapshot.json` 670,245 bytes gitignored by exact
  path, SHA-256 pinned in `data/data_source.json`
  (`4ba1f442…2639`). Raw <1 MB, so no orchestrator exemption needed.
- 9 processed CSVs (exact plan §6.1 schemas/sorts), 5 charts,
  executed notebook (16 cells, 0 errors), README with caveats before
  findings + chart embeds, `outputs/insights_summary.md`,
  `docs/methods_and_caveats.md`, `docs/sql_queries.md`,
  `data/README.md`, real `screenshots/dashboard.png` (150,202 bytes,
  1400×1600, Streamlit on port 8502 via headless Chromium CDP).

## Verified numbers

Roles: Other data role 33, Data Engineer 11, Data Scientist 10,
Other Analyst 7, ML/AI Engineer 6, Data Analyst 4, Analytics
Engineer 1, BI Analyst 0; Analyst family 11 (4+0+7). Universe skills:
SQL 50/72, Python 49/72, Communication 41/72, Machine learning 32/72.
Family: Dashboards & reporting 9/11, SQL 9/11, Python 3/11. Only
three family-vs-DS differences clear both-n≥10 + non-overlapping
Wilson: Dashboards (family higher), Python and ML (DS higher).
Geo eligible: USA 36/72, UK 12/72, Canada 7/72 (multi-label).
Salary disclosed 38/72; USD-yearly complete n=26, median midpoint
$166,185, Q1 $126,250, Q3 $224,488. Gap top: Data quality 4/11,
Experimentation 4/11, Data modelling 3/11, Looker 3/11; ML/R/
Snowflake/AWS 0/11 in family. Senior+Director 51/72; entry-level
2/72; Full-Time 59, Contract 11, Internship 2.

Hand validation: R 4 hits = 1 true / 3 false positives ("with R&D"
boilerplate matches `with\s+R\b`; reported, pattern NOT retuned);
SAS 1/1 true; Spark 8/8 true; Excel 6/6 true. Hand-recomputed
family SQL share/Wilson (9/11, 0.818182, CI 0.523019–0.948632),
universe SQL Wilson, and USD-yearly median matched CSVs exactly.
Sensitivity (duplicate collapse) 0.000000 — no duplicate pairs.

## Gates

- black --check clean; ruff clean; mypy src tests clean (strict,
  17 files).
- pytest 27 passed, coverage 80.49% (`--cov=src --cov-fail-under=30`;
  app.py 10.53% is the uncovered share, exercised by smoke).
- Offline rebuild byte-identical 9/9 (SHA-256 before/after).
- Streamlit smoke port 8502: HTTP 200 on `/` and `/_stcore/health`
  ("ok"), clean log, real screenshot, server killed, port verified
  free.
- Charts viewed: legible, count labels + Wilson whiskers, thin
  hatching, attribution footnotes. Heatmap used (4 scopes S3 n≥10),
  salary strip used (USD-yearly n=26 ≥8) — no fallbacks triggered.
- Orchestrator validate 11/11 (note: validator counts the gitignored
  raw file in data/ size — 882 KB total — but raw is <1 MB so it
  passes without exemption).
- Secret grep clean (one false positive: variable named `token`).

## Known gaps / defects

- R lexicon false positives above (universe R 4/72 overstated;
  family R 0/11 unaffected). V2 lexicon fix noted in methods.
- Salary stats rows: universe + family + 8 roles (DS appears once,
  under roles) rather than a duplicated DS row — deliberate
  interpretation of plan §6.1.7, flagged for tester/optimizer.
- Completeness counts are over unique-id (S1) records, stated in
  `data_quality.csv` notes.

## Tester first step

In the coder venv (provision nothing): re-run pytest with coverage,
black/ruff/mypy, offline rebuild hash check, then the mandatory
Streamlit smoke on a fresh port (8502+) with a real screenshot,
replacing `screenshots/dashboard.png` only with a verified capture.
